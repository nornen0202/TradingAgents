"""Pure, advisory risk checks for a native-currency live satellite sleeve."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Literal
from zoneinfo import ZoneInfo

from .lane_options import STOP_BUFFER_PCT_KR, STOP_BUFFER_PCT_US, buffered_risk_bound, entry_sizing_bounds


DecimalInput = Decimal | int | str
_MARKET_CURRENCIES = {"KR": "KRW", "US": "USD"}
_MARKET_ZONES = {"KR": ZoneInfo("Asia/Seoul"), "US": ZoneInfo("America/New_York")}
HOLDINGS_LOOKUP_RETRIES = 2  # Extra broker holdings lookups after the first failure.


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
    # Owner decisions 2026-12-03. Unlike the limits above these have working defaults.
    max_snapshot_age_seconds: int = 120  # Account snapshot age allowed for a new buy.
    max_equity_age_seconds: int = 300  # Latest NAV point age allowed for a loss verdict.
    stop_buffer_pct_kr: DecimalInput = STOP_BUFFER_PCT_KR
    stop_buffer_pct_us: DecimalInput = STOP_BUFFER_PCT_US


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
    position_quantity: DecimalInput  # Long shares available for reduction, per the local ledger.
    allocated_capital: DecimalInput | None = None
    gross_exposure: DecimalInput | None = None  # Includes pending buy commitments.
    symbol_exposure: DecimalInput | None = None  # The symbol's portion of gross exposure.
    daily_new_buys: int | None = None
    equity_curve: EquityCurve | None = None
    # Last holdings the broker confirmed for this symbol; None when no lookup has succeeded.
    broker_confirmed_quantity: DecimalInput | None = None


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
    # Set when holdings could not be verified: no new buys in this market until reconciliation.
    reconcile_before_new_buys: bool = False


@dataclass(frozen=True)
class KillDecision:
    status: Literal["UNKNOWN", "HOLD", "HALT_TO_SHADOW"]
    reasons: tuple[GuardrailReason, ...] = ()
    daily_loss_pct: Fraction | None = None
    drawdown_pct: Fraction | None = None
    latest_equity: Fraction | None = None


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


def _same_session_day(market: str, session_open: datetime, as_of: datetime) -> bool:
    zone = _MARKET_ZONES[market]
    return session_open.astimezone(zone).date() == as_of.astimezone(zone).date()


def _age_limit(value: object, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _equity_metrics(
    curve: EquityCurve, as_of: datetime, expected_observed_at: datetime | None, max_age_seconds: int,
) -> tuple[Fraction, Fraction, Fraction]:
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
    if not _same_session_day(curve.market, session_open, cutoff):
        raise ValueError("session_open_at must fall on the as_of trading day in the market time zone")
    if cutoff - previous > timedelta(seconds=max_age_seconds):
        raise ValueError(f"latest equity point is older than {max_age_seconds} seconds")

    daily_loss_pct = max(Fraction(0), 100 * (opening - current) / opening)
    drawdown_pct = 100 * (current - peak) / peak
    return daily_loss_pct, drawdown_pct, current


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
        max_age = _age_limit(limits.max_equity_age_seconds, "max_equity_age_seconds")
    except ValueError as exc:
        return KillDecision("UNKNOWN", (GuardrailReason("INVALID_LIMITS", message=str(exc)),))
    try:
        daily_loss, current_drawdown, latest = _equity_metrics(curve, as_of, expected_observed_at, max_age)
    except ValueError as exc:
        return KillDecision("UNKNOWN", (GuardrailReason("INVALID_EQUITY_CURVE", message=str(exc)),))

    reasons = []
    if daily_limit is not None and daily_loss >= daily_limit:
        reasons.append(GuardrailReason("DAILY_LOSS_LIMIT", daily_loss, daily_limit))
    if drawdown_limit is not None and current_drawdown <= drawdown_limit:
        reasons.append(GuardrailReason("DRAWDOWN_LIMIT", current_drawdown, drawdown_limit))
    if reasons:
        return KillDecision("HALT_TO_SHADOW", tuple(reasons + setting_issues), daily_loss, current_drawdown, latest)
    if daily_limit is None or drawdown_limit is None:
        return KillDecision("UNKNOWN", tuple(setting_issues) or (unset,), daily_loss, current_drawdown, latest)
    return KillDecision("HOLD", daily_loss_pct=daily_loss, drawdown_pct=current_drawdown, latest_equity=latest)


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


def confirm_holdings(
    lookup: Callable[[], DecimalInput | None], *, retries: int = HOLDINGS_LOOKUP_RETRIES,
) -> DecimalInput | None:
    """Return the first holdings figure the broker lookup yields, trying ``1 + retries`` times."""
    for _ in range(retries + 1):
        try:
            quantity = lookup()
        except Exception:  # A failed lookup is retried, then reported as missing evidence.
            continue
        if quantity is not None:
            return quantity
    return None


def _usable_holdings(account: object, proposal: TradeProposal, as_of: datetime) -> AccountState | None:
    """Return the snapshot only when it is the same holding and dated at or before as_of."""
    if not isinstance(account, AccountState) or (account.market, account.currency, account.symbol) != (
            proposal.market, proposal.currency, proposal.symbol):
        return None
    try:
        if _timestamp(account.observed_at, "account observed_at") > _timestamp(as_of, "as_of"):
            return None
    except ValueError:
        return None
    return account


def _unverified_reduction(
    quantity: Fraction, account: object, message: str, ledger: Fraction | None = None,
) -> GuardrailDecision:
    """Suggest the smaller of ledger and broker-confirmed holdings, and hold new buys until reconciled."""
    held = []
    if ledger is not None:
        held.append(ledger)
    elif isinstance(account, AccountState):
        try:
            held.append(_number(account.position_quantity, "position_quantity"))
        except ValueError:
            pass
    if isinstance(account, AccountState) and account.broker_confirmed_quantity is not None:
        try:
            held.append(_number(account.broker_confirmed_quantity, "broker_confirmed_quantity"))
        except ValueError:
            pass
    known = [value for value in held if value >= 0]
    suggested = min([quantity, *known]) if known else None
    reason = GuardrailReason("UNVERIFIED_REDUCTION", quantity, suggested, message)
    if suggested is not None and suggested <= 0:
        return GuardrailDecision("BLOCK", (reason,), reconcile_before_new_buys=True)
    return GuardrailDecision("REDUCTION_UNVERIFIED", (reason,), suggested, reconcile_before_new_buys=True)


def _size_entry(
    quantity: Fraction, step: Fraction, entry: Fraction, risk_per_share: Fraction,
    capital: Fraction, risk_budget: Fraction, gross: Fraction, symbol: Fraction, weight_pct: Fraction,
) -> GuardrailDecision:
    bounds = entry_sizing_bounds(
        entry=entry, risk_per_share=risk_per_share, risk_budget=risk_budget,
        cash_per_share=entry, cash_limit=capital, cash_committed=gross,
        symbol_base=capital, symbol_committed=symbol, weight_pct=weight_pct,
    )
    steps = quantity // step
    reasons = []
    for bound in bounds:
        projected = bound.committed + quantity * bound.per_share
        if projected > bound.limit:
            reasons.append(GuardrailReason(bound.code, projected, bound.limit))
            steps = min(steps, bound.max_steps(step))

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
        cutoff = _timestamp(as_of, "as_of")
        if observed > cutoff:
            raise ValueError("account observation is after as_of")
        held = _number(account.position_quantity, "position_quantity")
        if held < 0:
            raise ValueError("position_quantity must be nonnegative")
        broker = account.broker_confirmed_quantity
        if broker is not None and _number(broker, "broker_confirmed_quantity") != held:
            raise ValueError("ledger and broker-confirmed holdings differ")
    except ValueError as exc:
        if reducing:
            return _unverified_reduction(quantity, _usable_holdings(account, proposal, as_of), str(exc))
        return _block("INVALID_ACCOUNT_STATE", message=str(exc))
    if reducing:
        if quantity > held:
            return _unverified_reduction(quantity, account, "sell quantity exceeds ledger holdings", held)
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
        max_snapshot_age = _age_limit(limits.max_snapshot_age_seconds, "max_snapshot_age_seconds")
        buffer_value = {"KR": limits.stop_buffer_pct_kr, "US": limits.stop_buffer_pct_us}[proposal.market]
        stop_buffer = _number(buffer_value, "stop buffer")
        if not 0 <= stop_buffer < 100:
            raise ValueError("stop buffer must be at least 0 and below 100 percent")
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

    age = cutoff - observed
    if age > timedelta(seconds=max_snapshot_age):
        return GuardrailDecision("BLOCK", (GuardrailReason(
            "STALE_ACCOUNT_STATE", Fraction(age // timedelta(microseconds=1), 1_000_000), max_snapshot_age),))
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

    risk_base = min(capital, kill.latest_equity)
    if risk_base <= 0:  # Unreachable while a loss limit holds; kept so sizing never uses a nonpositive base.
        return _block("INVALID_EQUITY_CURVE", message="latest equity must be positive to size a buy")
    risk_per_share, risk_budget = buffered_risk_bound(entry, stop, risk_base, risk_pct, stop_buffer)
    return _size_entry(
        quantity, step, entry, risk_per_share, capital, risk_budget, gross, symbol, weight_pct
    )
