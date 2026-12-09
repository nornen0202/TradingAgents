from collections import Counter
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.autotrader_replay import VolumeBar
from tradingagents.execution.lane_prereg import DEFAULT_PREREG, read_preregistration
from tradingagents.execution.lane_shadow import LaneShadow, LaneTrader, main
from tradingagents.execution.lane_shadow_controls import seeded_pick
from tradingagents.execution.lane_shadow_page import comparison_payload
from tradingagents.execution.lane_shadow_storage import LanePaths, MarketSnapshot, ledger, nav_rows
from tradingagents.execution.lane_shadow_verdict import calculate_verdict, circular_lower_bound
from tradingagents.execution.paper_quotes import ReadOnlyPaperQuotes
from tradingagents.execution.paper_performance import build_public_paper_performance
from tradingagents.execution.policy_history import execution_policy_hash, policy_sha256
from tradingagents.execution.prism_autotrader import AutotraderPolicy, PrismAutoTrader, initialize_autotrader_db
from tradingagents.portfolio.kis import KisClient
from tradingagents.research_calendar import research_sessions

DAY = date(2026, 11, 2)
UTC = timezone.utc


def sessions(market, start, end):
    opening, closing = (time(0), time(6, 30)) if market == "KR" else (time(14), time(21))
    return [(d, datetime.combine(d, opening, UTC), datetime.combine(d, closing, UTC))
            for index in range((end - start).days + 1)
            if (d := start + timedelta(days=index)).weekday() < 5]


def candidate(ticker, sector="Technology", *, chosen=True, price=100):
    return {"canonical_ticker": ticker, "sector": sector, "stance": "BULLISH" if chosen else "NEUTRAL",
            "suggested_action_now": "STARTER_NOW" if chosen else "WAIT", "confidence": 0.9,
            "thesis_strength": 0.9, "setup_quality": "COMPELLING", "data_health": {"current_price": price},
            "buy_matrix": {"total_score": 90 if chosen else 70}}


class Scenario:
    def __init__(self, root):
        self.archive = root / "archive"
        self.state = root / "state"
        self.operating = self.state / "autotrader"
        self.enabled = self.operating / "enabled.json"
        self.operating_db = self.archive / "paper" / "autotrader.sqlite"
        initialize_autotrader_db(self.operating_db)
        atomic_write_json(self.enabled, {"mode": "shadow", "telegram_enabled": True, "fee_bps": 8})
        (self.operating / "HALT").write_text("operating kill switch", encoding="utf8")
        (self.operating / "policy-history.json").write_text('{"changes":[]}', encoding="utf8")
        self.now = datetime.combine(DAY, time(16), UTC)
        self.prices = {"AAA": 100, "BBB": 100, "SPY": 500, "111111": 10000, "069500": 45000}
        self.sectors = {}
        self.quote_calls, self.bar_calls, self.instrument_calls = Counter(), Counter(), Counter()
        self.closes_missing = set()
        self.report("US", [candidate("AAA"), candidate("BBB", chosen=False)])
        self.shadow = self.new_shadow()

    def new_shadow(self, **kwargs):
        kwargs.setdefault("sectors", lambda market, ticker: self.sectors.get(ticker))
        return LaneShadow(self.archive, self.state, clock=lambda: self.now, sessions=sessions,
                          quotes=self.quote, bars=self.bars, instruments=self.instrument, **kwargs)

    def report(self, market, candidates, model="fixture-v1"):
        finished = self.now - timedelta(minutes=10)
        location = self.archive / "runs" / "2026" / f"{finished:%Y%m%dT%H%M%S}_{market.lower()}_full"
        atomic_write_json(location / "run.json", {
            "run_id": location.name, "status": "success", "finished_at": finished.isoformat(),
            "settings": {"market": market, "deep_model": model},
        })
        atomic_write_json(location / "portfolio-private" / "portfolio_candidates.json", {
            "batch_metrics": {"market_regime": "constructive"}, "candidates": candidates,
        })

    def quote(self, market, ticker, now):
        self.quote_calls[market, ticker, now] += 1
        return self.prices.get(ticker)

    def instrument(self, market, ticker):
        self.instrument_calls[market, ticker] += 1
        return "STOCK"

    def bars(self, market, ticker, start, end):
        self.bar_calls[market, ticker, end] += 1
        reference = 10_000 if market == "KR" else 100
        days = [d for d, _, _ in research_sessions(market, start, end + timedelta(days=10))]
        result = {}
        for d in days:
            if d >= DAY and ticker in self.closes_missing:
                continue
            close = (self.prices.get(ticker) or reference) if d >= DAY else reference * 1.002 ** ((d - DAY).days)
            result[d] = VolumeBar(close, close * 1.01, close * .99, close, 10_000_000)
        # The provider is deliberately over-inclusive and leaks an undated row.
        result[None] = VolumeBar(1, 1, 1, 1, 1)
        return result

    def db(self, lane, market="US"):
        return self.shadow.paths.lane(lane, market, 1) / "autotrader.sqlite"

    def rows(self, lane, sql, market="US"):
        with ledger(self.db(lane, market)) as conn:
            return [dict(row) for row in conn.execute(sql)]


def test_preregistration_maps_all_policies_and_rejects_unknown_or_missing_keys(tmp_path):
    prereg = read_preregistration()
    policies = prereg.policies(AutotraderPolicy(fee_bps=17, kr_initial_capital=100, telegram_enabled=True))
    assert policies["L0"].kr_initial_capital == 20_000_000
    assert policies["L0"].telegram_enabled is False
    base = policies["L1"]
    assert (base.fee_bps, base.risk_per_trade_pct, base.atr_stop_multiple, base.trail_atr_multiple) == (17, .5, 2, 2)
    assert (base.max_daily_new_buys, base.earnings_blackout_before, base.min_avg_daily_value_us) == (3, 2, 20_000_000)
    assert policies["L2"] == replace(base, entry_mode="rules_only")
    assert policies["L3"] == replace(base, entry_mode="rules_llm_veto")
    assert policies["regime"] == replace(base, exposure_mode="live")
    assert prereg.index_etfs == {"KR": "069500", "US": "SPY"}
    assert list(prereg.seeds) == list(range(20261208, 20261308))
    assert policies["L4"] == policies["L5"] == base
    definitions = prereg.definitions(AutotraderPolicy(), "US")
    assert {lane: definition["sector_source"] for lane, definition in definitions.items()
            if "sector_source" in definition} == dict.fromkeys(("L1", "L2", "L3", "L5", "regime"), "kis_industry")
    path = tmp_path / "prereg.json"
    for mutation in ("unknown", "missing"):
        values = json.loads(prereg.raw)
        if mutation == "unknown":
            values["shared_execution"]["new_key"] = 1
        else:
            del values["shared_execution"]["virtual_capital"]["KR_krw"]
        atomic_write_json(path, values)
        with pytest.raises(ValueError, match=mutation):
            read_preregistration(path)


@pytest.mark.parametrize("lane,field", [
    (name, field) for name in ("L0", "L1", "L2", "L3", "L4", "L5")
    for field in ("role", "entry" if name in {"L1", "L2", "L3"} else "definition")
])
def test_preregistration_rejects_changed_lane_text(lane, field):
    values = json.loads(DEFAULT_PREREG.read_bytes())
    original = values["lanes"][lane][field]
    head, separator, tail = original.partition(" ")
    values["lanes"][lane][field] = head + " altered" + separator + tail
    with pytest.raises(ValueError, match=f"{lane} {field}"):
        read_preregistration(raw=json.dumps(values).encode())


def test_lane_paths_refuse_operating_locations_and_hard_link(tmp_path):
    scenario = Scenario(tmp_path)
    for path in (scenario.operating, scenario.operating / "other", scenario.operating_db, tmp_path):
        with pytest.raises(ValueError, match="overlaps"):
            LanePaths(scenario.archive, scenario.state, path)
    dedicated = scenario.archive / "r6"
    assert LanePaths(scenario.archive, scenario.state, dedicated).root == dedicated
    paths = scenario.shadow.paths
    with pytest.raises(ValueError, match="dedicated"):
        paths.history(scenario.operating / "policy-history.json")
    with pytest.raises(ValueError, match="site output"):
        paths.performance_target(scenario.archive)
    alias = paths.lane("L1", "US", 1) / "autotrader.sqlite"
    alias.parent.mkdir(parents=True)
    alias.hardlink_to(scenario.operating_db)
    with pytest.raises(ValueError, match="Unsafe lane path"):
        scenario.shadow.init()


def test_lane_trader_refuses_archive_and_aggregate_writer(tmp_path):
    scenario = Scenario(tmp_path)
    snapshot = MarketSnapshot(tmp_path, "US", sessions("US", DAY, DAY)[0], scenario.now)
    original = scenario.operating_db.read_bytes()
    policy = AutotraderPolicy(telegram_enabled=False)
    for path in (scenario.archive, scenario.archive / "paper", scenario.archive / "runs" / "nested"):
        with pytest.raises(ValueError, match="outside the archive"):
            LaneTrader(scenario.archive, path, policy, snapshot, None)
    trader = LaneTrader(scenario.archive, tmp_path / "outside", policy, snapshot, None)
    with pytest.raises(ValueError, match="single market"):
        trader.tick_all()
    assert scenario.operating_db.read_bytes() == original
    assert not (scenario.archive / "paper" / "autotrader-status.json").exists()


def test_default_live_quotes_use_domestic_identities_and_observation_clock(tmp_path, monkeypatch):
    scenario = Scenario(tmp_path)
    start = datetime.combine(DAY, time(1), UTC)
    scenario.now = start
    scenario.report("KR", [candidate("111111.KQ", price=10_000)])
    adapter_symbols, client_options, us_symbols, sector_calls = [], [], [], []
    fetch = ReadOnlyPaperQuotes.fetch

    def track_fetch(adapter, tickers, **kwargs):
        adapter_symbols.extend(tickers)
        return fetch(adapter, tickers, **kwargs)

    class FakeKis:
        def domestic_price(self, code):
            sector_calls.append(code)
            return {"rt_cd": "0", "output": {"bstp_kor_isnm": " 전기·전자 "}}

        def domestic_time_itemchartprice(self, code, *, input_hour, include_past_data):
            price = str(scenario.prices[code])
            return {"rt_cd": "0", "output2": [{"stck_bsop_date": "20261102", "stck_cntg_hour": "095900",
                                                "stck_oprc": price, "stck_hgpr": price, "stck_lwpr": price,
                                                "stck_prpr": price, "cntg_vol": "500"}]}

        def domestic_asking_price(self, code):
            price = scenario.prices[code]
            scenario.now = start + timedelta(seconds=4)
            return {"rt_cd": "0", "output1": {"bidp1": str(price - 1), "askp1": str(price + 1),
                                              "aspr_acpt_hour": "100003", "stck_shrn_iscd": code}}

        def overseas_time_itemchartprice(self, symbol, *, exchange, nmin, include_previous):
            us_symbols.append(symbol)
            price = str(scenario.prices[symbol])
            return {"rt_cd": "0", "output2": [{"xymd": "20261102", "xhms": "105900", "open": price,
                                                "high": price, "low": price, "last": price, "evol": "100"}]}

        def overseas_price_detail(self, symbol, *, exchange):
            sector_calls.append((symbol, exchange))
            if symbol == "AAA" and exchange == "NAS":
                raise RuntimeError("wrong exchange")
            if exchange == "NYS":
                return {"rt_cd": "1", "output": {"e_icod": "invalid response"}}
            if exchange == "AMS" and symbol == "AAA":
                return {"output": {"e_icod": "반도체 및 반도체장비"}}, {}
            return {"output": {"e_icod": ""}}

    def fake_client(**kwargs):
        client_options.append(kwargs)
        return FakeKis()

    monkeypatch.setattr(ReadOnlyPaperQuotes, "fetch", track_fetch)
    monkeypatch.setattr(KisClient, "from_api_keys", fake_client)
    scenario.shadow = LaneShadow(scenario.archive, scenario.state, clock=lambda: scenario.now, sessions=sessions,
                                 bars=scenario.bars, instruments=scenario.instrument)
    scenario.shadow.init()
    assert scenario.shadow.run(("KR",))["markets"]["KR"]["status"] == "OK"
    assert adapter_symbols == ["069500.KS", "111111.KQ"]
    assert scenario.rows("L1", "SELECT ticker, sector, opened_at FROM autotrader_positions", "KR") == [
        {"ticker": "111111.KQ", "sector": "전기·전자", "opened_at": start.isoformat()},
    ]
    assert scenario.rows("L4", "SELECT ticker, opened_at FROM mirror_lots", "KR") == [
        {"ticker": "069500", "opened_at": start.isoformat()},
    ]
    assert scenario.instrument_calls["KR", "111111"] == 1
    assert scenario.bar_calls["KR", "111111", DAY - timedelta(days=1)] == 1
    scenario.now = datetime.combine(DAY, time(16), UTC)
    assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "OK"
    assert {"SPY", "AAA"}.issubset(us_symbols)
    assert scenario.rows("L1", "SELECT ticker, sector, opened_at FROM autotrader_positions") == [
        {"ticker": "AAA", "sector": "반도체 및 반도체장비", "opened_at": scenario.now.isoformat()},
    ]
    assert sector_calls == ["111111", *((symbol, exchange) for symbol in ("AAA", "BBB")
                                       for exchange in ("NAS", "NYS", "AMS"))]
    assert client_options == [{"environment": "real", "min_request_interval_seconds": 1.05,
                               "token_cache_path": scenario.shadow.paths.root / "kis-quote-token.json"}] * 2


def test_two_markets_share_sources_without_operating_writes(tmp_path, monkeypatch):
    scenario = Scenario(tmp_path)
    us_now = scenario.now
    scenario.now = datetime.combine(DAY, time(3), UTC)
    scenario.report("KR", [candidate("111111", price=10000)])
    originals = {p: p.read_bytes() for p in [scenario.operating_db, *scenario.operating.iterdir()]}
    forbidden = []
    report_reads = Counter()
    select = PrismAutoTrader._latest_market_run

    def select_report(trader, market, now):
        report_reads[market] += 1
        assert trader.db_path == scenario.shadow._metadata(market).with_name("autotrader.sqlite")
        return select(trader, market, now)

    def unexpected(*args, **kwargs):
        forbidden.append(args)
        raise AssertionError("R6 must never execute broker or notification code")

    monkeypatch.setattr("tradingagents.execution.prism_autotrader._default_broker_executor", unexpected)
    monkeypatch.setattr("tradingagents.execution.prism_autotrader._default_telegram_sender", unexpected)
    monkeypatch.setattr(PrismAutoTrader, "_latest_market_run", select_report)
    assert scenario.shadow.init()["status"] == "INITIALIZED"
    kr_now = scenario.now
    kr = scenario.shadow.run(("KR",))
    scenario.now = us_now
    us = scenario.shadow.run(("US",))
    assert not forbidden
    assert report_reads == {"KR": 1, "US": 1}
    for market, ticker, now, result in (("KR", "111111", kr_now, kr), ("US", "AAA", us_now, us)):
        state = result["markets"][market]
        assert state["status"] == "OK", state["lanes"]
        assert state["lanes"]["L1"]["entries_executed"][0]["ticker"] == ticker
        assert scenario.quote_calls[market, ticker, now] == 1
        assert scenario.instrument_calls[market, ticker] == 1
        assert scenario.bar_calls[market, ticker, DAY - timedelta(days=1)] == 1
        path = scenario.db("L1", market).parent / "policy.json"
        frozen = json.loads(path.read_text())
        assert frozen["policy_hash"] == execution_policy_hash(AutotraderPolicy(**frozen["policy"]))
        assert frozen["policy_hash"] != policy_sha256(scenario.enabled)
    assert all(count == 1 for count in scenario.quote_calls.values())
    assert scenario.shadow.run()["window"]["status"] == "진행 중"
    assert all(count == 1 for count in scenario.instrument_calls.values())
    assert all(count == 1 for count in scenario.bar_calls.values())
    assert {p: p.read_bytes() for p in originals} == originals
    assert not (scenario.shadow.paths.root / "window.json").exists()
    assert read_preregistration().digest not in (str(kr) + str(us))


def test_lane_and_market_failure_isolation(tmp_path, monkeypatch):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    tick = LaneTrader.tick_market

    def fail_l2(trader, market):
        if trader.policy.entry_mode == "rules_only":
            raise RuntimeError("mock L2 failure")
        return tick(trader, market)

    monkeypatch.setattr(LaneTrader, "tick_market", fail_l2)
    original_sessions = scenario.shadow.sessions

    def fail_kr(market, start, end):
        if market == "KR":
            raise ValueError("mock calendar failure")
        return original_sessions(market, start, end)

    scenario.shadow.sessions = fail_kr
    result = scenario.shadow.run()
    assert result["markets"]["KR"]["status"] == "FAILED"
    us = result["markets"]["US"]
    assert us["status"] == "PARTIAL_FAILURE"
    assert us["lanes"]["L2"]["reason"] == "mock L2 failure"
    assert us["lanes"]["L1"]["status"] == us["lanes"]["L4"]["status"] == us["lanes"]["regime"]["status"] == "OK"
    assert (scenario.shadow._metadata("KR").with_name("last-market-error.json")).exists()


def test_nav_has_one_completed_close_and_records_missing_without_using_old_quote(tmp_path):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    scenario.shadow.run(("US",))
    assert nav_rows(scenario.db("L1")) == {}
    scenario.now += timedelta(hours=5, minutes=5)
    scenario.closes_missing.add("AAA")
    scenario.shadow.run(("US",))
    assert nav_rows(scenario.db("L1"))[DAY]["nav"] is None
    assert nav_rows(scenario.db("L1"))[DAY]["reason"] == "MISSING_CLOSE"
    scenario.closes_missing.clear()
    scenario.shadow.run(("US",))
    rows = nav_rows(scenario.db("L1"))
    assert set(rows) == {DAY}
    assert rows[DAY]["nav"] is not None
    calls = scenario.bar_calls.copy()
    scenario.now += timedelta(minutes=1)
    scenario.shadow.run(("US",))
    assert nav_rows(scenario.db("L1")) == rows
    assert scenario.bar_calls == calls


@pytest.mark.parametrize("missing", [False, True])
def test_l4_mirrors_exact_notional_and_exit_clock(tmp_path, missing):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    if missing:
        scenario.prices["SPY"] = None
        missed = scenario.shadow.run(("US",))["markets"]["US"]
        assert missed["status"] == "MIRROR_QUOTE_UNAVAILABLE"
        assert missed["lanes"] == {} and missed["live_since"] is None
        assert not any(scenario.db(lane).exists() for lane in read_preregistration().policies(AutotraderPolicy()))
        with ledger(scenario.shadow._metadata("US").with_name("market-data.sqlite")) as conn:
            assert conn.execute("SELECT * FROM mirror_quotes").fetchall() == []
            assert conn.execute("SELECT * FROM intraday_passes").fetchall() == []
        scenario.prices["SPY"] = 500
    assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "OK"
    position, = scenario.rows("L1", "SELECT * FROM autotrader_positions")
    lot, = scenario.rows("L4", "SELECT * FROM mirror_lots")
    assert lot["opened_at"] == position["opened_at"] == scenario.now.isoformat()
    assert lot["quantity"] * lot["buy_price"] == pytest.approx(position["quantity"] * position["buy_price"])
    assert lot["buy_price"] == pytest.approx(500 * 1.0005)
    assert lot["debit"] == pytest.approx(position["quantity"] * position["buy_price"] * 1.0008)
    scenario.now += timedelta(minutes=5)
    if missing:
        scenario.prices.update(AAA=86, SPY=None)
        assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "MIRROR_QUOTE_UNAVAILABLE"
        assert scenario.rows("L1", "SELECT * FROM autotrader_trades") == []
        assert scenario.rows("L4", "SELECT * FROM mirror_lots") == [lot]
    scenario.prices.update(AAA=86, SPY=510)
    scenario.shadow.run(("US",))
    closed, = scenario.rows("L4", "SELECT * FROM mirror_lots")
    trade, = scenario.rows("L1", "SELECT * FROM autotrader_trades")
    assert closed["closed_at"] == trade["closed_at"] == scenario.now.isoformat()
    assert closed["credit"] == pytest.approx(lot["quantity"] * 510 * .9995 * .9992)
    scenario.shadow.run(("US",))
    assert scenario.rows("L4", "SELECT * FROM mirror_lots") == [closed]


def test_mirror_recovers_committed_fill_using_original_snapshot(tmp_path, monkeypatch):
    from tradingagents.execution import lane_shadow

    scenario = Scenario(tmp_path)
    scenario.shadow.init()

    def failed(*args, **kwargs):
        raise OSError("mock receipt failure")

    with monkeypatch.context() as patch:
        patch.setattr(lane_shadow, "advance_mirror", failed)
        run = scenario.shadow.run(("US",))
    assert run["markets"]["US"]["lanes"]["L4"]["status"] == "FAILED"
    assert scenario.rows("L1", "SELECT ticker FROM autotrader_positions") == [{"ticker": "AAA"}]
    scenario.now += timedelta(minutes=5)
    scenario.prices["SPY"] = 600
    scenario.shadow.run(("US",))
    lot, = scenario.rows("L4", "SELECT buy_price FROM mirror_lots")
    assert lot["buy_price"] == pytest.approx(500 * 1.0005)


def test_l5_stable_draws_compact_state_and_empty_pool(tmp_path):
    first, second = Scenario(tmp_path / "one"), Scenario(tmp_path / "two")
    payload = []
    for scenario in (first, second):
        scenario.shadow.init()
        scenario.shadow.run(("US",))
        row, = scenario.rows("L5", "SELECT payload FROM null_state")
        payload.append(json.loads(row["payload"]))
    assert payload[0] == payload[1] and len(payload[0]["seeds"]) == 100
    assert {state["positions"][0]["ticker"] for state in payload[0]["seeds"]} == {"AAA", "BBB"}
    entry = {"ticker": "AAA", "opened_at": first.now.isoformat()}
    assert seeded_pick(42, "US", entry, ["AAA", "BBB"]) == seeded_pick(42, "US", entry, ["BBB", "AAA"])
    empty = Scenario(tmp_path / "empty")
    empty.report("US", [candidate("AAA", sector="")])
    empty.shadow.init()
    run = empty.shadow.run(("US",))
    assert run["markets"]["US"]["lanes"]["L5"]["skips"] == {"EMPTY_SECTOR_POOL": 100}


def test_kis_sectors_enforce_cap_across_sessions_and_exempt_empty_etf(tmp_path):
    scenario = Scenario(tmp_path)
    scenario.prices.update(CCC=100, DDD=100, SPY=100)
    scenario.sectors.update(dict.fromkeys(("AAA", "BBB", "CCC", "DDD"), "반도체 및 반도체장비"))
    scenario.instrument = lambda market, ticker: "ETF" if ticker == "SPY" else "STOCK"
    scenario.shadow = scenario.new_shadow()
    scenario.report("US", [candidate(ticker, sector=None) for ticker in ("AAA", "BBB", "CCC")])
    scenario.shadow.init()
    first = scenario.shadow.run(("US",))["markets"]["US"]
    assert first["candidates_without_sector"] == 0
    for lane in ("L0", "L1", "L2", "L3", "regime"):
        assert len(first["lanes"][lane]["entries_executed"]) == 3

    scenario.now += timedelta(days=1)
    scenario.report("US", [candidate("DDD", sector=None), candidate("SPY", sector=None)])
    second = scenario.shadow.run(("US",))["markets"]["US"]
    assert second["candidates_without_sector"] == 1
    assert {entry["ticker"] for entry in second["lanes"]["L0"]["entries_executed"]} == {"DDD", "SPY"}
    for lane in ("L1", "L2", "L3", "regime"):
        assert second["lanes"][lane]["entry_skips"]["sector_cap_reached"] == 1
        assert [entry["ticker"] for entry in second["lanes"][lane]["entries_executed"]] == ["SPY"]
    assert second["lanes"]["L5"]["skips"]["EMPTY_SECTOR_POOL"] == 100


def test_l5_draws_its_same_kis_sector_when_report_sectors_are_null(tmp_path):
    scenario = Scenario(tmp_path)
    scenario.sectors.update(AAA="제약", BBB="제약", CCC="반도체 및 반도체장비")
    scenario.prices["CCC"] = 100
    scenario.report("US", [candidate("AAA", sector=None), candidate("BBB", sector=None, chosen=False),
                           candidate("CCC", sector=None, chosen=False)])
    scenario.shadow.init()
    result = scenario.shadow.run(("US",))["markets"]["US"]["lanes"]["L5"]
    assert result["matched_ratio"] == 1
    row, = scenario.rows("L5", "SELECT payload FROM null_state")
    assert {state["positions"][0]["ticker"] for state in json.loads(row["payload"])["seeds"]} == {"AAA", "BBB"}


def test_kis_sector_failure_falls_back_and_is_retried_next_session(tmp_path, monkeypatch):
    scenario = Scenario(tmp_path)
    scenario.prices["CCC"] = 100
    calls = Counter()

    def sectors(market, ticker):
        calls[ticker] += 1
        if ticker == "AAA":
            return "제약"
        if scenario.now.date() == DAY:
            if ticker == "BBB":
                raise RuntimeError("quote details unavailable")
            return " "
        return "의료"

    scenario.shadow = scenario.new_shadow(sectors=sectors)
    scenario.report("US", [candidate("AAA", sector="Old"), candidate("BBB", sector=None),
                           candidate("CCC", sector="Report sector")])
    scenario.shadow.init()
    reader = scenario.shadow._market_inputs
    original_inputs = []

    def capture_inputs(*args):
        inputs = reader(*args)
        original_inputs.append(inputs)
        return inputs

    monkeypatch.setattr(scenario.shadow, "_market_inputs", capture_inputs)
    tick = LaneTrader.tick_market

    def verify_l0_inputs(trader, market):
        if trader.state_dir == scenario.db("L0").parent:
            assert trader.inputs is original_inputs[-1]
            assert [row["sector"] for row in trader.inputs[1]["candidates"]] == ["Old", None, "Report sector"]
        return tick(trader, market)

    monkeypatch.setattr(LaneTrader, "tick_market", verify_l0_inputs)
    first = scenario.shadow.run(("US",))["markets"]["US"]
    assert first["status"] == "OK"
    assert first["candidates_without_sector"] == 1
    assert {"source": "sector", "ticker": "BBB", "error": "RuntimeError"} in first["data_errors"]
    rows = "SELECT ticker, sector FROM autotrader_positions ORDER BY ticker"
    assert [row["sector"] for row in scenario.rows("L0", rows)] == ["Old", "", "Report sector"]
    assert [row["sector"] for row in scenario.rows("L1", rows)] == ["제약", "", "Report sector"]

    scenario.now += timedelta(minutes=1)
    same_day = scenario.shadow.run(("US",))["markets"]["US"]
    assert same_day["status"] == "OK" and same_day["candidates_without_sector"] == 1
    assert calls == {"AAA": 1, "BBB": 1, "CCC": 1}

    scenario.now += timedelta(days=1)
    scenario.report("US", original_inputs[0][1]["candidates"])
    next_day = scenario.shadow.run(("US",))["markets"]["US"]
    assert next_day["status"] == "OK" and next_day["candidates_without_sector"] == 0
    assert calls == {"AAA": 1, "BBB": 2, "CCC": 2}


@pytest.mark.parametrize("has_match", [False, True])
def test_l5_uses_report_reference_premium_and_reports_matched_ratio(tmp_path, has_match):
    scenario = Scenario(tmp_path)
    scenario.prices["BBB"] = 102
    selected = candidate("BBB", chosen=False, price=100)
    treatment = candidate("AAA", sector="Technology" if has_match else "")
    scenario.report("US", [treatment, selected])
    scenario.shadow.init()
    result = scenario.shadow.run(("US",))["markets"]["US"]["lanes"]["L5"]
    if has_match:
        skipped = sum(seeded_pick(seed, "US", {"ticker": "AAA", "opened_at": scenario.now.isoformat()},
                                  ["AAA", "BBB"]) == "BBB" for seed in read_preregistration().seeds)
        assert 0 < skipped < 100
        assert result["skips"] == {"CHASE_LIMIT": skipped}
        assert result["matched_ratio"] == (100 - skipped) / 100
    else:
        assert result["matched_ratio"] == 0
    scenario.now += timedelta(hours=6)
    close = scenario.shadow.run(("US",))["markets"]["US"]["lanes"]["L5"]
    assert close["matched_ratio"] == result["matched_ratio"]
    assert ("treatment_percentile" in close) == has_match


def test_after_close_queues_without_filling_and_next_open_executes_omitted_name(tmp_path):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    scenario.now = datetime.combine(DAY, time(21, 20), UTC)
    scenario.report("US", [candidate("AAA")])
    close = scenario.shadow.run(("US",))["markets"]["US"]
    assert close["status"] == "OK" and close["live_since"] is None
    assert close["lanes"]["L1"]["entries_queued"] == ["AAA"]
    assert close["lanes"]["L1"]["entries_executed"] == close["lanes"]["L1"]["exits_executed"] == []
    assert not scenario.quote_calls
    for name in close["lanes"]:
        row = nav_rows(scenario.db(name))[DAY]
        assert row["nav"] is None and row["reason"] == "NO_INTRADAY_PASS"
    with pytest.raises(ValueError, match="successfully"):
        scenario.shadow.record(scenario.shadow.paths.root / "policy-history.json")
    scenario.now = datetime.combine(DAY + timedelta(days=1), time(14, 30), UTC)
    scenario.report("US", [candidate("BBB", chosen=False)])
    opened = scenario.shadow.run(("US",))["markets"]["US"]
    assert opened["live_since"] == scenario.now.isoformat()
    assert [entry["ticker"] for entry in opened["lanes"]["L1"]["entries_executed"]] == ["AAA"]


def test_close_uses_each_lanes_intraday_pass_and_h1_lists_missed_session(tmp_path, monkeypatch):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    scenario.shadow.run(("US",))
    history = scenario.shadow.paths.root / "policy-history.json"
    scenario.shadow.record(history)
    day = DAY + timedelta(days=1)
    scenario.now = datetime.combine(day, time(22), UTC)
    scenario.shadow.run(("US",))
    for lane in ("L1", "L4", "L5"):
        row = nav_rows(scenario.db(lane))[day]
        assert row["nav"] is None and row["reason"] == "NO_INTRADAY_PASS"
    next_day = day + timedelta(days=1)
    scenario.now = datetime.combine(next_day, time(16), UTC)
    tick = LaneTrader.tick_market

    def fail_l2(trader, market):
        if trader.policy.entry_mode == "rules_only":
            raise RuntimeError("mock L2 intraday failure")
        return tick(trader, market)

    with monkeypatch.context() as patch:
        patch.setattr(LaneTrader, "tick_market", fail_l2)
        assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "PARTIAL_FAILURE"
    scenario.now += timedelta(hours=6)
    scenario.shadow.run(("US",))
    assert nav_rows(scenario.db("L2"))[next_day]["reason"] == "NO_INTRADAY_PASS"
    for lane in ("L1", "L4", "L5"):
        assert nav_rows(scenario.db(lane))[next_day]["nav"] is not None
    scenario.now += timedelta(days=100)
    verdict = scenario.shadow.verdict()
    assert verdict["status"] == "INCONCLUSIVE"
    assert str(day) in verdict["missing_sessions"] and str(next_day) not in verdict["missing_sessions"]


def test_one_time_history_record_and_policy_model_and_prereg_drift(tmp_path):
    scenario = Scenario(tmp_path)
    prereg = tmp_path / "fixture-prereg.json"
    prereg.write_bytes(DEFAULT_PREREG.read_bytes())
    scenario.shadow = scenario.new_shadow(prereg=prereg)
    scenario.shadow.init()
    scenario.shadow.run(("US",))
    history = scenario.shadow.paths.root / "policy-history.json"
    entry = scenario.shadow.record(history)["entry"]
    assert entry["start_session"] == "2026-11-03"
    assert entry["preregistration_sha256"] == hashlib.sha256(prereg.read_bytes()).hexdigest()
    assert scenario.shadow.record(history)["status"] == "UNCHANGED"
    atomic_write_json(scenario.enabled, {"fee_bps": 99})
    assert scenario.shadow.run(("US",))["operating_policy"]["status"] == "OPERATING_POLICY_DRIFT"
    assert json.loads((scenario.db("L0").parent / "policy.json").read_text())["policy"]["fee_bps"] == 8
    scenario.now += timedelta(days=1)
    scenario.report("US", [candidate("AAA")], model="fixture-v2")
    result = scenario.shadow.run(("US",))
    assert result["window"]["reason"] == "ANALYSIS_MODELS_CHANGED:US"
    assert result["markets"]["US"]["epoch"] == 2
    restarted = scenario.shadow.record(history)["entry"]
    assert restarted["start_session"] == "2026-11-04" and restarted["epochs"] == {"US": 2}
    prereg.write_bytes(prereg.read_bytes() + b"\n")
    assert scenario.shadow.run(("US",))["window"]["reason"] == "PREREGISTRATION_CHANGED"
    assert len(json.loads(history.read_text())["changes"]) == 2


def test_history_path_must_be_in_lanes_root_on_record_and_reopen(tmp_path):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    root = scenario.shadow.paths.root
    for path in (scenario.archive / "history.json", tmp_path / "history.json", root / "nested" / "history.json",
                 root / "window.json"):
        with pytest.raises(ValueError, match="directly inside the lanes root"):
            scenario.shadow.record(path)
        atomic_write_json(scenario.shadow.window_path, {"history": str(path), "effective_at": scenario.now.isoformat()})
        with pytest.raises(ValueError, match="directly inside the lanes root"):
            scenario.shadow.verdict()


def test_record_recovers_original_start_after_history_append_without_pointer(tmp_path, monkeypatch):
    from tradingagents.execution import lane_shadow

    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    scenario.shadow.run(("US",))
    history = scenario.shadow.paths.root / "history.json"

    def fail_pointer(path, payload):
        if path == scenario.shadow.window_path:
            raise OSError("mock crash after history append")
        atomic_write_json(path, payload)

    with monkeypatch.context() as patch:
        patch.setattr(lane_shadow, "atomic_write_json", fail_pointer)
        with pytest.raises(OSError, match="after history append"):
            scenario.shadow.record(history)
    original = history.read_bytes()
    assert not scenario.shadow.window_path.exists()
    scenario.now += timedelta(days=1)
    result = scenario.shadow.record(history)
    assert result == {"status": "RECOVERED", "entry": json.loads(original)["changes"][0]}
    assert result["entry"]["start_session"] == str(DAY + timedelta(days=1))
    assert history.read_bytes() == original
    assert scenario.shadow.verdict()["start_session"] == result["entry"]["start_session"]
    assert scenario.shadow.record(history)["status"] == "UNCHANGED"


@pytest.mark.parametrize("legacy_empty", [False, True])
def test_empty_prior_bars_are_retried_on_later_pass(tmp_path, legacy_empty):
    now = datetime.combine(DAY, time(16), UTC)
    session, = sessions("US", DAY, DAY)
    last_session = DAY - timedelta(days=3)
    bar = VolumeBar(10, 11, 9, 10, 500)
    responses = iter([{}, {last_session: bar}])
    first = MarketSnapshot(tmp_path, "US", session, now, bars=lambda *args: next(responses), sessions=sessions)
    with ledger(first.path, write=True) as conn:
        if legacy_empty:
            conn.execute("INSERT INTO bars VALUES (?, ?, ?, '{}')", (str(DAY), "AAA", str(DAY - timedelta(days=1))))
    assert first.prior_bars("AAA") == first.prior_bars("AAA") == {}
    with ledger(first.path) as conn:
        assert len(conn.execute("SELECT * FROM bars").fetchall()) == int(legacy_empty)
    second = MarketSnapshot(tmp_path, "US", session, now, bars=first.bars_loader, sessions=sessions)
    assert second.prior_bars("AAA") == {last_session: bar}
    third = MarketSnapshot(tmp_path, "US", session, now, bars=first.bars_loader, sessions=sessions)
    assert third.prior_bars("AAA") == {last_session: bar}


def test_snapshot_filters_future_missing_and_malformed_bars_and_reuses_unknown_classification(tmp_path):
    now = datetime.combine(DAY, time(16), UTC)
    session, = sessions("US", DAY, DAY)
    previous = DAY - timedelta(days=3)
    bar = VolumeBar(10, 11, 9, 10, 500)
    calls = Counter()

    def bars(*args):
        calls["bars"] += 1
        return {previous: bar, DAY: bar, DAY + timedelta(days=1): bar, None: bar,
                previous - timedelta(days=1): VolumeBar(10, 8, 9, 10, 500)}

    def instrument(*args):
        calls["instrument"] += 1
        return None

    for _ in range(2):
        snapshot = MarketSnapshot(tmp_path, "US", session, now, bars=bars, instruments=instrument)
        assert snapshot.bars("US", "AAA", previous - timedelta(days=5), DAY) == {previous: bar}
        assert snapshot.instrument("US", "AAA") is None
    assert calls == {"bars": 1, "instrument": 1}


@pytest.mark.parametrize("case,expected", [
    ("short", "진행 중"), ("accept", "ACCEPT"), ("reject", "REJECT"), ("missing", "INCONCLUSIVE"),
    ("few", "INCONCLUSIVE"), ("extended_accept", "ACCEPT"), ("extended_few", "INCONCLUSIVE"),
])
def test_verdict_uses_fixed_window_and_one_extension(case, expected):
    prereg = read_preregistration(DEFAULT_PREREG.with_name("lane_prereg_v1.json"))
    assert prereg.missing_policy is None
    total = 62 if case == "short" else 126 if case.startswith("extended") else 63
    days = list(range(total))
    growth = .999 if case == "reject" else 1.001
    trades = 0 if case in {"few", "extended_few"} else 1
    left = {day: {"nav": 100 * growth ** (day + 1),
                  "closed_trades": trades if case != "extended_accept" or day >= 63 else 0} for day in days}
    right = {day: {"nav": 100, "closed_trades": 0} for day in days}
    if case == "missing":
        del right[9]
    result = calculate_verdict(prereg, days, left, right, (100, 100))
    assert result["status"] == expected
    if case in {"short", "missing", "few", "extended_few"}:
        assert "edge_pp" not in result and "lower_bound_pp" not in result
    if case == "missing":
        assert result["missing_sessions"] == ["9"]
    if case == "few":
        assert result["reason"] == "TOO_FEW_TRADES" and result["extension_in_progress"]
    if case.startswith("extended"):
        assert result["extended"] and result["target_sessions"] == 126
    if case in {"accept", "extended_accept", "reject"}:
        assert result["lower_bound_pp"] == pytest.approx((growth - 1) * 100)


def _curves(total, missing=(), growth=1.001):
    days = list(range(total))
    left = {day: {"nav": 100 * growth ** (day + 1), "closed_trades": 1} for day in days if day not in missing}
    right = {day: {"nav": 100, "closed_trades": 0} for day in days if day not in missing}
    return days, left, right


def test_v2_changes_only_the_missing_day_policy():
    old = json.loads(DEFAULT_PREREG.with_name("lane_prereg_v1.json").read_bytes())
    new = json.loads(DEFAULT_PREREG.read_bytes())
    assert new.pop("schema") == "tradingagents.lane_prereg/v2" and old.pop("schema") == "tradingagents.lane_prereg/v1"
    assert new.pop("supersedes") == "Docs/prereg/lane_prereg_v1.json" and new.pop("change_note")
    assert set(new.pop("missing_day_policy")) >= {"max_missing_sessions", "max_extension_sessions"}
    assert new == old
    assert read_preregistration().missing_policy == {
        "max_missing_sessions": 6, "max_consecutive_missing_sessions": 3, "max_extension_sessions": 10,
        "trade_extension_limit_multiplier": 2}
    for field, value in (("treatment", "replayed from daily bars"), ("max_missing_sessions", -1), ("max_missing_sessions", True)):
        values = json.loads(DEFAULT_PREREG.read_bytes())
        values["missing_day_policy"][field] = value
        with pytest.raises(ValueError, match="missing_day_policy"):
            read_preregistration(raw=json.dumps(values).encode())


def test_missing_sessions_within_limits_keep_the_window_and_the_edge():
    prereg = read_preregistration()
    missing = {4, 20, 21, 22, 40, 50}
    days, left, right = _curves(63, missing)
    result = calculate_verdict(prereg, days, left, right, (100, 100))
    full = calculate_verdict(prereg, *_curves(63), (100, 100))
    assert result["status"] == "ACCEPT" and result["sessions"] == 63 and result["extended_for_missing"] == 0
    assert result["missing_sessions"] == [str(day) for day in sorted(missing)]
    assert result["max_consecutive_missing"] == 3
    # The cumulative edge is the same; the lumped multi-session differences only widen the interval.
    assert result["edge_pp"] == pytest.approx(full["edge_pp"])
    assert result["lower_bound_pp"] <= full["lower_bound_pp"]
    assert result["sensitivity_without_missing"]["sessions"] == 63 - len(missing) - 4
    assert "sensitivity_without_missing" not in full and full["missing_sessions"] == []
    # A missing session is recognised when either lane lacks a numeric NAV, e.g. NO_INTRADAY_PASS.
    left[4] = {"nav": None, "closed_trades": 0, "reason": "NO_INTRADAY_PASS"}
    assert calculate_verdict(prereg, days, left, right, (100, 100))["missing_sessions"] == result["missing_sessions"]
    assert calculate_verdict(prereg, days, left, right, (100, 100)) == calculate_verdict(prereg, days, left, right, (100, 100))


def test_missing_session_returns_are_not_taken_from_later_sessions():
    prereg = read_preregistration()
    days, left, right = _curves(63, {10})
    baseline = calculate_verdict(prereg, days, left, right, (100, 100))
    days, left, right = _curves(70, {10})
    left[65]["nav"] = 1
    assert calculate_verdict(prereg, days, left, right, (100, 100)) == baseline


@pytest.mark.parametrize("missing,total,status,extended", [
    ({1, 3, 5, 7, 9, 11, 13}, 63, "진행 중", None),      # seven missing: one extra session is still owed
    ({1, 3, 5, 7, 9, 11, 13}, 64, "ACCEPT", 1),
    ({10, 11, 12, 13, 14}, 64, "진행 중", None),          # a five-session outage owes two extra sessions
    ({10, 11, 12, 13, 14}, 65, "ACCEPT", 2),
    ({62}, 63, "진행 중", None),                          # the window must end on a recorded session
    ({62}, 64, "ACCEPT", 1),
    ({62, 63}, 65, "ACCEPT", 2),
    (set(range(0, 34, 2)), 80, "INCONCLUSIVE", None),     # 17 missing needs 11 extra sessions, over the cap of 10
    (set(range(20, 34)), 80, "INCONCLUSIVE", None),       # a 14-session outage needs 11 extra sessions
])
def test_missing_sessions_over_limits_extend_then_fail(missing, total, status, extended):
    prereg = read_preregistration()
    days, left, right = _curves(total, missing)
    result = calculate_verdict(prereg, days, left, right, (100, 100))
    assert result["status"] == status
    if status == "ACCEPT":
        assert result["extended_for_missing"] == extended and result["sessions"] == 63 + extended
        assert result["target_sessions"] == 63 + extended
    elif status == "INCONCLUSIVE":
        assert result["reason"] == "TOO_MANY_MISSING_SESSIONS" and "edge_pp" not in result
    else:
        assert result["waiting_for_missing_session_extension"] and "edge_pp" not in result


def test_missing_opening_nav_and_trade_extension_use_the_scaled_limits():
    prereg = read_preregistration()
    days, left, right = _curves(63, {5})
    assert calculate_verdict(prereg, days, left, right, (None, 100))["reason"] == "MISSING_NAV_OR_SESSION"
    # Twelve missing sessions fit the doubled limit of the 126-session trade extension without extra sessions.
    days, left, right = _curves(126, set(range(1, 25, 2)))
    for row in left.values():
        row["closed_trades"] = 0
    left[125]["closed_trades"] = 20
    result = calculate_verdict(prereg, days, left, right, (100, 100))
    assert result["status"] == "ACCEPT" and result["extended"] and result["sessions"] == 126
    assert result["extended_for_missing"] == 0 and len(result["missing_sessions"]) == 12
    # A thirteenth owes one more session, so 126 sessions leave the trade extension in progress.
    days, left, right = _curves(126, set(range(1, 27, 2)))
    for row in left.values():
        row["closed_trades"] = 0
    result = calculate_verdict(prereg, days, left, right, (100, 100))
    assert result["status"] == "INCONCLUSIVE" and result["reason"] == "TOO_FEW_TRADES" and result["extension_in_progress"]


def test_circular_bootstrap_uses_wrapped_blocks_and_partial_tail():
    interval = {"block_days": 2, "resamples": 10000, "seed": 19, "one_sided_confidence": .95}
    # With three observations, the minimum possible wrap-aware mean occurs in more than 5% of resamples.
    assert circular_lower_bound([-8, 12, -4], interval) == pytest.approx((-4 - 8 - 8) / 3)


def test_verdict_uses_registered_edge_and_lower_bound_as_separate_conditions():
    prereg = read_preregistration()
    days = list(range(prereg.window_days))
    index = {day: {"nav": 100, "closed_trades": 0} for day in days}
    exact_edge = {day: {"nav": 100 if day != days[-1] else 101.5, "closed_trades": 1} for day in days}
    assert calculate_verdict(prereg, days, exact_edge, index, (100, 100))["status"] == "ACCEPT"
    volatile = {day: {"nav": 90 if day != days[-1] else 110, "closed_trades": 1} for day in days}
    verdict = calculate_verdict(prereg, days, volatile, index, (100, 100))
    assert verdict["edge_pp"] == 10 and verdict["lower_bound_pp"] < 0 and verdict["status"] == "REJECT"


def test_performance_page_bytes_unchanged_without_lanes_and_tab_with_data(tmp_path):
    scenario = Scenario(tmp_path)
    scenario.shadow.init()
    prereg = read_preregistration()
    assert comparison_payload(scenario.shadow, prereg, scenario.now) is None
    opts = {"now": scenario.now, "use_cache": False, "benchmark_loader": lambda *args: []}
    original = build_public_paper_performance(scenario.archive, tmp_path / "before", **opts)
    extra = build_public_paper_performance(scenario.archive, tmp_path / "after", lane_comparison=None, **opts)
    assert original.read_bytes() == extra.read_bytes()
    assert original.with_name("performance.json").read_bytes() == extra.with_name("performance.json").read_bytes()
    scenario.shadow.run(("US",))
    comparison = comparison_payload(scenario.shadow, prereg, scenario.now)
    assert comparison["primary"]["status"] == "진행 중" and "edge_pp" not in comparison["primary"]
    page = build_public_paper_performance(scenario.archive, tmp_path / "lanes", lane_comparison=comparison, **opts)
    assert all(text in page.read_text(encoding="utf8") for text in ("레인 비교", "주 가설", "탐색 비교", "진행 중"))


def test_module_entry_point_requires_explicit_subcommand(tmp_path, capsys):
    scenario = Scenario(tmp_path)
    args = ["--archive-dir", str(scenario.archive), "--state-dir", str(scenario.state)]
    with pytest.raises(SystemExit):
        main(args)
    assert not scenario.shadow.paths.root.exists()
    assert main([*args, "init"]) == 0
    assert "INITIALIZED" in capsys.readouterr().out
