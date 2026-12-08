"""PRISM-inspired shadow simulation and VTS candidate production.

Implements the end-to-end execution architecture benchmarked from dragon1086/prism-insight:
1. 10-slot account sizing with volatility/score micro-split (35%~85% of 1 slot) and sector cap (max 3).
2. Deterministic regime-aware Buy Gate (effective score, reward:risk floor, max stop distance).
3. Off-hours pending entries and deterministic stop/target/trailing exit suggestions.
4. Only the existing normal strategy can submit and reconcile an order. This
   module's shadow ledger is simulation evidence only.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict, dataclass, field, fields
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_FLOOR
from functools import lru_cache
import hashlib
import json
import re
import math
import os
from pathlib import Path
import sqlite3
from typing import Any, Callable, Iterator, Mapping
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json, interprocess_file_lock
from tradingagents.notifications.telegram import AtomicNotificationLedger, NotificationError, TelegramBotClient
from tradingagents.charting.bars import finite, instant
from tradingagents.schemas.decision import EntryConditions, StructuredDecisionValidationError
from . import lane_options

AUTOTRADER_SCHEMA = "tradingagents.prism-autotrader/v1"
MARKET_ZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}
MARKET_CURRENCIES = {"KR": "KRW", "US": "USD"}

ENTRY_MODES = ("llm_gate", "rules_only", "rules_llm_veto")
EXPOSURE_BENCHMARKS = {"KR": "069500", "US": "SPY"}  # KODEX 200, SPDR S&P 500
RULES_HISTORY_CALENDAR_DAYS = 220

REGIME_BUY_RULES: dict[str, dict[str, float]] = {
    "parabolic": {"min_score": 5.2, "rr_floor": 1.0, "max_loss_pct": 7.0},
    "strong_bull": {"min_score": 5.5, "rr_floor": 1.0, "max_loss_pct": 7.0},
    "constructive": {"min_score": 5.5, "rr_floor": 1.1, "max_loss_pct": 7.0},
    "constructive_but_selective": {"min_score": 5.8, "rr_floor": 1.2, "max_loss_pct": 6.5},
    "mixed": {"min_score": 6.0, "rr_floor": 1.25, "max_loss_pct": 6.0},
    "sideways": {"min_score": 6.2, "rr_floor": 1.3, "max_loss_pct": 6.0},
    "defensive": {"min_score": 7.0, "rr_floor": 1.5, "max_loss_pct": 5.0},
}


def _lane_option(default):
    return field(default=default, metadata={"r5": True})


@dataclass(frozen=True)
class AutotraderPolicy:
    mode: str = "shadow"  # "shadow" | "kis_vts" | "kis_live"
    enabled: bool = True
    live_orders_confirmed: bool = False
    live_promotion_override: str = ""
    kill_switch: bool = False
    max_slots: int = 10
    max_same_sector: int = 3
    kr_initial_capital: float = 10_000_000.0
    us_initial_capital: float = 10_000.0
    micro_split_enabled: bool = True
    one_share_nav_ceiling: float = 0.16
    session_entry_ttl_hours: int = 18
    buy_max_premium_pct: float = 3.0
    default_stop_loss_pct: float = 6.0
    # A chart support a few ticks under the entry is not a stop: it gets hit by
    # ordinary noise within minutes. Levels closer than this are ignored.
    min_stop_distance_pct: float = 2.0
    default_target_profit_pct: float = 14.0
    runner_activate_pct: float = 20.0
    runner_trail_drawdown_pct: float = 10.0
    losing_time_stop_days: int = 30
    max_daily_loss_pct: float = 3.0
    fee_bps: float = 5.0
    slippage_bps: float = 5.0
    kr_sell_tax_bps: float = 20.0
    min_vts_trades_for_live: int = 20
    telegram_enabled: bool = False
    # Lane comparison and benchmark-derived rules. Defaults keep the original behaviour.
    entry_mode: str = "llm_gate"  # "llm_gate" | "rules_only" | "rules_llm_veto"
    loss_reentry_cooldown_hours: int = 0  # 0 = off; PRISM uses 24
    exposure_mode: str = "off"  # "off" | "shadow" (record only) | "live" (caps new-entry slots)
    exposure_under_pressure_slot_ratio: float = 0.5
    exposure_correction_slot_ratio: float = 0.0
    sizing_mode: str = _lane_option("notional")
    risk_per_trade_pct: float = _lane_option(0.0)
    atr_stop_multiple: float = _lane_option(0.0)
    max_stop_distance_pct: float = _lane_option(0.0)
    max_symbol_weight_pct: float = _lane_option(0.0)
    exit_mode: str = _lane_option("target")
    breakeven_r_multiple: float = _lane_option(0.0)
    trail_atr_multiple: float = _lane_option(0.0)
    max_daily_new_buys: int = _lane_option(0)
    universe_filter: str = _lane_option("off")
    min_avg_daily_value_kr: float = _lane_option(0)
    min_avg_daily_value_us: float = _lane_option(0)
    earnings_blackout_before: int = _lane_option(0)
    earnings_blackout_after: int = _lane_option(0)
    entry_order: str = _lane_option("buy_score")

    @property
    def has_lane_options(self) -> bool:
        return any(getattr(self, f.name) != f.default for f in _LANE_FIELDS)

    def __post_init__(self) -> None:
        if self.mode not in {"shadow", "kis_vts", "kis_live"}:
            raise ValueError(f"Unsupported autotrader mode: {self.mode}")
        if not 1 <= int(self.max_slots) <= 20:
            raise ValueError("max_slots must be between 1 and 20")
        if not 1 <= int(self.max_same_sector) <= int(self.max_slots):
            raise ValueError("max_same_sector must be between 1 and max_slots")
        if self.kr_initial_capital <= 0 or self.us_initial_capital <= 0:
            raise ValueError("Initial capital must be positive")
        if not 0.5 <= self.max_daily_loss_pct <= 15.0:
            raise ValueError("max_daily_loss_pct must be between 0.5 and 15.0")
        if self.entry_mode not in ENTRY_MODES:
            raise ValueError(f"Unsupported entry_mode: {self.entry_mode}")
        if self.exposure_mode not in {"off", "shadow", "live"}:
            raise ValueError(f"Unsupported exposure_mode: {self.exposure_mode}")
        if not 0 <= int(self.loss_reentry_cooldown_hours) <= 24 * 30:
            raise ValueError("loss_reentry_cooldown_hours must be between 0 and 720")
        for ratio in (self.exposure_under_pressure_slot_ratio, self.exposure_correction_slot_ratio):
            if not 0.0 <= float(ratio) <= 1.0:
                raise ValueError("exposure slot ratios must be between 0.0 and 1.0")
        if not 0.0 <= self.min_stop_distance_pct <= 7.0:
            raise ValueError("min_stop_distance_pct must be between 0 and 7")
        for name, choices in (("sizing_mode", ("notional", "risk")), ("exit_mode", ("target", "breakeven_trail")),
                              ("universe_filter", ("off", "satellite_v1")), ("entry_order", ("buy_score", "buy_matrix_total"))):
            if getattr(self, name) not in choices:
                raise ValueError(f"Unsupported {name}")
        for f in _LANE_FIELDS:
            if isinstance(f.default, str):
                continue
            value = getattr(self, f.name)
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"{f.name} must be finite and nonnegative")
            if f.name.endswith("_pct") and value > 100:
                raise ValueError(f"{f.name} exceeds 100%")
            if f.type == "int" and type(value) is not int:
                raise ValueError(f"{f.name} must be an integer")
        if self.has_lane_options and self.mode != "shadow":
            raise ValueError("R5 options require shadow mode")
        if self.sizing_mode == "risk" and not self.risk_per_trade_pct:
            raise ValueError("risk sizing requires risk_per_trade_pct")
        if self.exit_mode == "breakeven_trail" and not all((
                self.breakeven_r_multiple, self.trail_atr_multiple, self.atr_stop_multiple)):
            raise ValueError("breakeven_trail requires positive breakeven_r_multiple, trail_atr_multiple and atr_stop_multiple")


_LANE_FIELDS = tuple(f for f in fields(AutotraderPolicy) if f.metadata.get("r5"))


def policy_payload(policy: AutotraderPolicy) -> dict[str, Any]:
    """Canonical evidence representation, preserving the original shadow policy identity."""
    payload = asdict(policy)
    for f in _LANE_FIELDS:
        if payload[f.name] == f.default:
            del payload[f.name]
    return payload


@dataclass(frozen=True)
class _ShadowBuy:
    pending: Mapping[str, Any]
    sector: str
    observed_price: float
    quantity: int
    reserved_cash: float
    quote_observed_at: datetime | None
    nav_at_check: float
    levels: tuple[float, float] | None


@dataclass(frozen=True)
class PrismBuyGateResult:
    allowed: bool
    effective_score: float
    required_score: float
    regime: str
    stop_loss: float
    target_price: float
    reward_risk: float
    stop_distance_pct: float
    slot_fraction: float
    reasons: tuple[str, ...]


def _num(value: Any, default: float | None = None) -> float | None:
    if value in (None, "") or isinstance(value, bool):
        return default
    try:
        parsed = float(value)
        return parsed if math.isfinite(parsed) else default
    except (TypeError, ValueError):
        return default


def whole_share_quantity(budget: float, price: float) -> int:
    if not (math.isfinite(budget) and math.isfinite(price)) or budget <= 0 or price <= 0:
        return 0
    return int((Decimal(str(budget)) / Decimal(str(price))).to_integral_value(rounding=ROUND_FLOOR))


def compute_micro_split_fraction(effective_score: float, stop_distance_pct: float, *, enabled: bool = True) -> float:
    if not enabled:
        return 1.0
    base = 0.50
    if effective_score >= 8.0:
        base = 0.85
    elif effective_score >= 7.0:
        base = 0.70
    elif effective_score >= 6.0:
        base = 0.55
    else:
        base = 0.40
    if stop_distance_pct >= 5.5:
        base = max(0.35, base - 0.10)
    return round(min(1.0, max(0.35, base)), 4)


def _derive_candidate_score(candidate: Mapping[str, Any]) -> float:
    confidence = _num(candidate.get("confidence"), 0.5) or 0.5
    thesis = _num(candidate.get("thesis_strength"), confidence) or confidence
    buy_matrix = candidate.get("buy_matrix") if isinstance(candidate.get("buy_matrix"), Mapping) else {}
    matrix_total = _num(buy_matrix.get("total_score"))
    setup = str(candidate.get("setup_quality") or "DEVELOPING").strip().upper()
    setup_bonus = {"COMPELLING": 1.2, "DEVELOPING": 0.4, "WEAK": -1.2}.get(setup, 0.0)
    prism = str(candidate.get("prism_agreement") or "").strip().lower()
    prism_bonus = 0.6 if prism == "confirmed_buy" else (-0.8 if prism.startswith("conflict_") else 0.0)
    if matrix_total is not None and matrix_total > 0:
        # buy_matrix total_score is typically 0..100 or 0..10
        scaled = matrix_total / 10.0 if matrix_total > 10.0 else matrix_total
        score = 0.55 * scaled + 0.45 * (confidence * 10.0) + prism_bonus
    else:
        score = (0.60 * confidence + 0.40 * thesis) * 10.0 + setup_bonus + prism_bonus
    return round(max(0.0, min(10.0, score)), 2)


def _report_reference_price(candidate: Mapping[str, Any], market: str, now: datetime) -> float | None:
    from tradingagents.performance.price_evidence import native_reference

    dh = candidate.get("data_health") if isinstance(candidate.get("data_health"), Mapping) else {}
    pm = candidate.get("position_metrics") if isinstance(candidate.get("position_metrics"), Mapping) else {}
    verified_ref, _ = native_reference(dh.get("price_reference"), market, now.isoformat())
    dh_curr = str(dh.get("currency") or dh.get("price_currency") or "").strip().upper()
    pm_curr = str(pm.get("currency") or pm.get("price_currency") or "").strip().upper()
    expected_curr = MARKET_CURRENCIES[market]
    ref_price = verified_ref.price if verified_ref else None
    if ref_price is None or ref_price <= 0:
        if not dh_curr or dh_curr == expected_curr:
            ref_price = _num(dh.get("last_price")) or _num(dh.get("current_price"))
    if (ref_price is None or ref_price <= 0) and market == "KR" and (not pm_curr or pm_curr == "KRW"):
        ref_price = _num(pm.get("current_price"))
    return ref_price


def _premium_entry_ceiling(reference_price: float, premium_pct: float) -> float:
    return round(reference_price * (1.0 + premium_pct / 100.0), 4)


def _derive_stop_and_target(
    candidate: Mapping[str, Any],
    *,
    current_price: float,
    default_stop_pct: float,
    default_target_pct: float,
    min_stop_pct: float = 0.0,
) -> tuple[float, float]:
    structured = candidate.get("structured_decision") if isinstance(candidate.get("structured_decision"), Mapping) else {}
    exec_levels = structured.get("execution_levels") if isinstance(structured.get("execution_levels"), Mapping) else {}
    levels = exec_levels.get("levels") if isinstance(exec_levels.get("levels"), list) else []
    stop_candidates: list[float] = []
    target_candidates: list[float] = []  # explicit take-profit levels
    resistance_candidates: list[float] = []

    risk_level = candidate.get("risk_action_level")
    if isinstance(risk_level, Mapping):
        rp = _num(risk_level.get("price")) or _num(risk_level.get("low"))
        if rp and 0 < rp < current_price:
            stop_candidates.append(rp)

    profit_plan = candidate.get("profit_taking_plan")
    if isinstance(profit_plan, Mapping):
        for key in ("stage_2_price", "stage_1_price"):
            tp = _num(profit_plan.get(key))
            if tp and tp > current_price:
                target_candidates.append(tp)

    for item in levels:
        if not isinstance(item, Mapping):
            continue
        ltype = str(item.get("level_type") or "").strip().upper()
        val = _num(item.get("price")) or _num(item.get("low")) or _num(item.get("high"))
        if val is None or val <= 0:
            continue
        if ltype in {"STOP_LOSS", "INVALIDATION", "SUPPORT"} and val < current_price:
            stop_candidates.append(val)
        elif ltype == "TAKE_PROFIT" and val > current_price:
            target_candidates.append(val)
        elif ltype == "RESISTANCE" and val > current_price:
            resistance_candidates.append(val)

    farthest_noise_stop = current_price * (1.0 - max(0.0, min_stop_pct) / 100.0)
    stop_candidates = [value for value in stop_candidates if value <= farthest_noise_stop]
    default_stop = current_price * (1.0 - max(default_stop_pct, min_stop_pct) / 100.0)
    min_allowed_stop = current_price * 0.931  # keep within 7% hard ceiling when derived
    stop_loss = max(stop_candidates) if stop_candidates else default_stop
    if (current_price - stop_loss) / current_price > 0.07:
        stop_loss = max(stop_loss, min_allowed_stop) if not stop_candidates else stop_loss
    # The first explicit take-profit, else the first resistance the price must clear.
    # Taking the highest level let a falling 200-day average (58% above the entry
    # for 058470) pass as the target and inflate reward:risk to 14.
    if target_candidates:
        target_price = min(target_candidates)
    elif resistance_candidates:
        target_price = min(resistance_candidates)
    else:
        target_price = current_price * (1.0 + default_target_pct / 100.0)
    return round(stop_loss, 4), round(target_price, 4)


_NOW_BUY_ACTIONS = frozenset({"STARTER_NOW", "ADD_NOW", "BUY_NOW"})


def _conditional_entry_ceiling(candidate: Mapping[str, Any]) -> tuple[str, float] | None:
    """For a buy that is only valid once triggered, the trigger kind and its price.

    Returns ("PULLBACK", zone high) when the plan names a pullback entry zone, or
    ("BREAKOUT", lowest breakout level) when it only names a breakout. None when
    the candidate is a buy-now plan or names no entry level.
    """
    action_now = str(candidate.get("suggested_action_now") or candidate.get("action_now") or "").strip().upper()
    if action_now in _NOW_BUY_ACTIONS:
        return None
    structured = candidate.get("structured_decision") if isinstance(candidate.get("structured_decision"), Mapping) else {}
    exec_levels = structured.get("execution_levels") if isinstance(structured.get("execution_levels"), Mapping) else {}
    levels = exec_levels.get("levels") if isinstance(exec_levels.get("levels"), list) else []
    pullback: list[float] = []
    breakout: list[float] = []
    for item in levels:
        if not isinstance(item, Mapping):
            continue
        ltype = str(item.get("level_type") or "").strip().upper()
        if ltype == "PULLBACK":
            val = _num(item.get("high")) or _num(item.get("price")) or _num(item.get("low"))
            if val and val > 0:
                pullback.append(val)
        elif ltype == "BREAKOUT":
            val = _num(item.get("price")) or _num(item.get("low")) or _num(item.get("high"))
            if val and val > 0:
                breakout.append(val)
    if pullback:
        return "PULLBACK", max(pullback)
    if breakout:
        return "BREAKOUT", min(breakout)
    return None


def _candidate_entry_conditions(candidate: Mapping[str, Any]) -> EntryConditions | None:
    structured = candidate.get("structured_decision")
    nested = structured if isinstance(structured, Mapping) else {}
    if candidate.get("entry_conditions") is not None:
        conditions = EntryConditions.parse(candidate["entry_conditions"])
        if nested.get("entry_conditions") is not None and EntryConditions.parse(nested["entry_conditions"]) != conditions:
            raise StructuredDecisionValidationError("conflicting candidate entry_conditions")
        return conditions
    return EntryConditions.parse(nested["entry_conditions"]) if nested.get("entry_conditions") is not None else None


@lru_cache(maxsize=64)
def _confirmation_sessions(market: str, day: date):
    from tradingagents.research_calendar import research_sessions

    return research_sessions(market, day - timedelta(days=60), day)


def _entry_condition_blocker(
    conditions: EntryConditions, price: float, *, market: str | None, now: datetime | None,
    bars: Mapping[date, Any] | None, retested_at: datetime | None = None,
) -> str | None:
    def crossed(value: float) -> bool:
        return value > conditions.price_level if conditions.direction == "above" else value < conditions.price_level

    price = finite(price)
    if price is None or price <= 0:
        return "entry_price_missing"
    needs_close = conditions.close_confirm or conditions.retest_next_session
    if needs_close or conditions.volume_confirm or conditions.no_open_buy:
        if market not in MARKET_ZONES or now is None or now.utcoffset() is None:
            return "entry_session_missing"
        day = now.astimezone(ZoneInfo(MARKET_ZONES[market])).date()
        try:
            sessions = _confirmation_sessions(market, day)
        except Exception:
            return "entry_session_missing"
        if not sessions or sessions[-1][0] != day:
            return "entry_session_missing"
        _, opened, closed = sessions[-1]
        if not opened <= now < closed:
            return "entry_outside_regular_session"
        if needs_close or conditions.volume_confirm:
            if len(sessions) < 2 or not isinstance(bars, Mapping) or not bars:
                return "entry_confirmation_missing"
            confirmation = bars.get(sessions[-2][0])
            close = finite(getattr(confirmation, "close", None))
            if needs_close and (close is None or close <= 0 or not crossed(close)):
                return "entry_close_unconfirmed"
            if conditions.volume_confirm:
                volumes = [finite(getattr(bars.get(d), "volume", None)) for d, _, _ in sessions[-22:-1]]
                if len(volumes) != 21 or any(v is None or v < 0 for v in volumes):
                    return "entry_volume_missing"
                average = sum(volumes[:-1]) / 20
                if average <= 0 or volumes[-1] < average:
                    return "entry_volume_unconfirmed"
        if conditions.retest_next_session:
            # A quote must revisit the level and a later quote must reclaim it in
            # this regular session. A gap that stays above/below is not a retest.
            if not crossed(price):
                return "entry_retest_touch"
            if retested_at is None or retested_at.utcoffset() is None or not opened <= retested_at < now:
                return "entry_retest_pending"
        if conditions.no_open_buy and now < opened + timedelta(minutes=30):
            return "entry_open_window"
    return None if crossed(price) else "entry_price_unconfirmed"


def _conditional_entry_plan(candidate: Mapping[str, Any]) -> dict[str, Any] | None:
    try:
        conditions = _candidate_entry_conditions(candidate)
    except StructuredDecisionValidationError:
        return {"kind": "INVALID"}
    plan = _legacy_entry_plan(candidate)
    if conditions is None:
        return plan
    if plan is None:
        plan = ({"kind": "BREAKOUT", "breakout_low": conditions.price_level} if conditions.direction == "above"
                else {"kind": "PULLBACK", "pullback_high": conditions.price_level})
    return {**plan, "entry_conditions": asdict(conditions)}


def _queued_trigger_kind(
    conn: sqlite3.Connection, plan: Mapping[str, Any], *, market: str, mode: str, ticker: str,
    analysis_run_id: str | None,
) -> str:
    """Legacy rows keep their plain kind. Structured rows persist their required evidence."""
    if "entry_conditions" not in plan:
        return plan["kind"]
    payload = {"kind": plan["kind"], "entry_conditions": plan["entry_conditions"]}
    if plan["entry_conditions"]["retest_next_session"]:
        # An overlay republishes the same analysis between checks. Preserve the
        # touch only for the same thesis and conditions; the gate checks its session.
        previous = conn.execute(
            "SELECT trigger_kind FROM autotrader_pending_entries WHERE market=? AND mode=? AND ticker=? "
            "AND analysis_run_id=? AND status='QUEUED' ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (market, mode, ticker, analysis_run_id),
        ).fetchone()
        if previous and str(previous[0]).startswith("{"):
            try:
                prior = json.loads(previous[0])
            except ValueError:
                prior = {}
            if prior.get("entry_conditions") == payload["entry_conditions"] and instant(prior.get("retested_at")):
                payload["retested_at"] = prior["retested_at"]
    return json.dumps(payload)


def _legacy_entry_plan(candidate: Mapping[str, Any]) -> dict[str, float | str] | None:
    """The trigger levels of a buy that is only valid once triggered.

    ``kind`` is PULLBACK (buy at or below ``pullback_high``), BREAKOUT (buy at or above
    ``breakout_low``) or EITHER when the plan names both. None for a buy-now plan or a plan
    without levels. Unlike :func:`_conditional_entry_ceiling` it never drops the breakout
    level when a pullback level is also present.
    """
    action_now = str(candidate.get("suggested_action_now") or candidate.get("action_now") or "").strip().upper()
    if action_now in _NOW_BUY_ACTIONS:
        return None
    structured = candidate.get("structured_decision") if isinstance(candidate.get("structured_decision"), Mapping) else {}
    exec_levels = structured.get("execution_levels") if isinstance(structured.get("execution_levels"), Mapping) else {}
    levels = exec_levels.get("levels") if isinstance(exec_levels.get("levels"), list) else []
    pullback: list[float] = []
    breakout: list[float] = []
    for item in levels:
        if not isinstance(item, Mapping):
            continue
        ltype = str(item.get("level_type") or "").strip().upper()
        if ltype == "PULLBACK":
            val = _num(item.get("high")) or _num(item.get("price")) or _num(item.get("low"))
            if val and val > 0:
                pullback.append(val)
        elif ltype == "BREAKOUT":
            val = _num(item.get("price")) or _num(item.get("low")) or _num(item.get("high"))
            if val and val > 0:
                breakout.append(val)
    if pullback and breakout:
        return {"kind": "EITHER", "pullback_high": max(pullback), "breakout_low": min(breakout)}
    if pullback:
        return {"kind": "PULLBACK", "pullback_high": max(pullback)}
    if breakout:
        return {"kind": "BREAKOUT", "breakout_low": min(breakout)}
    return None


def evaluate_prism_buy_gate(
    candidate: Mapping[str, Any],
    *,
    current_price: float,
    regime: str,
    slots_used: int,
    max_slots: int = 10,
    same_sector_count: int = 0,
    max_same_sector: int = 3,
    policy: AutotraderPolicy | None = None,
    defer_price: bool = False,
    defer_trigger: bool = False,
    evaluate_entry_conditions: bool = False,
    market: str | None = None,
    now: datetime | None = None,
    daily_bars: Mapping[date, Any] | None = None,
    retested_at: datetime | None = None,
) -> PrismBuyGateResult:
    """``defer_trigger`` leaves a triggered-only plan's price level to the fill: queueing a plan
    that is waiting for its level must not require the price to be at that level already."""
    policy = policy or AutotraderPolicy()
    normalized_regime = str(regime or "constructive_but_selective").strip().lower()
    rule = REGIME_BUY_RULES.get(normalized_regime, REGIME_BUY_RULES["constructive_but_selective"])
    reasons: list[str] = []
    if evaluate_entry_conditions:
        try:
            conditions = _candidate_entry_conditions(candidate)
            if conditions and not defer_trigger:
                blocker = _entry_condition_blocker(conditions, current_price, market=market, now=now,
                                                   bars=daily_bars, retested_at=retested_at)
                if blocker:
                    reasons.append(blocker)
        except StructuredDecisionValidationError:
            reasons.append("invalid_entry_conditions")

    valid_price = current_price is not None and math.isfinite(current_price) and current_price > 0
    if not valid_price and not defer_price:
        return PrismBuyGateResult(False, 0.0, rule["min_score"], normalized_regime, 0.0, 0.0, 0.0, 0.0, 0.0,
                                  (*reasons, "invalid_price"))

    stance = str(candidate.get("stance") or "").strip().upper()
    action_now = str(candidate.get("suggested_action_now") or candidate.get("action_now") or "").strip().upper()
    action_trig = str(candidate.get("suggested_action_if_triggered") or candidate.get("action_if_triggered") or "").strip().upper()
    risk_action = str(candidate.get("risk_action") or "NONE").strip().upper()

    if stance != "BULLISH":
        reasons.append("non_bullish_stance")
    if risk_action in {"EXIT", "STOP_LOSS", "REDUCE_RISK"}:
        reasons.append("conflicting_risk_action")
    if action_now not in _NOW_BUY_ACTIONS and action_trig not in {"STARTER_IF_TRIGGERED", "ADD_IF_TRIGGERED"}:
        reasons.append("no_actionable_or_conditional_buy_intent")
    # A triggered-only plan is not a buy at today's price: 058470 was bought 8.6%
    # above its 48,500-48,900 pullback zone.
    trigger = _conditional_entry_ceiling(candidate)
    if trigger is not None and valid_price and not defer_trigger:
        kind, level = trigger
        if (kind == "PULLBACK" and current_price > level) or (kind == "BREAKOUT" and current_price < level):
            reasons.append(f"entry_trigger_not_met:{kind.lower()}")

    if slots_used >= max_slots:
        reasons.append("max_slots_reached")
    sector = str(candidate.get("sector") or "").strip()
    if sector and sector.upper() != "UNKNOWN" and same_sector_count >= max_same_sector:
        reasons.append("sector_cap_reached")

    score = _derive_candidate_score(candidate)
    if score < rule["min_score"]:
        reasons.append(f"score_below_floor:{score:.2f}<{rule['min_score']:.2f}")

    if not valid_price:
        return PrismBuyGateResult(not reasons, score, rule["min_score"], normalized_regime,
                                  0.0, 0.0, 0.0, 0.0, 0.0, tuple(reasons))

    stop_loss, target_price = _derive_stop_and_target(
        candidate,
        current_price=current_price,
        default_stop_pct=policy.default_stop_loss_pct,
        default_target_pct=policy.default_target_profit_pct,
        min_stop_pct=policy.min_stop_distance_pct,
    )
    if stop_loss <= 0 or stop_loss >= current_price:
        reasons.append("invalid_stop_loss")
        stop_dist_pct = 100.0
    else:
        stop_dist_pct = (current_price - stop_loss) / current_price * 100.0
        if stop_dist_pct > rule["max_loss_pct"] + 1e-6:
            reasons.append(f"stop_too_wide:{stop_dist_pct:.2f}%>{rule['max_loss_pct']:.2f}%")

    if target_price <= current_price or stop_loss >= current_price:
        rr = 0.0
        reasons.append("invalid_target_price")
    else:
        rr = (target_price - current_price) / max(current_price - stop_loss, 1e-9)
        if rr + 1e-6 < rule["rr_floor"]:
            reasons.append(f"rr_below_floor:{rr:.2f}<{rule['rr_floor']:.2f}")

    slot_fraction = compute_micro_split_fraction(score, stop_dist_pct, enabled=policy.micro_split_enabled)
    return PrismBuyGateResult(
        allowed=len(reasons) == 0,
        effective_score=score,
        required_score=rule["min_score"],
        regime=normalized_regime,
        stop_loss=stop_loss,
        target_price=target_price,
        reward_risk=round(rr, 3),
        stop_distance_pct=round(stop_dist_pct, 3),
        slot_fraction=slot_fraction,
        reasons=tuple(reasons),
    )


def _initialize_lane_schema(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS autotrader_entry_skips (
            market TEXT NOT NULL, session_date TEXT NOT NULL, ticker TEXT NOT NULL,
            intent_id TEXT NOT NULL, reason TEXT NOT NULL, detail TEXT, observed_at TEXT NOT NULL,
            PRIMARY KEY(intent_id, reason, session_date))
    """)
    for table, columns in (
        ("autotrader_pending_entries", {"matrix_total": "REAL", "earnings_date": "TEXT"}),
        ("autotrader_positions", {"initial_stop": "REAL", "risk_budget_at_entry": "REAL", "atr_stop": "INTEGER",
                                  "breakeven_r": "REAL", "trail_multiple": "REAL", "breakeven_armed": "INTEGER",
                                  "highest_close": "REAL"}),
        ("autotrader_trades", {"initial_stop": "REAL", "risk_budget_at_entry": "REAL", "exit_stop": "REAL",
                               "gapped_below_stop": "INTEGER"}),
    ):
        existing = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, kind in columns.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")


def initialize_autotrader_db(db_path: Path, policy: AutotraderPolicy | None = None) -> None:
    policy = policy or AutotraderPolicy()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path, timeout=30)) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS autotrader_accounts (
                market TEXT PRIMARY KEY,
                currency TEXT NOT NULL,
                initial_capital REAL NOT NULL,
                cash REAL NOT NULL,
                started_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS autotrader_positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                display_name TEXT,
                sector TEXT,
                mode TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                buy_price REAL NOT NULL,
                current_price REAL NOT NULL,
                peak_price REAL NOT NULL,
                stop_loss REAL NOT NULL,
                target_price REAL NOT NULL,
                slot_fraction REAL NOT NULL DEFAULT 1.0,
                runner_active INTEGER NOT NULL DEFAULT 0,
                buy_score REAL,
                regime TEXT,
                source_run_id TEXT,
                opened_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(market, ticker, mode)
            );
            CREATE TABLE IF NOT EXISTS autotrader_pending_entries (
                intent_id TEXT PRIMARY KEY,
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                display_name TEXT,
                sector TEXT,
                mode TEXT NOT NULL,
                reference_price REAL NOT NULL,
                max_entry_price REAL NOT NULL,
                stop_loss REAL NOT NULL,
                target_price REAL NOT NULL,
                slot_fraction REAL NOT NULL,
                buy_score REAL NOT NULL,
                regime TEXT NOT NULL,
                source_run_id TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS autotrader_order_intents (
                intent_id TEXT PRIMARY KEY,
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                side TEXT NOT NULL,
                mode TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                broker_order_no TEXT,
                status TEXT NOT NULL,
                reason TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS autotrader_trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                intent_id TEXT UNIQUE,
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                display_name TEXT,
                sector TEXT,
                mode TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                buy_price REAL NOT NULL,
                sell_price REAL NOT NULL,
                fee_and_tax REAL NOT NULL,
                net_pnl REAL NOT NULL,
                return_pct REAL NOT NULL,
                slot_fraction REAL NOT NULL,
                holding_days INTEGER NOT NULL,
                exit_reason TEXT NOT NULL,
                source_run_id TEXT,
                opened_at TEXT NOT NULL,
                closed_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS autotrader_equity_curve (
                market TEXT NOT NULL,
                mode TEXT NOT NULL,
                session_date TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                nav REAL NOT NULL,
                cash REAL NOT NULL,
                positions_value REAL NOT NULL,
                return_pct REAL NOT NULL,
                open_slots INTEGER NOT NULL,
                PRIMARY KEY (market, mode, session_date)
            );
            CREATE TABLE IF NOT EXISTS autotrader_notifications (
                delivery_key TEXT PRIMARY KEY,
                market TEXT NOT NULL,
                kind TEXT NOT NULL,
                message TEXT NOT NULL,
                sent INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute("BEGIN IMMEDIATE")
        trade_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(autotrader_trades)")}
        for column, kind in (
            ("max_favorable_pct", "REAL"), ("fee", "REAL"), ("tax", "REAL"), ("slippage", "REAL"),
            ("price_evidence", "TEXT"), ("original_decision_id", "TEXT"), ("reconcile_key", "TEXT"),
        ):
            if column not in trade_columns:
                conn.execute(f"ALTER TABLE autotrader_trades ADD COLUMN {column} {kind}")
        position_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(autotrader_positions)")}
        for column, kind in (
            ("entry_slippage", "REAL"), ("entry_price_evidence", "TEXT"), ("original_decision_id", "TEXT"),
        ):
            if column not in position_columns:
                conn.execute(f"ALTER TABLE autotrader_positions ADD COLUMN {column} {kind}")
        pending_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(autotrader_pending_entries)")}
        if "min_entry_price" not in pending_columns:
            conn.execute("ALTER TABLE autotrader_pending_entries ADD COLUMN min_entry_price REAL")
        # The plan's trigger decides at the fill, from the live price, whether to buy, keep waiting or
        # cancel; the analysis it came from keeps one name from being bought twice on one report.
        for column, kind in (("trigger_kind", "TEXT"), ("pullback_ceiling", "REAL"), ("analysis_run_id", "TEXT")):
            if column not in pending_columns:
                conn.execute(f"ALTER TABLE autotrader_pending_entries ADD COLUMN {column} {kind}")
        if policy.has_lane_options:
            _initialize_lane_schema(conn)
        now_iso = datetime.now(timezone.utc).isoformat()
        for market, capital in (("KR", policy.kr_initial_capital), ("US", policy.us_initial_capital)):
            conn.execute(
                "INSERT OR IGNORE INTO autotrader_accounts (market, currency, initial_capital, cash, started_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (market, MARKET_CURRENCIES[market], float(capital), float(capital), now_iso, now_iso),
            )
        conn.commit()


def evaluate_live_promotion_gate(
    db_path: Path,
    market: str,
    *,
    min_vts_trades: int = 20,
) -> dict[str, Any]:
    """Legacy simulator rows do not constitute reconciled VTS promotion evidence."""
    return {
        "eligible": False,
        "closed_vts_trades": 0,
        "closed_burn_in_trades": 0,
        "required_trades": min_vts_trades,
        "blockers": ["LIVE_PROMOTION_GATE_BLOCKED", "NATIVE_VTS_SETTLEMENT_REVIEW_REQUIRED"],
    }


def summarize_profit_capture(trades: list[Mapping[str, Any]], *, big_move_pct: float = 20.0) -> dict[str, Any]:
    """How much of each trade's best unrealized gain was kept (PRISM's "selling leaders early" check).

    ``max_favorable_pct`` is the peak gain from the fill price while held. Trades
    closed before the column existed have no value and are left out.
    """
    measured = [t for t in trades if _num(t.get("max_favorable_pct")) is not None]
    movers = [t for t in measured if float(t["max_favorable_pct"]) >= big_move_pct]

    def median(values: list[float]) -> float | None:
        if not values:
            return None
        ordered = sorted(values)
        mid = len(ordered) // 2
        return round(ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2.0, 2)

    return {
        "measured_trades": len(measured),
        "median_max_favorable_pct": median([float(t["max_favorable_pct"]) for t in measured]),
        "big_move_threshold_pct": big_move_pct,
        "big_move_trades": len(movers),
        "big_move_median_realized_pct": median([float(t["return_pct"]) for t in movers]),
        "big_move_median_peak_pct": median([float(t["max_favorable_pct"]) for t in movers]),
    }


def compute_performance_metrics(db_path: Path, market: str, mode: str) -> dict[str, Any]:
    market = market.upper()
    with closing(sqlite3.connect(db_path, timeout=20)) as conn, conn:
        conn.row_factory = sqlite3.Row
        acct = conn.execute("SELECT * FROM autotrader_accounts WHERE market=?", (market,)).fetchone()
        positions = [dict(r) for r in conn.execute(
            "SELECT * FROM autotrader_positions WHERE market=? AND mode=? ORDER BY opened_at ASC",
            (market, mode),
        )]
        trades = [dict(r) for r in conn.execute(
            "SELECT * FROM autotrader_trades WHERE market=? AND mode=? ORDER BY closed_at DESC",
            (market, mode),
        )]
        curve = [dict(r) for r in conn.execute(
            "SELECT * FROM autotrader_equity_curve WHERE market=? AND mode=? ORDER BY session_date ASC",
            (market, mode),
        )]
        pending = [dict(r) for r in conn.execute(
            "SELECT * FROM autotrader_pending_entries WHERE market=? AND mode=? AND status='QUEUED' ORDER BY buy_score DESC",
            (market, mode),
        )]

    initial = float(acct["initial_capital"]) if acct else (10_000_000.0 if market == "KR" else 10_000.0)
    cash = float(acct["cash"]) if acct else initial
    pos_value = sum(float(p["current_price"]) * int(p["quantity"]) for p in positions)
    nav = cash + pos_value
    season_return_pct = (nav - initial) / initial * 100.0 if initial > 0 else 0.0

    wins = [float(t["return_pct"]) for t in trades if float(t["return_pct"]) > 0]
    losses = [float(t["return_pct"]) for t in trades if float(t["return_pct"]) <= 0]
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    payoff_ratio = (avg_win / abs(avg_loss)) if avg_loss < 0 else (round(avg_win, 2) if wins else 0.0)
    slot_return_pct = sum(float(t["return_pct"]) * (float(t["slot_fraction"]) / 10.0) for t in trades)

    peak = initial
    mdd_pct = 0.0
    for point in curve:
        val = float(point["nav"])
        peak = max(peak, val)
        if peak > 0:
            mdd_pct = min(mdd_pct, (val - peak) / peak * 100.0)
    peak = max(peak, nav)
    if peak > 0:
        mdd_pct = min(mdd_pct, (nav - peak) / peak * 100.0)

    capture = summarize_profit_capture(trades)

    return {
        "market": market,
        "currency": MARKET_CURRENCIES[market],
        "mode": mode,
        "started_at": acct["started_at"] if acct else None,
        "initial_capital": round(initial, 2),
        "cash": round(cash, 2),
        "positions_value": round(pos_value, 2),
        "nav": round(nav, 2),
        "cash_ratio_pct": round((cash / nav * 100.0) if nav > 0 else 100.0, 2),
        "season_return_pct": round(season_return_pct, 2),
        "slot_realized_return_pct": round(slot_return_pct, 2),
        "closed_trades": len(trades),
        "win_count": len(wins),
        "loss_count": len(losses),
        "win_rate_pct": round((len(wins) / len(trades) * 100.0), 2) if trades else 0.0,
        "avg_win_pct": round(avg_win, 2),
        "avg_loss_pct": round(avg_loss, 2),
        "payoff_ratio": round(payoff_ratio, 2),
        "max_drawdown_pct": round(mdd_pct, 2),
        "profit_capture": capture,
        "open_slots": len(positions),
        "positions": positions,
        "pending_entries": pending,
        "recent_trades": trades[:50],
        "equity_curve": curve,
    }


def format_buy_telegram_message(market: str, ticker: str, name: str, price: float, qty: int, gate: PrismBuyGateResult, mode: str) -> str:
    unit = "원" if market == "KR" else "USD"
    price_str = f"{price:,.0f}원" if market == "KR" else f"${price:,.2f}"
    stop_str = f"{gate.stop_loss:,.0f}원" if market == "KR" else f"${gate.stop_loss:,.2f}"
    target_str = f"{gate.target_price:,.0f}원" if market == "KR" else f"${gate.target_price:,.2f}"
    exit_line = (f"• 목표가: {target_str} | 손절가: {stop_str} (손익비 {gate.reward_risk:.2f})"
                 if gate.target_price else f"• 본전·추적 청산 | 초기 손절가: {stop_str}")
    mode_badge = {"shadow": "🧪 모의(Shadow)", "kis_vts": "🧪 KIS 모의투자", "kis_live": "💰 KIS 실전투자"}.get(mode, mode)
    notional = price * qty
    notional_str = f"{notional:,.0f}{unit}" if market == "KR" else f"${notional:,.2f}"
    return (
        f"📈 매수 체결 [{mode_badge}]\n"
        f"• 종목: {name} ({ticker})\n"
        f"• 체결가/수량: {price_str} × {qty}주 ({notional_str})\n"
        f"• 슬롯 비중: 1슬롯의 {gate.slot_fraction * 100:.0f}% (점수 {gate.effective_score:.1f}/10, 국면 {gate.regime})\n"
        f"{exit_line}"
    )


def format_sell_telegram_message(
    market: str,
    ticker: str,
    name: str,
    buy_price: float,
    sell_price: float,
    qty: int,
    return_pct: float,
    holding_days: int,
    reason: str,
    mode: str,
) -> str:
    buy_str = f"{buy_price:,.0f}원" if market == "KR" else f"${buy_price:,.2f}"
    sell_str = f"{sell_price:,.0f}원" if market == "KR" else f"${sell_price:,.2f}"
    arrow = "⬆️" if return_pct > 0 else ("⬇️" if return_pct < 0 else "➖")
    mode_badge = {"shadow": "🧪 모의(Shadow)", "kis_vts": "🧪 KIS 모의투자", "kis_live": "💰 KIS 실전투자"}.get(mode, mode)
    return (
        f"📉 매도 체결 [{mode_badge}]\n"
        f"• 종목: {name} ({ticker}) {qty}주\n"
        f"• 매수가: {buy_str} → 매도가: {sell_str}\n"
        f"• 실현 수익률: {arrow} {return_pct:+.2f}% (보유 {holding_days}일)\n"
        f"• 매도 사유: {reason}"
    )


def format_portfolio_telegram_report(kr_metrics: Mapping[str, Any], us_metrics: Mapping[str, Any], *, now_kst: datetime) -> str:
    mode = str(kr_metrics.get("mode") or "shadow")
    badge = "💰 실전투자" if mode == "kis_live" else "🧪 모의투자"
    lines = [
        f"📊 TradingAgents 자동매매 포트폴리오 리포트 ({badge})",
        f"🕐 {now_kst.strftime('%Y-%m-%d %H:%M')} KST",
        "",
        f"🇰🇷 한국 포트폴리오 ({kr_metrics['open_slots']}/10 슬롯)",
        f"• 총 자산: {kr_metrics['nav']:,.0f}원 ({kr_metrics['season_return_pct']:+.2f}%)",
        f"• 현금 비중: {kr_metrics['cash']:,.0f}원 ({kr_metrics['cash_ratio_pct']:.1f}%)",
        f"• 청산 {kr_metrics['closed_trades']}건 | 승률 {kr_metrics['win_rate_pct']:.1f}% | 평균수익 {kr_metrics['avg_win_pct']:+.2f}% | 평균손실 {kr_metrics['avg_loss_pct']:+.2f}% | 손익비 {kr_metrics['payoff_ratio']:.2f}",
        "",
        f"🇺🇸 미국 포트폴리오 ({us_metrics['open_slots']}/10 슬롯)",
        f"• 총 자산: ${us_metrics['nav']:,.2f} ({us_metrics['season_return_pct']:+.2f}%)",
        f"• 현금 비중: ${us_metrics['cash']:,.2f} ({us_metrics['cash_ratio_pct']:.1f}%)",
        f"• 청산 {us_metrics['closed_trades']}건 | 승률 {us_metrics['win_rate_pct']:.1f}% | 평균수익 {us_metrics['avg_win_pct']:+.2f}% | 평균손실 {us_metrics['avg_loss_pct']:+.2f}% | 손익비 {us_metrics['payoff_ratio']:.2f}",
    ]
    return "\n".join(lines)


def _default_session_resolver(*, market: str, now_local: datetime) -> dict[str, Any]:
    from tradingagents.execution.paper_runtime import _runtime_session
    return _runtime_session(market=market.lower(), now_local=now_local)


_CAPACITY_GATE_REASONS = frozenset({"max_slots_reached", "sector_cap_reached"})
_US_EXCHANGE_CACHE: dict[str, str] = {}


def _us_symbol(ticker: str) -> str:
    return str(ticker or "").strip().upper().split(":")[-1]


_SHARED_KIS_QUOTE_CLIENT: Any | None = None


def _shared_kis_quote_client() -> Any:
    """One read-only KIS client per process: a new client per symbol re-reads credentials and
    token state for every quote of every tick."""
    global _SHARED_KIS_QUOTE_CLIENT
    if _SHARED_KIS_QUOTE_CLIENT is None:
        from tradingagents.portfolio.kis import KisClient
        _SHARED_KIS_QUOTE_CLIENT = KisClient.from_api_keys(environment="real")
    return _SHARED_KIS_QUOTE_CLIENT


def _load_us_last_price(ticker: str, client: Any | None = None, clock: Callable[[], datetime] | None = None) -> float | None:
    """Dated KIS price for a US listing: the last completed one-minute close.

    The overseas current-price response carries no trade date or clock, so an old
    price was indistinguishable from a fresh one and could fill a shadow entry or
    exit. This uses the dated minute bar the paper lane uses and refuses a bar
    that is not from today's open session or older than two minutes.
    """
    from tradingagents.charting.bars import instant
    from tradingagents.charting.capture import normalize_kis_bars
    from tradingagents.scheduled.market_calendar import market_session_state

    symbol = _us_symbol(ticker)
    if not symbol or not symbol[0].isalpha():
        return None
    if client is None:
        client = _shared_kis_quote_client()
    now = instant((clock or (lambda: datetime.now(timezone.utc)))())
    if now is None:
        return None
    zone = ZoneInfo("America/New_York")
    cached = _US_EXCHANGE_CACHE.get(symbol)
    for exchange in tuple(dict.fromkeys(([cached] if cached else []) + ["NAS", "NYS", "AMS"])):
        try:
            payload = client.overseas_time_itemchartprice(symbol, exchange=exchange, nmin="1", include_previous="0")
            chart = payload[0] if isinstance(payload, tuple) else payload
            if not isinstance(chart, dict) or str(chart.get("rt_cd")) != "0":
                continue
            rows = chart.get("output2")
            if not isinstance(rows, list) or not rows or any(not isinstance(r, dict) for r in rows):
                continue
            bars = [b for b in normalize_kis_bars(rows, observed_at=now, timezone_name="America/New_York")
                    if instant(b["available_at"]).astimezone(zone).date() == now.astimezone(zone).date()]
            if not bars:
                continue
            latest = max(bars, key=lambda b: instant(b["available_at"]))
            quote_at = instant(latest["available_at"])
            if not 0 <= (now - quote_at).total_seconds() <= 120:
                continue
            if not market_session_state(market="us", now_local=quote_at).get("is_open"):
                continue
            price = _num(latest.get("close"))
        except Exception:
            continue
        if price is not None and price > 0:
            _US_EXCHANGE_CACHE[symbol] = exchange
            return float(price)
    return None


def _load_kr_last_price(ticker: str, client: Any | None = None, clock: Callable[[], datetime] | None = None) -> float | None:
    """Dated KIS price for a KR listing: the last completed one-minute close.

    The research quote provider reads FHKST01010100, which carries no trade
    date or clock, so it rejected every KR quote and the shadow lane could never
    fill a KR entry. This uses the same dated minute bar plus order-book clock
    check as the paper lane, so an old or future price is still refused.
    """
    from tradingagents.execution.paper_quotes import ReadOnlyPaperQuotes

    symbol = str(ticker or "").strip().upper().split(":")[-1]
    try:
        quotes, _blockers = ReadOnlyPaperQuotes(client=client, clock=clock).fetch([symbol], market="kr")
    except Exception:
        return None
    price = _num((quotes.get(symbol) or {}).get("price_krw"))
    return float(price) if price is not None and price > 0 else None


DEFAULT_MARKET_REGIME = "constructive_but_selective"


def _resolve_market_regime(
    run_dir: Path | None, manifest: Mapping[str, Any] | None, candidates_payload: Mapping[str, Any],
) -> tuple[str, str]:
    """The regime the run's analysis produced, and where it came from.

    The candidates file the producer writes holds only the candidates, so the old
    lookup of ``batch_metrics`` in it always fell through to the default and the
    regime-specific score and reward:risk floors never applied. The regime lives in
    the same run's ``portfolio_report.json`` and is derivable from the manifest's
    ``batch_metrics``; the default is reported as such rather than passed off as data.
    """
    def usable(value: Any) -> str | None:
        text = str(value or "").strip().lower()
        return text if text in REGIME_BUY_RULES else None

    found = usable((candidates_payload.get("batch_metrics") or {}).get("market_regime"))
    if found:
        return found, "candidates_file"
    if run_dir is not None:
        try:
            report = json.loads((run_dir / "portfolio-private" / "portfolio_report.json").read_text(encoding="utf-8"))
            found = usable(report.get("market_regime")) if isinstance(report, Mapping) else None
        except Exception:
            found = None
        if found:
            return found, "portfolio_report"
    metrics = (manifest or {}).get("batch_metrics")
    if isinstance(metrics, Mapping) and metrics:
        from tradingagents.portfolio.gates import infer_market_regime

        try:
            found = usable(infer_market_regime(dict(metrics)))
        except Exception:
            found = None
        if found:
            return found, "manifest_batch_metrics"
    return DEFAULT_MARKET_REGIME, "default"


def _default_quote_loader(market: str, ticker: str, now: datetime) -> float | None:
    """Live last price for the shadow lane, or None when KIS has no usable quote."""
    try:
        if str(market).upper() == "US":
            return _load_us_last_price(ticker)
        return _load_kr_last_price(ticker)
    except Exception:
        return None


def _default_telegram_sender() -> TelegramBotClient | None:
    """Resolve the TradingAgents private sender using the local project scope."""
    try:
        return TelegramBotClient.from_env(source="prism_autotrader")
    except NotificationError:
        return None


def _default_broker_executor(mode: str, market: str, side: str, ticker: str, quantity: int, price: float, now: datetime) -> dict[str, Any]:
    if mode != "shadow":
        raise ValueError("Only the shadow lane can use the local fill simulator")
    return {"accepted": True, "order_no": f"SHADOW-{market}-{int(now.timestamp())}", "fill_price": price}


def risk_exit_reason(*, price, entry, stop, target, peak, runner, days, risk, policy,
                     absolute_stop_pct=7.0, time_exit=None):
    ret = (price - entry) / entry * 100.0
    if price <= stop:
        return f"손절가 도달 ({stop:,.2f})"
    if absolute_stop_pct is not None and ret <= -absolute_stop_pct:
        return f"절대 손절 한도 도달 ({ret:.2f}%)"
    if risk in {"STOP_LOSS", "EXIT"}:
        return f"AI 리스크 청산 ({risk})"
    if time_exit is not None:
        return time_exit
    if runner:
        drawdown = (peak - price) / peak * 100.0
        if price <= entry * 1.005:
            return "주도주 본전 보호선 이탈"
        if drawdown >= policy.runner_trail_drawdown_pct:
            return f"주도주 고점 대비 -{drawdown:.1f}% 트레일링 청산"
    elif price >= target:
        return f"목표가 달성 ({target:,.2f})"
    elif days >= policy.losing_time_stop_days and ret < 0:
        return f"{days}일 보유 손실 시간청산 ({ret:.2f}%)"
    return None


_REPUBLISHING_RUN_MODES = frozenset({"overlay_only", "selective_rerun_only"})
_MAX_ANALYSIS_LINEAGE = 64
_SAFE_RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,200}")
_RUN_SCAN_MARGIN = timedelta(hours=48)
_RUN_FOLDER_STAMP = re.compile(r"^(\d{8}T\d{6})")


def _run_folder_started(name: str) -> datetime | None:
    match = _RUN_FOLDER_STAMP.match(name)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


class PrismAutoTrader:
    """Local simulation or independent candidate generation."""

    def __init__(
        self,
        archive_dir: Path,
        state_dir: Path,
        *,
        policy: AutotraderPolicy | None = None,
        clock: Callable[[], datetime] | None = None,
        session_resolver: Callable[..., dict[str, Any]] | None = None,
        quote_loader: Callable[[str, str, datetime], float | None] | None = None,
        broker_executor: Callable[[str, str, str, str, int, float, datetime], dict[str, Any]] | None = None,
        telegram_sender: TelegramBotClient | Callable[[str], bool] | None = None,
        bars_loader: Callable[[str, str, date, date], Mapping[date, Any]] | None = None,
        instrument_loader: Callable[[str, str], str | None] | None = None,
        earnings_loader: Callable[[str, str, Mapping], date | str | None] | None = None,
        fill_price_evidence: Callable[[datetime, datetime], dict[str, str | None]] | None = None,
        ledger_path: Path | None = None,
    ) -> None:
        self.archive_dir = Path(archive_dir)
        self.state_dir = Path(state_dir)
        self.policy = policy or AutotraderPolicy()
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.session_resolver = session_resolver or _default_session_resolver
        self.quote_loader = quote_loader or _default_quote_loader
        self._fill_price_evidence = fill_price_evidence
        self.broker_executor = broker_executor or _default_broker_executor
        self.telegram_sender = telegram_sender
        self._bars_loader = bars_loader
        self.instrument_loader = instrument_loader or lane_options.default_instrument_loader
        self.earnings_loader = earnings_loader or lane_options.default_earnings_loader
        self._bars_cache: dict[tuple[str, str, date, date], Mapping[date, Any]] = {}
        self._instrument_kinds: dict[tuple[str, str], str] = {}
        self.db_path = Path(ledger_path) if ledger_path is not None else self.archive_dir / "paper" / "autotrader.sqlite"
        if self.policy.mode == "shadow" and self.policy.enabled is True and not self.policy.kill_switch and not (self.state_dir / "HALT").exists():
            initialize_autotrader_db(self.db_path, self.policy)

    def _now(self) -> datetime:
        at = instant(self.clock())
        if at is None:
            raise ValueError("Aware autotrader clock required")
        return at

    def _latest_market_run(self, market: str, now: datetime) -> tuple[Path | None, dict[str, Any] | None]:
        runs_root = self.archive_dir / "runs"
        if not runs_root.is_dir():
            return None, None
        ttl = timedelta(hours=self.policy.session_entry_ttl_hours)
        # Run folders are named by start time and visited newest first. A run that
        # started long before the entry window cannot have finished inside it, so
        # stop there instead of opening every archived manifest (thousands of
        # reads per tick on the archive drive). The margin absorbs long runs and
        # local-time folder names.
        oldest_start = now - ttl - _RUN_SCAN_MARGIN
        for year_dir in sorted((p for p in runs_root.iterdir() if p.is_dir()), reverse=True):
            if year_dir.name.isdigit() and int(year_dir.name) < oldest_start.year:
                break
            for run_dir in sorted((p for p in year_dir.iterdir() if p.is_dir()), reverse=True):
                started = _run_folder_started(run_dir.name)
                if started is not None and started < oldest_start:
                    break
                manifest_path = run_dir / "run.json"
                candidates_path = run_dir / "portfolio-private" / "portfolio_candidates.json"
                if not manifest_path.is_file() or not candidates_path.is_file():
                    continue
                try:
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    if str((manifest.get("settings") or {}).get("market") or "").upper() != market.upper():
                        continue
                    finished = instant(manifest.get("finished_at"))
                    if finished is None or not timedelta(0) <= (now - finished) <= ttl:
                        continue
                    if str(manifest.get("status") or "").lower() not in {"success", "partial_failure"}:
                        continue
                    return run_dir, manifest
                except Exception:
                    continue
        return None, None

    def _analysis_lineage(
        self, manifest: Mapping[str, Any] | None, market: str, now: datetime,
    ) -> tuple[tuple[str, datetime | None] | None, dict[str, tuple[str, datetime | None]]]:
        """The analysis a run descends from, and the tickers a verified selective rerun researched anew.

        Minute overlays and selective reruns re-publish research with fresh clocks and new run ids. Entry
        freshness and "already bought on this analysis" belong to the analysis that produced the thesis, not
        to the latest re-publication. Returns ``(root, overrides)``: ``root`` is (run id, finish time) of the
        full run, or None when the lineage cannot be followed to one (no carried-forward name may then be
        entered); ``overrides`` maps a ticker whose research a *verified* selective rerun actually redid to
        that rerun, which is its own analysis.
        """
        overrides: dict[str, tuple[str, datetime | None]] = {}
        if not isinstance(manifest, Mapping):
            return None, overrides
        runs_root = self.archive_dir / "runs"
        current: Mapping[str, Any] = manifest
        seen: set[str] = set()
        for _ in range(_MAX_ANALYSIS_LINEAGE):
            run_id = str(current.get("run_id") or "").strip()
            if not run_id or run_id in seen:
                return None, overrides
            seen.add(run_id)
            mode = str((current.get("settings") or {}).get("run_mode") or "full").strip().lower()
            if mode not in _REPUBLISHING_RUN_MODES:
                return (run_id, instant(current.get("finished_at"))), overrides
            if mode == "selective_rerun_only":
                # A revision that does not verify vouches for nothing, and the report built on it cannot
                # borrow an ancestor's identity either: no entry is opened from this lineage at all.
                try:
                    from tradingagents.scheduled.research_refresh import verified_revision

                    verified = bool(verified_revision(self.archive_dir, current, market=market, now=now))
                except Exception:
                    verified = False
                finished = instant(current.get("finished_at"))
                if not verified or finished is None or finished > now:
                    return None, {}
                for target in (((current.get("research_refresh") or {}).get("plan") or {}).get("targets") or []):
                    overrides.setdefault(str(target).strip().upper(), (run_id, finished))
            source = str(current.get("overlay_source_run_id") or "").strip()
            if not _SAFE_RUN_ID.fullmatch(source) or source in seen:
                return None, overrides
            found = next(iter(runs_root.glob(f"*/{source}/run.json")), None)
            if found is None:
                return None, overrides
            try:
                loaded = json.loads(found.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None, overrides
            if not isinstance(loaded, Mapping):
                return None, overrides
            current = loaded
        return None, overrides

    def _queue_notification(self, conn: sqlite3.Connection, market: str, kind: str, key: str, message: str, now: datetime) -> None:
        """Record the message in the same transaction as the fill it reports; it is sent only after that commit."""
        conn.execute(
            "INSERT OR IGNORE INTO autotrader_notifications (delivery_key, market, kind, message, sent, created_at) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (key, market, kind, message, now.isoformat()),
        )

    def _flush_notifications(self, conn: sqlite3.Connection, market: str, now: datetime) -> None:
        """Retry recent messages whose first delivery failed; never resend a delivered one."""
        if not (self.policy.telegram_enabled and self.telegram_sender is not None):
            return
        cutoff = (now - timedelta(hours=24)).isoformat()
        rows = conn.execute(
            "SELECT delivery_key, message FROM autotrader_notifications WHERE market=? AND sent=0 AND created_at>=? "
            "ORDER BY created_at ASC LIMIT 10",
            (market, cutoff),
        ).fetchall()
        sender = self.telegram_sender
        if isinstance(sender, TelegramBotClient):
            ledger = AtomicNotificationLedger(self.state_dir / "telegram-ledger.json")
            for key, message in rows:
                delivery_id = f"prism-autotrader:{key}"
                try:
                    sender.ensure_private_chat()
                    receipt = ledger.deliver(
                        event_key=delivery_id, chunks=[message], buttons=None, receipt_metadata=sender.receipt_metadata,
                        sender=lambda text, _: sender.send_message(text, delivery_id=delivery_id),
                        prevent_ambiguous_retries=True,
                    )
                except (NotificationError, OSError):
                    continue
                # A lost receipt stays in the queue for inspection without causing a resend.
                if receipt["status"] == "DELIVERY_UNKNOWN":
                    conn.execute("UPDATE autotrader_notifications SET sent=-1 WHERE delivery_key=?", (key,))
                elif receipt["status"] == "SENT" or receipt.get("reason") == "EVENT_ALREADY_DELIVERED":
                    conn.execute("UPDATE autotrader_notifications SET sent=1 WHERE delivery_key=?", (key,))
        else:
            for key, message in rows:
                if sender(message):
                    conn.execute("UPDATE autotrader_notifications SET sent=1 WHERE delivery_key=?", (key,))

    def _check_mode_safety(self, market: str) -> tuple[bool, list[str]]:
        blockers: list[str] = []
        if self.policy.enabled is not True:
            blockers.append("AUTOTRADER_DISABLED")
        if self.policy.kill_switch or (self.state_dir / "HALT").exists():
            blockers.append("KILL_SWITCH_ACTIVE")
        if self.policy.mode == "kis_live":
            blockers.append("LIVE_PROMOTION_GATE_BLOCKED")
        return len(blockers) == 0, blockers

    def _daily_bars(self, market: str, ticker: str, as_of: date, *, retry_empty: bool = False,
                    since: date | None = None) -> Mapping[date, Any]:
        """Only completed days. A condition gate may retry an empty result on its next check."""
        start = as_of - timedelta(days=RULES_HISTORY_CALENDAR_DAYS)
        start = min(start, since) if since is not None else start
        key = (market, ticker.upper(), as_of, start)
        if key not in self._bars_cache:
            loader = self._bars_loader
            try:
                if loader is None:
                    from .autotrader_replay import kis_bars_loader
                    loader = self._bars_loader = kis_bars_loader(require_volume=not self.policy.has_lane_options)
                bars = loader(market, ticker, start, as_of - timedelta(days=1))
            except Exception:
                bars = {}
            if not isinstance(bars, Mapping):
                bars = {}
            first_day = start if self.policy.has_lane_options else date.min
            self._bars_cache[key] = {d: b for d, b in bars.items()
                                     if type(d) is date and first_day <= d < as_of}
        bars = self._bars_cache[key]
        if retry_empty and not bars:
            del self._bars_cache[key]
        return bars

    def _rules_cache_path(self, market: str, as_of: date) -> Path:
        return self.state_dir / "rules-cache" / f"{market.lower()}-{as_of.isoformat()}.json"

    def _cached_rules(self, market: str, as_of: date) -> dict[str, Any]:
        path = self._rules_cache_path(market, as_of)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return payload if isinstance(payload, dict) else {}
        except (OSError, ValueError):
            return {}

    def _store_rules(self, market: str, as_of: date, payload: Mapping[str, Any]) -> None:
        try:
            atomic_write_json(self._rules_cache_path(market, as_of), dict(payload))
        except OSError:
            pass

    def _exposure(self, market: str, as_of: date, cache: dict[str, Any]) -> dict[str, Any]:
        from .rules_signal import market_exposure_state

        if isinstance(cache.get("exposure"), Mapping):
            return dict(cache["exposure"])
        bars = self._daily_bars(market, EXPOSURE_BENCHMARKS[market], as_of)
        state = market_exposure_state(
            bars, as_of,
            under_pressure_slot_ratio=self.policy.exposure_under_pressure_slot_ratio,
            correction_slot_ratio=self.policy.exposure_correction_slot_ratio,
        )
        result = {"benchmark": EXPOSURE_BENCHMARKS[market], "state": state.state, "slot_ratio": state.slot_ratio,
                  "reasons": list(state.reasons), "metrics": dict(state.metrics), "history_sessions": len(bars)}
        if bars:  # never cache a failed load; the next tick retries
            cache["exposure"] = result
        return result

    def _rules_signal(self, market: str, ticker: str, as_of: date, cache: dict[str, Any]) -> dict[str, Any]:
        from .rules_signal import trend_entry_signal

        signals = cache.setdefault("signals", {})
        if isinstance(signals.get(ticker), Mapping):
            return dict(signals[ticker])
        bars = self._daily_bars(market, ticker, as_of)
        sig = trend_entry_signal(bars, as_of)
        result = {"eligible": sig.eligible, "score": sig.score, "stop_distance_pct": sig.stop_distance_pct,
                  "reasons": list(sig.reasons), "metrics": dict(sig.metrics)}
        if bars:
            signals[ticker] = result
        return result

    def _rules_gate(self, cand: Mapping[str, Any], signal: Mapping[str, Any], *, ref_price: float, regime: str,
                    slots_used: int, same_sector_count: int) -> PrismBuyGateResult:
        """Buy gate for the rules lanes: the entry rule decides, LLM fields only veto (``rules_llm_veto``)."""
        from .rules_signal import llm_veto_reason

        reasons = [f"rules:{r}" for r in signal.get("reasons") or []]
        if self.policy.entry_mode == "rules_llm_veto":
            veto = llm_veto_reason(cand)
            if veto:
                reasons.append(f"veto:{veto}")
        if slots_used >= self.policy.max_slots:
            reasons.append("max_slots_reached")
        sector = str(cand.get("sector") or "").strip()
        if sector and sector.upper() != "UNKNOWN" and same_sector_count >= self.policy.max_same_sector:
            reasons.append("sector_cap_reached")
        stop_pct = float(signal.get("stop_distance_pct") or self.policy.default_stop_loss_pct)
        stop_loss = round(ref_price * (1.0 - stop_pct / 100.0), 4)
        target = round(ref_price * (1.0 + self.policy.default_target_profit_pct / 100.0), 4)
        score = float(signal.get("score") or 0.0)
        return PrismBuyGateResult(
            allowed=not reasons and bool(signal.get("eligible")), effective_score=score, required_score=0.0,
            regime=str(regime), stop_loss=stop_loss, target_price=target,
            reward_risk=round(self.policy.default_target_profit_pct / max(stop_pct, 1e-9), 3),
            stop_distance_pct=round(stop_pct, 3),
            slot_fraction=compute_micro_split_fraction(score, stop_pct, enabled=self.policy.micro_split_enabled),
            reasons=tuple(reasons) or (() if signal.get("eligible") else ("rules:not_eligible",)),
        )

    def _recent_loss_exit(self, conn: sqlite3.Connection, market: str, ticker: str, now: datetime) -> bool:
        hours = int(self.policy.loss_reentry_cooldown_hours)
        if hours <= 0:
            return False
        cutoff = now - timedelta(hours=hours)
        rows = conn.execute(
            "SELECT closed_at FROM autotrader_trades WHERE market=? AND mode=? AND upper(ticker)=? AND net_pnl<0",
            (market, self.policy.mode, ticker.upper()),
        ).fetchall()
        # closed_at strings may carry different UTC offsets, so compare parsed instants.
        return any((closed := instant(row[0])) is not None and closed >= cutoff for row in rows)

    def _entry_observation_due(self, ticker: str) -> bool:
        """Production checks every candidate; a replay can use different clocks per symbol."""
        return True

    def _entry_quote(self, market: str, ticker: str, now: datetime, *, require_fresh: bool = False) -> float | None:
        return self.quote_loader(market, ticker, now)

    def _shadow_fill(self, ticker: str, side: str, price: float, now: datetime) -> tuple[float, datetime] | None:
        """Resolve an authorized shadow order to a raw fill; the ledger applies costs."""
        return price, now

    def _shadow_quote_observed_at(self) -> datetime | None:
        if self._fill_price_evidence is not None:
            return None
        try:
            return instant(self.clock())
        except Exception:
            # A missing evidence timestamp must not prevent settlement.
            return None

    def _shadow_price_evidence(
        self, checked_at: datetime, filled_at: datetime, quote_observed_at: datetime | None,
    ) -> dict[str, str | None]:
        if self._fill_price_evidence is not None:
            return self._fill_price_evidence(checked_at, filled_at)
        source = "KIS_MINUTE_CLOSE" if self.quote_loader is _default_quote_loader else "INJECTED_QUOTE"
        return {"source": source, "observed_at": quote_observed_at.isoformat() if quote_observed_at else None}

    def _position_levels(self, pending, raw_fill, effective_buy):
        stop = min(float(pending["stop_loss"]), effective_buy * (1 - self.policy.min_stop_distance_pct / 100))
        return round(stop, 4), float(pending["target_price"])

    def _position_exit_reason(self, position, *, price, days, risk):
        if position.get("breakeven_r") and price <= position["stop_loss"]:
            if not position["breakeven_armed"]:
                return "INITIAL_STOP"
            return "TRAILING_STOP" if position["stop_loss"] > position["buy_price"] else "BREAKEVEN_STOP"
        return risk_exit_reason(
            price=price, entry=float(position["buy_price"]), stop=float(position["stop_loss"]),
            target=math.inf if position.get("breakeven_r") else float(position["target_price"]), peak=float(position["peak_price"]),
            runner=bool(position["runner_active"]), days=days, risk=risk, policy=self.policy,
            absolute_stop_pct=None if position.get("atr_stop") else 7.0,
        )

    def _lane_atr(self, market, ticker, day):
        try:
            sessions = _confirmation_sessions(market, day)
        except (ValueError, OverflowError):
            return None
        if len(sessions) < 2 or sessions[-1][0] != day:
            return None
        return lane_options.wilder_atr(self._daily_bars(market, ticker, day, retry_empty=True), sessions[-2][0])

    def _lane_levels(self, item, raw_price, entry, day):
        stop, target = self._position_levels(item, raw_price, entry)
        if self.policy.atr_stop_multiple:
            atr = self._lane_atr(item["market"], item["ticker"], day)
            if atr is None:
                return stop, target, "ATR_UNAVAILABLE"
            stop = min(stop, entry - self.policy.atr_stop_multiple * atr)
        distance_pct = (entry - stop) / entry * 100
        if stop <= 0 or (self.policy.max_stop_distance_pct and distance_pct > self.policy.max_stop_distance_pct):
            return stop, target, "STOP_TOO_WIDE"
        return stop, 0.0 if self.policy.exit_mode == "breakeven_trail" else target, None

    def _risk_quantity(self, market, entry, stop, nav, cash):
        return lane_options.risk_quantity(market, entry, stop, nav, cash, self.policy.fee_bps,
                                          self.policy.risk_per_trade_pct, self.policy.max_symbol_weight_pct)

    def _lane_trail(self, pos, price, day, zone):
        entry = pos["buy_price"]
        armed = pos["breakeven_armed"] or price >= entry + pos["breakeven_r"] * (entry - pos["initial_stop"])
        # Accumulate closes even before arming. Long-held positions can outlive the ATR lookback.
        opened = instant(pos["opened_at"]).astimezone(zone).date()
        highest = pos["highest_close"]
        stop = pos["stop_loss"]
        if opened < day:
            bars = self._daily_bars(pos["market"], pos["ticker"], day, since=opened, retry_empty=True)
            closes = (finite(getattr(b, "close", None)) for d, b in bars.items() if opened <= d < day)
            highest = max((c for c in closes if c is not None and c > 0), default=highest)
            if pos["highest_close"] is not None:
                highest = max(highest, pos["highest_close"])
        if armed:
            stop = max(stop, entry)
            if highest is not None:
                atr = self._lane_atr(pos["market"], pos["ticker"], day)
                if atr is not None:
                    stop = max(stop, highest - pos["trail_multiple"] * atr)
        return {"stop_loss": stop, "breakeven_armed": armed, "highest_close": highest}

    def _update_lane_trail(self, conn, pos, price, day, zone):
        levels = self._lane_trail(pos, price, day, zone)
        conn.execute("UPDATE autotrader_positions SET stop_loss=:stop_loss, breakeven_armed=:breakeven_armed, "
                     "highest_close=:highest_close WHERE id=:id", levels | {"id": pos["id"]})
        pos.update(levels)

    def _lane_entry_filter(self, item, day):
        market, ticker = item["market"], item["ticker"]
        if self.policy.universe_filter == "satellite_v1":
            # A queued name is re-checked every tick; ask the quote API only until it answers.
            classification = self._instrument_kinds.get((market, ticker))
            if classification is None:
                try:
                    classification = self.instrument_loader(market, ticker)
                except Exception:
                    classification = None
                if classification is not None:
                    self._instrument_kinds[market, ticker] = classification
            detail = lane_options.instrument_detail(market, ticker, classification)
            if detail:
                return "UNIVERSE_EXCLUDED", detail
        minimum = self.policy.min_avg_daily_value_kr if market == "KR" else self.policy.min_avg_daily_value_us
        if minimum:
            detail = lane_options.liquidity_detail(self._daily_bars(market, ticker, day, retry_empty=True), minimum)
            if detail:
                return "UNIVERSE_EXCLUDED", detail
        before, after = self.policy.earnings_blackout_before, self.policy.earnings_blackout_after
        if before or after:
            try:
                event = date.fromisoformat(item["earnings_date"])
            except (TypeError, ValueError):
                return "EARNINGS_DATE_UNKNOWN", None
            if lane_options.earnings_blocked(market, day, event, before, after):
                return "EARNINGS_BLACKOUT", event.isoformat()
        return None, None

    def _defer_shadow_buys(self, now: datetime) -> bool:
        return False

    def _execute_fill(self, market, side, ticker, quantity, price, now):
        return self.broker_executor(self.policy.mode, market, side, ticker, quantity, price, now)

    def _market_inputs(self, market: str, now: datetime):
        run_dir, manifest = self._latest_market_run(market, now)
        candidates_payload: dict[str, Any] = {}
        if run_dir is not None:
            try:
                candidates_payload = json.loads(
                    (run_dir / "portfolio-private" / "portfolio_candidates.json").read_text(encoding="utf-8")
                )
            except Exception:
                candidates_payload = {}
        analysis, overrides = self._analysis_lineage(manifest, market, now)
        regime, regime_source = _resolve_market_regime(run_dir, manifest, candidates_payload)
        return manifest, candidates_payload, analysis, overrides, regime, regime_source

    def _store_equity_point(self, conn, values):
        conn.execute(
            """
            INSERT OR REPLACE INTO autotrader_equity_curve
            (market, mode, session_date, observed_at, nav, cash, positions_value, return_pct, open_slots)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values,
        )

    def tick_market(self, market: str) -> dict[str, Any]:
        market = market.upper()
        if market not in {"KR", "US"}:
            raise ValueError(f"Unsupported market: {market}")
        now = self._now()
        zone = ZoneInfo(MARKET_ZONES[market])
        local_now = now.astimezone(zone)
        lane = self.policy.has_lane_options
        safe, blockers = self._check_mode_safety(market)
        candidate_runtime = None
        if self.policy.mode == "kis_vts":
            from . import prism_candidate_runtime
            if prism_candidate_runtime.observes(self.policy):
                candidate_runtime = prism_candidate_runtime
        session = self.session_resolver(market=market, now_local=now) if safe or candidate_runtime else {}
        is_open = bool(session.get("is_open") and session.get("phase") == "regular")

        if not safe or self.policy.mode != "shadow":
            receipt = {
                "schema": AUTOTRADER_SCHEMA, "market": market, "mode": self.policy.mode,
                "live_orders_enabled": False, "checked_at": now.isoformat(), "session_open": is_open,
                "source_revision": os.getenv("TRADINGAGENTS_SOURCE_SHA"),
                "source_run_id": None, "blockers": blockers, "entries_queued": [],
                "entries_executed": [], "exits_executed": [],
            }
            if candidate_runtime:
                observed = candidate_runtime.produce(self.archive_dir, self.state_dir, market, now, session, self.policy)
                receipt.update(observed, blockers=list(dict.fromkeys([*blockers, *observed["blockers"]])))
            atomic_write_json(self.state_dir / f"autotrader-{market.lower()}-status.json", receipt)
            return receipt

        exits_executed: list[dict[str, Any]] = []
        entries_executed: list[dict[str, Any]] = []
        entries_queued: list[str] = []
        quote_misses: list[str] = []
        exits_deferred_no_quote: list[str] = []

        manifest, candidates_payload, analysis, analysis_overrides, regime, regime_source = self._market_inputs(market, now)
        candidate_list = candidates_payload.get("candidates") if isinstance(candidates_payload.get("candidates"), list) else []
        # The freshest report still drives risk exits. New entries are limited by the analysis it
        # descends from: a republication does not make an old thesis new.
        entry_ttl = timedelta(hours=self.policy.session_entry_ttl_hours)

        def analysis_for(ticker: str) -> tuple[tuple[str, datetime | None] | None, bool]:
            root = analysis_overrides.get(ticker, analysis)
            return root, bool(root and root[1] is not None and timedelta(0) <= now - root[1] <= entry_ttl)

        analysis_fresh = analysis_for("")[1]
        risk_veto_map = {
            str(c.get("canonical_ticker") or "").upper(): str(c.get("risk_action") or "NONE").upper()
            for c in candidate_list
            if isinstance(c, Mapping)
        }
        entry_skips: dict[str, int] = {}

        def skip(reason: str) -> None:
            key = reason.split(":", 1)[0] if not reason.startswith(("rules:", "veto:")) else ":".join(reason.split(":")[:2])
            entry_skips[key] = entry_skips.get(key, 0) + 1

        with (
            interprocess_file_lock(self.state_dir / f"autotrader-{market.lower()}.lock", timeout=10),
            closing(sqlite3.connect(self.db_path, timeout=30)) as conn,
            conn,
        ):
            conn.row_factory = sqlite3.Row
            conn.execute("BEGIN IMMEDIATE")

            def record_skip(item, reason, detail=None, observed_at=now):
                skip(reason)
                if lane:
                    conn.execute("INSERT OR IGNORE INTO autotrader_entry_skips "
                                 "(market, session_date, ticker, intent_id, reason, detail, observed_at) "
                                 "VALUES (?,?,?,?,?,?,?)",
                                 (market, observed_at.astimezone(zone).date().isoformat(), item["ticker"],
                                  item["intent_id"], reason, detail, observed_at.isoformat()))

            # The shadow fill simulator has no outside effect, and each fill below commits with its
            # ledger rows. A SUBMITTING intent found under the lane lock is therefore a tick that died
            # before it finished: nothing was filled, so release it instead of letting it block that
            # day's exit for the position (the exit intent id is per position and day).
            released = conn.execute(
                "UPDATE autotrader_order_intents SET status='FAILED', reason='SHADOW_ORPHAN_RELEASED', updated_at=? "
                "WHERE market=? AND mode='shadow' AND status='SUBMITTING'",
                (now.isoformat(), market),
            ).rowcount if self.policy.mode == "shadow" else 0
            if released:
                blockers.append(f"SHADOW_SUBMITTING_RELEASED:{released}")

            # Expire stale pending entries
            # expires_at is written with whatever offset the plan's clock had, so compare instants.
            for pending in conn.execute(
                "SELECT intent_id, ticker, expires_at FROM autotrader_pending_entries WHERE market=? AND mode=? AND status='QUEUED'",
                (market, self.policy.mode),
            ).fetchall():
                expiry = instant(pending["expires_at"])
                if expiry is None or expiry <= now:
                    if lane:
                        record_skip(pending, "EXPIRED")
                    conn.execute(
                        "UPDATE autotrader_pending_entries SET status='EXPIRED', updated_at=? WHERE intent_id=?",
                        (now.isoformat(), pending["intent_id"]),
                    )

            # Loop A + B: Mark-to-market & Intraday LLM-free Exit Guard
            positions = [dict(r) for r in conn.execute(
                "SELECT * FROM autotrader_positions WHERE market=? AND mode=? ORDER BY opened_at ASC",
                (market, self.policy.mode),
            )]
            deferred_buys = self._defer_shadow_buys(now)
            cash_at_check = (float(conn.execute("SELECT cash FROM autotrader_accounts WHERE market=?", (market,)).fetchone()[0])
                             if deferred_buys else None)
            later_sales: list[dict[str, Any]] = []
            for pos in positions:
                ticker = pos["ticker"]
                live_price = self.quote_loader(market, ticker, now) if is_open else None
                quote_observed_at = self._shadow_quote_observed_at() if live_price is not None else None
                if is_open and (live_price is None or live_price <= 0):
                    quote_misses.append(ticker)
                if live_price is not None and live_price > 0:
                    peak_price = max(float(pos["peak_price"]), live_price)
                    peak_ret = (peak_price - float(pos["buy_price"])) / float(pos["buy_price"]) * 100.0
                    runner_active = int(pos["runner_active"]) or int(peak_ret >= self.policy.runner_activate_pct)
                    if pos.get("breakeven_r"):
                        runner_active = 0
                        self._update_lane_trail(conn, pos, live_price, local_now.date(), zone)
                    conn.execute(
                        "UPDATE autotrader_positions SET current_price=?, peak_price=?, runner_active=?, updated_at=? WHERE id=?",
                        (live_price, peak_price, runner_active, now.isoformat(), pos["id"]),
                    )
                    pos.update(current_price=live_price, peak_price=peak_price, runner_active=runner_active)

                if not is_open or not safe:
                    continue

                curr = float(pos["current_price"])
                buy_p = float(pos["buy_price"])
                opened_dt = instant(pos["opened_at"]) or now
                holding_days = max(0, (local_now.date() - opened_dt.astimezone(zone).date()).days)

                exit_reason = self._position_exit_reason(
                    pos, price=curr, days=holding_days, risk=risk_veto_map.get(ticker.upper()),
                )

                if exit_reason and (live_price is None or live_price <= 0):
                    # The mark above is the last price seen, not a price observed now.
                    # A shadow sale at a remembered price books a fill that never existed,
                    # so keep the position and say why the exit did not happen.
                    exits_deferred_no_quote.append(ticker)
                    self._queue_notification(
                        conn, market, "EXIT_DEFERRED", f"exit-deferred:{market}:{ticker}:{local_now.date().isoformat()}",
                        f"{ticker}: 청산 신호({exit_reason})가 있으나 지금 시점의 시세를 받지 못해 보유를 유지합니다 ({self.policy.mode}).",
                        now,
                    )
                    continue

                if exit_reason:
                    sell_intent_id = hashlib.sha256(
                        f"SELL|{market}|{self.policy.mode}|{ticker}|{pos['opened_at']}|{local_now.date().isoformat()}".encode()
                    ).hexdigest()[:32]
                    if conn.execute(
                        "SELECT 1 FROM autotrader_order_intents WHERE intent_id=? AND status IN ('SUBMITTING','UNKNOWN','SUBMITTED')",
                        (sell_intent_id,),
                    ).fetchone():
                        continue
                    fill = self._shadow_fill(ticker, "SELL", curr, now)
                    if fill is None:
                        continue
                    raw_price, filled_at = fill
                    fill_stamp = filled_at.isoformat()
                    conn.execute(
                        "INSERT OR REPLACE INTO autotrader_order_intents VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (sell_intent_id, market, ticker, "SELL", self.policy.mode, int(pos["quantity"]), curr, None, "SUBMITTING", exit_reason, now.isoformat(), now.isoformat()),
                    )
                    conn.commit()
                    conn.execute("BEGIN IMMEDIATE")
                    try:
                        exec_res = self._execute_fill(market, "SELL", ticker, int(pos["quantity"]), raw_price, filled_at)
                    except Exception as exc:
                        conn.execute(
                            "UPDATE autotrader_order_intents SET status='UNKNOWN', reason=?, updated_at=? WHERE intent_id=?",
                            (type(exc).__name__, now.isoformat(), sell_intent_id),
                        )
                        blockers.append(f"ORDER_OUTCOME_UNKNOWN:{ticker}")
                        continue
                    if not exec_res.get("accepted"):
                        conn.execute(
                            "UPDATE autotrader_order_intents SET status='FAILED', updated_at=? WHERE intent_id=?",
                            (now.isoformat(), sell_intent_id),
                        )
                        continue
                    raw_fill = float(exec_res.get("fill_price") or raw_price)
                    slip = (self.policy.slippage_bps / 10_000.0) if self.policy.mode == "shadow" else 0.0
                    eff_sell = raw_fill * (1.0 - slip)
                    gross = eff_sell * int(pos["quantity"])
                    tax_bps = self.policy.kr_sell_tax_bps if market == "KR" else 0.0
                    sell_cost = gross * ((self.policy.fee_bps + tax_bps) / 10_000.0)
                    buy_cost = buy_p * int(pos["quantity"]) * (self.policy.fee_bps / 10_000.0)
                    net_proceeds = gross - sell_cost
                    net_pnl = net_proceeds - (buy_p * int(pos["quantity"]) + buy_cost)
                    realized_ret_pct = net_pnl / (buy_p * int(pos["quantity"])) * 100.0
                    if filled_at > now:
                        # A replay may settle at the next bar. Its cash, slot and P&L
                        # are still unavailable to entry decisions at this check.
                        later_sales.append(pos)
                    elif cash_at_check is not None:
                        cash_at_check += net_proceeds

                    conn.execute("UPDATE autotrader_accounts SET cash = cash + ?, updated_at=? WHERE market=?", (net_proceeds, fill_stamp, market))
                    conn.execute("DELETE FROM autotrader_positions WHERE id=?", (pos["id"],))
                    conn.execute(
                        "UPDATE autotrader_order_intents SET status='SUBMITTED', broker_order_no=?, updated_at=? WHERE intent_id=?",
                        (exec_res.get("order_no"), fill_stamp, sell_intent_id),
                    )
                    original_decision_id = pos.get("original_decision_id")
                    reconcile_key = None
                    if original_decision_id and (entry_stamp := instant(pos["opened_at"])):
                        entry_day = entry_stamp.astimezone(zone).date().isoformat()
                        identity = json.dumps([market, ticker, original_decision_id, entry_day], separators=(",", ":"))
                        reconcile_key = hashlib.sha256(identity.encode()).hexdigest()
                    try:
                        entry_evidence = json.loads(pos["entry_price_evidence"])
                    except (ValueError, TypeError, RecursionError):
                        entry_evidence = None
                    if isinstance(entry_evidence, dict):
                        source, observed_at = entry_evidence.get("source"), entry_evidence.get("observed_at")
                        entry_evidence = (
                            {"source": source, "observed_at": observed_at}
                            if isinstance(source, str) and source.strip()
                            and "observed_at" in entry_evidence
                            and (observed_at is None or (isinstance(observed_at, str) and instant(observed_at)))
                            else None
                        )
                    price_evidence = json.dumps({
                        "entry": entry_evidence if isinstance(entry_evidence, dict) else None,
                        "exit": self._shadow_price_evidence(now, filled_at, quote_observed_at),
                    })
                    fee = buy_cost + gross * (self.policy.fee_bps / 10_000.0)
                    tax = gross * (tax_bps / 10_000.0)
                    entry_slippage = pos.get("entry_slippage")
                    slippage = (entry_slippage + (raw_fill - eff_sell) * int(pos["quantity"])
                                if entry_slippage is not None else None)
                    conn.execute(
                        """
                        INSERT INTO autotrader_trades (
                            intent_id, market, ticker, display_name, sector, mode, quantity,
                            buy_price, sell_price, fee_and_tax, net_pnl, return_pct, slot_fraction,
                            holding_days, exit_reason, source_run_id, opened_at, closed_at, max_favorable_pct,
                            fee, tax, slippage, price_evidence, original_decision_id, reconcile_key
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            sell_intent_id, market, ticker, pos.get("display_name") or ticker, pos.get("sector"),
                            self.policy.mode, int(pos["quantity"]), buy_p, round(eff_sell, 4),
                            round(buy_cost + sell_cost, 4), round(net_pnl, 4), round(realized_ret_pct, 4),
                            float(pos["slot_fraction"]), holding_days, exit_reason, pos.get("source_run_id"),
                            pos["opened_at"], fill_stamp,
                            round((max(float(pos["peak_price"]), eff_sell) / buy_p - 1.0) * 100.0, 4),
                            round(fee, 4), round(tax, 4), round(slippage, 4) if slippage is not None else None,
                            price_evidence, original_decision_id, reconcile_key,
                        ),
                    )
                    if pos.get("initial_stop") is not None:
                        conn.execute("UPDATE autotrader_trades SET initial_stop=?, risk_budget_at_entry=?, "
                                     "exit_stop=?, gapped_below_stop=? WHERE intent_id=?",
                                     (pos["initial_stop"], pos["risk_budget_at_entry"], pos["stop_loss"],
                                      int(raw_fill < pos["stop_loss"]), sell_intent_id))
                    msg = format_sell_telegram_message(
                        market, ticker, pos.get("display_name") or ticker, buy_p, eff_sell,
                        int(pos["quantity"]), realized_ret_pct, holding_days, exit_reason, self.policy.mode,
                    )
                    self._queue_notification(conn, market, "SELL", f"sell:{sell_intent_id}", msg, now)
                    exits_executed.append({"ticker": ticker, "quantity": int(pos["quantity"]), "return_pct": round(realized_ret_pct, 2), "reason": exit_reason})
                    # Position, cash, trade and intent state belong together on disk.
                    conn.commit()
                    conn.execute("BEGIN IMMEDIATE")

            # Refresh holdings & daily loss circuit breaker before any new BUY
            acct = conn.execute("SELECT * FROM autotrader_accounts WHERE market=?", (market,)).fetchone()
            open_positions = [dict(r) for r in conn.execute(
                "SELECT * FROM autotrader_positions WHERE market=? AND mode=?", (market, self.policy.mode)
            )] + later_sales
            held_tickers = {p["ticker"].upper() for p in open_positions}
            sector_counts: dict[str, int] = {}
            for p in open_positions:
                sec = str(p.get("sector") or "").strip()
                if sec:
                    sector_counts[sec] = sector_counts.get(sec, 0) + 1

            # closed_at carries whatever offset the caller's clock had, so a date prefix can land on the
            # wrong market day (a US session spans two KST dates). Compare the instant's market date.
            today_realized = 0.0
            for closed_row in conn.execute(
                "SELECT closed_at, net_pnl FROM autotrader_trades WHERE market=? AND mode=? ORDER BY id DESC LIMIT 500",
                (market, self.policy.mode),
            ):
                closed_at = instant(closed_row[0])
                if (closed_at is not None and (not later_sales or closed_at <= now)
                        and closed_at.astimezone(zone).date() == local_now.date()):
                    today_realized += float(closed_row[1] or 0.0)
            known_cash = float(acct["cash"]) if cash_at_check is None else cash_at_check
            nav_now = known_cash + sum(
                float(p["current_price"]) * int(p["quantity"]) for p in open_positions)
            daily_loss_hit = nav_now > 0 and (today_realized / nav_now * 100.0) <= -self.policy.max_daily_loss_pct
            if daily_loss_hit:
                blockers.append("DAILY_LOSS_CIRCUIT_BREAKER")
            # The launcher could not refresh the code revision and is running the
            # last verified one. Risk management and exits continue; new entries
            # are never opened from a revision nobody could re-verify.
            stale_since = _stale_source_since()
            if stale_since:
                blockers.append("SOURCE_REVISION_STALE_NEW_ENTRIES_BLOCKED")
            entries_blocked = daily_loss_hit or bool(stale_since)

            unknown_count = int(
                conn.execute(
                    "SELECT COUNT(*) FROM autotrader_order_intents WHERE market=? AND mode=? AND status='UNKNOWN'",
                    (market, self.policy.mode),
                ).fetchone()[0]
                or 0
            )
            if unknown_count > 0:
                blockers.append("UNRESOLVED_UNKNOWN_ORDER")

            # Ingest candidates from latest run into queue (if closed) or direct evaluation
            source_run_id = str((manifest or {}).get("run_id") or "")
            rules_mode = self.policy.entry_mode != "llm_gate"
            rules_day = local_now.date()
            rules_cache = self._cached_rules(market, rules_day) if (rules_mode or self.policy.exposure_mode != "off") else {}
            if not lane and candidate_list and source_run_id and not analysis_fresh and not analysis_overrides:
                skip("ANALYSIS_NOT_FRESH_OR_UNVERIFIED")
            entry_blockers = [r for r in blockers if r in {
                "DAILY_LOSS_CIRCUIT_BREAKER", "SOURCE_REVISION_STALE_NEW_ENTRIES_BLOCKED", "UNRESOLVED_UNKNOWN_ORDER"}]
            if lane and entry_blockers:
                for pending in conn.execute("SELECT intent_id, ticker FROM autotrader_pending_entries "
                                            "WHERE market=? AND mode=? AND status='QUEUED'", (market, self.policy.mode)):
                    record_skip(pending, entry_blockers[0])
            if (candidate_list and source_run_id and
                    (lane or (safe and not entries_blocked and unknown_count == 0 and (analysis_fresh or analysis_overrides)))):
                for cand in candidate_list:
                    if not isinstance(cand, Mapping):
                        continue
                    ticker = str(cand.get("canonical_ticker") or "").strip().upper()
                    if not ticker:
                        continue
                    intent_id = hashlib.sha256(f"BUY|{market}|{self.policy.mode}|{source_run_id}|{ticker}".encode()).hexdigest()[:32]
                    intent = {"intent_id": intent_id, "ticker": ticker}
                    if ticker in held_tickers:
                        continue
                    if entry_blockers:
                        record_skip(intent, entry_blockers[0])
                        continue
                    cand_analysis, cand_fresh = analysis_for(ticker)
                    analysis_run_id = cand_analysis[0] if cand_analysis else None
                    if not cand_fresh:
                        record_skip(intent, "ANALYSIS_NOT_FRESH_OR_UNVERIFIED")
                        continue
                    if not self._entry_observation_due(ticker):
                        continue
                    if self._recent_loss_exit(conn, market, ticker, now):
                        record_skip(intent, "LOSS_REENTRY_COOLDOWN")
                        continue
                    if conn.execute(
                        "SELECT 1 FROM autotrader_pending_entries WHERE market=? AND mode=? AND ticker=? "
                        "AND analysis_run_id=? AND status='EXECUTED' LIMIT 1",
                        (market, self.policy.mode, ticker, analysis_run_id),
                    ).fetchone():
                        # One analysis, one entry per name: a profit taken on it is not a new thesis, and
                        # minute republications of the report must not buy the name back.
                        record_skip(intent, "ANALYSIS_ALREADY_ENTERED")
                        continue
                    ref_price = _report_reference_price(cand, market, now)
                    plan = _conditional_entry_plan(cand)
                    if (ref_price is None or ref_price <= 0) and is_open:
                        ref_price = self._entry_quote(market, ticker, now, require_fresh=bool(plan and "entry_conditions" in plan))
                    if ref_price is None or ref_price <= 0:
                        if lane:
                            record_skip(intent, "REFERENCE_PRICE_MISSING")
                        continue
                    sec = str(cand.get("sector") or "").strip()
                    # A triggered-only plan waits for its level, so judge its reward:risk where it
                    # would fill (the plan's edge nearest the reference), not at today's reference.
                    gate_price = ref_price
                    if plan is not None:
                        if "pullback_high" in plan:
                            gate_price = min(ref_price, float(plan["pullback_high"]))
                        elif "breakout_low" in plan:
                            gate_price = max(ref_price, float(plan["breakout_low"]))
                    if rules_mode:
                        gate = self._rules_gate(
                            cand, self._rules_signal(market, ticker, rules_day, rules_cache),
                            ref_price=ref_price, regime=regime, slots_used=len(open_positions),
                            same_sector_count=sector_counts.get(sec, 0),
                        )
                    else:
                        gate = evaluate_prism_buy_gate(
                            cand,
                            current_price=gate_price,
                            defer_trigger=True,
                            evaluate_entry_conditions=True,
                            regime=regime,
                            slots_used=len(open_positions),
                            max_slots=self.policy.max_slots,
                            same_sector_count=sector_counts.get(sec, 0),
                            max_same_sector=self.policy.max_same_sector,
                            policy=self.policy,
                        )
                    gate_reasons = ("invalid_entry_conditions",) if plan and plan["kind"] == "INVALID" else gate.reasons
                    if not gate.allowed or gate_reasons:
                        for reason in gate_reasons[:1]:
                            if lane and reason.startswith("stop_too_wide:"):
                                record_skip(intent, "STOP_TOO_WIDE", reason)
                            else:
                                record_skip(intent, reason)
                        # The latest report no longer supports buying this name, so an
                        # older queued plan for it must not fill. Capacity limits are not
                        # a verdict on the name and leave the queue alone.
                        if any(r not in _CAPACITY_GATE_REASONS for r in gate_reasons):
                            conn.execute(
                                "UPDATE autotrader_pending_entries SET status='CANCELLED_SIGNAL_CHANGED', updated_at=? "
                                "WHERE market=? AND mode=? AND ticker=? AND status='QUEUED' AND source_run_id<>?",
                                (now.isoformat(), market, self.policy.mode, ticker, source_run_id),
                            )
                        continue
                    existing_pending = conn.execute(
                        "SELECT status FROM autotrader_pending_entries WHERE intent_id=?", (intent_id,)
                    ).fetchone()
                    if existing_pending is not None:
                        continue
                    trigger_kind = _queued_trigger_kind(
                        conn, plan, market=market, mode=self.policy.mode, ticker=ticker, analysis_run_id=analysis_run_id
                    ) if plan is not None else None
                    # A newer report replaces the older plan for the same name, so a
                    # stale reference price or stop can no longer be filled.
                    conn.execute(
                        "UPDATE autotrader_pending_entries SET status='SUPERSEDED', updated_at=? "
                        "WHERE market=? AND mode=? AND ticker=? AND status='QUEUED'",
                        (now.isoformat(), market, self.policy.mode, ticker),
                    )
                    max_entry = _premium_entry_ceiling(ref_price, self.policy.buy_max_premium_pct)
                    min_entry = None
                    pullback_ceiling = None
                    if plan is not None:
                        if "pullback_high" in plan:
                            pullback_ceiling = round(float(plan["pullback_high"]), 4)
                            if plan["kind"] == "PULLBACK":
                                max_entry = min(max_entry, pullback_ceiling)
                        if "breakout_low" in plan:
                            # A breakout is only valid at or above its level, and the premium cap
                            # is measured from that level when the price starts below it.
                            min_entry = round(float(plan["breakout_low"]), 4)
                            max_entry = _premium_entry_ceiling(max(ref_price, min_entry), self.policy.buy_max_premium_pct)
                    # The entry window runs from the analysis, so republishing it never extends it.
                    expires = (cand_analysis[1] + entry_ttl).isoformat() if cand_analysis and cand_analysis[1] else now.isoformat()
                    conn.execute(
                        """
                        INSERT INTO autotrader_pending_entries (
                            intent_id, market, ticker, display_name, sector, mode,
                            reference_price, max_entry_price, stop_loss, target_price,
                            slot_fraction, buy_score, regime, source_run_id, status,
                            created_at, expires_at, updated_at, min_entry_price,
                            trigger_kind, pullback_ceiling, analysis_run_id
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            intent_id, market, ticker, str(cand.get("display_name") or ticker), sec,
                            self.policy.mode, ref_price, max_entry, gate.stop_loss, gate.target_price,
                            gate.slot_fraction, gate.effective_score, gate.regime, source_run_id,
                            "QUEUED", now.isoformat(), expires, now.isoformat(), min_entry,
                            trigger_kind, pullback_ceiling, analysis_run_id,
                        ),
                    )
                    entries_queued.append(ticker)
                    if lane:
                        matrix = cand.get("buy_matrix")
                        total = _num(matrix.get("total_score")) if isinstance(matrix, Mapping) else None
                        event = None
                        if self.policy.earnings_blackout_before or self.policy.earnings_blackout_after:
                            try:
                                event = self.earnings_loader(market, ticker, cand)
                            except Exception:
                                event = None
                        conn.execute("UPDATE autotrader_pending_entries SET matrix_total=?, earnings_date=? WHERE intent_id=?",
                                     (total, str(event) if event is not None else None, intent_id))

            exposure: dict[str, Any] | None = None
            entry_slot_cap = int(self.policy.max_slots)
            if self.policy.exposure_mode != "off":
                exposure = self._exposure(market, rules_day, rules_cache)
                exposure["applied"] = self.policy.exposure_mode == "live"
                if exposure["applied"]:
                    entry_slot_cap = min(entry_slot_cap, int(math.floor(self.policy.max_slots * float(exposure["slot_ratio"]) + 1e-9)))
            if rules_cache:
                self._store_rules(market, rules_day, rules_cache)
            # One plan per name: only the newest queued entry for a ticker may fill.
            conn.execute(
                "UPDATE autotrader_pending_entries SET status='SUPERSEDED', updated_at=? "
                "WHERE market=? AND mode=? AND status='QUEUED' AND EXISTS ("
                " SELECT 1 FROM autotrader_pending_entries newer WHERE newer.market=autotrader_pending_entries.market"
                " AND newer.mode=autotrader_pending_entries.mode AND newer.ticker=autotrader_pending_entries.ticker"
                " AND newer.status='QUEUED' AND (newer.created_at>autotrader_pending_entries.created_at"
                " OR (newer.created_at=autotrader_pending_entries.created_at AND newer.rowid>autotrader_pending_entries.rowid)))",
                (now.isoformat(), market, self.policy.mode),
            )

            if lane:
                for cancelled in conn.execute(
                    "SELECT intent_id, ticker, status FROM autotrader_pending_entries WHERE market=? AND mode=? "
                    "AND updated_at=? AND status IN ('SUPERSEDED','CANCELLED_SIGNAL_CHANGED')",
                    (market, self.policy.mode, now.isoformat()),
                ):
                    record_skip(cancelled, cancelled["status"])

            # Execute queued entries if regular session is open!
            if is_open and safe and not entries_blocked and unknown_count == 0:
                order_by = ("matrix_total DESC, buy_score DESC, julianday(created_at), rowid"
                            if self.policy.entry_order == "buy_matrix_total" else "buy_score DESC, created_at ASC")
                queued_rows = [dict(r) for r in conn.execute(
                    f"SELECT * FROM autotrader_pending_entries WHERE market=? AND mode=? AND status='QUEUED' ORDER BY {order_by}",
                    (market, self.policy.mode),
                )]
                decision_cash = known_cash
                decision_nav = nav_now
                slot_unit = nav_now / float(self.policy.max_slots)
                slip = (self.policy.slippage_bps / 10_000.0) if self.policy.mode == "shadow" else 0.0
                fee_multiplier = 1.0 + self.policy.fee_bps / 10_000.0

                def available_cash() -> float:
                    return float(conn.execute(
                        "SELECT cash FROM autotrader_accounts WHERE market=?", (market,)).fetchone()[0])

                def take_entry_slot(ticker: str, sector: str, quantity: int, price: float) -> None:
                    held_tickers.add(ticker)
                    open_positions.append({"ticker": ticker, "current_price": price, "quantity": quantity})
                    if sector:
                        sector_counts[sector] = sector_counts.get(sector, 0) + 1

                def authorize_buys() -> Iterator[_ShadowBuy]:
                    nonlocal decision_cash
                    for item in queued_rows:
                        if len(open_positions) >= self.policy.max_slots:
                            if lane:
                                record_skip(item, "max_slots_reached")
                                continue
                            break
                        if len(open_positions) >= entry_slot_cap:
                            blockers.append(f"EXPOSURE_{(exposure or {}).get('state', 'CAP')}")
                            if lane:
                                record_skip(item, blockers[-1])
                                continue
                            break
                        ticker = item["ticker"]
                        if ticker in held_tickers:
                            if lane:
                                record_skip(item, "SKIPPED_HELD")
                            conn.execute("UPDATE autotrader_pending_entries SET status='SKIPPED_HELD', updated_at=? WHERE intent_id=?", (now.isoformat(), item["intent_id"]))
                            continue
                        sec = str(item.get("sector") or "").strip()
                        if sec and sec.upper() != "UNKNOWN" and sector_counts.get(sec, 0) >= self.policy.max_same_sector:
                            if lane:
                                record_skip(item, "sector_cap_reached")
                            continue
                        kind = str(item.get("trigger_kind") or "")
                        live_price = self._entry_quote(market, ticker, now, require_fresh=kind.startswith("{"))
                        if live_price is None or live_price <= 0:
                            quote_misses.append(ticker)
                            if lane and self._entry_observation_due(ticker):
                                record_skip(item, "ENTRY_QUOTE_MISSING")
                            continue
                        quote_observed_at = self._shadow_quote_observed_at()
                        floor = item.get("min_entry_price")
                        ceiling = float(item["max_entry_price"])
                        if lane and live_price > ceiling:
                            record_skip(item, "CHASE_LIMIT")
                        if live_price <= float(item["stop_loss"]):
                            # The plan's own invalidation: the thesis failed before the entry.
                            if lane:
                                record_skip(item, "CANCELLED_PRICE_BAND")
                            conn.execute(
                                "UPDATE autotrader_pending_entries SET status='CANCELLED_PRICE_BAND', updated_at=? WHERE intent_id=?",
                                (now.isoformat(), item["intent_id"]),
                            )
                            continue
                        if kind.startswith("{"):
                            try:
                                queued_plan = json.loads(kind)
                                conditions = EntryConditions.parse(queued_plan["entry_conditions"])
                                kind = queued_plan["kind"]
                                if kind not in {"BREAKOUT", "PULLBACK", "EITHER"}:
                                    raise ValueError("unknown structured trigger")
                            except (TypeError, ValueError, KeyError):
                                record_skip(item, "invalid_entry_conditions")
                                continue
                            needs_bars = conditions.close_confirm or conditions.volume_confirm or conditions.retest_next_session
                            blocker = _entry_condition_blocker(
                                conditions, live_price, market=market, now=now,
                                bars=self._daily_bars(market, ticker, rules_day, retry_empty=True) if needs_bars else None,
                                retested_at=instant(queued_plan.get("retested_at")),
                            )
                            if blocker == "entry_retest_touch":
                                queued_plan["retested_at"] = now.isoformat()
                                conn.execute("UPDATE autotrader_pending_entries SET trigger_kind=? WHERE intent_id=?",
                                             (json.dumps(queued_plan), item["intent_id"]))
                            if blocker:
                                record_skip(item, blocker)
                                continue
                        if kind == "PULLBACK":
                            if live_price > ceiling:
                                continue  # above the pullback zone: wait until the plan expires
                        elif kind in {"BREAKOUT", "EITHER"}:
                            pullback_ok = (kind == "EITHER" and item.get("pullback_ceiling") is not None
                                           and live_price <= float(item["pullback_ceiling"]))
                            breakout_ok = floor is not None and float(floor) <= live_price <= ceiling
                            if not (pullback_ok or breakout_ok):
                                if lane and live_price <= ceiling:
                                    record_skip(item, "TRIGGER_NOT_MET")
                                continue  # price is between the zone and the breakout level
                        else:
                            if floor is not None and live_price < float(floor):
                                if lane:
                                    record_skip(item, "TRIGGER_NOT_MET")
                                continue  # older queued breakout plan: keep waiting until it expires
                            if live_price > ceiling:
                                conn.execute(
                                    "UPDATE autotrader_pending_entries SET status='CANCELLED_PRICE_BAND', updated_at=? WHERE intent_id=?",
                                    (now.isoformat(), item["intent_id"]),
                                )
                                continue
                        check_stop = min(float(item["stop_loss"]), live_price * (1.0 - self.policy.min_stop_distance_pct / 100.0))
                        target = float(item["target_price"])
                        rr_floor = REGIME_BUY_RULES.get(str(item.get("regime") or ""), REGIME_BUY_RULES["constructive_but_selective"])["rr_floor"]
                        reward_risk = (target - live_price) / max(live_price - check_stop, 1e-9)
                        if target <= live_price or reward_risk + 1e-9 < rr_floor:
                            if lane:
                                record_skip(item, "CANCELLED_REWARD_RISK")
                            conn.execute(
                                "UPDATE autotrader_pending_entries SET status='CANCELLED_REWARD_RISK', updated_at=? WHERE intent_id=?",
                                (now.isoformat(), item["intent_id"]),
                            )
                            continue
                        acct_cash = decision_cash if deferred_buys else available_cash()
                        observed_buy = live_price * (1.0 + slip)
                        unit_cost = observed_buy * fee_multiplier
                        levels = None
                        if lane:
                            reason, detail = self._lane_entry_filter(item, rules_day)
                            if reason:
                                record_skip(item, reason, detail)
                                if reason != "EARNINGS_DATE_UNKNOWN":
                                    continue
                            stop, target, reason = self._lane_levels(item, live_price, observed_buy, rules_day)
                            if reason:
                                record_skip(item, reason)
                                continue
                            levels = stop, target
                        if self.policy.sizing_mode == "risk":
                            qty = self._risk_quantity(market, observed_buy, stop, decision_nav, acct_cash)
                        else:
                            order_budget = min(acct_cash * 0.98, slot_unit * float(item["slot_fraction"]))
                            qty = whole_share_quantity(order_budget, unit_cost)
                            if qty <= 0 and unit_cost <= min(acct_cash * 0.95, nav_now * float(self.policy.one_share_nav_ceiling)):
                                qty = 1
                        if qty <= 0:
                            if lane:
                                record_skip(item, "RISK_BUDGET_UNDER_ONE_SHARE" if self.policy.sizing_mode == "risk" else "SKIPPED_BUDGET")
                            conn.execute(
                                "UPDATE autotrader_pending_entries SET status='SKIPPED_BUDGET', updated_at=? WHERE intent_id=?",
                                (now.isoformat(), item["intent_id"]),
                            )
                            continue
                        reserve = observed_buy * qty * fee_multiplier
                        if deferred_buys:
                            decision_cash -= reserve
                            take_entry_slot(ticker, sec, qty, observed_buy)
                        yield _ShadowBuy(item, sec, live_price, qty, reserve, quote_observed_at, decision_nav, levels)

                # Next-open execution plans every order and reserves its cash and
                # slot before consulting any next-open prices. Immediate shadow
                # execution still updates the ledger between authorizations.
                orders = authorize_buys()
                if deferred_buys:
                    planned = list(orders)
                    remaining_reservations = sum(order.reserved_cash for order in planned)
                    orders = iter(planned)
                else:
                    remaining_reservations = 0.0
                settlement_cash = known_cash
                for order in orders:
                    item, sec, qty = order.pending, order.sector, order.quantity
                    ticker = item["ticker"]
                    if deferred_buys:
                        remaining_reservations -= order.reserved_cash
                    fill = self._shadow_fill(ticker, "BUY", order.observed_price, now)
                    if fill is None:
                        if lane:
                            record_skip(item, "FILL_UNAVAILABLE")
                        continue
                    raw_price, filled_at = fill
                    fill_stamp = filled_at.isoformat()
                    eff_buy = raw_price * (1.0 + slip)
                    if lane:
                        fill_day = filled_at.astimezone(zone).date()
                        if self.policy.max_daily_new_buys:
                            midnight = datetime.combine(fill_day, datetime.min.time(), zone)
                            filled_count = conn.execute(
                                "SELECT COUNT(*) FROM (SELECT opened_at FROM autotrader_positions WHERE market=? AND mode=? "
                                "UNION ALL SELECT opened_at FROM autotrader_trades WHERE market=? AND mode=?) "
                                "WHERE julianday(opened_at)>=julianday(?) AND julianday(opened_at)<julianday(?)",
                                (market, self.policy.mode, market, self.policy.mode, midnight.isoformat(),
                                 (midnight + timedelta(days=1)).isoformat()),
                            ).fetchone()[0]
                            if filled_count >= self.policy.max_daily_new_buys:
                                record_skip(item, "DAILY_BUY_LIMIT", observed_at=filled_at)
                                continue
                        if raw_price > item["max_entry_price"]:
                            record_skip(item, "CHASE_LIMIT", observed_at=filled_at)
                            continue
                        if raw_price == order.observed_price and fill_day == rules_day:
                            stop_loss, target_price = order.levels
                        else:
                            stop_loss, target_price, reason = self._lane_levels(item, raw_price, eff_buy, fill_day)
                            if reason:
                                record_skip(item, reason, observed_at=filled_at)
                                continue
                        if self.policy.sizing_mode == "risk" and deferred_buys:
                            cash = min(settlement_cash - remaining_reservations, available_cash())
                            # The fill price determines risk per share. Cash committed to the other
                            # planned entries is still unavailable, even if one of them later fails.
                            qty = self._risk_quantity(market, eff_buy, stop_loss, order.nav_at_check, cash)
                            if qty <= 0:
                                record_skip(item, "RISK_BUDGET_UNDER_ONE_SHARE", observed_at=filled_at)
                                continue
                    total_cost = eff_buy * qty * fee_multiplier
                    if deferred_buys and total_cost > min(settlement_cash - remaining_reservations, available_cash()):
                        if lane:
                            record_skip(item, "UNFILLED_INSUFFICIENT_CASH", observed_at=filled_at)
                        conn.execute(
                            "UPDATE autotrader_pending_entries SET status='UNFILLED_INSUFFICIENT_CASH', "
                            "updated_at=? WHERE intent_id=?",
                            (fill_stamp, item["intent_id"]),
                        )
                        continue
                    conn.execute(
                        "INSERT OR REPLACE INTO autotrader_order_intents VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (item["intent_id"], market, ticker, "BUY", self.policy.mode, qty, eff_buy, None, "SUBMITTING", "PRISM_BUY_GATE_PASS", now.isoformat(), now.isoformat()),
                    )
                    conn.commit()
                    conn.execute("BEGIN IMMEDIATE")
                    try:
                        exec_res = self._execute_fill(market, "BUY", ticker, qty, raw_price, filled_at)
                    except Exception as exc:
                        conn.execute(
                            "UPDATE autotrader_order_intents SET status='UNKNOWN', reason=?, updated_at=? WHERE intent_id=?",
                            (type(exc).__name__, now.isoformat(), item["intent_id"]),
                        )
                        conn.execute(
                            "UPDATE autotrader_pending_entries SET status='UNKNOWN_OUTCOME', updated_at=? WHERE intent_id=?",
                            (now.isoformat(), item["intent_id"]),
                        )
                        blockers.append(f"ORDER_OUTCOME_UNKNOWN:{ticker}")
                        if lane:
                            record_skip(item, "UNKNOWN_OUTCOME", type(exc).__name__)
                        continue
                    if not exec_res.get("accepted"):
                        if lane:
                            record_skip(item, "ORDER_REJECTED")
                        conn.execute("UPDATE autotrader_order_intents SET status='FAILED', updated_at=? WHERE intent_id=?", (now.isoformat(), item["intent_id"]))
                        continue

                    if not lane:
                        stop_loss, target_price = self._position_levels(item, raw_price, eff_buy)
                    analysis_run_id = item.get("analysis_run_id")
                    original_decision_id = f"{analysis_run_id}:{ticker}" if analysis_run_id else None
                    ledger_buy = eff_buy if lane else round(eff_buy, 4)
                    slot_fraction = (qty * eff_buy / slot_unit if self.policy.sizing_mode == "risk" else float(item["slot_fraction"]))
                    conn.execute("UPDATE autotrader_accounts SET cash = cash - ?, updated_at=? WHERE market=?", (total_cost, fill_stamp, market))
                    conn.execute(
                        """
                        INSERT INTO autotrader_positions (
                            market, ticker, display_name, sector, mode, quantity, buy_price,
                            current_price, peak_price, stop_loss, target_price, slot_fraction,
                            runner_active, buy_score, regime, source_run_id, opened_at, updated_at,
                            entry_slippage, entry_price_evidence, original_decision_id
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?,?,?,?,?)
                        """,
                        (
                            market, ticker, item.get("display_name") or ticker, sec, self.policy.mode,
                            qty, ledger_buy, ledger_buy, ledger_buy,
                            stop_loss, target_price, slot_fraction,
                            float(item["buy_score"]), item["regime"], item["source_run_id"],
                            fill_stamp, fill_stamp,
                            (eff_buy - raw_price) * qty,
                            json.dumps(self._shadow_price_evidence(now, filled_at, order.quote_observed_at)),
                            original_decision_id,
                        ),
                    )
                    conn.execute("UPDATE autotrader_pending_entries SET status='EXECUTED', updated_at=? WHERE intent_id=?", (fill_stamp, item["intent_id"]))
                    if lane:
                        trail = self.policy.exit_mode == "breakeven_trail"
                        budget = order.nav_at_check * self.policy.risk_per_trade_pct / 100 if self.policy.sizing_mode == "risk" else None
                        conn.execute("UPDATE autotrader_positions SET initial_stop=?, risk_budget_at_entry=?, atr_stop=?, "
                                     "breakeven_r=?, trail_multiple=?, breakeven_armed=0 WHERE market=? AND ticker=? AND mode=?",
                                     (stop_loss, budget, int(self.policy.atr_stop_multiple > 0),
                                      self.policy.breakeven_r_multiple if trail else None,
                                      self.policy.trail_atr_multiple if trail else None, market, ticker, self.policy.mode))
                    conn.execute(
                        "UPDATE autotrader_order_intents SET status='SUBMITTED', broker_order_no=?, updated_at=? WHERE intent_id=?",
                        (exec_res.get("order_no"), fill_stamp, item["intent_id"]),
                    )
                    displayed_stop = stop_loss if lane else float(item["stop_loss"])
                    displayed_target = target_price if lane else float(item["target_price"])
                    rr = (displayed_target - eff_buy) / max(eff_buy - displayed_stop, 1e-9) if displayed_target else 0
                    gate_summary = PrismBuyGateResult(
                        True, float(item["buy_score"]), 5.5, item["regime"], displayed_stop,
                        displayed_target, round(rr, 2), round((eff_buy - displayed_stop) / eff_buy * 100.0, 2),
                        slot_fraction, (),
                    )
                    msg = format_buy_telegram_message(market, ticker, item.get("display_name") or ticker, eff_buy, qty, gate_summary, self.policy.mode)
                    self._queue_notification(conn, market, "BUY", f"buy:{item['intent_id']}", msg, now)
                    if deferred_buys:
                        settlement_cash -= total_cost
                    else:
                        take_entry_slot(ticker, sec, qty, eff_buy)
                        decision_nav -= eff_buy * qty * self.policy.fee_bps / 10_000
                    entries_executed.append({"ticker": ticker, "quantity": qty, "buy_price": round(eff_buy, 4)})
                    conn.commit()
                    conn.execute("BEGIN IMMEDIATE")

            # Record daily equity curve point
            final_acct = conn.execute("SELECT * FROM autotrader_accounts WHERE market=?", (market,)).fetchone()
            final_pos = [dict(r) for r in conn.execute("SELECT * FROM autotrader_positions WHERE market=? AND mode=?", (market, self.policy.mode))]
            pos_val = sum(float(p["current_price"]) * int(p["quantity"]) for p in final_pos)
            cash_val = float(final_acct["cash"])
            nav_val = cash_val + pos_val
            init_val = float(final_acct["initial_capital"])
            ret_val = (nav_val - init_val) / init_val * 100.0 if init_val > 0 else 0.0
            self._store_equity_point(
                conn,
                (
                    market, self.policy.mode, local_now.date().isoformat(), now.isoformat(),
                    round(nav_val, 2), round(cash_val, 2), round(pos_val, 2), round(ret_val, 2), len(final_pos),
                ),
            )
            conn.commit()

        # Messages go out only after the ledger rows they describe are on disk.
        with closing(sqlite3.connect(self.db_path, timeout=30)) as notify_conn, notify_conn:
            self._flush_notifications(notify_conn, market, now)

        metrics = compute_performance_metrics(self.db_path, market, self.policy.mode)
        promotion = evaluate_live_promotion_gate(self.db_path, market, min_vts_trades=self.policy.min_vts_trades_for_live)
        receipt = {
            "schema": AUTOTRADER_SCHEMA,
            "market": market,
            "mode": self.policy.mode,
            "source_revision": os.getenv("TRADINGAGENTS_SOURCE_SHA"),
            "source_revision_stale_since": _stale_source_since(),
            "live_orders_enabled": False,
            "checked_at": now.isoformat(),
            "session_open": is_open,
            "source_run_id": source_run_id or None,
            "blockers": blockers,
            "entries_queued": entries_queued,
            "entries_executed": entries_executed,
            "exits_executed": exits_executed,
            "entry_mode": self.policy.entry_mode,
            "market_regime": regime,
            "market_regime_source": regime_source,
            "entry_skips": entry_skips,
            "exposure": exposure,
            "quote_misses": sorted(set(quote_misses)),
            "exits_deferred_no_quote": sorted(set(exits_deferred_no_quote)),
            "metrics": metrics,
            "promotion_gate": promotion,
        }
        atomic_write_json(self.state_dir / f"autotrader-{market.lower()}-status.json", receipt)
        return receipt

    def tick_all(self) -> dict[str, Any]:
        kr = self.tick_market("KR")
        us = self.tick_market("US")
        now = self._now()
        summary = {
            "schema": AUTOTRADER_SCHEMA,
            "mode": self.policy.mode,
            "live_orders_enabled": bool(kr["live_orders_enabled"] or us["live_orders_enabled"]),
            "checked_at": now.isoformat(),
            "markets": {"KR": kr, "US": us},
        }
        atomic_write_json(self.archive_dir / "paper" / "autotrader-status.json", summary)
        return summary


def _stale_source_since() -> str | None:
    """Set by the launcher when it runs the last verified revision after a failed fetch."""
    value = os.getenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "").strip()
    return value or None


def autotrader_policy_path(state_dir: Path) -> Path | None:
    """The ``enabled.json`` a state root or lane folder resolves to, or ``None`` when there is none."""
    base = Path(state_dir)
    direct = base / "enabled.json"
    nested = base / "autotrader" / "enabled.json"
    config_path = direct if (base.name == "autotrader" or (direct.is_file() and not nested.is_file())) else nested
    return config_path if config_path.is_file() else None


def load_autotrader_policy(state_dir: Path) -> AutotraderPolicy:
    config_path = autotrader_policy_path(state_dir)
    if config_path is None:
        return AutotraderPolicy(enabled=False)
    raw = json.loads(config_path.read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        return AutotraderPolicy(enabled=False)
    allowed = set(AutotraderPolicy.__dataclass_fields__.keys())
    filtered = {k: v for k, v in raw.items() if k in allowed}
    return AutotraderPolicy(**filtered)


def run_autotrader_tick(archive_dir: Path, state_dir: Path, **kwargs: Any) -> dict[str, Any]:
    """Load policy from state_dir and execute a full KR+US PrismAutoTrader tick."""
    base = Path(state_dir)
    lane_dir = base if base.name == "autotrader" else (base / "autotrader")
    lane_dir.mkdir(parents=True, exist_ok=True)
    policy = kwargs.pop("policy", None) or load_autotrader_policy(lane_dir)
    if policy.telegram_enabled and "telegram_sender" not in kwargs:
        kwargs["telegram_sender"] = _default_telegram_sender()
    trader = PrismAutoTrader(Path(archive_dir), lane_dir, policy=policy, **kwargs)
    return trader.tick_all()
