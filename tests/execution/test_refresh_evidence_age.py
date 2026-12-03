"""R09: the refresh receipt judges evidence age at the consumption instant."""
from datetime import datetime, timedelta
import json

import pytest

from tradingagents.execution import refresh_runtime as refresh
from tradingagents.execution.source_diagnostics import diagnose_source
from tests.execution.test_paper_runtime import source as observation_source
from tests.execution.test_refresh_runtime import AT, enable, open_kr, source as baseline_source

RUN_ID = "20261019T100000_freshness"


def _row(at, ticker):
    return {"ticker": ticker, "last_price": 100, "spread_bps": 5, "market_data_asof": at.isoformat(),
            "snapshot_received_at": at.isoformat(), "market_session": "regular",
            "quality": {"execution_ready": True, "generated_in_current_run": True}}


def _run_with_ages(root, name, finished, ages):
    run = observation_source(root, finished, name=name)
    bundle_path = run / "decision_bundle_v2.json"
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    bundle["generated_at"] = finished.isoformat()
    bundle["strategy_table"] = [_row(finished - timedelta(seconds=age), f"T{i}.KS") for i, age in enumerate(ages)]
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
    return run


def test_diagnostics_report_age_distribution_and_coverage(tmp_path):
    finished = AT + timedelta(seconds=90)
    ages = [10, 20, 30, 40, 200]
    run = _run_with_ages(tmp_path, "age-distribution", finished, ages)
    result = diagnose_source(run, finished, include_proposals=False)
    assert result["market_data_age_seconds"]["newest"] == 10
    assert result["market_data_age_seconds"]["oldest"] == 200
    assert result["market_data_age_seconds"]["p50"] == 30
    assert result["fresh_rows"] == 4
    assert result["fresh_coverage"] == 0.8


@pytest.mark.parametrize("post_processing_seconds, usable", [(60, True), (90, True), (119, True), (120, False), (400, False)])
def test_quote_expires_during_postprocessing(tmp_path, monkeypatch, post_processing_seconds, usable):
    from tradingagents import local_automation
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    baseline_source(archive, AT - timedelta(minutes=20))
    observed = AT  # the quote was fresh when it was taken
    finished = observed + timedelta(seconds=post_processing_seconds)

    def execute(config, **kwargs):
        _run_with_ages(archive, RUN_ID, finished, [post_processing_seconds])
        return {"status": "success", "run_id": RUN_ID}

    result = refresh.refresh_due(archive, state, now=AT, clock=lambda: finished,
                                 session_resolver=open_kr, executor=execute)
    assert result == [{"target": "execution-freshness-kr", "status": "COMPLETED"}]
    receipt = json.loads((state / "execution-refresh/kr.json").read_text())
    assert receipt["market_data_age_at_finish_seconds"] == post_processing_seconds
    assert receipt["evidence_usable_at_finish"] is usable
    history = [json.loads(line) for line in (state / "execution-refresh/kr-history.jsonl").read_text().splitlines()]
    assert history[0]["evidence_usable_at_finish"] is usable


def test_health_treats_exactly_120_seconds_as_stale_like_the_consumers(tmp_path):
    from tests.execution.test_automation_health import (
        NOW, _history, _keys, _open_kr, _policy, _touch)
    from tradingagents.execution.automation_health import evaluate_health

    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    _touch(state / "autotrader.log", NOW)
    rows = [{"finished_at": (NOW - timedelta(minutes=m)).isoformat(), "status": "COMPLETED",
             "elapsed_seconds": 70, "market_data_age_at_finish_seconds": age}
            for m, age in ((20, 120), (10, 120), (1, 120))]
    _history(state, rows)
    assert "EXECUTION_DATA_STALE_ON_ARRIVAL:KR" in _keys(
        evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))
    _history(state, [dict(row, market_data_age_at_finish_seconds=119.9) for row in rows])
    assert "EXECUTION_DATA_STALE_ON_ARRIVAL:KR" not in _keys(
        evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))


def test_quote_cache_age_is_recorded_beside_the_overlay_when_opted_in(tmp_path, monkeypatch):
    from tradingagents import local_automation
    from tradingagents.execution.kis_quote_collector import Quote, QuoteCache
    from decimal import Decimal

    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    archive, state, cache_dir = tmp_path / "archive", tmp_path / "state", tmp_path / "quotes"
    enable(state)
    baseline_source(archive, AT - timedelta(minutes=20))
    finished = AT + timedelta(seconds=150)
    cache = QuoteCache(cache_dir, clock=lambda: finished)
    cache.update(Quote("KR", "005930", Decimal("70000"), finished - timedelta(seconds=3), finished))
    monkeypatch.setenv("TRADINGAGENTS_QUOTE_CACHE_DIR", str(cache_dir))

    def execute(config, **kwargs):
        _run_with_ages(archive, RUN_ID, finished, [150])
        return {"status": "success", "run_id": RUN_ID}

    refresh.refresh_due(archive, state, now=AT, clock=lambda: finished, session_resolver=open_kr, executor=execute)
    receipt = json.loads((state / "execution-refresh/kr.json").read_text())
    assert receipt["evidence_usable_at_finish"] is False  # still judged from the overlay alone
    assert receipt["quote_cache_at_finish"]["status"] == "FRESH"
    assert receipt["quote_cache_at_finish"]["oldest_age_seconds"] == 3.0
