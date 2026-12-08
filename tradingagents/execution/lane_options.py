"""Shared sizing and evidence checks for the opt-in shadow lanes."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from fractions import Fraction

from tradingagents.charting.bars import finite
from tradingagents.dataflows.intraday.us_symbols import kis_symbol


# Percentage below the stop price assumed for the stop fill.
STOP_BUFFER_PCT_KR = "1.0"
STOP_BUFFER_PCT_US = "0.5"
_STOP_BUFFER_PCT = {"KR": STOP_BUFFER_PCT_KR, "US": STOP_BUFFER_PCT_US}

_EQUITY_ETFS = {
    "US": frozenset({
        "SPY", "VOO", "IVV", "RSP", "QQQ", "QQQM", "DIA", "IWM", "VTI", "SMH", "SOXX",
        "XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY",
    }),
    "KR": frozenset({"069500", "102110", "229200"}),
}
_ATR_PERIOD = 14
_LIQUIDITY_PERIOD = 20


def buffered_risk_bound(
    entry: Fraction, stop: Fraction, base: Fraction, risk_pct: Fraction, buffer_pct: Fraction,
) -> tuple[Fraction, Fraction]:
    """Return the buffered per-share loss and total risk budget."""
    return entry - stop * (1 - buffer_pct / 100), base * risk_pct / 100


@dataclass(frozen=True)
class EntrySizingBound:
    code: str
    committed: Fraction
    per_share: Fraction
    limit: Fraction

    def max_steps(self, step: Fraction) -> int:
        return (self.limit - self.committed) // (self.per_share * step)


def entry_sizing_bounds(
    *, entry: Fraction, risk_per_share: Fraction, risk_budget: Fraction,
    cash_per_share: Fraction, cash_limit: Fraction, symbol_base: Fraction, weight_pct: Fraction,
    cash_committed: Fraction = Fraction(0), symbol_committed: Fraction = Fraction(0),
) -> tuple[EntrySizingBound, ...]:
    """Build the risk, capital and optional symbol-weight bounds for an entry."""
    bounds = (
        EntrySizingBound("TRADE_RISK_LIMIT", Fraction(0), risk_per_share, risk_budget),
        EntrySizingBound("CAPITAL_LIMIT", cash_committed, cash_per_share, cash_limit),
    )
    if weight_pct:
        bounds += (EntrySizingBound("SYMBOL_WEIGHT_LIMIT", symbol_committed, entry, symbol_base * weight_pct / 100),)
    return bounds


def risk_quantity(
    market: str, entry: float, stop: float, nav: float, cash: float,
    fee_bps: float, risk_pct: float, weight_pct: float,
) -> int:
    """Size a new whole-share position against risk, fee-inclusive cash and weight."""
    if market not in _STOP_BUFFER_PCT:
        return 0
    try:
        price, stop_price, equity, available, fee, risk, weight = (
            Fraction(str(value)) for value in (entry, stop, nav, cash, fee_bps, risk_pct, weight_pct)
        )
    except (ValueError, ZeroDivisionError):
        return 0
    if not (0 < stop_price < price and equity > 0 and available > 0
            and fee >= 0 and 0 < risk <= 100 and 0 <= weight <= 100):
        return 0
    loss_per_share, budget = buffered_risk_bound(
        price, stop_price, equity, risk, Fraction(_STOP_BUFFER_PCT[market]),
    )
    bounds = entry_sizing_bounds(
        entry=price, risk_per_share=loss_per_share, risk_budget=budget,
        cash_per_share=price * (1 + fee / 10_000), cash_limit=available,
        symbol_base=equity, weight_pct=weight,
    )
    return min(bound.max_steps(Fraction(1)) for bound in bounds)


def wilder_atr(bars: Mapping[date, object], previous_session: date) -> float | None:
    """Compute ATR14 through the prior session, seeded with 14 true ranges."""
    days = sorted(day for day in bars if type(day) is date and day <= previous_session)
    if len(days) <= _ATR_PERIOD or days[-1] != previous_session:
        return None
    ranges: list[float] = []
    previous_close = None
    for day in days:
        bar = bars[day]
        high = finite(getattr(bar, "high", None))
        low = finite(getattr(bar, "low", None))
        close = finite(getattr(bar, "close", None))
        if high is None or low is None or close is None or not 0 < low <= close <= high:
            return None
        if previous_close is not None:
            ranges.append(max(high - low, abs(high - previous_close), abs(low - previous_close)))
        previous_close = close
    atr = sum(ranges[:_ATR_PERIOD]) / _ATR_PERIOD
    for true_range in ranges[_ATR_PERIOD:]:
        atr = (atr * (_ATR_PERIOD - 1) + true_range) / _ATR_PERIOD
    return finite(atr)


def liquidity_detail(bars: Mapping[date, object], minimum: float) -> str | None:
    """Check mean close times volume across the last 20 completed daily bars."""
    if minimum == 0:
        return None
    days = sorted(day for day in bars if type(day) is date)[-_LIQUIDITY_PERIOD:]
    if len(days) < _LIQUIDITY_PERIOD:
        return "LIQUIDITY_UNKNOWN"
    daily_values = []
    for day in days:
        bar = bars[day]
        close = finite(getattr(bar, "close", None))
        volume = finite(getattr(bar, "volume", None))
        if close is None or close <= 0 or volume is None or volume < 0:
            return "LIQUIDITY_UNKNOWN"
        daily_values.append(close * volume)
    average = finite(sum(daily_values) / _LIQUIDITY_PERIOD)
    if average is None:
        return "LIQUIDITY_UNKNOWN"
    return "LIQUIDITY_BELOW_MIN" if average < minimum else None


def _text(value: object) -> str:
    return value.strip().upper() if isinstance(value, str) else ""


def _ticker(market: str, ticker: str) -> str:
    symbol = _text(ticker).split(":")[-1]
    if market == "KR":
        return symbol.removesuffix(".KS").removesuffix(".KQ")
    return symbol


def instrument_detail(market: str, ticker: str, classification: str | None) -> str | None:
    """Return the exclusion for a classified instrument in the satellite universe."""
    kind = _text(classification)
    if kind == "STOCK":
        return None
    if kind == "ETF":
        return None if _ticker(market, ticker) in _EQUITY_ETFS.get(market, ()) else "ETF_NOT_ALLOWLISTED"
    return kind if kind in {"ETN", "LEVERAGED"} else "UNCLASSIFIED"


def _product_row(payload: object) -> Mapping:
    if not isinstance(payload, Mapping) or str(payload.get("rt_cd", "0")) not in {"0", ""}:
        return {}
    output = payload.get("output")
    return output if isinstance(output, Mapping) else {}


def _kr_instrument(payload: object) -> str | None:
    row = _product_row(payload)
    market_name = _text(row.get("rprs_mrkt_kor_name"))
    sector_name = _text(row.get("bstp_kor_isnm"))
    if "ETN" in market_name or "ETN" in sector_name:
        return "ETN"
    if market_name == "ETF" or sector_name.startswith("ETF"):
        return "ETF"
    return "STOCK" if market_name and sector_name else None


def _us_instrument(payload: object) -> str | None:
    row = _product_row(payload)
    name = " " + _text(row.get("prdt_eng_name"))
    if _text(row.get("sgle_item_lvrg_etp_yn")) == "Y":
        return "LEVERAGED"
    if " ETN" in name:
        return "ETN"
    if _text(row.get("ovrs_stck_etf_risk_drtp_cd")) or " ETF" in name:
        return "ETF"
    return "STOCK" if name.strip() else None


def default_instrument_loader(market: str, ticker: str, *, client=None) -> str | None:
    """Classify a listing with the read-only KIS quote and product metadata feeds."""
    if market not in _EQUITY_ETFS or not (symbol := _ticker(market, ticker)):
        return None
    from .prism_autotrader import _shared_kis_quote_client

    try:
        client = client if client is not None else _shared_kis_quote_client()
    except Exception:
        return None
    if market == "KR":
        try:
            return _kr_instrument(client.domestic_price(symbol))
        except Exception:
            return None
    for exchange in ("NAS", "NYS", "AMS"):
        try:
            kind = _us_instrument(client.overseas_product_info_raw(kis_symbol(symbol), exchange=exchange))
        except Exception:
            continue
        if kind is not None:
            return kind
    return None


def _event_date(value: object) -> date | None:
    if type(value) is date:
        return value
    if isinstance(value, str):
        try:
            day = date.fromisoformat(value)
        except ValueError:
            return None
        if day.isoformat() == value:
            return day
    return None


def default_earnings_loader(market: str, ticker: str, candidate: Mapping) -> date | None:
    """Read an earnings date from the candidate's existing research evidence."""
    direct = _event_date(candidate.get("earnings_date"))
    if direct is not None:
        return direct
    guard = candidate.get("event_guard")
    value = guard.get("earnings_date") if isinstance(guard, Mapping) else getattr(guard, "earnings_date", None)
    return _event_date(value)


def earnings_blocked(
    market: str, session_day: date, event_date: date | str | None, before: int, after: int,
) -> bool:
    """Test the inclusive earnings window using the market's trading sessions."""
    event_day = _event_date(event_date)
    if event_day is None:
        return False
    from tradingagents.research_calendar import research_sessions

    first, last = sorted((session_day, event_day))
    sessions = {day for day, _, _ in research_sessions(market, first, last)}
    limit = before if session_day < event_day else after
    return session_day in sessions and len(sessions - {event_day}) <= limit
