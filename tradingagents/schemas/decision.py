from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from json import JSONDecodeError
from typing import Any, Literal, Mapping, cast


class StructuredDecisionValidationError(ValueError):
    """Raised when a decision payload does not match the required schema."""


class ExplicitPriceRangeConflictError(StructuredDecisionValidationError):
    """A numeric range contradicts an unambiguous price range in its source."""


_PRICE_RANGE_NUMBER = r"(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
_PRICE_UNIT = r"원|달러|KRW(?![A-Za-z])|USD(?![A-Za-z])"
_PRICE_PREFIX = r"[$₩]|(?:KRW|USD)(?![A-Za-z])"
_EXPLICIT_RANGE_PAIR = re.compile(
    rf"(?<![A-Za-z\d_.,+-])(?P<prefix>{_PRICE_PREFIX})?\s*(?P<low>{_PRICE_RANGE_NUMBER})"
    rf"\s*(?P<low_unit>{_PRICE_UNIT})?\s*[-–—~〜]\s*"
    rf"(?P<second_prefix>{_PRICE_PREFIX})?\s*(?P<high>{_PRICE_RANGE_NUMBER})(?![\d.,])"
    rf"\s*(?P<unit>{_PRICE_UNIT})?",
    re.IGNORECASE,
)
_EXPLICIT_PRICE = re.compile(
    rf"(?<![A-Za-z\d_.,+-])(?P<prefix>{_PRICE_PREFIX})?\s*(?P<price>{_PRICE_RANGE_NUMBER})(?![\d.,])"
    rf"\s*(?P<unit>{_PRICE_UNIT})?",
    re.IGNORECASE,
)
_PRICE_CURRENCIES = {"$": "USD", "USD": "USD", "달러": "USD", "₩": "KRW", "KRW": "KRW", "원": "KRW"}
_RANGE_INDICATOR = r"(?:RSI|RVOL|ADX|MACD|ATR|ROC|CCI|stochastic)"


def _non_price_range(text: str, pair: re.Match[str]) -> bool:
    tail = text[pair.end("high"):]
    if pair["unit"]:
        return False  # A literal currency suffix is conclusive, including tight prose.
    if re.match(r"\s*(?:[%％]|(?:퍼센트|주|분|시간|초|일|개월|년)(?![가-힣])|shares?\b|minutes?\b|hours?\b)", tail, re.IGNORECASE):
        return True
    if re.match(r"\s*(?:(?:천|만|억|조)(?:원|달러)|k\b|m\b|b\b|t\b|thousand\b|million\b|billion\b|trillion\b)", tail, re.IGNORECASE):
        return True  # Scaled notation is outside this literal-price validator.
    marked = any(pair[field] for field in ("prefix", "low_unit", "second_prefix", "unit"))
    if marked:
        # Do not interpret an unknown attached ASCII unit as price prose.
        return bool(re.match(r"[A-Za-z]", tail))
    return any((
        text[:pair.start()].rstrip().endswith(":"), tail.lstrip().startswith(":"),
        re.match(r"\d{4}-\d{1,2}-\d{1,2}\b", text[pair.start():].lstrip()),
        re.search(rf"\b{_RANGE_INDICATOR}\s*[:=]?\s*$", text[:pair.start()], re.IGNORECASE),
        re.match(rf"\s*{_RANGE_INDICATOR}\b", tail, re.IGNORECASE),
    ))


def explicit_price_range_conflicts(data: Mapping[str, Any]) -> list[str]:
    """Check only finite numeric bounds against one literal, unit-marked range.

    This is deliberately not a general prose/price parser. Partial/string/point
    bounds, multiple price conditions, unknown units and indicators keep legacy behavior.
    A numeric subrange is valid; neither stored bounds nor source text is repaired.
    """
    execution = data.get("execution_levels")
    levels = execution.get("levels") if isinstance(execution, Mapping) else None
    candidates = (
        [(f"execution_levels.levels[{index}]", item) for index, item in enumerate(levels)]
        if isinstance(levels, list) else []
    )
    candidates.append(("risk_action_level", data.get("risk_action_level")))
    conflicts: list[str] = []
    for path, item in candidates:
        if not isinstance(item, Mapping):
            continue
        raw_bounds = (item.get("low"), item.get("high"))
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in raw_bounds):
            continue
        try:
            low, high = sorted(float(value) for value in raw_bounds)
        except OverflowError:
            continue
        if low == high or not all(math.isfinite(value) for value in (low, high)):
            continue
        text = str(item.get("source_text") or "")
        pairs = [pair for pair in _EXPLICIT_RANGE_PAIR.finditer(text) if not _non_price_range(text, pair)]
        if len(pairs) != 1:
            continue
        pair = pairs[0]
        units = {
            _PRICE_CURRENCIES[value.upper()]
            for field in ("prefix", "low_unit", "second_prefix", "unit")
            if (value := pair[field])
        }
        if len(units) != 1:
            continue
        currency = next(iter(units))
        raw_currency = str(item.get("currency") or "").upper()
        if raw_currency and _PRICE_CURRENCIES.get(raw_currency) != currency:
            continue
        source_low, source_high = sorted(
            float(pair[field].replace(",", "")) for field in ("low", "high")
        )
        if not all(math.isfinite(value) for value in (source_low, source_high)):
            continue
        remainder = text[:pair.start()] + text[pair.end():]
        other_prices = [
            float(match["price"].replace(",", ""))
            for match in _EXPLICIT_PRICE.finditer(remainder)
            if currency in {_PRICE_CURRENCIES[value.upper()] for field in ("prefix", "unit") if (value := match[field])}
        ]
        if any(not source_low <= value <= source_high for value in other_prices):
            continue  # A separate confirmation/stop price may be the intended bound.
        if (
            low < source_low and not math.isclose(low, source_low, rel_tol=1e-9, abs_tol=1e-9)
        ) or (
            high > source_high and not math.isclose(high, source_high, rel_tol=1e-9, abs_tol=1e-9)
        ):
            conflicts.append(
                f"{path}: low/high [{low:g}, {high:g}] outside source_text "
                f"[{source_low:g}, {source_high:g}] {currency}"
            )
    return conflicts


class DecisionRating(str, Enum):
    BUY = "BUY"
    OVERWEIGHT = "OVERWEIGHT"
    HOLD = "HOLD"
    UNDERWEIGHT = "UNDERWEIGHT"
    SELL = "SELL"
    NO_TRADE = "NO_TRADE"


class PortfolioStance(str, Enum):
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"
    BULLISH = "BULLISH"


class EntryAction(str, Enum):
    NONE = "NONE"
    WAIT = "WAIT"
    STARTER = "STARTER"
    ADD = "ADD"
    EXIT = "EXIT"


class RiskAction(str, Enum):
    NONE = "NONE"
    HOLD = "HOLD"
    TRIM_TO_FUND = "TRIM_TO_FUND"
    REDUCE_RISK = "REDUCE_RISK"
    TAKE_PROFIT = "TAKE_PROFIT"
    STOP_LOSS = "STOP_LOSS"
    EXIT = "EXIT"


class SetupQuality(str, Enum):
    WEAK = "WEAK"
    DEVELOPING = "DEVELOPING"
    COMPELLING = "COMPELLING"


class TimeHorizon(str, Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class EntryWindow(str, Enum):
    OPEN = "open"
    MID = "mid"
    LATE = "late"


class TriggerQuality(str, Enum):
    WEAK = "weak"
    MEDIUM = "medium"
    STRONG = "strong"


class SocialSource(str, Enum):
    DEDICATED = "dedicated"
    NEWS_DERIVED = "news_derived"
    UNAVAILABLE = "unavailable"


class PriceLevelType(str, Enum):
    BREAKOUT = "BREAKOUT"
    SUPPORT = "SUPPORT"
    PULLBACK = "PULLBACK"
    INVALIDATION = "INVALIDATION"
    TRIM = "TRIM"
    STOP_LOSS = "STOP_LOSS"
    TAKE_PROFIT = "TAKE_PROFIT"
    RESISTANCE = "RESISTANCE"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, str):
            return self.value == other.upper().replace(" ", "_")
        return super().__eq__(other)

    __hash__ = str.__hash__


PriceLevelConfirmation = Literal["intraday", "close", "two_bar", "next_day", "next_open", "next_session_quote", "volume_confirmed"]
FundingPriority = Literal["low", "medium", "high"]

_SOCIAL_SOURCE_ALIASES = {
    "available": SocialSource.DEDICATED.value,
}
_PRICE_LEVEL_TYPES = {level.value for level in PriceLevelType}
_PRICE_LEVEL_TYPE_ALIASES = {
    "breakout": PriceLevelType.BREAKOUT,
    "support": PriceLevelType.SUPPORT,
    "pullback": PriceLevelType.PULLBACK,
    "invalidation": PriceLevelType.INVALIDATION,
    "trim": PriceLevelType.TRIM,
    "stop_loss": PriceLevelType.STOP_LOSS,
    "stop": PriceLevelType.STOP_LOSS,
    "take_profit": PriceLevelType.TAKE_PROFIT,
    "profit": PriceLevelType.TAKE_PROFIT,
    "resistance": PriceLevelType.RESISTANCE,
}
_PRICE_LEVEL_CONFIRMATIONS = {"intraday", "close", "two_bar", "next_day", "next_open", "next_session_quote", "volume_confirmed"}
_NUMBER_PATTERN = re.compile(r"[-+]?\d*\.?\d+")


@dataclass(frozen=True)
class DataCoverage:
    company_news_count: int
    disclosures_count: int
    social_source: SocialSource
    macro_items_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_news_count": self.company_news_count,
            "disclosures_count": self.disclosures_count,
            "social_source": self.social_source.value,
            "macro_items_count": self.macro_items_count,
        }


@dataclass(frozen=True)
class PriceLevel:
    label: str
    level_type: PriceLevelType
    price: float | None = None
    low: float | None = None
    high: float | None = None
    currency: str | None = None
    confirmation: PriceLevelConfirmation = "close"
    volume_rule: str = ""
    source_text: str = ""
    reason_code: str = ""
    level_type_source: str = ""
    confirmation_group: str | None = None
    entry_condition_role: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result = {
            "label": self.label,
            "level_type": self.level_type_source or _price_level_type_value(self.level_type),
            "price": self.price,
            "low": self.low,
            "high": self.high,
            "currency": self.currency,
            "confirmation": self.confirmation,
            "volume_rule": self.volume_rule,
            "source_text": self.source_text,
            "reason_code": self.reason_code,
        }
        if self.confirmation_group is not None:
            result["confirmation_group"] = self.confirmation_group
        if self.entry_condition_role is not None:
            result["entry_condition_role"] = self.entry_condition_role
        return result


@dataclass(frozen=True)
class ExecutionLevels:
    intraday_pilot_rule: str = ""
    close_confirm_rule: str = ""
    next_day_followthrough_rule: str = ""
    failed_breakout_rule: str = ""
    trim_rule: str = ""
    levels: tuple[PriceLevel, ...] = tuple()
    min_relative_volume: float | None = None
    vwap_required: bool = False
    earliest_pilot_time_local: str = "10:30"
    funding_priority: FundingPriority = "medium"
    entry_window: EntryWindow = EntryWindow.MID
    trigger_quality: TriggerQuality = TriggerQuality.MEDIUM

    def to_dict(self) -> dict[str, Any]:
        return {
            "intraday_pilot_rule": self.intraday_pilot_rule,
            "close_confirm_rule": self.close_confirm_rule,
            "next_day_followthrough_rule": self.next_day_followthrough_rule,
            "failed_breakout_rule": self.failed_breakout_rule,
            "trim_rule": self.trim_rule,
            "levels": [level.to_dict() for level in self.levels],
            "min_relative_volume": self.min_relative_volume,
            "vwap_required": self.vwap_required,
            "earliest_pilot_time_local": self.earliest_pilot_time_local,
            "funding_priority": self.funding_priority,
            "entry_window": self.entry_window.value,
            "trigger_quality": self.trigger_quality.value,
        }


@dataclass(frozen=True)
class ProfitTakingPlan:
    enabled: bool = False
    stage_1_price: float | None = None
    stage_1_fraction: float | None = None
    stage_2_price: float | None = None
    stage_2_fraction: float | None = None
    trailing_stop_price: float | None = None
    trailing_stop_fraction: float | None = None
    keep_core_fraction: float | None = None
    reentry_condition: str = ""
    reason_codes: tuple[str, ...] = tuple()

    def to_dict(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "stage_1_price": self.stage_1_price,
            "stage_1_fraction": self.stage_1_fraction,
            "stage_2_price": self.stage_2_price,
            "stage_2_fraction": self.stage_2_fraction,
            "trailing_stop_price": self.trailing_stop_price,
            "trailing_stop_fraction": self.trailing_stop_fraction,
            "keep_core_fraction": self.keep_core_fraction,
            "reentry_condition": self.reentry_condition,
            "reason_codes": list(self.reason_codes),
        }


@dataclass(frozen=True)
class EntryConditions:
    """Price must be strictly above or below price_level. An equal quote is a touch."""

    price_level: float
    direction: Literal["above", "below"]
    close_confirm: bool
    volume_confirm: bool
    retest_next_session: bool
    no_open_buy: bool

    @classmethod
    def parse(cls, value: Any) -> EntryConditions:
        if not isinstance(value, Mapping) or set(value) != set(cls.__dataclass_fields__):
            raise StructuredDecisionValidationError("entry_conditions requires the complete six-field object")
        price = value["price_level"]
        if type(price) not in (int, float) or not 0 < price <= sys.float_info.max:
            raise StructuredDecisionValidationError("entry_conditions.price_level must be positive and finite")
        direction = value["direction"].lower() if isinstance(value["direction"], str) else None
        if direction not in ("above", "below"):
            raise StructuredDecisionValidationError("entry_conditions.direction must be above or below")
        if any(type(value[key]) is not bool for key in ("close_confirm", "volume_confirm", "retest_next_session", "no_open_buy")):
            raise StructuredDecisionValidationError("entry_conditions confirmation flags must be booleans")
        return cls(**{**value, "direction": direction})


@dataclass(frozen=True)
class InvalidEntryConditions:
    """Serializable marker for an unusable entry plan. Other decision fields remain valid."""

    invalid: Literal[True] = True


def _decision_entry_conditions(value: Any) -> EntryConditions | InvalidEntryConditions | None:
    if value is None:
        return None
    try:
        return EntryConditions.parse(value)
    except StructuredDecisionValidationError:
        return InvalidEntryConditions()


@dataclass(frozen=True)
class StructuredDecision:
    rating: DecisionRating
    portfolio_stance: PortfolioStance
    entry_action: EntryAction
    setup_quality: SetupQuality
    confidence: float
    time_horizon: TimeHorizon
    entry_logic: str
    exit_logic: str
    position_sizing: str
    risk_limits: str
    catalysts: tuple[str, ...]
    invalidators: tuple[str, ...]
    watchlist_triggers: tuple[str, ...]
    data_coverage: DataCoverage
    execution_levels: ExecutionLevels = ExecutionLevels()
    risk_action: RiskAction = RiskAction.NONE
    risk_action_reason: str = ""
    risk_action_reason_codes: tuple[str, ...] = tuple()
    risk_action_confidence: float | None = None
    risk_action_level: PriceLevel | None = None
    profit_taking_plan: ProfitTakingPlan = ProfitTakingPlan()
    conditional_entry_action: EntryAction = EntryAction.NONE
    conditional_entry_valid_until: str | None = None
    entry_conditions: EntryConditions | InvalidEntryConditions | None = None
    conviction_score: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rating": self.rating.value,
            "portfolio_stance": self.portfolio_stance.value,
            "entry_action": self.entry_action.value,
            "conditional_entry_action": self.conditional_entry_action.value,
            "conditional_entry_valid_until": self.conditional_entry_valid_until,
            **({"entry_conditions": asdict(self.entry_conditions)} if self.entry_conditions is not None else {}),
            "setup_quality": self.setup_quality.value,
            "confidence": self.confidence,
            "conviction_score": self.conviction_score,
            "time_horizon": self.time_horizon.value,
            "entry_logic": self.entry_logic,
            "exit_logic": self.exit_logic,
            "position_sizing": self.position_sizing,
            "risk_limits": self.risk_limits,
            "catalysts": list(self.catalysts),
            "invalidators": list(self.invalidators),
            "watchlist_triggers": list(self.watchlist_triggers),
            "data_coverage": self.data_coverage.to_dict(),
            "execution_levels": self.execution_levels.to_dict(),
            "risk_action": self.risk_action.value,
            "risk_action_reason": self.risk_action_reason,
            "risk_action_reason_codes": list(self.risk_action_reason_codes),
            "risk_action_confidence": self.risk_action_confidence,
            "risk_action_level": self.risk_action_level.to_dict() if self.risk_action_level else None,
            "profit_taking_plan": self.profit_taking_plan.to_dict(),
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


def build_decision_output_instructions(context: str) -> str:
    return (
        f"Return only one valid JSON object for the {context}. "
        "Do not wrap it in markdown fences. "
        "The schema is: "
        '{"rating":"NO_TRADE | UNDERWEIGHT | HOLD | OVERWEIGHT | BUY | SELL",'
        '"portfolio_stance":"BEARISH | NEUTRAL | BULLISH",'
        '"entry_action":"NONE | WAIT | STARTER | ADD | EXIT",'
        '"conditional_entry_action":"NONE | STARTER | ADD",'
        '"conditional_entry_valid_until":"timezone-aware ISO timestamp for a justified conditional buy, otherwise null",'
        '"entry_conditions":null,'
        '"risk_action":"NONE | HOLD | TRIM_TO_FUND | REDUCE_RISK | TAKE_PROFIT | STOP_LOSS | EXIT",'
        '"risk_action_reason":"...",'
        '"risk_action_reason_codes":["..."],'
        '"risk_action_confidence":0.0,'
        '"risk_action_level":{"label":"support fail","level_type":"SUPPORT","price":420000,"confirmation":"close","source_text":"close below support","reason_code":"SUPPORT_BROKEN"},'
        '"profit_taking_plan":{"enabled":false,"stage_1_price":131100,"stage_1_fraction":0.20,"stage_2_price":135000,"stage_2_fraction":0.30,"trailing_stop_price":121700,"trailing_stop_fraction":0.25,"keep_core_fraction":0.45,"reentry_condition":"10EMA/VWAP retest holds after cooldown","reason_codes":["EXTENDED_MOVE","PROFIT_TAKING"]},'
        '"setup_quality":"WEAK | DEVELOPING | COMPELLING",'
        '"confidence":0.0,'
        '"conviction_score":null,'
        '"time_horizon":"short | medium | long",'
        '"entry_logic":"...",'
        '"exit_logic":"...",'
        '"position_sizing":"...",'
        '"risk_limits":"...",'
        '"catalysts":["..."],'
        '"invalidators":["..."],'
        '"watchlist_triggers":["..."],'
        '"data_coverage":{"company_news_count":0,"disclosures_count":0,"social_source":"dedicated | news_derived | unavailable","macro_items_count":0},'
        '"execution_levels":{'
        '"intraday_pilot_rule":"Optional only when supported by intraday evidence; otherwise use the dated daily plan",'
        '"close_confirm_rule":"Describe a supported price zone and daily-close confirmation when needed",'
        '"next_day_followthrough_rule":"Reassess the price zone over the next few sessions; state a review deadline",'
        '"failed_breakout_rule":"Cancel new entry when the dated thesis invalidation condition occurs",'
        '"trim_rule":"Trim if invalidation or failed breakout confirms",'
        '"levels":[{"label":"breakout above 426000","level_type":"BREAKOUT","price":426000,"confirmation":"close","volume_rule":"RVOL >= 1.2","source_text":"close above 426,000 with volume","reason_code":"BREAKOUT_TRIGGER"}],'
        '"min_relative_volume":null,'
        '"vwap_required":false,'
        '"earliest_pilot_time_local":"10:30",'
        '"funding_priority":"low | medium | high",'
        '"entry_window":"open | mid | late",'
        '"trigger_quality":"weak | medium | strong"}}. '
        "Treat rating as the legacy medium-term investment/allocation view, not the same-day execution action. "
        "For a named conditional entry price, set entry_conditions to an object containing price_level "
        "(positive number), direction (above or below), and boolean close_confirm, volume_confirm, "
        "retest_next_session and no_open_buy. Above and below are strict: equality does not cross the level. "
        "Use null or omit entry_conditions when there is no such condition. "
        "Include conviction_score as an integer from 0 to 100 for the portfolio manager final decision. "
        "For earlier decision stages use null. "
        "The user is a discretionary investor, not a quantitative intraday trader. Deliver a useful conditional investment plan even with delayed or prior-session prices. "
        "Use dated daily evidence, explicit price ranges (low/high), a review period measured in days or weeks, invalidation, and staged sizing. "
        "Missing live quotes, current account quantities, VWAP or minute bars alone do not invalidate a supported investment thesis or prevent a conditional price-zone plan. "
        "Default to daily-close or next-session confirmation. Require exact minutes, two bars, VWAP, relative volume or a particular clock time only when the evidence makes them necessary; do not stack them mechanically. "
        "A source-supported conditional entry can have a justified multi-session validity window based on analysis date, thesis horizon and known events; it is not an immediate order or proof that the trigger is met. "
        "Unknown cash/holdings prevents an exact order quantity, not a risk-bounded sizing principle. Risk-reducing exits do not require new-buy cash or bullish-volume confirmation. "
        "Never widen a stop to accommodate stale data; exclude future/undated evidence and retain existing risk limits. "
        "Use portfolio_stance for directional view, and entry_action for immediate action today. "
        "Choose conditional_entry_action from the evidence, not from a fixed example: use STARTER/ADD only for a justified BULLISH WAIT plan with numeric levels, no conflicting sell risk, and an explicit timezone-aware validity timestamp; otherwise use NONE and JSON null. "
        "Evaluate both buy-side entry and sell-side/downside risk. "
        "For held positions, explicitly decide whether risk_action should be HOLD, TRIM_TO_FUND, REDUCE_RISK, TAKE_PROFIT, STOP_LOSS, or EXIT. "
        "Use TRIM_TO_FUND only for funding or rotation when the thesis is not invalidated; use REDUCE_RISK, STOP_LOSS, or EXIT for support breaks, invalidation, failed breakout, thesis damage, weak earnings/guidance, regime headwinds, or deteriorated reward/risk. "
        "Use TAKE_PROFIT when the thesis remains valid but an extended move or fading momentum argues for partial de-risking. "
        "When risk_action=TAKE_PROFIT, populate profit_taking_plan with staged partial-profit prices/fractions, trailing stop, keep-core fraction, reentry condition, and reason codes; set enabled=false when no profit-taking plan applies. "
        "Always include risk_action_reason_codes and risk_action_level when a numeric sell-side level exists. "
        "Do not use NO_TRADE solely because entry_action is WAIT. "
        "Always include execution_levels as investor-facing execution rules, even when the action is WAIT. "
        "Populate execution_levels.levels with machine-actionable prices or ranges whenever possible. "
        "Use intraday_pilot_rule for a small regular-session starter only, close_confirm_rule for full-size add or entry, "
        "and next_day_followthrough_rule for the next trading day support or re-breakout check. "
        "For execution_levels.levels, level_type must be one of BREAKOUT, SUPPORT, PULLBACK, INVALIDATION, TRIM, STOP_LOSS, TAKE_PROFIT, RESISTANCE, "
        "and confirmation must be one of intraday, close, two_bar, next_day, next_open, next_session_quote, volume_confirmed. "
        "Only encode entry alternatives the underlying strategy supports. Use confirmation_group on each condition of an explicit alternative. "
        "All conditions in one group are required together, and different groups are alternatives. "
        "Use entry_condition_role=required, without a group, for a condition shared by every alternative. "
        "Use entry_condition_role=reference, without a group, for general support or resistance that does not authorize or gate entry. "
        "For machine-actionable grouped or required entry conditions, use intraday for a regular-session price, close for the completed origin-session close, "
        "next_open only for an official next-session opening price, and next_session_quote only for a fresh regular-session price in the next trading session. "
        "Use next_day for discretionary or unspecified follow-through. It remains a research condition until the required evidence can be stated. "
        "Put extra nuance in label or source_text. "
        "For constructive but unconfirmed setups, prefer HOLD or OVERWEIGHT with portfolio_stance=BULLISH and entry_action=WAIT when the evidence supports watchlist or held exposure. "
        "Reserve NO_TRADE for weak, contradictory, or insufficient theses, no favorable setup to monitor, or data quality gaps that make the view non-investable. "
        "Use BUY or OVERWEIGHT when the thesis is strong and the entry setup is actionable today; do not default to NO_TRADE just because it is available. "
        "Use uppercase enum fields, confidence between 0 and 1 inclusive, and concise but specific strings."
    )


def _extract_json_object(payload: str | Mapping[str, Any]) -> Mapping[str, Any]:
    if isinstance(payload, Mapping):
        return payload

    if not isinstance(payload, str) or not payload.strip():
        raise StructuredDecisionValidationError("Decision payload must be a non-empty JSON string or mapping.")

    text = payload.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].startswith("```"):
            text = "\n".join(lines[1:-1]).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, Mapping):
            return parsed
    except JSONDecodeError:
        pass

    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(text[index:])
        except JSONDecodeError:
            continue
        if isinstance(parsed, Mapping):
            return parsed

    raise StructuredDecisionValidationError("Could not locate a valid JSON object in the decision payload.")


def _require_string(data: Mapping[str, Any], field_name: str) -> str:
    value = data.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise StructuredDecisionValidationError(f"Field '{field_name}' must be a non-empty string.")
    return value.strip()


def _require_string_list(data: Mapping[str, Any], field_name: str) -> tuple[str, ...]:
    value = data.get(field_name)
    if not isinstance(value, list):
        raise StructuredDecisionValidationError(f"Field '{field_name}' must be a list of strings.")

    normalized: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise StructuredDecisionValidationError(
                f"Field '{field_name}' must contain only non-empty strings."
            )
        normalized.append(item.strip())
    return tuple(normalized)


def _optional_string_list(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return tuple()
    normalized: list[str] = []
    for item in value:
        text = str(item or "").strip()
        if text:
            normalized.append(text)
    return tuple(normalized)


def _optional_string(value: Any) -> str:
    return str(value or "").strip()


def _optional_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        if not math.isfinite(value):
            raise StructuredDecisionValidationError("Numeric decision fields must be finite.")
        return float(value)
    numbers = _numbers_from_text(value)
    if any(not math.isfinite(number) for number in numbers):
        raise StructuredDecisionValidationError("Numeric decision fields must be finite.")
    return numbers[0] if numbers else None


def _optional_metric_float(value: Any) -> float | None:
    if value in (None, "") or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        if not math.isfinite(value):
            raise StructuredDecisionValidationError("Numeric decision fields must be finite.")
        return float(value)
    text = str(value)
    text = re.sub(r"\b20\d{2}[-./]\d{1,2}[-./]\d{1,2}\b", " ", text)
    text = re.sub(r"\b\d{1,2}:\d{2}\b", " ", text)
    for match in _NUMBER_PATTERN.finditer(text):
        token = match.group(0)
        if token in {"+", "-", ".", "+.", "-."}:
            continue
        try:
            return float(token)
        except ValueError:
            continue
    return None


def _optional_fraction(value: Any) -> float | None:
    number = _optional_metric_float(value)
    if number is None:
        return None
    if number > 1.0 and number <= 100.0:
        number = number / 100.0
    if not 0.0 <= number <= 1.0:
        return None
    return float(number)


def _optional_bool(value: Any, *, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    if any(token in text for token in ("required", "require", "above vwap", "vwap ok", "must")):
        return True
    if any(token in text for token in ("not required", "optional", "ignore", "indifferent")):
        return False
    return default


def _parse_price_level(raw: Mapping[str, Any]) -> PriceLevel:
    level_type = _normalize_price_level_type(raw.get("level_type"), raw)
    if level_type is None:
        raise StructuredDecisionValidationError(f"Unsupported execution level_type: {raw.get('level_type')!r}.")

    confirmation = _normalize_price_level_confirmation(raw.get("confirmation"))
    group = raw.get("confirmation_group")
    if group is not None and (not isinstance(group, str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}", group) is None):
        raise StructuredDecisionValidationError("Invalid confirmation_group identifier.")
    if group is not None and (not isinstance(raw.get("confirmation"), str)
                              or raw["confirmation"] not in _PRICE_LEVEL_CONFIRMATIONS):
        raise StructuredDecisionValidationError("Grouped execution levels require an explicit confirmation.")
    entry_role = raw.get("entry_condition_role")
    if entry_role is not None and (
        entry_role not in ("required", "reference")
        or group is not None
        or level_type not in {"BREAKOUT", "RESISTANCE", "PULLBACK", "SUPPORT"}
        or (entry_role == "required" and raw.get("confirmation") not in ("intraday", "close", "next_open", "next_session_quote"))
    ):
        raise StructuredDecisionValidationError("Invalid entry_condition_role or confirmation.")

    label = _optional_string(raw.get("label")) or _optional_string(raw.get("source_text")) or level_type
    low = _optional_float(raw.get("low"))
    high = _optional_float(raw.get("high"))
    price = _optional_float(raw.get("price"))
    if low is None or high is None:
        range_low, range_high = _range_from_values(
            raw.get("price"),
            raw.get("low"),
            raw.get("high"),
        )
        if range_low is None or range_high is None:
            range_low, range_high = _range_from_context(
                raw.get("label"),
                raw.get("source_text"),
            )
        if range_low is not None and range_high is not None:
            low = range_low if low is None else low
            high = range_high if high is None else high
            if _has_multiple_numbers(raw.get("price")):
                price = None
    if low is not None and high is not None and low > high:
        low, high = high, low
    if _range_is_incompatible_with_price(price=price, low=low, high=high):
        low = None
        high = None

    return PriceLevel(
        label=label,
        level_type=level_type,
        price=price,
        low=low,
        high=high,
        currency=_optional_string(raw.get("currency")) or None,
        confirmation=confirmation,
        volume_rule=_optional_string(raw.get("volume_rule")),
        source_text=_optional_string(raw.get("source_text")),
        reason_code=_optional_string(raw.get("reason_code")),
        level_type_source=_optional_string(raw.get("level_type")),
        confirmation_group=group,
        entry_condition_role=entry_role,
    )


def _parse_execution_levels(data: Mapping[str, Any]) -> ExecutionLevels:
    raw = data.get("execution_levels")
    if not isinstance(raw, Mapping):
        return ExecutionLevels()

    entry_window = _normalize_entry_window(raw.get("entry_window"))
    trigger_quality = _normalize_trigger_quality(raw.get("trigger_quality"))

    funding_priority = _normalize_funding_priority(raw.get("funding_priority"))

    level_items: list[PriceLevel] = []
    raw_levels = raw.get("levels")
    if isinstance(raw_levels, list):
        for item in raw_levels:
            if not isinstance(item, Mapping):
                continue
            try:
                level_items.append(_parse_price_level(item))
            except StructuredDecisionValidationError:
                if item.get("confirmation_group") is not None or item.get("entry_condition_role") is not None:
                    raise
                continue

    return ExecutionLevels(
        intraday_pilot_rule=_optional_string(raw.get("intraday_pilot_rule")),
        close_confirm_rule=_optional_string(raw.get("close_confirm_rule")),
        next_day_followthrough_rule=_optional_string(raw.get("next_day_followthrough_rule")),
        failed_breakout_rule=_optional_string(raw.get("failed_breakout_rule")),
        trim_rule=_optional_string(raw.get("trim_rule")),
        levels=tuple(level_items),
        min_relative_volume=_optional_metric_float(raw.get("min_relative_volume")),
        vwap_required=_optional_bool(raw.get("vwap_required"), default=False),
        earliest_pilot_time_local=_optional_string(raw.get("earliest_pilot_time_local")) or "10:30",
        funding_priority=funding_priority,
        entry_window=entry_window,
        trigger_quality=trigger_quality,
    )


def _price_from_level(level: PriceLevel | None, *, prefer_high: bool = True) -> float | None:
    if level is None:
        return None
    if level.price is not None:
        return level.price
    if prefer_high and level.high is not None:
        return level.high
    if not prefer_high and level.low is not None:
        return level.low
    return level.low if level.low is not None else level.high


def _parse_profit_taking_plan(
    data: Mapping[str, Any],
    *,
    risk_action: RiskAction,
    risk_action_reason_codes: tuple[str, ...],
    risk_action_level: PriceLevel | None,
) -> ProfitTakingPlan:
    raw = data.get("profit_taking_plan")
    raw_plan = raw if isinstance(raw, Mapping) else {}
    has_raw_plan = isinstance(raw, Mapping)
    risk_level_type = _price_level_type_value(risk_action_level.level_type) if risk_action_level else ""
    has_profit_level = risk_level_type in {PriceLevelType.TAKE_PROFIT.value, PriceLevelType.RESISTANCE.value}
    enabled_default = risk_action == RiskAction.TAKE_PROFIT or has_profit_level
    enabled = _optional_bool(raw_plan.get("enabled"), default=enabled_default if has_raw_plan else enabled_default)
    if has_raw_plan and raw_plan.get("enabled") is None:
        enabled = enabled or any(
            raw_plan.get(key) not in (None, "")
            for key in (
                "stage_1_price",
                "stage_2_price",
                "trailing_stop_price",
                "stage_1_fraction",
                "stage_2_fraction",
                "trailing_stop_fraction",
            )
        )

    fallback_price = _price_from_level(risk_action_level, prefer_high=True) if has_profit_level else None
    stage_1_price = _optional_float(raw_plan.get("stage_1_price"))
    stage_2_price = _optional_float(raw_plan.get("stage_2_price"))
    trailing_stop_price = _optional_float(raw_plan.get("trailing_stop_price"))
    stage_1_fraction = _optional_fraction(raw_plan.get("stage_1_fraction"))
    stage_2_fraction = _optional_fraction(raw_plan.get("stage_2_fraction"))
    trailing_stop_fraction = _optional_fraction(raw_plan.get("trailing_stop_fraction"))
    keep_core_fraction = _optional_fraction(raw_plan.get("keep_core_fraction"))

    if enabled and stage_1_price is None:
        stage_1_price = fallback_price
    if enabled and stage_1_fraction is None and (stage_1_price is not None or risk_action == RiskAction.TAKE_PROFIT):
        stage_1_fraction = 0.20

    reason_codes = [
        *risk_action_reason_codes,
        *_optional_string_list(raw_plan.get("reason_codes")),
    ]
    if risk_action_level and risk_action_level.reason_code:
        reason_codes.append(risk_action_level.reason_code)
    if enabled and not reason_codes:
        reason_codes.append("PROFIT_TAKING")

    return ProfitTakingPlan(
        enabled=bool(enabled),
        stage_1_price=stage_1_price,
        stage_1_fraction=stage_1_fraction,
        stage_2_price=stage_2_price,
        stage_2_fraction=stage_2_fraction,
        trailing_stop_price=trailing_stop_price,
        trailing_stop_fraction=trailing_stop_fraction,
        keep_core_fraction=keep_core_fraction,
        reentry_condition=_optional_string(raw_plan.get("reentry_condition")),
        reason_codes=tuple(dict.fromkeys(str(code).strip().upper() for code in reason_codes if str(code).strip())),
    )


def _numbers_from_text(value: Any) -> list[float]:
    if value in (None, "") or isinstance(value, bool):
        return []
    if isinstance(value, int | float):
        return [float(value)]
    text = _strip_non_price_numeric_context(str(value))
    korean_values: list[float] = []
    consumed_spans: list[tuple[int, int]] = []
    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*만\s*([\d,]+)(?=원|\s|~|-|$)", text):
        major = float(match.group(1)) * 10000
        minor = float(str(match.group(2) or 0).replace(",", ""))
        korean_values.append(major + minor)
        consumed_spans.append(match.span())
    text_for_manse = text
    for start, end in reversed(consumed_spans):
        text_for_manse = text_for_manse[:start] + " " * (end - start) + text_for_manse[end:]
    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*만", text_for_manse):
        korean_values.append(float(match.group(1)) * 10000)
    text = re.sub(r"\d+(?:\.\d+)?\s*만\s*[\d,]*", " ", text)
    text = re.sub(r"\b\d{1,2}:\d{2}\b", " ", text)
    text = text.replace(",", "")
    text = re.sub(r"(?<=\d)\s*[-\u2013\u2014~]\s*(?=\d)", " ", text)
    numbers: list[float] = list(korean_values)
    for match in _NUMBER_PATTERN.finditer(text):
        token = match.group(0)
        if token in {"+", "-", ".", "+.", "-."}:
            continue
        try:
            numbers.append(float(token))
        except ValueError:
            continue
    return numbers


def _range_from_values(*values: Any) -> tuple[float | None, float | None]:
    for value in values:
        numbers = _numbers_from_text(value)
        if len(numbers) >= 2:
            first, second = numbers[0], numbers[1]
            return (min(first, second), max(first, second))
    return (None, None)


def _range_from_context(*values: Any) -> tuple[float | None, float | None]:
    for value in values:
        text = str(value or "")
        sanitized = _strip_non_price_numeric_context(text)
        lowered = text.lower()
        pair = re.search(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*[-\u2013\u2014~]\s*(\d[\d,]*(?:\.\d+)?)(?![\w.])", sanitized)
        if pair:
            first, second = (float(value.replace(",", "")) for value in pair.groups())
            return min(first, second), max(first, second)
        has_explicit_range = bool(re.search(r"\d[\d,]*(?:\.\d+)?\s*[-\u2013\u2014~]\s*\d", sanitized))
        has_range_words = any(token in lowered for token in ("zone", "range", "between", "from ", "구간", "~"))
        if not has_explicit_range and not has_range_words:
            continue
        numbers = _numbers_from_text(text)
        if len(numbers) == 2:
            first, second = numbers[0], numbers[1]
            return (min(first, second), max(first, second))
    return (None, None)


def _has_multiple_numbers(value: Any) -> bool:
    return len(_numbers_from_text(value)) >= 2


def _strip_non_price_numeric_context(text: str) -> str:
    cleaned = str(text or "")
    # Unicode word boundaries do not separate digits from Korean particles
    # (e.g. 2026-09-29의). Dates and clocks must never become price ranges.
    cleaned = re.sub(r"(?<!\d)[12]\d{3}[-./]\d{1,2}[-./]\d{1,2}(?!\d)", " ", cleaned)
    cleaned = re.sub(r"(?<!\d)(?:[12]\d{3}\s*년\s*)?\d{1,2}\s*월\s*\d{1,2}\s*일(?!\d)", " ", cleaned)
    cleaned = re.sub(r"(?<!\d)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?!\d)", " ", cleaned)
    cleaned = re.sub(r"(?<!\d)\d{1,2}\s*시(?:\s*\d{1,2}\s*분)?(?:\s*\d{1,2}\s*초)?", " ", cleaned)
    # Remove the entire percentage range before individual percentages. Taking
    # only '50%' out of '25~50%' leaves 25 behind and can pair it with $94.72.
    percent_number = r"[-+]?\d[\d,]*(?:\.\d+)?"
    percent_unit = r"(?:%|percent\b|퍼센트)"
    cleaned = re.sub(
        rf"{percent_number}\s*(?:{percent_unit})?\s*(?:[-\u2013\u2014~]|\bto\b)\s*{percent_number}\s*{percent_unit}",
        " ", cleaned, flags=re.IGNORECASE,
    )
    cleaned = re.sub(rf"{percent_number}\s*{percent_unit}", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\b(?:rvol|rsi)\s*(?:>=|<=|>|<|=|:)?\s*[-+]?\d+(?:\.\d+)?\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b\d+(?:\.\d+)?\s*(?:ema|sma|ma)(?=\s|[,.);:]|$)",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b\d+(?:\.\d+)?\s*(?:일|day|days|week|weeks|주)(?=\s|[,.);:]|$)",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\d[\d,]*(?:\.\d+)?\s*(?:주|shares?|shares)(?=\s|[,.);:]|$)",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned


def _range_is_incompatible_with_price(
    *,
    price: float | None,
    low: float | None,
    high: float | None,
) -> bool:
    if price is None or low is None or high is None:
        return False
    largest_range_value = max(abs(float(low)), abs(float(high)))
    if largest_range_value == 0:
        return True
    return float(price) >= 10_000 and largest_range_value < float(price) * 0.2


def _normalize_text(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").strip().lower()).strip()


def _price_level_type_value(value: Any) -> str:
    if isinstance(value, PriceLevelType):
        return value.value
    text = str(value or "").strip()
    if not text:
        return ""
    normalized = text.upper().replace(" ", "_")
    alias = _PRICE_LEVEL_TYPE_ALIASES.get(normalized.lower())
    return text if alias else normalized


def _normalize_price_level_type(value: Any, raw: Mapping[str, Any]) -> PriceLevelType | None:
    text = _normalize_text(value)
    compact = text.replace(" ", "_")
    alias = _PRICE_LEVEL_TYPE_ALIASES.get(compact)
    if alias is not None:
        return alias
    upper = compact.upper()
    if upper in _PRICE_LEVEL_TYPES:
        return PriceLevelType(upper)
    context = _normalize_text(
        " ".join(
            str(raw.get(field) or "")
            for field in ("label", "source_text", "level_type", "confirmation")
        )
    )
    haystack = f"{text} {context}".strip()
    if not haystack:
        return None
    if any(token in haystack for token in ("take profit", "profit target", "take-profit")):
        return PriceLevelType.TAKE_PROFIT
    if any(token in haystack for token in ("stop loss", "stop-loss", "stop out", "loss control")):
        return PriceLevelType.STOP_LOSS
    if any(token in haystack for token in ("trim", "reduce", "funding source")):
        return PriceLevelType.TRIM
    if any(token in haystack for token in ("invalid", "invalidation", "fail", "loss", "below")):
        return PriceLevelType.INVALIDATION
    if any(token in haystack for token in ("pullback", "retest", "buy zone", "dip")):
        return PriceLevelType.PULLBACK
    if any(token in haystack for token in ("support", "downside", "floor", "reference")):
        return PriceLevelType.SUPPORT
    if any(token in haystack for token in ("resistance", "target", "upside", "ceiling")):
        return PriceLevelType.RESISTANCE
    if any(token in haystack for token in ("breakout", "trigger", "reclaim", "break above")):
        return PriceLevelType.BREAKOUT
    return None


def _normalize_price_level_confirmation(value: Any) -> PriceLevelConfirmation:
    text = _normalize_text(value)
    compact = text.replace(" ", "_")
    if compact in _PRICE_LEVEL_CONFIRMATIONS:
        return cast(PriceLevelConfirmation, compact)
    if not text:
        return "close"
    if any(token in text for token in ("volume confirmed", "volume confirmation", "rvol confirmed", "volume_confirmed")):
        return "volume_confirmed"
    if ("two" in text and "bar" in text) or "2 bar" in text or "two_bar" in compact:
        return "two_bar"
    if any(token in text for token in ("next day", "follow through", "followthrough", "next session")):
        return "next_day"
    if any(token in text for token in ("close", "daily", "eod", "end of day", "strong close")):
        return "close"
    if any(token in text for token in ("intraday", "touch", "hold", "reclaim", "stall", "test", "vwap")):
        return "intraday"
    return "close"


def _normalize_funding_priority(value: Any) -> FundingPriority:
    text = _normalize_text(value)
    if "high" in text:
        return "high"
    if "low" in text:
        return "low"
    return "medium"


def _normalize_entry_window(value: Any) -> EntryWindow:
    text = _normalize_text(value)
    if "open" in text:
        return EntryWindow.OPEN
    if "late" in text or "close" in text:
        return EntryWindow.LATE
    return EntryWindow.MID


def _normalize_trigger_quality(value: Any) -> TriggerQuality:
    text = _normalize_text(value)
    if "strong" in text or "high" in text:
        return TriggerQuality.STRONG
    if "weak" in text or "low" in text:
        return TriggerQuality.WEAK
    return TriggerQuality.MEDIUM


def _infer_stance_action_from_rating(rating: DecisionRating) -> tuple[PortfolioStance, EntryAction, SetupQuality]:
    if rating in {DecisionRating.BUY, DecisionRating.OVERWEIGHT}:
        return PortfolioStance.BULLISH, EntryAction.ADD, SetupQuality.COMPELLING
    if rating == DecisionRating.HOLD:
        return PortfolioStance.NEUTRAL, EntryAction.WAIT, SetupQuality.DEVELOPING
    if rating in {DecisionRating.UNDERWEIGHT, DecisionRating.SELL}:
        return PortfolioStance.BEARISH, EntryAction.EXIT, SetupQuality.WEAK
    return PortfolioStance.NEUTRAL, EntryAction.NONE, SetupQuality.DEVELOPING


def _infer_risk_action_from_legacy(
    *,
    rating: DecisionRating,
    portfolio_stance: PortfolioStance,
    entry_action: EntryAction,
    setup_quality: SetupQuality,
    data: Mapping[str, Any],
) -> tuple[RiskAction, tuple[str, ...], str]:
    text_blob = " ".join(
        str(data.get(field) or "")
        for field in (
            "risk_action_reason",
            "exit_logic",
            "risk_limits",
            "invalidators",
            "watchlist_triggers",
            "catalysts",
        )
    ).lower()
    has_true_risk_condition = any(
        token in text_blob
        for token in (
            "support",
            "invalidation",
            "invalidat",
            "stop",
            "loss",
            "failed breakout",
            "breakout fail",
            "guidance",
            "earnings miss",
            "thesis",
            "below",
            "breach",
            "broken",
        )
    )
    portfolio_relative = str(data.get("portfolio_relative_action") or "").strip().upper()
    if portfolio_relative == RiskAction.TRIM_TO_FUND.value and not has_true_risk_condition:
        return RiskAction.NONE, tuple(), ""
    if rating == DecisionRating.SELL and entry_action == EntryAction.EXIT:
        return RiskAction.EXIT, ("LEGACY_SELL_EXIT",), "Legacy SELL rating with EXIT entry action."
    if (
        rating == DecisionRating.UNDERWEIGHT
        or portfolio_stance == PortfolioStance.BEARISH
        or setup_quality == SetupQuality.WEAK
    ) and has_true_risk_condition:
        return RiskAction.REDUCE_RISK, ("LEGACY_WEAK_RISK_SETUP",), "Legacy weak/bearish setup with downside-risk evidence."
    return RiskAction.NONE, tuple(), ""


def _parse_risk_action(
    *,
    data: Mapping[str, Any],
    rating: DecisionRating,
    portfolio_stance: PortfolioStance,
    entry_action: EntryAction,
    setup_quality: SetupQuality,
) -> tuple[RiskAction, str, tuple[str, ...], float | None, PriceLevel | None]:
    fallback_action, fallback_codes, fallback_reason = _infer_risk_action_from_legacy(
        rating=rating,
        portfolio_stance=portfolio_stance,
        entry_action=entry_action,
        setup_quality=setup_quality,
        data=data,
    )
    raw_action = str(data.get("risk_action") or "").strip().upper()
    if not raw_action:
        risk_action = fallback_action
    else:
        try:
            risk_action = RiskAction(raw_action)
        except ValueError as exc:
            raise StructuredDecisionValidationError(f"Unsupported risk action: {data.get('risk_action')!r}.") from exc

    reason = _optional_string(data.get("risk_action_reason")) or fallback_reason
    reason_codes = _optional_string_list(data.get("risk_action_reason_codes")) or fallback_codes
    confidence = _optional_float(data.get("risk_action_confidence"))
    if confidence is not None and not 0.0 <= confidence <= 1.0:
        raise StructuredDecisionValidationError("Field 'risk_action_confidence' must be between 0 and 1 inclusive.")

    risk_level = None
    raw_level = data.get("risk_action_level")
    if isinstance(raw_level, Mapping):
        try:
            risk_level = _parse_price_level(raw_level)
        except StructuredDecisionValidationError:
            risk_level = None
    if risk_level is None and risk_action in {RiskAction.TAKE_PROFIT, RiskAction.REDUCE_RISK, RiskAction.STOP_LOSS, RiskAction.EXIT}:
        for level in _parse_execution_levels(data).levels:
            normalized = _price_level_type_value(level.level_type)
            if risk_action == RiskAction.TAKE_PROFIT and normalized in {
                PriceLevelType.TAKE_PROFIT.value,
                PriceLevelType.RESISTANCE.value,
            }:
                risk_level = level
                break
            if risk_action != RiskAction.TAKE_PROFIT and normalized in {
                PriceLevelType.SUPPORT.value,
                PriceLevelType.INVALIDATION.value,
                PriceLevelType.STOP_LOSS.value,
                PriceLevelType.TRIM.value,
            }:
                risk_level = level
                break
    return risk_action, reason, tuple(dict.fromkeys(reason_codes)), confidence, risk_level


def is_conviction_score(value: Any) -> bool:
    return type(value) is int and 0 <= value <= 100


def parse_structured_decision(payload: str | Mapping[str, Any]) -> StructuredDecision:
    data = _extract_json_object(payload)
    # Validate raw rows before the legacy level parsers can drop a bad row or
    # substitute another risk level. This enters the existing bounded repair.
    conflicts = explicit_price_range_conflicts(data)
    if conflicts:
        raise ExplicitPriceRangeConflictError("structured_price_range_conflict: " + "; ".join(conflicts))
    missing_fields = {
        "rating",
        "confidence",
        "time_horizon",
        "entry_logic",
        "exit_logic",
        "position_sizing",
        "risk_limits",
        "catalysts",
        "invalidators",
    } - set(data.keys())
    if missing_fields:
        missing = ", ".join(sorted(missing_fields))
        raise StructuredDecisionValidationError(f"Decision payload is missing required fields: {missing}.")

    try:
        rating = DecisionRating(str(data["rating"]).strip().upper())
    except ValueError as exc:
        raise StructuredDecisionValidationError(f"Unsupported rating: {data.get('rating')!r}.") from exc

    try:
        confidence = float(data["confidence"])
    except (TypeError, ValueError) as exc:
        raise StructuredDecisionValidationError("Field 'confidence' must be numeric.") from exc
    if not 0.0 <= confidence <= 1.0:
        raise StructuredDecisionValidationError("Field 'confidence' must be between 0 and 1 inclusive.")

    conviction_score = data.get("conviction_score")
    if not is_conviction_score(conviction_score):
        conviction_score = None

    try:
        time_horizon = TimeHorizon(str(data["time_horizon"]).strip().lower())
    except ValueError as exc:
        raise StructuredDecisionValidationError(
            f"Unsupported time horizon: {data.get('time_horizon')!r}."
        ) from exc

    inferred_stance, inferred_entry, inferred_setup = _infer_stance_action_from_rating(rating)

    try:
        portfolio_stance = PortfolioStance(str(data.get("portfolio_stance", inferred_stance.value)).strip().upper())
    except ValueError as exc:
        raise StructuredDecisionValidationError(
            f"Unsupported portfolio stance: {data.get('portfolio_stance')!r}."
        ) from exc

    try:
        entry_action = EntryAction(str(data.get("entry_action", inferred_entry.value)).strip().upper())
    except ValueError as exc:
        raise StructuredDecisionValidationError(
            f"Unsupported entry action: {data.get('entry_action')!r}."
        ) from exc

    try:
        setup_quality = SetupQuality(str(data.get("setup_quality", inferred_setup.value)).strip().upper())
    except ValueError as exc:
        raise StructuredDecisionValidationError(
            f"Unsupported setup quality: {data.get('setup_quality')!r}."
        ) from exc

    risk_action, risk_action_reason, risk_action_reason_codes, risk_action_confidence, risk_action_level = _parse_risk_action(
        data=data,
        rating=rating,
        portfolio_stance=portfolio_stance,
        entry_action=entry_action,
        setup_quality=setup_quality,
    )
    profit_taking_plan = _parse_profit_taking_plan(
        data,
        risk_action=risk_action,
        risk_action_reason_codes=risk_action_reason_codes,
        risk_action_level=risk_action_level,
    )

    raw_coverage = data.get("data_coverage") if isinstance(data.get("data_coverage"), Mapping) else {}
    social_source_raw = str(raw_coverage.get("social_source", "unavailable")).strip().lower()
    social_source_raw = _SOCIAL_SOURCE_ALIASES.get(social_source_raw, social_source_raw)
    try:
        social_source = SocialSource(social_source_raw)
    except ValueError as exc:
        raise StructuredDecisionValidationError(
            f"Unsupported social source: {raw_coverage.get('social_source')!r}."
        ) from exc

    execution_levels = _parse_execution_levels(data)
    try:
        conditional_entry = EntryAction(str(data.get("conditional_entry_action") or "NONE").upper())
    except ValueError as exc:
        raise StructuredDecisionValidationError("Unsupported conditional_entry_action") from exc
    valid_until = data.get("conditional_entry_valid_until") or None
    if conditional_entry not in {EntryAction.NONE, EntryAction.STARTER, EntryAction.ADD}:
        raise StructuredDecisionValidationError("Conditional entry must be NONE, STARTER or ADD")
    if conditional_entry != EntryAction.NONE:
        if entry_action != EntryAction.WAIT or portfolio_stance != PortfolioStance.BULLISH:
            raise StructuredDecisionValidationError("Conditional buying requires BULLISH stance and current WAIT")
        if risk_action not in {RiskAction.NONE, RiskAction.HOLD}:
            raise StructuredDecisionValidationError("Conditional buying conflicts with a sell-side risk action")
        raw_execution = data.get("execution_levels")
        raw_levels = raw_execution.get("levels") if isinstance(raw_execution, Mapping) else None
        if not isinstance(raw_levels, list):
            raise StructuredDecisionValidationError("Conditional buying requires a levels array")
        # Do not promote numeric prose extracted by legacy parsers into an order.
        numeric_entry = any(
            isinstance(level, Mapping)
            and str(level.get("level_type", "")).upper() in {"BREAKOUT", "PULLBACK", "SUPPORT"}
            and any(isinstance(level.get(k), (int, float)) and not isinstance(level.get(k), bool)
                    and math.isfinite(level[k]) and level[k] > 0 for k in ("price", "low"))
            for level in raw_levels
        )
        if not numeric_entry:
            raise StructuredDecisionValidationError("Conditional buying requires explicit numeric entry levels")
        for level in raw_levels:
            if not isinstance(level, Mapping) or str(level.get("level_type", "")).upper() not in {
                "BREAKOUT", "RESISTANCE", "PULLBACK", "SUPPORT"
            }:
                continue
            values = [level[k] for k in ("price", "low", "high") if level.get(k) is not None]
            if not values or any(
                not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v <= 0
                for v in values
            ):
                raise StructuredDecisionValidationError("Every conditional entry level must be explicit numeric data")
        try:
            expires = datetime.fromisoformat(valid_until)
            if expires.tzinfo is None:
                raise ValueError("missing timezone")
        except (TypeError, ValueError) as exc:
            raise StructuredDecisionValidationError("Conditional buying requires timezone-aware valid_until") from exc
        valid_until = expires.isoformat()

    decision = StructuredDecision(
        entry_conditions=_decision_entry_conditions(data.get("entry_conditions")),
        rating=rating,
        portfolio_stance=portfolio_stance,
        entry_action=entry_action,
        setup_quality=setup_quality,
        confidence=confidence,
        conviction_score=conviction_score,
        time_horizon=time_horizon,
        entry_logic=_require_string(data, "entry_logic"),
        exit_logic=_require_string(data, "exit_logic"),
        position_sizing=_require_string(data, "position_sizing"),
        risk_limits=_require_string(data, "risk_limits"),
        catalysts=_require_string_list(data, "catalysts"),
        invalidators=_require_string_list(data, "invalidators"),
        watchlist_triggers=_require_string_list(data, "watchlist_triggers") if "watchlist_triggers" in data else tuple(),
        data_coverage=DataCoverage(
            company_news_count=max(0, int(raw_coverage.get("company_news_count", 0) or 0)),
            disclosures_count=max(0, int(raw_coverage.get("disclosures_count", 0) or 0)),
            social_source=social_source,
            macro_items_count=max(0, int(raw_coverage.get("macro_items_count", 0) or 0)),
        ),
        execution_levels=execution_levels,
        conditional_entry_action=conditional_entry,
        conditional_entry_valid_until=valid_until if conditional_entry != EntryAction.NONE else None,
        risk_action=risk_action,
        risk_action_reason=risk_action_reason,
        risk_action_reason_codes=risk_action_reason_codes,
        risk_action_confidence=risk_action_confidence,
        risk_action_level=risk_action_level,
        profit_taking_plan=profit_taking_plan,
    )
    # String/partial bounds can become numeric only during normalization. Check
    # that representation before returning it, while bounded LLM repair still
    # owns validation failures rather than a later signal/artifact consumer.
    conflicts = explicit_price_range_conflicts(decision.to_dict())
    if conflicts:
        raise ExplicitPriceRangeConflictError("structured_price_range_conflict: " + "; ".join(conflicts))
    return decision


def ensure_structured_decision_json(payload: str | Mapping[str, Any]) -> str:
    return parse_structured_decision(payload).to_json()
