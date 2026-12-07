from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from tradingagents.dataflows.minute_store import MinuteBar
from tradingagents.research_calendar import research_sessions
from tradingagents.execution.autotrading_readiness import (
    Artifact,
    Ledger,
    Replay,
    Trade,
    _benchmark,
    _measurement_gate,
    _minute_check,
    audit_minute_population,
    trade_reconciliation,
)


ZONE = ZoneInfo("Asia/Seoul")
OPENED = datetime(2026, 11, 16, 0, 1, tzinfo=timezone.utc)
CLOSED = datetime(2026, 11, 17, 4, tzinfo=timezone.utc)
DAY = OPENED.date()


def minute_evidence(**patch):
    return {
        "evidence_class": "MINUTE_REPLAY_RESEARCH_ONLY",
        "minute_coverage": {
            "expected_checks": 10, "covered_checks": 8, "checks_with_completed_bar": 9,
            "checks_with_next_open": 8, "ticker_sessions": 2, "daily_fallback_ticker_sessions": 0,
            "ratio": 0.8, **patch,
        },
    }


@pytest.mark.parametrize("fields, reason", [
    ({"expected_checks": True}, "MINUTE_COVERAGE_UNVERIFIED"),
    ({"expected_checks": 10.0}, "MINUTE_COVERAGE_UNVERIFIED"),
    ({"covered_checks": -1}, "MINUTE_COVERAGE_UNVERIFIED"),
    ({"checks_with_completed_bar": 7}, "MINUTE_COUNTS_CONTRADICT"),
    ({"checks_with_next_open": 11}, "MINUTE_COUNTS_CONTRADICT"),
    ({"daily_fallback_ticker_sessions": 3}, "MINUTE_COUNTS_CONTRADICT"),
    ({"ratio": 80}, "MINUTE_RATIO_CONTRADICTS_COUNTS"),
    ({"ratio": 0.81}, "MINUTE_RATIO_CONTRADICTS_COUNTS"),
])
def test_minute_coverage_rejects_contradictory_or_invalid_evidence(fields, reason):
    result = _minute_check(minute_evidence(**fields))
    assert (result["status"], result["reason"], result["minute_coverage_pct"]) == ("UNKNOWN", reason, None)


@pytest.mark.parametrize("covered, status, reason", [(80, "PASS", ""), (79, "FAIL", "MINUTE_COVERAGE_TOO_LOW")])
def test_gate_0_minute_coverage_threshold(monkeypatch, covered, status, reason):
    summary = minute_evidence(expected_checks=100, covered_checks=covered, checks_with_completed_bar=90,
                              checks_with_next_open=covered, ratio=covered / 100)
    summary["experiment_manifest"] = {"code_revision": "c" * 40, "policy_sha256": "a" * 64}
    replay = Replay(Artifact(Path("replay.json"), "PASS"), "PASS", "", DAY, DAY, summary)
    monkeypatch.setattr("tradingagents.execution.autotrading_readiness._reconcile",
                        lambda *_: {"status": "PASS", "reasons": [], "detail": {"status": "PASS"}})

    gate = _measurement_gate([replay], Ledger(Path("shadow.sqlite"), "PASS", ""), [], CLOSED, ZONE, None, "a" * 64, 20)

    assert gate["status"] == status
    minute = gate["actual"]["replays"][0]["minute"]
    assert (minute["status"], minute["reason"], minute["minute_coverage_pct"]) == (status, reason, covered)


def test_minute_coverage_requires_raw_counts_at_the_threshold():
    summary = {"evidence_class": "MINUTE_REPLAY_RESEARCH_ONLY",
               "minute_coverage": {"expected_checks": 100, "covered_checks": 80, "ratio": 0.8}}
    result = _minute_check(summary)
    assert (result["status"], result["reason"]) == ("UNKNOWN", "MINUTE_COVERAGE_UNVERIFIED")


@pytest.mark.parametrize("expected, covered, completed, next_open, status, reason", [
    (154, 124, 124, 124, "UNKNOWN", "MINUTE_COUNTS_CONTRADICT"),
    (154, 70, 78, 70, "UNKNOWN", "MINUTE_COUNTS_CONTRADICT"),
    (154, 70, 70, 78, "UNKNOWN", "MINUTE_COUNTS_CONTRADICT"),
    (154, 60, 70, 70, "UNKNOWN", "MINUTE_COUNTS_CONTRADICT"),
    (155, 70, 70, 70, "UNKNOWN", "MINUTE_COVERAGE_UNVERIFIED"),
    (154, 77, 77, 77, "FAIL", "MINUTE_COVERAGE_TOO_LOW"),
])
def test_fallback_sessions_cannot_supply_minute_checks(expected, covered, completed, next_open, status, reason):
    result = _minute_check(minute_evidence(
        expected_checks=expected, covered_checks=covered, checks_with_completed_bar=completed,
        checks_with_next_open=next_open, daily_fallback_ticker_sessions=1, ratio=covered / expected,
    ))
    assert (result["status"], result["reason"]) == (status, reason)


def test_minute_zero_divided_by_zero_and_unrecognized_class():
    zero = minute_evidence(expected_checks=0, covered_checks=0, checks_with_completed_bar=0,
                           checks_with_next_open=0, ratio=None)
    zero["evidence_class"] = "MINUTE_PARTIAL_RESEARCH_ONLY"
    assert _minute_check(zero)["reason"] == "MINUTE_NO_EXPECTED_CHECKS"
    assert _minute_check(zero)["status"] == "UNKNOWN"
    new_class = {**minute_evidence(), "evidence_class": "MINUTE_PRETEND_COMPLETE"}
    assert _minute_check(new_class)["status"] == "UNKNOWN"


def trade(ticker, **patch):
    row = {
        "quantity": 4, "buy_price": 100, "sell_price": 110, "fee_and_tax": 2,
        "fee": 1, "tax": 1, "slippage": 0, "net_pnl": 38,
        "intent_id": f"sample-{ticker}", "original_decision_id": f"original-{ticker}",
        "side": "BUY", "exit_reason": "TARGET", "price_evidence": "MINUTE",
        **patch,
    }
    return Trade(ticker, OPENED, CLOSED, row["net_pnl"], row)


def keyed_trade(ticker="005930", **patch):
    return trade(ticker, **({
        "reconcile_key": f"sample-{ticker}",
        "fill_price_evidence": {
            "entry": {"source": "REPLAY_MINUTE_OPEN", "observed_at": OPENED.isoformat()},
            "exit": {"source": "REPLAY_MINUTE_OPEN", "observed_at": CLOSED.isoformat()},
        },
    } | patch))


def test_exact_detail_defeats_same_day_pair_and_offsetting_monthly_pnl():
    shadow = [trade("005930"), trade("000660")]
    replay = [trade("005930", quantity=3, buy_price=101, net_pnl=30),
              trade("000660", exit_reason="STOP", net_pnl=46)]
    result = trade_reconciliation(shadow, replay, market="KR", zone=ZONE)
    assert result["status"] == "FAIL"
    assert result["counts"] == {"DETAIL_MISMATCH": 2}
    assert result["mismatch_counts"]["quantity"] == result["mismatch_counts"]["buy_price"] == 1
    assert result["mismatch_counts"]["exit_reason"] == 1
    assert result["monthly_pnl_difference"]["2026-11"] == {"net": 0, "gross": 16}


def test_detail_distinguishes_exact_empty_ambiguous_and_missing():
    full = keyed_trade()
    assert trade_reconciliation([full], [full], market="KR", zone=ZONE)["status"] == "PASS"
    assert trade_reconciliation([], [], market="KR", zone=ZONE)["status"] == "UNKNOWN"
    ambiguous = trade_reconciliation([full, full], [full], market="KR", zone=ZONE)
    assert ambiguous["counts"] == {"AMBIGUOUS": 3}
    missing = trade_reconciliation([full], [keyed_trade(tax=None)], market="KR", zone=ZONE)
    assert missing["counts"] == {"DETAIL_NOT_AVAILABLE": 1}


@pytest.mark.parametrize("with_receipt", [False, True])
def test_legacy_order_intent_only_pairs_rows(with_receipt):
    evidence = keyed_trade().data["fill_price_evidence"] if with_receipt else None
    row = trade("005930", fill_price_evidence=evidence)
    result = trade_reconciliation([row], [row], market="KR", zone=ZONE)
    assert result["status"] == "UNKNOWN"
    detail, = result["rows"]
    assert detail["match_method"] == "INTENT_ID"
    assert detail["status"] == "DETAIL_NOT_AVAILABLE"
    assert detail["missing_fields"] == ("reconcile_key" if with_receipt else "reconcile_key,fill_price_evidence")


@pytest.mark.parametrize("source, offset, on_shadow, status", [
    ("REPLAY_MINUTE_OPEN", timedelta(days=-1), False, "UNKNOWN"),
    ("REPLAY_MINUTE_OPEN", timedelta(minutes=-1), False, "UNKNOWN"),
    ("REPLAY_MINUTE_OPEN", timedelta(minutes=1), False, "UNKNOWN"),
    ("KIS_MINUTE_CLOSE", timedelta(minutes=2), True, "PASS"),
    ("KIS_MINUTE_CLOSE", timedelta(minutes=2, seconds=1), True, "UNKNOWN"),
    ("KIS_MINUTE_CLOSE", timedelta(minutes=-3), True, "UNKNOWN"),
    ("KIS_MINUTE_CLOSE", timedelta(seconds=1), False, "UNKNOWN"),
    ("INJECTED_QUOTE", timedelta(seconds=1), True, "UNKNOWN"),
    ("REPLAY_DAILY_CLOSE_UNVERIFIED_TIME", timedelta(), False, "UNKNOWN"),
])
@pytest.mark.parametrize("leg", ["entry", "exit"])
def test_each_fill_evidence_must_belong_to_its_fill(source, offset, on_shadow, status, leg):
    shadow, replay = keyed_trade(), keyed_trade()
    row = shadow if on_shadow else replay
    stamp = row.opened if leg == "entry" else row.closed
    row.data["fill_price_evidence"][leg] = {"source": source, "observed_at": (stamp + offset).isoformat()}
    result = trade_reconciliation([shadow], [replay], market="KR", zone=ZONE)
    assert result["status"] == status
    if status == "UNKNOWN":
        assert result["rows"][0]["missing_fields"] == "fill_price_evidence"


def test_kis_receipt_window_cannot_cross_exchange_local_date():
    zone = ZoneInfo("America/New_York")
    opened = datetime(2026, 11, 16, 4, 59, tzinfo=timezone.utc)
    closed = opened + timedelta(days=1)
    good = keyed_trade(ticker="AAPL").data
    good["fill_price_evidence"] = {
        "entry": {"source": "REPLAY_MINUTE_OPEN", "observed_at": opened.isoformat()},
        "exit": {"source": "REPLAY_MINUTE_OPEN", "observed_at": closed.isoformat()},
    }
    bad = {**good, "fill_price_evidence": {**good["fill_price_evidence"],
           "entry": {"source": "KIS_MINUTE_CLOSE", "observed_at": (opened + timedelta(minutes=1)).isoformat()}}}
    shadow = Trade("AAPL", opened, closed, good["net_pnl"], bad)
    replay = Trade("AAPL", opened, closed, good["net_pnl"], good)
    result = trade_reconciliation([shadow], [replay], market="US", zone=zone)
    assert result["status"] == "UNKNOWN"
    assert result["rows"][0]["missing_fields"] == "fill_price_evidence"


@pytest.mark.parametrize("shadow_hash, status, reason", [
    (None, "UNKNOWN", "SHADOW_POLICY_UNVERIFIED"),
    ("b" * 64, "FAIL", "REPLAY_POLICY_MISMATCH"),
    ("a" * 64, "PASS", ""),
])
def test_measurement_needs_historical_policy_identity(monkeypatch, shadow_hash, status, reason):
    summary = {**minute_evidence(), "experiment_manifest": {"code_revision": "c" * 40, "policy_sha256": "a" * 64}}
    replay = Replay(Artifact(Path("replay.json"), "PASS"), "PASS", "", DAY, DAY, summary)
    monkeypatch.setattr("tradingagents.execution.autotrading_readiness._reconcile",
                        lambda *_: {"status": "PASS", "reasons": [], "detail": {"status": "PASS"}})
    gate = _measurement_gate([replay], Ledger(Path("shadow.sqlite"), "PASS", ""), [],
                             CLOSED, ZONE, None, shadow_hash, 20)
    assert gate["status"] == status
    assert gate["actual"]["replays"][0]["provenance"]["reason"] == reason


def test_benchmark_endpoints_are_sufficient_only_for_return():
    days = [date(2026, 11, day) for day in (16, 17, 18)]
    coverage = {"requested_sessions": 3, "priced_sessions": 2, "first_priced": str(days[0]),
                "last_priced": str(days[-1]), "missing_endpoint": None}
    replay = Replay(Artifact(Path("replay.json"), "PASS"), "PASS", "", days[0], days[-1], {},
                    {"ticker": "069500", "coverage": coverage, "total_return_pct": 2, "max_drawdown_pct": 0})
    value, mdd, _ = _benchmark([replay], days, "KR")
    assert value == 2
    assert mdd is None




def test_minute_population_retains_uncalled_candidate_and_requires_next_regular_open():
    day = date(2026, 11, 19)
    sessions = research_sessions("KR", day, day)
    _, opened, closed = sessions[0]
    assert opened.astimezone(ZONE).hour == 10
    checked = opened + timedelta(minutes=5)
    fill = checked + timedelta(minutes=1)
    complete = MinuteBar(checked - timedelta(minutes=1), 100, 105, 99, 104, 1, "fixture", closed)
    next_bar = MinuteBar(fill, 108, 110, 107, 109, 1, "fixture", closed)

    def loader(market, ticker, day):
        return (complete, next_bar) if ticker == "A" else (complete,) if ticker == "B" else ()

    checks = [{"ticker": ticker, "session_date": str(day), "side": "BUY",
               "checked_at": checked.isoformat(), "filled_at": fill.isoformat()} for ticker in ("A", "B")]
    result = audit_minute_population(
        market="KR", sessions=sessions, populations={"called": {day: ["A"]}, "candidates": {day: ["A", "B", "C"]}},
        minute_loader=loader, checks=checks,
    )
    assert result["populations"]["candidates"]["expected_checks"] == 3 * result["populations"]["called"]["expected_checks"]
    assert result["populations"]["candidates"]["daily_fallback_ticker_sessions"] == 1
    assert result["fills"][0]["executable_open"] == 108
    assert result["fills"][1]["observed_price"] == 104
    assert result["fills"][1]["status"] == "UNKNOWN"


def test_shared_trade_intent_detects_an_entry_session_shift():
    one = trade("005930")
    two = Trade(one.ticker, OPENED + timedelta(days=1), CLOSED, one.pnl, one.data)
    result = trade_reconciliation([one], [two], market="KR", zone=ZONE)
    assert result["status"] == "FAIL"
    assert result["rows"][0]["match_method"] == "INTENT_ID"
    assert result["rows"][0]["mismatches"] == "opened_at"


def test_shared_trade_intent_cannot_match_across_conflicting_tickers():
    one, two, three = [trade(ticker, intent_id="shared") for ticker in ("005930", "000660", "035420")]
    unique = trade_reconciliation([one], [three], market="KR", zone=ZONE)
    assert unique["counts"] == {"DETAIL_MISMATCH": 1}
    repeated = trade_reconciliation([one, two], [one, three], market="KR", zone=ZONE)
    assert repeated["counts"] == {"AMBIGUOUS": 4}
    assert repeated["status"] == "UNKNOWN"


@pytest.mark.parametrize("patch, expected", [
    ({"net_pnl": 39}, "DETAIL_INCONSISTENT"),
    ({"net_pnl": 38.0000005}, "MATCH"),
    ({"net_pnl": 39, "tax": None}, "DETAIL_NOT_AVAILABLE"),
    ({"net_pnl": 39, "fee_and_tax": None}, "DETAIL_INCONSISTENT"),
])
def test_identical_trade_detail_must_be_internally_consistent(patch, expected):
    row = keyed_trade(**patch)
    result = trade_reconciliation([row], [row], market="KR", zone=ZONE)
    assert result["counts"] == {expected: 1}
    assert result["status"] == ("PASS" if expected == "MATCH" else "UNKNOWN")


@pytest.mark.parametrize("fee, status", [(1.0001, "PASS"), (1.0002, "UNKNOWN"), (100, "UNKNOWN")])
def test_fee_and_tax_sum_tolerance_is_independent_of_quantity(fee, status):
    row = keyed_trade(quantity=100, fee=fee, tax=1, fee_and_tax=2, net_pnl=998)
    result = trade_reconciliation([row], [row], market="KR", zone=ZONE)
    assert result["status"] == status
    assert result["counts"] == ({"MATCH": 1} if status == "PASS" else {"DETAIL_INCONSISTENT": 1})
