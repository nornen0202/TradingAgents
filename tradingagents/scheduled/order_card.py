"""Deterministic order-card display data for the human-read strategy page.

Every card is information for a person. It never authorizes, approves or
transmits an order: ``order_ready`` and ``execution_authorized`` are always
False. The module performs no I/O of its own (apart from reading the settings
file when asked) and never touches broker, ledger or execution state. Daily
bars and earnings dates arrive through injected loaders that return ``None``
when the data is unavailable, and an unavailable input is shown as "미확인"
instead of being guessed.

Sizing reuses the pure R5 helpers in ``tradingagents.execution.lane_options``
(``risk_quantity``, ``entry_sizing_bounds``, ``buffered_risk_bound``,
``wilder_atr``, ``earnings_blocked``); the maths is not re-implemented here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
import json
from math import isfinite
import re
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from tradingagents.execution.lane_options import (
    STOP_BUFFER_PCT_KR,
    STOP_BUFFER_PCT_US,
    buffered_risk_bound,
    earnings_blocked,
    entry_sizing_bounds,
    risk_quantity,
    wilder_atr,
)
from tradingagents.scheduled.trade_plan import _cost_profile

SCHEMA = "tradingagents.order-card/v1"
SETTINGS_PATH = Path(__file__).resolve().parents[2] / "config" / "strategy_order_card.json"

ACTION_NONE = "없음"
ACTION_LIMIT_EXAMPLE = "지정가 주문 예시 (가격·수량 표시, 참고용)"
ACTION_RAISE_STOP = "보유분 손절 상향 검토"

STATUS_READY = "주문 가능 후보"
STATUS_WAIT = "대기"
STATUS_HOLD_BACK = "매수 보류 권고"
STATUS_EXCLUDED = "권장 제외"
STATUS_SETTINGS_UNKNOWN = "설정 미확인"
STATUS_HOLDING_REVIEW = "보유 점검"
STATUS_NOT_APPLICABLE = "해당 없음"

_STATUS_CODES = {
    STATUS_READY: "READY",
    STATUS_WAIT: "WAIT",
    STATUS_HOLD_BACK: "HOLD_BACK",
    STATUS_EXCLUDED: "EXCLUDED",
    STATUS_SETTINGS_UNKNOWN: "SETTINGS_UNKNOWN",
    STATUS_HOLDING_REVIEW: "HOLDING_REVIEW",
    STATUS_NOT_APPLICABLE: "NOT_APPLICABLE",
}
_ACTION_CODES = {ACTION_NONE: "NONE", ACTION_LIMIT_EXAMPLE: "LIMIT_EXAMPLE", ACTION_RAISE_STOP: "RAISE_STOP_REVIEW"}

_SETTING_KEYS = (
    "satellite_capital_krw",
    "risk_per_trade_pct",
    "max_stop_distance_pct",
    "atr_stop_multiple",
    "max_symbol_weight_pct",
    "min_target_pct",
    "earnings_blackout_before",
    "max_same_sector_holdings",
    "post_stop_cooldown_hours",
    "track_record_min_samples",
    "status",
)
_STOP_TYPES = {"SUPPORT", "INVALIDATION", "STOP_LOSS"}
_ENTRY_TYPES = {"BREAKOUT", "PULLBACK"}
# Free-text stage rules and the structured confirmation types that already cover them.
_ENTRY_STAGE_RULES = {
    "intraday_pilot_rule": frozenset({"intraday"}),
    "close_confirm_rule": frozenset({"close"}),
    "next_day_followthrough_rule": frozenset({"next_day", "next_open", "next_session_quote"}),
}
_STAGE_LABELS = {
    "intraday_pilot_rule": "장중 확인",
    "close_confirm_rule": "정규장 종가 확인",
    "next_day_followthrough_rule": "다음 거래일 확인",
}
# Market regime states the repository defines (rules_signal.EXPOSURE_STATES); anything else is unknown.
_KNOWN_REGIMES = frozenset({"UPTREND", "UNDER_PRESSURE", "CORRECTION"})
# Same strict ISO shape the page's own sourceTime() accepts.
_SOURCE_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
_BLOCKED_TEXT = "현재 주문 없음 · 장중 조건 재확인"
_NO_VOLUME_RULE = {"", "불필요", "필수 아님", "해당 없음", "없음"}
_BEARISH_STANCES = {"SELL", "REDUCE", "AVOID"}
_CONFIRMATION_LABELS = {
    "close": "종가 확인",
    "intraday": "장중 확인",
    "two_bar": "2개 봉 확인",
    "next_day": "다음 거래일 확인",
    "next_open": "다음 개장가 확인",
    "next_session_quote": "다음 정규장 시세 확인",
    "volume_confirmed": "거래량 확인",
}
_ZONES = {"KR": ZoneInfo("Asia/Seoul"), "US": ZoneInfo("America/New_York")}
_BADGE_ORDER = (
    "EARNINGS_WITHIN_3D",
    "REGIME_CORRECTION",
    "SAME_SECTOR_3PLUS",
    "MIN_QTY_EXCEEDS_RISK",
    "STOP_TOO_WIDE",
    "RECENT_STOP_OUT_24H",
    "TARGET_BELOW_5PCT",
    "EARNINGS_UNKNOWN",
    "REGIME_UNKNOWN",
    "SECTOR_UNKNOWN",
    "SECTOR_COUNT_UNKNOWN",
    "TARGET_UNKNOWN",
    "STOP_OUT_HISTORY_UNKNOWN",
    "ATR_UNKNOWN",
    "TRACK_RECORD_UNVERIFIED",
)


class OrderCardSettingsError(ValueError):
    """The order-card settings file is missing or violates its strict schema."""


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def _is_count(value: Any, minimum: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def validate_order_card_settings(raw: Any) -> dict[str, Any]:
    """Return a validated copy of the settings or raise OrderCardSettingsError.

    The key set must match exactly. Unknown or missing keys, booleans, non-finite
    numbers and out-of-range values are rejected; nothing is defaulted.
    """

    if not isinstance(raw, Mapping):
        raise OrderCardSettingsError("settings must be a JSON object")
    keys = set(raw)
    if keys != set(_SETTING_KEYS):
        missing = sorted(set(_SETTING_KEYS) - keys)
        unknown = sorted(str(key) for key in keys - set(_SETTING_KEYS))
        raise OrderCardSettingsError(f"settings keys mismatch: missing={missing} unknown={unknown}")
    checks = {
        "satellite_capital_krw": lambda v: _is_number(v) and v > 0,
        "risk_per_trade_pct": lambda v: _is_number(v) and 0 < v <= 100,
        "max_stop_distance_pct": lambda v: _is_number(v) and 0 < v < 100,
        "atr_stop_multiple": lambda v: _is_number(v) and v > 0,
        "max_symbol_weight_pct": lambda v: _is_number(v) and 0 < v <= 100,
        "min_target_pct": lambda v: _is_number(v) and 0 <= v <= 100,
        "earnings_blackout_before": lambda v: _is_count(v, 0),
        "max_same_sector_holdings": lambda v: _is_count(v, 1),
        "post_stop_cooldown_hours": lambda v: _is_number(v) and v > 0,
        "track_record_min_samples": lambda v: _is_count(v, 1),
        "status": lambda v: isinstance(v, str) and bool(v.strip()),
    }
    for key in _SETTING_KEYS:
        if not checks[key](raw[key]):
            raise OrderCardSettingsError(f"invalid order-card setting: {key}")
    return {key: raw[key] for key in _SETTING_KEYS}


def load_order_card_settings(path: Path | str | None = None) -> dict[str, Any]:
    """Load and strictly validate the settings file (raises on any problem)."""

    target = Path(path) if path is not None else SETTINGS_PATH
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise OrderCardSettingsError(f"order-card settings unreadable: {type(exc).__name__}") from exc
    return validate_order_card_settings(raw)


def load_order_card_settings_or_none(path: Path | str | None = None) -> dict[str, Any] | None:
    """Site-build helper: an unusable file yields None, shown as 설정 미확인."""

    try:
        return load_order_card_settings(path)
    except OrderCardSettingsError:
        return None


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _items(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if isfinite(result) else None


def _pos(value: Any) -> float | None:
    number = _num(value)
    return number if number is not None and number > 0 else None


def _identity(value: Any) -> str:
    return str(value or "").strip().upper().removesuffix(".KS").removesuffix(".KQ")


def _timestamp(value: Any) -> datetime | None:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return result if result.tzinfo is not None else None


def _source_time(value: Any) -> datetime | None:
    """Mirror of the page's sourceTime(): a strict, zoned ISO timestamp or None."""

    if not isinstance(value, str) or not _SOURCE_TIME.match(value):
        return None
    try:
        date.fromisoformat(value[:10])
    except ValueError:
        return None
    return _timestamp(value)


def _count(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value != int(value):
        return None
    return int(value)


def _round(value: float | Fraction | None, digits: int = 6) -> float | None:
    if value is None:
        return None
    return round(float(value), digits)


def _money_text(value: float | None, currency: str) -> str:
    if value is None:
        return "미확인"
    return f"${value:,.2f}" if currency == "USD" else f"{value:,.0f}원"


def _price_text(value: float, currency: str) -> str:
    return f"${value:,.2f}" if currency == "USD" else f"{value:,.0f}"


def _badge(code: str, label: str, severity: str) -> dict[str, str]:
    return {"code": code, "label_ko": label, "severity": severity}


def _event_day(value: Any) -> date | None:
    """Parse an injected earnings date; anything unparsable counts as unknown."""

    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value.strip())
        except ValueError:
            return None
        return parsed if parsed.isoformat() == value.strip() else None
    return None


def _levels(thesis: Mapping[str, Any]) -> list[dict[str, Any]]:
    levels = _mapping(thesis.get("execution_levels")).get("levels")
    return [level for level in _items(levels) if isinstance(level, dict)]


def _level_type(level: Mapping[str, Any]) -> str:
    return str(level.get("level_type") or "").strip().upper().replace(" ", "_")


def _level_currency_ok(level: Mapping[str, Any], currency: str) -> bool:
    return str(level.get("currency") or currency).upper() == currency


def atr_loader_from_bars(provider: Callable[[str, str], Mapping[date, object] | None]) -> Callable[[str, str, date], float | None]:
    """Adapt a local daily-bar provider to the ``atr_loader`` contract.

    ``provider(market, ticker)`` returns ``{session_date: bar}`` (bars expose
    high/low/close) or None. The ATR14 is computed through the last session
    before ``as_of`` with the shared ``wilder_atr``.
    """

    def loader(market: str, ticker: str, as_of: date) -> float | None:
        bars = provider(market, ticker)
        if not isinstance(bars, Mapping):
            return None
        earlier = [day for day in bars if type(day) is date and day < as_of]
        return wilder_atr(bars, max(earlier)) if earlier else None

    return loader


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------


def build_order_cards(
    market_payload: Mapping[str, Any],
    trade_plan: Mapping[str, Any] | None,
    *,
    settings: Mapping[str, Any] | None,
    account_snapshot: Mapping[str, Any] | None = None,
    fx_krw_per_usd: float | None = None,
    atr_loader: Callable[[str, str, date], float | None] | None = None,
    earnings_loader: Callable[[str, str, Mapping[str, Any]], Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Build one display-only ``order_card`` per payload row plus a summary.

    ``atr_loader(market, ticker, as_of_date)`` returns ATR14 in price units or
    None. ``earnings_loader(market, ticker, row)`` returns an event date (date
    or ISO string) or None. Neither is called with credentials or network
    state by this module; both are optional and a missing value is "미확인".

    The new-buy budget (``trade_plan.capital_context.new_buy_budget_krw``) is
    shared: READY cards are sized one after another in the plan's row priority
    order, each capped at what the earlier READY cards left over.
    """

    market = str(market_payload.get("market") or _mapping(trade_plan).get("market") or "").upper()
    if market not in _ZONES:
        raise ValueError("order cards support only KR and US")
    clock = now or datetime.now(timezone.utc)
    if clock.tzinfo is None:
        clock = clock.replace(tzinfo=timezone.utc)
    try:
        valid_settings = validate_order_card_settings(settings)
    except OrderCardSettingsError:
        valid_settings = None
    rows = [row for row in _items(market_payload.get("rows")) if isinstance(row, dict)]
    plan = _mapping(trade_plan)
    context = _Context(
        market=market,
        clock=clock,
        settings=valid_settings,
        plan=plan,
        snapshot=_mapping(account_snapshot),
        payload=market_payload,
        rows=rows,
        fx_override=fx_krw_per_usd,
        atr_loader=atr_loader,
        earnings_loader=earnings_loader,
    )
    cards: dict[str, dict[str, Any]] = {}
    for row in rows:
        ticker = str(row.get("ticker") or "")
        if not ticker or ticker in cards:
            continue
        cards[ticker] = context.card(row)
    context.allocate(cards)
    return {"schema": SCHEMA, "market": market, "cards": cards, "summary": context.summary(cards)}


class _Context:
    """Per-market inputs shared by the cards of one build."""

    def __init__(self, *, market, clock, settings, plan, snapshot, payload, rows, fx_override, atr_loader, earnings_loader):
        self.market = market
        self.currency = "KRW" if market == "KR" else "USD"
        self.clock = clock
        self.settings = settings
        self.plan = plan
        # A snapshot the trade plan would reject (undated or from the future)
        # is not evidence for positions or stop-outs either.
        stamp = _timestamp(snapshot.get("as_of"))
        self.snapshot = snapshot if stamp is not None and stamp <= clock else {}
        self.payload = payload
        self.rows = rows
        self.atr_loader = atr_loader
        self.earnings_loader = earnings_loader
        self.local_day = clock.astimezone(_ZONES[market]).date()
        self.positions = {
            _identity(p.get("canonical_ticker")): p
            for p in _items(self.snapshot.get("positions"))
            if isinstance(p, dict) and _identity(p.get("canonical_ticker"))
        }
        self.plan_rows: dict[str, dict[str, Any]] = {}
        for item in _items(plan.get("rows")):
            if isinstance(item, dict):
                self.plan_rows.setdefault(_identity(item.get("ticker")), item)
        self.plan_order = {identity: index for index, identity in enumerate(self.plan_rows)}
        self.fx = self._fx(fx_override)
        self.cash_krw = self._cash_krw()
        self.fee_bps = self._fee_bps()
        self.regime = self._regime()
        self.session_day = self._session_day()
        self.held_rows, self.orphan_positions = self._held_rows()
        self.held_without_sector = sum(1 for _, sector in self.held_rows if not sector)
        self.stop_outs = self._stop_outs()
        self.market_gate = self._market_gate()
        self.counters: Counter[str] = Counter()
        self.states: dict[str, dict[str, Any]] = {}
        self.budget_used_krw = 0.0

    # -- market level inputs -------------------------------------------------

    def _fx(self, override) -> float | None:
        if self.market == "KR":
            return 1.0
        candidate = _pos(override) if override is not None else _pos(self.plan.get("fx_krw_per_usd"))
        stamp = _timestamp(self.plan.get("fx_asof"))
        fresh = stamp is not None and 0 <= (self.clock - stamp).total_seconds() <= 86400
        return candidate if fresh else None

    def _cash_krw(self) -> float | None:
        # Only the trade plan's budget (cash and buying power less the reserve)
        # is usable; the raw account snapshot is never a fallback.
        budget = _num(_mapping(self.plan.get("capital_context")).get("new_buy_budget_krw"))
        return budget if budget is not None and budget >= 0 else None

    def _fee_bps(self) -> float | None:
        costs = _cost_profile(None, self.market)
        commission = costs.get("commission_rate")
        if commission is None or not 0 <= commission < 1:
            return None
        if self.market == "US":
            spread = costs.get("fx_spread_scenario")
            if spread is None or not 0 <= spread < 1:
                return None
            return round(((1 + commission) * (1 + spread) - 1) * 10_000, 6)
        return round(commission * 10_000, 6)

    def _regime(self) -> str | None:
        for key in ("market_regime", "regime", "exposure_state"):
            value = self.payload.get(key)
            if isinstance(value, Mapping):
                value = value.get("state") or value.get("name")
            if isinstance(value, str):
                normalized = value.strip().upper().replace(" ", "_").replace("-", "_")
                if normalized in _KNOWN_REGIMES:
                    return normalized
        return None

    def _session_day(self) -> date | None:
        try:
            from tradingagents.research_calendar import research_sessions

            sessions = research_sessions(self.market, self.local_day, self.local_day + timedelta(days=14))
        except Exception:
            return None
        clock = self.clock
        return next((day for day, _, close in sessions if close > clock), None)

    def _held(self, row: Mapping[str, Any]) -> bool:
        position = self.positions.get(_identity(row.get("ticker")))
        return (
            row.get("is_held") is True
            or row.get("universe_role") == "HOLDING"
            or (position is not None and (_pos(position.get("quantity")) is not None))
        )

    def _held_rows(self) -> tuple[list[tuple[str, str]], set[str]]:
        held = []
        row_ids = set()
        for row in self.rows:
            identity = _identity(row.get("ticker"))
            row_ids.add(identity)
            if self._held(row):
                held.append((identity, str(row.get("sector") or "").strip().lower()))
        orphans = {
            identity for identity, position in self.positions.items()
            if identity not in row_ids and _pos(position.get("quantity")) is not None
        }
        return held, orphans

    def _stop_outs(self) -> list[tuple[str, datetime]] | None:
        raw = self.snapshot.get("recent_stop_loss_sells")
        if not isinstance(raw, (list, tuple)):
            return None
        result = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            when = _timestamp(item.get("sold_at"))
            ticker = _identity(item.get("canonical_ticker"))
            if when is not None and ticker:
                result.append((ticker, when))
        return result

    def _market_gate(self) -> list[str]:
        """Reasons the page's own gate (marketExecutionBlocked + planBlocked) shows no current order."""

        payload, now, reasons = self.payload, self.clock, []
        attempt = _mapping(payload.get("latest_attempt"))
        complete = _mapping(payload.get("latest_completed_analysis"))
        receipt = _mapping(payload.get("freshness_receipt"))
        started, finished = _source_time(attempt.get("started_at")), _source_time(complete.get("finished_at"))
        verified = bool(
            attempt.get("run_id")
            and attempt.get("run_id") == complete.get("run_id") == receipt.get("analysis_run_id")
            and str(attempt.get("status")).upper() == "SUCCESS"
            and str(complete.get("status")).upper() == "SUCCESS"
            and started is not None and finished is not None and started <= finished <= now
        )
        if not verified:
            reasons.append("최신 전체 분석이 확인되지 않았습니다(실행 이력 불일치·실패·시각 오류)")
        if payload.get("source_health") != "OK":
            reasons.append("분석 자료 상태가 정상이 아닙니다")
        if _mapping(payload.get("universe_coverage")).get("complete") is not True:
            reasons.append("분석 대상 범위가 완전하지 않습니다")
        guardrails = _mapping(payload.get("guardrails"))
        if guardrails.get("expired_at_build") is True:
            reasons.append("빌드 시점에 이미 유효 기한이 지난 분석입니다")
        oldest, latest = _source_time(receipt.get("market_data_oldest_at")), _source_time(receipt.get("market_data_latest_at"))
        max_age = receipt.get("execution_max_age_seconds")
        valid_until = _source_time(guardrails.get("valid_until"))
        deadline = None
        if (
            receipt.get("market_data_status") == "FRESH"
            and oldest is not None and latest is not None and oldest <= latest <= now
            and not isinstance(max_age, bool) and isinstance(max_age, (int, float)) and isfinite(max_age) and max_age > 0
            and valid_until is not None
        ):
            deadline = min(valid_until, oldest + timedelta(seconds=min(max_age, 600)))
        if deadline is None or not deadline > now:
            reasons.append("시세 자료가 최신이 아니거나 실행 유효 시각이 지났습니다")
        account = _source_time(self.plan.get("account_asof"))
        if not (
            self.plan.get("account_fresh") is True
            and receipt.get("account_snapshot_health") == "VALID"
            and account is not None and account == _source_time(receipt.get("account_as_of"))
            and account <= now and account + timedelta(hours=24) > now
        ):
            reasons.append("수량 기준 계좌가 최신이 아니거나 확인되지 않았습니다")
        return reasons

    def _contract_complete(self) -> bool:
        """Mirror of the page's immediateContractComplete()."""

        payload = self.payload
        coverage = _mapping(payload.get("universe_coverage"))
        provenance = _mapping(payload.get("provenance"))
        expected, total, successful = (_count(coverage.get(key)) for key in ("expected_analysis_count", "analysis_total_count", "analysis_successful_count"))
        zero = all(
            _count(coverage.get(key)) == 0
            for key in ("missing_holding_count", "missing_watchlist_count", "missing_analysis_count", "analysis_failed_count")
        )
        run_id = str(payload.get("run_id") or "")
        mode = str(coverage.get("ticker_universe_mode") or "").lower()
        account_ready = mode not in {"config_plus_account", "account_only"} or str(coverage.get("account_snapshot_status") or "").lower() == "loaded"
        bound = [
            str(provenance.get(key) or "")
            for key in ("surface_run_id", "manifest_run_id", "universe_source_run_id", "decision_bundle_run_id")
        ]
        return bool(
            coverage.get("status") == "COMPLETE" and coverage.get("complete") is True
            and expected is not None and expected > 0 and total == expected and successful == expected
            and zero and account_ready
            and str(payload.get("manifest_status") or "").lower() == "success"
            and str(_mapping(payload.get("source")).get("status") or "").lower() == "success"
            and payload.get("decision_ready") is True
            and _mapping(payload.get("quality")).get("decision_ready") is True
            and _mapping(payload.get("guardrails")).get("decision_ready") is True
            and run_id and all(value == run_id for value in bound)
        )

    def _row_gate(self, row: Mapping[str, Any]) -> list[str]:
        """Reasons the page's row-level readiness (baseLiveReadiness) is RECHECK or RESEARCH."""

        quality = _mapping(row.get("quality"))
        valid = _source_time(quality.get("row_valid_until"))
        if quality.get("expired_at_build") is True or valid is None or valid <= self.clock:
            return ["이 종목의 실행 유효 시각이 지났거나 확인되지 않았습니다"]
        state = str(quality.get("investor_state") or "UNAVAILABLE").upper()
        if state == "CONDITIONAL":
            return []
        if state == "READY":
            if not self._contract_complete() or quality.get("execution_ready") is not True or quality.get("generated_in_current_run") is not True:
                return ["READY 상태이지만 분석 범위·주문 조건 계약이 완전하지 않습니다"]
            return []
        return [f"종목 상태가 {state}라 실시간 재확인이 필요합니다"]

    def _quote_current(self, row: Mapping[str, Any]) -> bool:
        """The quote must carry a valid, non-future time from the current local session day."""

        if row.get("market_data_clock_status"):
            return False
        stamp = _timestamp(row.get("market_data_asof"))
        return stamp is not None and stamp <= self.clock and stamp.astimezone(_ZONES[self.market]).date() == self.local_day

    # -- cards ---------------------------------------------------------------

    def card(self, row: Mapping[str, Any]) -> dict[str, Any]:
        ticker = str(row.get("ticker") or "")
        identity = _identity(ticker)
        base = {
            "schema": SCHEMA,
            "ticker": ticker,
            "market": self.market,
            "currency": self.currency,
            "order_ready": False,
            "execution_authorized": False,
        }
        if self.settings is None:
            return {
                **base,
                "status": STATUS_SETTINGS_UNKNOWN,
                "status_code": "SETTINGS_UNKNOWN",
                "badges": [],
                "today_action": ACTION_NONE,
                "today_action_code": "NONE",
                "sizing": {"computed": False, "quantity": None, "quantity_label": "설정 미확인", "reason": "주문 카드 설정 파일을 확인할 수 없어 수량을 계산하지 않았습니다."},
                "entry_checklist": [],
                "stop_raise": None,
                "target": None,
                "past_performance": {"status": "검증 전", "samples": 0, "min_samples": None},
                "reasons": ["주문 카드 설정 미확인 · 기본값을 추정하지 않습니다."],
            }
        thesis = _mapping(row.get("thesis"))
        if not thesis:
            thesis = _mapping(_mapping(row.get("research_plan")).get("thesis"))
        action = _mapping(row.get("portfolio_action"))
        plan_row = self.plan_rows.get(identity, {})
        held = self._held(row)
        stance = str(thesis.get("stance") or row.get("strategy_code") or "").upper()

        if not held and stance in _BEARISH_STANCES:
            return {
                **base,
                "status": STATUS_NOT_APPLICABLE,
                "status_code": "NOT_APPLICABLE",
                "badges": [],
                "today_action": ACTION_NONE,
                "today_action_code": "NONE",
                "sizing": {"computed": False, "quantity": None, "quantity_label": "해당 없음", "reason": "신규 매수 후보가 아닙니다."},
                "entry_checklist": [],
                "stop_raise": None,
                "target": None,
                "past_performance": self._performance(),
                "reasons": ["분석 방향이 매도·축소·회피라 신규 매수 주문 카드를 만들지 않습니다."],
            }

        entry, entry_source = self._entry(plan_row)
        atr = self._atr(ticker)
        stop, inside_zone = (None, False)
        if entry is not None:
            zone_low = _pos(plan_row.get("price_low"))
            if zone_low is None:  # the plan row did not carry the zone bottom: use the declared entry levels
                lows = [
                    _pos(level.get("low")) for level in _levels(thesis)
                    if _level_type(level) in _ENTRY_TYPES and _level_currency_ok(level, self.currency)
                ]
                zone_low = min((low for low in lows if low is not None), default=None)
            stop, inside_zone = self._stop(thesis, action, entry, zone_low, atr)
        position = self.positions.get(identity)
        state = {
            "base": base,
            "identity": identity,
            "row": row,
            "held": held,
            "entry": entry,
            "entry_source": entry_source,
            "stop": stop,
            "inside_zone": inside_zone,
            "atr": atr,
            "held_quantity": _pos(position.get("quantity")) if position else None,
            "order": (self.plan_order.get(identity, len(self.plan_order)), len(self.states)),
        }
        sizing = self._sizing(state, self.cash_krw)
        state["target"] = self._target(row, thesis, action, entry, held)
        state["stop_raise"] = self._stop_raise(row, thesis, action, atr) if held else None
        state["checklist"] = self._checklist(row, thesis, plan_row)
        state["gate"] = [*self.market_gate, *self._row_gate(row)]
        if state["gate"] and state["checklist"]:
            state["checklist"].append({
                "kind": "gate",
                "label": "실행 게이트(분석·시세·계좌)",
                "met": False,
                "evidence": " · ".join(state["gate"]),
            })
        state["badges"] = self._badges(state, sizing)
        self.states[ticker] = state
        return self._assemble(state, sizing)

    def _assemble(self, state: Mapping[str, Any], sizing: dict[str, Any]) -> dict[str, Any]:
        entry, held = state["entry"], state["held"]
        checklist, badges = state["checklist"], state["badges"]
        warn_codes = [b["code"] for b in badges if b["severity"] == "warn"]
        reasons: list[str] = []
        buy_flow = entry is not None
        has_price_item = any(item.get("kind") == "price" for item in checklist)
        if not buy_flow and held:
            status = STATUS_HOLDING_REVIEW
        elif "TARGET_BELOW_5PCT" in warn_codes:
            status = STATUS_EXCLUDED
        elif not buy_flow:
            status = STATUS_WAIT
            reasons.append("트레이드 플랜에 진입 가격 범위가 없어 수량을 계산하지 않았습니다.")
        elif warn_codes:
            status = STATUS_HOLD_BACK
        elif sizing.get("quantity") and has_price_item and not state["gate"] and all(item["met"] is True for item in checklist):
            status = STATUS_READY
        else:
            status = STATUS_WAIT
        if status == STATUS_WAIT and buy_flow:
            unmet = [item["label"] for item in checklist if item["met"] is not True]
            if not has_price_item:
                reasons.append("구조화된 진입 조건(가격 수준)이 없어 주문 가능 후보가 될 수 없습니다.")
            elif unmet:
                reasons.append(f"진입 조건 {len(unmet)}개가 충족되지 않았거나 미확인입니다.")
            if not sizing.get("quantity"):
                reasons.append(f"수량이 0이거나 계산되지 않았습니다. ({sizing.get('reason') or '사유 미확인'})")
        if status == STATUS_HOLD_BACK:
            reasons.append("경고 배지가 있어 신규 매수를 보류하도록 권고합니다.")
        if status == STATUS_EXCLUDED:
            reasons.append("목표 상승여력이 기준에 못 미쳐 권장 대상에서 제외합니다.")
        if state["gate"] and buy_flow:
            reasons.append(f"{_BLOCKED_TEXT} ({' · '.join(state['gate'])})")
        if sizing.get("budget_capped"):
            reasons.append("앞선 주문 가능 후보가 신규 매수 예산을 먼저 사용해 수량을 제한했습니다.")

        stop_raise = state["stop_raise"]
        if status == STATUS_READY:
            today = ACTION_LIMIT_EXAMPLE
        elif stop_raise is not None:
            today = ACTION_RAISE_STOP
        else:
            today = ACTION_NONE
        sizing = self._label_quantity(sizing, status)
        sizing.setdefault(
            "budget_basis",
            "예산 미확인 · 현금 한도 미적용" if self.cash_krw is None else "전체 신규 매수 예산 기준 · 독립 계산(참고용)",
        )
        return {
            **state["base"],
            "status": status,
            "status_code": _STATUS_CODES[status],
            "badges": badges,
            "today_action": today,
            "today_action_code": _ACTION_CODES[today],
            "sizing": sizing,
            "entry_checklist": checklist,
            "stop_raise": stop_raise,
            "target": state["target"],
            "past_performance": self._performance(),
            "execution_blocked": bool(state["gate"]),
            "reasons": reasons,
        }

    def _cost_krw(self, entry: float, quantity: int) -> float:
        return quantity * entry * (1 + (self.fee_bps or 0.0) / 10_000) * (self.fx or 1.0)

    def allocate(self, cards: dict[str, dict[str, Any]]) -> None:
        """Share the new-buy budget cumulatively among READY cards in plan priority order."""

        self.budget_used_krw = 0.0
        if self.settings is None:
            return
        ready = sorted(
            (ticker for ticker, card in cards.items() if card["status_code"] == "READY"),
            key=lambda ticker: self.states[ticker]["order"],
        )
        remaining = self.cash_krw
        for ticker in ready:
            state, card = self.states[ticker], cards[ticker]
            sizing = card["sizing"]
            if remaining is None:
                sizing["budget_basis"] = "예산 미확인 · 현금 한도 미적용"
                continue
            before = remaining
            capped = False
            if self._cost_krw(state["entry"], sizing["quantity"]) > remaining + 1e-9:
                capped = True
                capped_sizing = self._sizing(state, remaining)
                capped_sizing["budget_capped"] = True
                card = self._assemble(state, capped_sizing)
                cards[ticker] = card
                sizing = card["sizing"]
            used = self._cost_krw(state["entry"], sizing["quantity"] or 0) if card["status_code"] == "READY" else 0.0
            remaining = max(0.0, remaining - used)
            self.budget_used_krw += used
            sizing["budget_before_krw"] = _round(before, 2)
            sizing["budget_used_krw"] = _round(used, 2)
            sizing["budget_capped"] = capped
            sizing["budget_basis"] = f"예산 잔여 기준 {before:,.0f}원" + (" · 앞선 카드로 수량 제한" if capped else "")

    def _performance(self) -> dict[str, Any]:
        return {"status": "검증 전", "samples": 0, "min_samples": self.settings["track_record_min_samples"]}

    # -- inputs per row ------------------------------------------------------

    def _entry(self, plan_row: Mapping[str, Any]) -> tuple[float | None, str | None]:
        if plan_row.get("action") != "BUY" or str(plan_row.get("currency") or self.currency).upper() != self.currency:
            return None, None
        high = _pos(plan_row.get("price_high"))
        if high is None:
            return None, None
        return high, str(plan_row.get("price_kind") or "")

    def _atr(self, ticker: str) -> float | None:
        if self.atr_loader is None:
            return None
        self.counters["ATR_TRIED"] += 1
        try:
            value = _pos(self.atr_loader(self.market, ticker, self.local_day))
        except Exception:
            return None
        self.counters["ATR_KNOWN"] += value is not None
        return value

    def _stop(self, thesis, action, entry: float, zone_low: float | None, atr: float | None):
        """Return (stop, inside_zone). A stop must sit strictly below the entry zone's bottom."""

        limit = zone_low if zone_low is not None and zone_low < entry else entry
        pool = list(_levels(thesis))
        for level in (action.get("risk_action_level"), thesis.get("risk_action_level")):
            if isinstance(level, dict):
                pool.append(level)
        support = None
        inside_zone = False
        for level in pool:
            kind = _level_type(level)
            if kind not in _STOP_TYPES or not _level_currency_ok(level, self.currency):
                continue
            price = _pos(level.get("price")) or _pos(level.get("low"))
            if price is None or price >= entry:
                continue
            if price >= limit:
                inside_zone = True
                continue
            if support is None or (price, kind) > (support[0], support[1]):
                support = (price, kind)
        atr_stop = None
        if atr is not None:
            candidate = entry - self.settings["atr_stop_multiple"] * atr
            if 0 < candidate < limit:
                atr_stop = candidate
            elif candidate >= limit:
                inside_zone = True
        choices = [
            (price, name)
            for price, name in ((support[0] if support else None, "SUPPORT"), (atr_stop, "ATR"))
            if price is not None
        ]
        if not choices:
            return None, inside_zone
        price, name = min(choices)  # the lower stop is the wider distance
        return {
            "price": price,
            "source": name,
            "support_price": support[0] if support else None,
            "support_level_type": support[1] if support else None,
            "atr_stop": atr_stop,
        }, False

    # -- sizing --------------------------------------------------------------

    def _sizing(self, state: Mapping[str, Any], cash_krw: float | None) -> dict[str, Any]:
        settings = self.settings
        entry, stop, atr = state["entry"], state["stop"], state["atr"]
        capital_krw = float(settings["satellite_capital_krw"])
        result: dict[str, Any] = {
            "computed": False,
            "quantity": None,
            "quantity_label": "산출 보류",
            "entry": _round(entry),
            "entry_basis": state["entry_source"],
            "stop": _round(stop["price"]) if stop else None,
            "stop_source": stop["source"] if stop else None,
            "support_stop": _round(stop["support_price"]) if stop else None,
            "atr14": _round(atr),
            "atr_status": "확인" if atr is not None else "미확인",
            "atr_stop": _round(stop["atr_stop"]) if stop else None,
            "stop_distance_pct": None,
            "gap_buffer_pct": float(STOP_BUFFER_PCT_KR if self.market == "KR" else STOP_BUFFER_PCT_US),
            "one_share_risk": None,
            "risk_budget": None,
            "risk_amount": None,
            "risk_pct_of_capital": None,
            "notional": None,
            "binding_bound": None,
            "satellite_capital_krw": capital_krw,
            "cash_status": "확인" if cash_krw is not None else "미확인",
            "held_quantity": state["held_quantity"] if state["held"] else None,
            "held_value": None,
            "min_qty_exceeds_risk": None,
            "stop_too_wide": None,
            "budget_capped": False,
            "reference_only": True,
            "reason": None,
        }

        def blocked(label: str, reason: str | None = None) -> dict[str, Any]:
            result["reason"] = reason or label
            result["quantity_label"] = label
            return result

        if entry is None:
            return blocked("대기", "진입 가격 범위 없음")
        if self.market == "US" and self.fx is None:
            return blocked("환율 미확인")
        if self.fee_bps is None:
            return blocked("수수료 기준 미확인")
        committed = 0.0
        if state["held"]:
            if state["held_quantity"] is None:
                return blocked("보유 수량 미확인", "보유 종목인데 계좌에서 보유 수량을 확인할 수 없어 추가 수량을 계산하지 않았습니다.")
            committed = state["held_quantity"] * entry
            result["held_value"] = _round(committed)
        if stop is None:
            if state["inside_zone"]:
                return blocked("손절 기준 미확인(진입구간 안)")
            return blocked("손절 기준 미확인")
        fx = self.fx or 1.0
        nav = capital_krw / fx
        cash = nav if cash_krw is None else cash_krw / fx
        risk_pct = float(settings["risk_per_trade_pct"])
        weight_pct = float(settings["max_symbol_weight_pct"])
        distance = (entry - stop["price"]) / entry * 100
        result["stop_distance_pct"] = _round(distance, 4)
        if state["held"]:
            result["existing_weight_pct"] = _round(committed / nav * 100, 4)
        loss_per_share, budget, steps = self._bounds(entry, stop["price"], nav, max(cash, 0.0), risk_pct, weight_pct, committed)
        if committed:
            quantity = max(0, min(steps.values()))
        else:
            quantity = risk_quantity(self.market, entry, stop["price"], nav, cash, self.fee_bps, risk_pct, weight_pct)
        result["one_share_risk"] = _round(loss_per_share)
        result["risk_budget"] = _round(budget)
        result["min_qty_exceeds_risk"] = bool(loss_per_share > budget)
        result["stop_too_wide"] = bool(distance > settings["max_stop_distance_pct"])
        if result["stop_too_wide"]:
            quantity = 0
            result["reason"] = f"손절 거리 {distance:.1f}%가 한도 {settings['max_stop_distance_pct']:g}%를 넘어 수량 0"
        elif result["min_qty_exceeds_risk"]:
            result["reason"] = "1주 위험이 거래당 위험 한도를 넘어 수량 0"
        elif quantity == 0:
            result["reason"] = (
                "기존 보유분이 종목 비중 한도를 채워 추가 수량이 없습니다"
                if committed and steps["SYMBOL_WEIGHT_LIMIT"] <= 0
                else "현금·종목 비중 한도 안에서 1주도 살 수 없습니다"
            )
        if quantity and min(steps.values()) == quantity:
            result["binding_bound"] = next(code for code, count in steps.items() if count == quantity)
        elif not quantity and not result["stop_too_wide"]:
            result["binding_bound"] = next((code for code, count in steps.items() if count == min(steps.values())), None)
        result["computed"] = True
        result["quantity"] = int(quantity)
        amount = loss_per_share * quantity
        result["risk_amount"] = _round(amount)
        result["risk_pct_of_capital"] = _round(amount / Fraction(str(nav)) * 100, 4)
        result["notional"] = _round(Fraction(str(entry)) * quantity)
        return result

    def _bounds(self, entry, stop, nav, cash, risk_pct, weight_pct, committed=0.0):
        price, stop_price, equity, available, fee, risk, weight, held_value = (
            Fraction(str(value)) for value in (entry, stop, nav, cash, self.fee_bps, risk_pct, weight_pct, committed)
        )
        buffer = Fraction(STOP_BUFFER_PCT_KR if self.market == "KR" else STOP_BUFFER_PCT_US)
        loss, budget = buffered_risk_bound(price, stop_price, equity, risk, buffer)
        bounds = entry_sizing_bounds(
            entry=price,
            risk_per_share=loss,
            risk_budget=budget,
            cash_per_share=price * (1 + fee / 10_000),
            cash_limit=available,
            symbol_base=equity,
            weight_pct=weight,
            symbol_committed=held_value,
        )
        return loss, budget, {bound.code: int(bound.max_steps(Fraction(1))) for bound in bounds}

    def _label_quantity(self, sizing: dict[str, Any], status: str) -> dict[str, Any]:
        quantity = sizing.get("quantity")
        if sizing.get("computed") and quantity is not None:
            if status == STATUS_READY:
                label = f"{quantity}주"
                reference = False
            elif status == STATUS_HOLD_BACK:
                label, reference = f"{quantity}주 · 참고용 · 보류", True
            elif status == STATUS_EXCLUDED:
                label, reference = f"{quantity}주 · 참고용 · 제외", True
            else:
                label, reference = f"{quantity}주 · 참고용 (조건 충족 전)", True
            if sizing.get("cash_status") != "확인":
                label += " · 현금 미확인"
            return {**sizing, "quantity_label": label, "reference_only": reference}
        return {**sizing, "reference_only": True}

    # -- checklist -----------------------------------------------------------

    def _checklist(self, row, thesis, plan_row) -> list[dict[str, Any]]:
        research = _mapping(row.get("research_plan"))
        dated = research.get("status") == "DATED_PLAN"
        valid_until = _source_time(research.get("source_valid_until"))
        expired = dated and (research.get("source_expired") is True or (valid_until is not None and valid_until <= self.clock))
        # A missing or malformed expiry, an unverified flag or open "missing" items prove nothing.
        stale = dated and not expired and (
            research.get("source_expired") is not False
            or valid_until is None
            or not isinstance(research.get("missing"), list)
            or bool(research.get("missing"))
            or research.get("review_due") is not False
            or research.get("price_basis_verified") is not True
        )
        items: list[dict[str, Any]] = []
        covered: set[str] = set()
        checks = [c for c in _items(research.get("price_checks")) if isinstance(c, dict)] if dated else []
        structured = [
            c for c in checks
            if _level_type(_mapping(c.get("level"))) in _ENTRY_TYPES and _mapping(c.get("level")).get("entry_condition_role") != "reference"
        ]
        if expired:
            items.append({"kind": "expiry", "label": "시그널 만료", "met": False, "evidence": "원 신호의 만료 시각이 지났습니다"})
        for check in structured:
            level = _mapping(check.get("level"))
            covered.add(str(level.get("confirmation") or "").lower())
            status = check.get("status")
            met = True if status == "MET" else False if status == "NOT_MET" else None
            observation = _mapping(check.get("observation"))
            price = _pos(observation.get("price"))
            if met is not None and price is not None:
                evidence = f"{'충족' if met else '미충족'} · 관측 {_price_text(price, self.currency)} ({observation.get('session') or '일자 미확인'})"
            elif met is not None:
                evidence = "충족" if met else "미충족"
            else:
                evidence = str(check.get("needed") or "관측 자료 없음")
            if expired:
                met, evidence = False, "원 신호 만료 · 가격 조건 판정 무효"
            elif stale:
                met, evidence = None, "검토 기한 도래 또는 가격 기준 미검증 · 판정 보류"
            items.append({"kind": "price", "label": self._level_label(level), "met": met, "evidence": evidence})
        if not structured:
            # Without observed price checks, show the declared levels as unknown.
            for level in _levels(thesis):
                if _level_type(level) in _ENTRY_TYPES and level.get("entry_condition_role") != "reference":
                    covered.add(str(level.get("confirmation") or "").lower())
                    items.append({
                        "kind": "price",
                        "label": self._level_label(level),
                        "met": False if expired else None,
                        "evidence": "관측 대조 자료 없음",
                    })
        execution_levels = _mapping(thesis.get("execution_levels"))
        quote_ok = self._quote_current(row)
        asof = row.get("market_data_asof")
        minimum = _pos(execution_levels.get("min_relative_volume"))
        if minimum is not None:
            volume = _pos(row.get("relative_volume"))
            if volume is None or not quote_ok:
                items.append({"kind": "volume", "label": f"상대 거래량 {minimum:g}배 이상", "met": None, "evidence": "당일 시세 시각 또는 상대 거래량 미확인"})
            else:
                items.append({
                    "kind": "volume",
                    "label": f"상대 거래량 {minimum:g}배 이상",
                    "met": volume >= minimum,
                    "evidence": f"상대 거래량 {volume:.2f}배 / 기준 {minimum:g}배 (시세 {asof})",
                })
        elif any(
            str(level.get("volume_rule") or "").strip().rstrip(".") not in _NO_VOLUME_RULE
            for level in _levels(thesis)
            if _level_type(level) in _ENTRY_TYPES
        ):
            items.append({"kind": "text", "label": "거래량 조건", "met": None, "evidence": "원문 조건만 있고 구조화된 수치가 없어 자동 판정하지 않음"})
        if execution_levels.get("vwap_required") is True:
            distance = _num(row.get("vwap_distance_pct"))
            if distance is None or not quote_ok:
                items.append({"kind": "vwap", "label": "VWAP 위 유지", "met": None, "evidence": "당일 시세 시각 또는 VWAP 거리 미확인"})
            else:
                items.append({"kind": "vwap", "label": "VWAP 위 유지", "met": distance > 0, "evidence": f"VWAP 거리 {distance:+.2f}% (시세 {asof})"})
        # Free-text conditions are never parsed. Stage rules that no structured
        # level of the same confirmation type covers, and every trigger sentence,
        # stay on the list as unknown.
        seen_text: set[str] = set()
        for rule, confirmations in _ENTRY_STAGE_RULES.items():
            text = str(execution_levels.get(rule) or "").strip()
            if text and not (confirmations & covered) and text not in seen_text:
                seen_text.add(text)
                items.append({"kind": "text", "label": _STAGE_LABELS[rule], "met": None, "evidence": f"원문 조건 · 자동 판정 불가: {text}"})
        for text in _items(plan_row.get("trigger_conditions")):
            if isinstance(text, str) and text.strip() and text.strip() not in seen_text:
                seen_text.add(text.strip())
                items.append({"kind": "text", "label": "발동 조건", "met": None, "evidence": f"원문 조건 · 자동 판정 불가: {text.strip()}"})
        if items:
            reason = self._stale_reason(plan_row)
            items.append({
                "kind": "fresh",
                "label": "시세·계좌 최신성",
                "met": True if reason is None else None,
                "evidence": "트레이드 플랜·계좌·환율이 기한 안" if reason is None else reason,
            })
        return items

    def _stale_reason(self, plan_row: Mapping[str, Any]) -> str | None:
        if not plan_row:
            return "트레이드 플랜 행 없음 · 재확인 필요"
        if plan_row.get("status") not in {"CONDITIONAL", "OBSERVE"}:
            return f"트레이드 플랜 상태 {plan_row.get('status') or '미확인'} · 재확인 필요"
        valid_until = _timestamp(plan_row.get("valid_until"))
        if valid_until is None or valid_until <= self.clock:
            return "트레이드 플랜 유효 기한 만료 또는 미확인"
        if self.plan.get("account_fresh") is not True:
            return "계좌 시점·상태 재확인 필요"
        if self.market == "US" and self.fx is None:
            return "환율 시점(24시간 이내) 미확인"
        return None

    def _level_label(self, level: Mapping[str, Any]) -> str:
        kind = {"BREAKOUT": "돌파", "PULLBACK": "눌림"}.get(_level_type(level), _level_type(level) or "가격")
        low, high, price = _pos(level.get("low")), _pos(level.get("high")), _pos(level.get("price"))
        if low is not None and high is not None:
            value = f"{_price_text(low, self.currency)}~{_price_text(high, self.currency)}"
        else:
            point = price or high or low
            value = _price_text(point, self.currency) if point is not None else "가격 미확인"
        confirmation = _CONFIRMATION_LABELS.get(str(level.get("confirmation") or "").lower())
        return f"{kind} {value}" + (f" · {confirmation}" if confirmation else "")

    # -- target / stop raise ---------------------------------------------------

    def _target(self, row, thesis, action, entry, held) -> dict[str, Any] | None:
        """Upside to the plan's final structured profit target for every card with a buy flow."""

        if held and entry is None:
            return None
        reference = entry or _pos(row.get("last_price"))
        prices: list[float] = []
        for plan in (action.get("profit_taking_plan"), thesis.get("profit_taking_plan")):
            if isinstance(plan, dict) and plan.get("enabled") is True:
                prices.extend(p for p in (_pos(plan.get("stage_1_price")), _pos(plan.get("stage_2_price"))) if p is not None)
        for level in _levels(thesis) + [lv for lv in (thesis.get("risk_action_level"),) if isinstance(lv, dict)]:
            kind = _level_type(level)
            if not _level_currency_ok(level, self.currency):
                continue
            price = _pos(level.get("price")) or _pos(level.get("high"))
            if price is None:
                continue
            if kind == "TAKE_PROFIT" or (kind == "TRIM" and reference is not None and price > reference):
                prices.append(price)
        if not prices or reference is None:
            return {"status": "미확인", "price": None, "upside_pct": None, "reference_price": _round(reference)}
        best = max(prices)
        return {
            "status": "확인",
            "price": _round(best),
            "upside_pct": _round((best / reference - 1) * 100, 4),
            "reference_price": _round(reference),
        }

    def _stop_raise(self, row, thesis, action, atr) -> dict[str, Any] | None:
        last = _pos(row.get("last_price"))
        if last is None:
            return None
        existing = None
        for level in (action.get("risk_action_level"), thesis.get("risk_action_level")):
            if isinstance(level, dict) and _level_type(level) in _STOP_TYPES and _level_currency_ok(level, self.currency):
                existing = _pos(level.get("price")) or _pos(level.get("low"))
                if existing is not None:
                    break
        if existing is None:
            return None
        candidates: list[tuple[float, str]] = []
        for plan in (action.get("profit_taking_plan"), thesis.get("profit_taking_plan")):
            if isinstance(plan, dict) and plan.get("enabled") is True:
                trailing = _pos(plan.get("trailing_stop_price"))
                if trailing is not None and trailing < last:
                    candidates.append((trailing, "TRAILING_STOP_PLAN"))
        if atr is not None:
            atr_stop = last - self.settings["atr_stop_multiple"] * atr
            if 0 < atr_stop < last:
                candidates.append((atr_stop, "ATR"))
        if not candidates:
            return None
        proposed, source = max(candidates)
        if proposed <= existing:
            return None
        return {
            "existing_stop": _round(existing),
            "proposed_stop": _round(proposed),
            "proposed_source": source,
            "last_price": _round(last),
        }

    # -- badges --------------------------------------------------------------

    def _badges(self, state: Mapping[str, Any], sizing: Mapping[str, Any]) -> list[dict[str, str]]:
        settings = self.settings
        row, identity, held, target = state["row"], state["identity"], state["held"], state["target"]
        analyzed = state["entry"] is not None or held
        found: dict[str, dict[str, str]] = {}
        # earnings
        event = None
        if self.earnings_loader is not None:
            try:
                event = self.earnings_loader(self.market, str(row.get("ticker") or ""), row)
            except Exception:
                event = None
        blocked = None
        self.counters["EARNINGS_TRIED"] += 1
        event = _event_day(event)
        if event is not None and event < self.local_day:
            event = None  # a past date says nothing about when the next report comes
        if event is not None and self.session_day is not None:
            try:
                blocked = earnings_blocked(self.market, self.session_day, event, int(settings["earnings_blackout_before"]), 0)
            except Exception:
                blocked = None
        self.counters["EARNINGS_KNOWN"] += blocked is not None
        if blocked is True:
            found["EARNINGS_WITHIN_3D"] = _badge("EARNINGS_WITHIN_3D", f"실적 발표 {settings['earnings_blackout_before']}거래일 이내", "warn")
        elif blocked is None:
            found["EARNINGS_UNKNOWN"] = _badge("EARNINGS_UNKNOWN", "실적 발표일 미확인", "info")
        # regime
        if self.regime is None:
            found["REGIME_UNKNOWN"] = _badge("REGIME_UNKNOWN", "시장 레짐 미확인", "info")
        elif self.regime == "CORRECTION":
            found["REGIME_CORRECTION"] = _badge("REGIME_CORRECTION", "시장 레짐 조정(correction) · 신규 매수 주의", "warn")
        # sector (the candidate itself never counts as a held peer)
        sector = str(row.get("sector") or "").strip().lower()
        if not sector:
            found["SECTOR_UNKNOWN"] = _badge("SECTOR_UNKNOWN", "섹터 미확인", "info")
        else:
            known = sum(1 for other, other_sector in self.held_rows if other != identity and other_sector == sector)
            unknown = sum(1 for other, other_sector in self.held_rows if other != identity and not other_sector)
            unknown += len(self.orphan_positions - {identity})
            limit = settings["max_same_sector_holdings"]
            if known >= limit:
                found["SAME_SECTOR_3PLUS"] = _badge("SAME_SECTOR_3PLUS", f"같은 섹터 보유 {known}종목 (기준 {limit}종목)", "warn")
            elif known + unknown >= limit:
                found["SECTOR_COUNT_UNKNOWN"] = _badge(
                    "SECTOR_COUNT_UNKNOWN",
                    f"섹터 미확인 보유 {unknown}종목 포함 시 기준 {limit}종목에 도달할 수 있음 · 확인 필요",
                    "info",
                )
        # sizing based
        if sizing.get("min_qty_exceeds_risk") is True and sizing.get("stop_too_wide") is not True:
            found["MIN_QTY_EXCEEDS_RISK"] = _badge("MIN_QTY_EXCEEDS_RISK", "1주 위험이 거래당 위험 한도 초과", "warn")
        if sizing.get("stop_too_wide") is True:
            found["STOP_TOO_WIDE"] = _badge("STOP_TOO_WIDE", f"손절 거리 {sizing['stop_distance_pct']:.1f}% > 한도 {settings['max_stop_distance_pct']:g}%", "warn")
        # recent stop-out (only when the trade data is in this build path)
        if self.stop_outs is not None:
            cooldown = timedelta(hours=float(settings["post_stop_cooldown_hours"]))
            if any(t == identity and timedelta(0) <= self.clock - when <= cooldown for t, when in self.stop_outs):
                found["RECENT_STOP_OUT_24H"] = _badge("RECENT_STOP_OUT_24H", "24시간 내 같은 종목 손절 매도 이력", "warn")
        elif state["entry"] is not None:
            found["STOP_OUT_HISTORY_UNKNOWN"] = _badge("STOP_OUT_HISTORY_UNKNOWN", "최근 손절 이력 미확인", "info")
        # target (every card with a buy flow)
        if target is not None:
            upside = target.get("upside_pct")
            if target.get("status") != "확인" or upside is None:
                found["TARGET_UNKNOWN"] = _badge("TARGET_UNKNOWN", "목표가 미확인 (제외하지 않음)", "info")
            elif upside < settings["min_target_pct"]:
                found["TARGET_BELOW_5PCT"] = _badge("TARGET_BELOW_5PCT", f"목표 상승여력 {upside:.1f}% < {settings['min_target_pct']:g}%", "warn")
        if analyzed and state["atr"] is None:
            found["ATR_UNKNOWN"] = _badge("ATR_UNKNOWN", "ATR14 미확인", "info")
        if analyzed:
            found["TRACK_RECORD_UNVERIFIED"] = _badge("TRACK_RECORD_UNVERIFIED", "이 유형 신호의 과거 성적 검증 전", "info")
        return [found[code] for code in _BADGE_ORDER if code in found]

    # -- summary ---------------------------------------------------------------

    def summary(self, cards: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
        counts = Counter(card["status_code"] for card in cards.values())
        unavailable: list[str] = []
        total = len(cards)
        if self.settings is not None and total:
            if self.stop_outs is None:
                unavailable.append("RECENT_STOP_OUT_24H")
            if self.counters["EARNINGS_TRIED"] and not self.counters["EARNINGS_KNOWN"]:
                unavailable.append("EARNINGS_DATE")
            if self.regime is None:
                unavailable.append("MARKET_REGIME")
            if not self.counters["ATR_KNOWN"]:
                unavailable.append("ATR14")
            unavailable.append("TRACK_RECORD")
        used = self.budget_used_krw
        return {
            "market": self.market,
            "settings_status": "확인" if self.settings is not None else STATUS_SETTINGS_UNKNOWN,
            "settings_state": self.settings["status"] if self.settings is not None else None,
            "card_count": total,
            "ready_count": counts["READY"],
            "held_back_count": counts["HOLD_BACK"],
            "excluded_count": counts["EXCLUDED"],
            "wait_count": counts["WAIT"],
            "holding_review_count": counts["HOLDING_REVIEW"],
            "not_applicable_count": counts["NOT_APPLICABLE"],
            "settings_unknown_count": counts["SETTINGS_UNKNOWN"],
            "unavailable_checks": sorted(set(unavailable)),
            "market_regime": self.regime,
            "fx_status": "확인" if self.fx is not None else "환율 미확인",
            "cash_status": "확인" if self.cash_krw is not None else "미확인",
            "budget_krw": _round(self.cash_krw, 2),
            "budget_allocated_krw": _round(used, 2) if self.cash_krw is not None else None,
            "budget_remaining_krw": _round(max(0.0, self.cash_krw - used), 2) if self.cash_krw is not None else None,
            "held_without_sector": self.held_without_sector,
            "execution_gate": {"blocked": bool(self.market_gate), "reasons": list(self.market_gate)},
            "notes": [
                "수량은 신규 매수 예산을 주문 가능 후보 순서대로 나눠 쓴 참고용 값입니다. 후보가 아닌 카드의 수량은 전체 예산 기준 독립 계산입니다.",
                "주문 승인이 아니며 주문 가능 상태가 아닙니다.",
            ],
            "order_ready": False,
            "execution_authorized": False,
        }
