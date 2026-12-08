"""When may a strategy lane manage real money? A benchmark-first promotion gate.

The rule comes from the external benchmark review (PRISM-INSIGHT's public
record trailed KOSPI by about 68 points in its second season; long-horizon
studies find LLM strategies trail buy-and-hold in bull markets). A lane earns a
real-money "satellite" allocation only when its own record, net of costs,
beats holding the index ETF over enough sessions and enough sizeable trades,
without a deeper drawdown than the ETF.

How large the satellite is, and which account holds the index core (ISA,
pension, general), are the investor's decisions. They are inputs here, never
defaults: with no steps configured the gate still says whether the lane
qualifies, and says that the allocation is not set.

The default criteria also require positive exposure-adjusted excess return,
at least 40 qualifying closed trades, a stop-exit share within the cap, and
a PASS verdict from the C1 signal audit.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
from typing import Any, Mapping

# Reports retain the v1 label. The criteria fields identify the stricter gate.
PROMOTION_SCHEMA = "tradingagents.satellite-promotion/v1"
_SIGNAL_MARKETS = ("KR", "US")
_SIGNAL_VERDICTS = ("PASS", "FAIL", "INCONCLUSIVE")

# Labels emitted by prism_autotrader.risk_exit_reason, plus canonical exit codes.
_STOP_EXIT_CODES = ("STOP_LOSS", "STOP", "INITIAL_STOP")
_STOP_EXIT_LABEL = "AI 리스크 청산 (STOP_LOSS)"
_STOP_EXIT_PREFIXES = ("손절가 도달 (", "절대 손절 한도 도달 (")
# BREAKEVEN_STOP and TRAILING_STOP protect a position that already earned its breakeven R.
_NON_STOP_EXIT_CODES = ("TARGET", "BREAKEVEN_STOP", "TRAILING_STOP")
_NON_STOP_EXIT_LABELS = ("AI 리스크 청산 (EXIT)", "주도주 본전 보호선 이탈")
_NON_STOP_EXIT_PREFIXES = ("목표가 달성 (", "주도주 고점 대비 -")
_LOSING_TIME_EXIT = re.compile(r"[0-9]+일 보유 손실 시간청산 \(")


def _finite_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True)
class PromotionCriteria:
    min_sessions: int = 63  # about three months of trading days
    min_closed_trades: int = 40
    min_trade_nav_pct: float = 1.0  # a closed trade counts only if it used at least this share of capital
    min_excess_return_pct: float = 0.0  # lane return minus ETF return, both net of costs
    # A lane that beats a falling index while sitting in cash has shown nothing: it must also make money
    # in absolute terms, win more than it loses, and keep its drawdown no deeper than the index diluted
    # by the share of capital the lane actually had invested (cash alone would have bought that).
    min_total_return_pct: float = 0.0  # absolute net return must exceed this
    min_profit_factor: float = 1.15  # gross profit / gross loss over every closed trade
    require_exposure_adjusted_drawdown: bool = True
    require_drawdown_not_worse: bool = True
    require_forward_record: bool = True  # kept for old criteria files; replays can never promote, with or without it
    # Investor decisions, deliberately empty by default.
    satellite_steps_pct: tuple[float, ...] = ()
    core_account: str = ""
    require_exposure_adjusted_excess: bool = True
    # Owner decision 2026-12-03: +1.5%p over the exposure-diluted index for the first satellite step.
    # Later steps are expected to raise it (+2.0%p, then +2.5%p); see Docs/benchmark_lanes_promotion_ko.md.
    min_exposure_adjusted_excess_pct: float = 1.5
    max_stop_exit_share_pct: float | None = 60.0
    required_signal_verdict: str | None = "PASS"

    def __post_init__(self) -> None:
        if self.min_sessions < 1 or self.min_closed_trades < 0:
            raise ValueError("min_sessions must be positive and min_closed_trades non-negative")
        if not isinstance(self.require_exposure_adjusted_excess, bool):
            raise ValueError("require_exposure_adjusted_excess must be a boolean")
        if not _finite_number(self.min_exposure_adjusted_excess_pct):
            raise ValueError("min_exposure_adjusted_excess_pct must be finite")
        stop_limit = self.max_stop_exit_share_pct
        if stop_limit is not None and (not _finite_number(stop_limit) or not 0 <= stop_limit <= 100):
            raise ValueError("max_stop_exit_share_pct must be in [0, 100] or None")
        if self.required_signal_verdict is not None and self.required_signal_verdict not in _SIGNAL_VERDICTS:
            raise ValueError("required_signal_verdict must be PASS, FAIL, INCONCLUSIVE, or None")
        steps = tuple(float(s) for s in self.satellite_steps_pct)
        if any(not 0.0 < s <= 100.0 for s in steps) or list(steps) != sorted(steps):
            raise ValueError("satellite_steps_pct must be increasing percentages in (0, 100]")
        object.__setattr__(self, "satellite_steps_pct", steps)


def load_promotion_criteria(path: Path | None) -> PromotionCriteria:
    """Read flat JSON criteria, including older v1 files, with defaults for omitted fields."""
    if path is None or not Path(path).is_file():
        return PromotionCriteria()
    raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        return PromotionCriteria()
    allowed = {f.name for f in fields(PromotionCriteria)}
    values = {k: v for k, v in raw.items() if k in allowed}
    if "satellite_steps_pct" in values:
        values["satellite_steps_pct"] = tuple(values["satellite_steps_pct"] or ())
    return PromotionCriteria(**values)


@dataclass(frozen=True)
class LaneRecord:
    name: str
    evidence: str  # "forward" | "replay"
    sessions: int
    initial_capital: float
    total_return_pct: float
    max_drawdown_pct: float | None  # negative number, e.g. -12.5
    benchmark_ticker: str
    benchmark_return_pct: float | None
    benchmark_max_drawdown_pct: float | None
    trade_notionals: tuple[float, ...] = field(default_factory=tuple)
    trade_net_pnls: tuple[float, ...] = field(default_factory=tuple)  # net of costs, one per closed trade
    average_exposure_pct: float | None = None  # mean share of equity invested at each session close
    trades_complete: bool = True  # False when only a truncated list of closed trades was available
    trade_exit_reasons: tuple[str | None, ...] = ()  # one per closed trade
    market: str | None = None


def _average_exposure_pct(rows: Any) -> float | None:
    shares = []
    for row in rows or []:
        if not isinstance(row, Mapping):
            continue
        try:
            nav, positions = float(row.get("nav", row.get("equity"))), float(row.get("positions_value"))
        except (TypeError, ValueError):
            continue
        if math.isfinite(nav) and math.isfinite(positions) and nav > 0:
            shares.append(max(0.0, min(1.0, positions / nav)))
    return round(sum(shares) / len(shares) * 100.0, 3) if shares else None


def lane_record_from_replay(summary: Mapping[str, Any], *, name: str | None = None) -> LaneRecord:
    bench = summary.get("benchmark") or {}
    trades = summary.get("trades") or []
    closed = summary.get("closed_trades")
    # The more conservative of the marked and the liquidated end value: open positions still owe a sale.
    returns = [float(v) for v in (summary.get("total_return_pct"), summary.get("liquidated_total_return_pct"))
               if v is not None]
    return LaneRecord(
        name=name or str((summary.get("policy") or {}).get("entry_mode") or "llm_gate"),
        evidence="replay",
        sessions=int((summary.get("period") or {}).get("sessions") or 0),
        initial_capital=float(summary.get("initial_capital") or 0.0),
        total_return_pct=min(returns, default=0.0) if all(map(math.isfinite, returns)) else math.nan,
        max_drawdown_pct=float(summary.get("max_drawdown_pct") or 0.0),
        benchmark_ticker=str(bench.get("ticker") or ""),
        benchmark_return_pct=None if bench.get("total_return_pct") is None else float(bench["total_return_pct"]),
        benchmark_max_drawdown_pct=None if bench.get("max_drawdown_pct") is None else float(bench["max_drawdown_pct"]),
        trade_notionals=tuple(float(t["quantity"]) * float(t["buy_price"]) for t in trades),
        trade_net_pnls=tuple(float(t.get("net_pnl") or 0.0) for t in trades),
        average_exposure_pct=None if summary.get("average_exposure_pct") is None else float(summary["average_exposure_pct"]),
        trade_exit_reasons=tuple(t.get("exit_reason") for t in trades),
        trades_complete=closed is None or len(trades) == closed,
        market=summary.get("market"),
    )


def _distinct_sessions(curve: Any) -> int:
    """Trading days in a forward curve: one per dated row, never one per row.

    Repeated dates must not inflate the 63-session requirement, and rows with no
    date cannot be counted as evidence of a trading day at all.
    """
    days = {str(row.get("session_date") or "").strip() for row in curve if isinstance(row, Mapping)}
    days.discard("")
    return len(days)


def lane_record_from_metrics(
    metrics: Mapping[str, Any],
    *,
    benchmark_ticker: str,
    benchmark_return_pct: float | None,
    benchmark_max_drawdown_pct: float | None,
    trades: list[Mapping[str, Any]] | None = None,
    name: str = "forward",
) -> LaneRecord:
    """Adapt :func:`prism_autotrader.compute_performance_metrics` output (a forward shadow record).

    Pass every closed trade as ``trades``. The metrics retain only the latest 50 in ``recent_trades``.
    Compare the selected list with the reported count when available.
    """
    rows = trades if trades is not None else list(metrics.get("recent_trades") or [])
    try:
        closed = int(metrics.get("closed_trades"))
    except (TypeError, ValueError):
        closed = None
    complete = len(rows) == closed if closed is not None else trades is not None
    return LaneRecord(
        name=name,
        evidence="forward",
        sessions=_distinct_sessions(metrics.get("equity_curve") or []),
        initial_capital=float(metrics.get("initial_capital") or 0.0),
        total_return_pct=float(metrics.get("season_return_pct") or 0.0),
        max_drawdown_pct=None if metrics.get("max_drawdown_pct") is None else float(metrics["max_drawdown_pct"]),
        benchmark_ticker=benchmark_ticker,
        benchmark_return_pct=benchmark_return_pct,
        benchmark_max_drawdown_pct=benchmark_max_drawdown_pct,
        trade_notionals=tuple(float(t["quantity"]) * float(t["buy_price"]) for t in rows),
        trade_net_pnls=tuple(float(t.get("net_pnl") or 0.0) for t in rows),
        average_exposure_pct=_average_exposure_pct(metrics.get("equity_curve")),
        trades_complete=complete,
        trade_exit_reasons=tuple(t.get("exit_reason") for t in rows),
        market=metrics.get("market"),
    )


def _stop_exit_share_pct(record: LaneRecord) -> float | None:
    reasons = record.trade_exit_reasons
    if not record.trades_complete or not reasons or len(reasons) != len(record.trade_notionals):
        return None

    stops = 0
    for reason in reasons:
        if not isinstance(reason, str):
            return None
        label = reason.strip()
        code = label.upper()
        if code in _STOP_EXIT_CODES or label == _STOP_EXIT_LABEL or label.startswith(_STOP_EXIT_PREFIXES):
            stops += 1
        elif not (code in _NON_STOP_EXIT_CODES or label in _NON_STOP_EXIT_LABELS
                  or label.startswith(_NON_STOP_EXIT_PREFIXES) or _LOSING_TIME_EXIT.match(label)):
            return None
    return 100.0 * stops / len(reasons)


def _read_signal_audit(path: Path | None) -> tuple[dict[str, Any], str | None]:
    audit = dict.fromkeys(("status", "market", "verdict", "schema", "as_of", "start", "end"))
    audit["status"] = "NOT_AVAILABLE"
    if path is None:
        return audit, None
    try:
        contents = Path(path).read_bytes()
    except FileNotFoundError:
        return audit, None
    except (OSError, ValueError):
        audit["status"] = "UNREADABLE"
        return audit, None

    audit["status"] = "UNREADABLE"
    digest = hashlib.sha256(contents).hexdigest()
    try:
        data = json.loads(contents)
    except (ValueError, RecursionError):
        return audit, digest
    if not isinstance(data, dict):
        return audit, digest

    audit["schema"] = data.get("schema")
    parameters = data.get("parameters")
    if not isinstance(parameters, dict):
        return audit, digest
    audit.update(as_of=parameters.get("as_of"), start=parameters.get("start"), end=parameters.get("end"))

    gate = data.get("gate")
    market = parameters.get("market")
    verdict = gate.get("verdict") if isinstance(gate, dict) else None
    if market in _SIGNAL_MARKETS and verdict in _SIGNAL_VERDICTS:
        audit.update(status="AVAILABLE", market=market, verdict=verdict)
    return audit, digest


@lru_cache(maxsize=1)
def _code_revision() -> dict[str, Any]:
    supplied = os.getenv("TRADINGAGENTS_SOURCE_SHA", "").strip()
    root = Path(__file__).resolve().parents[2]
    head, dirty, reason = None, None, None
    if not (root / ".git").exists():
        reason = "source checkout has no .git entry"
    else:
        try:
            result = subprocess.run(
                ["git", "--no-optional-locks", "status", "--branch", "--porcelain=v2", "--untracked-files=normal"],
                cwd=root, check=True, capture_output=True, encoding="utf-8", errors="replace", timeout=5,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            reason = f"git status: {type(exc).__name__}"
        else:
            lines = result.stdout.splitlines()
            prefix = "# branch.oid "
            head = next((line.removeprefix(prefix) for line in lines if line.startswith(prefix)), None)
            if not head or head == "(initial)":
                head = None
                reason = "git status: checkout HEAD unavailable"
            dirty = any(not line.startswith("#") for line in lines)

    if supplied and supplied != head:
        if head:
            reason = "TRADINGAGENTS_SOURCE_SHA differs from checkout HEAD"
        dirty = None
    return {"head": supplied or head, "dirty": dirty, "reason": reason}


def _input_hash(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def evaluate_satellite_promotion(
    record: LaneRecord,
    criteria: PromotionCriteria | None = None,
    *,
    current_satellite_pct: float = 0.0,
    signal_audit_path: Path | None = None,
) -> dict[str, Any]:
    """Evaluate the supplied record and optional C1 audit artifact for reporting."""
    criteria = criteria or PromotionCriteria()
    blockers: list[dict[str, Any]] = []

    def block(code: str, message: str, actual: Any, threshold: Any, *, status: str = "FAIL") -> None:
        blockers.append({"code": code, "message": message, "actual": actual, "threshold": threshold, "status": status})

    invalid: dict[str, str] = {}

    def checked(name: str, value: float | None, *, optional: bool = False) -> float | None:
        if (optional and value is None) or _finite_number(value):
            return value
        invalid[name] = repr(value)
        return None

    sessions = checked("sessions", record.sessions)
    capital = checked("initial_capital", record.initial_capital)
    total_return = checked("total_return_pct", record.total_return_pct)
    drawdown = checked("max_drawdown_pct", record.max_drawdown_pct, optional=True)
    benchmark_return = checked("benchmark_return_pct", record.benchmark_return_pct, optional=True)
    benchmark_drawdown = checked("benchmark_max_drawdown_pct", record.benchmark_max_drawdown_pct, optional=True)
    exposure = checked("average_exposure_pct", record.average_exposure_pct, optional=True)

    sized_trades = None
    bad_notional = next((repr(n) for n in record.trade_notionals if not _finite_number(n)), None)
    if bad_notional is not None:
        invalid["trade_notionals"] = bad_notional
    elif capital is not None:
        floor = capital * criteria.min_trade_nav_pct / 100.0
        sized_trades = sum(n >= floor for n in record.trade_notionals)

    profit_factor = None
    profit_factor_unbounded = False
    bad_pnl = next((repr(p) for p in record.trade_net_pnls if not _finite_number(p)), None)
    if bad_pnl is not None:
        invalid["trade_net_pnls"] = bad_pnl
    else:
        gains = checked("gross_profit", sum(p for p in record.trade_net_pnls if p > 0))
        losses = checked("gross_loss", -sum(p for p in record.trade_net_pnls if p < 0))
        if gains is not None and losses is not None:
            if losses > 0:
                profit_factor = checked("profit_factor", gains / losses)
            else:
                profit_factor_unbounded = gains > 0

    excess = None
    adjusted_benchmark_return = None
    adjusted_excess = None
    adjusted_drawdown = None
    if total_return is not None and benchmark_return is not None:
        excess = checked("excess_return_pct", round(total_return - benchmark_return, 3))
    if exposure is not None:
        if benchmark_return is not None:
            adjusted_benchmark_return = checked("exposure_adjusted_benchmark_return_pct",
                                                exposure / 100.0 * benchmark_return)
        if total_return is not None and adjusted_benchmark_return is not None:
            adjusted_excess = checked("exposure_adjusted_excess_pct", total_return - adjusted_benchmark_return)
        if benchmark_drawdown is not None:
            adjusted_drawdown = checked("exposure_adjusted_benchmark_drawdown_pct", exposure / 100.0 * benchmark_drawdown)
    stop_share = _stop_exit_share_pct(record)
    audit, audit_hash = _read_signal_audit(signal_audit_path)

    if invalid:
        block("NON_FINITE_METRICS", "비교에 필요한 지표에 유한하지 않은 값이 있습니다.", invalid, "FINITE")
    # require_forward_record stays readable in old criteria. Replay never qualifies.
    if record.evidence != "forward":
        block("REPLAY_EVIDENCE_ONLY", "실계좌 전환은 날짜가 기록된 전진(shadow) 기록으로만 판단합니다.",
              record.evidence, "forward")
    if sessions is not None and sessions < criteria.min_sessions:
        block("TOO_FEW_SESSIONS", f"기록 {record.sessions}거래일 < 필요 {criteria.min_sessions}거래일",
              record.sessions, criteria.min_sessions)
    if sized_trades is not None and sized_trades < criteria.min_closed_trades:
        block("TOO_FEW_CLOSED_TRADES",
              f"자본의 {criteria.min_trade_nav_pct:g}% 이상을 쓴 청산 {sized_trades}건 < 필요 {criteria.min_closed_trades}건",
              sized_trades, criteria.min_closed_trades)
    if not record.trades_complete:
        block("TRADE_HISTORY_INCOMPLETE", "일부 청산 거래만 있어 손익비·거래 수를 판단할 수 없습니다.",
              False, True, status="UNKNOWN")
    if total_return is not None and total_return <= criteria.min_total_return_pct:
        block("NOT_PROFITABLE_IN_ABSOLUTE_TERMS",
              f"비용 차감 후 수익률 {total_return:+.2f}%가 기준 {criteria.min_total_return_pct:+.2f}% 이하입니다.",
              total_return, criteria.min_total_return_pct)
    if profit_factor is not None and profit_factor < criteria.min_profit_factor:
        block("PROFIT_FACTOR_TOO_LOW", f"손익비 {profit_factor:.2f} < 필요 {criteria.min_profit_factor:.2f}",
              profit_factor, criteria.min_profit_factor)
    elif profit_factor is None and not profit_factor_unbounded and invalid.keys().isdisjoint(
        {"trade_net_pnls", "gross_profit", "gross_loss", "profit_factor"}
    ):
        block("PROFIT_FACTOR_UNAVAILABLE", "청산 거래의 비용 차감 손익이 없어 손익비를 계산할 수 없습니다.",
              None, criteria.min_profit_factor, status="UNKNOWN")
    if record.benchmark_return_pct is None:
        block("BENCHMARK_UNAVAILABLE", f"비교 지수 {record.benchmark_ticker or '-'}의 수익률을 알 수 없습니다.",
              None, criteria.min_excess_return_pct, status="UNKNOWN")
    elif excess is not None and excess <= criteria.min_excess_return_pct:
        block("DOES_NOT_BEAT_INDEX",
              f"지수 대비 초과수익 {excess:+.2f}%p가 기준 {criteria.min_excess_return_pct:+.2f}%p 이하입니다.",
              excess, criteria.min_excess_return_pct)

    if record.average_exposure_pct is None and (
        criteria.require_exposure_adjusted_excess or criteria.require_exposure_adjusted_drawdown
    ):
        block("EXPOSURE_UNAVAILABLE", "평균 투자 비중을 알 수 없어 노출 보정 기준을 비교할 수 없습니다.",
              None, "AVERAGE_EXPOSURE_PCT_REQUIRED", status="UNKNOWN")
    if (criteria.require_exposure_adjusted_excess and adjusted_excess is not None
            and adjusted_excess <= criteria.min_exposure_adjusted_excess_pct):
        block("EXPOSURE_ADJUSTED_EXCESS_TOO_LOW",
              f"노출 보정 초과수익 {adjusted_excess:+.3f}%p가 기준 {criteria.min_exposure_adjusted_excess_pct:+.3f}%p 이하입니다.",
              adjusted_excess, criteria.min_exposure_adjusted_excess_pct)
    if (criteria.require_exposure_adjusted_drawdown and drawdown is not None and adjusted_drawdown is not None
            and drawdown < adjusted_drawdown):
        block("DEEPER_DRAWDOWN_THAN_EXPOSURE_ADJUSTED_INDEX",
              f"최대 낙폭 {drawdown:.2f}%가 평균 투자 비중 {exposure:.1f}%의 지수 낙폭 {adjusted_drawdown:.2f}%보다 깊습니다.",
              drawdown, adjusted_drawdown)
    if record.max_drawdown_pct is None and (
        criteria.require_drawdown_not_worse or criteria.require_exposure_adjusted_drawdown
    ):
        block("DRAWDOWN_UNAVAILABLE", "전략의 최대 낙폭을 계산할 수 없습니다.",
              None, "MAX_DRAWDOWN_PCT_REQUIRED", status="UNKNOWN")
    if record.benchmark_max_drawdown_pct is None and (
        criteria.require_drawdown_not_worse or criteria.require_exposure_adjusted_drawdown
    ):
        block("BENCHMARK_DRAWDOWN_UNAVAILABLE", "비교 지수의 최대 낙폭을 계산할 수 없습니다.",
              None, "BENCHMARK_MAX_DRAWDOWN_PCT_REQUIRED", status="UNKNOWN")
    if (criteria.require_drawdown_not_worse and drawdown is not None and benchmark_drawdown is not None
            and drawdown < benchmark_drawdown):
        block("DEEPER_DRAWDOWN_THAN_INDEX",
              f"최대 낙폭 {drawdown:.2f}%가 {record.benchmark_ticker} {benchmark_drawdown:.2f}%보다 깊습니다.",
              drawdown, benchmark_drawdown)

    stop_limit = criteria.max_stop_exit_share_pct
    if stop_limit is not None:
        if stop_share is None:
            block("STOP_EXIT_SHARE_UNAVAILABLE", "전체 청산 거래의 사유를 확인할 수 없어 손절 비율을 계산할 수 없습니다.",
                  None, stop_limit, status="UNKNOWN")
        elif stop_share > stop_limit:
            block("STOP_EXIT_SHARE_TOO_HIGH", f"손절 비율 {stop_share:.2f}%가 상한 {stop_limit:.2f}%를 넘었습니다.",
                  stop_share, stop_limit)

    required_signal = criteria.required_signal_verdict
    if required_signal is not None:
        audit_status, audit_market, audit_verdict = audit["status"], audit["market"], audit["verdict"]
        if audit_status == "NOT_AVAILABLE":
            block("SIGNAL_AUDIT_NOT_AVAILABLE", "신호 감사 JSON이 없습니다.", None, required_signal,
                  status="NOT_AVAILABLE")
        elif audit_status == "UNREADABLE":
            block("SIGNAL_AUDIT_UNREADABLE", "신호 감사 JSON의 시장과 판정을 읽을 수 없습니다.", None, required_signal,
                  status="UNKNOWN")
        elif record.market not in _SIGNAL_MARKETS:
            block("SIGNAL_AUDIT_MARKET_UNKNOWN", "레인의 시장을 확인할 수 없어 신호 감사를 대조할 수 없습니다.",
                  record.market, audit_market, status="UNKNOWN")
        elif audit_market != record.market:
            block("SIGNAL_AUDIT_MARKET_MISMATCH", "신호 감사의 시장이 레인의 시장과 다릅니다.", audit_market, record.market)
        elif audit_verdict != required_signal:
            block("SIGNAL_AUDIT_VERDICT_MISMATCH", f"신호 감사 판정 {audit_verdict}에 기준 {required_signal}이 필요합니다.",
                  audit_verdict, required_signal)

    eligible = not blockers
    allocation: dict[str, Any]
    if not criteria.satellite_steps_pct:
        allocation = {"status": "NOT_SET",
                      "message": "위성(전략) 비중 단계가 설정되지 않았습니다. 비중은 투자자가 정해 satellite_steps_pct에 넣어야 합니다."}
    else:
        next_steps = [s for s in criteria.satellite_steps_pct if s > current_satellite_pct + 1e-9]
        allocation = {
            "status": "READY" if eligible and next_steps else ("AT_MAX" if eligible else "HOLD"),
            "current_pct": current_satellite_pct,
            "next_pct": next_steps[0] if eligible and next_steps else None,
            "steps_pct": list(criteria.satellite_steps_pct),
        }
    return {
        "schema": PROMOTION_SCHEMA,
        "lane": record.name,
        "evidence": record.evidence,
        "market": record.market,
        "eligible": eligible,
        "blockers": blockers,
        "measured": {
            "sessions": sessions,
            "sized_closed_trades": sized_trades,
            "total_return_pct": total_return,
            "benchmark_ticker": record.benchmark_ticker,
            "benchmark_return_pct": benchmark_return,
            "excess_return_pct": excess,
            "average_exposure_pct": exposure,
            "exposure_adjusted_benchmark_return_pct": adjusted_benchmark_return,
            "exposure_adjusted_excess_pct": adjusted_excess,
            "exposure_adjusted_benchmark_drawdown_pct": None if adjusted_drawdown is None else round(adjusted_drawdown, 3),
            "profit_factor": None if profit_factor is None else round(profit_factor, 3),
            "profit_factor_unbounded": profit_factor_unbounded,
            "max_drawdown_pct": drawdown,
            "benchmark_max_drawdown_pct": benchmark_drawdown,
            "stop_exit_share_pct": stop_share,
            "signal_audit": audit,
        },
        "criteria": asdict(criteria),
        "allocation": allocation,
        "core_account": criteria.core_account or None,
        "code_revision": _code_revision().copy(),
        "input_hashes": {
            "lane_record_sha256": _input_hash(asdict(record)),
            "criteria_sha256": _input_hash(asdict(criteria)),
            "signal_audit_sha256": audit_hash,
        },
    }
