"""Runtime wiring that kept the shadow autotrader from ever trading or reporting.

* US shadow prices went through the KR-only quote provider and always failed.
* Telegram notifications were stored but no sender was ever attached.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from tradingagents.execution import prism_autotrader
from tradingagents.execution.prism_autotrader import (
    AutotraderPolicy,
    PrismAutoTrader,
    _load_us_last_price,
    run_autotrader_tick,
)
from tradingagents.notifications.telegram import TelegramBotClient, TelegramDeliveryUnknown, TelegramNotSent


US_NOW = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("America/New_York"))


class FakeOverseasClient:
    """HHDFS76950200 one-minute bars (exchange-local xymd/xhms) as the venue lists them."""

    def __init__(self, listings, *, bar_time="095900", bar_date="20261201"):
        self.listings, self.bar_time, self.bar_date = listings, bar_time, bar_date
        self.calls = []

    def overseas_time_itemchartprice(self, symbol, *, exchange, nmin, include_previous):
        self.calls.append((symbol, exchange))
        if (symbol, exchange) not in self.listings:
            return {"rt_cd": "0", "output2": []}
        last = str(self.listings[(symbol, exchange)])
        return {"rt_cd": "0", "output2": [{"xymd": self.bar_date, "xhms": self.bar_time, "open": last, "high": last,
                                           "low": last, "last": last, "evol": "100"}]}


@pytest.fixture(autouse=True)
def _clear_exchange_cache():
    prism_autotrader._US_EXCHANGE_CACHE.clear()
    yield
    prism_autotrader._US_EXCHANGE_CACHE.clear()


def test_us_last_price_finds_the_listing_venue_and_caches_it():
    client = FakeOverseasClient({("JPM", "NYS"): 251.37})
    assert _load_us_last_price("JPM", client=client, clock=lambda: US_NOW) == pytest.approx(251.37)
    assert client.calls == [("JPM", "NAS"), ("JPM", "NYS")]
    client.calls.clear()
    assert _load_us_last_price("JPM", client=client, clock=lambda: US_NOW) == pytest.approx(251.37)
    assert client.calls == [("JPM", "NYS")]


def test_us_last_price_rejects_missing_or_invalid_quotes():
    assert _load_us_last_price("ZZZZ", client=FakeOverseasClient({}), clock=lambda: US_NOW) is None
    assert _load_us_last_price("005930", client=FakeOverseasClient({}), clock=lambda: US_NOW) is None

    class Broken:
        def overseas_time_itemchartprice(self, symbol, *, exchange, nmin, include_previous):
            raise RuntimeError("timeout")

    assert _load_us_last_price("AAPL", client=Broken(), clock=lambda: US_NOW) is None


@pytest.mark.parametrize("kwargs", [
    {"bar_time": "094500"},        # stale minute bar
    {"bar_time": "100100"},        # future bar
    {"bar_date": "20261130"},      # yesterday's bar
])
def test_us_undated_or_stale_quote_cannot_fill(kwargs):
    # The overseas current-price call has no trade clock, so a price from an old
    # session could fill a shadow entry. Only a dated, current, in-session bar counts.
    client = FakeOverseasClient({("AAPL", "NAS"): 190.5}, **kwargs)
    assert _load_us_last_price("AAPL", client=client, clock=lambda: US_NOW) is None


def test_us_last_price_outside_the_regular_session_is_refused():
    after_close = datetime(2026, 12, 1, 17, 0, tzinfo=ZoneInfo("America/New_York"))
    client = FakeOverseasClient({("AAPL", "NAS"): 190.5}, bar_time="165900")
    assert _load_us_last_price("AAPL", client=client, clock=lambda: after_close) is None


def test_default_quote_loader_routes_us_to_overseas_price(monkeypatch):
    seen = []
    monkeypatch.setattr(prism_autotrader, "_load_us_last_price", lambda ticker: seen.append(ticker) or 99.5)
    now = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("America/New_York"))
    assert prism_autotrader._default_quote_loader("US", "MSFT", now) == 99.5
    assert seen == ["MSFT"]


def test_default_telegram_sender_requires_both_settings(monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TRADINGAGENTS_TELEGRAM_NOTIFICATION_CHAT_ID", raising=False)
    monkeypatch.delenv("TRADINGAGENTS_TELEGRAM_ALLOW_LEGACY_ENV", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_NOTIFICATION_CHAT_ID", raising=False)
    assert prism_autotrader._default_telegram_sender() is None
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    assert prism_autotrader._default_telegram_sender() is None


def test_run_tick_attaches_sender_only_when_telegram_is_enabled(tmp_path, monkeypatch):
    captured = {}

    class Recorder:
        def __init__(self, archive, lane, *, policy, **kwargs):
            captured.update(kwargs)

        def tick_all(self):
            return {}

    sender = object()
    monkeypatch.setattr(prism_autotrader, "PrismAutoTrader", Recorder)
    monkeypatch.setattr(prism_autotrader, "_default_telegram_sender", lambda: sender)
    run_autotrader_tick(tmp_path / "archive", tmp_path / "state",
                        policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=True))
    assert captured["telegram_sender"] is sender
    captured.clear()
    run_autotrader_tick(tmp_path / "archive", tmp_path / "state",
                        policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=False))
    assert "telegram_sender" not in captured
    explicit = object()
    run_autotrader_tick(tmp_path / "archive", tmp_path / "state", telegram_sender=explicit,
                        policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=True))
    assert captured["telegram_sender"] is explicit


def test_failed_notifications_are_retried_once_delivery_works(tmp_path):
    now = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Asia/Seoul"))
    outcomes = [False]
    delivered = []

    def sender(message):
        ok = outcomes.pop(0) if outcomes else True
        if ok:
            delivered.append(message)
        return ok

    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state",
        policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=True),
        clock=lambda: now, telegram_sender=sender,
        session_resolver=lambda market, now_local: {"is_open": False, "phase": "closed"},
    )
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    trader.tick_market("KR")  # creates the ledger
    with sqlite3.connect(db) as conn:
        trader._queue_notification(conn, "KR", "TEST", "k1", "첫 메시지", now)
        assert conn.execute("SELECT sent FROM autotrader_notifications WHERE delivery_key='k1'").fetchone()[0] == 0
        trader._flush_notifications(conn, "KR", now)
        trader._flush_notifications(conn, "KR", now)
        assert conn.execute("SELECT sent FROM autotrader_notifications WHERE delivery_key='k1'").fetchone()[0] == 1
    assert delivered == ["첫 메시지"]


def test_shadow_outbox_retries_known_rejection_and_quarantines_unknown(tmp_path):
    now = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Asia/Seoul"))
    attempts = []

    class Sender(TelegramBotClient):
        receipt_metadata = {}

        def __init__(self):
            pass

        def ensure_private_chat(self):
            pass

        def send_message(self, message, *, delivery_id):
            attempts.append(delivery_id)
            if message == "unknown":
                raise TelegramDeliveryUnknown("fixture")
            if attempts.count(delivery_id) == 1:
                raise TelegramNotSent("fixture")
            return 17

    def trader():
        return PrismAutoTrader(
            tmp_path / "archive", tmp_path / "state",
            policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=True),
            clock=lambda: now, telegram_sender=Sender(),
            session_resolver=lambda **_: {"is_open": False, "phase": "closed"},
        )

    first_run = trader()
    first_run.tick_market("KR")
    with sqlite3.connect(first_run.db_path) as conn:
        first_run._queue_notification(conn, "KR", "TEST", "retry-key", "retry", now)
        first_run._queue_notification(conn, "KR", "TEST", "unknown-key", "unknown", now)
        first_run._flush_notifications(conn, "KR", now)
        assert dict(conn.execute("SELECT delivery_key, sent FROM autotrader_notifications")) == {
            "retry-key": 0, "unknown-key": -1,
        }
    restarted = trader()
    with sqlite3.connect(restarted.db_path) as conn:
        restarted._flush_notifications(conn, "KR", now)
        assert dict(conn.execute("SELECT delivery_key, sent FROM autotrader_notifications")) == {
            "retry-key": 1, "unknown-key": -1,
        }
    assert attempts == ["prism-autotrader:retry-key", "prism-autotrader:unknown-key", "prism-autotrader:retry-key"]


def test_latest_run_lookup_stops_at_runs_older_than_the_entry_window(tmp_path, monkeypatch):
    from pathlib import Path

    from tradingagents.atomic_io import atomic_write_json

    now = datetime(2026, 12, 1, 1, 0, tzinfo=ZoneInfo("UTC"))
    runs = tmp_path / "archive" / "runs"

    def make(year, name, finished, market="KR"):
        run = runs / year / name
        atomic_write_json(run / "run.json", {"run_id": name, "status": "success", "settings": {"market": market},
                                             "finished_at": finished})
        atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {"candidates": []})

    for day in range(1, 29):
        make("2026", f"202611{day:02d}T050000_kr_full", f"2026-11-{day:02d}T06:00:00+00:00")
    make("2025", "20251230T050000_kr_full", "2025-12-30T06:00:00+00:00")
    make("2026", "20261130T050000_kr_full", "2026-11-30T06:00:00+00:00")
    make("2026", "20261130T210000_us_full", "2026-11-30T22:00:00+00:00", market="US")

    reads = []
    original = Path.read_text

    def counting(self, *args, **kwargs):
        if self.name == "run.json":
            reads.append(self.parent.name)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", counting)
    trader = PrismAutoTrader(tmp_path / "archive", tmp_path / "state",
                             policy=AutotraderPolicy(mode="shadow", enabled=False, session_entry_ttl_hours=20))
    run_dir, manifest = trader._latest_market_run("KR", now)
    assert run_dir.name == "20261130T050000_kr_full"
    assert reads == ["20261130T210000_us_full", "20261130T050000_kr_full"]

    reads.clear()
    assert trader._latest_market_run("KR", now + timedelta(days=5)) == (None, None)
    assert reads == []  # every archived run started before the window could open


def test_support_just_under_the_entry_is_not_used_as_the_stop():
    from tradingagents.execution.prism_autotrader import _derive_stop_and_target

    candidate = {"structured_decision": {"execution_levels": {"levels": [
        {"level_type": "SUPPORT", "price": 99.7},       # 0.3% under: noise, ignored
        {"level_type": "SUPPORT", "price": 96.5},       # 3.5% under: a real level
        {"level_type": "TAKE_PROFIT", "price": 110.0},
    ]}}}
    stop, target = _derive_stop_and_target(candidate, current_price=100.0, default_stop_pct=5.0,
                                           default_target_pct=12.0, min_stop_pct=2.0)
    assert stop == 96.5 and target == 110.0
    only_noise = {"structured_decision": {"execution_levels": {"levels": [
        {"level_type": "SUPPORT", "price": 99.6}]}}}
    stop, _ = _derive_stop_and_target(only_noise, current_price=100.0, default_stop_pct=5.0,
                                      default_target_pct=12.0, min_stop_pct=2.0)
    assert stop == 95.0


def test_fill_keeps_the_stop_at_least_the_minimum_distance_below_the_fill(tmp_path):
    from tradingagents.atomic_io import atomic_write_json

    now = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("America/New_York"))
    run = tmp_path / "archive" / "runs" / "2026" / "20261201T120000_us_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "US"},
                                         "finished_at": "2026-12-01T12:00:00+00:00"})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{"canonical_ticker": "KO", "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
                        "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
                        "structured_decision": {"execution_levels": {"levels": [
                            {"level_type": "SUPPORT", "price": 69.8}, {"level_type": "TAKE_PROFIT", "price": 80.0}]}}}],
    })
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state",
        policy=AutotraderPolicy(mode="shadow", enabled=True), clock=lambda: now,
        session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
        quote_loader=lambda market, ticker, now: 70.0,
    )
    result = trader.tick_market("US")
    assert [e["ticker"] for e in result["entries_executed"]] == ["KO"]
    assert result["exits_executed"] == []
    with sqlite3.connect(tmp_path / "archive" / "paper" / "autotrader.sqlite") as conn:
        stop, buy = conn.execute("SELECT stop_loss, buy_price FROM autotrader_positions WHERE ticker='KO'").fetchone()
    assert (buy - stop) / buy >= 0.0199


@pytest.mark.parametrize("target,expected", [(100.73, "CANCELLED_REWARD_RISK"), (103.5, "CANCELLED_REWARD_RISK"), (110.0, "EXECUTED")])
def test_queued_entry_is_rechecked_for_reward_risk_at_the_fill(tmp_path, target, expected):
    now = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("America/New_York"))
    policy = AutotraderPolicy(mode="shadow", enabled=True)
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state", policy=policy, clock=lambda: now,
        session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
        quote_loader=lambda market, ticker, now: 100.76,
    )
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_pending_entries (intent_id, market, ticker, display_name, sector, mode, reference_price, "
            "max_entry_price, stop_loss, target_price, slot_fraction, buy_score, regime, source_run_id, status, created_at, "
            "expires_at, updated_at) VALUES ('i1','US','SGOV','SGOV','','shadow',100.7,103.0,98.0,?,1.0,8.0,'constructive',"
            "'r1','QUEUED',?,?,?)",
            (target, now.isoformat(), (now + timedelta(hours=10)).isoformat(), now.isoformat()),
        )
    trader.tick_market("US")
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT status FROM autotrader_pending_entries WHERE intent_id='i1'").fetchone()[0] == expected


class FakeDomesticClient:
    """Minute bar and order book as KIS returns them at 10:00:00 KST on 2026-12-01."""

    def __init__(self, *, bar_time="095900", bar_date="20261201", book_time="100000", fail=False):
        self.bar = {"stck_bsop_date": bar_date, "stck_cntg_hour": bar_time, "stck_oprc": "13950",
                    "stck_hgpr": "13990", "stck_lwpr": "13940", "stck_prpr": "13960", "cntg_vol": "500"}
        self.book_time, self.fail, self.codes = book_time, fail, []

    def domestic_time_itemchartprice(self, code, *, input_hour, include_past_data):
        self.codes.append(code)
        if self.fail:
            raise RuntimeError("timeout")
        return {"rt_cd": "0", "output2": [dict(self.bar)]}

    def domestic_asking_price(self, code):
        return {"rt_cd": "0", "output1": {"bidp1": "13955", "askp1": "13965", "aspr_acpt_hour": self.book_time}}


KR_NOW = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Asia/Seoul"))


@pytest.mark.parametrize("client,expected", [
    (FakeDomesticClient(), 13960.0),
    (FakeDomesticClient(bar_time="094500"), None),            # stale minute bar
    (FakeDomesticClient(bar_time="100100"), None),            # future bar
    (FakeDomesticClient(bar_date="20261130"), None),          # yesterday's bar
    (FakeDomesticClient(book_time="095000"), None),           # stale order book
    (FakeDomesticClient(fail=True), None),                    # transport error
])
def test_kr_last_price_comes_from_a_dated_minute_bar(client, expected):
    # FHKST01010100 carries no trade date or clock, so the research provider
    # rejected every KR quote and no KR entry could ever fill. The shadow lane
    # now uses the paper lane's dated bar + order book check instead.
    from tradingagents.execution.prism_autotrader import _load_kr_last_price

    assert _load_kr_last_price("003350.KS", client=client, clock=lambda: KR_NOW) == expected
    assert client.codes == ["003350"]


def test_kr_last_price_rejects_non_domestic_symbols():
    from tradingagents.execution.prism_autotrader import _load_kr_last_price

    client = FakeDomesticClient()
    assert _load_kr_last_price("AAPL", client=client, clock=lambda: KR_NOW) is None
    assert client.codes == []


def test_default_quote_loader_routes_kr_to_domestic_price(monkeypatch):
    monkeypatch.setattr(prism_autotrader, "_load_kr_last_price", lambda ticker: 70300.0)
    now = datetime(2026, 12, 1, 10, 0, tzinfo=ZoneInfo("Asia/Seoul"))
    assert prism_autotrader._default_quote_loader("KR", "005930.KS", now) == 70300.0


def _kr_run(tmp_path, name, finished, price):
    from tradingagents.atomic_io import atomic_write_json

    run = tmp_path / "archive" / "runs" / "2026" / name
    atomic_write_json(run / "run.json", {"run_id": name, "status": "success", "settings": {"market": "KR"},
                                         "finished_at": finished})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{"canonical_ticker": "180640.KS", "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
                        "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
                        "data_health": {"last_price": price, "currency": "KRW"},
                        "structured_decision": {"execution_levels": {"levels": [
                            {"level_type": "SUPPORT", "price": price * 0.94},
                            {"level_type": "TAKE_PROFIT", "price": price * 1.12}]}}}],
    })


def test_newer_report_supersedes_the_queued_plan_and_quote_misses_are_reported(tmp_path):
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    first = datetime(2026, 11, 30, 22, 6, tzinfo=ZoneInfo("Asia/Seoul"))
    _kr_run(tmp_path, "20261130T120000_kr_full", "2026-11-30T13:00:00+00:00", 276000.0)
    clock = {"now": first}
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state",
        policy=AutotraderPolicy(mode="shadow", enabled=True), clock=lambda: clock["now"],
        session_resolver=lambda market, now_local: {"is_open": clock["now"].hour >= 9 and clock["now"].hour < 15,
                                                    "phase": "regular"},
        quote_loader=lambda market, ticker, now: None,
    )
    assert trader.tick_market("KR")["entries_queued"] == ["180640.KS"]

    clock["now"] = datetime(2026, 12, 1, 9, 16, tzinfo=ZoneInfo("Asia/Seoul"))
    _kr_run(tmp_path, "20261201T000000_kr_full", "2026-12-01T00:10:00+00:00", 253000.0)
    receipt = trader.tick_market("KR")
    assert receipt["quote_misses"] == ["180640.KS"]
    with sqlite3.connect(db) as conn:
        rows = conn.execute("SELECT reference_price, status FROM autotrader_pending_entries ORDER BY created_at").fetchall()
    assert rows == [(276000.0, "SUPERSEDED"), (253000.0, "QUEUED")]


def _queue(conn, intent, ticker, run, created, stop=98.0, target=110.0):
    conn.execute(
        "INSERT INTO autotrader_pending_entries (intent_id, market, ticker, display_name, sector, mode, reference_price, "
        "max_entry_price, stop_loss, target_price, slot_fraction, buy_score, regime, source_run_id, status, created_at, "
        "expires_at, updated_at) VALUES (?,'KR',?,?,'','shadow',100.0,103.0,?,?,1.0,8.0,'constructive',?,'QUEUED',?,?,?)",
        (intent, ticker, ticker, stop, target, run, created.isoformat(), (created + timedelta(hours=20)).isoformat(),
         created.isoformat()),
    )


def test_only_the_newest_queued_plan_per_ticker_fills(tmp_path):
    # 033780 had plans from 09:00 and 09:18; the 09:00 one filled and the newer
    # one was skipped as already held, so the newer stop was never used.
    now = datetime(2026, 12, 1, 10, 31, tzinfo=ZoneInfo("Asia/Seoul"))
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state", policy=AutotraderPolicy(mode="shadow", enabled=True),
        clock=lambda: now, session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
        quote_loader=lambda market, ticker, now: 100.0,
    )
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    with sqlite3.connect(db) as conn:
        _queue(conn, "old", "033780.KS", "r0900", now - timedelta(minutes=91), stop=96.0)
        _queue(conn, "new", "033780.KS", "r0918", now - timedelta(minutes=73), stop=97.0)
    trader.tick_market("KR")
    with sqlite3.connect(db) as conn:
        status = dict(conn.execute("SELECT intent_id, status FROM autotrader_pending_entries").fetchall())
        stop = conn.execute("SELECT stop_loss FROM autotrader_positions WHERE ticker='033780.KS'").fetchone()[0]
    assert status == {"old": "SUPERSEDED", "new": "EXECUTED"}
    assert stop == 97.0


def test_latest_report_rejecting_a_name_cancels_its_older_plan(tmp_path):
    now = datetime(2026, 12, 1, 10, 31, tzinfo=ZoneInfo("Asia/Seoul"))
    _kr_run(tmp_path, "20261201T011800_kr_full", "2026-12-01T01:20:00+00:00", 253000.0)
    payload = tmp_path / "archive" / "runs" / "2026" / "20261201T011800_kr_full" / "portfolio-private" / "portfolio_candidates.json"
    import json
    data = json.loads(payload.read_text(encoding="utf-8"))
    data["candidates"][0]["stance"] = "BEARISH"
    payload.write_text(json.dumps(data), encoding="utf-8")
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state", policy=AutotraderPolicy(mode="shadow", enabled=True),
        clock=lambda: now, session_resolver=lambda market, now_local: {"is_open": False, "phase": "closed"},
    )
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    with sqlite3.connect(db) as conn:
        _queue(conn, "a", "180640.KS", "yesterday", now - timedelta(hours=12))
        _queue(conn, "b", "028050.KS", "yesterday", now - timedelta(hours=12))  # absent from the latest report
    trader.tick_market("KR")
    with sqlite3.connect(db) as conn:
        status = dict(conn.execute("SELECT intent_id, status FROM autotrader_pending_entries").fetchall())
    assert status == {"a": "CANCELLED_SIGNAL_CHANGED", "b": "QUEUED"}


# 058470.KQ on 2026-12-01: a triggered-only pullback plan whose highest
# "resistance" was a falling 200-day average 58% above the price.
_058470 = {
    "canonical_ticker": "058470.KQ", "stance": "BULLISH", "suggested_action_now": "WAIT",
    "suggested_action_if_triggered": "STARTER_IF_TRIGGERED", "confidence": 0.9, "thesis_strength": 0.9,
    "setup_quality": "COMPELLING",
    "structured_decision": {"execution_levels": {"levels": [
        {"level_type": "PULLBACK", "low": 48500, "high": 48900},
        {"level_type": "BREAKOUT", "price": 52600},
        {"level_type": "SUPPORT", "price": 50880},
        {"level_type": "INVALIDATION", "price": 46700},
        {"level_type": "RESISTANCE", "low": 53900, "high": 54700},
        {"level_type": "RESISTANCE", "price": 62569},
        {"level_type": "RESISTANCE", "price": 84855.25},
    ]}},
}


def test_target_is_the_first_take_profit_or_resistance_not_the_highest():
    from tradingagents.execution.prism_autotrader import _derive_stop_and_target

    _, target = _derive_stop_and_target(_058470, current_price=53126.55, default_stop_pct=5.0,
                                        default_target_pct=12.0, min_stop_pct=2.0)
    assert target == 53900
    with_tp = {"structured_decision": {"execution_levels": {"levels": [
        {"level_type": "RESISTANCE", "price": 105.0}, {"level_type": "TAKE_PROFIT", "price": 112.0},
        {"level_type": "TAKE_PROFIT", "price": 120.0}]}}}
    _, target = _derive_stop_and_target(with_tp, current_price=100.0, default_stop_pct=5.0,
                                        default_target_pct=12.0, min_stop_pct=2.0)
    assert target == 112.0


def test_triggered_only_pullback_plan_is_not_bought_above_its_zone():
    from tradingagents.execution.prism_autotrader import evaluate_prism_buy_gate

    above = evaluate_prism_buy_gate(_058470, current_price=53126.55, regime="constructive", slots_used=0)
    assert not above.allowed and "entry_trigger_not_met:pullback" in above.reasons
    inside = evaluate_prism_buy_gate(_058470, current_price=48800, regime="constructive", slots_used=0)
    assert "entry_trigger_not_met:pullback" not in inside.reasons
    buy_now = dict(_058470, suggested_action_now="STARTER_NOW")
    assert not any(r.startswith("entry_trigger") for r in
                   evaluate_prism_buy_gate(buy_now, current_price=53126.55, regime="constructive", slots_used=0).reasons)
    breakout_only = dict(_058470, structured_decision={"execution_levels": {"levels": [
        {"level_type": "BREAKOUT", "price": 52600}, {"level_type": "TAKE_PROFIT", "price": 60000}]}})
    assert "entry_trigger_not_met:breakout" in evaluate_prism_buy_gate(
        breakout_only, current_price=52000, regime="constructive", slots_used=0).reasons
