from datetime import datetime, timedelta
import json
import sqlite3
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution import demo_runtime, demo_strategy_plan as planner, demo_validation
from tradingagents.schemas import parse_structured_decision
from tests.execution.test_conditional_entry import decision as research_decision
from tests.execution.test_demo_runtime import Harness as BrokerHarness


def regular_session(*, market, now_local):
    """Order-planning fixtures must not query the operator's official calendar."""
    local = now_local.astimezone(ZoneInfo(demo_runtime.ZONES[market]))
    opened = local.replace(hour=9, minute=0 if market == "KR" else 30, second=0, microsecond=0)
    closed = local.replace(hour=15 if market == "KR" else 16, minute=30 if market == "KR" else 0,
        second=0, microsecond=0)
    return {"source": "exchange_calendars", "is_open": True, "phase": "regular",
        "session_open": opened.isoformat(), "session_close": closed.isoformat()}


class Harness(BrokerHarness):
    def tick(self, **kwargs):
        kwargs.setdefault("session_resolver", regular_session)
        return super().tick(**kwargs)


def native_source(h, name="fixture-1", action="STARTER_NOW", contract=None):
    run = h.source(name, action=action)
    bundle = json.loads((run / "decision_bundle_v2.json").read_text())
    bundle["market"] = h.market  # Published bundles use uppercase; run settings may not.
    atomic_write_json(run / "decision_bundle_v2.json", bundle)
    stamp = (h.now - timedelta(seconds=5)).isoformat()
    contract = contract or {"ticker": h.ticker, "analysis_asof": (h.now - timedelta(hours=1)).isoformat(),
        "action_if_triggered": "STARTER", "entry_valid_until": (h.now + timedelta(hours=2)).isoformat(),
        "entry_action_base": "WAIT", "risk_action": "HOLD", "invalid_if_intraday_below": h.price * .98}
    atomic_write_json(run / "tickers" / h.ticker / "execution_contract.json", contract)
    atomic_write_json(run / "tickers" / h.ticker / "execution_update.json", {
        "ticker": h.ticker, "analysis_asof": contract["analysis_asof"], "market_data_asof": stamp,
        "execution_asof": stamp, "decision_now": action})
    structured = parse_structured_decision(research_decision(
        conditional_entry_valid_until=contract["entry_valid_until"], data_coverage={"company_news_count": 2})).to_dict()
    atomic_write_json(run / "tickers" / h.ticker / "analysis.json", {
        "ticker": h.ticker, "status": "success", "decision": json.dumps(structured),
        "started_at": (h.now - timedelta(hours=1, minutes=5)).isoformat(),
        "finished_at": contract["analysis_asof"], "tool_telemetry": {"fallback_count": 0}})
    atomic_write_json(run / "portfolio-private/portfolio_candidates.json", {"candidates": [{
        "instrument": {"canonical_ticker": h.ticker}, "structured_decision": structured,
        "review_required": False, "gate_reasons": [], "data_coverage": {"company_news_count": 2},
        "vendor_health": {"fallback_count": 0}, "data_health": {}}]})
    # The reporting account has no usable budget. Never fabricate money in it.
    atomic_write_json(run / "portfolio-private/proposed_orders.json", {"orders": []})
    atomic_write_json(h.root / "enabled.json", {"mode": demo_runtime.MODE, "enabled": True,
        "real_orders_enabled": False, "allocation_mode": planner.MODE})
    return run, contract


@pytest.mark.parametrize("market", ["KR", "US"])
def test_native_strategy_fixture_is_independent_of_operator_calendar(tmp_path, monkeypatch, market):
    monkeypatch.setenv("TRADINGAGENTS_KIS_MARKET_CALENDAR_ENABLED", "true")
    monkeypatch.setattr(demo_runtime, "_runtime_session", lambda **_: pytest.fail("Live calendar used by fixture"))
    h = Harness(tmp_path, market)
    native_source(h)
    first = h.tick()
    assert first["orders"], first
    assert first["orders"][0]["status"] == "ACKNOWLEDGED"


def test_native_allocation_consumes_the_same_grouped_producer_proof(tmp_path):
    h = Harness(tmp_path, "KR")
    run, contract = native_source(h)
    contract["structured_levels"] = [
        {"level_type": "BREAKOUT", "price": h.price - 100, "confirmation": "intraday", "confirmation_group": "pilot"},
    ]
    directory = run / "tickers" / h.ticker
    atomic_write_json(directory / "execution_contract.json", contract)
    plans, diagnostics = planner.plan(run, h.market, h.now, (h.ticker,), {})
    assert plans == [] and diagnostics["ticker_blockers"][h.ticker] == "ENTRY_SESSION_CONFIRMATION_UNVERIFIED"
    update = json.loads((directory / "execution_update.json").read_text())
    quote_at = update["market_data_asof"]
    update["entry_confirmation_v2"] = {
        "plan": {"ticker": h.ticker, "market": "KR", "currency": "KRW", "origin_session": quote_at[:10],
                 "created_at": contract["analysis_asof"], "valid_sessions": 1, "quote_max_age_seconds": 120,
                 "max_open_delay_seconds": 60, "execution_window_seconds": 1800, "max_gap_bps": 200,
                 "alternatives": [[{"id": "pilot-0", "stage": "intraday", "direction": "above", "level": h.price - 100}]]},
        "live_quote": {"source": "kis", "ticker": h.ticker, "market": "KR", "currency": "KRW", "session": quote_at[:10],
                       "kind": "quote", "price": h.price, "event_at": quote_at, "observed_at": quote_at},
    }
    atomic_write_json(directory / "execution_update.json", update)
    orders, _ = planner.plan(run, h.market, h.now, (h.ticker,), {})
    assert len(orders) == 1 and h.calls == []


@pytest.mark.parametrize("market", ["KR", "US"])
def test_recovered_core_requests_enable_only_new_original_approved_research(tmp_path, market):
    from tests.test_research_evidence import receipt
    from tradingagents.dataflows.research_evidence import assess_tool_evidence
    h = Harness(tmp_path, market)
    run, contract = native_source(h)
    finished = contract["analysis_asof"]
    started = (h.now - timedelta(hours=1, minutes=5)).isoformat()
    telemetry = receipt()
    for outcome in telemetry["request_outcomes"]:
        outcome.update(started_at=started, completed_at=finished)
    evidence = assess_tool_evidence(telemetry, started_at=started, finished_at=finished)
    assert evidence["status"] == "COMPLETE"
    analysis_path = run / "tickers" / h.ticker / "analysis.json"
    analysis = json.loads(analysis_path.read_text())
    analysis.update(started_at=started, finished_at=finished, tool_telemetry=telemetry)
    atomic_write_json(analysis_path, analysis)
    path = run / "portfolio-private/portfolio_candidates.json"
    research = json.loads(path.read_text())
    row = research["candidates"][0]
    row["vendor_health"].update(fallback_count=20, request_evidence=evidence)
    atomic_write_json(path, research)
    orders, _ = planner.plan(run, market, h.now, (h.ticker,), {})
    assert len(orders) == 1 and h.calls == []
    # A cached COMPLETE summary cannot clear the real original's evidence.
    analysis["tool_telemetry"] = {"fallback_count": 20, "events": []}
    atomic_write_json(run / "tickers" / h.ticker / "analysis.json", analysis)
    assert planner.plan(run, market, h.now, (h.ticker,), {})[0] == []


def test_complete_data_never_promotes_original_wait_to_buy(tmp_path):
    from tests.test_research_evidence import receipt
    from tradingagents.dataflows.research_evidence import assess_tool_evidence
    h = Harness(tmp_path, "US")
    run, contract = native_source(h)
    finished, started = contract["analysis_asof"], (h.now - timedelta(hours=1, minutes=5)).isoformat()
    telemetry = receipt()
    for outcome in telemetry["request_outcomes"]:
        outcome.update(started_at=started, completed_at=finished)
    evidence = assess_tool_evidence(telemetry, started_at=started, finished_at=finished)
    analysis_path = run / "tickers" / h.ticker / "analysis.json"
    analysis = json.loads(analysis_path.read_text())
    original_wait = json.loads(analysis["decision"])
    original_wait.update(conditional_entry_action="NONE", conditional_entry_valid_until=None)
    analysis.update(decision=json.dumps(original_wait), started_at=started, finished_at=finished, tool_telemetry=telemetry)
    atomic_write_json(analysis_path, analysis)
    path = run / "portfolio-private/portfolio_candidates.json"
    research = json.loads(path.read_text())
    research["candidates"][0]["vendor_health"].update(fallback_count=20, request_evidence=evidence)
    atomic_write_json(path, research)
    orders, diagnostics = planner.plan(run, "US", h.now, (h.ticker,), {})
    assert orders == []
    assert diagnostics["ticker_blockers"][h.ticker] == "ENTRY_RESEARCH_DECISION_MISMATCH"
    assert h.calls == []


@pytest.mark.parametrize("entry", ["STARTER", "ADD"])
@pytest.mark.parametrize("age_hours", [1, 24])
def test_original_unconditional_approval_preserves_its_existing_lifetime(tmp_path, entry, age_hours):
    h = Harness(tmp_path, "US")
    run, contract = native_source(h)
    original = parse_structured_decision(research_decision(entry_action=entry,
        conditional_entry_action="NONE", data_coverage={"company_news_count": 2})).to_dict()
    finished = (h.now - timedelta(hours=age_hours)).isoformat()
    path = run / "tickers" / h.ticker / "analysis.json"
    analysis = json.loads(path.read_text())
    analysis.update(decision=json.dumps(original), finished_at=finished,
        started_at=(h.now - timedelta(hours=age_hours, minutes=5)).isoformat())
    atomic_write_json(path, analysis)
    contract.update(action_if_triggered=entry, entry_action_base=entry, entry_valid_until=None, analysis_asof=finished)
    atomic_write_json(run / "tickers" / h.ticker / "execution_contract.json", contract)
    update_path = run / "tickers" / h.ticker / "execution_update.json"
    update = json.loads(update_path.read_text())
    update["analysis_asof"] = finished
    atomic_write_json(update_path, update)
    candidate_path = run / "portfolio-private/portfolio_candidates.json"
    candidates = json.loads(candidate_path.read_text())
    candidates["candidates"][0]["structured_decision"] = original
    atomic_write_json(candidate_path, candidates)
    orders, diagnostics = planner.plan(run, "US", h.now, (h.ticker,), {})
    if age_hours == 1:
        assert len(orders) == 1
    else:
        assert orders == []
        assert diagnostics["ticker_blockers"][h.ticker] == "ENTRY_RESEARCH_EXPIRED"
    assert h.calls == []


@pytest.mark.parametrize("case", ["missing", "empty", "legacy_label", "incomplete", "wrong_ticker", "failed",
    "undated_start", "undated_finish", "naive", "bad_date", "future", "backwards", "clock_mismatch"])
def test_original_research_identity_schema_and_clocks_are_required(tmp_path, case):
    h = Harness(tmp_path, "US")
    run, _ = native_source(h)
    path = run / "tickers" / h.ticker / "analysis.json"
    analysis = json.loads(path.read_text())
    if case == "empty":
        analysis = {}
    if case == "legacy_label":
        analysis["decision"] = "BUY"
    if case == "incomplete":
        analysis["decision"] = json.dumps({"entry_action": "STARTER"})
    if case == "wrong_ticker":
        analysis["ticker"] = "MSFT"
    if case == "failed":
        analysis["status"] = "failed"
    if case == "undated_start":
        analysis.pop("started_at")
    if case == "undated_finish":
        analysis.pop("finished_at")
    if case == "naive":
        analysis["started_at"] = "2026-10-19T08:55:00"
    if case == "bad_date":
        analysis["finished_at"] = "2026-02-30T10:00:00Z"
    if case == "future":
        analysis["finished_at"] = (h.now + timedelta(seconds=1)).isoformat()
    if case == "backwards":
        analysis["started_at"] = h.now.isoformat()
    if case == "clock_mismatch":
        analysis["finished_at"] = (h.now - timedelta(minutes=30)).isoformat()
    atomic_write_json(path, analysis)
    if case == "missing":
        path.unlink()
    orders, diagnostics = planner.plan(run, "US", h.now, (h.ticker,), {})
    assert orders == []
    assert diagnostics["ticker_blockers"][h.ticker] == "ENTRY_ORIGINAL_RESEARCH_UNVERIFIED"
    assert h.calls == []


@pytest.mark.parametrize("case", ["extended_expiry", "changed_level", "contract_action", "contract_base", "contract_risk", "contract_expiry"])
def test_derived_candidate_and_contract_cannot_change_original_approval(tmp_path, case):
    h = Harness(tmp_path, "US")
    run, contract = native_source(h)
    path = run / "portfolio-private/portfolio_candidates.json"
    candidates = json.loads(path.read_text())
    derived = candidates["candidates"][0]["structured_decision"]
    if case == "extended_expiry":
        derived["conditional_entry_valid_until"] = (h.now + timedelta(hours=3)).isoformat()
        contract["entry_valid_until"] = derived["conditional_entry_valid_until"]
    if case == "changed_level":
        derived["execution_levels"]["levels"][0]["price"] = 1
    if case == "contract_action":
        contract["action_if_triggered"] = "ADD"
    if case == "contract_base":
        contract["entry_action_base"] = "STARTER"
    if case == "contract_risk":
        contract["risk_action"] = "EXIT"
    if case == "contract_expiry":
        contract["entry_valid_until"] = (h.now + timedelta(hours=3)).isoformat()
    atomic_write_json(path, candidates)
    atomic_write_json(run / "tickers" / h.ticker / "execution_contract.json", contract)
    orders, diagnostics = planner.plan(run, "US", h.now, (h.ticker,), {})
    assert orders == []
    expected = "ENTRY_AUTHORIZATION_MISMATCH" if case.startswith("contract_") else "ENTRY_RESEARCH_DECISION_MISMATCH"
    assert diagnostics["ticker_blockers"][h.ticker] == expected
    assert h.calls == []


@pytest.mark.parametrize("case", ["fallback", "no_tools", "omitted_request_evidence"])
def test_derived_health_cannot_hide_original_evidence_failure(tmp_path, case):
    h = Harness(tmp_path, "US")
    run, _ = native_source(h)
    path = run / "tickers" / h.ticker / "analysis.json"
    analysis = json.loads(path.read_text())
    if case == "fallback":
        analysis["tool_telemetry"]["fallback_count"] = 3
    if case == "no_tools":
        analysis["quality_flags"] = ["no_tool_calls_detected"]
    if case == "omitted_request_evidence":
        analysis["tool_telemetry"]["request_outcomes"] = []
    atomic_write_json(path, analysis)
    orders, diagnostics = planner.plan(run, "US", h.now, (h.ticker,), {})
    assert orders == []
    assert diagnostics["ticker_blockers"][h.ticker] == "ENTRY_RESEARCH_EVIDENCE_INCOMPLETE"
    assert h.calls == []


@pytest.mark.parametrize("action,risk", [("EXIT_NOW", "EXIT"), ("REDUCE_NOW", "REDUCE_RISK")])
def test_original_buy_evidence_gate_does_not_block_owned_risk_reduction(tmp_path, action, risk):
    h = Harness(tmp_path, "US")
    run, contract = native_source(h, action=action)
    contract["risk_action"] = risk
    atomic_write_json(run / "tickers" / h.ticker / "execution_contract.json", contract)
    (run / "tickers" / h.ticker / "analysis.json").unlink()
    orders, _ = planner.plan(run, "US", h.now, (h.ticker,), {h.ticker: 1})
    assert len(orders) == 1 and orders[0]["side"] == "SELL"
    assert h.calls == []


@pytest.mark.parametrize("market", ["KR", "US"])
def test_native_strategy_uses_demo_capacity_and_proves_two_distinct_fills(tmp_path, market):
    h = Harness(tmp_path, market)
    run, contract = native_source(h)
    first = h.tick()
    assert first["orders"], first
    assert first["orders"][0]["status"] == "ACKNOWLEDGED"
    assert first["allocation_diagnostics"]["real_account_allocation_used"] is False
    assert first["performance"]["status"] == "NO_FILLS"
    assert json.loads((run / "portfolio-private/proposed_orders.json").read_text()) == {"orders": []}
    h.now += timedelta(seconds=20)
    h.fill(amount=h.price-1)
    assert h.tick()["orders"][0]["status"] == "FILLED"
    h.now += timedelta(seconds=20)
    native_source(h, "fixture-2", contract={**contract, "ingested_at": h.now.isoformat()})
    h.tick()
    assert len(h.orders) == 1  # A refreshed observation does not create another entry.
    native_source(h, "fixture-3", action="EXIT_NOW", contract=contract)
    assert h.tick()["orders"][-1]["quantity"] == 1
    h.now += timedelta(seconds=20)
    h.fill("2", amount=h.price+2)
    done = h.tick()
    assert done["owned"][h.ticker] == 0 and done["performance"]["gross_pnl"] == 3
    with sqlite3.connect(h.root / f"{market.lower()}-strategy.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM strategy_source_evidence").fetchone()[0] == 2
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("UPDATE strategy_source_evidence SET evidence='{}'")
    native_source(h, "fixture-4", contract=contract)
    h.tick()
    assert len(h.orders) == 2  # Same thesis cannot restart after the exit.


@pytest.mark.parametrize("change", ["wait", "no_approval", "review", "fallback", "missing_news", "future",
    "stale", "undated", "bad_date", "expired", "mismatch", "future_update", "future_contract", "missing_contract"])
def test_native_plan_rejects_missing_unapproved_and_invalid_evidence(tmp_path, change):
    h = Harness(tmp_path, "US")
    run, contract = native_source(h)
    bundle_path = run / "decision_bundle_v2.json"
    bundle = json.loads(bundle_path.read_text())
    research_path = run / "portfolio-private/portfolio_candidates.json"
    research = json.loads(research_path.read_text())
    row = research["candidates"][0]
    if change == "wait":
        bundle["strategy_table"][0]["raw_codes"]["decision_now"] = "NONE"
    if change == "no_approval":
        row["structured_decision"]["conditional_entry_action"] = "NONE"
    if change == "review":
        row["review_required"] = True
    if change == "fallback":
        row["vendor_health"]["fallback_count"] = 3
    if change == "missing_news":
        row["data_coverage"] = {}
    if change in {"future", "stale", "undated", "bad_date"}:
        value = {"future": (h.now+timedelta(seconds=1)).isoformat(), "stale": (h.now-timedelta(seconds=121)).isoformat(),
                 "undated": None, "bad_date": "2026-02-30T12:00:00Z"}[change]
        bundle["strategy_table"][0]["market_data_asof"] = value
    if change == "expired":
        contract["entry_valid_until"] = (h.now-timedelta(seconds=1)).isoformat()
        row["structured_decision"]["conditional_entry_valid_until"] = contract["entry_valid_until"]
    if change == "future_contract":
        contract["analysis_asof"] = (h.now+timedelta(seconds=1)).isoformat()
    update_path = run / "tickers" / h.ticker / "execution_update.json"
    update = json.loads(update_path.read_text())
    if change == "mismatch":
        update["decision_now"] = "NONE"
    if change == "future_update":
        update["execution_asof"] = (h.now+timedelta(seconds=1)).isoformat()
    atomic_write_json(update_path, update)
    atomic_write_json(bundle_path, bundle)
    atomic_write_json(research_path, research)
    contract_path = run / "tickers" / h.ticker / "execution_contract.json"
    atomic_write_json(contract_path, contract)
    if change == "missing_contract":
        contract_path.unlink()
    orders, diagnostics = planner.plan(run, "US", h.now, (h.ticker,), {})
    assert orders == [] and sum(diagnostics["reason_counts"].values()) == 1
    assert h.calls == []


def test_native_sell_does_not_adopt_probe_or_manual_holdings(tmp_path):
    h = Harness(tmp_path, "US")
    native_source(h, action="EXIT_NOW")
    row = h.tick()
    assert row["allocation_diagnostics"]["reason_counts"] == {"NO_STRATEGY_OWNED_POSITION": 1}
    assert not h.orders


def test_native_does_not_require_reporting_account_allocation_artifact(tmp_path):
    h = Harness(tmp_path, "US")
    run, _ = native_source(h)
    (run / "portfolio-private/proposed_orders.json").unlink()
    (run / "portfolio-private/account_snapshot.json").unlink()
    row = h.tick()
    assert row["orders"][0]["status"] == "ACKNOWLEDGED"
    assert row["source_diagnostics"]["allocated_orders"] is None


def test_interrupted_overlay_checkpoint_retry_is_invisible_until_one_complete_source(tmp_path):
    from tradingagents.execution.paper_runtime import _latest_source
    from tradingagents.scheduled import runner

    h = Harness(tmp_path, "US")
    older, _ = native_source(h, "20261019T100000_baseline")
    retry, _ = native_source(h, "20261019T100001_retry")
    manifest = json.loads((retry / "run.json").read_bytes())
    (retry / "run.json").unlink()
    required = ("decision_bundle_v2.json", "portfolio-private/portfolio_candidates.json")
    update = retry / "tickers" / h.ticker / "execution_update.json"
    alias = update.parent / "execution/checkpoints/current.json"
    complete = json.loads(update.read_bytes())
    incomplete = {**complete, "decision_now": "NONE"}
    atomic_write_json(alias, incomplete)

    def fail_destination(path, payload):
        if path == alias:
            raise OSError("interrupted checkpoint")
        atomic_write_json(path, payload)

    # The existing checkpoint forces the atomic-copy fallback after the latest
    # name has been replaced. This run never acquired a terminal manifest.
    with pytest.raises(OSError, match="interrupted checkpoint"):
        runner._save_overlay_artifact_pair(update, alias, complete, fail_destination, share=True)
    assert json.loads(update.read_bytes()) == complete
    assert json.loads(alias.read_bytes()) == incomplete
    assert _latest_source(h.archive, "us", h.now, required_artifacts=required) == older

    runner._save_overlay_artifact_pair(update, alias, complete, atomic_write_json, share=True)
    assert alias.read_bytes() == update.read_bytes()
    assert _latest_source(h.archive, "us", h.now, required_artifacts=required) == older
    atomic_write_json(retry / "run.json", manifest)
    assert _latest_source(h.archive, "us", h.now, required_artifacts=required) == retry
    first = h.tick()
    assert first["source_run_id"] == retry.name
    assert [order["quantity"] for order in first["orders"]] == [1]
    h.now += timedelta(seconds=15)
    second = h.tick()
    assert second["source_run_id"] == retry.name
    assert len(h.orders) == 1  # Replaying the finished source reuses the committed intent.


@pytest.mark.parametrize("case", ["empty", "duplicate", "future_run", "undated_run"])
def test_source_manifest_and_cardinality_are_verified(tmp_path, case):
    h = Harness(tmp_path, "US")
    run, _ = native_source(h)
    bundle = json.loads((run / "decision_bundle_v2.json").read_text())
    manifest = json.loads((run / "run.json").read_text())
    if case == "empty":
        bundle["strategy_table"] = []
    if case == "duplicate":
        bundle["strategy_table"] *= 2
    if case == "future_run":
        manifest["finished_at"] = (h.now + timedelta(seconds=1)).isoformat()
    if case == "undated_run":
        manifest["finished_at"] = None
    atomic_write_json(run / "decision_bundle_v2.json", bundle)
    atomic_write_json(run / "run.json", manifest)
    if case == "empty":
        orders, diag = planner.plan(run, "US", h.now, (h.ticker,), {})
        assert orders == [] and diag["eligible_candidates"] == 0
    else:
        with pytest.raises((ValueError, TypeError)):
            planner.plan(run, "US", h.now, (h.ticker,), {})
    assert not h.calls


@pytest.mark.parametrize("market", ["KR", "US"])
def test_native_quantity_keeps_order_cap_and_demo_cash_checks(tmp_path, market):
    h = Harness(tmp_path, market)
    native_source(h)
    def no_cash(*args):
        account = h.account(*args)
        account[f"cash_only_buying_power_{'krw' if market == 'KR' else 'usd'}"] = 0
        return account
    assert "NO_STRATEGY_QUANTITY_WITHIN_LIMITS" in h.tick(account_loader=no_cash)["blockers"]
    assert not h.orders
    h.price = demo_runtime.CAPS[market] + 1
    assert "NO_STRATEGY_QUANTITY_WITHIN_LIMITS" in h.tick()["blockers"]
    assert not h.orders


def test_expiry_during_account_lookup_does_not_consume_strategy_intent(tmp_path):
    h = Harness(tmp_path, "US")
    native_source(h)
    def delayed_account(*args):
        # The VTS strategy signal now lives to observation + STRATEGY_SOURCE_MAX_AGE_SECONDS (240 s).
        h.now += timedelta(seconds=demo_runtime.STRATEGY_SOURCE_MAX_AGE_SECONDS)
        return h.account(*args)
    row = h.tick(account_loader=delayed_account)
    assert "STRATEGY_SIGNAL_EXPIRED_DURING_PREPARATION" in row["blockers"]
    assert not h.orders
    with sqlite3.connect(h.root / "us-strategy.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM strategy_attempts").fetchone()[0] == 0


@pytest.mark.parametrize("case", ["clear", "halted", "missing", "bad_date", "future", "stale"])
def test_submission_halt_evidence_uses_original_verified_clock(monkeypatch, case):
    from tests.dataflows.test_us_halts import NOW, feed, status
    from tradingagents.dataflows.intraday import us_halts
    halt = status(feed())
    if case == "halted":
        halt.update(status="halted", is_clear=False)
    if case == "missing":
        halt.pop("published_at")
    if case == "bad_date":
        halt["published_at"] = "2026-02-30T00:00:00Z"
    if case == "future":
        halt["published_at"] = (NOW + timedelta(seconds=1)).isoformat()
    if case == "stale":
        halt["published_at"] = (NOW - timedelta(seconds=120)).isoformat()
    monkeypatch.setattr(demo_validation, "normalize_kis_bars", lambda *a, **k: [])
    monkeypatch.setattr(us_halts.current_halts, "fetch", lambda *a, **k: halt)
    if case == "clear":
        result = demo_validation.attach_us_halt_evidence({}, {"output2": []}, "AAPL", lambda: NOW)
        assert result["halt_status"]["published_at"] == halt["published_at"]
        assert result["luld_status"]["is_clear"] is True
        assert result["reg_sho_status"]["short_sale_status"] == "unknown"
    else:
        with pytest.raises(ValueError, match="US_TRADING_HALT_NOT_CLEAR"):
            demo_validation.attach_us_halt_evidence({}, {"output2": []}, "AAPL", lambda: NOW)
def test_strategy_quote_must_recheck_the_requested_symbols_halt(monkeypatch):
    from types import SimpleNamespace
    from tradingagents.portfolio.kis import KisClient
    h = SimpleNamespace(session=SimpleNamespace(close=lambda: None),
        overseas_time_itemchartprice=lambda *a, **k: {"output2": [{}]},
        overseas_asking_price=lambda *a, **k: {})
    monkeypatch.setattr(KisClient, "from_api_keys", lambda **_: h)
    monkeypatch.setattr(demo_validation, "normalize_validation_quote", lambda **_: {"last_price": 100})
    seen = []
    def halt(quote, chart, ticker, clock):
        seen.append(ticker)
        raise ValueError("US_TRADING_HALT_NOT_CLEAR")
    monkeypatch.setattr(demo_validation, "attach_us_halt_evidence", halt)
    with pytest.raises(ValueError, match="US_TRADING_HALT_NOT_CLEAR"):
        demo_runtime.current_quote("US", "MSFT", lambda: None)
    assert seen == ["MSFT"]


def _aged(h, age):
    """The fixture row was observed 5 s before h.now; evaluate it when it is exactly `age` seconds old."""
    return h.now + timedelta(seconds=age - 5)


@pytest.mark.parametrize("market,action,owned", [("KR", "STARTER_NOW", {}), ("US", "STARTER_NOW", {}),
                                                  ("US", "EXIT_NOW", {"AAPL": 1})])
@pytest.mark.parametrize("age", [121, 150, 239])
def test_vts_source_window_accepts_121_to_239_seconds_only_when_requested(tmp_path, market, action, owned, age):
    h = Harness(tmp_path, market)
    run, _ = native_source(h, action=action)
    when, observed = _aged(h, age), h.now - timedelta(seconds=5)
    side = "SELL" if action == "EXIT_NOW" else "BUY"
    rows, diagnostics = planner.plan(run, market, when, (h.ticker,), owned)
    assert rows == [] and diagnostics["ticker_blockers"][h.ticker] == "STRATEGY_OBSERVATION_NOT_EXECUTABLE"
    rows, diagnostics = planner.plan(run, market, when, (h.ticker,), owned, max_age_seconds=240)
    assert [row["side"] for row in rows] == [side], diagnostics
    assert rows[0]["signal"]["valid_until"] == (observed + timedelta(seconds=240)).isoformat()
    assert h.calls == []


@pytest.mark.parametrize("age", [240, 241])
def test_vts_source_window_is_exclusive_at_240_seconds(tmp_path, age):
    h = Harness(tmp_path, "KR")
    run, _ = native_source(h)
    rows, diagnostics = planner.plan(run, "KR", _aged(h, age), (h.ticker,), {}, max_age_seconds=240)
    assert rows == [] and diagnostics["ticker_blockers"][h.ticker] == "STRATEGY_OBSERVATION_NOT_EXECUTABLE"


def test_vts_source_window_never_outlives_the_research_deadline(tmp_path):
    h = Harness(tmp_path, "KR")
    deadline = h.now + timedelta(seconds=100)
    contract = {"ticker": h.ticker, "analysis_asof": (h.now - timedelta(hours=1)).isoformat(),
        "action_if_triggered": "STARTER", "entry_valid_until": deadline.isoformat(),
        "entry_action_base": "WAIT", "risk_action": "HOLD", "invalid_if_intraday_below": h.price * .98}
    run, _ = native_source(h, contract=contract)
    rows, _ = planner.plan(run, "KR", _aged(h, 90), (h.ticker,), {}, max_age_seconds=240)
    assert rows[0]["signal"]["valid_until"] == deadline.isoformat()


def _entry_proof_source(h, quote_age_at_observation):
    """A BUY whose archived live quote predates the row's own observation by the given seconds."""
    run, contract = native_source(h)
    contract["structured_levels"] = [{"level_type": "BREAKOUT", "price": h.price - 100,
                                       "confirmation": "intraday", "confirmation_group": "pilot"}]
    directory = run / "tickers" / h.ticker
    atomic_write_json(directory / "execution_contract.json", contract)
    update = json.loads((directory / "execution_update.json").read_text())
    quote_at = (h.now - timedelta(seconds=5 + quote_age_at_observation)).isoformat()
    update["entry_confirmation_v2"] = {
        "plan": {"ticker": h.ticker, "market": h.market, "currency": "KRW" if h.market == "KR" else "USD",
                 "origin_session": quote_at[:10], "created_at": contract["analysis_asof"], "valid_sessions": 1,
                 "quote_max_age_seconds": 120, "max_open_delay_seconds": 60, "execution_window_seconds": 1800,
                 "max_gap_bps": 200,
                 "alternatives": [[{"id": "pilot-0", "stage": "intraday", "direction": "above", "level": h.price - 100}]]},
        "live_quote": {"source": "kis", "ticker": h.ticker, "market": h.market, "session": quote_at[:10],
                       "currency": "KRW" if h.market == "KR" else "USD", "kind": "quote", "price": h.price,
                       "event_at": quote_at, "observed_at": quote_at}}
    atomic_write_json(directory / "execution_update.json", update)
    return run, datetime.fromisoformat(quote_at)


@pytest.mark.parametrize("age", [121, 150, 239])
def test_entry_proof_quote_window_follows_the_vts_source_window_only(tmp_path, age):
    h = Harness(tmp_path, "KR")
    # Source observation is fresh (100 s) for the default planner, but its archived quote is `age` s old.
    run, quote_at = _entry_proof_source(h, age - 100)
    when = _aged(h, 100)
    rows, diagnostics = planner.plan(run, "KR", when, (h.ticker,), {})
    assert rows == [] and diagnostics["ticker_blockers"][h.ticker] == "ENTRY_SESSION_CONFIRMATION_UNVERIFIED"
    rows, diagnostics = planner.plan(run, "KR", when, (h.ticker,), {}, max_age_seconds=240)
    assert len(rows) == 1, diagnostics
    assert datetime.fromisoformat(rows[0]["signal"]["valid_until"]) == min(
        h.now - timedelta(seconds=5) + timedelta(seconds=240), quote_at + timedelta(seconds=240))


def test_entry_proof_quote_is_exclusive_at_240_seconds_under_the_vts_window(tmp_path):
    h = Harness(tmp_path, "KR")
    run, _ = _entry_proof_source(h, 140)  # the archived quote is 140 s older than the observation
    rows, _ = planner.plan(run, "KR", _aged(h, 99), (h.ticker,), {}, max_age_seconds=240)  # quote 239 s
    assert len(rows) == 1
    for source_age in (100, 101):  # quote 240 s and 241 s, observation itself still fresh
        rows, diagnostics = planner.plan(run, "KR", _aged(h, source_age), (h.ticker,), {}, max_age_seconds=240)
        assert rows == [] and diagnostics["ticker_blockers"][h.ticker] == "ENTRY_SESSION_CONFIRMATION_UNVERIFIED"


def test_recheck_entry_never_uses_the_archived_quote_override(tmp_path):
    import inspect
    assert "quote_max_age_override" not in inspect.getsource(planner.recheck_entry)
    assert inspect.signature(planner.plan).parameters["max_age_seconds"].default == 120


@pytest.mark.parametrize("market", ["KR", "US"])
def test_vts_native_lane_admits_a_150_second_old_source_to_the_order_path(tmp_path, market):
    h = Harness(tmp_path, market)
    native_source(h)
    h.now += timedelta(seconds=145)  # observation is now 150 s old; the live quote is fresh
    row = h.tick()
    assert "SOURCE_SIGNALS_EXPIRED_OR_UNDATED" not in row["blockers"]
    assert row["source_diagnostics"]["blockers"] == []
    # Candidate, fresh order-time quote, account and sizing all passed for the 150 s old source.
    assert row["admission_counts"] == {"strategy_signals": 1, "candidates_checked": 1, "priced": 1,
                                       "cash_and_size_passed": 1}


@pytest.mark.parametrize("market", ["KR", "US"])
def test_vts_native_lane_submits_a_150_second_old_source(tmp_path, market):
    h = Harness(tmp_path, market)
    native_source(h)
    h.now += timedelta(seconds=145)
    row = h.tick()
    assert row["orders"] and row["orders"][0]["status"] == "ACKNOWLEDGED", row


@pytest.mark.parametrize("market", ["KR", "US"])
def test_vts_native_lane_still_refuses_a_source_240_seconds_old(tmp_path, market):
    h = Harness(tmp_path, market)
    native_source(h)
    h.now += timedelta(seconds=235)
    row = h.tick()
    assert "SOURCE_SIGNALS_EXPIRED_OR_UNDATED" in row["blockers"] and not h.orders


def test_order_time_quote_older_than_120_seconds_is_still_refused_with_an_extended_source(tmp_path):
    h = Harness(tmp_path, "KR")
    native_source(h)
    h.now += timedelta(seconds=145)
    def stale_quote(market, ticker, clock):
        old = (h.now - timedelta(seconds=121)).isoformat()
        return {**h.quote(market, ticker, clock), "observed_at": old, "ingested_at": old}
    row = h.tick(quote_loader=stale_quote)
    assert not h.orders and not row["orders"], row
    assert row["source_diagnostics"]["blockers"] == []  # the source was accepted; the quote was not


def test_account_lookup_delay_of_121_seconds_still_never_submits(tmp_path):
    h = Harness(tmp_path, "US")
    native_source(h)
    def delayed_account(*args):
        h.now += timedelta(seconds=121)
        return h.account(*args)
    row = h.tick(account_loader=delayed_account)
    assert not h.orders and all(order["status"] == "BLOCKED" for order in row["orders"])


def test_archived_proposals_mode_keeps_the_120_second_source_window(tmp_path):
    h = BrokerHarness(tmp_path, "KR")  # default allocation mode: ARCHIVED_PROPOSALS
    h.now += timedelta(seconds=145)
    row = h.tick()
    assert "SOURCE_SIGNALS_EXPIRED_OR_UNDATED" in row["blockers"] and not h.orders


@pytest.mark.parametrize("market", ["KR", "US"])
@pytest.mark.parametrize("native", [True, False])
def test_signal_age_limit_is_set_on_the_broker_only_for_the_vts_strategy_lane(tmp_path, market, native):
    from contextlib import contextmanager
    h = Harness(tmp_path, market) if native else BrokerHarness(tmp_path, market)
    if native:
        native_source(h)
    seen = []
    original = h.factory

    @contextmanager
    def watching(*args, **kwargs):
        with original(*args, **kwargs) as broker:
            seen.append(broker)
            yield broker
            seen.append(broker.signal_max_age_seconds)
    h.factory = watching
    h.tick(**({"session_resolver": regular_session} if not native else {}))
    limits = [item for item in seen if item is None or type(item) is int]
    assert limits and set(limits) == ({demo_runtime.STRATEGY_SOURCE_MAX_AGE_SECONDS} if native else {None})
