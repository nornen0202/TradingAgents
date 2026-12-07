from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.dataflows.minute_store import MinuteBar
from tradingagents.execution.autotrader_replay import (
    Bar,
    _PreparedRuns,
    _ReplayStudy,
    _copy_runs,
    archived_bars_loader,
    replay_autotrader,
)
from tradingagents.execution.exit_design_plan import EXIT_DESIGNS
from tradingagents.execution.exit_design_study import (
    GRID_SHA256,
    _ArchiveInventory,
    _benchmark,
    _covered_sessions,
    _fold,
    _study_lane,
    deflated_sharpe_ratio,
    run_exit_design_study,
)
from tradingagents.execution.prism_autotrader import AutotraderPolicy
from tradingagents.research_calendar import research_sessions

SEOUL = ZoneInfo("Asia/Seoul")
A, B, C = "111111", "222222", "333333"
FLAT = Bar(100, 100, 100, 100)


def _candidate(ticker, *, grade="BUY", condition=False, **fields):
    decision = {"rating": grade, "entry_action": "WAIT" if condition else "STARTER"}
    row = {"canonical_ticker": ticker, "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
           "confidence": 0.95, "thesis_strength": 0.95, "setup_quality": "COMPELLING",
           "position_metrics": {"current_price": 100, "currency": "KRW"}, "structured_decision": decision}
    if condition:
        row.update(suggested_action_now="WAIT", suggested_action_if_triggered="STARTER_IF_TRIGGERED")
        decision["execution_levels"] = {"levels": [{"level_type": "PULLBACK", "high": 99}]}
    return row | fields


def _report(archive, finished, candidates, *, suffix="kr_full", extra_rows=()):
    run = archive / "runs" / str(finished.year) / f"{finished:%Y%m%dT%H%M%S}_{suffix}"
    started = finished - timedelta(minutes=9)
    rows = [
        {"ticker": row["canonical_ticker"] + ".KS", "status": "success",
         "started_at": started.isoformat(), "finished_at": finished.isoformat(),
         "trade_date": finished.astimezone(SEOUL).date().isoformat(), "decision": row["structured_decision"]}
        for row in candidates
    ]
    atomic_write_json(run / "run.json", {
        "run_id": run.name, "status": "success", "settings": {"market": "KR", "run_mode": "full"},
        "started_at": started.isoformat(), "finished_at": finished.isoformat(), "tickers": [*rows, *extra_rows],
    })
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"}, "candidates": candidates,
    })
    return run


def _loader(table):
    def load(_market, ticker, start, end):
        return {day: bar for day, bar in table.get(ticker, {}).items() if start <= day <= end}
    return load


def _replay(archive, scratch, sessions, bars, *, design=None, controls=False, minute_loader=None, prepared=True):
    start, end = sessions[0][0], sessions[-1][0]
    mode = "pure_rules" if controls else "llm_gate"
    study = None
    if prepared:
        root = scratch / "source"
        receipts = _copy_runs(archive, root, "KR", start, end)
        study = _ReplayStudy(_PreparedRuns(root, receipts), design, {"code_revision": "fixture"})
    return replay_autotrader(
        archive, "KR", start, end, sessions=sessions, bars_loader=bars, reports_at_open=True,
        price_mode="minute" if minute_loader else "daily", minute_bars_loader=minute_loader,
        entry_mode=mode, work_dir=scratch / "ledger", _study=study,
    )


def _day_bar(price):
    return Bar(price, price, price, price)


def _panel(path, table, extra=()):
    rows = [{"ticker": ticker, "date": day.isoformat(), **asdict(bar)}
            for ticker, series in table.items() for day, bar in series.items()]
    atomic_write_json(path, {"market": "KR", "price_basis": "unadjusted", "rows": [*rows, *extra]})


def test_grid_cartesian_product_and_stable_hash():
    assert [design.key for design in EXIT_DESIGNS] == [
        f"{stop}/{target}/{time}"
        for stop in ("policy", "atr1.5", "atr2.0", "atr2.5")
        for target in ("policy", "none")
        for time in (10, 20)
    ]
    rows = [{"key": d.key, "stop": d.stop, "target": d.target, "atr_multiple": d.atr_multiple,
             "time_stop_sessions": d.time_stop_sessions} for d in EXIT_DESIGNS]
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    assert GRID_SHA256 == hashlib.sha256(payload).hexdigest()


def test_dsr_published_treasury_example():
    # The example rounds its daily threshold to 0.1132 before evaluating the CDF.
    assert deflated_sharpe_ratio(2.5 / math.sqrt(250), 0.5 / 250, 100, 1250, -3, 10) == pytest.approx(
        0.9004, abs=0.0002,
    )
    assert deflated_sharpe_ratio(0.2, 0.1, 16, 2, 0, 3) is None


def test_kr_benchmark_uses_etf_costs_and_keeps_legacy_stock_tax_return():
    sessions = research_sessions("KR", date(2026, 11, 4), date(2026, 11, 5))
    bars = {sessions[0][0]: _day_bar(91_660), sessions[-1][0]: _day_bar(84_135)}
    policy = AutotraderPolicy(slippage_bps=5, fee_bps=5, kr_sell_tax_bps=20)
    benchmark = _benchmark("KR", sessions, 10_000_000, policy, _loader({"069500": bars}), None)

    assert benchmark["quantity"] == 108
    assert benchmark["net_return_pct"] == pytest.approx(-8.31686063175, rel=0, abs=1e-12)
    assert benchmark["legacy_stock_sell_tax_net_return_pct"] == -8.498501365949995
    assert benchmark["status"] == "COST_ASSUMPTION_UNVERIFIED"
    assert benchmark["cost_profile"] == {
        "instrument": "kr_domestic_equity_etf", "sell_tax_bps": 0.0, "slippage_bps": 5, "fee_bps": 5,
    }
    assert benchmark["cost_basis"].startswith("KRX/삼성자산운용 공식 안내")


def test_us_benchmark_keeps_original_cost_calculation():
    sessions = research_sessions("US", date(2026, 11, 4), date(2026, 11, 5))
    bars = {sessions[0][0]: _day_bar(100), sessions[-1][0]: _day_bar(98)}
    policy = AutotraderPolicy(slippage_bps=5, fee_bps=5, kr_sell_tax_bps=20)
    benchmark = _benchmark("US", sessions, 1000, policy, _loader({"SPY": bars}), None)
    unit_cost = 100 * (1 + 5 / 10_000) * (1 + 5 / 10_000)
    proceeds = 9 * 98 * ((1 - 5 / 10_000) * (1 - 5 / 10_000))

    assert benchmark["quantity"] == 9
    assert benchmark["net_return_pct"] == (proceeds - 9 * unit_cost) / 1000 * 100
    assert benchmark["status"] == "MEASURED"
    assert "legacy_stock_sell_tax_net_return_pct" not in benchmark


@pytest.mark.parametrize("benchmark_status, excess_status", [
    ("COST_ASSUMPTION_UNVERIFIED", "COST_ASSUMPTION_UNVERIFIED"),
    ("MEASURED", "MEASURED"),
])
def test_fold_attaches_cost_evidence_to_numeric_benchmark_excess(monkeypatch, tmp_path, benchmark_status, excess_status):
    import tradingagents.execution.exit_design_study as study

    day, opened, closed = research_sessions("KR", date(2026, 11, 16), date(2026, 11, 16))[0]
    monkeypatch.setattr(study, "_covered_sessions", lambda *args: {day})
    monkeypatch.setattr(study, "replay_autotrader", lambda *args, **kwargs: {})
    monkeypatch.setattr(study, "_study_lane", lambda *args, **kwargs: {"net_return_pct": 3})
    monkeypatch.setattr(study, "_benchmark", lambda *args: {"net_return_pct": 1, "status": benchmark_status})
    result = _fold(
        archive=tmp_path, prepared=_PreparedRuns(tmp_path, []), inventory=_ArchiveInventory("KR"),
        market="KR", start=day, end=day, sessions=[(day, opened, closed)], bars=_loader({}),
        minute_root=None, minute_loader=None, policy=AutotraderPolicy(), scratch=tmp_path, revision={}, controls=True,
    )
    for lane in result["lanes"]:
        assert lane["excess_vs_benchmark_pct_points"] == 2
        assert lane["benchmark_cost_status"] == benchmark_status
        assert lane["excess_status"] == excess_status


def test_c5_reuses_c3_instant_conditional_and_rating_disagreement(tmp_path):
    day = date(2026, 11, 24)
    opened = datetime.combine(day, datetime.min.time(), SEOUL) + timedelta(hours=9)
    closed = opened + timedelta(minutes=30)
    sessions = [(day, opened, closed)]
    archive = tmp_path / "archive"
    _report(archive, opened - timedelta(minutes=30), [
        _candidate(A, grade="HOLD"), _candidate(B, condition=True), _candidate(C, stance="NEUTRAL"),
    ])
    _report(archive, opened, [_candidate(C)], suffix="at_open")
    _report(archive, opened + timedelta(minutes=2), [_candidate(C)], suffix="in_session")

    def minutes(_market, ticker, _day):
        overrides = {A: {6: 101, 14: 91, 16: 92}, B: {9: 98, 11: 98.5, 14: 90, 16: 91}}
        return [MinuteBar(opened + timedelta(minutes=i), *asdict(_day_bar(overrides.get(ticker, {}).get(i, 100))).values(),
                          1, "fixture", closed.astimezone(timezone.utc)) for i in range(30)]

    reference = _replay(archive, tmp_path / "reference", sessions, _loader({}), minute_loader=minutes, prepared=False)
    c5 = _replay(archive, tmp_path / "study", sessions, _loader({}), minute_loader=minutes, design=EXIT_DESIGNS[0])
    assert [(trade["ticker"], trade["entry_execution"]["checked_at"]) for trade in c5["trades"]] == [
        (A, (opened + timedelta(minutes=5)).isoformat()), (B, (opened + timedelta(minutes=10)).isoformat()),
    ]
    assert c5["trades"] == reference["trades"]
    assert c5["equity_curve"] == reference["equity_curve"]
    assert c5["costs_paid"] == reference["costs_paid"] > 0
    assert c5["pending_entry_outcomes"] == reference["pending_entry_outcomes"] == {"EXECUTED": 2}


def test_c4_control_matches_existing_pure_rules_replay(tmp_path):
    sessions = research_sessions("KR", date(2026, 11, 23), date(2026, 11, 25))
    warmup = research_sessions("KR", date(2026, 7, 1), sessions[0][0] - timedelta(days=1))
    ticker = "005930"
    history = {day: _day_bar(80 + index * 0.3) for index, (day, _, _) in enumerate(warmup + sessions)}
    loader = _loader({ticker: history})
    archive = tmp_path / "archive"
    _report(archive, sessions[0][1] - timedelta(minutes=30), [_candidate(ticker, risk_action="EXIT")])
    c4 = _replay(archive, tmp_path / "reference", sessions, loader, controls=True, prepared=False)
    control = _replay(archive, tmp_path / "study", sessions, loader, controls=True)
    assert control["open_positions"] == c4["open_positions"]
    assert control["trades"] == c4["trades"]
    assert control["equity_curve"] == c4["equity_curve"]
    assert control["costs_paid"] == c4["costs_paid"] > 0
    assert control["pending_entry_outcomes"] == c4["pending_entry_outcomes"] == {"EXECUTED": 1}
    assert control["open_positions"][0]["ticker"] == ticker


@pytest.mark.parametrize("design,limit", [(EXIT_DESIGNS[0], 10), (EXIT_DESIGNS[1], 20)])
def test_time_stop_counts_exchange_sessions_and_exits_a_winner_at_open(tmp_path, design, limit):
    sessions = research_sessions("KR", date(2026, 9, 18), date(2026, 10, 29))
    day, opened, _ = sessions[0]
    archive = tmp_path / "archive"
    _report(archive, opened - timedelta(minutes=30), [_candidate(A)])
    table = {day: FLAT} | {d: _day_bar(102) for d, _, _ in sessions[1:]}
    replay = _replay(archive, tmp_path / "study", sessions, _loader({A: table}), design=design)
    lane = _study_lane(replay, sessions, "KR", control=False)
    trade, = lane["trades"]
    exit_day, exit_open, _ = sessions[limit]
    assert (exit_day - day).days > limit + 3
    assert date(2026, 9, 25) not in table   # Chuseok
    assert trade["holding_sessions"] == limit
    assert trade["closed_at"] == (exit_open + timedelta(minutes=1)).isoformat()
    assert trade["exit_reason"].startswith("거래일 시간청산") and trade["net_pnl"] > 0


def test_atr_uses_completed_bars_and_does_not_inherit_llm_or_absolute_stop(tmp_path):
    sessions = research_sessions("KR", date(2026, 11, 23), date(2026, 11, 25))
    day, opened, _ = sessions[0]
    prior = research_sessions("KR", day - timedelta(days=40), day - timedelta(days=1))[-15:]
    archive = tmp_path / "archive"
    _report(archive, opened - timedelta(minutes=30), [_candidate(A, risk_action_level={"price": 96})])
    history = {d: Bar(100, 105, 95, 100) for d, _, _ in prior}
    history.update({day: Bar(100, 200, 91, 100), sessions[1][0]: Bar(100, 100, 84, 100), sessions[2][0]: FLAT})
    policy = _replay(archive, tmp_path / "base", sessions, _loader({A: history}), design=EXIT_DESIGNS[2])
    narrow = _replay(archive, tmp_path / "atr15", sessions, _loader({A: history}), design=EXIT_DESIGNS[6])
    wide = _replay(archive, tmp_path / "atr25", sessions, _loader({A: history}), design=EXIT_DESIGNS[14])
    assert [row["quantity"] for row in [policy["trades"][0], narrow["trades"][0], wide["open_positions"][0]]] == [
        policy["trades"][0]["quantity"]
    ] * 3
    assert policy["trades"][0]["closed_at"].startswith(day.isoformat())
    assert narrow["trades"][0]["exit_reason"] == "손절가 도달 (85.00)"
    assert narrow["trades"][0]["closed_at"].startswith(sessions[1][0].isoformat())
    assert not wide["trades"]
    del history[prior[-1][0]]
    missing = _replay(archive, tmp_path / "atr_missing", sessions, _loader({A: history}), design=EXIT_DESIGNS[6])
    metrics = _study_lane(missing, sessions, "KR", control=False)
    assert metrics["entries"] == 1 and metrics["net_return_pct"] is None
    assert metrics["status"] == "MISSING_ENTRY_ATR"


def test_target_free_path_keeps_trailing_exit(tmp_path):
    sessions = research_sessions("KR", date(2026, 11, 23), date(2026, 11, 24))
    day, opened, _ = sessions[0]
    archive = tmp_path / "archive"
    _report(archive, opened - timedelta(minutes=30), [_candidate(A)])
    prices = _loader({A: {day: Bar(100, 122, 100, 122), sessions[1][0]: _day_bar(108)}})
    fixed = _replay(archive, tmp_path / "fixed", sessions, prices, design=EXIT_DESIGNS[0])
    trend = _replay(archive, tmp_path / "trend", sessions, prices, design=EXIT_DESIGNS[2])
    assert fixed["trades"][0]["exit_reason"].startswith("목표가 달성")
    assert trend["trades"][0]["exit_reason"].startswith("주도주 고점 대비")


def test_partial_minute_session_requires_the_actual_close_or_same_day_daily_bar(tmp_path):
    day = date(2026, 11, 24)
    opened = datetime.combine(day, datetime.min.time(), SEOUL) + timedelta(hours=9)
    closed = opened + timedelta(minutes=30)
    sessions = [(day, opened, closed)]
    archive = tmp_path / "archive"
    _report(archive, opened - timedelta(minutes=30), [_candidate(A)])

    def partial(_market, _ticker, _day):
        return [MinuteBar(opened + timedelta(minutes=i), 100, 100, 100, 100, 1, "fixture", closed)
                for i in range(29)]

    for daily, expected in (({}, None), ({A: {day: Bar(100, 104, 99, 103)}}, 103)):
        replay = _replay(archive, tmp_path / str(expected), sessions, _loader(daily),
                         design=EXIT_DESIGNS[0], minute_loader=partial)
        metrics = _study_lane(replay, sessions, "KR", control=False)
        assert metrics["open_positions"][0]["current_price"] == expected
        assert (metrics["net_return_pct"] is None) == (expected is None)


def test_real_training_replays_and_selection_are_independent_of_holdout_prices(tmp_path):
    sessions = research_sessions("KR", date(2026, 10, 26), date(2026, 11, 5))
    prior = research_sessions("KR", date(2026, 9, 21), sessions[0][0] - timedelta(days=1))
    archive = tmp_path / "archive"
    # A late run must wait for the next open. A bad/future judgment must not count in archive coverage.
    _report(archive, sessions[0][2] + timedelta(minutes=30), [_candidate(A, grade="HOLD")], extra_rows=(
        {"ticker": "ZZZZZZ", "status": "success", "finished_at": "invalid"},
        {"ticker": B + ".KS", "status": "success", "finished_at": "2026-12-31T10:00:00+09:00"},
    ))
    eval_session = next(slot for slot in sessions if slot[0] >= date(2026, 11, 1))
    _report(archive, eval_session[1] - timedelta(minutes=30), [_candidate(A)])
    _report(archive, sessions[-1][2] + timedelta(days=3), [_candidate(B)], suffix="future")
    stock = {d: Bar(100, 101, 99, 100) for d, _, _ in prior}
    for i, (day, _, _) in enumerate(sessions):
        stock[day] = Bar(100, 105, 99, 100 + i % 4)
    benchmark = {d: _day_bar(100) for d, _, _ in sessions}
    end, _, close = sessions[-1]
    panel = tmp_path / "inputs" / "daily.json"
    _panel(panel, {A: stock, "069500": benchmark})
    good = run_exit_design_study(archive, "KR", end, close, daily_bars=panel, output_dir=tmp_path / "first")
    stock[end] = Bar(100, 109, 92, 108)
    _panel(panel, {A: stock, "069500": benchmark}, extra=[
        {"ticker": A, "date": "2027-01-01", **asdict(FLAT)},
        {"ticker": A, "date": "invalid", **asdict(FLAT)},
        {"ticker": A, "date": end.isoformat(), **asdict(stock[end])},
    ])
    changed = run_exit_design_study(archive, "KR", end, close, daily_bars=panel, output_dir=tmp_path / "second")
    assert good["training"] == changed["training"]
    assert good["training"]["coverage"]["first_observed_session"] == sessions[1][0].isoformat()
    assert good["training"]["coverage"]["original_judgments"]["count"] == 1
    assert good["training"]["selection"]["selected"] == good["evaluation"]["selected"] == EXIT_DESIGNS[0].key
    assert good["evaluation"]["lanes"][0]["net_return_pct"] != changed["evaluation"]["lanes"][0]["net_return_pct"]
    assert len(good["evaluation"]["lanes"]) == 16 and good["grid_sha256"] == GRID_SHA256
    assert good["evaluation"]["pure_rules"]["status"] == "NO_CONTROL_ENTRIES"
    assert all(row["excess_vs_c4_pct_points"] is None for row in good["evaluation"]["lanes"])
    assert (tmp_path / "first" / "exit_design_study_ko.md").is_file()
    assert json.loads((tmp_path / "first" / "exit_design_study.json").read_bytes())["grid_sha256"] == GRID_SHA256


def test_empty_archive_and_verified_missing_prices_are_unmeasured(tmp_path):
    sessions = research_sessions("KR", date(2026, 11, 2), date(2026, 11, 4))
    day, opened, _ = sessions[0]
    end, _, close = sessions[-1]
    archive = tmp_path / "archive"
    archive.mkdir()
    panel = tmp_path / "inputs" / "daily.json"
    _panel(panel, {})
    empty = run_exit_design_study(archive, "KR", end, close, daily_bars=panel, output_dir=tmp_path / "empty")
    assert empty["training"]["selection"]["selected"] is None
    assert empty["evaluation"]["pure_rules"]["status"] == "NO_OBSERVED_SESSIONS"
    assert empty["evaluation"]["benchmark"]["net_return_pct"] is None

    _report(archive, opened - timedelta(minutes=30), [_candidate(A)])
    _panel(panel, {A: {day: FLAT}, "069500": {day: FLAT}})
    missing = run_exit_design_study(archive, "KR", end, close, daily_bars=panel, output_dir=tmp_path / "missing")
    lane = missing["evaluation"]["lanes"][0]
    assert lane["status"] == "MISSING_TERMINAL_MARK" and lane["net_return_pct"] is None
    assert lane["equity_curve"][-1]["equity"] is None
    assert lane["equity_curve"][-1]["unpriced_positions"] == [A]
    assert lane["open_positions"][0]["current_price"] is None
    assert missing["evaluation"]["benchmark"]["status"] == "MISSING_ENDPOINT_PRICE"
    assert lane["excess_vs_benchmark_pct_points"] is None


def test_archive_duplicate_observations_and_conflicting_price_rows(tmp_path):
    sessions = research_sessions("KR", date(2026, 11, 2), date(2026, 11, 3))
    day, opened, _ = sessions[0]
    archive = tmp_path / "archive"
    a = _candidate(A)
    finished = opened - timedelta(minutes=30)
    _report(archive, finished, [a, a])
    _report(archive, opened, [_candidate(B)], suffix="same_open")
    inventory = _ArchiveInventory("KR")
    receipts = _copy_runs(archive, tmp_path / "prepared", "KR", day, sessions[-1][0],
                          inspect_manifest=inventory.observe)
    observed = inventory.coverage(day, sessions[-1][0])
    assert observed["original_judgments"]["count"] == 2
    assert observed["duplicate_judgment_rows"] == 1
    assert _covered_sessions(sessions[:1], receipts[1:], "KR", day, timedelta(hours=18)) == set()
    panel = tmp_path / "panel.json"
    _panel(panel, {A: {day: FLAT}, B: {day: FLAT}}, extra=[
        {"ticker": A, "date": day.isoformat(), **asdict(_day_bar(99))},
        {"ticker": B, "date": day.isoformat(), **asdict(FLAT)},
        {"ticker": B, "date": None, **asdict(FLAT)},
    ])
    loader = archived_bars_loader(panel, "KR")
    assert loader("KR", A, day, day) == {}
    assert loader("KR", B, day, day) == {day: FLAT}
