import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json

import pytest

from tradingagents.execution.kis_quote_collector import (
    Quote, QuoteCache, WS_CAPACITY, parse_quote_frame, parse_watchlist, read_quote_cache,
    run_collector,
)

NOW = datetime(2026, 12, 3, 1, 0, 30, tzinfo=timezone.utc)  # 10:00:30 KST


def kr_row(code="005930", clock="100025", price="70100", volume="123456", day="20261203"):
    row = [""] * 46
    row[0], row[1], row[2], row[13], row[33] = code, clock, price, volume, day
    return row


def us_row(key="DNASAAPL", symbol="AAPL", day="20261203", clock="235959", price="251.25", volume="9000"):
    row = [""] * 26
    row[0], row[1], row[6], row[7], row[11], row[20] = key, symbol, day, clock, price, volume
    return row


def frame(tr, *rows):
    return f"0|{tr}|{len(rows):03d}|" + "^".join(field for row in rows for field in row)


SUBS = parse_watchlist({"KR": ["005930", "000660"], "US": ["NAS:AAPL"]})


def test_watchlist_builds_feed_keys_and_dedupes():
    subs = parse_watchlist({"KR": ["005930", "005930"], "US": ["NAS:AAPL", "NYS:BRK.B"]})
    assert [(s.market, s.ticker, s.feed_key) for s in subs] == [
        ("KR", "005930", "005930"), ("US", "AAPL", "DNASAAPL"), ("US", "BRK.B", "DNYSBRK.B")]
    assert parse_watchlist({"US": ["NAS:AAPL"]}, us_prefix="R")[0].feed_key == "RNASAAPL"


@pytest.mark.parametrize("raw", [
    {"KR": ["5930"]}, {"US": ["AAPL"]}, {"JP": ["7203"]}, {}, [],
    {"KR": [f"{i:06d}" for i in range(WS_CAPACITY + 1)]},
])
def test_watchlist_rejects_bad_entries_and_over_capacity(raw):
    with pytest.raises(ValueError):
        parse_watchlist(raw)


def test_kr_and_us_frames_decode_exchange_time_in_utc():
    kr = parse_quote_frame(frame("H0STCNT0", kr_row(), kr_row("999999")), SUBS, NOW)
    assert kr == [Quote("KR", "005930", Decimal("70100"), datetime(2026, 12, 3, 1, 0, 25, tzinfo=timezone.utc),
                        NOW, 123456)]
    us = parse_quote_frame(frame("HDFSCNT0", us_row()), SUBS, NOW)
    assert us[0].ticker == "AAPL" and us[0].source_at == datetime(2026, 12, 3, 14, 59, 59, tzinfo=timezone.utc)


@pytest.mark.parametrize("raw", [
    "0|H0STCNT0|002|" + "^".join(kr_row()),  # count does not match width
    "1|H0STCNT0|001|" + "^".join(kr_row()),  # encrypted notice is not a quote
    "0|H0STASP0|001|" + "^".join(kr_row()),
])
def test_malformed_frames_raise(raw):
    with pytest.raises(ValueError):
        parse_quote_frame(raw, SUBS, NOW)


def test_rows_with_bad_price_or_clock_are_skipped():
    rows = [kr_row(price="0"), kr_row(clock="99"), kr_row(price="x")]
    assert parse_quote_frame(frame("H0STCNT0", *rows), SUBS, NOW) == []


def _quote(seconds_old, ticker="005930", volume=1):
    return Quote("KR", ticker, Decimal("100"), NOW - timedelta(seconds=seconds_old), NOW, volume)


def test_cache_throttles_writes_and_ignores_out_of_order_ticks(tmp_path):
    clock = [NOW]
    cache = QuoteCache(tmp_path, clock=lambda: clock[0])
    cache.update(_quote(5, volume=10))
    cache.update(_quote(1, volume=20))  # within a second: held in memory
    path = tmp_path / "quotes-kr.json"
    assert json.loads(path.read_text())["quotes"]["005930"]["cumulative_volume"] == 10
    cache.update(_quote(9, volume=5))  # older tick never replaces a newer one
    clock[0] = NOW + timedelta(seconds=1)
    cache.flush()
    assert json.loads(path.read_text())["quotes"]["005930"]["cumulative_volume"] == 20


def test_reader_judges_each_quote_by_exchange_time(tmp_path):
    cache = QuoteCache(tmp_path, clock=lambda: NOW)
    cache.update(_quote(10, "005930"))
    cache.update(_quote(130, "000660"))
    cache.flush()

    summary = read_quote_cache(tmp_path, "KR", now=NOW, tickers=["005930", "000660", "035420"])
    assert summary["status"] == "PARTIAL"
    assert (summary["fresh"], summary["total"]) == (1, 3)
    assert summary["oldest_age_seconds"] == 130.0 and summary["newest_age_seconds"] == 10.0
    assert summary["quotes"]["035420"] == {"fresh": False, "age_seconds": None}
    assert read_quote_cache(tmp_path, "KR", now=NOW, tickers=["005930"])["status"] == "FRESH"
    assert read_quote_cache(tmp_path, "US", now=NOW)["status"] == "NOT_AVAILABLE"


def test_reader_rejects_quotes_from_the_future_and_foreign_files(tmp_path):
    cache = QuoteCache(tmp_path, clock=lambda: NOW)
    cache.update(_quote(-60))
    assert read_quote_cache(tmp_path, "KR", now=NOW)["status"] == "STALE"
    (tmp_path / "quotes-us.json").write_text(json.dumps({"schema": "other", "market": "US"}))
    assert read_quote_cache(tmp_path, "US", now=NOW)["status"] == "UNREADABLE"


class FakeSocket:
    def __init__(self, messages, fail=False):
        self.messages, self.fail = list(messages), fail
        self.sent, self.pongs = [], []

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self.messages:
            if self.fail:
                raise ConnectionResetError
            raise StopAsyncIteration
        return self.messages.pop(0)

    async def send(self, text):
        self.sent.append(json.loads(text))

    async def pong(self, payload):
        self.pongs.append(payload)


def test_collector_subscribes_answers_pings_counts_rejections_and_caches(tmp_path):
    ack_fail = json.dumps({"header": {"tr_id": "H0STCNT0", "tr_key": "000660"}, "body": {"rt_cd": "1"}})
    ping = json.dumps({"header": {"tr_id": "PINGPONG"}})
    sockets = [FakeSocket([ping, ack_fail, frame("H0STCNT0", kr_row())], fail=True),
               FakeSocket([frame("H0STCNT0", kr_row(clock="100029", volume="123999"))])]
    opened, sleeps = [], []

    @asynccontextmanager
    async def open_socket():
        socket = sockets[len(opened)]
        opened.append(socket)
        yield socket

    async def approval():
        return "approval-key"

    async def sleep(seconds):
        sleeps.append(seconds)

    cache = QuoteCache(tmp_path, clock=lambda: NOW)
    status = asyncio.run(run_collector(
        SUBS, cache, open_socket=open_socket, approval=approval, sleep=sleep, clock=lambda: NOW,
        status_path=tmp_path / "collector-status.json", max_connections=2,
    ))

    first = opened[0]
    assert [msg["body"]["input"] for msg in first.sent] == [
        {"tr_id": "H0STCNT0", "tr_key": "005930"}, {"tr_id": "H0STCNT0", "tr_key": "000660"},
        {"tr_id": "HDFSCNT0", "tr_key": "DNASAAPL"}]
    assert first.sent[0]["header"]["approval_key"] == "approval-key"
    assert first.pongs == [ping.encode()]
    assert (status.connections, status.disconnects, status.quotes, status.rejected_subscriptions) == (2, 2, 2, 1)
    assert status.last_error == "ConnectionResetError"
    assert sleeps == []  # a connection that delivered quotes reconnects at once
    cached = json.loads((tmp_path / "quotes-kr.json").read_text())["quotes"]["005930"]
    assert cached["cumulative_volume"] == 123999
    assert json.loads((tmp_path / "collector-status.json").read_text())["connections"] == 2


def test_collector_backs_off_when_connections_keep_failing(tmp_path):
    sleeps = []
    stop = asyncio.Event()

    @asynccontextmanager
    async def open_socket():
        raise OSError("refused")
        yield  # pragma: no cover

    async def approval():
        return "approval-key"

    async def sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 5:
            stop.set()

    # A socket that never opens is not a connection, so the stop event bounds the loop.
    status = asyncio.run(run_collector(
        SUBS, QuoteCache(tmp_path, clock=lambda: NOW), open_socket=open_socket, approval=approval,
        sleep=sleep, clock=lambda: NOW, stop=stop, max_backoff=4,
    ))
    assert sleeps == [1, 2, 4, 4, 4]
    assert status.connections == 0 and status.disconnects == 6 and status.last_error == "OSError"
