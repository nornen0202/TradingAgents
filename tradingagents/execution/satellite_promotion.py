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
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
import json
import math
from pathlib import Path
from typing import Any, Mapping

PROMOTION_SCHEMA = "tradingagents.satellite-promotion/v1"


@dataclass(frozen=True)
class PromotionCriteria:
    min_sessions: int = 63  # about three months of trading days
    min_closed_trades: int = 20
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

    def __post_init__(self) -> None:
        if self.min_sessions < 1 or self.min_closed_trades < 0:
            raise ValueError("min_sessions must be positive and min_closed_trades non-negative")
        steps = tuple(float(s) for s in self.satellite_steps_pct)
        if any(not 0.0 < s <= 100.0 for s in steps) or list(steps) != sorted(steps):
            raise ValueError("satellite_steps_pct must be increasing percentages in (0, 100]")
        object.__setattr__(self, "satellite_steps_pct", steps)


def load_promotion_criteria(path: Path | None) -> PromotionCriteria:
    """Read criteria from JSON; unknown keys are ignored and a missing file gives the defaults."""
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
    max_drawdown_pct: float  # negative number, e.g. -12.5
    benchmark_ticker: str
    benchmark_return_pct: float | None
    benchmark_max_drawdown_pct: float | None
    trade_notionals: tuple[float, ...] = field(default_factory=tuple)
    trade_net_pnls: tuple[float, ...] = field(default_factory=tuple)  # net of costs, one per closed trade
    average_exposure_pct: float | None = None  # mean share of equity invested at each session close
    trades_complete: bool = True  # False when only a truncated list of closed trades was available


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
    # The more conservative of the marked and the liquidated end value: open positions still owe a sale.
    returns = [float(v) for v in (summary.get("total_return_pct"), summary.get("liquidated_total_return_pct"))
               if v is not None]
    return LaneRecord(
        name=name or str((summary.get("policy") or {}).get("entry_mode") or "llm_gate"),
        evidence="replay",
        sessions=int((summary.get("period") or {}).get("sessions") or 0),
        initial_capital=float(summary.get("initial_capital") or 0.0),
        total_return_pct=min(returns) if returns else 0.0,
        max_drawdown_pct=float(summary.get("max_drawdown_pct") or 0.0),
        benchmark_ticker=str(bench.get("ticker") or ""),
        benchmark_return_pct=None if bench.get("total_return_pct") is None else float(bench["total_return_pct"]),
        benchmark_max_drawdown_pct=None if bench.get("max_drawdown_pct") is None else float(bench["max_drawdown_pct"]),
        trade_notionals=tuple(float(t["quantity"]) * float(t["buy_price"]) for t in summary.get("trades") or []),
        trade_net_pnls=tuple(float(t.get("net_pnl") or 0.0) for t in summary.get("trades") or []),
        average_exposure_pct=None if summary.get("average_exposure_pct") is None else float(summary["average_exposure_pct"]),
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

    Pass every closed trade as ``trades``. Without it only ``recent_trades`` is available, which the metrics
    cut to the latest 50: the record then says so and the gate refuses to judge a partial history.
    """
    rows = trades if trades is not None else list(metrics.get("recent_trades") or [])
    try:
        closed = int(metrics.get("closed_trades"))
    except (TypeError, ValueError):
        closed = None
    complete = trades is not None or closed is None or len(rows) >= closed
    return LaneRecord(
        name=name,
        evidence="forward",
        sessions=_distinct_sessions(metrics.get("equity_curve") or []),
        initial_capital=float(metrics.get("initial_capital") or 0.0),
        total_return_pct=float(metrics.get("season_return_pct") or 0.0),
        max_drawdown_pct=float(metrics.get("max_drawdown_pct") or 0.0),
        benchmark_ticker=benchmark_ticker,
        benchmark_return_pct=benchmark_return_pct,
        benchmark_max_drawdown_pct=benchmark_max_drawdown_pct,
        trade_notionals=tuple(float(t["quantity"]) * float(t["buy_price"]) for t in rows),
        trade_net_pnls=tuple(float(t.get("net_pnl") or 0.0) for t in rows),
        average_exposure_pct=_average_exposure_pct(metrics.get("equity_curve")),
        trades_complete=complete,
    )


def evaluate_satellite_promotion(
    record: LaneRecord,
    criteria: PromotionCriteria | None = None,
    *,
    current_satellite_pct: float = 0.0,
) -> dict[str, Any]:
    criteria = criteria or PromotionCriteria()
    blockers: list[dict[str, str]] = []

    def block(code: str, message: str) -> None:
        blockers.append({"code": code, "message": message})

    floor = record.initial_capital * criteria.min_trade_nav_pct / 100.0
    sized_trades = sum(1 for n in record.trade_notionals if n >= floor)
    excess = None if record.benchmark_return_pct is None else round(record.total_return_pct - record.benchmark_return_pct, 3)

    gains = sum(p for p in record.trade_net_pnls if p > 0)
    losses = -sum(p for p in record.trade_net_pnls if p < 0)
    profit_factor = (gains / losses) if losses > 0 else (math.inf if gains > 0 else None)
    exposure = record.average_exposure_pct
    adjusted_drawdown = (None if exposure is None or record.benchmark_max_drawdown_pct is None
                         else round(exposure / 100.0 * record.benchmark_max_drawdown_pct, 3))

    measured = (record.initial_capital, record.total_return_pct, record.max_drawdown_pct,
                *(v for v in (record.benchmark_return_pct, record.benchmark_max_drawdown_pct, exposure) if v is not None))
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in measured):
        block("NON_FINITE_METRICS", "수익률·낙폭·자본에 유한하지 않은 값이 있어 비교할 수 없습니다.")
    # A replay is never real-money evidence, whatever the criteria file says:
    # ``require_forward_record`` is still accepted in criteria files but cannot waive this.
    if record.evidence != "forward":
        block("REPLAY_EVIDENCE_ONLY", "재현 백테스트 결과입니다. 실계좌 전환은 날짜가 기록된 전진(shadow) 기록으로만 판단합니다.")
    if record.sessions < criteria.min_sessions:
        block("TOO_FEW_SESSIONS", f"기록 {record.sessions}거래일 < 필요 {criteria.min_sessions}거래일")
    if sized_trades < criteria.min_closed_trades:
        block("TOO_FEW_CLOSED_TRADES",
              f"자본의 {criteria.min_trade_nav_pct:g}% 이상을 쓴 청산 {sized_trades}건 < 필요 {criteria.min_closed_trades}건")
    if not record.trades_complete:
        block("TRADE_HISTORY_INCOMPLETE", "청산 거래 전체가 아니라 일부(최근 건)만 있어 손익비·거래 수를 판단할 수 없습니다.")
    if record.total_return_pct <= criteria.min_total_return_pct:
        block("NOT_PROFITABLE_IN_ABSOLUTE_TERMS",
              f"비용 차감 후 수익률 {record.total_return_pct:+.2f}%가 기준 {criteria.min_total_return_pct:+.2f}% 이하입니다. 지수보다 덜 잃은 것은 승격 근거가 아닙니다.")
    if profit_factor is None or (criteria.min_profit_factor > 0 and not record.trade_net_pnls):
        block("PROFIT_FACTOR_UNAVAILABLE", "청산 거래의 비용 차감 손익이 없어 손익비를 계산할 수 없습니다.")
    elif profit_factor < criteria.min_profit_factor:
        block("PROFIT_FACTOR_TOO_LOW", f"손익비 {profit_factor:.2f} < 필요 {criteria.min_profit_factor:.2f}")
    if excess is None:
        block("BENCHMARK_UNAVAILABLE", f"비교 지수 {record.benchmark_ticker or '-'} 가격이 없어 초과수익을 계산할 수 없습니다.")
    elif excess <= criteria.min_excess_return_pct:
        block("DOES_NOT_BEAT_INDEX",
              f"비용 차감 후 수익률 {record.total_return_pct:+.2f}%가 {record.benchmark_ticker} {record.benchmark_return_pct:+.2f}%를 넘지 못했습니다.")
    if criteria.require_exposure_adjusted_drawdown and record.benchmark_max_drawdown_pct is not None:
        if exposure is None:
            block("EXPOSURE_UNAVAILABLE", "평균 투자 비중을 알 수 없어 현금 비중을 보정한 낙폭을 비교할 수 없습니다.")
        elif record.max_drawdown_pct < exposure / 100.0 * record.benchmark_max_drawdown_pct:
            block("DEEPER_DRAWDOWN_THAN_EXPOSURE_ADJUSTED_INDEX",
                  f"평균 투자 비중 {exposure:.1f}%만큼만 지수를 보유했을 때의 낙폭 "
                  f"{exposure / 100.0 * record.benchmark_max_drawdown_pct:.2f}%보다 깊습니다(낙폭 우위가 현금 비중만으로 설명됩니다).")
    if criteria.require_drawdown_not_worse:
        if record.benchmark_max_drawdown_pct is None:
            block("BENCHMARK_DRAWDOWN_UNAVAILABLE", "비교 지수의 최대 낙폭을 계산할 수 없습니다.")
        elif record.max_drawdown_pct < record.benchmark_max_drawdown_pct:
            block("DEEPER_DRAWDOWN_THAN_INDEX",
                  f"최대 낙폭 {record.max_drawdown_pct:.2f}%가 {record.benchmark_ticker} {record.benchmark_max_drawdown_pct:.2f}%보다 깊습니다.")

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
        "eligible": eligible,
        "blockers": blockers,
        "measured": {
            "sessions": record.sessions,
            "sized_closed_trades": sized_trades,
            "total_return_pct": record.total_return_pct,
            "benchmark_ticker": record.benchmark_ticker,
            "benchmark_return_pct": record.benchmark_return_pct,
            "excess_return_pct": excess,
            "average_exposure_pct": exposure,
            "exposure_adjusted_benchmark_drawdown_pct": adjusted_drawdown,
            "profit_factor": None if profit_factor is None or math.isinf(profit_factor) else round(profit_factor, 3),
            "profit_factor_unbounded": profit_factor is not None and math.isinf(profit_factor),
            "max_drawdown_pct": record.max_drawdown_pct,
            "benchmark_max_drawdown_pct": record.benchmark_max_drawdown_pct,
        },
        "criteria": asdict(criteria),
        "allocation": allocation,
        "core_account": criteria.core_account or None,
    }
