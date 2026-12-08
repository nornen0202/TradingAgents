from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
import json
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.dataflows.minute_store import MinuteBar, _publish
from tradingagents.execution import autotrader_replay
from tradingagents.execution.autotrader_replay import Bar, VolumeBar, replay_autotrader
from tradingagents.execution.minute_replay import MinuteReplay
from tradingagents.execution.prism_autotrader import AutotraderPolicy, evaluate_prism_buy_gate

SEOUL = ZoneInfo("Asia/Seoul")
DAY, NEXT_DAY = date(2026, 11, 23), date(2026, 11, 24)
WINNER, LOSER, SPARSE = "111111", "222222", "333333"
FLAT = Bar(100, 100, 100, 100)
POLICY = AutotraderPolicy(default_target_profit_pct=12, slippage_bps=17)


def _session(day=DAY, minutes=30):
    opened = datetime(day.year, day.month, day.day, 9, tzinfo=SEOUL)
    return day, opened, opened + timedelta(minutes=minutes)


def _at(session, minute):
    return session[1] + timedelta(minutes=minute)


def _minutes(session, changes=None, *, missing=()):
    changes = changes or {}
    fetched = session[2].astimezone(timezone.utc) + timedelta(hours=1)
    rows = []
    for minute in range(int((session[2] - session[1]).total_seconds() / 60)):
        if minute in missing:
            continue
        bar = changes.get(minute, FLAT)
        rows.append(MinuteBar(_at(session, minute), bar.open, bar.high, bar.low, bar.close, 1, "fixture", fetched))
    return rows


def _report(archive, finished, tickers, *, confidences=None):
    confidences = confidences or {}
    run_id = finished.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S_kr_full")
    root = archive / "runs" / "2026" / run_id
    atomic_write_json(root / "run.json", {"run_id": run_id, "finished_at": finished.isoformat(),
                                         "status": "success", "settings": {"market": "KR"}})
    atomic_write_json(root / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [
            {"canonical_ticker": ticker, "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
             "confidence": confidences.get(ticker, 0.9), "thesis_strength": 0.9, "setup_quality": "COMPELLING",
             "position_metrics": {"current_price": 100, "currency": "KRW"}}
            for ticker in tickers
        ],
    })
    return run_id


def _replay(archive, sessions, minutes, daily=None, **options):
    daily = daily or {}
    return replay_autotrader(
        archive, "KR", sessions[0][0], sessions[-1][0], sessions=sessions, price_mode="minute",
        bars_loader=lambda _market, ticker, _start, _end: daily.get(ticker, {}),
        minute_bars_loader=lambda _market, ticker, day: minutes.get((ticker, day), []),
        **({"policy": POLICY} | options),
    )


def _entries(summary):
    return {row["ticker"]: row for row in [*summary["trades"], *summary["open_positions"]]}


def _conditional_report(archive, session, ticker, **fields):
    run_id = _report(archive, _at(session, -60), [ticker])
    path = archive / "runs" / "2026" / run_id / "portfolio-private" / "portfolio_candidates.json"
    payload = json.loads(path.read_bytes())
    payload["candidates"][0].update(suggested_action_now="WATCH", suggested_action_if_triggered="STARTER_IF_TRIGGERED",
                                    **fields)
    atomic_write_json(path, payload)


def test_p2_7_daily_fallback_cannot_buy_using_the_close_at_1529(tmp_path):
    session = _session(minutes=390)
    _conditional_report(tmp_path, session, WINNER, structured_decision={
        "execution_levels": {"levels": [{"level_type": "BREAKOUT", "price": 101}]}})
    for close in (100, 102):
        daily = {WINNER: {DAY: Bar(100, 103, 99, close)}}
        summary = _replay(tmp_path, [session], {}, daily)
        assert summary["pending_entry_outcomes"] == {"QUEUED": 1}
        assert "skipped_late_daily_fallback_entries" not in summary
        assert _entries(summary) == {}


def test_daily_fallback_late_slot_counts_eligible_entry_without_filling(tmp_path):
    session = _session(minutes=390)
    _report(tmp_path, _at(session, -60), [WINNER, LOSER], confidences={WINNER: 0.99})
    daily = {WINNER: {DAY: Bar(100, 120, 99, 101)}, LOSER: {DAY: Bar(100, 110, 99, 109)}}
    policy = replace(POLICY, max_slots=1, max_same_sector=1)
    summary = _replay(tmp_path, [session], {}, daily, policy=policy)
    assert summary["trades"][0]["ticker"] == WINNER
    assert summary["open_positions"] == []
    assert summary["pending_entry_outcomes"] == {"EXECUTED": 1, "QUEUED": 1}
    assert summary["skipped_late_daily_fallback_entries"] == 1
    assert any("보류한 매수 1건" in line for line in autotrader_replay._minute_report_lines(summary))


@pytest.mark.parametrize("reports_at_open", [True, False])
def test_daily_mode_cannot_reclaim_the_opening_touch_with_the_unpublished_close(tmp_path, reports_at_open):
    from tradingagents.research_calendar import research_sessions

    session = _session(minutes=390)
    conditions = dict(price_level=100, direction="above", close_confirm=True, volume_confirm=True,
                      retest_next_session=True, no_open_buy=True)
    _conditional_report(tmp_path, session, WINNER, entry_conditions=conditions)
    history = {day: VolumeBar(101, 101, 101, 101, 100)
               for day, _, _ in research_sessions("KR", DAY - timedelta(days=45), DAY - timedelta(days=1))}
    for close in (99, 101.5):
        bars = history | {DAY: VolumeBar(99, 105, 98, close, 200)}
        summary = replay_autotrader(tmp_path, "KR", DAY, DAY, sessions=[session], policy=POLICY,
                                    reports_at_open=reports_at_open, bars_loader=lambda *_: bars)
        assert summary["pending_entry_outcomes"] == {"QUEUED": 1}
        assert _entries(summary) == {}


@pytest.mark.parametrize("failure", ["exception", "empty"])
def test_failed_confirmation_history_is_retried_on_the_next_check(tmp_path, failure):
    session = _session()
    conditions = dict(price_level=100, direction="above", close_confirm=True, volume_confirm=False,
                      retest_next_session=False, no_open_buy=False)
    _conditional_report(tmp_path, session, WINNER, entry_conditions=conditions)
    attempts = []
    bar = Bar(101, 101, 101, 101)

    def load(_market, ticker, start, _end):
        if ticker == WINNER and start < DAY - timedelta(days=7):
            attempts.append(start)
            if len(attempts) == 1:
                if failure == "exception":
                    raise OSError("transient daily history failure")
                return {}
        return {DAY - timedelta(days=3): bar, DAY: bar}

    rows = _minutes(session, dict.fromkeys(range(30), bar))
    summary = replay_autotrader(tmp_path, "KR", DAY, DAY, sessions=[session], policy=POLICY,
                                price_mode="minute", minute_bars_loader=lambda *_: rows, bars_loader=load)
    assert len(attempts) == 2
    assert _entries(summary)[WINNER]["opened_at"] == _at(session, 11).isoformat()


def test_late_daily_report_cannot_build_a_pending_plan_from_an_unpublished_close(tmp_path):
    session = _session(minutes=390)
    run_id = _report(tmp_path, _at(session, 380), [WINNER])
    path = tmp_path / "runs" / "2026" / run_id / "portfolio-private" / "portfolio_candidates.json"
    payload = json.loads(path.read_bytes())
    candidate, = payload["candidates"]
    del candidate["position_metrics"]
    candidate["entry_conditions"] = dict(price_level=100, direction="above", close_confirm=False,
                                         volume_confirm=False, retest_next_session=False, no_open_buy=True)
    atomic_write_json(path, payload)
    summary = replay_autotrader(tmp_path, "KR", DAY, DAY, sessions=[session], policy=POLICY,
                                bars_loader=lambda *_: {DAY: Bar(99, 105, 98, 101.5)})
    assert summary["source_runs"] == 1
    assert summary["pending_entry_outcomes"] == {} and _entries(summary) == {}


@pytest.mark.parametrize("direction,price", [("above", 101), ("below", 99)])
def test_gate_uses_strict_cross_and_an_exact_completed_session(direction, price):
    from tradingagents.research_calendar import research_sessions

    day = date(2026, 11, 23)  # Monday; the last observation must be Friday's.
    days = [d for d, _, _ in research_sessions("KR", day - timedelta(days=45), day)]
    opened = _session(day)[1]
    conditions = dict(price_level=100, direction=direction, close_confirm=True,
                      volume_confirm=True, retest_next_session=False, no_open_buy=True)
    candidate = dict(stance="BULLISH", suggested_action_now="STARTER_NOW", confidence=0.99,
                     thesis_strength=0.95, setup_quality="COMPELLING", entry_conditions=conditions)
    bar = VolumeBar(price, price, price, price, 100)
    bars = dict.fromkeys(days[-22:], bar)

    def gate(rows, current=price, at=opened + timedelta(minutes=30)):
        return evaluate_prism_buy_gate(candidate, current_price=current, slots_used=0, regime="constructive",
                                       market="KR", now=at, daily_bars=rows, evaluate_entry_conditions=True).allowed

    assert gate(bars)
    assert not gate(bars, at=opened + timedelta(minutes=30, microseconds=-1))
    assert not gate(bars, current=100)
    assert not gate(bars | {days[-2]: replace(bar, close=100)})
    assert not gate(bars | {days[-2]: replace(bar, volume=99)})
    assert not gate({})
    assert not gate({d: b for d, b in bars.items() if d != days[-2]})
    assert not gate({d: b for d, b in bars.items() if d != days[-22]})
    assert not gate({day: bar, day + timedelta(days=1): bar, None: bar, "invalid": bar})
    assert not gate(bars, at=None)
    candidate["entry_conditions"] = {**conditions, "no_open_buy": "false"}
    assert not gate(bars)


def test_conflicting_duplicate_volume_preserves_price_but_cannot_confirm_entry(tmp_path):
    row = dict(ticker="003230", date=DAY.isoformat(), open=100, high=101, low=99, close=101, volume=500)
    path = tmp_path / "daily.json"
    for volumes, expected in [([500, 500], 500), ([500, 300, 500], None), ([None], None)]:
        atomic_write_json(path, {"market": "KR", "price_basis": "unadjusted",
                                 "rows": [dict(row, volume=v) for v in volumes]})
        bar = autotrader_replay.archived_bars_loader(path, "KR")("KR", "003230", DAY, DAY)[DAY]
        assert (bar.close, getattr(bar, "volume", None)) == (101, expected)


@pytest.mark.parametrize("market,ticker", [("KR", "003230"), ("US", "AAPL")])
def test_kis_daily_confirmation_loader_keeps_only_dated_unambiguous_volume(market, ticker):
    from unittest.mock import Mock

    client = Mock()
    if market == "KR":
        names = ("stck_bsop_date", "stck_oprc", "stck_clpr", "stck_hgpr", "stck_lwpr", "acml_vol")
        request = client.domestic_daily_itemchartprice_with_headers
    else:
        names = ("xymd", "open", "clos", "high", "low", "tvol")
        request = client.request_json
    valid = dict(zip(names, ("20261123", "100", "101", "102", "99", "450")))
    other = valid | {names[0]: "20261120"}
    rows = [valid, other, other, valid | {names[0]: "20261124"}, valid | {names[0]: "bad"},
            {k: v for k, v in valid.items() if k != names[0]}]
    # Simulate the US endpoint respecting its backward pagination cursor.
    request.side_effect = [({"output2": rows}, {}), ({"output2": []}, {})]
    load = autotrader_replay.kis_bars_loader(client)
    assert load(market, ticker, date(2026, 11, 20), DAY) == {DAY: VolumeBar(100, 102, 99, 101, 450)}


def test_republished_retest_keeps_only_same_thesis_and_conditions():
    import sqlite3
    from contextlib import closing
    from tradingagents.execution.prism_autotrader import _queued_trigger_kind

    conditions = dict(price_level=100, direction="above", close_confirm=True, volume_confirm=False,
                      retest_next_session=True, no_open_buy=False)
    plan = dict(kind="BREAKOUT", entry_conditions=conditions)
    prior = dict(plan, retested_at="2026-11-27T09:10:00+09:00")
    identity = dict(market="KR", mode="shadow", ticker="003230", analysis_run_id="full")
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE autotrader_pending_entries "
                     "(trigger_kind, market, mode, ticker, analysis_run_id, status, created_at)")
        conn.execute("INSERT INTO autotrader_pending_entries VALUES (?,?,?,?,?,?,?)",
                     (json.dumps(prior), "KR", "shadow", "003230", "full", "QUEUED", prior["retested_at"]))
        assert json.loads(_queued_trigger_kind(conn, plan, **identity)) == prior
        assert json.loads(_queued_trigger_kind(conn, plan, **(identity | {"analysis_run_id": "new"}))) == plan
        changed = dict(plan, entry_conditions=conditions | {"price_level": 102})
        assert json.loads(_queued_trigger_kind(conn, changed, **identity)) == changed


def test_003230_confirmation_and_actual_next_session_retest(tmp_path):
    from tradingagents.research_calendar import research_sessions

    day, ticker = date(2026, 11, 27), "003230"
    session = _session(day, minutes=45)
    conditions = dict(price_level=100, direction="above", close_confirm=True, volume_confirm=True,
                      retest_next_session=True, no_open_buy=True)
    _conditional_report(tmp_path, session, ticker, entry_conditions=conditions)
    prior = [d for d, _, _ in research_sessions("KR", day - timedelta(days=45), day - timedelta(days=1))]
    history = {d: VolumeBar(101, 101, 101, 101, 100) for d in prior}
    bars = {ticker: history | {day: VolumeBar(101, 120, 90, 119, 100000)}}
    rising = Bar(101, 101, 101, 101)
    # No minute data: opening price exceeds the trigger, but the 09:01 fill is forbidden.
    assert _entries(_replay(tmp_path, [session], {}, bars)) == {}
    # Even with qualifying prior close and volume, a gap alone never retests the level.
    rows = _minutes(session, dict.fromkeys(range(45), rising))
    assert _entries(_replay(tmp_path, [session], {(ticker, day): rows}, bars)) == {}
    # Touch at 09:10 and reclaim. The first permitted check is exactly 09:30.
    rows = _minutes(session, dict.fromkeys(range(45), rising) | {9: FLAT})
    pos = _entries(_replay(tmp_path, [session], {(ticker, day): rows}, bars))[ticker]
    assert pos["entry_execution"]["checked_at"] == _at(session, 30).isoformat()
    assert pos["opened_at"] == _at(session, 31).isoformat()
    # Missing or insufficient prior-session volume cannot be replaced by today's volume.
    for bad in (None, 99):
        history[prior[-1]] = replace(history[prior[-1]], volume=bad)
        assert _entries(_replay(tmp_path, [session], {(ticker, day): rows}, {ticker: history})) == {}


def test_policy_checks_completed_prices_and_fills_next_open_in_stop_target_order(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER, LOSER])
    minute = {
        (WINNER, DAY): _minutes(session, {
            5: Bar(40, 500, 1, 40), 6: Bar(108, 110, 99, 105),
            9: Bar(105, 116, 99, 113), 10: Bar(101, 110, 97, 101),
            11: Bar(114, 200, 50, 90), 14: Bar(90, 90, 90, 90),
        }),
        (LOSER, DAY): _minutes(session, {
            9: Bar(100, 101, 94, 94), 11: Bar(83, 120, 70, 83), 14: Bar(115, 115, 115, 115),
        }),
    }
    summary = _replay(tmp_path, [session], minute)
    winner, loser = (next(t for t in summary["trades"] if t["ticker"] == ticker) for ticker in (WINNER, LOSER))
    assert winner["exit_reason"].startswith("목표가 달성")
    assert loser["exit_reason"].startswith("손절가 도달")
    assert winner["entry_execution"] == {"checked_at": _at(session, 5).isoformat(), "observed_price": 100,
                                         "raw_fill_price": 108, "price_evidence": "MINUTE"}
    assert loser["exit_execution"] == {"checked_at": _at(session, 10).isoformat(), "observed_price": 94,
                                        "raw_fill_price": 83, "price_evidence": "MINUTE"}
    assert winner["opened_at"] == _at(session, 6).isoformat()
    assert winner["closed_at"] == loser["closed_at"] == _at(session, 11).isoformat()
    assert winner["price_evidence"] == "MINUTE"
    assert winner["fill_price_evidence"] == {
        "entry": {"source": "REPLAY_MINUTE_OPEN", "observed_at": winner["opened_at"]},
        "exit": {"source": "REPLAY_MINUTE_OPEN", "observed_at": winner["closed_at"]},
    }
    slip = POLICY.slippage_bps / 10_000
    assert winner["buy_price"] == pytest.approx(108 * (1 + slip))
    assert winner["sell_price"] == pytest.approx(114 * (1 - slip))
    assert loser["sell_price"] == pytest.approx(83 * (1 - slip))
    assert winner["max_favorable_pct"] == pytest.approx((116 / winner["buy_price"] - 1) * 100, abs=1e-4)
    assert winner["max_adverse_pct"] == pytest.approx((97 / winner["buy_price"] - 1) * 100, abs=1e-4)
    assert loser["max_adverse_pct"] == pytest.approx((loser["sell_price"] / loser["buy_price"] - 1) * 100, abs=1e-4)
    assert winner["holding_minutes"] == loser["holding_minutes"] == 5
    assert winner["holding_minute_coverage"] == {"observed_minutes": 5, "expected_minutes": 5}
    assert summary["minute_coverage"]["ratio"] == 1
    assert summary["evidence_class"] == "MINUTE_REPLAY_RESEARCH_ONLY"
    assert {row["exit_reason"]: row["net_pnl"] for row in summary["exit_reason_breakdown"]} == {
        "목표가 달성": winner["net_pnl"], "손절가 도달": loser["net_pnl"],
    }


def test_changing_only_the_next_open_changes_fill_price_but_not_planned_quantity(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER])
    flat = _replay(tmp_path, [session], {(WINNER, DAY): _minutes(session)})
    gapped = _replay(tmp_path, [session], {(WINNER, DAY): _minutes(session, {6: Bar(110, 110, 110, 110)})})

    first, second = (_entries(summary)[WINNER] for summary in (flat, gapped))
    assert first["quantity"] == second["quantity"] > 0
    assert first["entry_execution"]["checked_at"] == second["entry_execution"]["checked_at"] == _at(session, 5).isoformat()
    assert first["entry_execution"]["observed_price"] == second["entry_execution"]["observed_price"] == 100
    assert first["buy_price"] == pytest.approx(100 * 1.0017)
    assert second["buy_price"] == pytest.approx(110 * 1.0017)


def test_extreme_buy_gap_leaves_fixed_order_unfilled_instead_of_resizing_or_overdrawing(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER])
    rows = _minutes(session, {6: Bar(2000, 2000, 2000, 2000)})
    summary = _replay(tmp_path, [session], {(WINNER, DAY): rows})
    assert _entries(summary) == {}
    assert summary["pending_entry_outcomes"] == {"UNFILLED_INSUFFICIENT_CASH": 1}
    assert summary["final_equity"] == POLICY.kr_initial_capital
    assert summary["minute_coverage"]["ratio"] == 1


def test_same_check_buys_keep_priority_and_reserved_quantity_across_other_fills(tmp_path, monkeypatch):
    session = _session()
    _report(tmp_path, _at(session, -60), [LOSER, WINNER], confidences={WINNER: 0.99, LOSER: 0.85})
    policy = replace(POLICY, kr_initial_capital=1010, max_slots=2, max_same_sector=2,
                     micro_split_enabled=False, fee_bps=0, slippage_bps=0)
    attempts = []
    original = MinuteReplay.fill

    def record_attempt(self, ticker, side, observed, at):
        if side == "BUY":
            attempts.append((ticker, at))
        return original(self, ticker, side, observed, at)

    monkeypatch.setattr(MinuteReplay, "fill", record_attempt)
    for first_open in (100, 92, 125):
        # At 125 the first order could pay its own cost from the account, but
        # doing so would consume the second order's reserved cash.
        attempts.clear()
        rows = {(WINNER, DAY): _minutes(session, {6: Bar(first_open, first_open, first_open, first_open)}),
                (LOSER, DAY): _minutes(session)}
        summary = _replay(tmp_path, [session], rows, policy=policy)
        assert attempts == [(WINNER, _at(session, 5)), (LOSER, _at(session, 5))]
        entries = _entries(summary)
        assert entries[LOSER]["quantity"] == 4
        assert entries[LOSER]["opened_at"] == _at(session, 6).isoformat()
        if first_open == 125:
            assert WINNER not in entries
            assert summary["pending_entry_outcomes"] == {"EXECUTED": 1, "UNFILLED_INSUFFICIENT_CASH": 1}
        else:
            assert entries[WINNER]["quantity"] == 5
        marked_value = sum(p["quantity"] * p["current_price"] for p in summary["open_positions"])
        assert summary["final_equity"] - marked_value >= 0


def test_next_open_loss_is_unavailable_to_another_buy_at_same_check(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER, LOSER])
    rows = {
        (WINNER, DAY): _minutes(session, missing=(4,)),
        (LOSER, DAY): _minutes(session, {9: Bar(94, 94, 94, 94), 11: Bar(50, 50, 50, 50)}),
    }
    policy = replace(POLICY, max_slots=2, max_same_sector=2, max_daily_loss_pct=0.5)
    summary = _replay(tmp_path, [session], rows, policy=policy)
    assert summary["trades"][0]["net_pnl"] / policy.kr_initial_capital < -0.005
    assert summary["open_positions"][0]["ticker"] == WINNER
    assert summary["open_positions"][0]["entry_execution"]["checked_at"] == _at(session, 10).isoformat()


def test_missing_next_open_skips_fill_and_close_clock_bar_is_excluded(tmp_path):
    session = _session(minutes=16)
    _report(tmp_path, _at(session, -60), [WINNER])
    hit = Bar(113, 113, 113, 113)
    rows = _minutes(session, {9: hit, 12: Bar(70, 70, 70, 70), 14: hit}, missing=(11,))
    rows += [replace(rows[-1], timestamp=_at(session, minute), open=200, high=200, low=200, close=200)
             for minute in (16, 17)]
    daily = {WINNER: {DAY: Bar(100, 120, 80, 100)}}
    summary = _replay(tmp_path, [session], {(WINNER, DAY): rows}, daily)
    assert summary["trades"] == []
    assert summary["open_positions"][0]["price_evidence"] == "MINUTE"
    assert summary["open_positions"][0]["current_price"] == 100
    assert summary["minute_coverage"] == {
        "ticker_sessions": 1, "daily_fallback_ticker_sessions": 0, "expected_checks": 2,
        "checks_with_completed_bar": 2, "checks_with_next_open": 1, "covered_checks": 1,
        "signals_without_next_open": 1, "ratio": 0.5,
    }
    assert summary["open_positions"][0]["max_favorable_pct"] < 13
    assert summary["evidence_class"] == "MINUTE_PARTIAL_RESEARCH_ONLY"


def test_mixed_session_daily_fallback_and_one_bar_do_not_count_as_complete(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER, LOSER, SPARSE])
    rows = {(WINNER, DAY): _minutes(session, {9: Bar(113, 113, 113, 113)}),
            (SPARSE, DAY): [_minutes(session)[4]]}
    daily = {ticker: {DAY: Bar(100, 120, 80, 100)} for ticker in (WINNER, LOSER, SPARSE)}
    summary = _replay(tmp_path, [session], rows, daily)
    trades = {trade["ticker"]: trade for trade in summary["trades"]}
    assert set(trades) == {WINNER, LOSER}
    assert trades[WINNER]["price_evidence"] == "MINUTE"
    fallback = trades[LOSER]
    assert fallback["price_evidence"] == "DAILY_FALLBACK"
    assert fallback["opened_at"] == _at(session, 1).isoformat()
    assert fallback["sell_price"] == pytest.approx(80 * (1 - POLICY.slippage_bps / 10_000))
    assert fallback["max_adverse_pct"] is fallback["max_favorable_pct"] is None
    assert summary["minute_coverage"]["ratio"] == pytest.approx(5 / 15)
    assert summary["minute_coverage"]["daily_fallback_ticker_sessions"] == 1
    assert summary["evidence_class"] == "MINUTE_PARTIAL_RESEARCH_ONLY"


def test_no_price_requests_report_no_coverage(tmp_path):
    summary = _replay(tmp_path, [_session()], {})
    assert summary["minute_coverage"]["expected_checks"] == 0
    assert summary["minute_coverage"]["ratio"] is None
    assert summary["evidence_class"] == "MINUTE_PARTIAL_RESEARCH_ONLY"


def test_holding_across_fallback_day_is_labeled_even_with_both_minute_fills(tmp_path):
    sessions = [_session(DAY), _session(NEXT_DAY), _session(NEXT_DAY + timedelta(days=1))]
    _report(tmp_path, _at(sessions[0], -60), [WINNER])
    rows = {(WINNER, DAY): _minutes(sessions[0]),
            (WINNER, sessions[-1][0]): _minutes(sessions[-1], {4: Bar(113, 113, 113, 113)})}
    summary = _replay(tmp_path, sessions, rows, {WINNER: {NEXT_DAY: FLAT}})
    trade, = summary["trades"]
    assert trade["entry_execution"]["price_evidence"] == trade["exit_execution"]["price_evidence"] == "MINUTE"
    assert trade["price_evidence"] == "DAILY_FALLBACK"
    assert trade["holding_minute_coverage"] == {"observed_minutes": 30, "expected_minutes": 60}


def test_invalid_minute_rows_and_conflicting_duplicates_do_not_fill(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER])
    bars = _minutes(session, missing=(11,))
    rows = bars + [
        bars[4],
        replace(bars[6], open=99, low=99),
        replace(bars[4], timestamp=None),
        replace(bars[4], timestamp=bars[4].timestamp.replace(tzinfo=None)),
        replace(bars[4], timestamp=bars[4].timestamp + timedelta(days=1), fetched_at=bars[4].fetched_at + timedelta(days=2)),
        replace(bars[6], timestamp=_at(session, 11), fetched_at=_at(session, 11)),
    ]
    summary = _replay(tmp_path, [session], {(WINNER, DAY): rows})
    pos, = summary["open_positions"]
    assert pos["opened_at"] == _at(session, 16).isoformat()
    assert summary["minute_coverage"]["covered_checks"] == 3
    assert summary["minute_coverage"]["signals_without_next_open"] == 2
    revision = summary["experiment_manifest"]
    assert revision["code_revision"]
    digest = revision["minute_price_inputs"][DAY.isoformat()][WINNER]
    reversed_run = _replay(tmp_path, [session], {(WINNER, DAY): list(reversed(rows))})
    assert reversed_run["experiment_manifest"]["minute_price_inputs"][DAY.isoformat()][WINNER] == digest


def test_intraday_analysis_waits_until_following_session_and_time_exit_uses_same_policy(tmp_path):
    sessions = [_session(DAY), _session(NEXT_DAY), _session(NEXT_DAY + timedelta(days=1))]
    run_id = _report(tmp_path, _at(sessions[0], 3), [WINNER])
    rows = {(WINNER, DAY): _minutes(sessions[0]), (WINNER, NEXT_DAY): _minutes(sessions[1]),
            (WINNER, sessions[-1][0]): _minutes(sessions[-1], {4: Bar(97, 97, 97, 97), 6: Bar(96, 96, 96, 96)})}
    summary = _replay(tmp_path, sessions, rows,
                      policy=replace(POLICY, losing_time_stop_days=1, session_entry_ttl_hours=48))
    trade, = summary["trades"]
    assert trade["source_run_id"] == run_id
    assert trade["opened_at"] == _at(sessions[1], 6).isoformat()
    assert trade["closed_at"] == _at(sessions[-1], 6).isoformat()
    assert trade["holding_minutes"] == 1440
    assert "1일 보유 손실 시간청산" in trade["exit_reason"]
    assert trade["exit_execution"]["observed_price"] == 97
    assert trade["exit_execution"]["raw_fill_price"] == 96
    assert summary["equity_curve"][0]["equity"] == POLICY.kr_initial_capital


def test_pure_rules_uses_same_minute_execution_and_expires_after_first_check(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER])
    prior = [DAY - timedelta(days=i) for i in reversed(range(1, 200))
             if (DAY - timedelta(days=i)).weekday() < 5]
    closes = [100 / 1.004 ** (len(prior) - 1 - i) for i in range(len(prior))]
    daily = {WINNER: {day: Bar(price, price * 1.005, price * 0.995, price) for day, price in zip(prior, closes)}}
    universe = tmp_path / "universe.json"
    atomic_write_json(universe, [WINNER])
    rows = {(WINNER, DAY): _minutes(session)}
    control = _replay(tmp_path, [session], rows, daily, entry_mode="pure_rules", universe_path=universe)
    report_lane = _replay(tmp_path, [session], rows, daily)
    assert control["source_runs"] == 0
    assert control["open_positions"][0]["entry_execution"] == report_lane["open_positions"][0]["entry_execution"]
    assert control["open_positions"][0]["opened_at"] == _at(session, 6).isoformat()
    assert control["experiment_manifest"]["minute_price_inputs"] == report_lane["experiment_manifest"]["minute_price_inputs"]

    no_next = _replay(tmp_path, [session], {(WINNER, DAY): _minutes(session, missing=(6,))}, daily,
                      entry_mode="pure_rules", universe_path=universe)
    assert no_next["open_positions"] == []
    assert no_next["pending_entry_outcomes"] == {"EXPIRED": 1}
    assert no_next["minute_coverage"]["ratio"] == pytest.approx(0.8)
    assert no_next["evidence_class"] == "MINUTE_REPLAY_RESEARCH_ONLY"


def test_compare_modes_cli_shares_frozen_inputs_and_writes_korean_report(tmp_path, monkeypatch):
    session = _session()
    archive, store, out = (tmp_path / name for name in ("archive", "minute", "reports"))
    _report(archive, _at(session, -60), [WINNER])
    _report(archive, _at(session, 3), [LOSER])
    panel = tmp_path / "daily.json"
    atomic_write_json(panel, {"market": "KR", "price_basis": "unadjusted",
                              "rows": [{"ticker": WINNER, "date": DAY.isoformat(),
                                        "open": 100, "high": 120, "low": 80, "close": 100}]})
    _publish(store, "KR", WINNER, DAY, _minutes(session, {9: Bar(115, 115, 115, 115)}), {})
    monkeypatch.setattr(autotrader_replay, "_sessions",
                        lambda _market, start, end: [session] if start <= DAY <= end else [])
    monkeypatch.setattr(autotrader_replay, "_real_kis_client", lambda: pytest.fail("external API"))
    args = ["--archive-dir", str(archive), "--market", "kr", "--start", DAY.isoformat(), "--end", DAY.isoformat(),
            "--daily-bars", str(panel), "--minute-store", str(store), "--out-dir", str(out)]
    assert autotrader_replay.main([*args, "--compare-modes"]) == 0
    result = json.loads(next(out.glob("*-compare-modes.json")).read_text(encoding="utf-8"))
    daily, minute = (result["modes"][mode] for mode in ("daily", "minute"))
    assert daily["trades"][0]["exit_reason"].startswith("손절가 도달")
    assert minute["trades"][0]["exit_reason"].startswith("목표가 달성")
    first, second = (r["experiment_manifest"] for r in (daily, minute))
    for key in ("code_revision", "code_revision_dirty", "policy_sha256", "sessions_sha256", "runs", "benchmark_price_sha256"):
        assert first[key] == second[key]
    assert first["parameters"]["report_cutoff"] == second["parameters"]["report_cutoff"] == "before_open"
    text = next(out.glob("*-compare-modes.md")).read_text(encoding="utf-8")
    assert "| 지표 | 일봉 | 분봉 |" in text and "## 청산 사유별 손익" in text
    assert autotrader_replay.main([*args, "--price-mode", "minute"]) == 0
    assert next(out.glob("*-minute.json")).is_file()


def test_daily_default_matches_explicit_mode_and_ignores_the_minute_loader(tmp_path):
    session = _session()
    _report(tmp_path, _at(session, -60), [WINNER])
    args = (tmp_path, "KR", DAY, DAY)
    options = dict(sessions=[session], policy=POLICY,
                   bars_loader=lambda _market, _ticker, _start, _end: {DAY: Bar(100, 120, 80, 100)})
    default = replay_autotrader(*args, **options)
    explicit = replay_autotrader(*args, **options, price_mode="daily",
                                 minute_bars_loader=lambda *_: pytest.fail("daily read minute data"))
    assert explicit == default
    assert explicit["trades"][0]["opened_at"] == _at(session, 1).isoformat()
    assert explicit["trades"][0]["sell_price"] == pytest.approx(80 * (1 - POLICY.slippage_bps / 10_000))
    assert explicit["evidence_class"] == "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY"
