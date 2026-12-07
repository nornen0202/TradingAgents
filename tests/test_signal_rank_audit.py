from datetime import date, timedelta
import json

import numpy as np
import pandas as pd
import pytest

from tradingagents.eval.decision_scores import exchange_sessions
from tradingagents.eval.signal_alpha_audit import _Bootstrap, run_signal_alpha_audit
from tradingagents.eval.signal_rank_audit import (
    SCOPES, _rank_run, _summarize, run_signal_rank_audit,
)
from tests.test_signal_alpha_audit import CUTOFF, DAYS, _rows, _run


def _rank_rows(scores, returns, sectors=None):
    return [
        {"ticker": f"T{i}", "conviction_score": score, "sector": sector,
         "decision_date": DAYS[0], "entry_session": DAYS[1],
         "returns": {"5": {"status": "PRICE_MISSING" if value is None else "SCORED",
                          "raw_return": value, "residual_return": None}}}
        for i, (score, value, sector) in enumerate(zip(scores, returns, sectors or ["tech"] * len(scores)))
    ]


def _test_pools(rows):
    return {sector: {row["ticker"]: row for row in rows if row["sector"] == sector}
            for sector in {row["sector"] for row in rows}}


@pytest.mark.parametrize(("returns", "ic"), [([1, 2, 3, 4], 1), ([2, 4, 1, 3], 0), ([4, 3, 2, 1], -1)])
def test_spearman_positive_zero_and_inverse(returns, ic):
    rows = _rank_rows([0, 10, 20, 100], returns)
    result = _rank_run(rows, "5", {}, "run")
    assert result["spearman_ic"] == {"n": 4, "value": pytest.approx(ic), "status": "INSUFFICIENT"}
    assert result["top_minus_bottom"]["value"] == returns[-1] - returns[0]


def test_tied_edges_are_included_and_overlapping_edges_are_undefined():
    rows = _rank_rows([10, 10, 30, 40, 40], [.01, .03, .04, .06, .08])
    result = _rank_run(rows, "5", {}, "run")
    assert (result["n_top"], result["n_bottom"]) == (2, 2)
    assert result["top_minus_bottom"]["value"] == pytest.approx(.05)
    assert result["spearman_ic"]["value"] == pytest.approx(np.sqrt(.9))
    tied = _rank_rows([50] * 5, [1, 2, 3, 4, 5])
    result = _rank_run(tied, "5", _test_pools(tied), "run")
    assert result["spearman_ic"]["value"] is None
    assert result["top_minus_bottom"]["value"] is None
    assert len(result["pick_sector_percentiles"]) == 5


def test_missing_5d_price_preserves_score_tails_and_random_draws():
    scores = [0, 25, 50, 75, 100]
    complete = _rank_rows(scores, [0, .02, .05, .20, -.50])
    missing_top = _rank_rows(scores, [0, .02, .05, .20, None])
    result = _rank_run(complete, "5", _test_pools(complete), "run")
    assert result["top_minus_bottom"]["value"] == -.50
    assert result["pick_sector_percentiles"] == {"T4": 0}
    result = _rank_run(missing_top, "5", _test_pools(missing_top), "run")
    assert result["top_minus_bottom"]["value"] is None
    assert result["pick_sector_percentiles"] == {"T4": None}
    assert (result["n_top"], result["n_bottom"]) == (1, 1)

    missing_peer = _rank_rows(scores, [0, .02, None, .20, -.50])
    result = _rank_run(missing_peer, "5", _test_pools(missing_peer), "run")
    assert result["top_minus_bottom"]["value"] == -.50
    assert result["pick_sector_percentiles"] == {"T4": None}  # No filtering or replacement of missing draws.


def test_sector_percentile_per_pick_excludes_self_and_supports_one_conditional_pick():
    a, b = _rank_rows([100, 20], [.12, .02])
    pool = _test_pools([a, b])
    for scope in ("all", "conditional"):
        result = _rank_run([a], "5", pool, "run", scope=scope)
        assert result["top_minus_bottom"]["value"] is None
        assert result["pick_sector_percentiles"] == {"T0": 100}
        assert result["sector_percentile"]["value"] == 100

    result = _rank_run([a, b], "5", pool, "run", scope="buy_overweight")
    assert result["pick_sector_percentiles"] == {"T0": 100, "T1": 0}
    assert result["sector_percentile"]["value"] == 50
    assert _rank_run([a], "5", _test_pools([a]), "run")["sector_percentile"]["value"] is None
    tied = _rank_rows([100, 20], [.12, .12])
    assert _rank_run(tied, "5", _test_pools(tied), "run")["sector_percentile"]["value"] == 50

    rows = _rank_rows([0, 50, 100], [.75, .02, .12])
    result = _rank_run(rows, "5", _test_pools(rows), "run")
    assert result == _rank_run(rows[::-1], "5", _test_pools(rows[::-1]), "run")
    assert 0 < result["sector_percentile"]["value"] < 100


def test_summary_minimum_counts_runs_and_uses_c1_date_blocks():
    rows = _rank_rows([0, 25, 50, 75, 100], [1, 2, 3, 4, 5])
    outcome = _rank_run(rows, "5", {}, "run")
    days = [label for label, _, _ in exchange_sessions("US", date(2024, 9, 3), date(2024, 11, 14))]
    bootstrap = _Bootstrap(days)
    scopes = {scope: {horizon: outcome for horizon in ("5", "20")} for scope in SCOPES}
    runs = [{"date": day, "scopes": scopes} for day in days[:30]]
    below = _summarize(runs[:-1], bootstrap)["all"]["5"]["spearman_ic"]
    enough = _summarize(runs, bootstrap)["all"]["5"]["spearman_ic"]
    assert below["n"] == 29 and below["status"] == "INSUFFICIENT"
    assert enough["n"] == 30 and enough["status"] == "OK"
    assert enough["ci95"] == pytest.approx([1, 1])


def _audit(archive, output, fetch, *, end=DAYS[0], as_of=CUTOFF, snapshot=None):
    return run_signal_rank_audit(archive, "US", DAYS[0], end, as_of, output,
                                 fetch=fetch, price_snapshot=snapshot)


def _never_fetch(*args):
    raise AssertionError("unexpected price fetch")


def _with_sectors(archive, run_id, classifications):
    manifest = archive / "runs" / "2024" / run_id / "run.json"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["active_universe"] = {"market": "US", "asof": f"{DAYS[0]}T12:00:00Z",
                                  "candidates": [{"ticker": ticker, "sector": sector}
                                                 for ticker, sector in classifications.items()]}
    manifest.write_text(json.dumps(payload), encoding="utf-8")


def _price_feed(**closes):
    def fetch(ticker, start, end):
        return pd.DataFrame({"Open": 100.0, "Close": closes.get(ticker, 100.0)}, index=pd.bdate_range(start, end))
    return fetch


def _scored_run(archive, label, tickers, finished, published, sectors):
    rows = _rows(DAYS[0], tickers=tickers)
    for i, row in enumerate(rows):
        row["finished_at"] = f"{DAYS[0]}T{finished}Z"
        row["decision"].update(conviction_score=100 - i * 10)
    run_id = _run(archive, DAYS[0], label, rows, completed=f"{DAYS[0]}T{published}Z")
    _with_sectors(archive, run_id, sectors)
    return run_id


def test_later_conflicting_run_cannot_change_earlier_sector_pool(tmp_path):
    archive = tmp_path / "archive"
    early = _scored_run(archive, "early", ("AAA", "BBB"), "14:05:00", "14:10:00", {"AAA": "tech", "BBB": "tech"})
    fetch = _price_feed(AAA=112, BBB=102, CCC=130)
    baseline = _audit(archive, tmp_path / "baseline", fetch)
    assert baseline["runs"][0]["scopes"]["all"]["5"]["pick_sector_percentiles"] == {"AAA": 100}

    later = _scored_run(archive, "later", ("AAA", "CCC"), "14:20:00", "14:25:00", {"AAA": "energy", "CCC": "tech"})
    report = _audit(archive, tmp_path / "combined", fetch)
    by_run = {run["run_id"]: run for run in report["runs"]}
    assert by_run[early] == baseline["runs"][0]
    assert by_run[later]["scopes"]["all"]["5"]["pick_sector_percentiles"] == {"AAA": None}
    assert by_run[later]["scopes"]["buy_overweight"]["5"]["pick_sector_percentiles"] == {"AAA": None, "CCC": 100}
    assert report["records"][0]["sector"] == "tech"


def test_sector_pool_excludes_other_dates_entry_sessions_and_unscored_names(tmp_path):
    archive = tmp_path / "archive"
    yesterday = "2024-11-13"
    previous = _rows(yesterday, tickers=("OLD",))
    previous[0]["decision"]["conviction_score"] = 50
    previous[0].update(sector="tech", sector_as_of=f"{yesterday}T13:00:00Z")
    _run(archive, yesterday, "yesterday", previous)  # Same entry session as the earlier pre-open run.
    earlier = _scored_run(archive, "earlier", ("EARLY",), "14:00:00", "14:05:00", {"EARLY": "tech"})
    rows = _rows(DAYS[0], tickers=("AAA", "BBB"))
    rows[0]["decision"]["conviction_score"] = 100
    target = _run(archive, DAYS[0], "target", rows)
    _with_sectors(archive, target, {"AAA": "tech", "BBB": "tech"})
    report = run_signal_rank_audit(archive, "US", yesterday, DAYS[0], CUTOFF, tmp_path / "scope",
                                   fetch=_price_feed(AAA=112, BBB=130, EARLY=130, OLD=130))
    runs = {run["run_id"]: run for run in report["runs"]}
    assert runs[earlier]["entry_session"] == DAYS[0]
    assert runs[target]["entry_session"] == DAYS[1]
    assert runs[earlier]["scopes"]["all"]["5"]["pick_sector_percentiles"] == {"EARLY": None}
    assert runs[target]["scopes"]["all"]["5"]["pick_sector_percentiles"] == {"AAA": None}


def test_run_straddling_open_uses_last_judgment_and_c1_keeps_per_row_entry(tmp_path):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0], tickers=("AAA", "BBB"))
    for row, finish, score in zip(rows, ("14:25:00", "14:35:00"), (100, 20)):
        row["finished_at"] = f"{DAYS[0]}T{finish}Z"
        row["decision"]["conviction_score"] = score
    _run(archive, DAYS[0], "straddles_open", rows)

    def fetch(ticker, start, end):
        frame = _price_feed(AAA=220, BBB=100)(ticker, start, end)
        if ticker == "AAA":
            frame.loc[DAYS[1], "Open"] = 200.0
        return frame

    ranked = _audit(archive, tmp_path / "rank", fetch)
    assert ranked["runs"][0]["decision_at"] == f"{DAYS[0]}T14:35:00+00:00"
    assert [row["entry_session"] for row in ranked["records"]] == [DAYS[1], DAYS[1]]
    assert ranked["runs"][0]["scopes"]["all"]["5"]["top_minus_bottom"]["value"] == pytest.approx(.10)
    c1 = run_signal_alpha_audit(archive, "US", DAYS[0], DAYS[0], CUTOFF, tmp_path / "alpha", fetch=fetch)
    assert [row["entry_session"] for row in c1["records"]] == [DAYS[0], DAYS[1]]
    assert c1["records"][0]["returns"]["5"]["raw_return"] == pytest.approx(1.20)
    assert "conviction_score" not in c1["records"][0]


@pytest.mark.parametrize(("observed", "expected"), [
    (None, "tech"), ("invalid", "tech"), (f"{DAYS[0]}T14:00:00", "tech"),
    (f"{DAYS[0]}T15:01:00Z", "tech"), (f"{DAYS[0]}T14:00:00Z", None),
])
def test_unverified_row_sector_cannot_override_verified_or_hide_conflicts(tmp_path, observed, expected):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0], tickers=("AAA", "BBB"))
    rows[0].update(sector="energy", sector_as_of=observed)
    rows[0]["decision"]["conviction_score"] = 100
    rows[1]["decision"]["conviction_score"] = 10
    run_id = _run(archive, DAYS[0], "sector_sources", rows)
    _with_sectors(archive, run_id, {"AAA": "tech", "BBB": "tech"})
    report = _audit(archive, tmp_path / "sectors", _price_feed(AAA=112, BBB=102))
    assert report["records"][0]["sector"] == expected
    value = 100 if expected else None
    assert report["runs"][0]["scopes"]["all"]["5"]["pick_sector_percentiles"] == {"AAA": value}


def test_run_cohorts_weekly_and_conditional_tables(tmp_path):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0])
    for i, row in enumerate(rows):
        row["decision"].update(conviction_score=i * 25, rating="BUY" if i < 2 else "HOLD",
                               conditional_entry_action="ADD" if i == 2 else "STARTER" if i == 3 else "NONE")
    first = _run(archive, DAYS[0], "original", rows)
    _run(archive, DAYS[0], "retry", rows, retry=True)
    _run(archive, DAYS[0], "incomplete", rows, declared_count=6, completed="2025-01-02T00:00:00Z")

    # Distinct judgments on the same date, with one earlier opening and reversed relative scores.
    earlier = [{**row, "finished_at": f"{DAYS[0]}T14:00:00Z", "sector": "Tech", "sector_as_of": f"{DAYS[0]}T13:00:00Z",
                "decision": {**row["decision"], "conviction_score": 100 - row["decision"]["conviction_score"]}}
               for row in rows]
    earlier[-1]["decision"].pop("conviction_score")  # The legacy score field remains populated.
    second = _run(archive, DAYS[0], "separate", earlier)
    _with_sectors(archive, first, {row["ticker"]: "Tech" for row in rows})

    closes = {row["ticker"]: 100 + i for i, row in enumerate(rows)} | {"SPY": 100}

    def fetch(ticker, start, end):
        return pd.DataFrame({"Open": 100.0, "Close": closes[ticker]}, index=pd.bdate_range(start, end))

    output = tmp_path / "rank"
    report = _audit(archive, output, fetch)
    assert report == _audit(archive, tmp_path / "replay", _never_fetch, snapshot=output / "price-inputs.json")
    assert report == json.loads((output / "signal_rank.json").read_text(encoding="utf-8"))
    by_run = {run["run_id"]: run for run in report["runs"]}
    assert by_run.keys() == {first, second}
    for horizon in ("5", "20"):
        assert by_run[first]["scopes"]["all"][horizon]["spearman_ic"]["value"] == pytest.approx(1)
        assert by_run[second]["scopes"]["all"][horizon]["spearman_ic"] == {
            "value": pytest.approx(-1), "n": 4, "status": "INSUFFICIENT"}
        assert by_run[first]["scopes"]["conditional"][horizon]["spearman_ic"]["n"] == 2
        assert by_run[first]["scopes"]["conditional"][horizon]["sector_percentile"]["value"] is not None
        weekly = report["by_week"]["2024-11-11"]["all"][horizon]["spearman_ic"]
        assert weekly["n"] == 2 and weekly["mean"] == pytest.approx(0) and weekly["status"] == "INSUFFICIENT"
    assert report["coverage"]["unscored_judgments"] == 1
    assert all(row["sector"] == "tech" for row in report["records"])
    markdown = (output / "signal_rank.ko.md").read_text(encoding="utf-8")
    assert all(f"## {title}" in markdown for title in SCOPES.values())
    assert "INSUFFICIENT (2)" in markdown


def test_point_in_time_beta_and_future_prices(tmp_path):
    archive = tmp_path / "archive"
    rows = _rows(DAYS[0], tickers=("AAA", "BBB"))
    for score, row in enumerate(rows):
        row["decision"]["conviction_score"] = score
    _run(archive, DAYS[0], "original", rows)
    cutoff = "2024-11-26T00:00:00Z"  # Five sessions mature, twenty do not.

    def fetch(ticker, start, end):
        sessions = exchange_sessions("US", date.fromisoformat(start), date.fromisoformat(end))
        dates = pd.to_datetime([label for label, _, _ in sessions])
        daily = np.where(np.arange(len(dates)) % 2 == 0, .01, -.02)
        close = np.cumprod(1 + (1 if ticker == "SPY" else 2) * daily) * 100
        # A large entry-day change is after the beta cutoff, but still enters the holding return.
        close[dates >= pd.Timestamp(DAYS[1])] *= 1.5 if ticker == "SPY" else 3
        return pd.DataFrame({"Open": 100.0, "Close": close}, index=dates)

    def future_fetch(ticker, start, end):
        frame = fetch(ticker, start, end)
        assert end < cutoff[:10]
        frame.loc[pd.Timestamp(cutoff[:10]) + timedelta(days=1)] = [30, 9000]
        return frame

    baseline = _audit(archive, tmp_path / "base", fetch, as_of=cutoff)
    future = _audit(archive, tmp_path / "future", future_fetch, as_of=cutoff)
    assert baseline == future
    row = baseline["records"][0]
    assert row["market_beta"] == pytest.approx(2)
    five = row["returns"]["5"]
    assert five["residual_return"] == pytest.approx(five["raw_return"] - 2 * five["benchmark_return"])
    assert row["returns"]["20"]["status"] == "PENDING"
    assert row["returns"]["20"]["residual_return"] is None


def test_empty_run_missing_and_duplicate_price_dates(tmp_path):
    archive = tmp_path / "archive"
    (archive / "runs").mkdir(parents=True)
    empty = _audit(archive, tmp_path / "empty", _never_fetch)
    assert empty["runs"] == [] and empty["by_week"] == {}
    assert empty["summary"]["all"]["5"]["spearman_ic"]["status"] == "INSUFFICIENT"

    legacy_archive = tmp_path / "legacy-archive"
    _run(legacy_archive, DAYS[0], "legacy", _rows(DAYS[0], tickers=("AAA",)))
    legacy_report = _audit(legacy_archive, tmp_path / "legacy", _never_fetch)
    assert legacy_report["coverage"]["unscored_judgments"] == 1
    assert legacy_report["summary"]["all"]["5"]["spearman_ic"]["n"] == 0

    rows = _rows(DAYS[0], tickers=("AAA", "BBB", "CCC"))
    rows[0]["decision"]["conviction_score"] = 0
    rows[1]["decision"]["conviction_score"] = 100
    rows[2]["decision"]["conviction_score"] = True
    _run(archive, DAYS[0], "original", rows)

    def fetch(ticker, start, end):
        frame = pd.DataFrame({"Open": 100.0, "Close": 110.0}, index=pd.bdate_range(start, end))
        if ticker == "AAA":
            return pd.concat([frame, frame.loc[[DAYS[1]]]])
        if ticker == "BBB":
            return frame.iloc[:0]
        return frame

    report = _audit(archive, tmp_path / "missing", fetch)
    assert report["coverage"]["unscored_judgments"] == 1
    assert report["runs"][0]["scopes"]["all"]["5"]["spearman_ic"]["n"] == 0
    assert [row["returns"]["5"]["status"] for row in report["records"]] == ["PRICE_MISSING"] * 3
