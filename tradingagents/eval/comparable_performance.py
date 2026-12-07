"""Common offline cost, cash flow, and price-path contracts."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
import math
from typing import Iterable, Mapping

from tradingagents.dataflows.market_policy import aware_datetime


class ValuationStatus(StrEnum):
    MEASURED = "MEASURED"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    UNKNOWN = "UNKNOWN"
    PRICE_MISSING = "PRICE_MISSING"
    CARRIED_PRICE = "CARRIED_PRICE"
    CORPORATE_ACTION_UNVERIFIED = "CORPORATE_ACTION_UNVERIFIED"
    COST_ASSUMPTION_UNVERIFIED = "COST_ASSUMPTION_UNVERIFIED"
    PRICE_RETURN_ONLY = "PRICE_RETURN_ONLY"
    NO_CONTROL_ENTRIES = "NO_CONTROL_ENTRIES"
    CASH_ZERO_ASSUMPTION = "CASH_ZERO_ASSUMPTION"


def _finite(value):
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True)
class Instrument:
    market: str
    instrument_type: str
    ticker: str
    currency: str


@dataclass(frozen=True)
class CostRate:
    market: str
    instrument_type: str
    ticker: str | None
    effective_from: date
    effective_to: date | None
    fee_bps: float
    buy_tax_bps: float
    sell_tax_bps: float
    buy_regulatory_bps: float
    sell_regulatory_bps: float
    half_spread_bps: float
    slippage_bps: float
    fx_bps: float
    source_id: str | None
    source_sha256: str | None = None
    available_at: datetime | None = None
    published_at: datetime | None = None

    def __post_init__(self):
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("cost effective dates are reversed")
        numbers = (self.fee_bps, self.buy_tax_bps, self.sell_tax_bps, self.buy_regulatory_bps,
                   self.sell_regulatory_bps, self.half_spread_bps, self.slippage_bps, self.fx_bps)
        if any(not _finite(value) or value < 0 or value >= 10_000 for value in numbers):
            raise ValueError("invalid cost in basis points")
        if max(self.buy_bps, self.sell_bps) >= 10_000:
            raise ValueError("total cost must be less than 100%")

    @property
    def buy_bps(self):
        return self.fee_bps + self.buy_tax_bps + self.buy_regulatory_bps + self.half_spread_bps + self.slippage_bps

    @property
    def sell_bps(self):
        return self.fee_bps + self.sell_tax_bps + self.sell_regulatory_bps + self.half_spread_bps + self.slippage_bps


def resolve_cost(rates: Iterable[CostRate], instrument: Instrument, session: date, *, as_of: datetime) -> dict:
    """Select a rate published and available by the cutoff, using availability for legacy records."""
    if as_of.utcoffset() is None:
        raise ValueError("cost decision cutoff must be timezone aware")
    matching = [
        rate for rate in rates
        if (rate.market, rate.instrument_type) == (instrument.market, instrument.instrument_type)
        and rate.ticker in (None, instrument.ticker)
        and rate.effective_from <= session and (rate.effective_to is None or session <= rate.effective_to)
    ]
    visible = []
    for rate in matching:
        available = aware_datetime(rate.available_at)
        published = available if rate.published_at is None else aware_datetime(rate.published_at)
        if published is None or published > as_of:
            continue
        if rate.available_at is not None and (available is None or not published <= available <= as_of):
            continue
        visible.append(rate)
    exact = [rate for rate in visible if rate.ticker is not None]
    chosen = exact or visible
    if len(chosen) != 1:
        return {"status": ValuationStatus.COST_ASSUMPTION_UNVERIFIED, "reason": "RATE_MISSING_OR_AMBIGUOUS", "rate": None}
    rate = chosen[0]
    digest = rate.source_sha256 or ""
    verified = bool(rate.source_id) and len(digest) == 64 and all(char in "0123456789abcdef" for char in digest.lower())
    return {"status": ValuationStatus.MEASURED if verified else ValuationStatus.COST_ASSUMPTION_UNVERIFIED,
            "reason": None if verified else "RATE_SOURCE_UNVERIFIED", "rate": rate}


@dataclass(frozen=True)
class PositionMark:
    ticker: str
    quantity: float
    price: float | None
    cost_basis: float | None = None
    sell_bps: float | None = None
    evidence: ValuationStatus = ValuationStatus.MEASURED


@dataclass(frozen=True)
class NavObservation:
    session_date: date
    cash: float | None
    positions: tuple[PositionMark, ...] = ()
    external_flow: float = 0.0
    dividends: float | None = 0.0
    trading_costs: float | None = 0.0
    realized_pnl: float | None = None
    fx_to_base: float | None = None
    flow_in_base: float | None = None
    opportunity_status: ValuationStatus = ValuationStatus.MEASURED
    cash_interest: float | None = None
    dividend_receivable: float | None = 0.0
    valuation_reasons: tuple[str, ...] = ()


def daily_nav(
    sessions: Iterable[date], observations: Mapping[date, NavObservation], *,
    initial_capital: float, currency: str, base_currency: str, initial_fx: float | None = None,
    cost_status: ValuationStatus = ValuationStatus.COST_ASSUMPTION_UNVERIFIED,
    return_basis: ValuationStatus = ValuationStatus.PRICE_RETURN_ONLY, lane: str,
) -> dict:
    """Value dated closing snapshots. Cash includes booked costs, income and end-of-day flows.

    A raw carry value is preserved as indicative NAV. Neither its daily return nor
    the following return enters a daily sample. Amounts are in the lane currency.
    """
    days = tuple(sessions)
    if not _finite(initial_capital) or initial_capital <= 0 or tuple(sorted(set(days))) != days:
        raise ValueError("positive capital and ordered unique sessions required")
    if set(observations) - set(days) or any(day != row.session_date for day, row in observations.items()):
        raise ValueError("valuations must be keyed to requested sessions")
    previous, previous_fx = initial_capital, 1.0 if currency == base_currency else initial_fx
    prior_base_nav = previous * previous_fx if _finite(previous_fx) and previous_fx > 0 else None
    peak, flow_adjusted_nav, drawdown = initial_capital, initial_capital, 0.0
    rows, full_path, full_fx_path = [], bool(days), bool(days)
    for day in days:
        row = observations.get(day) or NavObservation(day, None, opportunity_status=ValuationStatus.NOT_AVAILABLE)
        reasons = []
        if row.opportunity_status != ValuationStatus.MEASURED:
            reasons.append(row.opportunity_status)
        if not _finite(row.cash):
            reasons.append(ValuationStatus.NOT_AVAILABLE)
        flow_components = (row.external_flow, row.dividend_receivable, row.dividends, row.trading_costs)
        if not all(map(_finite, flow_components)):
            reasons.append(ValuationStatus.UNKNOWN)
        reasons.extend(row.valuation_reasons)
        values, liquidation, basis = [], [], []
        for mark in row.positions:
            if not _finite(mark.quantity) or mark.quantity <= 0 or not _finite(mark.price) or mark.price <= 0:
                reasons.append(ValuationStatus.PRICE_MISSING)
                continue
            if mark.evidence != ValuationStatus.MEASURED:
                reasons.append(mark.evidence)
            value = mark.price * mark.quantity
            values.append(value)
            if _finite(mark.sell_bps) and 0 <= mark.sell_bps < 10_000:
                liquidation.append(value * (1 - mark.sell_bps / 10_000))
            if _finite(mark.cost_basis):
                basis.append(mark.cost_basis)
        priced = len(values) == len(row.positions) and _finite(row.cash)
        positions_value = math.fsum(values) if priced else None
        indicative = (
            row.cash + positions_value + row.dividend_receivable if priced and _finite(row.dividend_receivable) else None
        )
        nav = indicative if not reasons else None
        liquidated_nav = (row.cash + math.fsum(liquidation) + row.dividend_receivable
                          if nav is not None and len(liquidation) == len(values) else None)
        one_day = ((nav - row.external_flow) / previous - 1) if nav is not None and previous is not None and previous > 0 else None
        fx = 1.0 if currency == base_currency else row.fx_to_base
        base_nav = nav * fx if nav is not None and _finite(fx) and fx > 0 else None
        base_flow = row.external_flow if currency == base_currency else (0 if row.external_flow == 0 else row.flow_in_base)
        base_return = ((base_nav - base_flow) / prior_base_nav - 1
                       if base_nav is not None and _finite(base_flow) and prior_base_nav is not None and prior_base_nav > 0
                       else None)
        fx_effect = previous * (fx - previous_fx) if (
            previous is not None and _finite(fx) and fx > 0 and _finite(previous_fx) and previous_fx > 0
        ) else None
        full_path &= one_day is not None
        full_fx_path &= base_return is not None
        if full_path:
            flow_adjusted_nav *= 1 + one_day
            peak = max(peak, flow_adjusted_nav)
            drawdown = min(drawdown, flow_adjusted_nav / peak - 1)
        rows.append({
            "lane": lane, "session_date": day.isoformat(), "currency": currency, "base_currency": base_currency,
            "cash": row.cash, "positions_value": positions_value, "dividends": row.dividends,
            "dividend_receivable": row.dividend_receivable,
            "cash_interest": row.cash_interest, "trading_costs": row.trading_costs, "external_flow": row.external_flow,
            "fx_to_base": fx, "fx_effect": fx_effect, "nav": nav, "indicative_nav": indicative,
            "nav_after_hypothetical_sale": liquidated_nav, "realized_pnl": row.realized_pnl,
            "unrealized_pnl": positions_value - math.fsum(basis) if priced and len(basis) == len(values) else None,
            "return": one_day, "base_nav": base_nav, "base_return": base_return,
            "valuation_status": reasons[0] if reasons else ValuationStatus.MEASURED,
            "valuation_reasons": list(dict.fromkeys(reasons)), "cost_status": cost_status, "return_basis": return_basis,
        })
        previous, previous_fx, prior_base_nav = nav, fx, base_nav
    return {
        "lane": lane, "rows": rows, "requested_sessions": len(days),
        "initial_capital": initial_capital, "currency": currency, "base_currency": base_currency,
        "net_return": math.prod(1 + row["return"] for row in rows) - 1 if full_path else None,
        "base_net_return": math.prod(1 + row["base_return"] for row in rows) - 1 if full_fx_path else None,
        "base_status": ValuationStatus.MEASURED if full_fx_path else ValuationStatus.NOT_AVAILABLE,
        "max_drawdown": drawdown if full_path else None, "drawdown_status": ValuationStatus.MEASURED if full_path else ValuationStatus.UNKNOWN,
        "observed_return_sessions": sum(row["return"] is not None for row in rows),
        "cost_status": cost_status, "return_basis": return_basis,
        "return_definition": "fraction of prior verified close NAV, external flow deducted at end-of-day; "
                             "returns adjacent to unavailable marks are withheld",
    }


def cash_observations(sessions: Iterable[date], initial_capital: float, daily_rates: Mapping[date, float] | None):
    """Explicit zero-interest assumption or compounded, complete observed daily rates."""
    cash, rows = initial_capital, {}
    for day in sessions:
        rate = 0.0 if daily_rates is None else daily_rates.get(day)
        interest = cash * rate if cash is not None and _finite(rate) and rate > -1 else None
        cash = cash + interest if interest is not None else None
        rows[day] = NavObservation(day, cash, cash_interest=interest)
    status = ValuationStatus.CASH_ZERO_ASSUMPTION if daily_rates is None else (
        ValuationStatus.MEASURED if cash is not None else ValuationStatus.NOT_AVAILABLE)
    return rows, status


def etf_account_scenario(*, capital, entry_open, exit_close, buy_bps, sell_bps):
    """Unadjusted, endpoint price-only cash account with whole shares and endpoint sale costs."""
    if (any(not _finite(v) or v <= 0 for v in (capital, entry_open, exit_close))
            or any(not _finite(v) or not 0 <= v < 10_000 for v in (buy_bps, sell_bps))):
        raise ValueError("invalid ETF price or cost")
    unit = entry_open * (1 + buy_bps / 10_000)
    shares = math.floor(capital / unit)
    cash = capital - shares * unit
    sale = shares * exit_close * (1 - sell_bps / 10_000)
    return {"shares": shares, "residual_cash": cash, "gross_price_return": exit_close / entry_open - 1,
            "net_return": (cash + sale) / capital - 1, "return_basis": ValuationStatus.PRICE_RETURN_ONLY}


@dataclass(frozen=True)
class ETFDistribution:
    ex_session: date
    cash_available_session: date
    amount_per_share: float
    receipt_sha256: str

    def __post_init__(self):
        if (self.ex_session > self.cash_available_session or not _finite(self.amount_per_share)
                or self.amount_per_share < 0 or len(self.receipt_sha256) != 64
                or any(char not in "0123456789abcdef" for char in self.receipt_sha256)):
            raise ValueError("invalid ETF distribution receipt")


def etf_observations(
    sessions: Iterable[date], closes: Mapping[date, float], *, instrument: Instrument, capital: float,
    entry_open: float, buy_bps: float, sell_bps: float, price_basis: str,
    distributions: Iterable[ETFDistribution] | None, split_ratios: Mapping[date, float] | None,
) -> tuple[dict[date, NavObservation], ValuationStatus]:
    """Accrue entitlement at the ex-session and reinvest only spendable cash.

    An empty action collection certifies a complete no-action series. A raw
    same-day split is applied before entitlement, using the post-split amount per share.
    A flow arriving after the last session remains a receivable in the endpoint NAV.
    """
    if price_basis not in {"total_return_adjusted", "unadjusted"}:
        raise ValueError("unknown ETF price basis")
    adjusted = price_basis == "total_return_adjusted"
    payments = tuple(distributions or ())
    if adjusted and (payments or split_ratios):
        raise ValueError("adjusted prices already incorporate corporate actions")
    days = tuple(sessions)
    if tuple(sorted(set(days))) != days:
        raise ValueError("ordered unique sessions required")
    if days:
        for payment in payments:
            for day in (payment.ex_session, payment.cash_available_session):
                if days[0] <= day <= days[-1] and day not in days:
                    raise ValueError("distribution receipt must name a regular session")
    payments_by_ex_session = {}
    conflicts = set()
    for payment in payments:
        # Each call handles one instrument. An ex-session identifies its payout in this contract.
        previous = payments_by_ex_session.setdefault(payment.ex_session, payment)
        if previous != payment:
            conflicts.add(payment.ex_session)
    opening = etf_account_scenario(capital=capital, entry_open=entry_open, exit_close=entry_open,
                                   buy_bps=buy_bps, sell_bps=sell_bps)
    qty, cash = opening["shares"], opening["residual_cash"]
    cost = qty * entry_open * buy_bps / 10_000
    entitlements: dict[date, list[float]] = {}
    result, unresolved, distribution_unverified = {}, False, False
    for index, day in enumerate(days):
        close = closes.get(day)
        mark_status = ValuationStatus.MEASURED
        trade_cost = cost if index == 0 else 0.0
        split = (split_ratios or {}).get(day, 1.0)
        if not _finite(split) or split <= 0:
            unresolved = True
        elif split != 1 and index > 0:
            split_shares = qty * split
            if split_shares != math.floor(split_shares):
                unresolved = True
            else:
                qty = int(split_shares)
        if not adjusted and split_ratios is None:
            mark_status = ValuationStatus.CORPORATE_ACTION_UNVERIFIED
        distribution_unverified |= day in conflicts
        payment = payments_by_ex_session.get(day)
        if index > 0 and payment is not None and not unresolved and not distribution_unverified:
            entitlements.setdefault(payment.cash_available_session, []).append(qty * payment.amount_per_share)
        dividend = math.fsum(entitlements.pop(day, ()))
        cash += dividend
        if dividend > 0:
            if not _finite(close) or close <= 0:
                unresolved = True
            else:
                new_qty = math.floor(cash / (close * (1 + buy_bps / 10_000)))
                reinvestment_cost = new_qty * close * buy_bps / 10_000
                trade_cost += reinvestment_cost
                cash -= new_qty * close + reinvestment_cost
                qty += new_qty
        if unresolved:
            mark_status = ValuationStatus.CORPORATE_ACTION_UNVERIFIED
        if distribution_unverified:
            mark_status = ValuationStatus.UNKNOWN
        pos = (PositionMark(instrument.ticker, qty, close, sell_bps=sell_bps, evidence=mark_status),) if qty else ()
        receivable = None if distribution_unverified else math.fsum(
            value for amounts in entitlements.values() for value in amounts
        )
        result[day] = NavObservation(
            day, cash, pos, dividends=dividend if (adjusted or distributions is not None) and not distribution_unverified else None,
            trading_costs=trade_cost, opportunity_status=mark_status,
            dividend_receivable=receivable,
            valuation_reasons=("DISTRIBUTION_RECEIPT_CONFLICT",) if distribution_unverified else (),
        )
    basis = ValuationStatus.MEASURED if adjusted or distributions is not None else ValuationStatus.PRICE_RETURN_ONLY
    return result, ValuationStatus.UNKNOWN if distribution_unverified else basis
