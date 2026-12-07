"""Regressions for the second external review (Gemini, 2026-12-01): see
Docs/review_remediation_roadmap_20261202_ko.md section 5.

Entry freshness and "already entered" belong to the full analysis, not to minute republications of it;
a triggered-only plan waits for its level; an orphaned shadow intent never blocks a stop; the daily loss
limit counts the market's own session date."""
from __future__ import annotations

import hashlib
import json
from contextlib import closing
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


@pytest.mark.parametrize("corrupt_evidence", ["{", '"not an object"'])
def test_corrupt_entry_evidence_preserves_stop_and_cash_settlement(tmp_path, corrupt_evidence):
    _run(tmp_path, "20261201T000000_kr_full", NOW - timedelta(hours=2))
    trader, clock, db = _trader(tmp_path, NOW, 101.0)
    assert trader.tick_market("KR")["entries_executed"]
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE autotrader_positions SET entry_price_evidence=?", (corrupt_evidence,))
        quantity, = conn.execute("SELECT quantity FROM autotrader_positions").fetchone()
        cash_before, = conn.execute("SELECT cash FROM autotrader_accounts WHERE market='KR'").fetchone()
    clock.update(now=NOW + timedelta(minutes=5), quote=90.0)
    assert trader.tick_market("KR")["exits_executed"][0]["return_pct"] < 0

    assert _rows(db, "SELECT COUNT(*) FROM autotrader_positions") == [(0,)]
    evidence, = _rows(db, "SELECT price_evidence FROM autotrader_trades")[0]
    assert json.loads(evidence)["entry"] is None
    assert json.loads(evidence)["exit"]["source"] == "INJECTED_QUOTE"
    assert _rows(db, "SELECT status FROM autotrader_order_intents WHERE side='SELL'") == [("SUBMITTED",)]
    settled = quantity * 90 * (1 - trader.policy.slippage_bps / 10_000)
    settled *= 1 - (trader.policy.fee_bps + trader.policy.kr_sell_tax_bps) / 10_000
    assert _rows(db, "SELECT cash FROM autotrader_accounts WHERE market='KR'")[0][0] == pytest.approx(
        cash_before + settled
    )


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


def _selective_setup(tmp_path):
    cands = [_buy_now("111111.KS"), _buy_now("222222.KS")]
    _run(tmp_path, "20261130T000000_kr_full", NOW - timedelta(hours=30), candidates=cands)
    run = _run(tmp_path, "20261201T010000_kr_selective", NOW - timedelta(minutes=1), mode="selective_rerun_only",
               source="20261130T000000_kr_full", candidates=cands)
    manifest = json.loads((run / "run.json").read_text(encoding="utf-8"))
    manifest["research_refresh"] = {"plan": {"targets": ["111111.KS"]}}
    atomic_write_json(run / "run.json", manifest)


def test_verified_selective_rerun_makes_only_its_targets_a_new_analysis(tmp_path, monkeypatch):
    import tradingagents.scheduled.research_refresh as refresh

    _selective_setup(tmp_path)
    monkeypatch.setattr(refresh, "verified_revision", lambda *a, **k: True)
    trader, _clock, db = _trader(tmp_path, NOW, 101.0)
    receipt = trader.tick_market("KR")
    assert [e["ticker"] for e in receipt["entries_executed"]] == ["111111.KS"]  # researched anew: tradable
    assert receipt["entry_skips"] == {"ANALYSIS_NOT_FRESH_OR_UNVERIFIED": 1}  # 222222 is carried forward from a 30h-old run
    assert _rows(db, "SELECT analysis_run_id FROM autotrader_pending_entries") == [("20261201T010000_kr_selective",)]


def test_unverified_selective_rerun_claims_nothing(tmp_path, monkeypatch):
    import tradingagents.scheduled.research_refresh as refresh

    _selective_setup(tmp_path)
    monkeypatch.setattr(refresh, "verified_revision", lambda *a, **k: False)
    trader, _clock, _db = _trader(tmp_path, NOW, 101.0)
    receipt = trader.tick_market("KR")
    assert receipt["entries_queued"] == [] and receipt["entries_executed"] == []


def _selective_receipt(tmp_path, monkeypatch, *, verified=True, finished=None, targets=("111111.KS",), error=False):
    import tradingagents.scheduled.research_refresh as refresh

    _selective_setup(tmp_path)
    run = tmp_path / "archive" / "runs" / "2026" / "20261201T010000_kr_selective"
    manifest = json.loads((run / "run.json").read_text(encoding="utf-8"))
    manifest["research_refresh"] = {"plan": {"targets": list(targets)}}
    if finished == "missing":
        manifest.pop("finished_at")
    elif finished is not None:
        manifest["finished_at"] = finished
    atomic_write_json(run / "run.json", manifest)

    def verifier(*a, **k):
        if error:
            raise ValueError("artifact digest mismatch")
        return verified
    monkeypatch.setattr(refresh, "verified_revision", verifier)
    trader, _clock, db = _trader(tmp_path, NOW, 101.0)
    return trader.tick_market("KR"), db


@pytest.mark.parametrize("case", [
    {"finished": "2026-12-01T10:40:00+09:00"},   # finished after the evaluation clock: a future analysis
    {"finished": "missing"},                      # no finish time
    {"finished": "not-a-date"},                   # malformed
    {"finished": "2026-12-01T01:30:00"},          # no timezone
    {"error": True},                              # the verifier itself fails
    {"verified": False},
    {"targets": ()},                              # a verified revision that targeted nothing
])
def test_unverifiable_or_future_selective_revisions_open_no_entry(tmp_path, monkeypatch, case):
    receipt, db = _selective_receipt(tmp_path, monkeypatch, **case)
    assert receipt["entries_queued"] == [] and receipt["entries_executed"] == []
    assert _rows(db, "SELECT COUNT(*) FROM autotrader_pending_entries") == [(0,)]


def test_a_failed_newer_revision_cannot_borrow_an_older_revisions_identity(tmp_path, monkeypatch):
    import tradingagents.scheduled.research_refresh as refresh

    cands = [_buy_now("111111.KS")]
    _run(tmp_path, "20261130T000000_kr_full", NOW - timedelta(hours=30), candidates=cands)
    for name, finished in (("20261201T000000_kr_selective_a", NOW - timedelta(minutes=30)),
                           ("20261201T010000_kr_selective_b", NOW - timedelta(minutes=1))):
        parent = "20261130T000000_kr_full" if name.endswith("_a") else "20261201T000000_kr_selective_a"
        run = _run(tmp_path, name, finished, mode="selective_rerun_only", source=parent, candidates=cands)
        manifest = json.loads((run / "run.json").read_text(encoding="utf-8"))
        manifest["research_refresh"] = {"plan": {"targets": ["111111.KS"]}}
        atomic_write_json(run / "run.json", manifest)
    # Revision a verifies; the newer revision b (with the corrupted artifact) does not.
    monkeypatch.setattr(refresh, "verified_revision", lambda archive, manifest, **k: manifest["run_id"].endswith("_a"))
    trader, _clock, _db = _trader(tmp_path, NOW, 101.0)
    receipt = trader.tick_market("KR")
    assert receipt["entries_queued"] == [] and receipt["entries_executed"] == []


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


# --- P0-05: promotion gate ---------------------------------------------------------------------------

from tradingagents.execution.satellite_promotion import (  # noqa: E402
    LaneRecord, evaluate_satellite_promotion, lane_record_from_metrics,
)


def _lane(**overrides):
    base = dict(name="x", evidence="forward", sessions=70, initial_capital=10_000_000.0, total_return_pct=12.0,
                max_drawdown_pct=-4.0, benchmark_ticker="069500", benchmark_return_pct=8.0,
                benchmark_max_drawdown_pct=-9.0, trade_notionals=(500_000.0,) * 40,
                trade_net_pnls=(60_000.0,) * 24 + (-30_000.0,) * 16, average_exposure_pct=60.0,
                trade_exit_reasons=("TARGET",) * 24 + ("STOP_LOSS",) * 16, market="KR")
    base.update(overrides)
    return LaneRecord(**base)


def test_losing_less_than_a_falling_index_is_not_a_promotion():
    verdict = evaluate_satellite_promotion(_lane(total_return_pct=-1.0, benchmark_return_pct=-10.0))
    assert not verdict["eligible"] and "NOT_PROFITABLE_IN_ABSOLUTE_TERMS" in {b["code"] for b in verdict["blockers"]}


def test_profit_factor_and_exposure_adjusted_excess_are_required(tmp_path):
    signal_audit_path = tmp_path / "signal_alpha.json"
    signal_audit_path.write_text(json.dumps({"parameters": {"market": "KR"}, "gate": {"verdict": "PASS"}}),
                                 encoding="utf-8")

    def _codes(record):
        verdict = evaluate_satellite_promotion(record, signal_audit_path=signal_audit_path)
        return {blocker["code"] for blocker in verdict["blockers"]}

    assert _codes(_lane()) == set()
    assert _codes(_lane(trade_net_pnls=(30_000.0,) * 20 + (-30_000.0,) * 20)) == {"PROFIT_FACTOR_TOO_LOW"}
    assert _codes(_lane(trade_net_pnls=())) == {"PROFIT_FACTOR_UNAVAILABLE"}
    # A lane only 20% invested whose drawdown (-5%) is shallower than the whole index (-20%) looks safe, but
    # the index diluted to that exposure would have fallen only 4%: the cash explains the edge, not skill.
    cash_only = _lane(max_drawdown_pct=-5.0, average_exposure_pct=20.0, benchmark_max_drawdown_pct=-20.0)
    assert _codes(cash_only) == {"DEEPER_DRAWDOWN_THAN_EXPOSURE_ADJUSTED_INDEX"}
    assert _codes(_lane(max_drawdown_pct=-3.0, average_exposure_pct=20.0, benchmark_max_drawdown_pct=-20.0)) == set()
    assert "EXPOSURE_UNAVAILABLE" in _codes(_lane(average_exposure_pct=None))


def test_forward_adapter_refuses_a_truncated_trade_list():
    metrics = {"initial_capital": 1.0, "season_return_pct": 5.0, "max_drawdown_pct": -1.0, "closed_trades": 80,
               "recent_trades": [{"quantity": 1, "buy_price": 1.0, "net_pnl": 1.0}] * 50,
               "equity_curve": [{"session_date": "2026-11-02", "nav": 100.0, "positions_value": 40.0}]}
    record = lane_record_from_metrics(metrics, benchmark_ticker="069500", benchmark_return_pct=1.0,
                                      benchmark_max_drawdown_pct=-1.0)
    assert not record.trades_complete and record.average_exposure_pct == 40.0
    assert "TRADE_HISTORY_INCOMPLETE" in {b["code"] for b in evaluate_satellite_promotion(record)["blockers"]}
    full = lane_record_from_metrics(metrics, benchmark_ticker="069500", benchmark_return_pct=1.0,
                                    benchmark_max_drawdown_pct=-1.0, trades=metrics["recent_trades"] + metrics["recent_trades"][:30])
    assert full.trades_complete


# --- P0-06: replay -------------------------------------------------------------------------------------

from datetime import date  # noqa: E402

from tradingagents.execution.autotrader_replay import (  # noqa: E402
    Bar, _suspected_corporate_actions, load_replay_policy, replay_autotrader,
)


def _replay(tmp_path, bars_by_day, **kwargs):
    _run(tmp_path, "20261201T000000_kr_full", datetime(2026, 11, 30, 17, 0, tzinfo=SEOUL),
         candidates=[_buy_now("111111.KS", 100.0)])
    days = sorted(bars_by_day)
    sessions = [(d, datetime(d.year, d.month, d.day, 9, 0, tzinfo=SEOUL), datetime(d.year, d.month, d.day, 15, 30, tzinfo=SEOUL))
                for d in days]
    bench = {d: Bar(100.0, 101.0, 99.0, 100.0) for d in days}

    def loader(market, ticker, start, end):
        return bars_by_day if ticker == "111111.KS" else bench
    return replay_autotrader(tmp_path / "archive", "KR", days[0], days[-1], bars_loader=loader, sessions=sessions,
                             policy=AutotraderPolicy(), **kwargs)


def test_replay_takes_a_same_day_target_at_the_target_price_and_a_stop_first(tmp_path):
    day1, day2 = date(2026, 12, 1), date(2026, 12, 2)
    # Entered at the day-1 close (100): stop 95, target 120. Day 2 trades up to 125 after a quiet low and closes
    # back near the entry. The target counts at 120 (runner armed at the target), never at the 125 high.
    summary = _replay(tmp_path, {day1: Bar(100.0, 101.0, 99.0, 100.0), day2: Bar(100.0, 125.0, 98.0, 101.0)})
    assert [t["exit_reason"] for t in summary["trades"]] == ["목표가 달성 (120.00)"]
    assert summary["trades"][0]["sell_price"] == pytest.approx(120.0, rel=0.001)  # the target, not the 125 high
    # A high that stops short of the target leaves the position open.
    quiet = _replay(tmp_path / "quiet", {day1: Bar(100.0, 101.0, 99.0, 100.0), day2: Bar(100.0, 118.0, 98.0, 101.0)})
    assert quiet["trades"] == [] and len(quiet["open_positions"]) == 1


def test_replay_stop_is_tested_before_the_target_on_a_day_that_touched_both(tmp_path):
    day1, day2 = date(2026, 12, 1), date(2026, 12, 2)
    summary = _replay(tmp_path, {day1: Bar(100.0, 101.0, 99.0, 100.0), day2: Bar(100.0, 125.0, 90.0, 110.0)})
    assert [t["exit_reason"] for t in summary["trades"]] and summary["trades"][0]["return_pct"] < 0


def test_replay_marks_the_costs_of_closing_the_book_and_reports_price_basis(tmp_path):
    day1, day2 = date(2026, 12, 1), date(2026, 12, 2)
    summary = _replay(tmp_path, {day1: Bar(100.0, 101.0, 99.0, 100.0), day2: Bar(100.0, 102.0, 99.5, 101.0)},
                      policy_source="x/enabled.json")
    assert summary["open_positions"]
    assert summary["liquidated_total_return_pct"] < summary["total_return_pct"]
    assert summary["policy_source"] == "x/enabled.json"
    assert summary["price_basis"]["strategy"] == "as_quoted_unadjusted"


def test_split_like_gaps_are_flagged():
    bars = {date(2026, 12, 1): Bar(100, 101, 99, 100), date(2026, 12, 2): Bar(50, 51, 49, 50)}
    assert _suspected_corporate_actions(bars)[0]["close_to_open_pct"] == -50.0


def test_state_dir_resolves_the_lane_policy_or_fails_loudly(tmp_path):
    lane = tmp_path / "state" / "autotrader"
    lane.mkdir(parents=True)
    atomic_write_json(lane / "enabled.json", {"mode": "shadow", "enabled": True, "kr_initial_capital": 7_000_000})
    for given in (tmp_path / "state", lane):
        policy, source = load_replay_policy(given)
        assert policy.kr_initial_capital == 7_000_000 and source.endswith("enabled.json")
    with pytest.raises(SystemExit):
        load_replay_policy(tmp_path / "elsewhere")
