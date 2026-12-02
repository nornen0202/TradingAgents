from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.autotrader_replay import Bar, replay_autotrader
from tradingagents.execution.lane_comparison import compare_lanes, write_comparison_report
from tradingagents.execution.prism_autotrader import (
    AutotraderPolicy,
    initialize_autotrader_db,
    load_autotrader_policy,
    summarize_profit_capture,
)
from tradingagents.execution.rules_signal import llm_veto_reason, market_exposure_state, trend_entry_signal
from tradingagents.execution.satellite_promotion import (
    LaneRecord,
    PromotionCriteria,
    evaluate_satellite_promotion,
    load_promotion_criteria,
)

SEOUL = ZoneInfo("Asia/Seoul")
DAYS = [date(2026, 11, 23), date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 26)]
SESSIONS = [(d, datetime(d.year, d.month, d.day, 9, 0, tzinfo=SEOUL), datetime(d.year, d.month, d.day, 15, 30, tzinfo=SEOUL))
            for d in DAYS]


def _weekdays(start: date, end: date) -> list[date]:
    out, day = [], start
    while day <= end:
        if day.weekday() < 5:
            out.append(day)
        day += timedelta(days=1)
    return out


HISTORY = _weekdays(date(2026, 3, 2), date(2026, 11, 20))


def _trend(last_close: float, daily_pct: float, days: list[date] = HISTORY) -> dict[date, Bar]:
    """Bars that end at ``last_close`` on the final day and move ``daily_pct`` per session before it."""
    bars, n = {}, len(days)
    for i, day in enumerate(days):
        close = last_close / ((1 + daily_pct / 100.0) ** (n - 1 - i))
        bars[day] = Bar(close, close * 1.005, close * 0.995, close)
    return bars


def _flat_window(price: float) -> dict[date, Bar]:
    return {d: Bar(price, price * 1.005, price * 0.995, price) for d in DAYS}


def _loader(table):
    def load(market, ticker, start, end):
        return {d: b for d, b in table.get(ticker, {}).items() if start <= d <= end}
    return load


def _run(archive, finished, candidates, *, suffix="kr_full"):
    run = archive / "runs" / "2026" / f"{finished:%Y%m%dT%H%M%S}_{suffix}"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                                         "finished_at": finished.isoformat()})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"}, "candidates": candidates})


def _cand(ticker, price, *, stance="BULLISH", action="STARTER_NOW", risk="NONE"):
    return {"canonical_ticker": ticker, "stance": stance, "suggested_action_now": action, "risk_action": risk,
            "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
            "position_metrics": {"current_price": price, "currency": "KRW"}, "data_health": {}}


# --- pure rules -----------------------------------------------------------------------------------

def test_trend_signal_uses_only_prior_bars_and_flags_downtrends():
    up = _trend(10_000, 0.4)
    sig = trend_entry_signal(up, DAYS[0])
    assert sig.eligible and 8.0 <= sig.score <= 10.0
    assert 3.0 <= sig.stop_distance_pct <= 7.0
    # A crash on the decision day itself is invisible: no look-ahead.
    peeked = dict(up)
    peeked[DAYS[0]] = Bar(5_000, 5_000, 1_000, 1_000)
    assert trend_entry_signal(peeked, DAYS[0]) == sig

    down = trend_entry_signal(_trend(10_000, -0.3), DAYS[0])
    assert not down.eligible and "not_in_uptrend" in down.reasons
    short = trend_entry_signal(dict(list(up.items())[-30:]), DAYS[0])
    assert not short.eligible and short.reasons[0].startswith("insufficient_history")


def test_exposure_state_from_index_position_and_drawdown():
    assert market_exposure_state(_trend(100, 0.2), DAYS[0]).state == "UPTREND"
    falling = market_exposure_state(_trend(100, -0.3), DAYS[0])
    assert falling.state == "CORRECTION" and falling.slot_ratio == 0.0
    # Still above the 120-day line but 10%+ off the high: one condition only.
    peak_then_dip = _trend(100, 0.3)
    last = HISTORY[-12:]
    for i, day in enumerate(last):
        peak_then_dip[day] = Bar(1, 1, 1, 100 * (1 - 0.011 * (i + 1)))
    state = market_exposure_state(peak_then_dip, DAYS[0], under_pressure_slot_ratio=0.4)
    assert state.state == "UNDER_PRESSURE" and state.slot_ratio == 0.4
    assert market_exposure_state({}, DAYS[0]).state == "UPTREND"  # fail open, like Market Pulse


def test_llm_veto_listens_only_to_explicit_objections():
    assert llm_veto_reason({"stance": "BEARISH"}) == "llm_stance:BEARISH"
    assert llm_veto_reason({"stance": "NEUTRAL", "risk_action": "REDUCE_RISK"}) == "llm_risk_action:REDUCE_RISK"
    assert llm_veto_reason({"stance": "NEUTRAL", "suggested_action_now": "WAIT"}) is None
    assert llm_veto_reason({}) is None


# --- policy and storage ---------------------------------------------------------------------------

def test_new_policy_fields_default_to_current_behaviour_and_load_from_enabled_json(tmp_path):
    policy = AutotraderPolicy()
    assert (policy.entry_mode, policy.loss_reentry_cooldown_hours, policy.exposure_mode) == ("llm_gate", 0, "off")
    with pytest.raises(ValueError):
        AutotraderPolicy(entry_mode="vibes")
    with pytest.raises(ValueError):
        AutotraderPolicy(exposure_mode="sometimes")
    lane = tmp_path / "autotrader"
    atomic_write_json(lane / "enabled.json", {"mode": "shadow", "entry_mode": "rules_llm_veto",
                                              "loss_reentry_cooldown_hours": 24, "exposure_mode": "shadow",
                                              "season_started_at": "2026-12-01"})
    loaded = load_autotrader_policy(lane)
    assert (loaded.entry_mode, loaded.loss_reentry_cooldown_hours, loaded.exposure_mode) == ("rules_llm_veto", 24, "shadow")


def test_trade_column_migration_is_idempotent_on_an_existing_database(tmp_path):
    db = tmp_path / "paper" / "autotrader.sqlite"
    initialize_autotrader_db(db)
    with sqlite3.connect(db) as conn:  # simulate a database created before the column existed
        conn.execute("ALTER TABLE autotrader_trades DROP COLUMN max_favorable_pct")
        conn.execute(
            "INSERT INTO autotrader_trades (intent_id, market, ticker, mode, quantity, buy_price, sell_price, fee_and_tax, "
            "net_pnl, return_pct, slot_fraction, holding_days, exit_reason, opened_at, closed_at) "
            "VALUES ('old','KR','111111','shadow',1,100,110,0,10,10,1,3,'x','2026-11-01','2026-11-04')")
    initialize_autotrader_db(db)
    initialize_autotrader_db(db)
    with sqlite3.connect(db) as conn:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(autotrader_trades)")]
        assert cols.count("max_favorable_pct") == 1
        assert conn.execute("SELECT COUNT(*) FROM autotrader_trades").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM autotrader_accounts").fetchone()[0] == 2


# --- lanes through the real trader ----------------------------------------------------------------

@pytest.fixture
def lane_archive(tmp_path):
    root = tmp_path / "archive"
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), [
        _cand("111111", 10_000),                     # uptrend, LLM bullish
        _cand("222222", 10_000, stance="BEARISH"),   # uptrend, LLM objects
        _cand("333333", 10_000),                     # downtrend, LLM bullish
    ])
    return root


def _lane_bars():
    table = {}
    for ticker, pct in (("111111", 0.4), ("222222", 0.4), ("333333", -0.3)):
        table[ticker] = {**_trend(10_000, pct), **_flat_window(10_000)}
    table["069500"] = {**_trend(100, 0.2), **{d: Bar(100, 101, 99, 100) for d in DAYS}}
    return table


def _bought(summary):
    return {t["ticker"] for t in summary["trades"]} | {p["ticker"] for p in summary["open_positions"]}


def test_entry_modes_buy_different_names_from_the_same_reports(lane_archive):
    loader = _loader(_lane_bars())
    bought = {mode: _bought(replay_autotrader(lane_archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                              bars_loader=loader, policy=AutotraderPolicy(entry_mode=mode)))
              for mode in ("llm_gate", "rules_only", "rules_llm_veto")}
    assert bought["llm_gate"] == {"111111", "333333"}       # follows the LLM, buys the downtrend too
    assert bought["rules_only"] == {"111111", "222222"}     # ignores the LLM entirely
    assert bought["rules_llm_veto"] == {"111111"}           # rules decide, LLM objection blocks 222222


def test_live_exposure_cap_blocks_new_entries_in_a_correction(lane_archive):
    table = _lane_bars()
    table["069500"] = {**_trend(100, -0.3), **{d: Bar(100, 101, 99, 100) for d in DAYS}}
    loader = _loader(table)
    live = replay_autotrader(lane_archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS, bars_loader=loader,
                             policy=AutotraderPolicy(exposure_mode="live"))
    assert _bought(live) == set() and live["pending_entry_outcomes"].get("QUEUED", 0) + live["pending_entry_outcomes"].get("EXPIRED", 0) == 2
    shadow = replay_autotrader(lane_archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS, bars_loader=loader,
                               policy=AutotraderPolicy(exposure_mode="shadow"))
    assert _bought(shadow) == {"111111", "333333"}  # shadow only records the state


def test_loss_reentry_cooldown_blocks_the_next_reports_rebuy(tmp_path):
    root = tmp_path / "archive"
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), [_cand("444444", 10_000)])
    _run(root, datetime(2026, 11, 23, 18, 0, tzinfo=SEOUL), [_cand("444444", 10_000)], suffix="kr_full_b")
    bars = {DAYS[0]: Bar(10_000, 10_050, 9_000, 9_100), DAYS[1]: Bar(10_000, 10_050, 9_950, 10_000),
            DAYS[2]: Bar(10_000, 10_050, 9_950, 10_000), DAYS[3]: Bar(10_000, 10_050, 9_950, 10_000)}
    loader = _loader({"444444": bars})

    def entries(hours):
        s = replay_autotrader(root, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS, bars_loader=loader,
                              policy=AutotraderPolicy(loss_reentry_cooldown_hours=hours))
        return s, len(s["trades"]) + len(s["open_positions"])

    no_cooldown, count = entries(0)
    assert count == 2 and no_cooldown["trades"][0]["return_pct"] < 0
    assert no_cooldown["trades"][0]["max_favorable_pct"] == pytest.approx(0.0, abs=1e-6)
    _, count = entries(48)
    assert count == 1


def test_max_favorable_move_is_recorded_and_summarised(tmp_path):
    root = tmp_path / "archive"
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), [_cand("555555", 10_000)])
    bars = {DAYS[0]: Bar(10_000, 10_100, 9_950, 10_050), DAYS[1]: Bar(11_600, 11_700, 11_500, 11_600),
            DAYS[2]: Bar(12_500, 12_600, 12_400, 12_500), DAYS[3]: Bar(12_500, 12_600, 12_400, 12_500)}
    summary = replay_autotrader(root, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS, bars_loader=_loader({"555555": bars}))
    trade = summary["trades"][0]
    assert trade["max_favorable_pct"] == pytest.approx((11_600 / (10_000 * 1.0005) - 1) * 100, rel=1e-4)
    capture = summary["profit_capture"]
    assert capture["measured_trades"] == 1 and capture["big_move_trades"] == 0  # +16% is under the 20% bar
    assert summarize_profit_capture([{"return_pct": 1.0}])["measured_trades"] == 0  # legacy rows are skipped


# --- promotion gate and comparison report -----------------------------------------------------------

def _record(**overrides):
    base = dict(name="rules_only", evidence="forward", sessions=70, initial_capital=10_000_000,
                total_return_pct=12.0, max_drawdown_pct=-4.0, benchmark_ticker="069500",
                benchmark_return_pct=8.0, benchmark_max_drawdown_pct=-9.0,
                trade_notionals=tuple([500_000.0] * 22),
                trade_net_pnls=tuple([60_000.0] * 14 + [-30_000.0] * 8), average_exposure_pct=60.0)
    base.update(overrides)
    return LaneRecord(**base)


def test_promotion_requires_forward_record_index_beat_and_shallower_drawdown():
    ok = evaluate_satellite_promotion(_record())
    assert ok["eligible"] and ok["allocation"]["status"] == "NOT_SET"
    codes = lambda r: {b["code"] for b in evaluate_satellite_promotion(r)["blockers"]}
    assert codes(_record(evidence="replay")) == {"REPLAY_EVIDENCE_ONLY"}
    assert codes(_record(total_return_pct=7.0)) == {"DOES_NOT_BEAT_INDEX"}
    assert codes(_record(max_drawdown_pct=-12.0)) == {"DEEPER_DRAWDOWN_THAN_INDEX", "DEEPER_DRAWDOWN_THAN_EXPOSURE_ADJUSTED_INDEX"}
    assert codes(_record(sessions=40)) == {"TOO_FEW_SESSIONS"}
    # Tiny trades do not count toward the 20 closed trades.
    assert codes(_record(trade_notionals=tuple([50_000.0] * 30))) == {"TOO_FEW_CLOSED_TRADES"}
    assert codes(_record(benchmark_return_pct=None)) == {"BENCHMARK_UNAVAILABLE"}


def test_satellite_steps_are_the_investors_input(tmp_path):
    path = tmp_path / "promotion.json"
    path.write_text(json.dumps({"satellite_steps_pct": [10, 20, 30], "core_account": "ISA", "unknown": 1}), encoding="utf-8")
    criteria = load_promotion_criteria(path)
    first = evaluate_satellite_promotion(_record(), criteria)
    assert first["allocation"] == {"status": "READY", "current_pct": 0.0, "next_pct": 10.0, "steps_pct": [10.0, 20.0, 30.0]}
    assert first["core_account"] == "ISA"
    assert evaluate_satellite_promotion(_record(), criteria, current_satellite_pct=30)["allocation"]["status"] == "AT_MAX"
    assert evaluate_satellite_promotion(_record(total_return_pct=1.0), criteria)["allocation"]["next_pct"] is None
    with pytest.raises(ValueError):
        PromotionCriteria(satellite_steps_pct=(30, 10))
    assert load_promotion_criteria(tmp_path / "missing.json") == PromotionCriteria()


def test_lane_comparison_report_answers_whether_the_llm_adds_value(lane_archive, tmp_path):
    comparison = compare_lanes(lane_archive, "KR", DAYS[0], DAYS[-1], bars_loader=_loader(_lane_bars()), sessions=SESSIONS)
    lanes = comparison["lanes"]
    assert set(lanes) == {"llm_gate", "rules_only", "rules_llm_veto"}
    assert lanes["rules_only"]["excess_vs_rules_only_pct"] is None
    assert lanes["llm_gate"]["excess_vs_rules_only_pct"] == pytest.approx(
        lanes["llm_gate"]["total_return_pct"] - lanes["rules_only"]["total_return_pct"], abs=1e-3)
    assert all(not lane["promotion"]["eligible"] for lane in lanes.values())  # replay never promotes
    paths = write_comparison_report(comparison, tmp_path / "out")
    text = paths["markdown"].read_text(encoding="utf-8")
    assert "진입 방식별 비교" in text and "규칙 + LLM 거부권" in text and "069500" in text
    assert json.loads(paths["json"].read_text(encoding="utf-8"))["schema"] == "tradingagents.lane-comparison/v1"
