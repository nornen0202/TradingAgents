"""Regressions for the P0/P1 findings of the 2026-12-02 external review (see
Docs/review_remediation_roadmap_20261202_ko.md): replay drawdown, queued breakout
floors, exits on remembered prices, the regime input contract and the promotion gate."""
from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import math
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.autotrader_replay import Bar, _bench_return, _max_drawdown
from tradingagents.execution.prism_autotrader import (
    AutotraderPolicy,
    PrismAutoTrader,
    _resolve_market_regime,
)
from tradingagents.execution.satellite_promotion import (
    LaneRecord,
    evaluate_satellite_promotion,
    lane_record_from_metrics,
    PromotionCriteria,
)
from tradingagents.performance.action_outcomes import _compute_returns

SEOUL = ZoneInfo("Asia/Seoul")


# --- R02: drawdown is measured from the starting capital -------------------------------------------

def test_drawdown_includes_initial_capital_and_benchmark_open():
    # Start 100, first day 90, second day 90: the loss happened on day one.
    assert _max_drawdown([100.0, 90.0, 90.0]) == pytest.approx(-10.0)
    assert _max_drawdown([90.0, 90.0]) == 0.0  # what the replay computed before the fix
    bars = {date(2026, 11, 23): Bar(100.0, 100.0, 89.0, 90.0), date(2026, 11, 24): Bar(90.0, 91.0, 89.0, 90.0)}
    total, curve = _bench_return(bars, list(bars))
    assert total == pytest.approx(-10.0)
    assert curve[0] == 1.0 and _max_drawdown(curve) == pytest.approx(-10.0)
    assert _max_drawdown([100.0, 105.0, 99.75]) == pytest.approx(-5.0)  # a first-day gain still counts
    assert _bench_return({date(2026, 11, 23): Bar(100.0, 101.0, 99.0, 100.0)}, [date(2026, 11, 23)]) == (0.0, [1.0, 1.0])


# --- R18: recommendation vs benchmark use the same session endpoints --------------------------------

def _series(days, base=100.0, step=1.0, skip=()):
    return [(d, base + i * step) for i, d in enumerate(days) if d not in skip]


def test_benchmark_excess_uses_identical_session_endpoints():
    days = [(date(2026, 11, 2) + timedelta(days=i)).isoformat() for i in range(10)]
    row = {"created_at": f"{days[0]}T01:00:00+00:00", "recommended_price": None, "action": "BUY"}
    full = _series(days)
    complete = _compute_returns(row, full, horizons=(5,), benchmark_series=full)
    assert complete["benchmark_return_5d"] == pytest.approx(5 / 100, abs=1e-6)
    assert complete["benchmark_excess_5d"] == pytest.approx(0.0, abs=1e-9)

    # The stock is missing a day, so its 5th observation lands on a later date than the benchmark's.
    gap = _compute_returns(row, _series(days, skip={days[2]}), horizons=(5,), benchmark_series=full)
    assert gap["return_5d"] == pytest.approx(0.06, abs=1e-6)  # ended on days[6]
    assert gap["benchmark_return_5d"] == pytest.approx(0.06, abs=1e-6)  # benchmark measured to the same date
    assert gap["benchmark_excess_5d"] == pytest.approx(0.0, abs=1e-9)

    # The benchmark has no price on the stock's end date: no comparison rather than a shifted one.
    missing = _compute_returns(row, full, horizons=(5,), benchmark_series=_series(days, skip={days[5]}))
    assert missing["benchmark_return_5d"] is None and "benchmark_excess_5d" not in missing


# --- harness for the shadow ledger ------------------------------------------------------------------

def _trader(tmp_path, now, quote, **policy):
    clock = {"now": now, "quote": quote}
    trader = PrismAutoTrader(
        tmp_path / "archive", tmp_path / "state", policy=AutotraderPolicy(mode="shadow", enabled=True, **policy),
        clock=lambda: clock["now"], session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
        quote_loader=lambda market, ticker, at: clock["quote"],
    )
    trader.tick_market("KR")  # creates the ledger
    return trader, clock, tmp_path / "archive" / "paper" / "autotrader.sqlite"


NOW = datetime(2026, 12, 1, 10, 31, tzinfo=SEOUL)


# --- R05: a queued breakout keeps its floor ----------------------------------------------------------

def test_queued_breakout_rechecks_trigger_at_fill(tmp_path):
    trader, clock, db = _trader(tmp_path, NOW, 99.0)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_pending_entries (intent_id, market, ticker, display_name, sector, mode, reference_price, "
            "max_entry_price, stop_loss, target_price, slot_fraction, buy_score, regime, source_run_id, status, created_at, "
            "expires_at, updated_at, min_entry_price) VALUES ('b1','KR','111111.KS','x','','shadow',101.0,104.0,96.0,115.0,"
            "1.0,8.0,'constructive','r1','QUEUED',?,?,?,100.0)",
            (NOW.isoformat(), (NOW + timedelta(hours=10)).isoformat(), NOW.isoformat()),
        )
    trader.tick_market("KR")  # 99 is below the 100 breakout level
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT status FROM autotrader_pending_entries").fetchone()[0] == "QUEUED"
        assert conn.execute("SELECT COUNT(*) FROM autotrader_positions").fetchone()[0] == 0
    clock["quote"] = 101.0
    clock["now"] = NOW + timedelta(minutes=5)
    trader.tick_market("KR")
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT status FROM autotrader_pending_entries").fetchone()[0] == "EXECUTED"
        assert conn.execute("SELECT COUNT(*) FROM autotrader_positions").fetchone()[0] == 1


def test_breakout_report_queues_with_its_trigger_as_the_floor(tmp_path):
    run = tmp_path / "archive" / "runs" / "2026" / "20261201T000000_kr_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                                         "finished_at": (NOW - timedelta(minutes=30)).isoformat()})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{"canonical_ticker": "111111.KS", "stance": "BULLISH", "suggested_action_now": "WAIT",
                        "suggested_action_if_triggered": "STARTER_IF_TRIGGERED", "confidence": 0.9, "thesis_strength": 0.9,
                        "setup_quality": "COMPELLING", "data_health": {"last_price": 101.0, "currency": "KRW"},
                        "structured_decision": {"execution_levels": {"levels": [
                            {"level_type": "BREAKOUT", "price": 100.0}, {"level_type": "SUPPORT", "price": 95.0},
                            {"level_type": "TAKE_PROFIT", "price": 120.0}]}}}],
    })
    _unused, _clock, db = _trader(tmp_path, NOW, None)  # its first tick already queues the plan
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT ticker, status, min_entry_price FROM autotrader_pending_entries").fetchall() == [
            ("111111.KS", "QUEUED", 100.0)]


# --- R04: no exit at a remembered price -------------------------------------------------------------

def test_exit_without_fresh_quote_preserves_position(tmp_path):
    trader, clock, db = _trader(tmp_path, NOW, None)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_positions (market, ticker, display_name, sector, mode, quantity, buy_price, current_price, "
            "peak_price, stop_loss, target_price, opened_at, updated_at) VALUES "
            "('KR','111111.KS','x','','shadow',10,100.0,94.0,100.0,95.0,120.0,?,?)",
            ((NOW - timedelta(days=1)).isoformat(), (NOW - timedelta(days=1)).isoformat()),
        )
    receipt = trader.tick_market("KR")  # last mark 94 is under the 95 stop, but nothing fresh was quoted
    assert receipt["exits_deferred_no_quote"] == ["111111.KS"] and receipt["exits_executed"] == []
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM autotrader_positions").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM autotrader_trades").fetchone()[0] == 0
        assert conn.execute("SELECT kind FROM autotrader_notifications").fetchone()[0] == "EXIT_DEFERRED"
    clock["quote"] = 94.0
    clock["now"] = NOW + timedelta(minutes=5)
    receipt = trader.tick_market("KR")
    assert [e["ticker"] for e in receipt["exits_executed"]] == ["111111.KS"]
    assert receipt["exits_deferred_no_quote"] == []


# --- R19: the regime comes from the run's real artifacts ---------------------------------------------

def test_saved_portfolio_candidates_preserve_authoritative_regime(tmp_path):
    run = tmp_path / "run"
    (run / "portfolio-private").mkdir(parents=True)
    saved = {"candidates": []}  # what state_store writes: no batch_metrics
    assert _resolve_market_regime(run, {}, saved) == ("constructive_but_selective", "default")
    (run / "portfolio-private" / "portfolio_report.json").write_text(json.dumps({"market_regime": "defensive"}), encoding="utf-8")
    assert _resolve_market_regime(run, {}, saved) == ("defensive", "portfolio_report")
    (run / "portfolio-private" / "portfolio_report.json").write_text(json.dumps({"market_regime": "unheard_of"}), encoding="utf-8")
    manifest = {"batch_metrics": {"stance_distribution": {"BEARISH": 8, "BULLISH": 2},
                                  "entry_action_distribution": {"WAIT": 5, "BUY": 5}}}
    assert _resolve_market_regime(run, manifest, saved) == ("defensive", "manifest_batch_metrics")
    assert _resolve_market_regime(run, manifest, {"batch_metrics": {"market_regime": "constructive"}}) == (
        "constructive", "candidates_file")


# --- R13: promotion evidence ----------------------------------------------------------------------

def _record(**overrides):
    base = dict(name="x", evidence="forward", sessions=70, initial_capital=10_000_000.0, total_return_pct=12.0,
                max_drawdown_pct=-4.0, benchmark_ticker="069500", benchmark_return_pct=8.0,
                benchmark_max_drawdown_pct=-9.0, trade_notionals=(500_000.0,) * 40,
                trade_net_pnls=(60_000.0,) * 24 + (-30_000.0,) * 16, average_exposure_pct=60.0,
                trade_exit_reasons=("TARGET",) * 24 + ("STOP_LOSS",) * 16, market="KR")
    base.update(overrides)
    return LaneRecord(**base)


def test_replay_override_never_grants_live_eligibility(tmp_path):
    signal_audit_path = tmp_path / "signal_alpha.json"
    signal_audit_path.write_text(json.dumps({"parameters": {"market": "KR"}, "gate": {"verdict": "PASS"}}),
                                 encoding="utf-8")
    waived = PromotionCriteria(require_forward_record=False)
    verdict = evaluate_satellite_promotion(_record(evidence="replay"), waived, signal_audit_path=signal_audit_path)
    assert not verdict["eligible"] and {b["code"] for b in verdict["blockers"]} == {"REPLAY_EVIDENCE_ONLY"}
    assert evaluate_satellite_promotion(_record(), waived, signal_audit_path=signal_audit_path)["eligible"]


@pytest.mark.parametrize("field", ["total_return_pct", "max_drawdown_pct", "benchmark_return_pct", "benchmark_max_drawdown_pct"])
@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_promotion_rejects_nan_metrics(field, bad):
    verdict = evaluate_satellite_promotion(_record(**{field: bad}))
    assert not verdict["eligible"] and "NON_FINITE_METRICS" in {b["code"] for b in verdict["blockers"]}


def test_forward_sessions_count_distinct_dates_not_rows():
    curve = [{"session_date": "2026-11-02", "equity": 1.0}] * 70 + [{"equity": 1.0}] * 5
    record = lane_record_from_metrics({"equity_curve": curve, "initial_capital": 1.0, "season_return_pct": 1.0,
                                       "max_drawdown_pct": 0.0}, benchmark_ticker="069500",
                                      benchmark_return_pct=0.0, benchmark_max_drawdown_pct=-1.0)
    assert record.sessions == 1


# --- R12: a stale code revision never opens new entries, but never blocks exits ----------------------

def test_stale_source_revision_blocks_new_entries_but_not_exits(tmp_path, monkeypatch):
    run = tmp_path / "archive" / "runs" / "2026" / "20261201T000000_kr_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                                         "finished_at": (NOW - timedelta(minutes=30)).isoformat()})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{"canonical_ticker": "222222.KS", "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
                        "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
                        "data_health": {"last_price": 101.0, "currency": "KRW"},
                        "structured_decision": {"execution_levels": {"levels": [
                            {"level_type": "SUPPORT", "price": 95.0}, {"level_type": "TAKE_PROFIT", "price": 120.0}]}}}],
    })
    monkeypatch.setenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "2026-12-01T01:00:00+00:00")
    trader, clock, db = _trader(tmp_path, NOW, 94.0)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO autotrader_positions (market, ticker, display_name, sector, mode, quantity, buy_price, current_price, "
            "peak_price, stop_loss, target_price, opened_at, updated_at) VALUES "
            "('KR','111111.KS','x','','shadow',10,100.0,100.0,100.0,95.0,120.0,?,?)",
            ((NOW - timedelta(days=1)).isoformat(), (NOW - timedelta(days=1)).isoformat()),
        )
    clock["now"] = NOW + timedelta(minutes=5)
    receipt = trader.tick_market("KR")
    assert "SOURCE_REVISION_STALE_NEW_ENTRIES_BLOCKED" in receipt["blockers"]
    assert receipt["source_revision_stale_since"] == "2026-12-01T01:00:00+00:00"
    assert receipt["entries_queued"] == [] and receipt["entries_executed"] == []
    assert [e["ticker"] for e in receipt["exits_executed"]] == ["111111.KS"]  # risk exit still runs
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM autotrader_pending_entries").fetchone()[0] == 0

    # Same state once the launcher is on a freshly verified revision: the entry is queued again.
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_STALE_SINCE")
    clock["now"] = NOW + timedelta(minutes=10)
    receipt = trader.tick_market("KR")
    assert "SOURCE_REVISION_STALE_NEW_ENTRIES_BLOCKED" not in receipt["blockers"]
    assert receipt["source_revision_stale_since"] is None
    assert receipt["entries_queued"] == ["222222.KS"] or receipt["entries_executed"]


@pytest.mark.parametrize("mode, ticks", [("kis_vts", False), ("shadow", True)])
def test_stale_source_never_runs_a_broker_facing_lane(tmp_path, monkeypatch, capsys, mode, ticks):
    import os
    import sys
    from tradingagents import local_automation as local
    from tradingagents.execution import prism_autotrader

    # main() exports several process-wide settings; keep them out of other tests.
    monkeypatch.setattr(os, "environ", os.environ.copy())
    state, archive = tmp_path / "state", tmp_path / "archive"
    atomic_write_json(state / "autotrader" / "enabled.json", {"mode": mode, "enabled": True})
    calls = []
    monkeypatch.setattr(prism_autotrader, "run_autotrader_tick",
                        lambda *a, **k: calls.append(mode) or {"status": "TICKED", "mode": mode})
    monkeypatch.setattr("tradingagents.execution.autotrader_dashboard.publish_autotrader_dashboard",
                        lambda *a, **k: None)
    monkeypatch.setenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "2026-12-01T01:00:00+00:00")
    monkeypatch.setattr(sys, "argv", ["local_automation", "autotrader", "--archive-dir", str(archive),
                                      "--state-dir", str(state), "--runtime-dir", str(tmp_path / "rt")])
    assert local.main() == 0
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert bool(calls) is ticks
    assert (out["status"] == "TICKED") is ticks
    if not ticks:
        assert out["status"] == "SOURCE_REVISION_STALE_NOT_RUN"
