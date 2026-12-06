from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import socket
import sqlite3

import pytest

from tradingagents.eval.comparable_performance import (
    CostRate,
    ETFDistribution,
    Instrument,
    NavObservation,
    PositionMark,
    ValuationStatus,
    daily_nav,
    etf_observations,
    resolve_cost,
)
from tradingagents.eval.evidence_manifest import available_before, compare, input_receipt, offline_guard, verify_inputs
from tradingagents.eval.exit_attribution_study import (
    ANCHOR,
    SELECTED,
    Entry,
    ExitOutcome,
    RiskBudget,
    SizingPlan,
    equal_risk_attribution,
    equal_risk_quantity,
    fixed_entry_attribution,
    unchanged_policy_anchor,
)
from tradingagents.eval.paired_selection_study import (
    SelectionCandidate, diagnose_pure_rules, paired_returns, selection_weights,
)
from tradingagents.eval.signal_funnel_audit import execution_funnel, receipt_origin, trace_execution
from tradingagents.execution.prism_autotrader import AutotraderPolicy


DAYS = (date(2026, 11, 16), date(2026, 11, 17), date(2026, 11, 18))
OPEN = datetime(2026, 11, 16, 0, 1, tzinfo=timezone.utc)
PREOPEN = OPEN - timedelta(hours=1)


def test_receipt_presence_reproduces_legacy_exclusion_and_audits_damage():
    manifest = {"settings": {"run_mode": "full"}}
    row = {"status": "success", "started_at": PREOPEN.isoformat()}
    assert receipt_origin(manifest, row) == ("full", None)
    assert receipt_origin(manifest, {**row, "research_reuse": None}) == ("reused_full", "PROVENANCE_UNVERIFIED")
    assert receipt_origin(manifest, {**row, "overlay_research_source": None}) == ("overlay_only", "PROVENANCE_UNVERIFIED")


def test_hold_conditional_buy_and_synthetic_exclusion():
    snapshot = {
        "decision_key": ["KR", "005930.KS", PREOPEN.isoformat()],
        "contract": {"type": "archived"},
        "candidate": {"stance": "BULLISH", "action_now": "WAIT", "action_if_triggered": "STARTER_IF_TRIGGERED",
                      "structured_decision": {"rating": "HOLD", "conditional_entry_action": "STARTER"}},
        "original_decision_finished_at": PREOPEN,
        "published_at": PREOPEN,
        "candidate_available_at": PREOPEN + timedelta(minutes=1),
        "opportunity_at": OPEN, "expires_at": OPEN + timedelta(hours=1), "lineage_verified": True,
    }
    result = execution_funnel([snapshot, {**snapshot, "synthetic": True}])
    assert result["opportunities"] == 1 and result["synthetic_controls"] == 1
    assert result["by_stage"]["buy_intent"] == {"PASS": 1}
    assert result["by_stage"]["buy_gate"] == {"NOT_AVAILABLE": 1}
    assert result["rows"][0]["first_blocked_stage"] == "buy_gate"
    assert execution_funnel([])["status"] == "NOT_AVAILABLE"


def test_availability_uses_original_and_candidate_clocks_independently():
    assert available_before(OPEN, original=PREOPEN, candidate=None)["status"] == "UNKNOWN"
    assert available_before(OPEN, original=PREOPEN, candidate=OPEN)["status"] == "FAIL"
    assert available_before(OPEN, original=PREOPEN, candidate=PREOPEN)["status"] == "PASS"


def test_absent_evidence_is_not_a_match():
    result = compare(None, None, None)
    assert (result["status"], result["reason"]) == ("NOT_AVAILABLE", "EVIDENCE_ABSENT")
    assert compare(0, 0, "a" * 64)["status"] == "MATCH"
    assert compare(0, 1, "a" * 64)["status"] == "DIFFERENCE"


def test_execution_requires_publication_before_original_completion():
    snapshot = {"decision_key": "one", "original_decision_finished_at": PREOPEN,
                "candidate_available_at": PREOPEN + timedelta(minutes=1), "opportunity_at": OPEN,
                "expires_at": OPEN + timedelta(hours=1), "lineage_verified": True}
    assert trace_execution(snapshot)["stages"]["lineage_and_ttl"] == "FAIL"
    assert trace_execution({**snapshot, "published_at": PREOPEN})["stages"]["lineage_and_ttl"] == "PASS"
    future = trace_execution({**snapshot, "published_at": PREOPEN, "analysis_as_of": PREOPEN - timedelta(seconds=1)})
    assert future["stages"]["original_analysis"] == "UNKNOWN"
    assert future["stages"]["lineage_and_ttl"] == "FAIL"
    assert "OPPORTUNITY_AFTER_ANALYSIS_CUTOFF" in future["reasons"]


@pytest.mark.parametrize("clock, stamp, reason", [
    ("filled_at", OPEN + timedelta(hours=2), "STAGE_AFTER_ANALYSIS_CUTOFF"),
    ("available_at", PREOPEN - timedelta(seconds=1), "STAGE_BEFORE_CANDIDATE_PUBLICATION"),
    ("available_at", "invalid", "STAGE_TIME_UNVERIFIED"),
    ("filled_at", None, "STAGE_TIME_UNVERIFIED"),
    ("filled_at", OPEN, None),
])
def test_execution_receipt_time_bounds(clock, stamp, reason):
    cutoff = OPEN + timedelta(hours=1)
    snapshot = {"decision_key": "one", "original_decision_finished_at": PREOPEN,
                "candidate_available_at": PREOPEN, "opportunity_at": OPEN, "analysis_as_of": cutoff,
                "expires_at": cutoff, "lineage_verified": True,
                "research_fill": {"status": "PASS", "receipt": "receipt", clock: stamp}}
    result = execution_funnel([snapshot])
    assert result["by_stage"]["research_fill"] == {"UNKNOWN" if reason else "PASS": 1}
    if reason:
        assert reason in result["rows"][0]["reasons"]


def test_etf_cost_uses_product_row_and_does_not_inherit_stock_tax():
    stock = CostRate("KR", "STOCK", None, DAYS[0], None, 5, 0, 20, 0, 0, 0, 5, 0,
                     "stock-receipt", "a" * 64, PREOPEN)
    etf = Instrument("KR", "ETF", "069500", "KRW")
    assert resolve_cost([stock], etf, DAYS[0], as_of=OPEN)["rate"] is None
    provisional = replace(stock, instrument_type="ETF", ticker="069500", sell_tax_bps=0, source_id=None)
    result = resolve_cost([stock, provisional], etf, DAYS[0], as_of=OPEN)
    assert result["status"] == ValuationStatus.COST_ASSUMPTION_UNVERIFIED
    assert result["rate"].sell_bps == 10


def test_future_and_undated_cost_rows_cannot_change_selected_rate():
    general = CostRate("KR", "ETF", None, DAYS[0], None, 5, 0, 0, 0, 0, 0, 0, 0, "rate", "a" * 64, PREOPEN)
    etf = Instrument("KR", "ETF", "069500", "KRW")
    exact = replace(general, ticker=etf.ticker, source_id="exact")
    future = replace(exact, available_at=OPEN + timedelta(seconds=1))
    undated = replace(exact, available_at=None)
    future_publication = replace(exact, published_at=OPEN + timedelta(seconds=1))
    malformed_publication = replace(exact, published_at="invalid")
    assert resolve_cost([general, future, undated], etf, DAYS[0], as_of=OPEN)["rate"] == general
    assert resolve_cost([general, future_publication, malformed_publication], etf, DAYS[0], as_of=OPEN)["rate"] == general
    assert resolve_cost([general, exact, future], etf, DAYS[0], as_of=OPEN)["rate"] == exact
    published_at_cutoff = replace(exact, published_at=OPEN, available_at=None)
    assert resolve_cost([general, published_at_cutoff], etf, DAYS[0], as_of=OPEN)["rate"] == published_at_cutoff
    assert resolve_cost([future], etf, DAYS[0], as_of=OPEN)["rate"] is None


def test_etf_split_and_distribution_value_positions_once():
    etf = Instrument("KR", "ETF", "069500", "KRW")
    observations, basis = etf_observations(
        DAYS, dict(zip(DAYS, (100, 48, 48))), instrument=etf, capital=1000, entry_open=100,
        buy_bps=0, sell_bps=0, price_basis="unadjusted", distributions=[ETFDistribution(DAYS[1], DAYS[-1], 2, "a" * 64)],
        split_ratios={DAYS[1]: 2},
    )
    result = daily_nav(DAYS, observations, initial_capital=1000, currency="KRW", base_currency="KRW",
                       return_basis=basis, lane="ETF")
    assert result["net_return"] == pytest.approx(0)
    assert result["rows"][1]["positions_value"] == pytest.approx(960)
    assert result["rows"][1]["cash"] == 0
    assert result["rows"][1]["dividend_receivable"] == pytest.approx(40)
    assert result["rows"][2]["dividends"] == pytest.approx(40)
    with pytest.raises(ValueError, match="already"):
        etf_observations(DAYS, {}, instrument=etf, capital=1000, entry_open=100,
                         buy_bps=0, sell_bps=0, price_basis="total_return_adjusted",
                         distributions=[ETFDistribution(DAYS[1], DAYS[-1], 2, "a" * 64)], split_ratios=None)


def test_etf_duplicate_distribution_is_idempotent_and_conflicting_receipt_is_unknown():
    payment = ETFDistribution(DAYS[1], DAYS[-1], 2, "a" * 64)
    options = dict(instrument=Instrument("KR", "ETF", "069500", "KRW"), capital=1000, entry_open=100,
                   buy_bps=0, sell_bps=0, price_basis="unadjusted", split_ratios={})
    closes = dict.fromkeys(DAYS, 100)
    single = etf_observations(DAYS, closes, distributions=[payment], **options)
    assert etf_observations(DAYS, closes, distributions=[payment, payment], **options) == single
    observations, basis = etf_observations(
        DAYS, closes, distributions=[payment, replace(payment, receipt_sha256="b" * 64)], **options,
    )
    assert basis == ValuationStatus.UNKNOWN
    result = daily_nav(DAYS, observations, initial_capital=1000, currency="KRW", base_currency="KRW",
                       return_basis=basis, lane="ETF")
    assert result["net_return"] is None
    assert "DISTRIBUTION_RECEIPT_CONFLICT" in result["rows"][1]["valuation_reasons"]


@pytest.mark.parametrize("field", ["trading_costs", "dividends", "dividend_receivable"])
def test_missing_nav_components_do_not_certify_zero_return(field):
    day = DAYS[0]
    observation = replace(NavObservation(day, 100), **{field: None})
    result = daily_nav([day], {day: observation}, initial_capital=100, currency="KRW", base_currency="KRW", lane="CASH")
    assert result["net_return"] is None
    assert result["rows"][0]["return"] is None
    assert result["rows"][0]["valuation_status"] == ValuationStatus.UNKNOWN


def test_carried_marks_and_missing_fx_do_not_supply_returns():
    observations = {
        DAYS[0]: NavObservation(DAYS[0], 0, (PositionMark("AAA", 10, 100, 990, 20),), fx_to_base=1250),
        DAYS[1]: NavObservation(DAYS[1], 0, (PositionMark("AAA", 10, 100, evidence=ValuationStatus.CARRIED_PRICE),)),
        DAYS[2]: NavObservation(DAYS[2], 0, (PositionMark("AAA", 10, 104),), fx_to_base=1300),
    }
    result = daily_nav(DAYS, observations, initial_capital=1000, currency="USD", base_currency="KRW",
                       initial_fx=1250, lane="LLM")
    assert result["rows"][0]["unrealized_pnl"] == pytest.approx(10)
    assert result["rows"][0]["nav_after_hypothetical_sale"] == pytest.approx(998)
    assert result["rows"][1]["indicative_nav"] == 1000
    assert [row["return"] for row in result["rows"]] == [0, None, None]
    assert result["max_drawdown"] is None and result["base_net_return"] is None


def test_currency_uses_flow_time_conversion():
    row = NavObservation(DAYS[0], 110, external_flow=10, fx_to_base=1200, flow_in_base=11500)
    result = daily_nav(DAYS[:1], {DAYS[0]: row}, initial_capital=100, currency="USD",
                       base_currency="KRW", initial_fx=1000, lane="CASH")
    assert result["net_return"] == 0
    assert result["base_net_return"] == pytest.approx((132000 - 11500) / 100000 - 1)


def test_common_cohort_waits_for_late_member_and_pair_does_not_bridge_gaps():
    regular = SelectionCandidate("A", "first", PREOPEN, PREOPEN, True, False)
    late = SelectionCandidate("B", "late", PREOPEN, OPEN, False, True)
    assert selection_weights([regular, late], opened_at=OPEN, cohort_complete=True)["status"] == "UNKNOWN"
    plans = selection_weights([regular, replace(late, available_at=PREOPEN)], opened_at=OPEN, cohort_complete=True)
    assert plans["weights"]["equal_weight"] == {"A": .5, "B": .5}
    assert plans["weights"]["llm"] == {"B": 1}
    pairs = paired_returns(DAYS, {DAYS[0]: .05, DAYS[2]: .06}, {day: 0 for day in DAYS},
                           comparison="PAIRED_SELECTION", currency="KRW", minimum_improvement=.01,
                           minimum_sessions=2, block_lengths=(2,), replicates=50)
    assert pairs["valid_pairs"] == 2
    assert pairs["rows"][1]["difference"] is None
    assert pairs["bootstrap"]["intervals"][2]["blocks"] == 0
    assert pairs["status"] == "INCONCLUSIVE"


def test_paired_bootstrap_gives_short_and_long_runs_equal_observation_weight():
    differences = ([-.10] * 20 + [None]) * 20 + [.05] * 400
    days = [DAYS[0] + timedelta(days=i) for i in range(len(differences))]
    options = dict(comparison="PAIRED_SELECTION", currency="KRW", minimum_improvement=.01, block_lengths=(20,))
    result = paired_returns(days, dict(zip(days, differences)), dict.fromkeys(days, 0), **options)
    block = result["bootstrap"]["intervals"][20]
    assert result["mean_daily_difference"] == pytest.approx(-.025)
    assert result["status"] == "NOT_SUPPORTED"
    assert block["interval"][0] <= -.025 <= block["interval"][1]
    assert block["least_block_membership"] == block["greatest_block_membership"] == 20
    isolated = days[-1] + timedelta(days=2)
    adds_gap = [*days, days[-1] + timedelta(days=1), isolated]
    result = paired_returns(adds_gap, {**dict(zip(days, differences)), isolated: .05},
                            dict.fromkeys(adds_gap, 0), **options)
    assert result["status"] == "INCONCLUSIVE"
    assert result["bootstrap"]["intervals"][20]["interval"] is None


@pytest.mark.parametrize("field", ["rule_selects", "stored_llm_selects"])
def test_selection_requires_both_observed_selection_decisions(field):
    row = replace(SelectionCandidate("A", "one", PREOPEN, PREOPEN, True, False), **{field: None})
    result = selection_weights([row], opened_at=OPEN, cohort_complete=True)
    assert result["status"] == "NOT_AVAILABLE"
    assert result["weights"] is None


def test_fixed_entry_retains_shares_and_equal_risk_ignores_future_fill():
    entry = Entry("one", "005930", "tech", PREOPEN, PREOPEN, PREOPEN, OPEN, 100, 100, 20)
    closed = OPEN + timedelta(days=1)
    narrow = ExitOutcome(95, 110, closed, "MINUTE", 0, "TARGET")
    wide = ExitOutcome(90, 109, closed, "MINUTE", 0, "TARGET")
    outcomes = {ANCHOR: {"one": narrow}, SELECTED: {"one": wide}}
    budget = RiskBudget(100, 0, 5000, 0, 3, 2)
    narrow_plan = SizingPlan(PREOPEN, 95, 0, "a" * 64)
    wide_plan = SizingPlan(PREOPEN, 90, 0, "b" * 64)
    assert equal_risk_quantity(entry, narrow_plan, budget=budget, cash=5000) == (20, 5)
    gap = replace(entry, fill_price=260)
    assert equal_risk_quantity(gap, narrow_plan, budget=budget, cash=5000) == (20, 5)
    with pytest.raises(ValueError, match="available by the quote"):
        equal_risk_quantity(entry, replace(narrow_plan, available_at=OPEN), budget=budget, cash=5000)
    assert [row["quantity"] for row in fixed_entry_attribution([entry], outcomes, as_of=closed)["rows"]] == [20, 20]
    result = equal_risk_attribution([gap], outcomes, initial_cash=5000, budget=budget,
                                    plans={ANCHOR: {"one": narrow_plan}, SELECTED: {"one": wide_plan}}, as_of=closed)
    assert result["rows"][0]["reason"] == "GAP_EXCEEDS_CASH"
    assert result["rows"][1]["quantity"] == 10


def test_exit_attribution_rejects_unknown_prices_future_exits_and_conflicting_stops():
    entry = Entry("one", "005930", "tech", PREOPEN, PREOPEN, PREOPEN, OPEN, 100, 100, 20)
    cutoff = OPEN + timedelta(hours=1)
    outcome = ExitOutcome(95, 110, cutoff, "MINUTE", 0, "TARGET")
    unknown = replace(outcome, price_evidence="UNKNOWN")
    outcomes = {ANCHOR: {"one": unknown}, SELECTED: {"one": outcome}}
    unknown_price = fixed_entry_attribution([entry], outcomes, as_of=cutoff)
    assert [row["status"] for row in unknown_price["rows"]] == ["NOT_AVAILABLE", "MEASURED"]
    assert fixed_entry_attribution([entry], outcomes)["status"] == "NOT_AVAILABLE"

    outcomes[ANCHOR]["one"] = replace(outcome, marked_at=cutoff + timedelta(seconds=1))
    fixed = fixed_entry_attribution([entry], outcomes, as_of=cutoff)
    assert [row["status"] for row in fixed["rows"]] == ["NOT_AVAILABLE", "MEASURED"]

    budget = RiskBudget(100, 0, 5000, 0, 3, 2)
    plans = {ANCHOR: {"one": SizingPlan(PREOPEN, 95, 0, "a" * 64)},
             SELECTED: {"one": SizingPlan(PREOPEN, 90, 0, "b" * 64)}}
    result = equal_risk_attribution([entry], outcomes, initial_cash=5000, budget=budget, plans=plans, as_of=cutoff)
    assert result["status"] == "NOT_AVAILABLE"
    assert result["rows"][0]["status"] == "NOT_AVAILABLE"
    assert (result["rows"][1]["status"], result["rows"][1]["reason"]) == ("UNKNOWN", "SIZING_STOP_MISMATCH")


def test_unchanged_anchor_explicitly_uses_llm_strategy(monkeypatch, tmp_path):
    from tradingagents.eval import exit_attribution_study as study

    def run(*args, **kwargs):
        assert kwargs["entry_mode"] == "llm_gate"
        assert kwargs["_study"].design is None
        assert kwargs["reports_at_open"]
        assert tuple(kwargs["sessions"]) == sessions
        return {"experiment_manifest": {"policy_sha256": "digest"}}

    sessions = ((DAYS[0], OPEN, OPEN + timedelta(hours=6)),)
    monkeypatch.setattr(study, "replay_autotrader", run)
    monkeypatch.setattr(study, "_study_lane", lambda result, sessions, market, control: {"control": control})
    snapshot = tmp_path / "prepared"
    run = snapshot / "runs" / "2026" / "sample"
    candidate = run / "portfolio-private" / "portfolio_candidates.json"
    candidate.parent.mkdir(parents=True)
    manifest = run / "run.json"
    manifest.write_text("{}", encoding="utf-8")
    candidate.write_text("{}", encoding="utf-8")
    daily = tmp_path / "daily.json"
    daily.write_text('{"market":"KR","price_basis":"unadjusted","rows":[]}', encoding="utf-8")
    receipts = [{"run_id": "sample", "manifest_sha256": input_receipt(manifest).sha256,
                 "candidates_sha256": input_receipt(candidate).sha256}]
    policy = AutotraderPolicy(telegram_enabled=False)
    from dataclasses import asdict
    import json
    from tradingagents.execution.policy_history import policy_sha256

    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps(asdict(policy)), encoding="utf-8")
    identity = {
        "daily_file_sha256": input_receipt(daily).sha256, "replay_sources_sha256": study._digest(receipts),
        "lineage_sha256": study._digest({}), "policy_sha256": policy_sha256(policy_file),
        "sessions_sha256": study._digest([[part.isoformat() for part in session] for session in sessions]),
    }
    options = dict(
        archive=tmp_path / "archive", snapshot=snapshot, receipts=receipts, market="KR",
        start=DAYS[0], end=DAYS[0], sessions=sessions, policy=policy,
        daily_bars=daily, minute_loader=None, minute_days=[], revision={"code_revision": "example"},
        scratch=tmp_path / "scratch", expected_identity=identity,
    )
    result = unchanged_policy_anchor(**options)
    candidate.write_text('{"tampered":true}', encoding="utf-8")
    assert unchanged_policy_anchor(**options)["reason"] == "C5_RUN_RECEIPT_MISMATCH"
    assert result["selected"] == "atr2.0/policy/10"
    assert result["policy_sha256"] == "digest"
    assert result["result"] == {"control": False}


def test_offline_boundary_preserves_inputs_and_counts_zero_violations(tmp_path, monkeypatch):
    from tradingagents.execution import prism_autotrader as trader

    source = tmp_path / "input"
    source.mkdir()
    file = source / "snapshot.json"
    file.write_text("{}", encoding="utf-8")
    receipt = input_receipt(file)
    output = tmp_path / "output"
    downstream = []

    def forbidden(*args, **kwargs):
        downstream.append("live_broker")
        raise AssertionError("live broker was invoked")

    for name in ("_default_broker_executor", "_default_quote_loader", "_default_telegram_sender"):
        monkeypatch.setattr(trader, name, forbidden)
    with offline_guard(output, readonly=(source,)) as audit:
        output.mkdir()
        assert file.read_text(encoding="utf-8") == "{}"
        (output / "result.json").write_text("{}", encoding="utf-8")
        assert execution_funnel([])["status"] == "NOT_AVAILABLE"
        assert not verify_inputs([receipt])
    assert audit.blocked == []
    assert audit.permitted_writes == 2 and not downstream


def test_offline_boundary_denies_network_input_and_operational_writes(tmp_path):
    output, protected = tmp_path / "research", tmp_path / "operational"
    output.mkdir()
    protected.mkdir()
    with offline_guard(output, readonly=(protected,)) as audit:
        with pytest.raises(PermissionError):
            socket.socket()
        with pytest.raises(PermissionError):
            (protected / "enabled.json").write_text("{}", encoding="utf-8")
        with pytest.raises(PermissionError):
            sqlite3.connect(protected / "ledger.sqlite")
    assert audit.blocked == ["socket.__new__", "open", "sqlite3.connect"]
    assert not list(protected.iterdir())




def _c4_diagnostic(slope, receipt, **options):
    from types import SimpleNamespace

    day = DAYS[0]
    priors = [day - timedelta(days=offset) for offset in range(61, 0, -1)]
    key = ("ABC", day)
    bars = {prior: SimpleNamespace(open=100 + slope * index, close=100 + slope * index,
                                   high=101 + slope * index, low=99 + slope * index)
            for index, prior in enumerate(priors)}
    return diagnose_pure_rules(
        universe=("ABC",), universe_sha256="a" * 64, listed={key: True}, calendar=[*priors, day],
        sessions=[day], panels={"ABC": bars}, min_stop_pct=2, corporate_actions_ok={key: True},
        execution={key: receipt}, **options,
    )


def test_c4_distinguishes_no_evidence_from_a_complete_rule_rejection():
    assert _c4_diagnostic(0, {})["status"] == "VERIFIED_NO_ENTRIES"
    assert _c4_diagnostic(.2, {"status": "QUEUED", "receipt": "sample"})["status"] == "NOT_AVAILABLE"
    assert _c4_diagnostic(.2, {"status": "UNFILLED_INSUFFICIENT_CASH", "receipt": "sample"})["status"] == "VERIFIED_NO_ENTRIES"


def test_c4_missing_fill_clock_cannot_supply_a_filled_trade():
    result = _c4_diagnostic(.2, {"status": "FILLED", "receipt": "sample"})
    assert result["states"] == {"EXECUTION_UNVERIFIED": 1}


@pytest.mark.parametrize("clock, reason", [
    (OPEN, None),
    (OPEN + timedelta(hours=2), "FILL_AFTER_ANALYSIS_CUTOFF"),
    (OPEN - timedelta(minutes=2), "FILL_OUTSIDE_SESSION"),
    ("invalid", "FILL_TIME_UNVERIFIED"),
])
def test_c4_counts_only_fill_receipts_within_cutoff_and_regular_session(clock, reason):
    result = _c4_diagnostic(.2, {"status": "FILLED", "receipt": "sample", "filled_at": OPEN, "available_at": clock},
                            market="KR", as_of=OPEN + timedelta(hours=1))
    assert result["states"] == ({"FILLED": 1} if reason is None else {"EXECUTION_UNVERIFIED": 1})
    assert result["rows"][0]["reason"] == reason
