"""Deterministic entry and exposure rules that need no LLM output.

Two jobs, both computed only from daily bars dated *before* the decision day,
so a replay can never peek at the session it is trading:

* :func:`trend_entry_signal` - a plain trend-following entry rule (price above a
  rising 20/60-day structure, positive 60-day momentum, not stretched far above
  the 20-day line). It lets the autotrader run a "rules only" lane on the same
  candidate universe as the LLM lane, so the two can be compared.
* :func:`market_exposure_state` - a price-only simplification of PRISM's Market
  Pulse: the benchmark index's position against its 120-day line and its
  drawdown from the recent high decide how many slots new entries may use.
* :func:`pure_rules_trade_plan` - a replay-only trend entry, ATR stop and sizing
  plan, calculated before the session opens.

Bars are duck-typed: anything with ``open``, ``high``, ``low`` and ``close``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Mapping

# Entry rule thresholds (PRISM-style trend following, kept deliberately simple).
MIN_HISTORY_SESSIONS = 61
MAX_EXTENSION_ABOVE_MA20_PCT = 15.0
DEFAULT_RULE_STOP_PCT = 6.0
MAX_RULE_STOP_PCT = 7.0
PURE_RULES_PARAMETERS = {
    "atr_sessions": 14,
    "atr_stop_multiple": 2.0,
    "max_stop_pct": MAX_RULE_STOP_PCT,
    "target_reward_risk": 2.0,
    "slot_risk_pct": 2.0,
}

# Exposure thresholds.
EXPOSURE_MA_SESSIONS = 120
EXPOSURE_HIGH_LOOKBACK_SESSIONS = 120
EXPOSURE_DRAWDOWN_PCT = 10.0

EXPOSURE_STATES = ("UPTREND", "UNDER_PRESSURE", "CORRECTION")


@dataclass(frozen=True)
class RulesSignal:
    eligible: bool
    score: float
    stop_distance_pct: float
    reasons: tuple[str, ...] = field(default_factory=tuple)
    metrics: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class ExposureState:
    state: str
    slot_ratio: float
    reasons: tuple[str, ...] = field(default_factory=tuple)
    metrics: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class RulesTradePlan:
    reference_price: float
    score: float
    stop_price: float
    target_price: float
    slot_fraction: float


def _prior_closes(bars: Mapping[date, Any], as_of: date) -> list[tuple[date, float]]:
    rows = []
    for day in sorted(bars):
        if day >= as_of:
            break
        close = getattr(bars[day], "close", None)
        try:
            value = float(close)
        except (TypeError, ValueError):
            continue
        if value > 0:
            rows.append((day, value))
    return rows


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def trend_entry_signal(bars: Mapping[date, Any], as_of: date) -> RulesSignal:
    """Score a long entry for ``as_of`` from bars strictly before ``as_of``."""
    closes = [value for _, value in _prior_closes(bars or {}, as_of)]
    if len(closes) < MIN_HISTORY_SESSIONS:
        return RulesSignal(False, 0.0, 0.0, (f"insufficient_history:{len(closes)}<{MIN_HISTORY_SESSIONS}",))
    last = closes[-1]
    ma20 = _mean(closes[-20:])
    ma60 = _mean(closes[-60:])
    ret60 = (last / closes[-61] - 1.0) * 100.0
    extension = (last / ma20 - 1.0) * 100.0
    high20 = max(closes[-20:])
    metrics = {"close": last, "ma20": round(ma20, 4), "ma60": round(ma60, 4),
               "return_60d_pct": round(ret60, 3), "extension_pct": round(extension, 3)}
    reasons: list[str] = []
    if not last > ma20 > ma60:
        reasons.append("not_in_uptrend")
    if ret60 <= 0:
        reasons.append("non_positive_60d_momentum")
    if extension > MAX_EXTENSION_ABOVE_MA20_PCT:
        reasons.append(f"extended_above_ma20:{extension:.1f}%")
    score = 5.5 + min(3.0, max(0.0, ret60) / 10.0) + (1.0 if last >= high20 * 0.98 else 0.0)
    score = round(max(0.0, min(10.0, score)), 2)
    # Stop just under the 20-day line, never wider than the hard 7% ceiling.
    stop_pct = DEFAULT_RULE_STOP_PCT
    if ma20 < last:
        stop_pct = max(3.0, min(MAX_RULE_STOP_PCT, (last - ma20 * 0.99) / last * 100.0))
    return RulesSignal(not reasons, score, round(stop_pct, 3), tuple(reasons), metrics)


def pure_rules_trade_plan(
    bars: Mapping[date, Any], as_of: date, *, min_stop_pct: float,
) -> RulesTradePlan | None:
    """Use validated prior OHLC only. Actual whole shares depend on the opening fill."""
    signal = trend_entry_signal(bars, as_of)
    if not signal.eligible:
        return None
    periods = int(PURE_RULES_PARAMETERS["atr_sessions"])
    recent = [bars[day] for day in sorted(bars) if day < as_of][-(periods + 1):]
    ranges = [max(bar.high - bar.low, abs(bar.high - prev.close), abs(bar.low - prev.close))
              for prev, bar in zip(recent, recent[1:])]
    atr = _mean(ranges)
    price = signal.metrics["close"]
    stop_pct = min(PURE_RULES_PARAMETERS["max_stop_pct"], max(
        min_stop_pct, signal.stop_distance_pct, 100 * PURE_RULES_PARAMETERS["atr_stop_multiple"] * atr / price))
    return RulesTradePlan(
        reference_price=price,
        score=signal.score,
        stop_price=price * (1 - stop_pct / 100),
        target_price=price * (1 + stop_pct * PURE_RULES_PARAMETERS["target_reward_risk"] / 100),
        slot_fraction=min(1.0, PURE_RULES_PARAMETERS["slot_risk_pct"] / stop_pct),
    )


def market_exposure_state(
    benchmark_bars: Mapping[date, Any],
    as_of: date,
    *,
    under_pressure_slot_ratio: float = 0.5,
    correction_slot_ratio: float = 0.0,
) -> ExposureState:
    """Classify the market from the benchmark's prior closes.

    UPTREND: above the 120-day line and less than 10% off the recent high.
    UNDER_PRESSURE: one of the two conditions broken.
    CORRECTION: below the 120-day line *and* 10% or more off the recent high.
    Too little history fails open to UPTREND, like PRISM's Market Pulse.
    """
    closes = [value for _, value in _prior_closes(benchmark_bars or {}, as_of)]
    if len(closes) < EXPOSURE_MA_SESSIONS:
        return ExposureState("UPTREND", 1.0, (f"insufficient_history:{len(closes)}<{EXPOSURE_MA_SESSIONS}",))
    last = closes[-1]
    ma = _mean(closes[-EXPOSURE_MA_SESSIONS:])
    high = max(closes[-EXPOSURE_HIGH_LOOKBACK_SESSIONS:])
    drawdown = (last / high - 1.0) * 100.0
    below_ma = last < ma
    deep = drawdown <= -EXPOSURE_DRAWDOWN_PCT
    reasons = tuple(r for r, hit in (("below_ma120", below_ma), (f"drawdown_from_high:{drawdown:.1f}%", deep)) if hit)
    metrics = {"close": last, "ma120": round(ma, 4), "drawdown_pct": round(drawdown, 3)}
    if below_ma and deep:
        return ExposureState("CORRECTION", float(correction_slot_ratio), reasons, metrics)
    if below_ma or deep:
        return ExposureState("UNDER_PRESSURE", float(under_pressure_slot_ratio), reasons, metrics)
    return ExposureState("UPTREND", 1.0, reasons, metrics)


LLM_VETO_STANCES = frozenset({"BEARISH"})
LLM_VETO_RISK_ACTIONS = frozenset({"EXIT", "STOP_LOSS", "REDUCE_RISK"})
LLM_VETO_ACTIONS = frozenset({"EXIT", "SELL", "SELL_NOW", "EXIT_NOW", "REDUCE", "REDUCE_NOW", "TRIM", "TRIM_NOW", "AVOID"})


def llm_veto_reason(candidate: Mapping[str, Any]) -> str | None:
    """Return why the LLM vetoes a rules entry, or ``None`` when it does not object.

    The veto lane only listens to explicit objections. Missing or neutral LLM
    output never blocks an entry; that is what separates it from the LLM gate,
    which requires a bullish, actionable call before it buys anything.
    """
    stance = str(candidate.get("stance") or "").strip().upper()
    risk = str(candidate.get("risk_action") or "").strip().upper()
    action = str(candidate.get("suggested_action_now") or candidate.get("action_now") or "").strip().upper()
    if stance in LLM_VETO_STANCES:
        return f"llm_stance:{stance}"
    if risk in LLM_VETO_RISK_ACTIONS:
        return f"llm_risk_action:{risk}"
    if action in LLM_VETO_ACTIONS:
        return f"llm_action:{action}"
    return None
