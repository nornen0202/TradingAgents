"""Pure, advisory risk checks for a native-currency live satellite sleeve."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Literal


DecimalInput = Decimal | int | str
_MARKET_CURRENCIES = {"KR": "KRW", "US": "USD"}


@dataclass(frozen=True)
class LiveRiskLimits:
    satellite_cap_krw: DecimalInput | None = None
    satellite_cap_usd: DecimalInput | None = None
    max_trade_risk_pct: DecimalInput | None = None
    max_daily_loss_pct: DecimalInput | None = None
    max_drawdown_pct: DecimalInput | None = None  # Signed loss from the high-water mark.
    max_daily_new_buys: int | None = None
    allowed_markets: Sequence[str] = ()
    max_symbol_weight_pct: DecimalInput | None = None


@dataclass(frozen=True)
class EquityPoint:
    observed_at: datetime
    equity: DecimalInput


@dataclass(frozen=True)
class EquityCurve:
    market: str
    currency: str
    session_open_at: datetime
    points: Sequence[EquityPoint]


@dataclass(frozen=True)
class AccountState:
    market: str
    currency: str
    symbol: str
    observed_at: datetime
    position_quantity: DecimalInput  # Long shares available for reduction.
    allocated_capital: DecimalInput | None = None
    gross_exposure: DecimalInput | None = None  # Includes pending buy commitments.
    symbol_exposure: DecimalInput | None = None  # The symbol's portion of gross exposure.
    daily_new_buys: int | None = None
    equity_curve: EquityCurve | None = None


@dataclass(frozen=True)
class TradeProposal:
    market: str
    currency: str
    symbol: str
    side: Literal["BUY", "SELL"]
    quantity: DecimalInput
    entry_price: DecimalInput | None = None
    stop_price: DecimalInput | None = None
    quantity_step: DecimalInput | None = None


@dataclass(frozen=True)
class GuardrailReason:
    code: str
    actual: Fraction | int | str | None = None
    limit: Fraction | int | None = None
    message: str | None = None


@dataclass(frozen=True)
class GuardrailDecision:
    status: Literal["BLOCK", "ALLOW", "RESIZE", "ALLOW_REDUCTION", "REDUCTION_UNVERIFIED"]
    reasons: tuple[GuardrailReason, ...] = ()
    suggested_quantity: Fraction | None = None
    requested_risk: Fraction | None = None


@dataclass(frozen=True)
class KillDecision:
    status: Literal["UNKNOWN", "HOLD", "HALT_TO_SHADOW"]
    reasons: tuple[GuardrailReason, ...] = ()
    daily_loss_pct: Fraction | None = None
    drawdown_pct: Fraction | None = None


def _number(value: object, name: str) -> Fraction:
    if type(value) in (Decimal, int, str):
        try:
            decimal = Decimal(value)
        except InvalidOperation:
            pass
        else:
            if decimal.is_finite():
                return Fraction(decimal)
    raise ValueError(f"{name} must be a finite decimal string, integer, or Decimal")


def _percent(value: object, name: str, *, signed: bool = False) -> Fraction:
    percent = _number(value, name)
    if not 0 < (-percent if signed else percent) <= 100:
        raise ValueError(f"{name} must be {'negative' if signed else 'positive'} with magnitude up to 100")
    return percent


def _timestamp(value: object, name: str) -> datetime:
    if isinstance(value, datetime) and value.utcoffset() is not None:
        try:
            return value.astimezone(timezone.utc)
        except OverflowError:
            pass
    raise ValueError(f"{name} must be a timezone-aware datetime representable in UTC")


def _valid_currency(market: str, currency: str) -> bool:
    return isinstance(market, str) and market in _MARKET_CURRENCIES and currency == _MARKET_CURRENCIES[market]


def _equity_metrics(
    curve: EquityCurve, as_of: datetime, expected_observed_at: datetime | None,
) -> tuple[Fraction, Fraction]:
    if not isinstance(curve, EquityCurve) or not _valid_currency(curve.market, curve.currency):
        raise ValueError("equity curve must identify a supported market and native currency")
    cutoff = _timestamp(as_of, "as_of")
    session_open = _timestamp(curve.session_open_at, "session_open_at")
    if not isinstance(curve.points, Sequence) or not curve.points:
        raise ValueError("equity points are missing")

    opening = peak = previous = None
    for point in curve.points:
        if not isinstance(point, EquityPoint):
            raise ValueError("equity point has an invalid type")
        observed = _timestamp(point.observed_at, "equity point observed_at")
        if observed > cutoff or (previous is not None and observed <= previous):
            raise ValueError("equity points must be strictly increasing and at or before as_of")
        current = _number(point.equity, "equity")
        if observed == session_open:
            opening = current
        peak = current if peak is None else max(peak, current)
        previous = observed

    if opening is None or opening <= 0:
        raise ValueError("a positive equity point at session_open_at is required")
    if expected_observed_at is not None and previous != expected_observed_at:
        raise ValueError("latest equity point must match the account observation time")

    daily_loss_pct = max(Fraction(0), 100 * (opening - current) / opening)
    drawdown_pct = 100 * (current - peak) / peak
    return daily_loss_pct, drawdown_pct


def _kill_decision(
    limits: LiveRiskLimits,
    curve: EquityCurve,
    as_of: datetime,
    *,
    expected_observed_at: datetime | None = None,
) -> KillDecision:
    unset = GuardrailReason("LIMITS_NOT_SET", message="both loss thresholds are required to report HOLD")
    thresholds = []
    setting_issues = []
    for name, value, signed in (
        ("max_daily_loss_pct", limits.max_daily_loss_pct, False),
        ("max_drawdown_pct", limits.max_drawdown_pct, True),
    ):
        try:
            threshold = None if value is None else _percent(value, name, signed=signed)
        except ValueError as exc:
            setting_issues.append(GuardrailReason("INVALID_LIMITS", message=str(exc)))
            threshold = None
        thresholds.append(threshold)
    daily_limit, drawdown_limit = thresholds
    if daily_limit is None and drawdown_limit is None:
        return KillDecision("UNKNOWN", tuple(setting_issues) or (unset,))
    try:
        daily_loss, current_drawdown = _equity_metrics(curve, as_of, expected_observed_at)
    except ValueError as exc:
        return KillDecision("UNKNOWN", (GuardrailReason("INVALID_EQUITY_CURVE", message=str(exc)),))

    reasons = []
    if daily_limit is not None and daily_loss >= daily_limit:
        reasons.append(GuardrailReason("DAILY_LOSS_LIMIT", daily_loss, daily_limit))
    if drawdown_limit is not None and current_drawdown <= drawdown_limit:
        reasons.append(GuardrailReason("DRAWDOWN_LIMIT", current_drawdown, drawdown_limit))
    if reasons:
        return KillDecision("HALT_TO_SHADOW", tuple(reasons + setting_issues), daily_loss, current_drawdown)
    if daily_limit is None or drawdown_limit is None:
        return KillDecision("UNKNOWN", tuple(setting_issues) or (unset,), daily_loss, current_drawdown)
    return KillDecision("HOLD", daily_loss_pct=daily_loss, drawdown_pct=current_drawdown)


def evaluate_kill_switch(
    limits: LiveRiskLimits | None, equity_curve: EquityCurve, *, as_of: datetime,
) -> KillDecision:
    """Assess current loss against the session opening and historical peak."""
    if limits is None:
        limits = LiveRiskLimits()
    if not isinstance(limits, LiveRiskLimits):
        return KillDecision("UNKNOWN", (GuardrailReason("INVALID_LIMITS", message="expected LiveRiskLimits"),))
    return _kill_decision(limits, equity_curve, as_of)


def _block(code: str, *, message: str | None = None) -> GuardrailDecision:
    return GuardrailDecision("BLOCK", (GuardrailReason(code, message=message),))


def _size_entry(
    quantity: Fraction, step: Fraction, entry: Fraction, risk_per_share: Fraction,
    capital: Fraction, gross: Fraction, symbol: Fraction, risk_pct: Fraction, weight_pct: Fraction,
) -> GuardrailDecision:
    bounds = (
        ("TRADE_RISK_LIMIT", Fraction(0), risk_per_share, capital * risk_pct / 100),
        ("CAPITAL_LIMIT", gross, entry, capital),
        ("SYMBOL_WEIGHT_LIMIT", symbol, entry, capital * weight_pct / 100),
    )
    steps = quantity // step
    reasons = []
    for code, committed, amount_per_share, limit in bounds:
        projected = committed + quantity * amount_per_share
        if projected > limit:
            reasons.append(GuardrailReason(code, projected, limit))
            steps = min(steps, (limit - committed) // (amount_per_share * step))

    requested_risk = quantity * risk_per_share
    if steps <= 0:
        return GuardrailDecision("BLOCK", tuple(reasons), requested_risk=requested_risk)
    return GuardrailDecision("RESIZE" if reasons else "ALLOW", tuple(reasons), steps * step, requested_risk)


def evaluate_new_entry(
    limits: LiveRiskLimits | None, account_state: AccountState | None, proposal: TradeProposal, *, as_of: datetime,
) -> GuardrailDecision:
    """Assess a long buy or verify a long-position reduction from supplied evidence."""
    if not isinstance(proposal, TradeProposal):
        return _block("INVALID_PROPOSAL", message="expected TradeProposal")
    try:
        quantity = _number(proposal.quantity, "quantity")
        if quantity <= 0 or proposal.side not in ("BUY", "SELL"):
            raise ValueError("a positive quantity and BUY or SELL side are required")
        if (not _valid_currency(proposal.market, proposal.currency)
                or not isinstance(proposal.symbol, str) or not proposal.symbol.strip()):
            raise ValueError("proposal must identify a symbol, supported market, and native currency")
    except ValueError as exc:
        return _block("INVALID_PROPOSAL", message=str(exc))

    account = account_state
    reducing = proposal.side == "SELL"
    try:
        if not isinstance(account, AccountState):
            raise ValueError("expected AccountState")
        if (account.market, account.currency, account.symbol) != (proposal.market, proposal.currency, proposal.symbol):
            raise ValueError("account and proposal must identify the same market, currency, and symbol")
        observed = _timestamp(account.observed_at, "account observed_at")
        if observed > _timestamp(as_of, "as_of"):
            raise ValueError("account observation is after as_of")
        held = _number(account.position_quantity, "position_quantity")
        if held < 0:
            raise ValueError("position_quantity must be nonnegative")
    except ValueError as exc:
        if reducing:
            reason = GuardrailReason("UNVERIFIED_REDUCTION", message=str(exc))
            return GuardrailDecision("REDUCTION_UNVERIFIED", (reason,))
        return _block("INVALID_ACCOUNT_STATE", message=str(exc))
    if reducing:
        if quantity > held:
            return GuardrailDecision("BLOCK", (GuardrailReason("UNVERIFIED_REDUCTION", quantity, held),))
        return GuardrailDecision("ALLOW_REDUCTION", suggested_quantity=quantity)

    if limits is None:
        limits = LiveRiskLimits()
    if not isinstance(limits, LiveRiskLimits):
        return _block("INVALID_LIMITS", message="expected LiveRiskLimits")
    markets = limits.allowed_markets
    if not isinstance(markets, (tuple, list)) or any(market not in ("KR", "US") for market in markets):
        return _block("INVALID_LIMITS", message="allowed_markets must list KR or US")
    caps = {"KR": limits.satellite_cap_krw, "US": limits.satellite_cap_usd}
    if (not markets or any(caps[market] is None for market in markets)
            or any(value is None for value in (limits.max_trade_risk_pct, limits.max_symbol_weight_pct,
                                               limits.max_daily_new_buys, limits.max_daily_loss_pct,
                                               limits.max_drawdown_pct))):
        return _block("LIMITS_NOT_SET")
    if proposal.market not in markets:
        return GuardrailDecision("BLOCK", (GuardrailReason("MARKET_NOT_ALLOWED", proposal.market),))

    try:
        native_caps = {market: _number(caps[market], "satellite capital cap") for market in markets}
        risk_pct = _percent(limits.max_trade_risk_pct, "max_trade_risk_pct")
        weight_pct = _percent(limits.max_symbol_weight_pct, "max_symbol_weight_pct")
        max_daily_buys = limits.max_daily_new_buys
        if min(native_caps.values()) <= 0 or type(max_daily_buys) is not int or max_daily_buys < 0:
            raise ValueError("capital caps must be positive and the daily buy limit a nonnegative integer")
    except ValueError as exc:
        return _block("INVALID_LIMITS", message=str(exc))

    try:
        entry = _number(proposal.entry_price, "entry_price")
        stop = _number(proposal.stop_price, "stop_price")
        step = _number(proposal.quantity_step, "quantity_step")
        if not 0 < stop < entry or step <= 0 or quantity % step:
            raise ValueError("require 0 < stop_price < entry_price and quantity in positive whole steps")
    except ValueError as exc:
        return _block("INVALID_PROPOSAL", message=str(exc))

    try:
        capital = _number(account.allocated_capital, "allocated_capital")
        gross = _number(account.gross_exposure, "gross_exposure")
        symbol = _number(account.symbol_exposure, "symbol_exposure")
        if capital <= 0 or not 0 <= symbol <= gross:
            raise ValueError("allocated capital must be positive and gross exposure must include symbol exposure")
        if type(account.daily_new_buys) is not int or account.daily_new_buys < 0:
            raise ValueError("daily_new_buys must be a nonnegative integer")
    except ValueError as exc:
        return _block("INVALID_ACCOUNT_STATE", message=str(exc))

    curve = account.equity_curve
    if not isinstance(curve, EquityCurve) or (curve.market, curve.currency) != (account.market, account.currency):
        return _block("INVALID_EQUITY_CURVE", message="equity curve must match the account market and currency")
    kill = _kill_decision(limits, curve, as_of, expected_observed_at=observed)
    if kill.status != "HOLD":
        return GuardrailDecision("BLOCK", kill.reasons)
    if account.daily_new_buys >= max_daily_buys:
        return GuardrailDecision("BLOCK", (GuardrailReason("DAILY_BUY_LIMIT", account.daily_new_buys, max_daily_buys),))
    cap = native_caps[proposal.market]
    if capital > cap:
        return GuardrailDecision("BLOCK", (GuardrailReason("CAPITAL_LIMIT", capital, cap),))

    return _size_entry(quantity, step, entry, entry - stop, capital, gross, symbol, risk_pct, weight_pct)
