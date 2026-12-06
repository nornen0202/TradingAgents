import csv
from datetime import date, timedelta
import json

import pandas as pd
import pytest

from tradingagents.eval.decision_scores import exchange_sessions
from tradingagents.eval.signal_alpha_audit import (
    BOOTSTRAP_REPLICATES,
    GATE_METRIC,
    _Bootstrap,
    _gate,
    run_signal_alpha_audit,
)

TICKERS = ("AAA", "BBB", "CCC", "DDD", "EEE")
CLOSES = dict(zip(TICKERS, (110, 108, 100, 98, 94))) | {"SPY": 102}
DAYS = ("2024-11-14", "2024-11-15", "2024-11-18")
CUTOFF = "2025-01-01T00:00:00Z"


def _rows(day, *, first_rating="BUY", tickers=TICKERS):
    return [
        {"ticker": ticker, "status": "success", "trade_date": day, "analysis_date": day,
         "started_at": f"{day}T13:00:00Z", "finished_at": f"{day}T15:00:00Z",
         "decision": {"rating": rating, "score": 5 - index, "entry_action": "WAIT",
                      "conditional_entry_action": "STARTER" if index == 0 else "NONE"}}
        for index, (ticker, rating) in enumerate(zip(tickers, (first_rating, "OVERWEIGHT", "HOLD", "SELL", "REVIEW")))
    ]


def _run(archive, day, label, rows, *, market="US", mode="full", retry=False, completed=None, declared_count=None,
         overlay_source_run_id=None):
    run_id = f"{day.replace('-', '')}T130000_{label}"
    folder = archive / "runs" / day[:4] / run_id
    folder.mkdir(parents=True)
    manifest = {"run_id": run_id, "settings": {"market": market, "run_mode": mode}, "status": "success",
                "started_at": f"{day}T13:00:00Z", "finished_at": completed or f"{day}T16:00:00Z",
                "tickers": rows, "batch_metrics": {"market_regime": "constructive"}}
    if retry:
        manifest["research_recovery"] = {"source_run_id": "original"}
    if declared_count is not None:
        manifest["summary"] = {"total_tickers": declared_count}
    if overlay_source_run_id is not None:
        manifest["overlay_source_run_id"] = overlay_source_run_id
    (folder / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run_id


def _prices(symbol, first, last):
    return pd.DataFrame({"Open": 100.0, "Close": CLOSES[symbol]}, index=pd.bdate_range(first, last))


@pytest.fixture
def archive(tmp_path):
    home = tmp_path / "archive"
    for day in DAYS:
        rows = _rows(day, first_rating="HOLD" if day == DAYS[-1] else "BUY")
        # Same run crosses the opening bell. A peer's entry stays after its own clock.
        rows[-1]["finished_at"] = f"{day}T14:00:00Z"
        _run(home, day, "original", rows)
    originals = _rows(DAYS[0])
    _run(home, DAYS[0], "separate", originals[:1], retry=True)  # Unmarked copy, same UTC key and digest.
    _run(home, DAYS[0], "recovered", [{**originals[0], "research_reuse": {"source_run_id": "original"}}], retry=True)
    _run(home, DAYS[0], "overlay", originals, mode="overlay_only")
    _run(home, DAYS[0], "unknown", originals, mode="unrecorded")
    return home


def _audit(archive, output, *, fetch=_prices, cutoff=CUTOFF, snapshot=None):
    return run_signal_alpha_audit(archive, "US", DAYS[0], DAYS[-1], cutoff, output,
                                  fetch=fetch, price_snapshot=snapshot)


def test_original_run_cohorts_and_costed_returns_replay(archive, tmp_path):
    result = _audit(archive, tmp_path / "report")
    assert len(result["records"]) == 15
    assert sorted(map(len, result["cohorts"].values())) == [1, 5, 5, 5]
    assert result["archive_inventory"]["동일 원판단 중복"] == 1
    assert result["archive_inventory"]["재시도에서 복사·재발행된 행"] == 1
    assert result["archive_inventory"]["오버레이 실행"] == 1
    assert result["archive_inventory"]["원분석 출처 미확인 행"] == 5
    row = result["records"][0]
    assert row["dedup_key"] == ["US", "AAA", "2024-11-14T15:00:00+00:00"]
    assert row["entry_session"] == "2024-11-15"
    assert row["action"] == "STARTER_IF_TRIGGERED"
    assert row["market_regime"] == "constructive"
    assert next(item for item in result["records"] if item["ticker"] == "EEE")["entry_session"] == "2024-11-14"
    assert next(item for item in result["records"] if item["ticker"] == "EEE")["market_regime"] == "UNKNOWN"
    assert {days: row["returns"][days]["exit_session"] for days in ("1", "5")} == {
        "1": "2024-11-15", "5": "2024-11-21"}
    one = row["returns"]["1"]
    assert one["raw_return"] == pytest.approx(.10)
    assert one["market_excess"] == pytest.approx(.08)
    assert one["candidate_return"] == pytest.approx(.02)
    assert one["candidate_excess"] == pytest.approx(.08)
    assert one[GATE_METRIC] == pytest.approx(1.10 * .999 / 1.001 - 1.02)
    one_summary = result["summary"]["1"]
    assert one_summary["spearman_ic"]["mean"] == pytest.approx(1.0)
    assert one_summary["top_minus_bottom"]["mean"] == pytest.approx(.16)
    assert one_summary["selected_minus_rest"]["candidate_excess"]["n_control"] == 10
    assert one_summary["by_rating"]["BUY"]["candidate_excess"]["status"] == "INSUFFICIENT"
    assert one_summary["by_rating"]["NO_TRADE"]["candidate_excess"]["n"] == 0
    assert result["churn"]["flips"] == 1
    assert result["churn"]["n"] == 10
    assert result["gate"]["verdict"] == "INCONCLUSIVE"
    assert result["by_month"]["2024-11"]["1"]["outcomes"] == {"SCORED": 15}
    assert result["by_market_regime"]["constructive"]["1"]["outcomes"] == {"SCORED": 12}

    def fail_if_fetched(*_):
        pytest.fail("Snapshot replay must not fetch any prices")

    report = tmp_path / "report"
    snapshot = report / "price-inputs.json"
    assert _audit(archive, tmp_path / "replay", snapshot=snapshot, fetch=fail_if_fetched) == result
    assert "INSUFFICIENT" in (report / "signal_alpha.ko.md").read_text(encoding="utf-8")
    assert set(result["code_revision"]) == {"head", "dirty"}
    assert len(result["input_hashes"]["archive_manifests_sha256"]) == 64
    assert json.loads(snapshot.read_bytes())["panels_sha256"] == result["input_hashes"]["price_panels_sha256"]
    tampered = json.loads(snapshot.read_bytes())
    tampered["panels"]["AAA"]["bars"][0][1] = 123
    snapshot.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="hash differs"):
        _audit(archive, tmp_path / "tampered", snapshot=snapshot, fetch=fail_if_fetched)


def test_future_provider_bars_do_not_change_output(archive, tmp_path):
    cutoff = "2024-11-20T18:00:00Z"
    clean = _audit(archive, tmp_path / "clean", cutoff=cutoff)

    def padded(symbol, first, last):
        assert last == "2024-11-19"
        extra = pd.DataFrame({"Open": [1, 2, 3], "Close": [99, 98, 97]},
                             index=["2024-11-20", "2024-12-31", "invalid date"])
        return pd.concat([_prices(symbol, first, last), extra])

    assert _audit(archive, tmp_path / "padded", cutoff=cutoff, fetch=padded) == clean
    assert clean["summary"]["5"]["outcomes"] == {"PENDING": 15}
    assert clean["summary"]["20"]["outcomes"] == {"PENDING": 15}


def test_empty_missing_duplicate_prices_and_incomplete_judgment(archive, tmp_path):
    late = _rows("2024-11-19")
    _run(archive, "2024-11-19", "after_cutoff", late, completed="2024-11-19T21:00:00Z")
    invalid = _rows(DAYS[0])
    invalid[0].pop("finished_at")
    invalid[1]["finished_at"] = "invalid date"
    invalid[2]["ticker"] = None
    _run(archive, DAYS[0], "missing_fields", invalid[:3])

    def fetch(symbol, first, last):
        bars = _prices(symbol, first, last)
        if symbol == "AAA":
            return pd.DataFrame()
        if symbol == "BBB":
            return pd.concat([bars, bars])
        if symbol == "CCC":
            bars["Open"] = float("nan")
        if symbol == "SPY":
            raise RuntimeError("price provider unavailable")
        return bars

    result = run_signal_alpha_audit(archive, "US", DAYS[0], "2024-11-19", "2024-11-19T19:00:00Z",
                                    tmp_path / "missing", fetch=fetch)
    assert len(result["records"]) == 15
    assert result["archive_inventory"]["원판단 완료 시각 결측"] == 2
    assert result["archive_inventory"]["티커 결측·형식 오류"] == 1
    assert result["archive_inventory"]["완료 시각·원장 미확인 실행"] == 1
    assert result["summary"]["1"]["outcomes"] == {"PRICE_MISSING": 6, "PENDING": 4, "SCORED": 5}
    assert result["summary"]["1"]["selected"][GATE_METRIC]["n"] == 0
    assert all(row["returns"]["1"]["candidate_return"] is None for row in result["records"])
    assert all(row["returns"]["1"].get("market_excess") is None for row in result["records"])

    empty = run_signal_alpha_audit(archive, "US", "2024-10-01", "2024-10-02", CUTOFF, tmp_path / "empty",
                                   fetch=lambda *_: pytest.fail("No symbol should be requested"))
    assert empty["records"] == []
    assert empty["gate"]["verdict"] == "INCONCLUSIVE"
    with pytest.raises(ValueError, match="outside the read-only archive"):
        _audit(archive, archive / "must-not-write")


def test_kr_regular_sessions_and_sell_tax(tmp_path):
    archive = tmp_path / "archive"
    tickers = ("005930.KS", "247540.KQ")
    _run(archive, DAYS[0], "kr", _rows(DAYS[0], tickers=tickers), market="KR")

    def fetch(symbol, first, last):
        assert symbol in {*tickers, "069500.KS"}
        close = 110 if symbol == tickers[0] else 100
        return pd.DataFrame({"Open": 100.0, "Close": close}, index=pd.bdate_range(first, last))

    data = run_signal_alpha_audit(archive, "KR", DAYS[0], DAYS[1], CUTOFF, tmp_path / "kr", fetch=fetch)
    row = data["records"][0]
    assert row["entry_session"] == DAYS[1]
    assert data["parameters"]["sell_cost_bps"] == 30
    assert row["returns"]["1"]["net_return"] == pytest.approx(1.10 * .997 / 1.001 - 1)


def test_opening_bell_and_out_of_range_cohort_member(tmp_path):
    archive = tmp_path / "archive"
    first, peer = _rows(DAYS[0])[:2]
    first["finished_at"] = "2024-11-14T14:30:00Z"
    peer["finished_at"] = "2024-11-15T06:00:00Z"
    _run(archive, DAYS[0], "new_retry", [first, peer], retry=True, completed="2024-11-15T06:01:00Z")

    result = run_signal_alpha_audit(archive, "US", DAYS[0], DAYS[0], CUTOFF, tmp_path / "midnight", fetch=_prices)
    assert [row["ticker"] for row in result["records"]] == ["AAA"]
    assert [row["ticker"] for row in result["cohort_only_records"]] == ["BBB"]
    row = result["records"][0]
    assert row["retry_new_judgment"] is True
    assert row["entry_session"] == "2024-11-15"
    assert row["returns"]["1"]["candidate_return"] == pytest.approx(.09)


@pytest.mark.parametrize("defect, reason", [
    ("missing_clock", "COMPLETION_TIME_UNVERIFIED"),
    ("invalid_rating", "JUDGMENT_UNVERIFIED"),
    ("conflict", "CONFLICTING_JUDGMENTS"),
    ("cross_run_conflict", "CONFLICTING_JUDGMENTS"),
])
def test_incomplete_original_cohort_cannot_enter_candidate_metrics(tmp_path, defect, reason):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0])
    if defect == "missing_clock":
        rows[-1].pop("finished_at")
    elif defect == "invalid_rating":
        rows[-1]["decision"]["rating"] = "INVALID"
    else:
        conflict = {**rows[-1], "decision": {"rating": "BUY"}}
        if defect == "cross_run_conflict":
            _run(archive, DAYS[0], "other_full", [conflict])
        else:
            rows.append(conflict)
    source = _run(archive, DAYS[0], "full", rows)

    data = _audit(archive, tmp_path / "incomplete")
    assert len(data["records"]) == 4
    first = data["records"][0]["returns"]["5"]
    assert first["raw_return"] == pytest.approx(.10)
    assert first["market_excess"] == pytest.approx(.08)
    assert first["candidate_status"] == "INCOMPLETE_COHORT_EVIDENCE"
    assert first["candidate_count"] == 5
    assert first["candidate_priced_count"] == 4
    assert first[GATE_METRIC] is None
    assert data["gate"]["by_horizon"]["5"]["n"] == 0
    assert data["gate"]["by_horizon"]["20"]["n"] == 0
    assert data["summary"]["5"]["selected"]["net_market_excess"]["n"] == 2
    diagnostics = data["cohort_diagnostics"][source]
    assert diagnostics["candidate_tickers"] == list(TICKERS)
    assert diagnostics["evidence_gaps"] == [{"reason": reason, "ticker": "EEE", "count": 1}]
    assert diagnostics["by_horizon"]["5"]["candidate_status"] == "INCOMPLETE_COHORT_EVIDENCE"
    if defect == "cross_run_conflict":
        other = next(item for key, item in data["cohort_diagnostics"].items() if key != source)
        assert other["candidate_tickers"] == ["EEE"]
        assert other["candidate_verified_count"] == 0


def test_complete_original_cohort_ignores_proven_copies_and_skips(tmp_path):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0])
    copies = [
        rows[-1],
        {"ticker": "COPY", "research_reuse": {"source_run_id": "prior"}},
        {"ticker": "OVER", "overlay_research_source": {"source_run_id": "prior"}},
        {"ticker": "SKIP", "status": "skipped"},
    ]
    source = _run(archive, DAYS[0], "full", rows + copies, declared_count=len(rows + copies))
    data = _audit(archive, tmp_path / "complete")
    assert len(data["records"]) == 5
    first = data["records"][0]["returns"]["5"]
    assert first["candidate_status"] == "SCORED"
    assert first["candidate_count"] == first["candidate_verified_count"] == first["candidate_priced_count"] == 5
    assert first[GATE_METRIC] == pytest.approx(1.10 * .999 / 1.001 - 1.02)
    assert data["gate"]["by_horizon"]["5"]["n"] == 2
    assert data["cohort_diagnostics"][source]["evidence_gaps"] == []


def test_compatible_copies_keep_all_run_memberships_and_gate(tmp_path):
    days = [slot[0] for slot in exchange_sessions("US", date(2024, 1, 3), date(2024, 3, 6))][:40]

    def prices(symbol, first, last):
        close = {"AAA": 130., "BBB": 110., "CCC": 100., "SPY": 100.}[symbol]
        return pd.DataFrame({"Open": 100., "Close": close}, index=pd.bdate_range(first, last))

    def audit(name, copy_indices=(), copy_label="a_full"):
        archive = tmp_path / name / "archive"
        for day in days:
            rows = _rows(day)[:3]
            for row, rating in zip(rows, ("HOLD", "BUY", "HOLD")):
                row["decision"]["rating"] = rating
            _run(archive, day, "b_full", rows, declared_count=3)
            if copy_indices:
                _run(archive, day, copy_label, [rows[index] for index in copy_indices],
                     declared_count=len(copy_indices))
        return run_signal_alpha_audit(archive, "US", days[0], days[-1], CUTOFF,
                                       tmp_path / name / "report", fetch=prices)

    base = audit("base")
    assert len(base["records"]) == 120
    assert base["gate"]["verdict"] == "FAIL"
    expected_excess = 1.10 * .999 / 1.001 - 1 - (.30 + .10) / 3
    for gate in base["gate"]["by_horizon"].values():
        assert gate["n"] == 40
        assert gate["ci95"] == pytest.approx([expected_excess, expected_excess])

    for label, indices in (("a_full", (0,)), ("z_full", (1,)), ("a_full", (0, 1)),
                           ("a_full", (0, 1, 2)), ("z_full", (0, 1, 2))):
        result = audit(f"{label}-{indices}", indices, label)
        assert result["gate"] == base["gate"]
        assert result["input_hashes"]["price_panels_sha256"] == base["input_hashes"]["price_panels_sha256"]
        assert len(result["records"]) == 120
        assert [row["dedup_key"] for row in result["records"]] == [row["dedup_key"] for row in base["records"]]
        for original, keys in base["cohorts"].items():
            copy = original.replace("b_full", label)
            assert result["cohorts"][original] == keys
            assert result["cohorts"][copy] == [keys[index] for index in indices]
            assert result["cohort_diagnostics"][original]["by_horizon"]["5"]["candidate_return"] == pytest.approx(.40 / 3)
        for row in result["records"]:
            assert row["returns"]["5"]["candidate_count"] == 3
            assert row["returns"]["5"]["candidate_return"] == pytest.approx(.40 / 3)
            assert len(row["candidate_sources"]) == (2 if TICKERS.index(row["ticker"]) in indices else 1)
            assert len(row["candidate_reference_sources"]) == (2 if len(indices) == 3 else 1)


@pytest.mark.parametrize("second_label", ["a_full", "z_full"])
def test_incompatible_partial_overlap_withholds_shared_signal(tmp_path, second_label):
    archive = tmp_path / "archive"
    first, shared, last = _rows(DAYS[0])[:3]
    first["decision"]["rating"] = "HOLD"
    source = _run(archive, DAYS[0], "b_full", [first, shared], declared_count=2)
    other = _run(archive, DAYS[0], second_label, [shared, last], declared_count=2)
    result = _audit(archive, tmp_path / "partial")

    assert len(result["records"]) == 3
    by_ticker = {row["ticker"]: row for row in result["records"]}
    signal = by_ticker["BBB"]
    assert signal["candidate_sources"] == sorted([source, other])
    assert signal["candidate_reference_sources"] == []
    assert result["cohorts"][source] == [by_ticker["AAA"]["dedup_key"], signal["dedup_key"]]
    assert result["cohorts"][other] == [signal["dedup_key"], by_ticker["CCC"]["dedup_key"]]
    assert result["cohort_diagnostics"][source]["by_horizon"]["5"]["candidate_return"] == pytest.approx(.09)
    assert result["cohort_diagnostics"][other]["by_horizon"]["5"]["candidate_return"] == pytest.approx(.04)
    for horizon in ("5", "20"):
        scored = signal["returns"][horizon]
        assert scored["raw_return"] == pytest.approx(.08)
        assert scored["market_excess"] == pytest.approx(.06)
        assert scored["candidate_status"] == "AMBIGUOUS_COHORT_MEMBERSHIP"
        assert scored[GATE_METRIC] is None
        assert result["gate"]["by_horizon"][horizon]["n"] == 0
    assert result["gate"]["verdict"] == "INCONCLUSIVE"


def test_contained_claim_with_missing_evidence_cannot_choose_reference(tmp_path):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0])[:3]
    source = _run(archive, DAYS[0], "b_full", rows, declared_count=3)
    other = _run(archive, DAYS[0], "a_full", [rows[1]], declared_count=2)
    data = _audit(archive, tmp_path / "missing-claim")

    shared = next(row for row in data["records"] if row["ticker"] == "BBB")
    assert shared["returns"]["5"]["candidate_status"] == "AMBIGUOUS_COHORT_MEMBERSHIP"
    assert data["cohort_diagnostics"][source]["by_horizon"]["5"]["candidate_status"] == "SCORED"
    assert data["cohort_diagnostics"][other]["by_horizon"]["5"]["candidate_status"] == "INCOMPLETE_COHORT_EVIDENCE"


def test_unidentified_roster_gaps_are_reported_without_guessing_tickers(tmp_path):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0])
    rows[-1]["ticker"] = None
    source = _run(archive, DAYS[0], "full", rows, declared_count=6)
    output = tmp_path / "unknown"
    data = _audit(archive, output)

    diagnosis = data["cohort_diagnostics"][source]
    assert diagnosis["candidate_tickers"] == list(TICKERS[:-1])
    assert diagnosis["unidentified_evidence_count"] == 2
    assert diagnosis["evidence_gaps"] == [
        {"reason": "TICKER_ROW_COUNT_MISMATCH", "ticker": None, "count": 1},
        {"reason": "TICKER_UNVERIFIED", "ticker": None, "count": 1},
    ]
    assert data["summary"]["20"]["candidate_outcomes"] == {"INCOMPLETE_COHORT_EVIDENCE": 4}
    report = (output / "signal_alpha.ko.md").read_text(encoding="utf-8")
    assert "| TICKER_UNVERIFIED | 1 |" in report
    assert "| 20 | INCOMPLETE_COHORT_EVIDENCE | 1 |" in report


def test_bootstrap_reproducibility_and_fixed_gate():
    start = date(2024, 1, 2)
    labels = [label for label, _, _ in exchange_sessions("US", start, start + timedelta(days=180))]
    points = [(label, .01 + index / 10_000) for index, label in enumerate(labels)]
    bootstrap = _Bootstrap(labels)
    positive = bootstrap.cell(points)
    assert positive == _Bootstrap(labels).cell(points)
    assert positive["status"] == "OK"
    assert positive["bootstrap_valid_replicates"] == BOOTSTRAP_REPLICATES
    assert positive["ci95"][0] > 0
    spread = bootstrap.cell(points, [(day, value - .02) for day, value in points])
    assert spread["ci95"] == pytest.approx([.02, .02])
    assert bootstrap.cell(points[:29])["status"] == "INSUFFICIENT"
    assert bootstrap.cell(points[:10] * 4)["status"] == "LIMITED_DATES"
    negative = bootstrap.cell([(day, -alpha) for day, alpha in points])
    flat = bootstrap.cell([(day, 0.0) for day, _ in points])

    def status(five, twenty):
        return _gate({"5": {"selected": {GATE_METRIC: five}}, "20": {"selected": {GATE_METRIC: twenty}}})["verdict"]

    assert status(positive, flat) == "PASS"
    assert status(positive, negative) == "FAIL"
    assert status(positive, {"ci95": [-.01, 0]}) == "INCONCLUSIVE"



def test_raw_funnel_conserves_rows_with_real_c1_codes_and_offline_snapshot(archive, tmp_path):
    from tradingagents.eval.evidence_manifest import input_receipt, offline_guard, verify_inputs
    from tradingagents.eval.signal_funnel_audit import audit_signal_funnel, write_signal_funnel

    bad = _rows(DAYS[-1])[:1]
    bad[0]["research_reuse"] = None
    bad[0]["decision"]["rating"] = "HOLD"
    _run(archive, DAYS[-1], "null_receipt", bad)
    seed = tmp_path / "seed"
    _audit(archive, seed)
    snapshot = seed / "price-inputs.json"
    receipts = [input_receipt(path) for path in archive.rglob("run.json")] + [input_receipt(snapshot)]
    output = tmp_path / "offline"

    def unavailable_price(*args):
        raise AssertionError("unexpected price request")

    with offline_guard(output, readonly=(archive, seed)) as audit:
        output.mkdir()
        report = _audit(archive, output / "c1", fetch=unavailable_price, snapshot=snapshot)
        funnel = audit_signal_funnel(archive, report)
        write_signal_funnel(output / "funnel", funnel)
        assert not verify_inputs(receipts)

    assert audit.blocked == []
    assert funnel["denominator_conserved"]
    assert funnel["records"] == len(report["records"])
    assert any(row["reason"] == "PROVENANCE_UNVERIFIED" and row["run_id"].endswith("null_receipt")
               for row in funnel["rows"])
    assert sum(funnel["states"].values()) == funnel["raw_count"]
    assert sum(row["count"] for row in funnel["crosswalk"]) == len(report["records"])
    assert json.loads((output / "funnel" / "signal_funnel.json").read_text(encoding="utf-8"))["status"] == "PASS"


@pytest.mark.parametrize("market, target_conserved", [("US", False), ("KR", True)])
def test_raw_funnel_detects_manifest_declared_count_mismatch(archive, tmp_path, market, target_conserved):
    from tradingagents.eval.signal_funnel_audit import audit_signal_funnel

    run_id = _run(archive, DAYS[0], "bad_roster", [], market=market, declared_count=1)
    report = _audit(archive, tmp_path / "report")
    funnel = audit_signal_funnel(archive, report)
    run = next(run for run in funnel["runs"] if run["run_id"] == run_id)
    assert run["status"] == "DECLARED_COUNT_MISMATCH"
    assert funnel["status"] == "UNKNOWN"
    assert funnel["denominator_conserved"] is False
    assert funnel["target_market_denominator_conserved"] is target_conserved
    assert sum(funnel["states"].values()) == funnel["raw_count"]


def test_raw_funnel_overlay_lineage_and_row_market_denominators(archive, tmp_path):
    from tradingagents.eval.evidence_manifest import offline_guard
    from tradingagents.eval.signal_funnel_audit import audit_signal_funnel, write_signal_funnel

    with offline_guard(tmp_path, readonly=(archive,)) as baseline_guard:
        baseline_report = _audit(archive, tmp_path / "baseline")
        baseline_funnel = audit_signal_funnel(archive, baseline_report)

    day = DAYS[0]
    source_day = "2024-11-01"  # An existing source can predate the discovery window.
    source = _run(archive, source_day, "baseline", _rows(source_day)[:1])
    later_source = f"{DAYS[-1].replace('-', '')}T130000_original"

    def overlay(label, *, source_id=None, row=None, row_day=day, market="US"):
        return _run(archive, row_day, label, [row if row is not None else _rows(row_day)[0]], market=market,
                    mode="overlay_only", overlay_source_run_id=source_id)

    present = overlay("manifest_link", source_id=source)
    missing = overlay("missing_link", source_id="20241101T130000_missing")
    future = overlay("future_link", source_id=later_source)
    outside = overlay("outside_date", source_id=source, row_day="2024-11-19")
    other_market = overlay("outside_market", source_id=source, market="KR")
    original_start = _rows(source_day)[0]["started_at"]
    receipt = overlay("row_link", row={**_rows(day)[0], "overlay_research_source": {"source_run_id": source}})
    clock_only = overlay("clock_only", row={**_rows(day)[0], "overlay_research_source": {"analysis_started_at": original_start}})
    after_cutoff_source = _run(archive, source_day, "late_completion", [], completed="2025-01-02T00:00:00Z")
    after_cutoff = overlay("after_cutoff", row={**_rows(day)[0], "overlay_research_source": {
        "analysis_started_at": original_start, "source_run_id": after_cutoff_source,
    }})
    wrong_market_source = _run(archive, source_day, "wrong_market", [], market="KR")
    wrong_market = overlay("wrong_source_market", source_id=wrong_market_source)
    invalid_time = overlay("invalid_clock", row={**_rows(day)[0], "overlay_research_source": {"analysis_started_at": "invalid"}})
    null_receipt = overlay("null_overlay_receipt", source_id=source,
                           row={**_rows(day)[0], "overlay_research_source": None})
    empty_receipt = overlay("empty_overlay_receipt", source_id=source,
                            row={**_rows(day)[0], "overlay_research_source": {}})

    output = tmp_path / "funnel"
    with offline_guard(tmp_path, readonly=(archive,)) as audit:
        report = _audit(archive, tmp_path / "report")
        funnel = audit_signal_funnel(archive, report)
        write_signal_funnel(output, funnel)

    assert baseline_guard.blocked == audit.blocked == []
    rows = {row["run_id"]: row for row in funnel["rows"] if row["origin"] == "overlay_only"}
    for run_id in (present, receipt):
        assert (rows[run_id]["state"], rows[run_id]["reason"]) == ("EXPECTED_EXCLUSION", "OVERLAY_ONLY_RUN")
    for run_id in (missing, future, invalid_time, clock_only, after_cutoff, wrong_market):
        assert (rows[run_id]["state"], rows[run_id]["reason"]) == ("UNVERIFIED", "OVERLAY_SOURCE_UNVERIFIED")
    for run_id in (outside, other_market):
        assert (rows[run_id]["state"], rows[run_id]["reason"]) == ("OUT_OF_SCOPE", "MARKET_OR_DATE_OUT_OF_SCOPE")
    for run_id in (null_receipt, empty_receipt):
        assert (rows[run_id]["state"], rows[run_id]["reason"]) == ("UNVERIFIED", "PROVENANCE_UNVERIFIED")
    assert "ROW_RECEIPT_ABSENT" in rows[present]["diagnostics"]
    assert "ROW_RECEIPT_ABSENT" in rows[missing]["diagnostics"]
    assert "ROW_RECEIPT_ABSENT" not in rows[receipt]["diagnostics"]

    assert report["records"] == baseline_report["records"]
    adopted = [row for row in funnel["rows"] if row["state"] == "ADOPTED"]
    assert adopted == [row for row in baseline_funnel["rows"] if row["state"] == "ADOPTED"]
    assert len(adopted) == len(report["records"]) == 15
    assert funnel["denominator_conserved"] and funnel["target_market_denominator_conserved"]
    assert funnel["states"]["OUT_OF_SCOPE"] == 2
    assert funnel["states_by_row_market"]["KR"] == {"OUT_OF_SCOPE": 1}
    assert funnel["states_by_row_market"]["US"]["OUT_OF_SCOPE"] == 1
    for market in ("KR", "US"):
        raw_count = sum(row["market"] == market for row in funnel["rows"])
        assert sum(funnel["states_by_row_market"][market].values()) == raw_count
    assert funnel["target_market_raw_count"] == funnel["raw_count"] - 1

    payload = json.loads((output / "signal_funnel.json").read_text(encoding="utf-8"))
    assert payload["states_by_row_market"] == funnel["states_by_row_market"]
    with (output / "signal_funnel.csv").open(encoding="utf-8", newline="") as stream:
        csv_rows = {row["stage"]: row for row in csv.DictReader(stream)}
    assert csv_rows["OUT_OF_SCOPE"] == {
        "stage": "OUT_OF_SCOPE", "count": "2", "denominator": str(funnel["raw_count"]),
        "target_market_count": "1", "target_market_denominator": str(funnel["target_market_raw_count"]),
    }
