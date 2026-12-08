"""Point-in-time prices and evidence for the research-only shadow replay."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from typing import Any, Callable, Iterable, Mapping

from tradingagents.charting.bars import finite, instant
from tradingagents.dataflows.minute_store import MinuteBar

MinuteBarsLoader = Callable[[str, str, date], Iterable[MinuteBar]]
ONE_MINUTE = timedelta(minutes=1)
CHECK_INTERVAL = 5 * ONE_MINUTE
MINUTE = "MINUTE"
DAILY_FALLBACK = "DAILY_FALLBACK"
MIN_COVERAGE = 0.80


def _regular_prices(rows: Iterable[MinuteBar], opened: datetime, closed: datetime) -> dict[datetime, MinuteBar]:
    """C2 retains the KIS exchange-local candle label. Treat it as the start.

    A candle labeled t is complete at t+1m. C2 also stores closing-clock
    records, but a candle starting at the close has no regular-session minute.
    """
    bars: dict[datetime, MinuteBar] = {}
    conflicts: set[datetime] = set()
    for row in rows:
        stamp, fetched = instant(row.timestamp), instant(row.fetched_at)
        if (stamp is None or fetched is None or stamp.second or stamp.microsecond
                or not opened <= stamp or stamp + ONE_MINUTE > min(closed, fetched)):
            continue
        stamp = stamp.astimezone(timezone.utc)
        prices = tuple(finite(value) for value in (row.open, row.high, row.low, row.close))
        if None in prices or stamp in conflicts:
            continue
        o, h, l, c = prices
        if not 0 < l <= min(o, c) <= max(o, c) <= h:
            continue
        bar = replace(row, timestamp=stamp, open=o, high=h, low=l, close=c)
        existing = bars.get(stamp)
        if existing is not None and prices != (existing.open, existing.high, existing.low, existing.close):
            conflicts.add(stamp)
            del bars[stamp]
        else:
            bars[stamp] = bar
    return dict(sorted(bars.items()))


@dataclass
class _Excursion:
    high: float
    low: float
    observed_minutes: int = 0
    expected_minutes: int = 0
    daily_fallback: bool = False


class MinuteReplay:
    """Keep the current session's prices and accumulate evidence while replay advances."""

    def __init__(self, market: str, loader: MinuteBarsLoader) -> None:
        self.market = market
        self.loader = loader
        self.inputs: dict[str, dict[str, str]] = {}
        self._coverage: Counter[str] = Counter()
        self.skipped_late_daily_fallback_entries = 0
        self._fills: dict[tuple[str, str, datetime], dict[str, Any]] = {}
        self._excursions: dict[tuple[str, str], _Excursion] = {}

    def start_session(self, day: date, opened: datetime, closed: datetime) -> None:
        self.day, self.opened, self.closed = day, opened, closed
        self._series: dict[str, dict[datetime, MinuteBar]] = {}
        self.checks: set[datetime] = set()
        at = opened + CHECK_INTERVAL
        while at + ONE_MINUTE < closed:
            self.checks.add(at)
            at += CHECK_INTERVAL

    def _bars(self, ticker: str) -> dict[datetime, MinuteBar]:
        ticker = ticker.upper()
        if ticker not in self._series:
            self._series[ticker] = _regular_prices(
                self.loader(self.market, ticker, self.day) or (), self.opened, self.closed)
        return self._series[ticker]

    def uses_minute(self, ticker: str) -> bool:
        return bool(self._bars(ticker))

    def observation(self, ticker: str, at: datetime) -> float | None:
        if at not in self.checks:
            return None
        completed = self._bars(ticker).get(at - ONE_MINUTE)
        return completed.close if completed else None

    def daily_entry_observation(self, opening: float, at: datetime, *, require_fresh: bool) -> float | None:
        if at == self.opened + ONE_MINUTE:
            return opening
        if at == self.closed - ONE_MINUTE and not require_fresh:
            # Reference for counting otherwise eligible plans only. fill() rejects
            # buys here because this known opening price is no longer executable.
            return opening
        return None

    def fill(self, ticker: str, side: str, observed: float, at: datetime) -> tuple[float, datetime] | None:
        bars = self._bars(ticker)
        if bars:
            filled_at = at + ONE_MINUTE
            next_bar = bars.get(filled_at) if at in self.checks else None
            if next_bar is None:
                self._coverage["signals_without_next_open"] += 1
                return None
            raw_price, evidence = next_bar.open, MINUTE
        else:
            if side == "BUY" and at == self.closed - ONE_MINUTE:
                self.skipped_late_daily_fallback_entries += 1
                return None
            raw_price, filled_at, evidence = observed, at, DAILY_FALLBACK
        self._fills[ticker, side, filled_at] = {
            "checked_at": at.isoformat(), "observed_price": observed,
            "raw_fill_price": raw_price, "price_evidence": evidence,
        }
        return raw_price, filled_at

    def close_mark(self, ticker: str, *, require_session_close: bool = False) -> float | None:
        bars = self._bars(ticker)
        if require_session_close:
            bar = bars.get(self.closed - ONE_MINUTE)
            return bar.close if bar else None
        return bars[next(reversed(bars))].close if bars else None

    def observe_holding(
        self, ticker: str, buy_price: float, opened_at: str, sell_price: float | None = None,
        closed_at: str | None = None,
    ) -> None:
        start = max(self.opened, datetime.fromisoformat(opened_at))
        end = datetime.fromisoformat(closed_at) if closed_at else self.closed
        excursion = self._excursions.setdefault((ticker, opened_at), _Excursion(buy_price, buy_price))
        bars = self._bars(ticker)
        excursion.expected_minutes += (end - start) // ONE_MINUTE
        excursion.daily_fallback |= not bars
        for at, bar in bars.items():
            if start <= at and at + ONE_MINUTE <= end:
                excursion.observed_minutes += 1
                excursion.high = max(excursion.high, bar.high)
                excursion.low = min(excursion.low, bar.low)
        if sell_price is not None:
            excursion.high = max(excursion.high, sell_price)
            excursion.low = min(excursion.low, sell_price)

    def finish_session(self) -> None:
        self._coverage["ticker_sessions"] += len(self._series)
        digests = {}
        for ticker, bars in sorted(self._series.items()):
            seen = {at for at in self.checks if at - ONE_MINUTE in bars}
            executable = {at for at in self.checks if at + ONE_MINUTE in bars}
            self._coverage.update({
                "expected_checks": len(self.checks),
                "checks_with_completed_bar": len(seen),
                "checks_with_next_open": len(executable),
                "covered_checks": len(seen & executable),
                "daily_fallback_ticker_sessions": int(not bars),
            })
            rows = [[at.isoformat(), bar.open, bar.high, bar.low, bar.close] for at, bar in bars.items()]
            digests[ticker] = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode("utf-8")).hexdigest()
        self.inputs[self.day.isoformat()] = digests

    def coverage(self) -> dict[str, Any]:
        keys = (
            "ticker_sessions", "daily_fallback_ticker_sessions", "expected_checks",
            "checks_with_completed_bar", "checks_with_next_open", "covered_checks", "signals_without_next_open",
        )
        counts = {key: self._coverage[key] for key in keys}
        expected = counts["expected_checks"]
        return {**counts, "ratio": counts["covered_checks"] / expected if expected else None}

    def annotate(self, row: dict[str, Any]) -> None:
        ticker, opened = row["ticker"], row["opened_at"]
        excursion = self._excursions[ticker, opened]
        buy = row["buy_price"]
        has_excursions = not excursion.daily_fallback and excursion.observed_minutes > 0
        start = datetime.fromisoformat(opened)
        row.update(
            price_evidence=DAILY_FALLBACK if excursion.daily_fallback else MINUTE,
            entry_execution=self._fills[ticker, "BUY", start],
            max_favorable_pct=round((excursion.high / buy - 1) * 100, 4) if has_excursions else None,
            max_adverse_pct=round((excursion.low / buy - 1) * 100, 4) if has_excursions else None,
            holding_minute_coverage={"observed_minutes": excursion.observed_minutes,
                                     "expected_minutes": excursion.expected_minutes},
        )
        if closed := row.get("closed_at"):
            end = datetime.fromisoformat(closed)
            row.update(holding_minutes=round((end - start) / ONE_MINUTE, 3),
                       exit_execution=self._fills[ticker, "SELL", end])


def _reason_category(reason: str) -> str:
    if "손실 시간청산" in reason:
        return "손실 시간청산"
    if reason.startswith("주도주 고점 대비"):
        return "주도주 트레일링 청산"
    return reason.split(" (", 1)[0]


def summarize_exits(trades: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for trade in trades:
        groups.setdefault(_reason_category(trade["exit_reason"]), []).append(trade)
    return [
        {"exit_reason": reason, "closed_trades": len(rows),
         "net_pnl": round(sum(t["net_pnl"] for t in rows), 4),
         "fee_and_tax": round(sum(t["fee_and_tax"] for t in rows), 4),
         "average_holding_minutes": round(sum(t["holding_minutes"] for t in rows) / len(rows), 3)}
        for reason, rows in sorted(groups.items())
    ]
