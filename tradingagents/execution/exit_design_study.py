"""Run the preregistered C5 exit study against immutable inputs, offline."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from functools import cache
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import NormalDist, fmean, stdev, variance
from tempfile import TemporaryDirectory
from typing import Any, Mapping
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_bytes, atomic_write_json
from tradingagents.charting.bars import instant
from tradingagents.dataflows.minute_store import load_minute_bars
from tradingagents.decision_provenance import research_origin
from tradingagents.research_calendar import RESEARCH_CALENDAR_VERSION, research_sessions
from tradingagents.scheduled.strategy_research_sources import _decision
from tradingagents.schemas.decision import DecisionRating

from .autotrader_replay import (
    BENCHMARKS,
    KR_DOMESTIC_EQUITY_ETF,
    PURE_RULES,
    BarsLoader,
    _PreparedRuns,
    _ReplayStudy,
    _code_revision,
    _copy_runs,
    _net_sale_factor,
    _replay_ticker,
    _session_close_mark,
    archived_bars_loader,
    replay_autotrader,
)
from .exit_design_plan import (
    ATR_SESSIONS,
    EVALUATION_START,
    EXIT_DESIGNS,
    MIN_SHARPE_SESSIONS,
    SHARPE_TIE_DECIMALS,
    TRAIN_END,
    TRAIN_START,
    ExitDesign,
)
from .minute_replay import MIN_COVERAGE, MinuteBarsLoader, MinuteReplay, _reason_category
from .prism_autotrader import MARKET_ZONES, AutotraderPolicy, policy_payload, whole_share_quantity

SCHEMA = "tradingagents.exit-design-study/v1"
PREREGISTRATION = ("d54c5db7a9a83e12df0004b2ad142c0904bdc57a", "6e9031d1eb9f4174fc62ab067170ba704267750c")
GRID = tuple({"key": design.key, **asdict(design)} for design in EXIT_DESIGNS)
_DAILY_EVIDENCE = "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY"
_NORMAL = NormalDist()
_EULER_GAMMA = 0.5772156649015329
_ONE_MICROSECOND = timedelta(microseconds=1)
_ARCHIVED_RATINGS = {rating.value for rating in DecisionRating} | {"REDUCE", "AVOID", "RESEARCH", "REVIEW"}

Session = tuple[date, datetime, datetime]


def _digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


GRID_SHA256 = _digest(GRID)


def deflated_sharpe_ratio(
    sharpe: float, trial_variance: float, trials: int, observations: int, skew: float, kurtosis: float,
) -> float | None:
    """Bailey and López de Prado (2014), eqs. 1–2, in nonannualized units."""
    if (trials < 2 or observations < MIN_SHARPE_SESSIONS or trial_variance < 0
            or not all(math.isfinite(value) for value in (sharpe, trial_variance, skew, kurtosis))):
        return None
    expected_max = math.sqrt(trial_variance) * (
        (1 - _EULER_GAMMA) * _NORMAL.inv_cdf(1 - 1 / trials)
        + _EULER_GAMMA * _NORMAL.inv_cdf(1 - 1 / (trials * math.e))
    )
    sampling_variance = 1 - skew * sharpe + (kurtosis - 1) * sharpe ** 2 / 4
    if sampling_variance <= 0:
        return None
    return _NORMAL.cdf((sharpe - expected_max) * math.sqrt((observations - 1) / sampling_variance))


@dataclass
class _ArchiveInventory:
    market: str
    manifests: list[tuple[datetime, str, str]] = field(default_factory=list)
    judgments: list[tuple[str, datetime, datetime, str]] = field(default_factory=list)

    def observe(self, manifest: dict, folder: str, raw: bytes) -> None:
        begin, end = (instant(manifest.get(key)) for key in ("started_at", "finished_at"))
        if (manifest.get("run_id") != folder or begin is None or end is None or begin > end
                or manifest.get("status") not in ("success", "partial_failure", "partial", "degraded")):
            return
        self.manifests.append((end, folder, hashlib.sha256(raw).hexdigest()))
        rows = manifest.get("tickers")
        recovery = manifest.get("research_recovery")
        if not isinstance(rows, list) or (isinstance(recovery, dict) and recovery.get("finalization_only") is True):
            return
        zone = ZoneInfo(MARKET_ZONES[self.market])
        for row in rows:
            if not isinstance(row, dict) or research_origin(manifest, row)[0] != "full":
                continue
            started, finished = (instant(row.get(key)) for key in ("started_at", "finished_at"))
            ticker = _replay_ticker(row.get("ticker"), self.market)
            if not ticker or started is None or finished is None or not begin <= started <= finished <= end:
                continue
            decision = _decision(row)
            flags, metrics = row.get("quality_flags") or [], row.get("metrics") or {}
            if (not isinstance(decision, dict) or not isinstance(decision.get("rating"), str)
                    or decision["rating"] not in _ARCHIVED_RATINGS or not isinstance(flags, (list, str))
                    or "decision_unvalidated" in flags or not isinstance(metrics, dict) or metrics.get("llm_fallback_calls")):
                continue
            try:
                reference = date.fromisoformat(row.get("trade_date"))
                digest = _digest(decision)
            except (ValueError, TypeError):
                continue
            if reference <= finished.astimezone(zone).date():
                self.judgments.append((ticker, finished, end, digest))

    def coverage(self, start: date, end: date) -> dict[str, Any]:
        zone = ZoneInfo(MARKET_ZONES[self.market])
        reports = {folder: finished.astimezone(zone).date() for finished, folder, _ in self.manifests
                   if start <= finished.astimezone(zone).date() <= end}
        original = defaultdict(list)
        for ticker, finished, published, digest in self.judgments:
            day, publish_day = finished.astimezone(zone).date(), published.astimezone(zone).date()
            if start <= day <= publish_day <= end:
                original[ticker, finished].append(digest)
        unique = [stamp.astimezone(zone).date() for (_, stamp), hashes in original.items() if len(set(hashes)) == 1]
        return {
            "archive_runs": _observed_range(reports.values()),
            "original_judgments": _observed_range(unique),
            "duplicate_judgment_rows": sum(len(hashes) - 1 for hashes in original.values()),
            "conflicting_judgment_keys": len(original) - len(unique),
        }


def _observed_range(days) -> dict[str, Any]:
    dates = list(days)
    return {"count": len(dates), "first": min(dates).isoformat() if dates else None,
            "last": max(dates).isoformat() if dates else None}


def _covered_sessions(
    sessions: list[Session], receipts: list[dict], market: str, start: date, ttl: timedelta,
) -> set[date]:
    zone = ZoneInfo(MARKET_ZONES[market])
    finished = sorted(
        stamp for row in receipts if row["status"] in ("success", "partial_failure")
        and (stamp := instant(row["finished_at"])) is not None and stamp.astimezone(zone).date() >= start
    )
    covered = set()
    for day, opened, _ in sessions:
        index = bisect_left(finished, opened)
        if index and opened - _ONE_MICROSECOND - finished[index - 1] <= ttl:
            covered.add(day)
    return covered


def _minute_mode(root: Path | None, market: str, days: list[date]) -> frozenset[date]:
    if root is None:
        return frozenset()
    return frozenset(day for day in days if (root / market / day.isoformat()).is_dir())


def _benchmark(
    market: str, sessions: list[Session], capital: float, policy: AutotraderPolicy,
    bars_loader: BarsLoader, minute_loader: MinuteBarsLoader | None,
) -> dict[str, Any]:
    ticker = BENCHMARKS[market]
    instrument = KR_DOMESTIC_EQUITY_ETF if (market, ticker) == ("KR", "069500") else "stock"
    cost_fields = {}
    if instrument == KR_DOMESTIC_EQUITY_ETF:
        cost_fields = {
            "legacy_stock_sell_tax_net_return_pct": None,
            "cost_profile": {"instrument": instrument, "sell_tax_bps": 0.0,
                             "slippage_bps": policy.slippage_bps, "fee_bps": policy.fee_bps},
            "cost_basis": "KRX/삼성자산운용 공식 안내(제공 자료, 이번 작업에서 재조회하지 않음)",
        }
    if not sessions:
        return {"ticker": ticker, "net_return_pct": None, "status": "NO_OBSERVED_SESSIONS", **cost_fields}
    bars = bars_loader(market, ticker, sessions[0][0], sessions[-1][0])
    minute = MinuteReplay(market, minute_loader) if minute_loader else None
    closes = []
    entry_price = None
    entry_at = None
    for index, (day, opened, closed) in enumerate(sessions):
        bar = bars.get(day)
        if minute:
            minute.start_session(day, opened, closed)
        if index == 0:
            if minute and minute.uses_minute(ticker):
                for at in sorted(minute.checks):
                    if (observed := minute.observation(ticker, at)) is not None:
                        if (filled := minute.fill(ticker, "BUY", observed, at)) is not None:
                            entry_price, entry_at = filled
                            break
            elif bar:
                entry_price, entry_at = bar.open, opened + timedelta(minutes=1)
        closes.append(_session_close_mark(minute, ticker, bar))
        if minute:
            minute.finish_session()
    status = "MEASURED"
    net, quantity = None, None
    if entry_price is None or closes[-1] is None:
        status = "MISSING_ENDPOINT_PRICE"
    else:
        unit_cost = entry_price * (1 + policy.slippage_bps / 10_000) * (1 + policy.fee_bps / 10_000)
        quantity = whole_share_quantity(capital, unit_cost)
        if quantity > 0:
            sale_notional, entry_cost = quantity * closes[-1], quantity * unit_cost
            proceeds = sale_notional * _net_sale_factor(policy, market, instrument=instrument)
            net = (proceeds - entry_cost) / capital * 100
            if instrument == KR_DOMESTIC_EQUITY_ETF:
                legacy_proceeds = sale_notional * _net_sale_factor(policy, market)
                cost_fields["legacy_stock_sell_tax_net_return_pct"] = (legacy_proceeds - entry_cost) / capital * 100
                status = "COST_ASSUMPTION_UNVERIFIED"
        else:
            status = "INSUFFICIENT_CAPITAL"
    coverage = minute.coverage() if minute else None
    evidence = _report_evidence(coverage)
    return {"ticker": ticker, "status": status, "net_return_pct": net, "quantity": quantity,
            "entry_at": entry_at.isoformat() if entry_at else None, "raw_entry_price": entry_price,
            "last_close": closes[-1], "sessions_with_close": sum(close is not None for close in closes),
            "evidence_class": evidence, "minute_input_sha256": _digest(minute.inputs) if minute else None,
            **cost_fields}


def _report_evidence(coverage: Mapping | None) -> str:
    if not coverage or coverage["ticker_sessions"] == coverage["daily_fallback_ticker_sessions"]:
        return _DAILY_EVIDENCE
    if coverage["ratio"] is not None and coverage["ratio"] >= MIN_COVERAGE:
        return "MINUTE_REPLAY_RESEARCH_ONLY"
    return "MINUTE_PARTIAL_RESEARCH_ONLY"


def _study_lane(replay: Mapping, sessions: list[Session], market: str, *, control: bool) -> dict[str, Any]:
    capital = replay["initial_capital"]
    valuation = replay["study_valuation"]
    curve = valuation["equity_curve"]
    net_equity = curve[-1]["liquidated_equity"]
    open_positions = [{**position, "current_price": curve[-1]["mark_prices"].get(position["ticker"])}
                      for position in replay["open_positions"]]
    trades = replay["trades"]
    entries = len(trades) + len(open_positions)
    status = "MEASURED"
    if valuation["missing_atr"]:
        status = "MISSING_ENTRY_ATR"
    elif not entries:
        status = "NO_CONTROL_ENTRIES" if control else "NO_ENTRIES"
    elif net_equity is None:
        status = "MISSING_TERMINAL_MARK"
    profit = [float(trade["net_pnl"]) for trade in trades if trade["net_pnl"] > 0]
    loss = [-float(trade["net_pnl"]) for trade in trades if trade["net_pnl"] < 0]
    returns = []
    previous = capital
    for index, row in enumerate(curve):
        equity = net_equity if index == len(curve) - 1 else row["equity"]
        returns.append(equity / previous - 1 if equity is not None and previous else None)
        previous = equity
    net = (net_equity / capital - 1) * 100 if status == "MEASURED" else None
    exposures = [row["exposure"] for row in curve]
    exposure = fmean(exposures) if status == "MEASURED" and None not in exposures else None
    coverage = replay.get("minute_coverage")
    evidence = _report_evidence(coverage)
    exits = defaultdict(lambda: {"count": 0, "net_pnl": 0.0})
    index_by_day = {day: index for index, (day, _, _) in enumerate(sessions)}
    zone = ZoneInfo(MARKET_ZONES[market])
    early_stops = 0
    for trade in trades:
        opened, closed = (instant(trade[field]).astimezone(zone).date() for field in ("opened_at", "closed_at"))
        held = index_by_day[closed] - index_by_day[opened]
        trade["holding_sessions"] = held
        reason = _reason_category(trade["exit_reason"])
        # Keep the two explicit report vetoes visible without mixing them with price stops.
        if reason == "AI 리스크 청산":
            reason = trade["exit_reason"]
        exits[reason]["count"] += 1
        exits[reason]["net_pnl"] += trade["net_pnl"]
        if held < 3 and reason in {"손절가 도달", "절대 손절 한도 도달"}:
            early_stops += 1
    return {
        "status": status, "evidence_class": evidence, "net_return_pct": net,
        "exposure_adjusted_return_pct": net / exposure if net is not None and exposure else None,
        "mean_exposure_pct": exposure * 100 if exposure is not None else None,
        "payoff_ratio": fmean(profit) / fmean(loss) if profit and loss and status == "MEASURED" else None,
        "profit_factor": math.fsum(profit) / math.fsum(loss) if loss and status == "MEASURED" else None,
        "win_rate_pct": len(profit) / len(trades) * 100 if trades and status == "MEASURED" else None,
        "early_price_stop_exits": early_stops if status == "MEASURED" else None,
        "exit_reasons": dict(sorted(exits.items())) if status == "MEASURED" else {},
        "entries": entries, "closed_trades": len(trades), "costs_paid": replay["costs_paid"], "open_positions": open_positions,
        "trades": trades, "equity_curve": curve, "daily_net_returns": returns if status == "MEASURED" else [],
        "missing_entry_atr": valuation["missing_atr"], "minute_coverage": coverage,
        "minute_input_sha256": _digest(replay["experiment_manifest"]["minute_price_inputs"]) if coverage else None,
        "corporate_action_flags": replay["price_basis"]["suspected_corporate_actions"],
        "pending_entry_outcomes": replay["pending_entry_outcomes"],
    }


def _select(lanes: list[dict[str, Any]]) -> dict[str, Any]:
    ratios = []
    unscored = {}
    for lane in lanes:
        returns = lane["daily_net_returns"]
        if lane["status"] != "MEASURED":
            unscored[lane["key"]] = lane["status"]
        elif len(returns) < MIN_SHARPE_SESSIONS or None in returns:
            unscored[lane["key"]] = "INCOMPLETE_DAILY_RETURNS"
        else:
            deviation = stdev(returns)
            ratio = fmean(returns) / deviation if deviation else None
            if ratio is None or not math.isfinite(ratio):
                unscored[lane["key"]] = "UNDEFINED_SHARPE"
            else:
                ratios.append(ratio)
    if unscored:
        return {"status": "INSUFFICIENT_TRAINING_EVIDENCE", "selected": None, "dsr": None, "unscored": unscored}
    winner = max(range(len(ratios)), key=lambda index: round(ratios[index], SHARPE_TIE_DECIMALS))
    sample = lanes[winner]["daily_net_returns"]
    centered = [ret - fmean(sample) for ret in sample]
    scale = math.sqrt(fmean(ret ** 2 for ret in centered))
    moments = [ret / scale for ret in centered]
    skew = fmean(ret ** 3 for ret in moments)
    kurtosis = fmean(ret ** 4 for ret in moments)
    trial_variance = variance(ratios)
    return {"status": "SELECTED", "selected": EXIT_DESIGNS[winner].key,
            "dsr": deflated_sharpe_ratio(ratios[winner], trial_variance, len(ratios), len(sample), skew, kurtosis),
            "dsr_inputs": {"trial_variance": trial_variance, "trials": len(ratios), "observations": len(sample),
                           "skewness": skew, "pearson_kurtosis": kurtosis}}


def _fold(
    *, archive: Path, prepared: _PreparedRuns, inventory: _ArchiveInventory, market: str, start: date, end: date,
    sessions: list[Session], bars: BarsLoader, minute_root: Path | None, minute_loader: MinuteBarsLoader | None,
    policy: AutotraderPolicy, scratch: Path, revision: Mapping, controls: bool,
) -> dict[str, Any]:
    requested = [slot for slot in sessions if start <= slot[0] <= end]
    reports = _covered_sessions(requested, prepared.receipts, market, start, timedelta(hours=policy.session_entry_ttl_hours))
    first_report = min(reports, default=None)
    observed = [slot for slot in requested if first_report is not None and slot[0] >= first_report]
    days = [day for day, _, _ in observed]
    minute_days = _minute_mode(minute_root, market, days)
    prices = "minute" if minute_days else "daily"
    coverage = {
        **inventory.coverage(start, end), "requested_sessions": len(requested),
        "first_observed_session": days[0].isoformat() if days else None,
        "last_observed_session": max(reports).isoformat() if reports else None,
        "sessions_with_preopen_report": len(reports), "measurement_sessions": len(days),
        "sessions_without_preopen_report": [day.isoformat() for day in days if day not in reports],
    }

    def run_lane(design: ExitDesign | None, path: Path) -> dict[str, Any]:
        if not observed:
            return {"status": "NO_OBSERVED_SESSIONS", "evidence_class": None, "daily_net_returns": [],
                    "net_return_pct": None, "exit_reasons": {}}
        replay = replay_autotrader(
            archive, market, start, end, sessions=observed, bars_loader=bars, reports_at_open=True,
            policy=policy, price_mode=prices, minute_bars_loader=minute_loader, work_dir=path,
            entry_mode=PURE_RULES if design is None else "llm_gate",
            _study=_ReplayStudy(prepared, design, revision, minute_days),
        )
        return _study_lane(replay, observed, market, control=design is None)

    lanes = [dict(key=design.key, **run_lane(design, scratch / str(index))) for index, design in enumerate(EXIT_DESIGNS)]
    result = {
        "coverage": coverage, "price_mode": prices if observed else None,
        "sessions_sha256": _digest([[value.isoformat() for value in session] for session in observed]),
    }
    if not controls:
        return {**result, "selection": _select(lanes), "training_replays_sha256": _digest(lanes),
                "minute_inputs_sha256": _digest([row.get("minute_input_sha256") for row in lanes]) if minute_days else None}
    capital = policy.kr_initial_capital if market == "KR" else policy.us_initial_capital
    control = run_lane(None, scratch / PURE_RULES)
    benchmark = _benchmark(market, observed, capital, policy, bars, minute_loader if minute_days else None)
    benchmark_status = benchmark["status"]
    for row in lanes:
        for name, baseline in (("c4", control), ("benchmark", benchmark)):
            left, right = row["net_return_pct"], baseline["net_return_pct"]
            row[f"excess_vs_{name}_pct_points"] = left - right if left is not None and right is not None else None
        row["benchmark_cost_status"] = benchmark_status
        row["excess_status"] = (
            "COST_ASSUMPTION_UNVERIFIED" if benchmark_status != "MEASURED" else
            "MEASURED" if row["excess_vs_benchmark_pct_points"] is not None else "NOT_AVAILABLE"
        )
    return {
        **result, "lanes": lanes, "pure_rules": control, "benchmark": benchmark,
        "minute_inputs_sha256": _digest([row.get("minute_input_sha256") for row in [*lanes, control, benchmark]])
        if minute_days else None,
    }


def run_exit_design_study(
    archive: Path, market: str, evaluation_end: date, as_of: datetime, *, daily_bars: Path,
    output_dir: Path, minute_root: Path | None = None,
) -> dict[str, Any]:
    """Freeze the training choice before the holdout replays. All inputs are local."""
    market = market.upper()
    if market not in MARKET_ZONES or instant(as_of) is None or evaluation_end < EVALUATION_START:
        raise ValueError("A market, aware cutoff and evaluation end on or after 2026-11-01 are required.")
    zone = ZoneInfo(MARKET_ZONES[market])
    sessions = research_sessions(market, TRAIN_START, evaluation_end)
    if evaluation_end > as_of.astimezone(zone).date() or sessions[-1][2] > as_of:
        raise ValueError("The cutoff precedes the requested period or its final regular close.")
    archive, daily_bars, output_dir = (Path(path).resolve() for path in (archive, daily_bars, output_dir))
    minute_root = Path(minute_root).resolve() if minute_root is not None else None
    roots = [archive]
    if minute_root:
        roots.append(minute_root)
    if (any(output_dir.is_relative_to(root) for root in roots)
            or daily_bars in (output_dir / "exit_design_study.json", output_dir / "exit_design_study_ko.md")):
        raise ValueError("Use a new output directory outside the input roots.")
    if not archive.is_dir() or (minute_root and not minute_root.is_dir()):
        raise ValueError("Archive and supplied minute root must be existing directories.")
    raw_daily = daily_bars.read_bytes()
    bars = archived_bars_loader(daily_bars, market, raw=raw_daily)
    minute_loader = cache(lambda m, t, d: tuple(load_minute_bars(minute_root, m, t, d))) if minute_root else None
    revision = _code_revision(checkout_only=True)
    policy = AutotraderPolicy()
    inventory = _ArchiveInventory(market)
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="c5-", dir=output_dir) as temp:
        scratch = Path(temp)
        snapshot = scratch / "source"
        receipts = _copy_runs(
            archive, snapshot, market, TRAIN_START, evaluation_end, before=as_of + _ONE_MICROSECOND,
            inspect_manifest=inventory.observe,
        )
        copied_ids = {row["run_id"] for row in receipts}
        lineage_hashes = {
            path.relative_to(snapshot).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for manifest in sorted((snapshot / "runs").glob("*/*/run.json"))
            if manifest.parent.name not in copied_ids
            for path in (manifest, manifest.parent / "portfolio-private" / "portfolio_candidates.json") if path.is_file()
        }
        prepared = _PreparedRuns(snapshot, receipts)
        inputs = dict(archive=archive, prepared=prepared, inventory=inventory, market=market, sessions=sessions,
                      bars=bars, minute_root=minute_root, minute_loader=minute_loader, policy=policy, revision=revision)
        training = _fold(start=TRAIN_START, end=TRAIN_END, scratch=scratch / "train", controls=False, **inputs)
        evaluation = _fold(start=EVALUATION_START, end=evaluation_end, scratch=scratch / "eval", controls=True, **inputs)
    evaluation["selected"] = training["selection"]["selected"]
    result = {
        "schema": SCHEMA, **revision, "preregistration_commits": PREREGISTRATION,
        "grid": GRID, "grid_sha256": GRID_SHA256,
        "input_hashes": {
            "daily_file_sha256": hashlib.sha256(raw_daily).hexdigest(),
            "archive_manifest_sha256": _digest([(stamp.isoformat(), folder, digest)
                                               for stamp, folder, digest in inventory.manifests]),
            "replay_sources_sha256": _digest(receipts), "lineage_sha256": _digest(lineage_hashes),
            "training_minute_inputs_sha256": training["minute_inputs_sha256"],
            "evaluation_minute_inputs_sha256": evaluation["minute_inputs_sha256"],
        },
        "parameters": {
            "market": market, "train_start": TRAIN_START.isoformat(), "train_end": TRAIN_END.isoformat(),
            "evaluation_start": EVALUATION_START.isoformat(), "evaluation_end": evaluation_end.isoformat(),
            "as_of": as_of.isoformat(), "calendar_version": RESEARCH_CALENDAR_VERSION,
            "report_cutoff": "before_open", "entry_mode": "llm_gate", "policy": policy_payload(policy),
            "archive": str(archive), "daily_bars": str(daily_bars), "minute_root": str(minute_root) if minute_root else None,
            "price_basis": "unadjusted", "atr_sessions": ATR_SESSIONS, "sharpe_tie_decimals": SHARPE_TIE_DECIMALS,
            "minimum_sharpe_sessions": MIN_SHARPE_SESSIONS, "training_metric": "unannualized_net_daily_sharpe",
            "source_stale_since": os.environ.get("TRADINGAGENTS_SOURCE_STALE_SINCE") or None,
        },
        "training": training, "evaluation": evaluation,
    }
    atomic_write_json(output_dir / "exit_design_study.json", result)
    atomic_write_bytes(output_dir / "exit_design_study_ko.md", _report(result).encode("utf-8"))
    return result


def _report(result: dict[str, Any]) -> str:
    evaluation = result["evaluation"]
    selection = result["training"]["selection"]

    def fmt(value: float | None) -> str:
        return f"{value:.4f}" if value is not None else "측정 불가"

    lines = [
        "# C5 청산 설계 재현", "",
        f"학습 선택은 `{selection['selected'] or selection['status']}`이며 학습 DSR은 {fmt(selection['dsr'])}이다.",
        "평가 조합은 사전등록 순서대로 나열했다. 선택 플래그는 학습 결과에서 가져왔다.", "",
    ]
    for title, fold in (("학습", result["training"]), ("평가", evaluation)):
        coverage = fold["coverage"]
        lines.extend([
            f"## {title} 자료 관측", "",
            f"- 요청 {coverage['requested_sessions']}세션 중 개장 전 보고서 관측 {coverage['sessions_with_preopen_report']}세션. "
            f"관측 시작 {coverage['first_observed_session'] or '없음'}, 끝 {coverage['last_observed_session'] or '없음'}. "
            f"측정 구간 {coverage['measurement_sessions']}세션.",
        ])
        for label, name in (("완료 원장", "archive_runs"), ("확인 원판단", "original_judgments")):
            info = coverage[name]
            lines.append(f"- {label} {info['count']}건. 최초 {info['first'] or '없음'}, 최종 {info['last'] or '없음'}.")
        lines.append("")
    lines.extend([
        "## 평가 성과", "",
        f"ETF `{evaluation['benchmark']['ticker']}` 비용 차감 수익률(%) {fmt(evaluation['benchmark']['net_return_pct'])} "
        f"(`{evaluation['benchmark']['status']}`).", "",
        "| 조합 | 선택 | 상태 | 가격 근거 | 순수익 % | 노출 보정 % | 평균 손익비 | 이익계수 | 승률 % | 첫 3세션 손절 | C4 대비 %p | ETF 대비 %p | 청산 사유별 건수 |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    for lane in [*evaluation["lanes"], {"key": "C4 pure_rules", **evaluation["pure_rules"]}]:
        reasons = ", ".join(f"{name} {row['count']}" for name, row in lane["exit_reasons"].items()) or "—"
        metrics = [fmt(lane.get(key)) for key in ("net_return_pct", "exposure_adjusted_return_pct", "payoff_ratio",
                   "profit_factor", "win_rate_pct")]
        values = [lane["key"], "✓" if lane["key"] == evaluation["selected"] else "", lane["status"],
                  lane["evidence_class"] or "—", *metrics, str(lane.get("early_price_stop_exits", "—")),
                  fmt(lane.get("excess_vs_c4_pct_points")), fmt(lane.get("excess_vs_benchmark_pct_points")), reasons]
        lines.append("| " + " | ".join(values) + " |")
    provenance = {key: result[key] for key in ("code_revision", "code_revision_dirty", "preregistration_commits",
                                               "grid_sha256", "input_hashes", "parameters")}
    lines.extend(["", "## 재현 기록", "", "```json", json.dumps(provenance, ensure_ascii=False, indent=2), "```", ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--market", choices=tuple(MARKET_ZONES), default="KR")
    parser.add_argument("--evaluation-end", type=date.fromisoformat, required=True)
    parser.add_argument("--as-of", type=datetime.fromisoformat, required=True)
    parser.add_argument("--daily-bars", type=Path, required=True)
    parser.add_argument("--minute-root", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = vars(parser.parse_args(argv))
    run_exit_design_study(**args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
