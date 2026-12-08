"""The demo strategy lane accepts one verified kind of partial source and nothing else."""
from contextlib import contextmanager
from datetime import timedelta
import json
import shutil

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution import demo_runtime, demo_strategy_plan as planner
from tradingagents.execution.kis_demo import KisDemoClient, RequestPacer
from tradingagents.execution.kis_strategy_limits import APPROVED_CAPS, DAILY_LIMIT_REVISION, approved_limits
from tradingagents.execution.kis_strategy_universe import select
from tradingagents.execution.paper_runtime import _latest_source
from tradingagents.execution.strategy_diagnostics import allocation_view
from tradingagents.execution.verified_partial import strategy_omissions
from tests.execution.test_demo_strategy_plan import Harness, native_source, regular_session
from tests.execution.test_kis_strategy_limits import approved_config

ROOT = "20261019T060000_local-scheduler-kr-full"
OVERLAY = "20261019T095955_local-freshness-kr-overlay"
REQUIRED = ("decision_bundle_v2.json", "portfolio-private/portfolio_candidates.json")
OMITTED = "439090.KQ"


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _full_root(h, symbols, broken):
    directory = h.archive / "runs/2026" / ROOT
    start, end = (h.now - timedelta(hours=4)).isoformat(), (h.now - timedelta(hours=3)).isoformat()
    rows = []
    for symbol in symbols:
        if symbol in broken:
            rows.append({"ticker": symbol, "status": "failed",
                         "failure_diagnostics": {"failure_category": "DATA_PROVIDERS_UNAVAILABLE"},
                         "error": "KR daily history has missing required sessions or non-session bars"})
            continue
        row = {"ticker": symbol, "status": "success", "started_at": start, "finished_at": end,
               "trade_date": "2026-10-16", "decision": "WAIT"}
        row["artifacts"] = {key: f"tickers/{symbol}/{file}" for key, file in (
            ("analysis_json", "analysis.json"), ("final_state_json", "final_state.json"),
            ("execution_contract_json", "execution_contract.json"))}
        atomic_write_json(directory / row["artifacts"]["analysis_json"], row)
        atomic_write_json(directory / row["artifacts"]["final_state_json"], {"company_of_interest": symbol})
        atomic_write_json(directory / row["artifacts"]["execution_contract_json"], {"ticker": symbol})
        rows.append(row)
    atomic_write_json(directory / "run.json", {
        "run_id": ROOT, "label": "local-scheduler-kr-full", "status": "partial_failure",
        "started_at": start, "finished_at": end, "daily_thesis_trade_date": "2026-10-16",
        "settings": {"market": "KR", "run_mode": "full", "analysis_mode": "full"},
        "summary": {"total_tickers": 30, "successful_tickers": 30 - len(broken), "failed_tickers": len(broken)},
        "circuit_breaker": {"triggered": False}, "tickers": rows,
        "active_universe": {
            "mode": "adaptive_required_coverage", "market": "KR", "asof": end,
            "account_snapshot_status": "loaded", "account_snapshot_health": "VALID",
            "coverage": {"complete": False, "selection_complete": True, "analysis_complete": False,
                         "analysis_expected_count": 30, "analysis_successful_count": 30 - len(broken)},
            "active_count": 30, "selected_tickers": symbols, "expected_watchlist_tickers": symbols[:2],
            "expected_holding_tickers": symbols[1:2],
            "candidates": [{"ticker": symbol, "selected": True, "selection_reason": "fresh_candidate_exploration"}
                           for symbol in broken],
        }})
    atomic_write_json(directory / "attempt.json", {"status": "PARTIAL_FAILURE"})


def partial_source(h, missing=1):
    shutil.rmtree(h.archive / "runs/2026/fixture-1", ignore_errors=True)
    broken = [OMITTED] + [f"{900000 + i:06d}.KS" for i in range(missing - 1)]
    symbols = [h.ticker] + [f"{i:06d}.KS" for i in range(1, 30 - missing)] + broken
    assert len(symbols) == 30
    _full_root(h, symbols, broken)
    run, contract = native_source(h, OVERLAY)
    stamp = (h.now - timedelta(seconds=5)).isoformat()
    manifest = _json(run / "run.json")
    manifest.update({
        "status": "partial_failure", "settings": {"market": "kr", "run_mode": "overlay_only"},
        "overlay_source_run_id": ROOT,
        "overlay_universe": {"status": "VERIFIED_PARTIAL", "baseline_run_id": ROOT,
                             "missing_candidate_tickers": broken},
        "summary": {"total_tickers": 30, "successful_tickers": 30 - missing, "failed_tickers": missing},
        "execution": {"refresh_checkpoint": "10:00", "overlay_phase": {"selected_checkpoints": ["10:00"]}},
        "tickers": [{"ticker": symbol, "status": "failed", "candidate_research_omitted": True} if symbol in broken
                    else {"ticker": symbol, "status": "success",
                          "intraday_snapshot_attempt": {"success": True, "checkpoint": "10:00"}}
                    for symbol in symbols],
        "active_universe": {"expected_holding_tickers": symbols[1:2], "missing_holding_tickers": [],
            "coverage": {"complete": False, "selection_complete": True, "fresh_snapshot_complete": True,
                         "holding_missing_count": 0, "watchlist_missing_count": 0, "analysis_missing_count": 0,
                         "analysis_unexpected_count": 0, "analysis_duplicate_count": 0,
                         "analysis_failed_count": missing}}})
    atomic_write_json(run / "run.json", manifest)
    # An actionable row for the omitted name must never become an order.
    bundle = _json(run / "decision_bundle_v2.json")
    bundle["strategy_table"].append({**bundle["strategy_table"][0], "ticker": OMITTED, "market_data_asof": stamp})
    atomic_write_json(run / "decision_bundle_v2.json", bundle)
    return run, symbols, broken


def _edit(path, change):
    document = _json(path)
    change(document)
    atomic_write_json(path, document)


@pytest.mark.parametrize("missing", [1, 2, 3])
def test_verified_partial_is_accepted_only_by_the_caller_that_asks(tmp_path, missing):
    h = Harness(tmp_path, "KR")
    run, _, broken = partial_source(h, missing)
    assert strategy_omissions(h.archive, run, "KR", h.now, {}) == tuple(broken)
    assert _latest_source(h.archive, "kr", h.now, required_artifacts=REQUIRED) is None
    assert _latest_source(h.archive, "kr", h.now, required_artifacts=REQUIRED,
                          accept_partial=lambda path: bool(strategy_omissions(h.archive, path, "KR", h.now, {}))) == run


REFUSALS = {
    "four_missing": None,
    "holding_missing": lambda m: m["active_universe"]["coverage"].update(holding_missing_count=1),
    "omitted_is_holding": lambda m: m["active_universe"].update(expected_holding_tickers=[OMITTED]),
    "watchlist_missing": lambda m: m["active_universe"]["coverage"].update(watchlist_missing_count=1),
    "stale_snapshot": lambda m: m["active_universe"]["coverage"].update(fresh_snapshot_complete=False),
    "quote_failure": lambda m: m["tickers"][0]["intraday_snapshot_attempt"].update(success=False),
    "other_failure": lambda m: m["tickers"][0].update(status="failed"),
    "unverified_overlay": lambda m: m["overlay_universe"].update(status="FROZEN"),
    "other_baseline": lambda m: m.update(overlay_source_run_id="20261019T050000_other"),
    "baseline_after_start": lambda m: m.update(started_at="2026-10-19T05:00:00+09:00"),
}


@pytest.mark.parametrize("case", [*REFUSALS, "unknown_cause", "owned_omitted", "owned_absent", "us_market"])
def test_every_other_partial_source_stays_refused(tmp_path, case):
    h = Harness(tmp_path, "KR")
    run, _, _ = partial_source(h, 4 if case == "four_missing" else 1)
    if case != "four_missing":
        assert strategy_omissions(h.archive, run, "KR", h.now, {}) == (OMITTED,)  # each refusal has one cause
    if REFUSALS.get(case):
        _edit(run / "run.json", REFUSALS[case])
    if case == "unknown_cause":
        _edit(h.archive / "runs/2026" / ROOT / "run.json", lambda m: m["tickers"][-1].update(error="timeout"))
    owned = {"owned_omitted": {OMITTED: 1}, "owned_absent": {"777777.KS": 1}}.get(case, {})
    market = "US" if case == "us_market" else "KR"
    assert strategy_omissions(h.archive, run, market, h.now, owned) == ()


def test_plan_requires_the_verified_omissions_and_excludes_them(tmp_path):
    h = Harness(tmp_path, "KR")
    run, _, broken = partial_source(h)
    tickers = (h.ticker, OMITTED)
    with pytest.raises(ValueError, match="STRATEGY_SOURCE_UNVERIFIED"):
        planner.plan(run, "KR", h.now, tickers, {})
    with pytest.raises(ValueError, match="STRATEGY_SOURCE_UNVERIFIED"):
        planner.plan(run, "KR", h.now, tickers, {}, ("000001.KS",))
    signals, diagnostics = planner.plan(run, "KR", h.now, tickers, {}, tuple(broken))
    assert [signal["ticker"] for signal in signals] == [h.ticker]
    assert diagnostics["ticker_blockers"][OMITTED] == "CANDIDATE_RESEARCH_OMITTED"
    assert allocation_view(diagnostics)["reason_counts"]["CANDIDATE_RESEARCH_OMITTED"] == 1


def test_demo_lane_orders_the_researched_name_from_a_verified_partial(tmp_path):
    h = Harness(tmp_path, "KR")
    run, _, _ = partial_source(h)
    row = h.tick()
    assert row["source_run_id"] == run.name, row
    assert [order["ticker"] for order in row["orders"]] == [h.ticker]
    assert row["allocation_diagnostics"]["ticker_blockers"][OMITTED] == "CANDIDATE_RESEARCH_OMITTED"


@pytest.mark.parametrize("defect", ["unverified", "missing_artifact"])
def test_demo_lane_sends_nothing_from_a_refused_partial(tmp_path, defect):
    h = Harness(tmp_path, "KR")
    run, _, _ = partial_source(h)
    older, _ = native_source(h, "20261019T090000_older-success")  # must never be used instead
    assert _latest_source(h.archive, "kr", h.now, required_artifacts=REQUIRED) is None
    assert strategy_omissions(h.archive, run, "KR", h.now, {})
    if defect == "unverified":
        _edit(run / "run.json", REFUSALS["holding_missing"])
    else:
        (run / "portfolio-private/portfolio_candidates.json").unlink()
    row = h.tick()
    assert row["source_run_id"] is None and not h.orders, row
    assert "NO_RECENT_COMPLETED_SOURCE" in row["blockers"]
    shutil.rmtree(run)  # the older run is selectable once the newer partial is gone
    assert _latest_source(h.archive, "kr", h.now, required_artifacts=REQUIRED) == older


def test_demo_lane_orders_through_the_daily_universe_as_configured(tmp_path):
    h = Harness(tmp_path, "KR")
    run, symbols, _ = partial_source(h)
    path = run / "portfolio-private/portfolio_candidates.json"
    candidates = _json(path)["candidates"]
    candidates += [{"instrument": {"canonical_ticker": symbol}} for symbol in symbols[1:]]
    for item in candidates:
        item["instrument"].update(country="KR", currency="KRW")
    atomic_write_json(path, {"candidates": candidates})
    _edit(run / "decision_bundle_v2.json", lambda b: b["strategy_table"][0].update(
        provider="kis_microstructure", market_data_basis="EXECUTION_CONTEXT"))
    _edit(run / "tickers" / h.ticker / "execution_contract.json", lambda c: c.update(breakout_level=h.price * .99))
    config = approved_config({"mode": demo_runtime.MODE, "enabled": True, "real_orders_enabled": False,
                              "allocation_mode": planner.MODE, "native_active_universe": True})
    atomic_write_json(h.root / "enabled.json", {
        **config, "native_limit_revision": DAILY_LIMIT_REVISION, "native_daily_buy_limits": APPROVED_CAPS})

    @contextmanager
    def broker(market, path, clock, tickers, scope):
        client = KisDemoClient(h.credentials, session=h, pacer=RequestPacer(interval=0), utcnow=clock)
        lane = demo_runtime.make_strategy_broker(market, path, client, clock, tickers, approved_limits()[market],
                                                 revision=DAILY_LIMIT_REVISION)
        try:
            yield lane
        finally:
            lane.close()
            client.close()

    def quote(market, ticker, clock, *, require_top_of_book=False):
        return {**h.quote(market, ticker, clock), "quote_basis": "DATED_BOOK", "orderbook_date_basis": "EXPLICIT",
                "orderbook_at": h.now.isoformat(), "bid": h.price, "ask": h.price}

    h.factory = broker
    row = h.tick(quote_loader=quote)
    assert row.get("source_run_id") == run.name, str(row)
    assert [(order["ticker"], order["status"]) for order in row["orders"]] == [(h.ticker, "ACKNOWLEDGED")], row


def test_daily_universe_drops_only_the_omitted_candidates(tmp_path):
    h = Harness(tmp_path, "KR")
    run, symbols, broken = partial_source(h, 2)
    atomic_write_json(run / "portfolio-private/portfolio_candidates.json", {"candidates": [
        {"instrument": {"canonical_ticker": symbol, "country": "KR", "currency": "KRW"}} for symbol in symbols]})
    session = regular_session(market="KR", now_local=h.now)
    policy, tickers = select(h.archive, run, "KR", session, h.now, "scope", {}, tuple(broken))
    assert tickers == set(symbols) - set(broken)
    assert policy.permits("005930", "BUY", h.now, "scope")
    assert not policy.permits(OMITTED[:6], "BUY", h.now, "scope")
    # Without the verified omissions the same cohort authorizes no new entry.
    assert not select(h.archive, run, "KR", session, h.now, "scope", {})[0].buys
