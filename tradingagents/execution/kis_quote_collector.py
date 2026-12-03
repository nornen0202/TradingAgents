"""Always-on KIS real-time quote collector that keeps a small latest-price cache.

The scheduled overlay refresh rebuilds the whole report pipeline every minute from completed 1-minute bars, so
its prices are already 60 s old when they arrive and routinely pass the 120 s execution TTL by the time the
pipeline finishes. This process instead holds one KIS WebSocket session on the real app key, subscribes the
execution universe to tick quotes (KR ``H0STCNT0``, US ``HDFSCNT0``) and rewrites a per-market JSON cache at
most once per second. A reader judges each quote by its exchange timestamp, not by when the cache was written.

The collector only reads market data. It holds no account fields, places no orders and never touches the
order lanes; the approval key it requests is a quote-session key.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
from typing import Any, AsyncContextManager, AsyncIterator, Awaitable, Callable, Iterable, Protocol, Sequence
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json

CACHE_SCHEMA = "tradingagents.quote-cache/v1"
REAL_WS_URL = "ws://ops.koreainvestment.com:21000"
QUOTE_TR = {"KR": "H0STCNT0", "US": "HDFSCNT0"}
_QUOTE_WIDTH = {"KR": 46, "US": 26}  # KIS open-trading-api ws_domestic+overseas_stock.py column counts
WS_CAPACITY = 41  # registrations per KIS WebSocket session
US_EXCHANGES = ("NAS", "NYS", "AMS")
DEFAULT_MAX_AGE_SECONDS = 120
_SEOUL = ZoneInfo("Asia/Seoul")


@dataclass(frozen=True)
class Subscription:
    market: str
    ticker: str
    feed_key: str


@dataclass(frozen=True)
class Quote:
    market: str
    ticker: str
    price: Decimal
    source_at: datetime  # exchange time of the trade the tick reports
    received_at: datetime
    cumulative_volume: int | None = None


def parse_watchlist(raw: Any, *, us_prefix: str = "D") -> tuple[Subscription, ...]:
    """``{"KR": ["005930"], "US": ["NAS:AAPL"]}`` to unique subscriptions, at most one session's capacity.

    ``us_prefix`` is KIS's feed-key lead character for overseas ticks ("D" for the standard feed).
    """
    if not isinstance(raw, dict) or not set(raw) <= set(QUOTE_TR):
        raise ValueError("watchlist must be an object with KR and/or US lists")
    if us_prefix not in ("D", "R"):
        raise ValueError("us_prefix must be D or R")
    subscriptions: dict[tuple[str, str], Subscription] = {}
    for entry in raw.get("KR", ()):
        if not isinstance(entry, str) or not re.fullmatch(r"[0-9A-Z]{6}", entry):
            raise ValueError(f"KR watchlist entries are 6-character codes: {entry!r}")
        subscriptions[QUOTE_TR["KR"], entry] = Subscription("KR", entry, entry)
    for entry in raw.get("US", ()):
        match = re.fullmatch(r"(NAS|NYS|AMS):([A-Z][A-Z0-9./-]{0,14})", entry) if isinstance(entry, str) else None
        if match is None:
            raise ValueError(f"US watchlist entries look like NAS:AAPL: {entry!r}")
        key = f"{us_prefix}{match[1]}{match[2]}"
        subscriptions[QUOTE_TR["US"], key] = Subscription("US", match[2], key)
    if not subscriptions:
        raise ValueError("watchlist is empty")
    if len(subscriptions) > WS_CAPACITY:
        raise ValueError(f"watchlist has {len(subscriptions)} symbols; one KIS session holds {WS_CAPACITY}")
    return tuple(subscriptions.values())


def load_watchlist(path: Path, *, us_prefix: str = "D") -> tuple[Subscription, ...]:
    return parse_watchlist(json.loads(Path(path).read_text(encoding="utf-8-sig")), us_prefix=us_prefix)


def parse_quote_frame(raw: str, subscriptions: Iterable[Subscription], received_at: datetime) -> list[Quote]:
    """Decode one ``0|TR|count|a^b^...`` tick frame; rows for unsubscribed keys are ignored."""
    encoding, tr_id, count_text, payload = raw.split("|", 3)
    market = next((m for m, tr in QUOTE_TR.items() if tr == tr_id), None)
    if encoding != "0" or market is None or not re.fullmatch(r"[0-9]{1,3}", count_text):
        raise ValueError("unexpected KIS quote frame")
    width, count = _QUOTE_WIDTH[market], int(count_text)
    parts = payload.split("^")
    if count < 1 or len(parts) != count * width:
        raise ValueError("unexpected KIS quote width")
    wanted = {sub.feed_key: sub for sub in subscriptions if sub.market == market}
    quotes = []
    for offset in range(0, len(parts), width):
        row = parts[offset:offset + width]
        sub = wanted.get(row[0])
        if sub is None:
            continue
        if market == "KR":
            day, clock, price, volume = row[33], row[1], row[2], row[13]
        else:  # Korean-time date and clock (KYMD, KHMS) of the US trade
            day, clock, price, volume = row[6], row[7], row[11], row[20]
            if row[1] != sub.ticker:
                continue
        if not re.fullmatch(r"[0-9]{8}", day) or not re.fullmatch(r"[0-9]{6}", clock):
            continue
        try:
            at = datetime.strptime(day + clock, "%Y%m%d%H%M%S").replace(tzinfo=_SEOUL).astimezone(timezone.utc)
            value = Decimal(price)
        except (ValueError, InvalidOperation):
            continue
        if not value.is_finite() or value <= 0:
            continue
        cumulative = int(volume) if re.fullmatch(r"[0-9]{1,20}", volume) else None
        quotes.append(Quote(market, sub.ticker, value, at, received_at, cumulative))
    return quotes


def _cache_path(cache_dir: Path, market: str) -> Path:
    return Path(cache_dir) / f"quotes-{market.lower()}.json"


class QuoteCache:
    """Latest quote per symbol, rewritten atomically at most every ``min_write_interval`` seconds."""

    def __init__(self, cache_dir: Path, *, min_write_interval: float = 1.0,
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self.cache_dir = Path(cache_dir)
        self._interval = timedelta(seconds=min_write_interval)
        self._clock = clock
        self._latest: dict[str, dict[str, Quote]] = {"KR": {}, "US": {}}
        self._written: dict[str, datetime] = {}
        self._dirty: set[str] = set()

    def update(self, quote: Quote) -> None:
        previous = self._latest[quote.market].get(quote.ticker)
        if previous is not None and (quote.source_at, quote.cumulative_volume or 0) < (
                previous.source_at, previous.cumulative_volume or 0):
            return  # an out-of-order tick never replaces a newer one
        self._latest[quote.market][quote.ticker] = quote
        self._dirty.add(quote.market)
        now = self._clock()
        last = self._written.get(quote.market)
        if last is None or now - last >= self._interval:
            self.flush(quote.market)

    def flush(self, market: str | None = None) -> None:
        for name in ([market] if market else sorted(self._dirty)):
            if name not in self._dirty:
                continue
            now = self._clock()
            atomic_write_json(_cache_path(self.cache_dir, name), {
                "schema": CACHE_SCHEMA, "market": name, "written_at": now.isoformat(), "source": "kis.websocket",
                "quotes": {
                    ticker: {"price": str(q.price), "source_at": q.source_at.isoformat(),
                             "received_at": q.received_at.isoformat(), "cumulative_volume": q.cumulative_volume}
                    for ticker, q in sorted(self._latest[name].items())
                },
            })
            self._written[name] = now
            self._dirty.discard(name)


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.utcoffset() is not None else None


def read_quote_cache(
    cache_dir: Path, market: str, *, now: datetime, max_age_seconds: int = DEFAULT_MAX_AGE_SECONDS,
    tickers: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Judge each cached quote by ``now - source_at``; a missing, unreadable or future quote is not fresh."""
    path = _cache_path(cache_dir, market)
    summary: dict[str, Any] = {"path": str(path), "max_age_seconds": max_age_seconds, "quotes": {}}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {**summary, "status": "NOT_AVAILABLE"}
    except (OSError, ValueError):
        return {**summary, "status": "UNREADABLE"}
    if not isinstance(payload, dict) or payload.get("schema") != CACHE_SCHEMA or payload.get("market") != market:
        return {**summary, "status": "UNREADABLE"}
    raw_quotes = payload.get("quotes") if isinstance(payload.get("quotes"), dict) else {}
    wanted = list(tickers) if tickers is not None else sorted(raw_quotes)
    ages = []
    for ticker in wanted:
        row = raw_quotes.get(ticker) if isinstance(raw_quotes.get(ticker), dict) else None
        source_at = _instant(row.get("source_at")) if row else None
        if source_at is None or source_at > now + timedelta(seconds=5):
            summary["quotes"][ticker] = {"fresh": False, "age_seconds": None}
            continue
        age = (now - source_at).total_seconds()
        ages.append(age)
        summary["quotes"][ticker] = {"price": row.get("price"), "source_at": source_at.isoformat(),
                                     "age_seconds": round(age, 1), "fresh": age < max_age_seconds}
    fresh = sum(item["fresh"] for item in summary["quotes"].values())
    summary.update(
        written_at=payload.get("written_at"), total=len(wanted), fresh=fresh,
        oldest_age_seconds=round(max(ages), 1) if ages else None,
        newest_age_seconds=round(min(ages), 1) if ages else None,
        status="FRESH" if wanted and fresh == len(wanted) else ("PARTIAL" if fresh else "STALE"),
    )
    return summary


class QuoteSocket(Protocol):
    def __aiter__(self) -> AsyncIterator[str]: ...
    async def send(self, text: str): ...
    async def pong(self, payload: bytes): ...


@dataclass
class CollectorStatus:
    started_at: str
    connections: int = 0
    disconnects: int = 0
    quotes: int = 0
    rejected_subscriptions: int = 0
    last_error: str | None = None
    connected_at: str | None = None
    last_quote_at: str | None = None


async def run_collector(
    subscriptions: Sequence[Subscription], cache: QuoteCache, *,
    open_socket: Callable[[], AsyncContextManager[QuoteSocket]], approval: Callable[[], Awaitable[str]],
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    status_path: Path | None = None, idle_seconds: int = 60, max_backoff: float = 60.0,
    stop: asyncio.Event | None = None, max_connections: int | None = None,
) -> CollectorStatus:
    """Hold the quote session open, reconnecting with capped backoff until ``stop`` is set."""
    status = CollectorStatus(started_at=clock().isoformat())

    def save() -> None:
        if status_path is not None:
            atomic_write_json(status_path, {**status.__dict__, "subscriptions": len(subscriptions),
                                            "updated_at": clock().isoformat()})

    failures = 0
    while not (stop and stop.is_set()) and (max_connections is None or status.connections < max_connections):
        if failures:
            await sleep(min(max_backoff, 2 ** (failures - 1)))
        healthy = False
        try:
            token = await approval()
            if not isinstance(token, str) or not token.strip():
                raise ValueError("missing approval key")
            async with open_socket() as socket:
                status.connections += 1
                status.connected_at = clock().isoformat()
                save()
                for sub in subscriptions:
                    await socket.send(json.dumps({
                        "header": {"approval_key": token, "custtype": "P", "tr_type": "1", "content-type": "utf-8"},
                        "body": {"input": {"tr_id": QUOTE_TR[sub.market], "tr_key": sub.feed_key}},
                    }))
                messages = aiter(socket)
                while not (stop and stop.is_set()):
                    try:
                        raw = await asyncio.wait_for(anext(messages), timeout=idle_seconds)
                    except StopAsyncIteration:
                        break
                    if raw.startswith("{"):
                        control = json.loads(raw)
                        if control.get("header", {}).get("tr_id") == "PINGPONG":
                            await socket.pong(raw.encode())
                        elif (control.get("body") or {}).get("rt_cd") not in (None, "0"):
                            status.rejected_subscriptions += 1
                            save()
                        continue
                    for quote in parse_quote_frame(raw, subscriptions, clock()):
                        cache.update(quote)
                        status.quotes += 1
                        status.last_quote_at = quote.source_at.isoformat()
                        healthy = True
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # keep the service alive; record the kind, never the payload
            status.last_error = type(exc).__name__
        cache.flush()
        status.disconnects += 1
        failures = 0 if healthy else failures + 1
        save()
    return status


def request_real_approval_key(app_key: str, app_secret: str, *, session: Any = None, timeout: float = 10) -> str:
    """Issue a WebSocket approval key for the real quote session (``/oauth2/Approval``)."""
    import requests
    from tradingagents.portfolio.kis import REAL_BASE_URL

    http = session or requests.Session()
    try:
        response = http.post(f"{REAL_BASE_URL}/oauth2/Approval", json={
            "grant_type": "client_credentials", "appkey": app_key, "secretkey": app_secret,
        }, timeout=timeout, allow_redirects=False)
        body = response.json() if response.status_code == 200 else {}
        key = body.get("approval_key") if isinstance(body, dict) else None
        if not isinstance(key, str) or not key.strip():
            raise RuntimeError(f"KIS WebSocket approval failed: status={response.status_code}")
        return key.strip()
    finally:
        if session is None:
            http.close()


def open_real_websocket(*, open_timeout: float = 10.0):
    import websockets

    return websockets.connect(REAL_WS_URL, open_timeout=open_timeout, ping_interval=None, max_size=262_144)


def _run(args: argparse.Namespace) -> int:
    from tradingagents.dataflows.api_keys import get_api_key

    subscriptions = load_watchlist(args.watchlist, us_prefix=args.us_prefix)
    app_key, app_secret = get_api_key("KIS_APP_KEY"), get_api_key("KIS_APP_SECRET")
    if not app_key or not app_secret:
        raise SystemExit("KIS_APP_KEY/KIS_APP_SECRET are required for the real quote session")
    cache = QuoteCache(args.cache_dir)

    async def approval() -> str:
        return await asyncio.to_thread(request_real_approval_key, app_key, app_secret)

    status = asyncio.run(run_collector(
        subscriptions, cache, open_socket=open_real_websocket, approval=approval,
        status_path=Path(args.cache_dir) / "collector-status.json",
    ))
    print(json.dumps(status.__dict__, ensure_ascii=False))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="hold the quote session and keep the cache current")
    run.add_argument("--watchlist", type=Path, required=True, help='JSON: {"KR": ["005930"], "US": ["NAS:AAPL"]}')
    run.add_argument("--cache-dir", type=Path, required=True)
    run.add_argument("--us-prefix", choices=("D", "R"), default="D")
    show = sub.add_parser("status", help="print cached quote ages for a market")
    show.add_argument("--cache-dir", type=Path, required=True)
    show.add_argument("--market", choices=tuple(QUOTE_TR), required=True)
    show.add_argument("--max-age-seconds", type=int, default=DEFAULT_MAX_AGE_SECONDS)
    args = parser.parse_args(argv)
    if args.command == "status":
        summary = read_quote_cache(args.cache_dir, args.market, now=datetime.now(timezone.utc),
                                   max_age_seconds=args.max_age_seconds)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    try:
        return _run(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
