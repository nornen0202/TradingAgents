from contextlib import closing
from dataclasses import fields
from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.autotrader_replay import (
    VolumeBar, _instrument_snapshot, kis_bars_loader, load_replay_policy, replay_autotrader,
)
from tradingagents.execution.policy_history import policy_sha256
from tradingagents.execution.prism_autotrader import AutotraderPolicy, PrismAutoTrader, policy_payload
from tradingagents.execution.satellite_promotion import _stop_exit_share_pct
from tradingagents.research_calendar import research_sessions


SEOUL = ZoneInfo("Asia/Seoul")
DAY = date(2026, 11, 2)
FIRST = "111111"
SECOND = "222222"
HISTORY = [d for d, _, _ in research_sessions("KR", date(2026, 9, 1), DAY - timedelta(days=1))]
NORMAL = VolumeBar(10000, 10250, 9750, 10000, 1000000)
TRAIL = dict(atr_stop_multiple=2, exit_mode="breakeven_trail", breakeven_r_multiple=1, trail_atr_multiple=2)


def candidate(ticker, **kwargs):
    return dict(canonical_ticker=ticker, suggested_action_now="STARTER_NOW", stance="BULLISH",
                confidence=0.9, thesis_strength=0.9, setup_quality="COMPELLING",
                data_health={"current_price": 10000}, **kwargs)


class Lane:
    def __init__(self, root, options, candidates=None):
        self.root = root
        self.policy = AutotraderPolicy(**options)
        self.now = datetime.combine(DAY, time(9, 30), SEOUL)
        self.prices = {}
        self.bars = dict.fromkeys(HISTORY, NORMAL)
        self.kind = "STOCK"
        self.report(candidates or [candidate(FIRST)])
        self.restart()

    def report(self, candidates):
        published = self.now - timedelta(minutes=30)
        run = self.root / "runs" / "2026" / f"{published:%Y%m%dT%H%M%S}_kr_full"
        atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                                             "finished_at": published.isoformat()})
        atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json",
                          {"batch_metrics": {"market_regime": "constructive"}, "candidates": candidates})

    def restart(self):
        self.trader = PrismAutoTrader(self.root, self.root / "state", policy=self.policy, clock=lambda: self.now,
                                      quote_loader=lambda m, t, at: self.prices.get(t, 10000),
                                      session_resolver=lambda **kw: {"is_open": True, "phase": "regular"},
                                      bars_loader=lambda *args: self.bars, instrument_loader=lambda *args: self.kind)

    def tick(self, price=None, day=None):
        if day:
            self.now = datetime.combine(day, time(9, 30), SEOUL)
        if price is not None:
            self.prices[FIRST] = price
        return self.trader.tick_market("KR")

    def rows(self, table):
        with closing(sqlite3.connect(self.trader.db_path)) as db:
            db.row_factory = sqlite3.Row
            return list(map(dict, db.execute(f"SELECT * FROM autotrader_{table}")))


@pytest.mark.parametrize("options,price,reason", [
    ({"max_stop_distance_pct": 5}, 10000, "STOP_TOO_WIDE"),
    ({"sizing_mode": "risk", "risk_per_trade_pct": 0.000001}, 10000, "RISK_BUDGET_UNDER_ONE_SHARE"),
    ({"buy_max_premium_pct": 1, "entry_order": "buy_matrix_total"}, 10101, "CHASE_LIMIT"),
    ({"earnings_blackout_before": 1}, 10000, "EARNINGS_BLACKOUT"),
])
def test_entry_skip_evidence(tmp_path, options, price, reason):
    lane = Lane(tmp_path, options, [candidate(FIRST, event_guard={"earnings_date": "2026-11-03"})])
    for _ in range(2):
        assert not lane.tick(price)["entries_executed"]
    skip, = lane.rows("entry_skips")
    assert (skip["reason"], skip["session_date"], skip["ticker"]) == (reason, DAY.isoformat(), FIRST)
    assert skip["intent_id"] == lane.rows("pending_entries")[0]["intent_id"]


@pytest.mark.parametrize("kind,change,detail", [
    (None, None, "UNCLASSIFIED"), ("ETN", None, "ETN"), ("LEVERAGED", None, "LEVERAGED"),
    ("ETF", None, "ETF_NOT_ALLOWLISTED"), ("STOCK", "volume", "LIQUIDITY_UNKNOWN"),
    ("STOCK", "thin", "LIQUIDITY_BELOW_MIN"),
])
def test_universe_and_liquidity_skips(tmp_path, kind, change, detail):
    lane = Lane(tmp_path, {"universe_filter": "satellite_v1", "min_avg_daily_value_kr": 10000000000})
    lane.kind = kind
    if change:
        lane.bars[max(HISTORY)] = VolumeBar(10000, 10250, 9750, 10000, None if change == "volume" else 0)
    assert not lane.tick()["entries_executed"]
    skipped, = lane.rows("entry_skips")
    assert (skipped["reason"], skipped["detail"]) == ("UNIVERSE_EXCLUDED", detail)


@pytest.mark.parametrize("stale", [True, False])
def test_atr_requires_15_completed_bars_ending_last_session(tmp_path, stale):
    lane = Lane(tmp_path, {"atr_stop_multiple": 2})
    lane.bars = dict.fromkeys(HISTORY[:-1] if stale else HISTORY[-14:], NORMAL)
    lane.bars[DAY] = NORMAL
    assert not lane.tick()["entries_executed"]
    assert lane.rows("entry_skips")[0]["reason"] == "ATR_UNAVAILABLE"


def test_risk_fill_floors_and_bypasses_slot_sizing(tmp_path):
    lane = Lane(tmp_path, {"sizing_mode": "risk", "risk_per_trade_pct": 10, "max_symbol_weight_pct": 20,
                           "one_share_nav_ceiling": 0, "atr_stop_multiple": 2})
    lane.bars[DAY] = VolumeBar(10000, 99999, 1, 10000, 0)
    assert lane.tick()["entries_executed"][0]["quantity"] == 199
    pos, = lane.rows("positions")
    assert pos["initial_stop"] == pytest.approx(9005) and pos["risk_budget_at_entry"] == 1000000
    assert not lane.tick(9200)["exits_executed"]  # Below the old absolute loss limit.
    assert lane.tick(8900)["exits_executed"]


@pytest.mark.parametrize("fill", [9900, 10100])
def test_deferred_risk_fill_uses_effective_execution_price(tmp_path, monkeypatch, fill):
    lane = Lane(tmp_path, {"sizing_mode": "risk", "risk_per_trade_pct": .5})
    monkeypatch.setattr(lane.trader, "_defer_shadow_buys", lambda at: True)
    monkeypatch.setattr(lane.trader, "_shadow_fill", lambda ticker, side, price, at: (fill, at + timedelta(minutes=1)))
    lane.tick()
    pos, = lane.rows("positions")
    entry = fill * 1.0005
    assert pos["quantity"] == int(50000 / (entry - 9400 * .99))
    assert pos["buy_price"] == entry and pos["risk_budget_at_entry"] == 50000


def test_matrix_order_daily_fills_and_local_date_after_close(tmp_path):
    ordered = [candidate("333333"), candidate(SECOND, buy_matrix={"total_score": 70}),
               candidate(FIRST, buy_matrix={"total_score": 80})]
    lane = Lane(tmp_path, {"entry_order": "buy_matrix_total", "max_daily_new_buys": 1}, ordered)
    assert [r["ticker"] for r in lane.tick()["entries_executed"]] == [FIRST]
    lane.restart()
    assert lane.tick(11500)["exits_executed"] and not lane.rows("positions")
    assert [(r["ticker"], r["reason"]) for r in lane.rows("entry_skips") if r["reason"] == "DAILY_BUY_LIMIT"] == [
        (SECOND, "DAILY_BUY_LIMIT"), ("333333", "DAILY_BUY_LIMIT")]
    lane.now += timedelta(days=1)
    lane.report(ordered[0:2])
    assert [r["ticker"] for r in lane.tick()["entries_executed"]] == [SECOND]


def test_daily_limit_follows_us_session_across_kst_midnight(tmp_path):
    at = datetime(2026, 11, 2, 23, 30, tzinfo=SEOUL)
    reported = at - timedelta(hours=1)
    run = tmp_path / "runs" / "2026" / "20261102T130000_us_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "US"},
                                        "finished_at": reported.isoformat()})
    candidates = [candidate(t) | {"data_health": {"current_price": 100}} for t in ("AAPL", "MSFT")]
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json",
                      {"batch_metrics": {"market_regime": "constructive"}, "candidates": candidates})
    trader = PrismAutoTrader(tmp_path, tmp_path / "state", policy=AutotraderPolicy(max_daily_new_buys=1),
                             clock=lambda: at, session_resolver=lambda **_: {"is_open": True, "phase": "regular"},
                             quote_loader=lambda m, t, now: 115 if t == "AAPL" and now.day == 3 else 100)
    assert trader.tick_market("US")["entries_executed"][0]["ticker"] == "AAPL"
    at += timedelta(hours=2)
    tick = trader.tick_market("US")
    assert tick["exits_executed"] and not tick["entries_executed"]
    with closing(sqlite3.connect(trader.db_path)) as db:
        assert db.execute("SELECT session_date, ticker FROM autotrader_entry_skips WHERE reason='DAILY_BUY_LIMIT'").fetchall() == [
            ("2026-11-02", "MSFT")]


@pytest.mark.parametrize("armed,reason", [(False, "INITIAL_STOP"), (True, "BREAKEVEN_STOP")])
def test_distinct_stops_across_restart(tmp_path, armed, reason):
    lane = Lane(tmp_path, TRAIL)
    lane.tick()
    if armed:
        assert not lane.tick(13500)["exits_executed"]
        pos, = lane.rows("positions")
        assert pos["runner_active"] == pos["target_price"] == 0 and pos["breakeven_armed"]
    lane.restart()
    assert lane.tick(8900)["exits_executed"][0]["reason"] == reason
    assert lane.rows("trades")[0]["gapped_below_stop"] == 1


def test_trail_uses_completed_closes_and_never_lowers(tmp_path):
    lane = Lane(tmp_path, TRAIL)
    lane.tick()
    lane.bars[DAY] = VolumeBar(10000, 13000, 10000, 13000, 1000)
    lane.tick(13500)
    assert lane.rows("positions")[0]["stop_loss"] == 10005
    lane.tick(13200, DAY + timedelta(days=1))
    stop = lane.rows("positions")[0]["stop_loss"]
    assert stop == pytest.approx(13000 - 2 * (500 * 13 + 3000) / 14)
    # As volatility grows, the computed trail drops. Then a session bar goes missing.
    lane.bars[DAY + timedelta(days=1)] = VolumeBar(13000, 25000, 5000, 12000, 1000)
    for offset in (2, 3):
        lane.restart()
        assert not lane.tick(12800, DAY + timedelta(days=offset))["exits_executed"]
        assert lane.rows("positions")[0]["stop_loss"] == stop
    assert lane.tick(stop)["exits_executed"][0]["reason"] == "TRAILING_STOP"
    assert lane.rows("trades")[0]["gapped_below_stop"] == 0


@pytest.mark.parametrize("risk,offset,fragment", [("EXIT", 0, "AI"), ("NONE", 30, "시간청산")])
def test_trailing_policy_keeps_other_exits(tmp_path, risk, offset, fragment):
    lane = Lane(tmp_path, TRAIL)
    lane.tick()
    lane.now += timedelta(days=offset, minutes=31)
    lane.report([candidate(FIRST, risk_action=risk)])
    assert fragment in lane.tick(9800)["exits_executed"][0]["reason"]


def test_policy_validation_and_canonical_serialization(tmp_path):
    old = policy_payload(AutotraderPolicy())
    defaults = {f.name: f.default for f in fields(AutotraderPolicy)}
    enabled = tmp_path / "enabled.json"
    atomic_write_json(enabled, old)
    frozen = policy_sha256(enabled)
    atomic_write_json(enabled, defaults)
    assert policy_sha256(enabled) == frozen
    for f in defaults.keys() - old.keys():
        with pytest.raises(ValueError):
            AutotraderPolicy(**{f: "invalid"})
    for opts in ({"max_daily_new_buys": 1.5}, {"risk_per_trade_pct": float("nan")},
                 {"min_avg_daily_value_kr": -1}, {"sizing_mode": "risk"}, {"exit_mode": "breakeven_trail"}):
        with pytest.raises(ValueError):
            AutotraderPolicy(**opts)
    for mode in ("kis_vts", "kis_live"):
        for f in defaults.keys() - old.keys():
            options = dict(sizing_mode="risk", risk_per_trade_pct=1, **TRAIL) if f in {
                "sizing_mode", "exit_mode"} else {f: {"universe_filter": "satellite_v1",
                "entry_order": "buy_matrix_total"}.get(f, 1)}
            with pytest.raises(ValueError, match="shadow"):
                AutotraderPolicy(mode=mode, **options)
    atomic_write_json(enabled, old | {"max_daily_new_buys": 3})
    assert policy_sha256(enabled) != frozen
    assert policy_payload(load_replay_policy(tmp_path)[0]) == old | {"max_daily_new_buys": 3}


def test_signal_funnel_accepts_legacy_complete_policy():
    from tradingagents.eval.signal_funnel_audit import trace_execution
    frozen = json.loads((Path(__file__).parents[1] / "fixtures" / "r5_default_golden.json").read_bytes())
    stored = frozen["replay"]["policy"] | {"live_orders_confirmed": False}
    seen = datetime.combine(DAY, time(9), SEOUL)
    snapshot = dict(decision_key="report", candidate=candidate(FIRST), contract={"type": "archived"},
                    original_decision_finished_at=seen, candidate_available_at=seen, opportunity_at=seen,
                    expires_at=seen + timedelta(hours=1), lineage_verified=True,
                    gate_inputs=dict(policy=stored, current_price=10000, regime="constructive", slots_used=0,
                                     max_slots=10, same_sector_count=0, max_same_sector=3))
    assert trace_execution(snapshot)["stages"]["buy_gate"] == "PASS"
    del stored["fee_bps"]
    assert "POLICY_OR_REFERENCE_PRICE_UNVERIFIED" in trace_execution(snapshot)["reasons"]


@pytest.mark.parametrize("market", ["KR", "US"])
def test_november_l1_replay_from_enabled_json(tmp_path, market):
    spec = json.loads((Path(__file__).parents[2] / "Docs/prereg/lane_prereg_v1.json").read_bytes())["shared_execution"]
    policy = dict(**TRAIL, sizing_mode="risk", risk_per_trade_pct=spec["risk_per_trade_pct_of_lane_nav"],
                  max_stop_distance_pct=12, max_symbol_weight_pct=20, buy_max_premium_pct=1,
                  max_daily_new_buys=3, universe_filter="satellite_v1", min_avg_daily_value_kr=5000000000,
                  min_avg_daily_value_us=20000000, earnings_blackout_before=2, earnings_blackout_after=1,
                  entry_order="buy_matrix_total", kr_initial_capital=20000000, us_initial_capital=100000)
    enabled = tmp_path / "lane" / "enabled.json"
    atomic_write_json(enabled, policy)
    loaded, source = load_replay_policy(enabled.parent)
    sessions = research_sessions(market, DAY, date(2026, 11, 30))
    first, second = (FIRST, SECOND) if market == "KR" else ("AAPL", "MSFT")
    price = 10000 if market == "KR" else 100
    issued = sessions[0][1] - timedelta(hours=1)
    archive = tmp_path / "archive"
    run = archive / "runs" / "2026" / f"{issued:%Y%m%dT%H%M%S}_{market.lower()}_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": market},
                                        "finished_at": issued.isoformat()})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [candidate(t) | {"data_health": {"current_price": price}} for t in (first, second)]})
    days = research_sessions(market, date(2026, 9, 1), sessions[-1][0])
    normal = VolumeBar(price, price*1.025, price*.975, price, 1000000)
    entry = price * 1.0005
    stop = entry - price * .10
    bars = {d: normal for d, _, _ in days}
    gap = VolumeBar(price*.80, price*.82, price*.75, price*.78, 1000000)
    at_stop = VolumeBar(stop*.9999, stop, stop*.99, stop*.995, 1000000)
    def prices(_market, ticker, start, end):
        # Deliberately include the entire panel: the engine enforces its own history cutoff.
        return bars | {sessions[1][0]: gap if ticker == first else at_stop}

    snapshot = tmp_path / "instruments.json"
    atomic_write_json(snapshot, {"market": market, "as_of": DAY.isoformat(), "instruments": {first: "STOCK", second: "STOCK"}})
    with pytest.raises(ValueError, match="predate"):
        _instrument_snapshot(snapshot, market, DAY)
    atomic_write_json(snapshot, {"market": market, "as_of": "2026-10-30", "instruments": {first: "STOCK", second: "STOCK"}})
    result = replay_autotrader(archive, market, DAY, sessions[-1][0], sessions=sessions, policy=loaded,
                               policy_source=source, bars_loader=prices, instrument_loader=_instrument_snapshot(snapshot, market, DAY),
                               work_dir=tmp_path / "replay")
    assert result["experiment_manifest"]["policy_sha256"] == policy_sha256(enabled)
    assert len(result["equity_curve"]) == len(sessions)
    trades = {r["ticker"]: r for r in result["trades"]}
    trade = trades[first]
    budget = 100000 if market == "KR" else 500
    buffer = .01 if market == "KR" else .005
    assert trade["risk_budget_at_entry"] == budget and trade["initial_stop"] == pytest.approx(stop)
    assert trade["quantity"] == int(budget / (entry - stop * (1-buffer)))
    breaches = [r for r in trades.values() if -r["net_pnl"] > 1.5 * r["risk_budget_at_entry"]]
    assert [r["ticker"] for r in breaches] == [first] and trade["gapped_below_stop"]
    assert trades[second]["net_pnl"] < 0
    assert {"EARNINGS_DATE_UNKNOWN"} <= {r["reason"] for r in result["entry_skips"]}


def test_kis_lane_bars_keep_missing_volume_and_drop_unverifiable_dates():
    from unittest.mock import Mock
    client = Mock()
    valid = dict(stck_bsop_date="20261102", stck_oprc="100", stck_clpr="101", stck_hgpr="102", stck_lwpr="98")
    rows = [valid, valid | {"stck_bsop_date": "invalid"}, valid | {"stck_bsop_date": "20261103"},
            {k: v for k, v in valid.items() if k != "stck_bsop_date"}]
    client.domestic_daily_itemchartprice_with_headers.return_value = {"output2": rows}, {}
    load = kis_bars_loader(client, require_volume=False)
    assert load("KR", FIRST, DAY, DAY) == {DAY: VolumeBar(100, 102, 98, 101, None)}
    client.domestic_daily_itemchartprice_with_headers.return_value = {}, {}
    assert load("KR", FIRST, DAY, DAY) == {}


def test_default_does_not_request_lane_inputs_or_create_lane_files(tmp_path):
    lane = Lane(tmp_path, {})
    def unexpected(*args):
        pytest.fail("default policy requested lane inputs")
    lane.trader._bars_loader = lane.trader.instrument_loader = lane.trader.earnings_loader = unexpected
    assert lane.tick()["entries_executed"]
    assert {p.name for p in tmp_path.rglob("*") if p.is_file()} == {
        "run.json", "portfolio_candidates.json", "autotrader.sqlite", "autotrader-kr.lock", "autotrader-kr-status.json"}


def test_promotion_gate_reads_lane_exit_reasons():
    reasons = ("INITIAL_STOP", "BREAKEVEN_STOP", "TRAILING_STOP", "손절가 도달 (9,000.00)")
    record = SimpleNamespace(trade_exit_reasons=reasons, trade_notionals=(1,) * 4, trades_complete=True)
    assert _stop_exit_share_pct(record) == 50


def test_instrument_answer_is_asked_once_per_name(tmp_path):
    lane = Lane(tmp_path, {"universe_filter": "satellite_v1"})
    answers = [None, "ETN", "STOCK"]
    lane.trader.instrument_loader = lambda *args: answers.pop(0)
    for _ in range(3):
        assert not lane.tick()["entries_executed"]
    assert answers == ["STOCK"]
