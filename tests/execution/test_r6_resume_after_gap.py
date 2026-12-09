"""R6 lanes resume normally after a session on which nothing was run (PC off / skipped day).

D1 runs, D2 has no run at all, D3 runs. The lane executor is unchanged by the v2 preregistration, so these
tests pin its behaviour across a gap with the fixtures of test_r6_lane_shadow (no network, no KIS)."""
from datetime import datetime, time, timedelta
import json
from types import SimpleNamespace

import pytest

from tests.execution.test_r6_lane_shadow import DAY, UTC, Scenario, candidate, sessions
from tradingagents.execution.autotrader_replay import VolumeBar
from tradingagents.execution.lane_prereg import read_preregistration
from tradingagents.execution.lane_shadow_storage import ledger, nav_rows
from tradingagents.execution.lane_shadow_verdict import calculate_verdict
from tradingagents.research_calendar import research_sessions

D1, D2, D3 = DAY, DAY + timedelta(days=1), DAY + timedelta(days=2)
LANES = ("L0", "L1", "L2", "L3", "L4", "L5", "regime")
POSITION = "SELECT ticker, quantity, buy_price, opened_at, stop_loss FROM autotrader_positions ORDER BY ticker"


def _at(day, hour):
    return datetime.combine(day, time(hour), UTC)


def rehearse(tmp_path, *, stopped):
    """Run D1 (open + close), skip D2, run D3 (open + close). AAA ends D2 at 80, below its 94 stop."""
    scenario = Scenario(tmp_path)
    closes = {}

    def bars(market, ticker, start, end):
        scenario.bar_calls[market, ticker, end] += 1
        result = {}
        # Over-inclusive provider: it also returns sessions after `end`, which the product must drop.
        for day, _, _ in research_sessions(market, start, end + timedelta(days=10)):
            close = closes.get((ticker, day), 100 * 1.002 ** ((day - DAY).days) if day < DAY
                               else scenario.prices.get(ticker) or 100)
            result[day] = VolumeBar(close, close * 1.01, close * .99, close, 10_000_000)
        return result

    scenario.bars = bars
    scenario.shadow = scenario.new_shadow()
    scenario.shadow.init()
    history = scenario.shadow.paths.root / "policy-history.json"

    scenario.now = _at(D1, 16)
    assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "OK"
    assert scenario.shadow.record(history)["entry"]["start_session"] == str(D2)
    closes.update({("AAA", D1): 100, ("SPY", D1): 500})
    scenario.now = _at(D1, 22)
    assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "OK"
    held = {lane: scenario.rows(lane, POSITION) for lane in ("L0", "L1", "L2", "L3", "regime")}
    lot = scenario.rows("L4", "SELECT * FROM mirror_lots")
    # Rules-only lanes (L2, L3) also take the unchosen BBB; every lane holds AAA.
    assert all("AAA" in {row["ticker"] for row in rows} for rows in held.values()) and len(lot) == 1

    # D2: the executor is not run; the market moves and AAA closes below its stop.
    closes.update({("AAA", D2): 80, ("SPY", D2): 495})
    scenario.prices.update(AAA=80 if stopped else 103, SPY=490 if stopped else 505)

    scenario.report("US", [candidate("BBB", chosen=False)])
    scenario.now = _at(D3, 16)
    # Canary: the provider already holds D3 and D4 bars that cannot be known at the D3 open.
    closes.update({("AAA", D3): 999, ("AAA", D3 + timedelta(days=1)): 999})
    opened = scenario.shadow.run(("US",))["markets"]["US"]
    open_bar_ends = {end for (_, ticker, end) in scenario.bar_calls if ticker == "AAA"}
    closes.pop(("AAA", D3 + timedelta(days=1)))
    closes.update({("AAA", D3): scenario.prices["AAA"], ("SPY", D3): scenario.prices["SPY"]})
    scenario.now = _at(D3, 22)
    closed = scenario.shadow.run(("US",))["markets"]["US"]
    return SimpleNamespace(scenario=scenario, held=held, lot=lot[0], opened=opened, closed=closed,
                           open_bar_ends=open_bar_ends, closes=closes)


def test_positions_carry_over_and_no_nav_row_is_invented_for_the_gap_day(tmp_path):
    run = rehearse(tmp_path, stopped=False)
    scenario = run.scenario
    assert run.opened["status"] == run.closed["status"] == "OK"
    assert run.opened["epoch"] == run.closed["epoch"] == 1 and run.opened["live_since"] == run.closed["live_since"]
    # (a) every lane that held AAA after D1 still holds the identical position after D3.
    for lane, rows in run.held.items():
        assert scenario.rows(lane, POSITION) == rows, lane
        assert run.opened["lanes"][lane]["exits_executed"] == []
    assert scenario.rows("L1", "SELECT * FROM autotrader_trades") == []
    assert scenario.rows("L4", "SELECT * FROM mirror_lots") == [run.lot]
    # The prior-session history used on D3 includes the unrun D2 bar: the trailing high is rebuilt from closes.
    assert scenario.rows("L1", "SELECT highest_close FROM autotrader_positions") == [{"highest_close": 100.0}]
    # (c) NAV rows exist for D1 and D3 only, every one numeric; D2 is never invented.
    for lane in LANES:
        rows = nav_rows(scenario.db(lane))
        assert set(rows) == {D1, D3}, lane
        assert all(row["nav"] is not None and row["reason"] is None for row in rows.values()), lane
    position, = scenario.rows("L1", POSITION)
    cash, = scenario.rows("L1", "SELECT cash FROM autotrader_accounts WHERE market='US'")
    assert nav_rows(scenario.db("L1"))[D3]["nav"] == pytest.approx(cash["cash"] + position["quantity"] * 103)
    # The D3 mirror NAV marks the carried SPY lot at the D3 close.
    lot = run.lot
    assert nav_rows(scenario.db("L4"))[D3]["nav"] == pytest.approx(
        1e5 - lot["debit"] + lot["quantity"] * scenario.prices["SPY"])


def test_l1_and_l4_mirror_exit_on_the_first_quote_after_the_gap(tmp_path):
    run = rehearse(tmp_path, stopped=True)
    scenario = run.scenario
    # (b) The D2 close below the stop is not acted on retroactively; the exit is filled at the D3 quote.
    assert run.opened["lanes"]["L1"]["exits_executed"][0]["reason"] == "INITIAL_STOP"
    trade, = scenario.rows("L1", "SELECT * FROM autotrader_trades")
    assert trade["closed_at"] == _at(D3, 16).isoformat() and trade["exit_reason"] == "INITIAL_STOP"
    assert all("AAA" not in {row["ticker"] for row in scenario.rows(lane, POSITION)} for lane in run.held)
    assert trade["sell_price"] == pytest.approx(80 * (1 - 0.0005), rel=1e-3) and trade["sell_price"] < 94
    mirror, = scenario.rows("L4", "SELECT * FROM mirror_lots")
    assert mirror["closed_at"] == trade["closed_at"] and mirror["reason"] is None
    assert mirror["sell_price"] == pytest.approx(490 * (1 - 0.0005))
    assert mirror["credit"] == pytest.approx(mirror["quantity"] * 490 * .9995 * .9992)
    for lane in LANES:
        row = nav_rows(scenario.db(lane))[D3]
        assert row["nav"] is not None and row["reason"] is None and set(nav_rows(scenario.db(lane))) == {D1, D3}
    assert nav_rows(scenario.db("L1"))[D3]["closed_trades"] == 1
    # The mirror lot closes exactly once more: a later pass does not reopen or reclose it.
    scenario.now = _at(D3 + timedelta(days=1), 16)
    scenario.report("US", [candidate("BBB", chosen=False)])
    assert scenario.shadow.run(("US",))["markets"]["US"]["status"] == "OK"
    assert scenario.rows("L4", "SELECT * FROM mirror_lots") == [mirror]


def test_no_future_bars_are_used_on_the_first_session_after_the_gap(tmp_path):
    run = rehearse(tmp_path, stopped=False)
    scenario = run.scenario
    # (e) The D3 open pass asked for history through D2 only, and kept nothing dated D3 or later.
    assert max(run.open_bar_ends) <= D2
    path = scenario.shadow._metadata("US").with_name("market-data.sqlite")
    with ledger(path) as conn:
        cached = conn.execute("SELECT payload FROM bars WHERE session=? AND ticker='AAA' AND through=?",
                              (D3.isoformat(), D2.isoformat())).fetchone()
    assert cached is not None
    dates = list(json.loads(cached["payload"]))
    assert dates and max(dates) <= D2.isoformat() and D2.isoformat() in dates
    # The 999 canary never reaches the trailing high (D2 closed at 80, D1 at 100).
    assert scenario.rows("L1", "SELECT highest_close FROM autotrader_positions") == [{"highest_close": 100.0}]
    assert all(row["current_price"] < 999 for row in scenario.rows("L1", "SELECT current_price FROM autotrader_positions"))


def test_verdict_counts_the_gap_day_as_missing_under_v2_without_crashing(tmp_path):
    run = rehearse(tmp_path, stopped=True)
    scenario = run.scenario
    # (d) The real verdict at D3 close lists D2 as a window session with no NAV, and does not raise.
    live = scenario.shadow.verdict()
    assert live["status"] == "진행 중" and live["start_session"] == str(D2) and live["sessions"] == 2
    prereg = read_preregistration()
    assert prereg.missing_policy is not None
    treatment, baseline = (nav_rows(scenario.db(lane)) for lane in ("L1", "L4"))
    assert D2 not in treatment and D2 not in baseline
    opening = (treatment[D1]["nav"], baseline[D1]["nav"])
    # The rest of the 63-session window is synthetic: flat NAV after D3, the remaining trades booked on the last day.
    window = [day for day, _, _ in sessions("US", D2, D2 + timedelta(days=120))][:prereg.window_days]
    assert window[:2] == [D2, D3]
    for day in window[2:]:
        treatment[day] = {"nav": treatment[D3]["nav"], "closed_trades": 0}
        baseline[day] = {"nav": baseline[D3]["nav"], "closed_trades": 0}
    treatment[window[-1]]["closed_trades"] = prereg.hypothesis["min_closed_treatment_trades"] - 1
    result = calculate_verdict(prereg, window, treatment, baseline, opening)
    assert result["missing_sessions"] == [str(D2)]
    assert result["max_consecutive_missing"] == 1 and result["extended_for_missing"] == 0
    assert result["sessions"] == result["target_sessions"] == prereg.window_days
    assert result["closed_trades"] == prereg.hypothesis["min_closed_treatment_trades"]
    assert result["status"] == "REJECT" and result["edge_pp"] < 0
    # The multi-session D2+D3 move is attributed once, to D3: the cumulative edge is the NAV ratio difference.
    expected = (treatment[D3]["nav"] / opening[0] - baseline[D3]["nav"] / opening[1]) * 100
    assert result["edge_pp"] == pytest.approx(expected)
    assert result["sensitivity_without_missing"]["sessions"] == prereg.window_days - 2
