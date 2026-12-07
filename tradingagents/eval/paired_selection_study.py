"""Paired selection and whole-system comparisons on saved, dated inputs."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from itertools import groupby
import math
from random import Random
from statistics import fmean
from typing import Iterable, Mapping

from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.execution.rules_signal import MIN_HISTORY_SESSIONS, pure_rules_trade_plan, trend_entry_signal
from tradingagents.research_calendar import research_sessions


@dataclass(frozen=True)
class SelectionCandidate:
    ticker: str
    decision_id: str
    completed_at: datetime
    available_at: datetime
    rule_selects: bool | None
    stored_llm_selects: bool | None
    stored_llm_veto: bool = False


def selection_weights(candidates: Iterable[SelectionCandidate], *, opened_at: datetime, cohort_complete: bool) -> dict:
    """Build paired plans for one verified candidate cohort and a single executable open."""
    members = tuple(candidates)
    if opened_at.utcoffset() is None:
        raise ValueError("open must include a UTC offset")
    if not cohort_complete or not members:
        return {"status": "NOT_AVAILABLE", "reason": "COHORT_UNVERIFIED_OR_EMPTY", "weights": None}
    if len({row.ticker for row in members}) != len(members):
        return {"status": "UNKNOWN", "reason": "DUPLICATE_CANDIDATE", "weights": None}
    if any(type(row.rule_selects) is not bool or type(row.stored_llm_selects) is not bool for row in members):
        return {"status": "NOT_AVAILABLE", "reason": "SELECTION_DECISION_UNVERIFIED", "weights": None}
    late = []
    for row in members:
        completed, available = aware_datetime(row.completed_at), aware_datetime(row.available_at)
        if not row.decision_id or completed is None or available is None or not completed <= available < opened_at:
            late.append(row.ticker)
    if late:
        return {"status": "UNKNOWN", "reason": "COHORT_NOT_READY_AT_OPEN", "not_ready": late, "weights": None}
    picks = {
        "equal_weight": members,
        "rules": [row for row in members if row.rule_selects],
        "llm": [row for row in members if row.stored_llm_selects],
        "rules_with_stored_veto": [row for row in members if row.rule_selects and not row.stored_llm_veto],
    }
    weights = {lane: {row.ticker: 1 / len(rows) for row in rows} for lane, rows in picks.items()}
    return {"status": "MEASURED", "opened_at": opened_at.isoformat(), "cohort_count": len(members),
            "decision_ids": sorted(row.decision_id for row in members), "weights": weights}


def run_paired_selection(candidates, *, opened_at, cohort_complete, execution_contract, engine) -> dict:
    """Dispatch the same research execution engine and frozen settings for each selection."""
    plans = selection_weights(candidates, opened_at=opened_at, cohort_complete=cohort_complete)
    if plans["status"] != "MEASURED":
        return plans
    required = ("universe_sha256", "execution_sha256", "exit_sha256", "cost_sha256", "sizing_sha256", "risk_budget")
    if any(execution_contract.get(key) is None for key in required):
        return {**plans, "status": "NOT_AVAILABLE", "reason": "EXECUTION_CONTRACT_INCOMPLETE"}
    return {**plans, "comparison": "PAIRED_SELECTION", "lanes": {
        lane: engine(dict(weights), opened_at=opened_at, contract=dict(execution_contract))
        for lane, weights in plans["weights"].items()
    }}


def _interval(values, block_length, replicates, seed):
    runs = [list(group) for observed, group in groupby(values, key=lambda value: value is not None) if observed]
    count = sum(map(len, runs))
    # One circular start per observation gives each run probability proportional to its length.
    starts = [(run, index) for run in runs if len(run) >= block_length for index in range(len(run))]
    if len(starts) < count or count < 2 * block_length:
        return {"status": "INCONCLUSIVE", "blocks": len(starts), "interval": None,
                "observations_reachable_in_blocks": len(starts)}
    rng = Random(seed)
    samples = []
    for _ in range(replicates):
        sample = []
        while len(sample) < count:
            run, start = rng.choice(starts)
            end = start + block_length
            sample.extend(run[start:end])
            if end > len(run):
                sample.extend(run[:end - len(run)])
        samples.append(fmean(sample[:count]))
    samples.sort()
    return {"status": "MEASURED", "blocks": len(starts), "interval": [samples[int((replicates - 1) * p)] for p in (.025, .975)],
            "observations_reachable_in_blocks": count, "least_block_membership": block_length,
            "greatest_block_membership": block_length}


def paired_returns(
    sessions: Iterable[date], llm: Mapping[date, float | None], control: Mapping[date, float | None], *,
    comparison: str, currency: str, minimum_improvement: float, minimum_sessions: int = 40,
    block_lengths: tuple[int, ...] = (20, 10, 5), replicates: int = 2000, seed: int = 20261206,
) -> dict:
    """Bootstrap paired daily return differences without bridging missing sessions."""
    days = tuple(sessions)
    if (days != tuple(sorted(set(days))) or replicates < 2 or minimum_sessions < 1 or not block_lengths
            or any(type(length) is not int or length < 1 for length in block_lengths)
            or not math.isfinite(minimum_improvement) or minimum_improvement <= 0):
        raise ValueError("invalid pre-specified inference contract")
    if comparison not in ("PAIRED_SELECTION", "WHOLE_SYSTEM"):
        raise ValueError("comparison mode must be explicit")
    rows, values = [], []
    for day in days:
        left, right = llm.get(day), control.get(day)
        reason = [lane for lane, value in (("llm", left), ("control", right))
                  if type(value) not in (int, float) or not math.isfinite(value) or value < -1]
        difference = left - right if not reason else None
        values.append(difference)
        rows.append({"session_date": day.isoformat(), "currency": currency, "llm_return": left, "control_return": right,
                     "difference": difference, "status": "MEASURED" if not reason else "NOT_AVAILABLE",
                     "reason": ",".join(reason)})
    measured = [value for value in values if value is not None]
    intervals = {length: _interval(values, length, replicates, seed) for length in block_lengths}
    primary = intervals[block_lengths[0]]["interval"]
    status = "INCONCLUSIVE"
    primary_count = intervals[block_lengths[0]].get("observations_reachable_in_blocks")
    if len(measured) >= minimum_sessions and primary is not None and primary_count == len(measured):
        if primary[0] > minimum_improvement:
            status = "SUPPORTED"
        elif primary[1] < minimum_improvement:
            status = "NOT_SUPPORTED"
    return {"status": status, "comparison": comparison, "rows": rows, "currency": currency,
            "requested": len(days), "valid_pairs": len(measured), "paired_fraction": len(measured) / len(days) if days else None,
            "mean_daily_difference": fmean(measured) if measured else None, "unit": "net daily return fraction",
            "minimum_improvement": minimum_improvement, "minimum_sessions": minimum_sessions,
            "bootstrap": {"replicates": replicates, "seed": seed, "intervals": intervals}}


def _fill_receipt_issue(receipt, cutoff, session) -> str | None:
    stamps = [aware_datetime(receipt[field]) for field in ("filled_at", "available_at") if field in receipt]
    if cutoff is None or not stamps or any(stamp is None for stamp in stamps):
        return "FILL_TIME_UNVERIFIED"
    if any(stamp > cutoff for stamp in stamps):
        return "FILL_AFTER_ANALYSIS_CUTOFF"
    if session is None:
        return "FILL_SESSION_UNVERIFIED"
    opened, closed = session
    if any(not opened <= stamp < closed for stamp in stamps):
        return "FILL_OUTSIDE_SESSION"
    if len(stamps) == 2 and stamps[0] > stamps[1]:
        return "FILL_TIME_ORDER_INVALID"
    return None


def diagnose_pure_rules(
    *, universe: tuple[str, ...], universe_sha256: str | None, listed: Mapping[tuple[str, date], bool], calendar,
    sessions: Iterable[date], panels: Mapping, min_stop_pct: float, corporate_actions_ok: Mapping,
    execution: Mapping, market: str | None = None, as_of: datetime | None = None,
) -> dict:
    """Count price-only eligibility and terminal outcomes. Fills require market and as_of."""
    days = tuple(sessions)
    calendar = tuple(calendar)
    if calendar != tuple(sorted(set(calendar))) or len(set(universe)) != len(universe):
        raise ValueError("duplicate universe or calendar rows")
    day_index = {day: index for index, day in enumerate(calendar)}
    cutoff = aware_datetime(as_of)
    regular_sessions = {
        day: (opened, closed) for day, opened, closed in research_sessions(market, min(days), max(days))
    } if days and market in {"KR", "US"} and cutoff is not None else {}
    rows = []
    for day in days:
        index = day_index.get(day)
        history = calendar[max(0, index - MIN_HISTORY_SESSIONS):index] if index is not None else ()
        for ticker in universe:
            key = (ticker, day)
            bars = panels.get(ticker, {})
            status, reasons, details = "UNVERIFIED", [], {}
            listing = listed.get(key)
            if listing is False:
                status, reasons = "EXCLUDED", ["NOT_LISTED_AT_SESSION"]
            elif listing is not True:
                reasons = ["POINT_IN_TIME_LISTING_UNVERIFIED"]
            elif len(history) < MIN_HISTORY_SESSIONS:
                reasons = ["CALENDAR_HISTORY_UNAVAILABLE"]
            elif history[-1] not in bars:
                reasons = ["PREVIOUS_SESSION_PRICE_MISSING"]
            elif any(prior not in bars for prior in history):
                reasons = ["PRICE_HISTORY_GAP"]
            elif corporate_actions_ok.get(key) is not True:
                reasons = ["CORPORATE_ACTIONS_UNVERIFIED"]
            else:
                # Keep all future rows inaccessible even if the supplied panel contains them.
                prior_bars = {prior: bars[prior] for prior in history}
                malformed = any(
                    any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0
                        for value in (bar.open, bar.high, bar.low, bar.close))
                    or not bar.low <= min(bar.open, bar.close) <= max(bar.open, bar.close) <= bar.high
                    for bar in prior_bars.values()
                )
                if malformed:
                    reasons = ["PREVIOUS_OHLC_INVALID"]
                else:
                    signal = trend_entry_signal(prior_bars, day)
                    details = dict(signal.metrics)
                    if not signal.eligible:
                        status, reasons = "NO_RULE_SIGNAL", list(signal.reasons)
                    else:
                        plan = pure_rules_trade_plan(prior_bars, day, min_stop_pct=min_stop_pct)
                        details["stop_pct"] = (1 - plan.stop_price / plan.reference_price) * 100
                        receipt = execution.get(key)
                        status_set = {"FILLED", "CANCELLED_PRICE_BAND", "CANCELLED_REWARD_RISK",
                                      "SKIPPED_BUDGET", "UNFILLED_INSUFFICIENT_CASH", "SKIPPED_SLOT",
                                      "SKIPPED_SECTOR", "SKIPPED_WHOLE_SHARE", "VERIFIED_EXPIRED"}
                        if not receipt or not receipt.get("receipt") or receipt.get("status") not in status_set:
                            status, reasons = "EXECUTION_UNVERIFIED", ["INTENT_TERMINAL_RECEIPT_MISSING"]
                        elif receipt["status"] == "FILLED" and (
                            issue := _fill_receipt_issue(receipt, cutoff, regular_sessions.get(day))
                        ):
                            status, reasons = "EXECUTION_UNVERIFIED", [issue]
                        else:
                            status, reasons = receipt["status"], list(receipt.get("reasons", ()))
            rows.append({"ticker": ticker, "session_date": day.isoformat(), "status": status,
                         "reason": reasons[0] if reasons else None, "reasons": reasons, **details})
    states = Counter(row["status"] for row in rows)
    uncovered = states["UNVERIFIED"] + states["EXECUTION_UNVERIFIED"]
    if not universe_sha256 or not rows or uncovered:
        status = "NOT_AVAILABLE"
    elif states["FILLED"]:
        status = "MEASURED"
    else:
        status = "VERIFIED_NO_ENTRIES"
    return {"status": status, "rows": rows, "states": dict(states), "universe_sha256": universe_sha256,
            "universe_count": len(universe), "requested_opportunities": len(universe) * len(days),
            "verified_no_entries": status == "VERIFIED_NO_ENTRIES"}

