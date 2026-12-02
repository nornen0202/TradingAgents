"""Regressions for the second external review (Gemini, 2026-12-01): see
Docs/review_remediation_roadmap_20261202_ko.md section 5.

Entry freshness and "already entered" belong to the full analysis, not to minute republications of it;
a triggered-only plan waits for its level; an orphaned shadow intent never blocks a stop; the daily loss
limit counts the market's own session date."""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.prism_autotrader import AutotraderPolicy, PrismAutoTrader

SEOUL = ZoneInfo("Asia/Seoul")
NEW_YORK = ZoneInfo("America/New_York")
NOW = datetime(2026, 12, 1, 10, 31, tzinfo=SEOUL)


def _run(tmp_path, name, finished, *, mode="full", source=None, market="KR", candidates=None):
    run = tmp_path / "archive" / "runs" / "2026" / name
    settings = {"market": market, "run_mode": mode}
    manifest = {"run_id": name, "status": "success", "settings": settings, "finished_at": finished.isoformat()}
    if source:
        manifest["overlay_source_run_id"] = source
    atomic_write_json(run / "run.json", manifest)
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": candidates if candidates is not None else [_buy_now()],
    })
    return run


def _buy_now(ticker="111111.KS", price=101.0, levels=None):
    return {"canonical_ticker": ticker, "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
            "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
            "data_health": {"last_price": price, "currency": "KRW"},
            "structured_decision": {"execution_levels": {"levels": levels or [
                {"level_type": "SUPPORT", "price": 95.0}, {"level_type": "TAKE_PROFIT", "price": 120.0}]}}}


def _waiting(levels, price=105.0, ticker="111111.KS"):
    return {"canonical_ticker": ticker, "stance": "BULLISH", "suggested_action_now": "WAIT",
            "suggested_action_if_triggered": "STARTER_IF_TRIGGERED", "confidence": 0.9, "thesis_strength": 0.9,
            "setup_quality": "COMPELLING", "data_health": {"last_price": price, "currency": "KRW"},
            "structured_decision": {"execution_levels": {"levels": levels}}}


def _trader(tmp_path, now, quote, *, market="KR", **policy):
    clock = {"now": now, "quote": quote}
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state", policy=AutotraderPolicy(mode="shadow", enabled=True, **policy),
        clock=lambda: clock["now"], session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
        quote_loader=lambda market, ticker, at: clock["quote"],
    )
    return trader, clock, tmp_path / "archive" / "paper" / "autotrader.sqlite"


def _rows(db, sql):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql).fetchall()


# --- P0-03: minute republications do not renew a thesis or buy a name back ----------------------------

def test_republished_overlay_cannot_rebuy_a_name_the_analysis_already_entered(tmp_path):
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=2))
    _run(tmp_path, "20261201T010000_kr_overlay_1", NOW - timedelta(minutes=1), mode="overlay_only",
         source="20261201T000000_kr_full")
    trader, clock, db = _trader(tmp_path, NOW, 101.0)
    assert trader.tick_market("KR")["entries_executed"][0]["ticker"] == "111111.KS"
    assert _rows(db, "SELECT analysis_run_id FROM autotrader_pending_entries") == [("20261201T000000_kr_full",)]

    clock.update(now=NOW + timedelta(minutes=5), quote=90.0)  # the stop is hit: the position is closed
    assert trader.tick_market("KR")["exits_executed"][0]["return_pct"] < 0

    _run(tmp_path, "20261201T010500_kr_overlay_2", NOW + timedelta(minutes=4), mode="overlay_only",
         source="20261201T000000_kr_full")
    clock.update(now=NOW + timedelta(minutes=6), quote=101.0)
    receipt = trader.tick_market("KR")
    assert receipt["entries_queued"] == [] and receipt["entries_executed"] == []
    assert receipt["entry_skips"].get("ANALYSIS_ALREADY_ENTERED") == 1
    assert _rows(db, "SELECT COUNT(*) FROM autotrader_positions") == [(0,)]

    # A new full analysis is a new thesis: the name may be entered again.
    _run(tmp_path, "20261201T011000_kr_full", NOW + timedelta(minutes=5))
    clock.update(now=NOW + timedelta(minutes=7))
    assert trader.tick_market("KR")["entries_executed"][0]["ticker"] == "111111.KS"


def test_entry_window_runs_from_the_analysis_not_from_the_republication(tmp_path):
    _run(tmp_path, "20261130T000000_kr_full", NOW - timedelta(hours=20))
    _run(tmp_path, "20261201T010000_kr_overlay", NOW - timedelta(minutes=1), mode="overlay_only",
         source="20261130T000000_kr_full")
    trader, _clock, db = _trader(tmp_path, NOW, 101.0)
    receipt = trader.tick_market("KR")
    assert receipt["entries_queued"] == [] and receipt["entries_executed"] == []
    assert receipt["entry_skips"] == {"ANALYSIS_NOT_FRESH_OR_UNVERIFIED": 1}
    assert receipt["source_run_id"] == "20261201T010000_kr_overlay"  # the report is still read for risk actions


def test_unresolvable_lineage_never_opens_an_entry(tmp_path):
    _run(tmp_path, "20261201T010000_kr_overlay", NOW - timedelta(minutes=1), mode="overlay_only",
         source="20261130T999999_kr_full_that_is_gone")
    trader, _clock, db = _trader(tmp_path, NOW, 101.0)
    receipt = trader.tick_market("KR")
    assert receipt["entries_queued"] == [] and receipt["entry_skips"] == {"ANALYSIS_NOT_FRESH_OR_UNVERIFIED": 1}


def test_overlay_still_supplies_risk_exits_after_the_entry_window_closed(tmp_path):
    full = NOW - timedelta(hours=25)
    _run(tmp_path, "20261130T000000_kr_full", full)
    overlay = _run(tmp_path, "20261201T010000_kr_overlay", NOW - timedelta(minutes=1), mode="overlay_only",
                   source="20261130T000000_kr_full", candidates=[{**_buy_now(), "risk_action": "EXIT"}])
    trader, _clock, db = _trader(tmp_path, NOW, 100.0)
    trader.tick_market("KR")
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_positions (market, ticker, display_name, sector, mode, quantity, buy_price, current_price, "
            "peak_price, stop_loss, target_price, opened_at, updated_at) VALUES "
            "('KR','111111.KS','x','','shadow',10,100.0,100.0,100.0,95.0,120.0,?,?)",
            ((NOW - timedelta(days=1)).isoformat(), (NOW - timedelta(days=1)).isoformat()),
        )
    receipt = trader.tick_market("KR")
    assert [e["ticker"] for e in receipt["exits_executed"]] == ["111111.KS"]
    assert overlay.is_dir()


# --- P1-01: a triggered-only plan waits for its level --------------------------------------------------

def test_pullback_plan_waits_for_the_dip_and_buys_inside_the_zone(tmp_path):
    levels = [{"level_type": "PULLBACK", "low": 98.0, "high": 100.0}, {"level_type": "SUPPORT", "price": 95.0},
              {"level_type": "TAKE_PROFIT", "price": 125.0}]
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=1), candidates=[_waiting(levels, price=105.0)])
    trader, clock, db = _trader(tmp_path, NOW, 105.0)
    receipt = trader.tick_market("KR")
    assert receipt["entries_queued"] == ["111111.KS"] and receipt["entries_executed"] == []  # queued above the zone
    assert _rows(db, "SELECT trigger_kind, max_entry_price, status FROM autotrader_pending_entries") == [
        ("PULLBACK", 100.0, "QUEUED")]
    clock.update(now=NOW + timedelta(minutes=5), quote=103.0)
    assert trader.tick_market("KR")["entries_executed"] == []
    assert _rows(db, "SELECT status FROM autotrader_pending_entries") == [("QUEUED",)]  # still waiting, not cancelled
    clock.update(now=NOW + timedelta(minutes=10), quote=99.5)
    assert trader.tick_market("KR")["entries_executed"][0]["ticker"] == "111111.KS"


def test_pullback_plan_is_cancelled_when_the_price_breaks_the_stop_before_the_entry(tmp_path):
    levels = [{"level_type": "PULLBACK", "low": 98.0, "high": 100.0}, {"level_type": "SUPPORT", "price": 95.0},
              {"level_type": "TAKE_PROFIT", "price": 125.0}]
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=1), candidates=[_waiting(levels, price=105.0)])
    trader, clock, db = _trader(tmp_path, NOW, 105.0)
    trader.tick_market("KR")
    clock.update(now=NOW + timedelta(minutes=5), quote=94.0)
    assert trader.tick_market("KR")["entries_executed"] == []
    assert _rows(db, "SELECT status FROM autotrader_pending_entries") == [("CANCELLED_PRICE_BAND",)]


def test_plan_with_pullback_and_breakout_fills_on_either_and_not_between(tmp_path):
    levels = [{"level_type": "PULLBACK", "low": 98.0, "high": 100.0}, {"level_type": "BREAKOUT", "price": 110.0},
              {"level_type": "SUPPORT", "price": 95.0}, {"level_type": "TAKE_PROFIT", "price": 135.0}]
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=1), candidates=[_waiting(levels, price=105.0)])
    trader, clock, db = _trader(tmp_path, NOW, 105.0)
    assert trader.tick_market("KR")["entries_queued"] == ["111111.KS"]
    assert _rows(db, "SELECT trigger_kind, min_entry_price, pullback_ceiling FROM autotrader_pending_entries") == [
        ("EITHER", 110.0, 100.0)]
    clock.update(now=NOW + timedelta(minutes=5), quote=105.0)  # between the zone and the breakout level
    assert trader.tick_market("KR")["entries_executed"] == []
    clock.update(now=NOW + timedelta(minutes=10), quote=111.0)
    assert trader.tick_market("KR")["entries_executed"][0]["ticker"] == "111111.KS"


# --- P1-02: crash recovery and the daily loss limit ----------------------------------------------------

def test_orphaned_shadow_submitting_intent_does_not_block_the_stop(tmp_path):
    trader, clock, db = _trader(tmp_path, NOW, 94.0)
    trader.tick_market("KR")  # creates the ledger
    opened = (NOW - timedelta(days=1)).isoformat()
    exit_id = hashlib.sha256(f"SELL|KR|shadow|111111.KS|{opened}|{NOW.date().isoformat()}".encode()).hexdigest()[:32]
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_positions (market, ticker, display_name, sector, mode, quantity, buy_price, current_price, "
            "peak_price, stop_loss, target_price, opened_at, updated_at) VALUES "
            "('KR','111111.KS','x','','shadow',10,100.0,100.0,100.0,95.0,120.0,?,?)", (opened, opened))
        conn.execute("INSERT INTO autotrader_order_intents VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     (exit_id, "KR", "111111.KS", "SELL", "shadow", 10, 94.0, None, "SUBMITTING", "stop",
                      NOW.isoformat(), NOW.isoformat()))
    clock["now"] = NOW + timedelta(minutes=5)
    receipt = trader.tick_market("KR")  # the previous tick died after writing SUBMITTING
    assert "SHADOW_SUBMITTING_RELEASED:1" in receipt["blockers"]
    assert [e["ticker"] for e in receipt["exits_executed"]] == ["111111.KS"]
    assert _rows(db, "SELECT COUNT(*) FROM autotrader_positions") == [(0,)]


def test_a_fill_is_committed_before_the_next_step_and_messages_follow_the_commit(tmp_path):
    sent = []
    clock = {"now": NOW}
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=1))

    def sender(message):
        with sqlite3.connect(db, timeout=1) as other:  # a second connection sees only committed rows
            sent.append((message[:4], other.execute("SELECT COUNT(*) FROM autotrader_positions").fetchone()[0]))
        return True

    trader = PrismAutoTrader(tmp_path / "archive", tmp_path / "state",
                             policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=True),
                             clock=lambda: clock["now"], telegram_sender=sender,
                             session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
                             quote_loader=lambda market, ticker, at: 101.0)
    assert trader.tick_market("KR")["entries_executed"]
    assert sent and sent[0][1] == 1  # the buy message was sent after the position was durable


def test_daily_loss_limit_counts_the_us_session_date_not_the_clock_date(tmp_path):
    _run(tmp_path, "20261201T120000_us_full", datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc), market="US",
         candidates=[])
    now = datetime(2026, 12, 1, 11, 0, tzinfo=NEW_YORK)  # 01:00 KST on 2 December
    trader, clock, db = _trader(tmp_path, now, 100.0)
    trader.tick_market("US")
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_trades (intent_id, market, ticker, display_name, sector, mode, quantity, buy_price, "
            "sell_price, fee_and_tax, net_pnl, return_pct, slot_fraction, holding_days, exit_reason, source_run_id, "
            "opened_at, closed_at, max_favorable_pct) VALUES ('t1','US','AAA','AAA','','shadow',10,100.0,60.0,1.0,-500.0,"
            "-40.0,1.0,0,'stop','r', ?, ?, 0.0)",
            ("2026-12-01T22:00:00+09:00", "2026-12-02T00:30:00+09:00"))  # 10:30 in New York on 1 December
    clock["now"] = now + timedelta(minutes=5)
    receipt = trader.tick_market("US")
    assert "DAILY_LOSS_CIRCUIT_BREAKER" in receipt["blockers"]


def test_notification_is_recorded_unsent_when_the_sender_fails_and_retried_next_tick(tmp_path):
    attempts = []
    clock = {"now": NOW}
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=1))
    trader = PrismAutoTrader(tmp_path / "archive", tmp_path / "state",
                             policy=AutotraderPolicy(mode="shadow", enabled=True, telegram_enabled=True),
                             clock=lambda: clock["now"], telegram_sender=lambda m: attempts.append(m) or len(attempts) > 1,
                             session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
                             quote_loader=lambda market, ticker, at: 101.0)
    trader.tick_market("KR")
    db = tmp_path / "archive" / "paper" / "autotrader.sqlite"
    assert _rows(db, "SELECT sent FROM autotrader_notifications") == [(0,)]
    clock["now"] = NOW + timedelta(minutes=5)
    trader.tick_market("KR")
    assert _rows(db, "SELECT sent FROM autotrader_notifications") == [(1,)]
