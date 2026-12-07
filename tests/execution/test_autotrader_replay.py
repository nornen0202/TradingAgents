from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution import autotrader_replay, prism_autotrader
from tradingagents.execution.autotrader_replay import Bar, replay_autotrader, write_replay_report
from tradingagents.execution.autotrading_readiness import Inputs, _read_ledger, _trades_in_period, trade_reconciliation
from tradingagents.execution.prism_autotrader import AutotraderPolicy, PrismAutoTrader, initialize_autotrader_db

SEOUL = ZoneInfo("Asia/Seoul")
DAYS = [date(2026, 11, 23), date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 26)]
SESSIONS = [(d, datetime(d.year, d.month, d.day, 9, 0, tzinfo=SEOUL), datetime(d.year, d.month, d.day, 15, 30, tzinfo=SEOUL))
            for d in DAYS]


def _run(archive, finished, tickers, *, overlay_source=None):
    run = archive / "runs" / "2026" / f"{finished:%Y%m%dT%H%M%S}_kr_full"
    manifest = {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                "finished_at": finished.isoformat()}
    if overlay_source:
        manifest["settings"]["run_mode"] = "overlay_only"
        manifest["overlay_source_run_id"] = overlay_source
    atomic_write_json(run / "run.json", manifest)
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{
            "canonical_ticker": ticker, "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
            "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
            "position_metrics": {"current_price": price, "currency": "KRW"}, "data_health": {},
        } for ticker, price in tickers.items()],
    })
    return run.name


def _loader(table):
    def load(market, ticker, start, end):
        return {d: b for d, b in table.get(ticker, {}).items() if start <= d <= end}
    return load


@pytest.fixture
def archive(tmp_path):
    root = tmp_path / "archive"
    # Report published after the 11-20 close: entries fill at the next open.
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), {"111111": 10_000.0, "222222": 10_000.0})
    # A different market's run and a run outside the range are ignored.
    us = root / "runs" / "2026" / "20261122T000000_us_full"
    atomic_write_json(us / "run.json", {"run_id": us.name, "status": "success", "settings": {"market": "US"},
                                        "finished_at": "2026-11-22T00:00:00+00:00"})
    atomic_write_json(us / "portfolio-private" / "portfolio_candidates.json", {"candidates": []})
    return root


def test_replay_uses_live_rules_for_fills_stops_targets_and_costs(archive):
    winner = {DAYS[0]: Bar(10_050, 10_300, 10_000, 10_200), DAYS[1]: Bar(10_300, 12_000, 10_250, 11_900),
              DAYS[2]: Bar(11_900, 12_100, 11_800, 12_000), DAYS[3]: Bar(12_000, 12_100, 11_900, 12_000)}
    loser = {DAYS[0]: Bar(10_000, 10_100, 9_950, 10_000), DAYS[1]: Bar(9_900, 9_950, 8_800, 9_000),
             DAYS[2]: Bar(9_000, 9_100, 8_900, 9_000), DAYS[3]: Bar(9_000, 9_100, 8_900, 9_000)}
    bench = {d: Bar(100 + i, 101 + i, 99 + i, 100.5 + i) for i, d in enumerate(DAYS)}
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": winner, "222222": loser, "069500": bench}),
                                policy=AutotraderPolicy(default_stop_loss_pct=5.0, default_target_profit_pct=12.0))
    assert summary["source_runs"] == 1
    trades = {t["ticker"]: t for t in summary["trades"]}
    assert set(trades) == {"111111", "222222"}
    # Filled at the 11-23 open with slippage, not at the report price.
    assert trades["111111"]["buy_price"] == pytest.approx(10_050 * 1.0005)
    assert trades["111111"]["return_pct"] > 10
    # The stop is taken at the intraday low (pessimistic), with fees and KR tax.
    assert trades["222222"]["sell_price"] == pytest.approx(8_800 * 0.9995)
    assert trades["222222"]["return_pct"] < -10
    assert summary["costs_paid"] > 0
    assert summary["closed_trades"] == 2 and summary["win_rate_pct"] == 50.0
    assert summary["benchmark"]["ticker"] == "069500"
    assert summary["benchmark"]["total_return_pct"] == pytest.approx((103.5 / 100 - 1) * 100, abs=1e-3)
    assert len(summary["equity_curve"]) == 4 and summary["max_drawdown_pct"] <= 0
    assert summary["mfe_measurement"] == {"method": "daily_sampled_lower_bound", "is_lower_bound": True,
                                          "observed_prices": ["open", "low", "target_if_reached", "close"]}


def test_replay_reconciles_shadow_fills_after_restart(tmp_path, monkeypatch):
    archive = tmp_path / "archive"
    day, opened, closed = SESSIONS[0]
    ticker = "111111"
    original_run = _run(archive, opened - timedelta(hours=2), {ticker: 10_000})
    overlay_run = _run(archive, opened - timedelta(hours=1), {ticker: 10_000}, overlay_source=original_run)
    policy = AutotraderPolicy(default_stop_loss_pct=5)
    summary = replay_autotrader(
        archive, "KR", day, day, sessions=SESSIONS[:1], policy=policy, work_dir=tmp_path / "replay",
        bars_loader=_loader({ticker: {day: Bar(10_050, 10_050, 8_803.14159, 9_000)}}),
    )
    replay_trade, = summary["trades"]

    clock = {"now": opened + timedelta(minutes=1), "price": 10_050}

    def quote_loader(_market, _ticker, checked_at):
        clock["now"] = checked_at + timedelta(seconds=65)
        return clock["price"]

    monkeypatch.setattr(prism_autotrader, "_default_quote_loader", quote_loader)
    trader_options = {
        "policy": policy, "clock": lambda: clock["now"],
        "session_resolver": lambda **_: {"is_open": True, "phase": "regular"},
    }
    trader = PrismAutoTrader(archive, tmp_path / "state", **trader_options)
    assert len(trader.tick_market("KR")["entries_executed"]) == 1
    clock.update(now=opened + (closed - opened) / 2, price=8_803.14159)
    trader = PrismAutoTrader(archive, tmp_path / "state", **trader_options)
    assert len(trader.tick_market("KR")["exits_executed"]) == 1

    ledger = _read_ledger(Inputs(), trader.db_path, "KR")
    shadow_trade, = ledger.trades
    assert replay_trade["source_run_id"] == shadow_trade["source_run_id"] == overlay_run
    assert replay_trade["original_decision_id"] == shadow_trade["original_decision_id"] == f"{original_run}:{ticker}"
    assert replay_trade["intent_id"] == shadow_trade["reconcile_key"]
    order_key = f"SELL|KR|shadow|{ticker}|{shadow_trade['opened_at']}|{day.isoformat()}"
    assert shadow_trade["intent_id"] == sha256(order_key.encode()).hexdigest()[:32]
    buy, sell, quantity = (replay_trade[key] for key in ("buy_price", "sell_price", "quantity"))
    assert replay_trade["fee"] == pytest.approx((buy + sell) * quantity * 0.0005, abs=0.0001)
    assert replay_trade["tax"] == pytest.approx(sell * quantity * 0.002, abs=0.0001)
    assert replay_trade["slippage"] == pytest.approx((10_050 + 8_803.14159) * quantity * 0.0005, abs=0.0001)
    assert replay_trade["fill_price_evidence"] == {
        "entry": {"source": "REPLAY_DAILY_OPEN", "observed_at": opened.isoformat()},
        "exit": {"source": "REPLAY_DAILY_LOW_UNVERIFIED_TIME", "observed_at": None},
    }
    assert shadow_trade["fill_price_evidence"] == {
        "entry": {"source": "KIS_MINUTE_CLOSE", "observed_at": (opened + timedelta(seconds=125)).isoformat()},
        "exit": {"source": "KIS_MINUTE_CLOSE", "observed_at": clock["now"].isoformat()},
    }
    period = {"first": day, "last": day, "cutoff": closed, "zone": SEOUL}
    shadow, invalid_shadow = _trades_in_period(ledger.trades, **period)
    replay, invalid_replay = _trades_in_period([replay_trade], **period)
    assert invalid_shadow == invalid_replay == 0
    result = trade_reconciliation(shadow, replay, market="KR", zone=SEOUL)
    assert result["status"] == "UNKNOWN"
    assert result["rows"][0]["match_method"] == "RECONCILE_KEY"
    assert result["rows"][0]["missing_fields"] == "fill_price_evidence"
    assert trade_reconciliation(shadow * 2, replay, market="KR", zone=SEOUL)["counts"] == {"AMBIGUOUS": 3}


def test_shadow_ledger_migration_preserves_old_rows(tmp_path):
    path = tmp_path / "paper" / "autotrader.sqlite"
    initialize_autotrader_db(path)
    trade_columns = ("fee", "tax", "slippage", "price_evidence", "original_decision_id", "reconcile_key")
    position_columns = ("entry_slippage", "entry_price_evidence", "original_decision_id")
    with closing(sqlite3.connect(path)) as db, db:
        for table, columns in (("autotrader_trades", trade_columns), ("autotrader_positions", position_columns)):
            for column in columns:
                db.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
        db.execute(
            "INSERT INTO autotrader_trades "
            "(intent_id, market, ticker, mode, quantity, buy_price, sell_price, fee_and_tax, net_pnl, "
            "return_pct, slot_fraction, holding_days, exit_reason, opened_at, closed_at) "
            "VALUES ('legacy', 'KR', '111111', 'shadow', 1, 100, 110, 0, 10, 10, 1, 0, 'TARGET', ?, ?)",
            tuple(at.isoformat() for at in SESSIONS[0][1:]),
        )
    initialize_autotrader_db(path)
    initialize_autotrader_db(path)
    ledger = _read_ledger(Inputs(), path, "KR")
    legacy, = ledger.trades
    assert legacy["intent_id"] == "legacy"
    assert all(legacy[column] is None for column in (*trade_columns[:3], "fill_price_evidence", *trade_columns[4:]))
    with closing(sqlite3.connect(path)) as db:
        assert set(position_columns) <= {row[1] for row in db.execute("PRAGMA table_info(autotrader_positions)")}


def test_daily_close_fill_has_no_intraday_observation_claim(tmp_path):
    day, _, closed = SESSIONS[0]
    next_day = SESSIONS[1][0]
    ticker = "111111"
    _run(tmp_path, closed - timedelta(minutes=5), {ticker: 10_000})
    summary = replay_autotrader(
        tmp_path, "KR", day, next_day, sessions=SESSIONS[:2],
        bars_loader=_loader({ticker: {day: Bar(10_000, 10_000, 10_000, 10_000),
                                      next_day: Bar(8_800, 8_900, 8_700, 8_800)}}),
    )
    row, = summary["trades"]
    assert row["opened_at"] == (closed - timedelta(minutes=1)).isoformat()
    assert row["buy_price"] == pytest.approx(10_000 * 1.0005)
    assert row["fill_price_evidence"]["entry"] == {
        "source": "REPLAY_DAILY_CLOSE_UNVERIFIED_TIME", "observed_at": None,
    }


def test_gap_above_entry_band_cancels_instead_of_chasing(archive):
    gap = {d: Bar(10_500, 10_600, 10_400, 10_500) for d in DAYS}  # +5% gap > +3% band
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": gap, "222222": gap}))
    assert summary["closed_trades"] == 0 and summary["open_positions"] == []
    assert summary["pending_entry_outcomes"].get("CANCELLED_PRICE_BAND") == 2
    assert summary["total_return_pct"] == 0.0


def test_report_is_written_in_korean(tmp_path, archive):
    flat = {d: Bar(10_000, 10_050, 9_950, 10_000) for d in DAYS}
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": flat, "222222": flat}))
    paths = write_replay_report(summary, tmp_path / "out")
    text = paths["markdown"].read_text(encoding="utf-8")
    assert "자동매매 규칙 재현 백테스트" in text and "비교 지수 069500: 가격 없음" in text
    assert "최대 유리 변동(MFE)" in text and "하한" in text
    assert json.loads(paths["json"].read_text(encoding="utf-8"))["schema"] == "tradingagents.autotrader-replay/v1"
    assert len(summary["open_positions"]) == 2  # still held at the end, marked at the last close


def test_stopped_name_is_not_bought_back_at_the_same_mid_low(tmp_path):
    root = tmp_path / "archive"
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), {"222222": 10_000.0})
    # A fresh analysis lands before the DAYS[1] mid check, while the first entry is stopped out there.
    _run(root, datetime(2026, 11, 24, 10, 30, tzinfo=SEOUL), {"222222": 8_800.0})
    loser = {DAYS[0]: Bar(10_000, 10_100, 9_950, 10_000), DAYS[1]: Bar(9_900, 9_950, 8_800, 9_000),
             DAYS[2]: Bar(9_000, 9_100, 8_900, 9_000), DAYS[3]: Bar(9_000, 9_100, 8_900, 9_000)}
    bench = {d: Bar(100, 101, 99, 100) for d in DAYS}
    summary = replay_autotrader(root, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"222222": loser, "069500": bench}),
                                policy=AutotraderPolicy(default_stop_loss_pct=5.0, default_target_profit_pct=12.0))
    assert [t["exit_reason"] for t in summary["trades"]] == ["손절가 도달 (9,500.00)"]
    # The new plan may fill later (at the close), but never at the mid-check low the name was stopped at.
    reentry = summary["open_positions"][0]
    assert not reentry["opened_at"].endswith("12:15:00+09:00")
    assert reentry["buy_price"] == pytest.approx(9_000 * 1.0005)


# --- R15: the figures a reader sees must mean what they say -------------------------------------------

def _flat_bars(price):
    return {d: Bar(price, price + 5, price - 5, price) for d in DAYS}


def test_flat_realized_pnl_days_are_not_exposure(archive):
    winner = {DAYS[0]: Bar(10_050, 10_300, 10_000, 10_200), DAYS[1]: Bar(10_300, 12_000, 10_250, 11_900),
              DAYS[2]: Bar(11_900, 12_100, 11_800, 12_000), DAYS[3]: Bar(12_000, 12_100, 11_900, 12_000)}
    bench = {d: Bar(100, 101, 99, 100) for d in DAYS}
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": winner, "222222": winner, "069500": bench}),
                                policy=AutotraderPolicy(default_stop_loss_pct=5.0, default_target_profit_pct=12.0))
    curve = [row["equity"] for row in summary["equity_curve"]]
    # Both names are sold at the day-2 close; the three sessions after that are flat but still
    # differ from the starting capital because of realised P&L, and are not exposure.
    assert summary["closed_trades"] == 2 and not summary["open_positions"]
    assert all(value != summary["initial_capital"] for value in curve)
    assert summary["sessions_with_exposure"] == 1


def test_cost_breakdown_includes_open_positions(archive):
    steady = {d: Bar(10_000, 10_050, 9_990, 10_020) for d in DAYS}
    bench = {d: Bar(100, 101, 99, 100) for d in DAYS}
    policy = AutotraderPolicy(default_stop_loss_pct=30.0, default_target_profit_pct=80.0)
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": steady, "222222": steady, "069500": bench}),
                                policy=policy)
    assert summary["closed_trades"] == 0 and summary["open_positions"]
    open_fees = sum(p["buy_price"] * p["quantity"] * policy.fee_bps / 10_000 for p in summary["open_positions"])
    assert open_fees > 0
    assert summary["costs_breakdown"]["open_positions_buy_fees"] == pytest.approx(open_fees, abs=1e-3)
    assert summary["costs_paid"] == pytest.approx(open_fees, abs=1e-3)
    assert summary["sessions_with_exposure"] >= len(DAYS) - 1


@pytest.mark.parametrize("missing, endpoint", [(DAYS[0], "start"), (DAYS[-1], "end")])
def test_benchmark_missing_endpoint_invalidates_comparison(archive, missing, endpoint):
    stock = _flat_bars(10_000)
    bench = {d: Bar(100, 101, 99, 100 + i) for i, d in enumerate(DAYS) if d != missing}
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": stock, "222222": stock, "069500": bench}))
    assert summary["benchmark"]["total_return_pct"] is None
    assert summary["benchmark"]["comparable"] is False
    assert summary["benchmark"]["path_complete"] is False
    assert summary["benchmark"]["coverage"]["missing_endpoint"] == endpoint
    assert summary["benchmark"]["coverage"]["priced_sessions"] == len(DAYS) - 1


@pytest.mark.parametrize("complete, drawdown, report_mdd", [(False, None, "미확인"), (True, -48.0, "-48.00%")])
def test_benchmark_drawdown_requires_every_requested_close(tmp_path, complete, drawdown, report_mdd):
    days = [date(2026, 11, day) for day in range(2, 7)]
    sessions = [(day, datetime(2026, 11, day.day, 9, tzinfo=SEOUL),
                 datetime(2026, 11, day.day, 15, 30, tzinfo=SEOUL)) for day in days]
    bars = {
        days[0]: Bar(100, 100, 100, 100), days[1]: Bar(100, 100, 70, 70),
        days[3]: Bar(52, 94, 52, 94), days[4]: Bar(94, 98, 94, 98),
    }
    if complete:
        bars[days[2]] = Bar(70, 70, 52, 52)
    summary = replay_autotrader(tmp_path / "archive", "KR", days[0], days[-1], sessions=sessions,
                                bars_loader=_loader({"069500": bars}))
    benchmark = summary["benchmark"]
    assert benchmark["total_return_pct"] == -2.0
    assert benchmark["comparable"] is True
    assert benchmark["path_complete"] is complete
    assert benchmark["max_drawdown_pct"] == drawdown

    paths = write_replay_report(summary, tmp_path / "reports")
    assert f"-2.00% (최대 낙폭 {report_mdd})" in paths["markdown"].read_text(encoding="utf-8")


@pytest.mark.parametrize("market, tax", [("KR", 20), ("US", 0)])
def test_default_sale_factor_preserves_stock_costs(market, tax):
    policy = AutotraderPolicy(slippage_bps=5, fee_bps=5, kr_sell_tax_bps=20)
    assert autotrader_replay._net_sale_factor(policy, market) == (1 - 5 / 10_000) * (1 - (5 + tax) / 10_000)


@pytest.mark.parametrize("bad_day", [DAYS[1], DAYS[-1]])
def test_benchmark_nonfinite_close_is_missing(bad_day):
    bars = {day: Bar(100, 100, 90, 100) for day in DAYS}
    bars[bad_day] = Bar(100, 100, 90, float("nan"))
    result = autotrader_replay._benchmark_summary(_loader({"069500": bars}), "KR", "069500", DAYS)
    assert result["path_complete"] is False
    assert result["max_drawdown_pct"] is None
    assert result["coverage"]["priced_sessions"] == len(DAYS) - 1
    assert result["total_return_pct"] == (None if bad_day == DAYS[-1] else 0)


def test_benchmark_single_session_measures_first_open_to_close():
    bars = {DAYS[0]: Bar(100, 100, 90, 90)}
    result = autotrader_replay._benchmark_summary(_loader({"069500": bars}), "KR", "069500", DAYS[:1])
    assert result["path_complete"] and result["comparable"]
    assert result["total_return_pct"] == result["max_drawdown_pct"] == -10


def test_experiment_manifest_reproduces_identical_inputs(archive):
    stock = _flat_bars(10_000)
    bench = {d: Bar(100, 101, 99, 100 + i) for i, d in enumerate(DAYS)}
    kwargs = dict(sessions=SESSIONS, bars_loader=_loader({"111111": stock, "222222": stock, "069500": bench}))
    first = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], **kwargs)
    second = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], **kwargs)
    assert first["experiment_manifest"] == second["experiment_manifest"]
    manifest = first["experiment_manifest"]
    assert len(manifest["policy_sha256"]) == 64 and len(manifest["benchmark_price_sha256"]) == 64
    assert manifest["runs"] and all(len(run["candidates_sha256"]) == 64 for run in manifest["runs"])
    assert set(manifest["price_inputs"]) >= {"111111", "222222"}
    assert first["evidence_class"] == "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY"
    # Changing any input changes the manifest, so the same label cannot hide different data.
    changed = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS, bars_loader=_loader(
        {"111111": _flat_bars(10_100), "222222": stock, "069500": bench}))
    assert changed["experiment_manifest"]["price_inputs"]["111111"] != manifest["price_inputs"]["111111"]
    other_policy = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], policy=AutotraderPolicy(max_slots=3, max_same_sector=2), **kwargs)
    assert other_policy["experiment_manifest"]["policy_sha256"] != manifest["policy_sha256"]


def test_experiment_manifest_gets_revision_from_the_source_checkout(archive, tmp_path, monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_SHA", raising=False)
    root = Path(autotrader_replay.__file__).resolve().parents[2]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=root).strip())
    monkeypatch.chdir(tmp_path)
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[0], sessions=SESSIONS[:1], bars_loader=_loader({}))
    manifest = summary["experiment_manifest"]
    assert manifest["code_revision"] == head and manifest["code_revision_dirty"] is dirty
    assert manifest["code_revision_reason"] is None
    assert len(manifest["sessions_sha256"]) == 64


def test_revision_failure_reasons_and_environment_override(monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_SHA", raising=False)

    def unavailable(*args, **kwargs):
        raise FileNotFoundError("git unavailable")

    monkeypatch.setattr(autotrader_replay.subprocess, "run", unavailable)
    revision = autotrader_replay._code_revision()
    assert revision["code_revision"] == "unknown" and revision["code_revision_dirty"] is None
    assert "git rev-parse" in revision["code_revision_reason"] and "git status" in revision["code_revision_reason"]
    monkeypatch.setenv("TRADINGAGENTS_SOURCE_SHA", "a" * 40)
    assert autotrader_replay._code_revision()["code_revision"] == "a" * 40
