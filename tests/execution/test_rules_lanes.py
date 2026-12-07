from __future__ import annotations

from datetime import date, datetime, timedelta
import hashlib
import json
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution import autotrader_replay
from tradingagents.execution.autotrader_replay import Bar, archived_bars_loader, replay_autotrader
from tradingagents.execution.lane_comparison import _paired_interval, compare_lanes, main, write_comparison_report
from tradingagents.execution.prism_autotrader import (
    ENTRY_MODES,
    AutotraderPolicy,
    PrismAutoTrader,
    initialize_autotrader_db,
    load_autotrader_policy,
    summarize_profit_capture,
)
from tradingagents.execution.rules_signal import llm_veto_reason, market_exposure_state, pure_rules_trade_plan, trend_entry_signal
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


def test_atr_widens_price_only_stop_and_target_and_reduces_size():
    gentle = _trend(10_000, 0.4)
    volatile = {day: Bar(bar.open, bar.close * 1.02, bar.close * 0.95, bar.close)
                for day, bar in gentle.items()}
    first = pure_rules_trade_plan(gentle, DAYS[0], min_stop_pct=2.0)
    second = pure_rules_trade_plan(volatile, DAYS[0], min_stop_pct=2.0)
    assert first is not None and second is not None
    assert second.stop_price == pytest.approx(9300) and second.stop_price < first.stop_price
    assert second.target_price == pytest.approx(11_400) and second.target_price > first.target_price
    assert second.slot_fraction == pytest.approx(2.0 / 7.0) and second.slot_fraction < first.slot_fraction
    assert pure_rules_trade_plan({}, DAYS[0], min_stop_pct=2.0) is None
    volatile[DAYS[0]] = Bar(1, 1, 1, 1)
    volatile[DAYS[1]] = Bar(100_000, 100_000, 100_000, 100_000)
    assert pure_rules_trade_plan(volatile, DAYS[0], min_stop_pct=2.0) == second


# --- policy and storage ---------------------------------------------------------------------------

def test_new_policy_fields_default_to_current_behaviour_and_load_from_enabled_json(tmp_path):
    policy = AutotraderPolicy()
    assert (policy.entry_mode, policy.loss_reentry_cooldown_hours, policy.exposure_mode) == ("llm_gate", 0, "off")
    with pytest.raises(ValueError):
        AutotraderPolicy(entry_mode="vibes")
    with pytest.raises(ValueError):
        AutotraderPolicy(entry_mode="pure_rules")  # only the research replay accepts this mode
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
    assert bought["rules_only"] == {"111111", "222222"}     # trend rule alone screens entry
    assert bought["rules_llm_veto"] == {"111111"}           # rules decide, LLM objection blocks 222222


def test_pure_rules_uses_no_llm_report_fields(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), [
        dict(_cand("444444", 50_000, stance="BEARISH", action="AVOID", risk="EXIT"),
             stop_loss=39_999, target_price=40_000, conditional_entry_plan={"pullback_high": 1.0}),
        _cand("111111", 10_000),
    ])
    universe = tmp_path / "universe.json"
    universe.write_text('["444444", "444444.KS", "555555"]', encoding="utf-8")

    def forbidden(*args, **kwargs):
        pytest.fail("pure_rules accessed the LLM report pipeline")

    monkeypatch.setattr(autotrader_replay, "_copy_runs", forbidden)
    monkeypatch.setattr(PrismAutoTrader, "_latest_market_run", forbidden)
    bars = {"111111": {**_trend(10_000, 0.4), **_flat_window(10_000)},
            "444444": {**_trend(10_000, 0.4), DAYS[0]: Bar(10_000, 12_000, 9_950, 10_000)},
            "555555": {**_trend(10_000, 0.4), DAYS[0]: Bar(10_000, 12_000, 9_000, 10_000)}}
    policy = AutotraderPolicy(kr_initial_capital=100_000, max_slots=2, max_same_sector=2,
                              fee_bps=0, slippage_bps=0, kr_sell_tax_bps=0)
    summary = replay_autotrader(root, "KR", DAYS[0], DAYS[0], sessions=SESSIONS[:1], bars_loader=_loader(bars),
                                policy=policy, entry_mode="pure_rules", universe_path=universe)
    assert _bought(summary) == {"444444", "555555"}
    assert summary["source_runs"] == 0
    manifest = summary["experiment_manifest"]
    assert manifest["runs"] == []
    assert manifest["parameters"]["universe"]["tickers"] == ["444444", "555555"]
    assert manifest["parameters"]["universe"]["file_sha256"] == hashlib.sha256(universe.read_bytes()).hexdigest()
    winner, loser = sorted(summary["trades"], key=lambda trade: trade["ticker"])
    plan = pure_rules_trade_plan(_trend(10_000, 0.4), DAYS[0], min_stop_pct=policy.min_stop_distance_pct)
    assert winner["quantity"] == loser["quantity"] == int(50_000 * plan.slot_fraction / 10_000) == 2
    assert winner["sell_price"] == pytest.approx(plan.target_price)
    assert loser["sell_price"] == 9_000 and "손절" in loser["exit_reason"]
    assert all(trade["opened_at"].endswith("09:01:00+09:00") for trade in summary["trades"])
    assert summary["average_exposure_pct"] == 0 and summary["exposure_adjusted_return_pct"] is None


def test_default_pure_rules_universe_is_frozen_before_first_open(lane_archive):
    available = {**_trend(10_000, 0.4), **_flat_window(10_000)}
    stale = {day: bar for day, bar in available.items() if day != HISTORY[-1]}
    table = {"005930": available, "000660": stale,
             "005380": _flat_window(10_000), "035420": {None: Bar(100, 101, 99, 100),
                 DAYS[-1] + timedelta(days=1): Bar(100, 101, 99, 100), HISTORY[-1]: Bar(100, 1, 99, 100)},
             "111111": available}

    # Deliberately ignore requested loader dates to exercise local validation.
    summary = replay_autotrader(lane_archive, "KR", DAYS[0], DAYS[0], sessions=SESSIONS[:1],
                                bars_loader=lambda market, ticker, start, end: table.get(ticker, {}),
                                entry_mode="pure_rules")
    assert _bought(summary) == {"005930"}
    receipt = summary["experiment_manifest"]["parameters"]["universe"]
    assert receipt["tickers"] == ["000660", "005930"]
    assert receipt["eligibility_before"] == DAYS[0].isoformat()
    summary = replay_autotrader(lane_archive, "KR", DAYS[0], DAYS[0], sessions=SESSIONS[:1],
                                bars_loader=_loader({}), entry_mode="pure_rules")
    assert summary["experiment_manifest"]["parameters"]["universe"]["tickers"] == []
    assert not _bought(summary) and summary["total_return_pct"] == 0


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
                trade_notionals=(500_000.0,) * 40,
                trade_net_pnls=(60_000.0,) * 24 + (-30_000.0,) * 16, average_exposure_pct=60.0,
                trade_exit_reasons=("TARGET",) * 24 + ("STOP_LOSS",) * 16, market="KR")
    base.update(overrides)
    return LaneRecord(**base)


@pytest.fixture
def signal_audit_path(tmp_path):
    path = tmp_path / "signal_alpha.json"
    path.write_text(json.dumps({"parameters": {"market": "KR"}, "gate": {"verdict": "PASS"}}), encoding="utf-8")
    return path


def test_promotion_requires_forward_record_index_beat_and_shallower_drawdown(signal_audit_path):
    ok = evaluate_satellite_promotion(_record(), signal_audit_path=signal_audit_path)
    assert ok["eligible"] and ok["allocation"]["status"] == "NOT_SET"

    def codes(record):
        verdict = evaluate_satellite_promotion(record, signal_audit_path=signal_audit_path)
        return {blocker["code"] for blocker in verdict["blockers"]}

    assert codes(_record(evidence="replay")) == {"REPLAY_EVIDENCE_ONLY"}
    assert codes(_record(total_return_pct=7.0)) == {"DOES_NOT_BEAT_INDEX"}
    assert codes(_record(max_drawdown_pct=-12.0)) == {"DEEPER_DRAWDOWN_THAN_INDEX", "DEEPER_DRAWDOWN_THAN_EXPOSURE_ADJUSTED_INDEX"}
    assert codes(_record(sessions=40)) == {"TOO_FEW_SESSIONS"}
    # Tiny trades do not count toward the 40 closed trades.
    assert codes(_record(trade_notionals=(50_000.0,) * 40)) == {"TOO_FEW_CLOSED_TRADES"}
    assert codes(_record(benchmark_return_pct=None)) == {"BENCHMARK_UNAVAILABLE"}


def test_satellite_steps_are_the_investors_input(tmp_path, signal_audit_path):
    path = tmp_path / "promotion.json"
    path.write_text(json.dumps({"satellite_steps_pct": [10, 20, 30], "core_account": "ISA", "unknown": 1}), encoding="utf-8")
    criteria = load_promotion_criteria(path)
    first = evaluate_satellite_promotion(_record(), criteria, signal_audit_path=signal_audit_path)
    assert first["allocation"] == {"status": "READY", "current_pct": 0.0, "next_pct": 10.0, "steps_pct": [10.0, 20.0, 30.0]}
    assert first["core_account"] == "ISA"
    at_max = evaluate_satellite_promotion(_record(), criteria, current_satellite_pct=30,
                                          signal_audit_path=signal_audit_path)
    assert at_max["allocation"]["status"] == "AT_MAX"
    blocked = evaluate_satellite_promotion(_record(total_return_pct=1.0), criteria, signal_audit_path=signal_audit_path)
    assert blocked["allocation"]["next_pct"] is None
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
    assert 0 < lanes["llm_gate"]["average_exposure_pct"] < 100
    assert all(pair["status"] == "insufficient_sessions" and pair["ci95_pct"] is None
               for pair in comparison["paired_daily_return_differences"])
    assert all(not lane["promotion"]["eligible"] for lane in lanes.values())  # replay never promotes
    paths = write_comparison_report(comparison, tmp_path / "out")
    text = paths["markdown"].read_text(encoding="utf-8")
    assert "진입 방식별 비교" in text and "규칙 + LLM 거부권" in text and "069500" in text
    assert "평균 투자 비중" in text and "20거래일 블록 95% 구간" in text
    assert json.loads(paths["json"].read_text(encoding="utf-8"))["schema"] == "tradingagents.lane-comparison/v1"


def test_pure_control_uses_only_reports_known_before_each_open(tmp_path):
    archive = tmp_path / "archive"
    _run(archive, SESSIONS[0][1], [_cand("111111", 10_000)])  # exactly at the open: it missed that session
    loader = _loader(_lane_bars())
    policy = AutotraderPolicy(session_entry_ttl_hours=30)
    kwargs = dict(bars_loader=loader, policy=policy, sessions=SESSIONS[:2])
    legacy = compare_lanes(archive, "KR", DAYS[0], DAYS[1], lanes=("llm_gate",), **kwargs)
    study = compare_lanes(archive, "KR", DAYS[0], DAYS[1], lanes=("llm_gate", "pure_rules"), **kwargs)
    assert legacy["lanes"]["llm_gate"]["daily_returns_pct"][str(DAYS[0])] < 0
    report_lane = study["lanes"]["llm_gate"]
    assert report_lane["daily_returns_pct"][str(DAYS[0])] == 0
    assert report_lane["daily_returns_pct"][str(DAYS[1])] < 0
    assert report_lane["experiment_manifest"]["parameters"]["report_cutoff"] == "before_open"
    assert study["lanes"]["pure_rules"]["experiment_manifest"]["runs"] == []
    assert [(p["lane"], p["reference_lane"]) for p in study["paired_daily_return_differences"]] == [
        ("llm_gate", "pure_rules")]


@pytest.mark.parametrize("completed, fills", [
    ("08:45:00", True), ("09:30:00", True), ("09:59:59", True), ("10:00:00", False),
])
def test_strict_replay_fills_at_official_krx_csat_open(tmp_path, completed, fills):
    day = date(2026, 11, 19)
    archive = tmp_path / "archive"
    _run(archive, datetime.fromisoformat(f"{day}T{completed}+09:00"), [_cand("111111", 10_000)])
    bars = _loader({"111111": {day: Bar(10_000, 10_010, 9_990, 10_000)}})

    summary = replay_autotrader(archive, "KR", day, day, bars_loader=bars, reports_at_open=True)

    assert summary["trades"] == []
    positions = summary["open_positions"]
    assert [datetime.fromisoformat(p["opened_at"]).astimezone(SEOUL).isoformat() for p in positions] == (
        ["2026-11-19T10:01:00+09:00"] if fills else [])
    if fills:
        assert positions[0]["ticker"] == "111111" and positions[0]["quantity"] > 0
        assert positions[0]["buy_price"] == pytest.approx(10_000 * 1.0005)


def test_adding_control_preserves_legacy_fills_when_reports_were_known_at_open(lane_archive):
    kwargs = dict(bars_loader=_loader(_lane_bars()), sessions=SESSIONS[:2])
    legacy = compare_lanes(lane_archive, "KR", DAYS[0], DAYS[1], **kwargs)
    study = compare_lanes(lane_archive, "KR", DAYS[0], DAYS[1], lanes=(*ENTRY_MODES, "pure_rules"), **kwargs)
    assert set(legacy["lanes"]) == set(ENTRY_MODES)
    assert len(study["paired_daily_return_differences"]) == 6
    for lane in ENTRY_MODES:
        assert {k: v for k, v in legacy["lanes"][lane].items() if k != "experiment_manifest"} == {
            k: v for k, v in study["lanes"][lane].items() if k != "experiment_manifest"}


def test_paired_bootstrap_preserves_blocks_and_repeats_for_a_fixed_seed():
    days = [(DAYS[0] + timedelta(days=i)).isoformat() for i in range(67)]
    # Every 20-session block has exactly the same sum. An iid resample would have a nonzero spread.
    right = {day: i / 4 for i, day in enumerate(days[:60])}
    left = {day: right[day] + i % 20 for i, day in enumerate(right)}
    assert _paired_interval(left, right) == {"paired_sessions": 60, "mean_daily_difference_pct": 9.5,
                                              "ci95_pct": [9.5, 9.5], "status": "ok"}
    left = {day: float(i // 20) for i, day in enumerate(days)}
    right = dict.fromkeys(reversed(days), 0.0)
    first = _paired_interval(left, right)
    assert first == _paired_interval(left, right)
    assert first["ci95_pct"][0] < first["mean_daily_difference_pct"] < first["ci95_pct"][1]
    assert _paired_interval(right, left)["ci95_pct"] == [-value for value in reversed(first["ci95_pct"])]
    left.pop(days[5])
    assert _paired_interval(left, right)["status"] == "incomplete_pairs"
    assert _paired_interval({}, {})["status"] == "insufficient_sessions"


def test_archived_bars_admits_only_valid_dated_rows_and_drops_conflicts(tmp_path):
    path = tmp_path / "daily.json"
    row = {"ticker": "005930", "open": 100, "high": 102, "low": 99, "close": 101}
    atomic_write_json(path, {"market": "KR", "price_basis": "unadjusted", "rows": [
        dict(row, date=str(DAYS[0])), dict(row, ticker="005930.KS", date=str(DAYS[0])),
        dict(row, date=str(DAYS[1])), dict(row, date=str(DAYS[1]), close=102), dict(row, date=str(DAYS[1])),
        dict(row, date=str(DAYS[2])), dict(row, date=str(DAYS[3]), close=200),
        row, dict(row, date="2026-02-30"), dict(row, date="20261126"),
    ]})
    load = archived_bars_loader(path, "KR")
    assert load("KR", "005930.KS", DAYS[0], DAYS[1]) == {DAYS[0]: Bar(100, 102, 99, 101)}
    assert load("KR", "005930", DAYS[3], DAYS[3]) == {}
    assert load("KR", "005930", DAYS[0], DAYS[2]) == dict.fromkeys((DAYS[0], DAYS[2]), Bar(100, 102, 99, 101))
    assert load("US", "005930", DAYS[0], DAYS[-1]) == {}


def test_opt_in_comparison_cli_uses_the_local_archive_price_panel(tmp_path, monkeypatch):
    def forbidden():
        pytest.fail("offline comparison initialized KIS")

    monkeypatch.setattr(autotrader_replay, "_real_kis_client", forbidden)
    archive, out_dir = tmp_path / "archive", tmp_path / "out"
    table = {"005930": {**_trend(10_000, 0.4), **_flat_window(10_000)},
             "069500": _flat_window(100)}
    rows = [{"ticker": ticker, "date": str(day), "open": b.open, "high": b.high, "low": b.low, "close": b.close}
            for ticker, bars in table.items() for day, b in bars.items()]
    atomic_write_json(archive / "replay" / "daily-bars-kr.json", {"market": "KR", "price_basis": "unadjusted", "rows": rows})
    assert main(["--archive-dir", str(archive), "--market", "KR", "--start", str(DAYS[0]), "--end", str(DAYS[1]),
                 "--include-pure-rules", "--out-dir", str(out_dir)]) == 0
    result = json.loads(next(out_dir.glob("*-pure-rules.json")).read_text(encoding="utf-8"))
    assert set(result["lanes"]) == {*ENTRY_MODES, "pure_rules"}
    pure = result["lanes"]["pure_rules"]
    assert pure["experiment_manifest"]["parameters"]["universe"]["tickers"] == ["005930"]
    assert pure["average_exposure_pct"] > 0
    assert pure["exposure_adjusted_return_pct"] < 0  # fills pay slippage and fees even on flat closes
    assert "순수 규칙(고정 유니버스)" in next(out_dir.glob("*.md")).read_text(encoding="utf-8")


def test_comparison_report_shows_benchmark_drawdown_unverified_when_path_incomplete(lane_archive, tmp_path):
    """An intermediate-close gap leaves the endpoint return but nulls the drawdown; the report must not crash on it."""
    comparison = compare_lanes(lane_archive, "KR", DAYS[0], DAYS[-1], bars_loader=_loader(_lane_bars()), sessions=SESSIONS)
    comparison["benchmark"] = {**comparison["benchmark"], "total_return_pct": -2.0, "max_drawdown_pct": None}
    text = write_comparison_report(comparison, tmp_path / "out")["markdown"].read_text(encoding="utf-8")
    assert "-2.00% (최대 낙폭 미확인(경로 불완전))" in text
