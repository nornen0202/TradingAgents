"""Attribution for the frozen C5 selection and an unchanged replay policy."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
from typing import Iterable, Mapping

from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.eval.evidence_manifest import available_before, input_receipt, verify_inputs
from tradingagents.execution.autotrader_replay import (
    _PreparedRuns, _ReplayStudy, archived_bars_loader, replay_autotrader,
)
from tradingagents.execution.exit_design_plan import EXIT_DESIGNS
from tradingagents.execution.exit_design_study import _digest, _study_lane
from tradingagents.execution.prism_autotrader import AutotraderPolicy, policy_payload, whole_share_quantity


ANCHOR = "unchanged_policy"
SELECTED = "atr2.0/policy/10"
GRID_KEYS = tuple(item.key for item in EXIT_DESIGNS)


def unchanged_policy_anchor(
    *, archive: Path, snapshot: Path, receipts: list[dict], market: str, start, end, sessions,
    policy: AutotraderPolicy, daily_bars: Path, minute_loader, minute_days, revision: Mapping, scratch: Path,
    expected_identity: Mapping, minute_receipts=(),
) -> dict:
    """Run the original LLM entry path with no ExitDesign and the frozen C5 snapshot."""
    if policy.mode != "shadow" or policy.live_orders_confirmed or policy.telegram_enabled:
        raise ValueError("anchor requires an offline shadow replay policy")
    if not receipts or not sessions:
        return {"status": "NOT_AVAILABLE", "reason": "ORIGINAL_SNAPSHOT_OR_SESSIONS_UNAVAILABLE", "anchor": ANCHOR}
    if not snapshot.is_dir() or not revision.get("code_revision"):
        return {"status": "NOT_AVAILABLE", "reason": "SNAPSHOT_OR_REVISION_UNVERIFIED", "anchor": ANCHOR}
    if scratch.resolve().is_relative_to(archive.resolve()) or scratch.resolve().is_relative_to(snapshot.resolve()):
        raise ValueError("anchor scratch must be outside the archives")
    days = frozenset(minute_days)
    minute_receipts = tuple(minute_receipts)
    if days and (minute_loader is None or not minute_receipts or verify_inputs(minute_receipts)):
        return {"status": "NOT_AVAILABLE", "reason": "MINUTE_SNAPSHOT_UNAVAILABLE", "anchor": ANCHOR}
    by_id = {row["run_id"]: row for row in receipts}
    found = set()
    lineage = {}
    panel = input_receipt(daily_bars)
    for manifest in sorted((snapshot / "runs").glob("*/*/run.json")):
        run = manifest.parent.name
        candidates = manifest.parent / "portfolio-private" / "portfolio_candidates.json"
        if run in by_id:
            row = by_id[run]
            if (run in found or input_receipt(manifest).sha256 != row.get("manifest_sha256")
                    or input_receipt(candidates).sha256 != row.get("candidates_sha256")
                    or not row.get("manifest_sha256") or not row.get("candidates_sha256")):
                return {"status": "NOT_AVAILABLE", "reason": "C5_RUN_RECEIPT_MISMATCH", "anchor": ANCHOR}
            found.add(run)
        else:
            for file in (manifest, candidates):
                if file.is_file():
                    lineage[file.relative_to(snapshot).as_posix()] = input_receipt(file).sha256
    normalized_policy = policy_payload(policy)
    del normalized_policy["live_orders_confirmed"]
    identity = {
        "daily_file_sha256": panel.sha256, "replay_sources_sha256": _digest(receipts), "lineage_sha256": _digest(lineage),
        "policy_sha256": hashlib.sha256(json.dumps(normalized_policy, sort_keys=True, default=str).encode()).hexdigest(),
        "sessions_sha256": _digest([[part.isoformat() for part in session] for session in sessions]),
    }
    if days:
        identity["minute_snapshot_sha256"] = _digest([asdict(receipt) for receipt in minute_receipts])
    if (not found or found != by_id.keys() or len(by_id) != len(receipts) or None in lineage.values()
            or any(not value or expected_identity.get(key) != value for key, value in identity.items())):
        return {"status": "NOT_AVAILABLE", "reason": "C5_ANCHOR_INPUT_IDENTITY_UNVERIFIED", "anchor": ANCHOR,
                "identity": identity}
    bars_loader = archived_bars_loader(daily_bars, market)
    replay = replay_autotrader(
        archive, market, start, end, sessions=sessions, bars_loader=bars_loader, policy=policy,
        price_mode="minute" if days else "daily", minute_bars_loader=minute_loader, reports_at_open=True,
        work_dir=scratch, entry_mode="llm_gate", _study=_ReplayStudy(_PreparedRuns(snapshot, receipts), None, revision, days),
    )
    return {"anchor": ANCHOR, "selected": SELECTED, "policy_sha256": replay["experiment_manifest"]["policy_sha256"],
            "code_revision": revision["code_revision"], "historical_shadow_policy_status": "UNKNOWN",
            "identity": identity,
            "result": _study_lane(replay, sessions, market, control=False)}


@dataclass(frozen=True)
class Entry:
    intent_id: str
    ticker: str
    sector: str
    original_decision_finished_at: datetime
    candidate_available_at: datetime
    quoted_at: datetime
    opened_at: datetime
    planned_entry: float
    fill_price: float
    quantity: int
    buy_bps: float = 0.0


@dataclass(frozen=True)
class ExitOutcome:
    stop_price_at_plan: float
    price: float
    marked_at: datetime
    price_evidence: str
    sell_bps: float
    exit_reason: str | None = None
    max_favorable_pct: float | None = None
    max_adverse_pct: float | None = None
    max_loss_per_share: float | None = None
    gap_pct: float | None = None
    holding_sessions: int | None = None


def _safe_entry(row: Entry) -> bool:
    if row.opened_at.utcoffset() is None:
        return False
    admissible = available_before(
        row.opened_at, original_decision_finished_at=row.original_decision_finished_at,
        candidate_available_at=row.candidate_available_at, quote=row.quoted_at,
    )
    return (admissible["status"] == "PASS" and bool(row.intent_id and row.ticker and row.sector)
            and row.original_decision_finished_at <= row.candidate_available_at <= row.quoted_at
            and all(math.isfinite(value) and value > 0 for value in (row.planned_entry, row.fill_price))
            and type(row.quantity) is int and row.quantity > 0 and 0 <= row.buy_bps < 10_000)


def _checked_outcome(row: Entry, exit: ExitOutcome | None, cutoff: datetime | None) -> bool:
    return (exit is not None and cutoff is not None and isinstance(exit.marked_at, datetime)
            and exit.marked_at.utcoffset() is not None and row.opened_at <= exit.marked_at <= cutoff
            and isinstance(exit.price_evidence, str)
            and exit.price_evidence.strip().upper() not in {"", "UNKNOWN", "NOT_AVAILABLE"}
            and type(exit.price) in (int, float) and math.isfinite(exit.price) and exit.price > 0
            and type(exit.stop_price_at_plan) in (int, float) and 0 < exit.stop_price_at_plan < row.planned_entry
            and type(exit.sell_bps) in (int, float) and 0 <= exit.sell_bps < 10_000)


def _cash_cost(entry: Entry, quantity: int) -> float:
    return quantity * entry.fill_price * (1 + entry.buy_bps / 10_000)


def _sale(exit: ExitOutcome, quantity: int) -> float:
    return quantity * exit.price * (1 - exit.sell_bps / 10_000)


def _attribution_row(entry, exit, lane, quantity, *, risk_per_share=None):
    pnl = _sale(exit, quantity) - _cash_cost(entry, quantity)
    return {
        "intent_id": entry.intent_id, "ticker": entry.ticker, "lane": lane, "status": "MEASURED",
        "opened_at": entry.opened_at.isoformat(), "quantity": quantity, "original_quantity": entry.quantity,
        "fill_price": entry.fill_price, "planned_entry": entry.planned_entry, "stop_price": exit.stop_price_at_plan,
        "initial_stop_distance": entry.planned_entry - exit.stop_price_at_plan,
        "planned_risk": quantity * (risk_per_share if risk_per_share is not None else entry.planned_entry - exit.stop_price_at_plan),
        "max_loss": None if exit.max_loss_per_share is None else quantity * exit.max_loss_per_share,
        "gap_pct": exit.gap_pct, "max_favorable_pct": exit.max_favorable_pct, "max_adverse_pct": exit.max_adverse_pct,
        "holding_sessions": exit.holding_sessions, "marked_at": exit.marked_at.isoformat(), "exit_price": exit.price,
        "exit_reason": exit.exit_reason, "realized_pnl": pnl if exit.exit_reason else None,
        "unrealized_after_sale_cost": pnl if not exit.exit_reason else None, "valuation_evidence": exit.price_evidence,
    }


def _missing_outcome(entry, lane):
    return {"status": "NOT_AVAILABLE", "reason": "ENTRY_OR_EXIT_TAPE_UNVERIFIED",
            "intent_id": entry.intent_id, "ticker": entry.ticker, "lane": lane}


def _ordered_tape(entries):
    rows = tuple(entries)
    if any(row.opened_at.utcoffset() is None for row in rows):
        raise ValueError("entry tape must use timezone-aware timestamps")
    rows = sorted(rows, key=lambda row: (row.opened_at, row.intent_id))
    if len({row.intent_id for row in rows}) != len(rows):
        raise ValueError("duplicate entry intent on frozen tape")
    return rows


def fixed_entry_attribution(
    entries: Iterable[Entry], outcomes: Mapping[str, Mapping[str, ExitOutcome]], *, capacity: Mapping | None = None,
    as_of: datetime | None = None,
) -> dict:
    """Compare positions at the same entry and share count using exit marks verified by as_of."""
    tape, rows = _ordered_tape(entries), []
    cutoff = aware_datetime(as_of)
    for entry in tape:
        for lane in (ANCHOR, SELECTED):
            outcome = outcomes.get(lane, {}).get(entry.intent_id)
            if not _safe_entry(entry) or not _checked_outcome(entry, outcome, cutoff):
                rows.append(_missing_outcome(entry, lane))
                continue
            row = _attribution_row(entry, outcome, lane, entry.quantity)
            available = (capacity or {}).get((lane, entry.intent_id))
            row["cash_slot_feasibility"] = (
                "UNKNOWN" if available is None else "PASS" if (
                    available["cash"] >= _cash_cost(entry, entry.quantity) and available["slots"] > 0
                    and available["sector_slots"] > 0
                ) else "CAPACITY_VIOLATION")
            rows.append(row)
    status = "MEASURED" if rows and all(row["status"] == "MEASURED" for row in rows) else "NOT_AVAILABLE"
    return {"status": status, "interpretation": "INDEPENDENT_POSITION_ATTRIBUTION", "rows": rows,
            "requested_intents": len(tape)}


@dataclass(frozen=True)
class RiskBudget:
    per_trade: float
    gap_bps: float
    max_position_cost: float
    minimum_position_cost: float
    max_slots: int
    max_sector_slots: int

    def __post_init__(self):
        if (any(not math.isfinite(value) or value <= 0 for value in (self.per_trade, self.max_position_cost))
                or not 0 <= self.gap_bps < 10_000 or not 0 <= self.minimum_position_cost <= self.max_position_cost
                or any(type(cap) is not int or cap < 1 for cap in (self.max_slots, self.max_sector_slots))):
            raise ValueError("invalid ex-ante risk budget")


@dataclass(frozen=True)
class SizingPlan:
    available_at: datetime
    stop_price: float
    sell_bps: float
    receipt_sha256: str


def _quantity_plan_verified(entry: Entry, plan: SizingPlan | None) -> bool:
    return (plan is not None and plan.available_at.utcoffset() is not None
            and entry.candidate_available_at <= plan.available_at <= entry.quoted_at
            and 0 < plan.stop_price < entry.planned_entry and 0 <= plan.sell_bps < 10_000
            and len(plan.receipt_sha256) == 64 and all(char in "0123456789abcdef" for char in plan.receipt_sha256))


def equal_risk_quantity(entry: Entry, plan: SizingPlan, *, budget: RiskBudget, cash: float) -> tuple[int, float]:
    """Size from the planned quote. Settlement checks the future fill independently."""
    if not _quantity_plan_verified(entry, plan):
        raise ValueError("sizing plan must be available by the quote")
    unit = entry.planned_entry * (1 + entry.buy_bps / 10_000)
    stop_sale = plan.stop_price * (1 - budget.gap_bps / 10_000) * (1 - plan.sell_bps / 10_000)
    per_share = unit - stop_sale
    cash_quantity = whole_share_quantity(max(0.0, min(cash, budget.max_position_cost)), unit)
    risk_quantity = whole_share_quantity(budget.per_trade, per_share)
    quantity = min(cash_quantity, risk_quantity)
    return (0 if quantity * unit < budget.minimum_position_cost else quantity), per_share


def _skipped(entry, lane, size, blockers):
    return {"intent_id": entry.intent_id, "ticker": entry.ticker, "lane": lane, "status": "SKIPPED",
            "reason": blockers[0], "reasons": blockers, "planned_quantity": size}


def equal_risk_attribution(
    entries: Iterable[Entry], outcomes: Mapping[str, Mapping[str, ExitOutcome]], *,
    initial_cash: float, budget: RiskBudget, plans: Mapping[str, Mapping[str, SizingPlan]], as_of: datetime | None = None,
) -> dict:
    """Replay capital, slot and sector constraints around a dated entry/exit tape.

    Exit prices are retained outcomes. Orders with a gap the account cannot
    absorb are skipped; the next fill never increases or decreases planned size.
    Exit marks require a verified as_of cutoff.
    """
    if not math.isfinite(initial_cash) or initial_cash <= 0:
        raise ValueError("initial cash must be positive")
    tape, rows = _ordered_tape(entries), []
    cutoff = aware_datetime(as_of)
    entry_by_id = {entry.intent_id: entry for entry in tape}
    for lane in (ANCHOR, SELECTED):
        receipts = outcomes.get(lane, {})
        sizing = plans.get(lane, {})
        events = []
        sizing_stop_mismatches = set()
        for entry in tape:
            outcome = receipts.get(entry.intent_id)
            plan = sizing.get(entry.intent_id)
            valid = _safe_entry(entry) and _checked_outcome(entry, outcome, cutoff) and _quantity_plan_verified(entry, plan)
            if valid and plan.stop_price != outcome.stop_price_at_plan:
                sizing_stop_mismatches.add(entry.intent_id)
            if not valid or entry.intent_id in sizing_stop_mismatches:
                at = entry.quoted_at if entry.quoted_at.utcoffset() is not None else entry.opened_at
                events.append((at, 0, entry.intent_id, entry, outcome))
                continue
            events.extend([
                (entry.quoted_at, 3, entry.intent_id, entry, outcome),
                (entry.opened_at, 1, entry.intent_id, entry, outcome),
            ])
            if outcome.exit_reason:
                events.append((outcome.marked_at, 2, entry.intent_id, entry, outcome))

        cash, path_unverified = initial_cash, False
        held, pending = {}, {}
        for _, phase, intent, entry, outcome in sorted(events):
            if phase == 0:
                path_unverified = True
                row = _missing_outcome(entry, lane)
                if intent in sizing_stop_mismatches:
                    row.update(status="UNKNOWN", reason="SIZING_STOP_MISMATCH")
                rows.append(row)
            elif phase == 1 and intent in pending:
                size, unit_risk, _ = pending.pop(intent)
                other_reserved = math.fsum(order[2] for order in pending.values())
                settled = _cash_cost(entry, size)
                blockers = []
                if settled > cash - other_reserved:
                    blockers.append("GAP_EXCEEDS_CASH")
                if settled > budget.max_position_cost:
                    blockers.append("GAP_EXCEEDS_POSITION_CAP")
                if path_unverified:
                    rows.append(_missing_outcome(entry, lane))
                elif blockers:
                    rows.append(_skipped(entry, lane, size, blockers))
                else:
                    row = _attribution_row(entry, outcome, lane, size, risk_per_share=unit_risk)
                    rows.append({**row, "sizing_stop_price": sizing[intent].stop_price,
                                 "sizing_receipt_sha256": sizing[intent].receipt_sha256})
                    held[intent] = size
                    cash -= settled
            elif phase == 2 and intent in held:
                cash += _sale(outcome, held.pop(intent))
            elif phase == 3:
                if path_unverified:
                    rows.append(_missing_outcome(entry, lane))
                    continue
                active_ids = held.keys() | pending.keys()
                sector_slots = sum(entry_by_id[other].sector == entry.sector for other in active_ids)
                reserved = math.fsum(order[2] for order in pending.values())
                size, unit_risk = equal_risk_quantity(entry, sizing[intent], budget=budget, cash=cash - reserved)
                blockers = [reason for failed, reason in (
                    (len(active_ids) >= budget.max_slots, "SLOT_LIMIT"),
                    (sector_slots >= budget.max_sector_slots, "SECTOR_LIMIT"),
                    (any(entry_by_id[other].ticker == entry.ticker for other in active_ids), "ALREADY_HELD"),
                    (size == 0, "WHOLE_SHARE_OR_MINIMUM_NOTIONAL"),
                ) if failed]
                if blockers:
                    rows.append(_skipped(entry, lane, size, blockers))
                else:
                    pending[intent] = size, unit_risk, size * entry.planned_entry * (1 + entry.buy_bps / 10_000)
    sizes = {lane: Counter(row["status"] for row in rows if row["lane"] == lane) for lane in (ANCHOR, SELECTED)}
    unavailable = {lane: counts["NOT_AVAILABLE"] + counts["UNKNOWN"] for lane, counts in sizes.items()}
    canonical = json.dumps(asdict(budget), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return {"status": "MEASURED" if rows and not any(unavailable.values()) else "NOT_AVAILABLE",
            "rows": rows, "counts": {lane: dict(counts) for lane, counts in sizes.items()},
            "entry_deviation_rate": {lane: counts["SKIPPED"] / len(tape) if tape and not unavailable[lane] else None
                                     for lane, counts in sizes.items()},
            "risk_budget_sha256": hashlib.sha256(canonical).hexdigest(), "requested_intents": len(tape)}

