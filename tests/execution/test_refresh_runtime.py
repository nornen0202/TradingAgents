from datetime import datetime, timedelta
import json
from pathlib import Path
import os
import sys

import pytest

from tradingagents.execution import refresh_runtime as refresh
from tests.execution.test_paper_runtime import source as observation_source
from tests.test_scheduled_run_mode import _write_full_overlay_baseline


AT = datetime.fromisoformat("2026-10-19T10:00:00+09:00")


def source(root, at):
    # Existing cadence tests need both an eligible full research baseline and
    # an observation source. The latter alone cannot authorize a new overlay.
    _write_full_overlay_baseline(root, tickers=["005930.KS"], market="KR",
        started_at=AT.isoformat(), run_id="20261019T090000_local-scheduler-kr-full")
    return observation_source(root, at)


def enable(state):
    path = state / "paper/enabled.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"enabled": True, "mode": "LOCAL_PAPER_ONLY", "real_orders_enabled": False}))


def open_kr(**kwargs):
    return {"is_open": kwargs["market"] == "kr"}


def test_expired_source_causes_new_observation_not_renewal_and_uses_existing_consumer(tmp_path, monkeypatch):
    from tradingagents import local_automation
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    run = source(archive, AT - timedelta(minutes=20))
    originals = {str(p): p.read_bytes() for p in run.rglob("*.json")}
    calls = []
    def execute(config, **kwargs):
        calls.append((config, kwargs))
        return {"status": "success", "run_id": "new-observations"}
    result = refresh.refresh_due(archive, state, now=AT, clock=lambda: AT + timedelta(seconds=80),
        session_resolver=open_kr, executor=execute)
    assert result == [{"target": "execution-freshness-kr", "status": "COMPLETED"}]
    config, args = calls[0]
    assert config.run.run_mode == "overlay_only"
    assert config.execution.execution_selective_rerun_enabled is False
    assert config.execution.execution_session_gate_enabled is True
    assert config.execution.execution_lightweight_refresh is True
    assert config.execution.execution_max_data_age_seconds == 120
    assert config.execution.execution_refresh_checkpoints_local == ("10:00",)
    assert args["paper_state_dir"] == state
    assert config.storage.archive_dir == archive
    assert all(Path(p).read_bytes() == contents for p, contents in originals.items())
    history = [json.loads(line) for line in (state / "execution-refresh/kr-history.jsonl").read_text().splitlines()]
    assert [row["status"] for row in history] == ["COMPLETED"]
    assert history[0]["started_at"] == AT.isoformat() and history[0]["elapsed_seconds"] >= 0
    assert history[0]["baseline_lookup_seconds"] is not None
    assert refresh.refresh_due(archive, state, now=AT + timedelta(seconds=30),
        session_resolver=open_kr, executor=lambda *a, **k: pytest.fail("no duplicate producer"))[0]["status"] == "REFRESH_COOLDOWN"


@pytest.mark.parametrize("age", [0, 30, 59, 60, 119, 120, 600])
def test_each_new_slot_collects_even_if_previous_source_has_not_expired(tmp_path, age):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    source(archive, AT - timedelta(seconds=age))
    result = refresh.refresh_due(archive, state, now=AT, dry_run=True, session_resolver=open_kr)
    assert result == [{"target": "execution-freshness-kr", "status": "DUE"}]
    assert not (state / "execution-refresh").exists()


@pytest.mark.parametrize("bad", [None, "bad", "2026-10-19T10:00:00", "2026-10-19T10:01:00+09:00"])
def test_unverifiable_or_future_bundle_is_never_reused(tmp_path, bad):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    run = source(archive, AT - timedelta(minutes=1))
    p = run / "decision_bundle_v2.json"
    d = json.loads(p.read_text())
    d['generated_at'] = bad
    p.write_text(json.dumps(d))
    assert refresh.refresh_due(archive, state, now=AT, dry_run=True, session_resolver=open_kr)[0]['status'] == 'DUE'


def test_no_implicit_enable_and_no_closed_market_fetch(tmp_path):
    assert refresh.refresh_due(tmp_path, tmp_path, now=AT,
        session_resolver=lambda **k: pytest.fail("disabled")) == []
    enable(tmp_path)
    assert refresh.refresh_due(tmp_path, tmp_path, now=AT,
        session_resolver=lambda **k: {"is_open": False},
        executor=lambda *a, **k: pytest.fail("closed")) == []


def test_failure_budget_and_us_session_day_across_kst_midnight(tmp_path, monkeypatch):
    from tradingagents import local_automation
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    enable(tmp_path)
    at = datetime.fromisoformat("2026-10-20T00:00:00+09:00")
    _write_full_overlay_baseline(tmp_path, tickers=["AAPL"], market="US",
        started_at=at.isoformat(), run_id="20261019T180000_local-scheduler-us-full")
    def fail(*a, **k):
        raise RuntimeError("private broker context must not escape")
    for minute in (0, 5, 10):
        now = at + timedelta(minutes=minute)
        result = refresh.refresh_due(tmp_path, tmp_path, now=now, clock=lambda: now,
            session_resolver=lambda **k: {"is_open": k['market'] == 'us'}, executor=fail)
        assert result[0]['status'] == 'FAILED'
    p = tmp_path / 'execution-refresh/us.json'
    assert 'private broker' not in p.read_text()
    assert json.loads(p.read_text())['session_date'] == '2026-10-19'
    assert refresh.refresh_due(tmp_path, tmp_path, now=at + timedelta(minutes=15),
        session_resolver=lambda **k: {"is_open": k['market'] == 'us'}, executor=fail)[0]['status'] == 'REFRESH_RETRY_LIMIT'


def test_existing_producer_calls_refresh_before_advisory_recovery(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tradingagents import local_automation as local, local_advisory_recovery
    from tradingagents.scheduled import runner
    monkeypatch.setattr(local, 'script', lambda _: SimpleNamespace(due_targets=lambda *a, **k: []))
    monkeypatch.setattr(runner, '_iter_run_manifests_desc', lambda _, **kwargs: [])
    monkeypatch.setattr(refresh, 'refresh_due', lambda *a, **k: [{'target': 'execution-freshness-kr', 'status': 'COMPLETED'}])
    monkeypatch.setattr(local_advisory_recovery, 'recover_due', lambda *a, **k: pytest.fail('freshness gets priority'))
    assert local.run_due(tmp_path, tmp_path, now=AT)[0]['status'] == 'COMPLETED'


def test_independent_refresh_runs_while_daily_producer_is_busy(tmp_path, monkeypatch):
    from tradingagents import local_automation as local
    from tradingagents.atomic_io import interprocess_file_lock

    enable(tmp_path)
    (tmp_path / "execution-refresh-enabled.json").write_text(json.dumps({
        "mode": refresh.EXECUTION_LANE_MODE, "enabled": True, "real_orders_enabled": False,
    }))
    forward = tmp_path / "forward-observation"
    forward.mkdir()
    (forward / "policy.json").write_text("{}")
    monkeypatch.setenv("TRADINGAGENTS_FORWARD_OBSERVATION_ROOT", "unset-by-refresh-test")
    calls = []
    monkeypatch.setattr(local, "prepare_environment", lambda: None)
    monkeypatch.setattr(refresh, "refresh_due", lambda *args, **kw: calls.append(os.environ["TRADINGAGENTS_FORWARD_OBSERVATION_ROOT"]) or [])
    monkeypatch.setattr(sys, "argv", ["local_automation", "refresh-kis", "--archive-dir", str(tmp_path),
                                    "--state-dir", str(tmp_path), "--runtime-dir", str(tmp_path)])
    with interprocess_file_lock(tmp_path / "run-due.lock", timeout=0):
        assert local.main() == 0
    with interprocess_file_lock(refresh.quote_producer_lock_path(tmp_path), timeout=0):
        assert local.main() == 0
    assert calls == [str(forward)]
    (tmp_path / "paper/enabled.json").write_text(json.dumps({"enabled": False}))
    assert refresh.execution_refresh_enabled(tmp_path) is False
    assert refresh.quote_producer_lock_path(tmp_path) == tmp_path / "execution-refresh.lock"


@pytest.mark.parametrize("status,seconds,expected", [
    ("COMPLETED", 299.7, "DUE"),
    ("COMPLETED", 240, "DUE"),
    ("FAILED", 299.7, "REFRESH_COOLDOWN"),
    ("STARTED", 299.7, "REFRESH_COOLDOWN"),
    ("FAILED", 300, "DUE"),
    ("COMPLETED", -1, "REFRESH_COOLDOWN"),
])
def test_scheduled_launch_jitter_does_not_skip_successful_next_slot(tmp_path, status, seconds, expected):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    started = AT + timedelta(minutes=5, seconds=4.858298)
    source(archive, started + timedelta(seconds=103))
    p = state / "execution-refresh/kr.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"started_at": started.isoformat(), "session_date": started.date().isoformat(),
                            "status": status, "consecutive_failures": 0 if status == "COMPLETED" else 1}))
    result = refresh.refresh_due(archive, state, now=started + timedelta(seconds=seconds),
                                 dry_run=True, session_resolver=open_kr)
    assert result[0]["status"] == expected


def test_next_slot_does_not_wait_until_source_nears_expiry(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    started = AT + timedelta(minutes=4, seconds=50)
    source(archive, started + timedelta(seconds=30))
    p = state / "execution-refresh/kr.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"started_at": started.isoformat(), "session_date": started.date().isoformat(),
                            "status": "COMPLETED", "consecutive_failures": 0}))
    assert refresh.refresh_due(archive, state, now=started + timedelta(seconds=60),
                               dry_run=True, session_resolver=open_kr)[0]["status"] == "DUE"


@pytest.mark.parametrize("observed,expected", [
    ((AT - timedelta(seconds=59)).isoformat(), True),
    ((AT - timedelta(seconds=119)).isoformat(), True),
    ((AT - timedelta(seconds=120)).isoformat(), True),
    ((AT - timedelta(seconds=300)).isoformat(), True),
    ((AT + timedelta(seconds=1)).isoformat(), True),
    (None, True), ("bad", True), ("2026-10-19T09:59:00", True),
])
def test_recent_publication_does_not_renew_original_quote(tmp_path, observed, expected):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    run = source(archive, AT - timedelta(seconds=30))
    path = run / "decision_bundle_v2.json"
    bundle = json.loads(path.read_text())
    bundle["strategy_table"][0]["market_data_asof"] = observed
    path.write_text(json.dumps(bundle))
    originals = {p: p.read_bytes() for p in run.rglob("*.json")}
    result = refresh.refresh_due(archive, state, now=AT, dry_run=True, session_resolver=open_kr)
    assert bool(result) is expected
    assert all(p.read_bytes() == value for p, value in originals.items())
    assert not (state / "execution-refresh").exists()


@pytest.mark.parametrize("rows", [None, [], {}, [None], [{}], [{"market_data_asof": None}]])
def test_missing_observations_do_not_suppress_refresh(tmp_path, rows):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    run = source(archive, AT - timedelta(seconds=30))
    path = run / "decision_bundle_v2.json"
    bundle = json.loads(path.read_text())
    bundle["strategy_table"] = rows
    path.write_text(json.dumps(bundle))
    assert refresh.refresh_due(archive, state, now=AT, dry_run=True, session_resolver=open_kr)[0]["status"] == "DUE"


@pytest.mark.parametrize("prior_status,seconds,expected", [
    ("COMPLETED", 299.7, "DUE"),
    ("COMPLETED", 240, "DUE"),
    ("STARTED", 299.7, "REFRESH_COOLDOWN"),
    ("FAILED", 299.7, "REFRESH_COOLDOWN"),
    ("FAILED", 300, "DUE"),
])
def test_late_publication_mixed_clocks_keep_original_attempt_limits(tmp_path, prior_status, seconds, expected):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    started = AT + timedelta(seconds=5)
    now = started + timedelta(seconds=seconds)
    run = source(archive, now - timedelta(seconds=55))
    path = run / "decision_bundle_v2.json"
    bundle = json.loads(path.read_text())
    # One fresh row cannot hide another expired row, even with no executable signal.
    bundle["strategy_table"].append({"ticker": "000660.KS", "quality": {"execution_ready": False},
        "market_data_asof": (now - timedelta(seconds=180)).isoformat()})
    path.write_text(json.dumps(bundle))
    receipt = state / "execution-refresh/kr.json"
    receipt.parent.mkdir()
    receipt.write_text(json.dumps({"started_at": started.isoformat(), "session_date": started.date().isoformat(),
        "status": prior_status, "consecutive_failures": 0 if prior_status == "COMPLETED" else 1}))
    before = receipt.read_bytes()
    result = refresh.refresh_due(archive, state, now=now, dry_run=True, session_resolver=open_kr)
    assert result[0]["status"] == expected
    assert receipt.read_bytes() == before


def test_expired_observation_still_respects_failure_budget(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    run = source(archive, AT - timedelta(seconds=30))
    path = run / "decision_bundle_v2.json"
    bundle = json.loads(path.read_text())
    bundle["strategy_table"][0]["market_data_asof"] = (AT - timedelta(seconds=180)).isoformat()
    path.write_text(json.dumps(bundle))
    receipt = state / "execution-refresh/kr.json"
    receipt.parent.mkdir()
    receipt.write_text(json.dumps({"started_at": (AT - timedelta(minutes=5)).isoformat(),
        "session_date": AT.date().isoformat(), "status": "FAILED", "consecutive_failures": 3}))
    assert refresh.refresh_due(archive, state, now=AT, dry_run=True, session_resolver=open_kr)[0]["status"] == "REFRESH_RETRY_LIMIT"


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("defect", ["missing", "stale", "future", "failed", "incomplete", "other_market", "overlay", "manual", "newer_sessions"])
def test_ineligible_baseline_does_not_spend_attempts(tmp_path, monkeypatch, defect, dry_run):
    from tradingagents.scheduled import runner
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    manifest = _write_full_overlay_baseline(archive, tickers=["005930.KS"], market="KR",
        started_at=AT.isoformat(), run_id="20261019T090000_local-scheduler-kr-full")
    if defect == "stale":
        manifest["started_at"] = (AT - timedelta(hours=97)).isoformat()
    elif defect == "future":
        manifest["started_at"] = (AT + timedelta(hours=1)).isoformat()
    elif defect == "failed":
        manifest["status"] = "partial_failure"
    elif defect == "incomplete":
        manifest["summary"] = {"configured_ticker_count": 2, "failed_tickers": 1}
    elif defect == "other_market":
        manifest["settings"]["market"] = "US"
    elif defect == "overlay":
        manifest["settings"]["run_mode"] = "overlay_only"
    elif defect == "manual":
        manifest["label"] = "manual-smoke"
    elif defect == "newer_sessions":
        monkeypatch.setattr(runner, "_overlay_newer_session_count", lambda *a, **k: 2)
    for path in (archive / "latest-run.json", archive / "runs/2026" / manifest["run_id"] / "run.json"):
        if defect == "missing":
            path.unlink()
        else:
            path.write_text(json.dumps(manifest), encoding="utf-8")
    receipt = state / "execution-refresh/kr.json"
    receipt.parent.mkdir()
    receipt.write_text(json.dumps({"started_at": (AT - timedelta(minutes=6)).isoformat(),
        "session_date": AT.date().isoformat(), "status": "FAILED", "consecutive_failures": 2}))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert refresh.refresh_due(archive, state, now=AT, dry_run=dry_run, session_resolver=open_kr,
        executor=lambda *a, **k: pytest.fail("ineligible baseline must not start an overlay")) == [
            {"target": "execution-freshness-kr", "status": "WAITING_RESEARCH_BASELINE"}]
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("dry_run", [False, True])
def test_preflight_read_error_is_not_an_attempt_or_private_error_output(tmp_path, dry_run):
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    archive.mkdir()
    (archive / "latest-run.json").write_text("private malformed payload", encoding="utf-8")
    assert refresh.refresh_due(archive, state, now=AT, dry_run=dry_run, session_resolver=open_kr,
        executor=lambda *a, **k: pytest.fail("unverified baseline")) == [
            {"target": "execution-freshness-kr", "status": "REFRESH_BASELINE_UNVERIFIED",
             "error_type": "JSONDecodeError"}]
    assert not (state / "execution-refresh").exists()


def test_completed_baseline_naturally_admits_first_attempt_after_wait(tmp_path, monkeypatch):
    from tradingagents import local_automation
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    for minute in (0, 5, 10):
        assert refresh.refresh_due(archive, state, now=AT + timedelta(minutes=minute),
            session_resolver=open_kr)[0]["status"] == "WAITING_RESEARCH_BASELINE"
    assert not (state / "execution-refresh").exists()
    _write_full_overlay_baseline(archive, tickers=["005930.KS"], market="KR",
        started_at=AT.isoformat(), run_id="20261019T090000_local-scheduler-kr-full")
    now = AT + timedelta(minutes=11)
    def execute(config, **kwargs):
        receipt = json.loads((state / "execution-refresh/kr.json").read_text())
        assert receipt["status"] == "STARTED"
        assert receipt["consecutive_failures"] == 1
        assert "baseline" not in kwargs
        return {"status": "success", "run_id": "new-observations"}
    assert refresh.refresh_due(archive, state, now=now, clock=lambda: now,
        session_resolver=open_kr, executor=execute)[0]["status"] == "COMPLETED"
    assert json.loads((state / "execution-refresh/kr.json").read_text())["consecutive_failures"] == 0


def test_verified_kr_partial_refresh_keeps_cadence_and_order_source_blocked(tmp_path, monkeypatch):
    from tradingagents import local_automation
    from tradingagents.execution.paper_runtime import _select_source
    from tradingagents.execution.strategy_diagnostics import refresh_attempt_health
    from tradingagents.scheduled import runner

    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    baseline_id = "20261019T090000_local-scheduler-kr-full"
    run_id = "20261019T100000_local-freshness-kr-overlay"
    omitted = ["439090.KQ"]
    manifest = {
        "run_id": run_id, "status": "partial_failure", "started_at": AT.isoformat(), "finished_at": AT.isoformat(),
        "settings": {"market": "KR", "run_mode": "overlay_only"},
        "summary": {"total_tickers": 30, "successful_tickers": 29, "failed_tickers": 1},
        "overlay_source_run_id": baseline_id,
        "overlay_universe": {"status": "VERIFIED_PARTIAL", "baseline_run_id": baseline_id,
                             "missing_candidate_tickers": omitted},
        "execution": {"refresh_checkpoint": "10:00", "overlay_phase": {"selected_checkpoints": ["10:00"]}},
        "tickers": [
            *({"ticker": f"{index:06d}.KS", "status": "success",
               "intraday_snapshot_attempt": {"success": True, "checkpoint": "10:00"}} for index in range(29)),
            {"ticker": omitted[0], "status": "failed", "candidate_research_omitted": True},
        ],
    }
    output = archive / "runs" / "2026" / run_id / "run.json"
    output.parent.mkdir(parents=True)
    output.write_text(json.dumps(manifest), encoding="utf-8")

    def baseline(*args, **kwargs):
        assert kwargs["partial_required_tickers"] == ()
        kwargs["discovery_evidence"]["unique_manifest_candidates"] = 3
        return {"run_id": baseline_id}

    monkeypatch.setattr(runner, "_resolve_latest_full_overlay_baseline_manifest", baseline)
    executor = lambda *a, **k: manifest
    result = refresh.refresh_due(archive, state, now=AT, clock=lambda: AT, session_resolver=open_kr, executor=executor)
    assert result == [{"target": "execution-freshness-kr", "status": "COMPLETED_PARTIAL"}]
    receipt = json.loads((state / "execution-refresh/kr.json").read_text(encoding="utf-8"))
    assert receipt["consecutive_failures"] == 0 and receipt["missing_candidate_count"] == 1
    assert receipt["baseline_lookup"]["selected_run_id"] == baseline_id
    assert receipt["baseline_lookup"]["unique_manifest_candidates"] == 3
    assert receipt["baseline_lookup"]["elapsed_seconds"] >= 0
    assert refresh_attempt_health(receipt, market="KR", now=AT)["status"] == "LAST_ATTEMPT_COMPLETED_PARTIAL"
    assert _select_source(archive, "kr", AT) == (None, True)
    assert refresh.refresh_due(archive, state, now=AT + timedelta(minutes=1), dry_run=True, session_resolver=open_kr) == [
        {"target": "execution-freshness-kr", "status": "DUE"}
    ]


@pytest.mark.parametrize("failures,seconds,expected", [
    (2, 299, "REFRESH_COOLDOWN"), (3, 300, "REFRESH_RETRY_LIMIT"),
])
def test_original_cooldown_and_budget_precede_baseline_admission(tmp_path, monkeypatch, failures, seconds, expected):
    from tradingagents.scheduled import runner
    enable(tmp_path)
    receipt = tmp_path / "execution-refresh/kr.json"
    receipt.parent.mkdir()
    receipt.write_text(json.dumps({"started_at": (AT - timedelta(seconds=seconds)).isoformat(),
        "session_date": AT.date().isoformat(), "status": "FAILED", "consecutive_failures": failures}))
    before = receipt.read_bytes()
    monkeypatch.setattr(runner, "_resolve_latest_full_overlay_baseline_manifest",
        lambda *a, **k: pytest.fail("original retry gates run first"))
    assert refresh.refresh_due(tmp_path, tmp_path, now=AT,
        session_resolver=open_kr)[0]["status"] == expected
    assert receipt.read_bytes() == before


def test_source_change_after_preflight_still_fails_under_original_attempt_budget(tmp_path, monkeypatch):
    from tradingagents import local_automation
    from tradingagents.scheduled import runner
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    baseline = _write_full_overlay_baseline(archive, tickers=["005930.KS"], market="KR",
        started_at=AT.isoformat(), run_id="20261019T090000_local-scheduler-kr-full")
    def execute(config, **kwargs):
        # The real executor must still select/check its source at execution.
        assert set(kwargs) == {"run_label", "skip_site_build", "paper_state_dir"}
        baseline["status"] = "partial_failure"
        for path in (archive / "latest-run.json", archive / "runs/2026" / baseline["run_id"] / "run.json"):
            path.write_text(json.dumps(baseline), encoding="utf-8")
        assert runner._resolve_latest_full_overlay_baseline_manifest(archive, market="KR", now=AT) is None
        raise RuntimeError("private source failure after admission")
    assert refresh.refresh_due(archive, state, now=AT, clock=lambda: AT,
        session_resolver=open_kr, executor=execute)[0]["status"] == "FAILED"
    receipt = (state / "execution-refresh/kr.json").read_text()
    assert "private source" not in receipt
    assert json.loads(receipt)["consecutive_failures"] == 1


def _continuous_setup(tmp_path, monkeypatch, *, seconds_per_attempt, status="success"):
    from tradingagents import local_automation
    monkeypatch.setattr(local_automation, "require_storage_headroom", lambda *a: None)
    archive, state = tmp_path / "archive", tmp_path / "state"
    enable(state)
    source(archive, AT - timedelta(minutes=20))
    box = [AT]
    calls = []

    def execute(config, **kwargs):
        calls.append(box[0])
        box[0] += timedelta(seconds=seconds_per_attempt)
        return {"status": status, "run_id": f"run-{len(calls)}"}

    slept = []

    def sleeper(seconds):
        slept.append(seconds)
        box[0] += timedelta(seconds=seconds)

    return archive, state, box, calls, slept, execute, sleeper


def test_continuous_budget_runs_attempts_back_to_back_without_waiting_for_the_next_launch(tmp_path, monkeypatch):
    archive, state, box, calls, slept, execute, sleeper = _continuous_setup(
        tmp_path, monkeypatch, seconds_per_attempt=70)
    results = refresh.refresh_due(archive, state, now=AT, clock=lambda: box[0], session_resolver=open_kr,
                                  executor=execute, continuous_seconds=200, sleeper=sleeper)
    # Starts at 0, 70 and 140 s; the 210 s mark is past the 200 s budget.
    assert [(call - AT).total_seconds() for call in calls] == [0, 70, 140]
    assert [row["status"] for row in results] == ["COMPLETED"] * 3
    assert slept == []


def test_continuous_budget_waits_for_the_next_slot_after_a_short_attempt(tmp_path, monkeypatch):
    archive, state, box, calls, slept, execute, sleeper = _continuous_setup(
        tmp_path, monkeypatch, seconds_per_attempt=20)
    refresh.refresh_due(archive, state, now=AT, clock=lambda: box[0], session_resolver=open_kr,
                        executor=execute, continuous_seconds=100, sleeper=sleeper)
    assert [(call - AT).total_seconds() for call in calls] == [0, 60.25]
    assert slept[0] == pytest.approx(40.25)


def test_continuous_budget_stops_at_the_first_failure_and_keeps_the_failure_budget(tmp_path, monkeypatch):
    archive, state, box, calls, slept, execute, sleeper = _continuous_setup(
        tmp_path, monkeypatch, seconds_per_attempt=70, status="failed")
    results = refresh.refresh_due(archive, state, now=AT, clock=lambda: box[0], session_resolver=open_kr,
                                  executor=execute, continuous_seconds=240, sleeper=sleeper)
    assert len(calls) == 1 and [row["status"] for row in results] == ["FAILED"]
    receipt = json.loads((state / "execution-refresh/kr.json").read_text())
    assert receipt["consecutive_failures"] == 1


def test_default_is_one_attempt_per_launch_and_dry_run_never_continues(tmp_path, monkeypatch):
    archive, state, box, calls, slept, execute, sleeper = _continuous_setup(
        tmp_path, monkeypatch, seconds_per_attempt=70)
    refresh.refresh_due(archive, state, now=AT, clock=lambda: box[0], session_resolver=open_kr,
                        executor=execute, sleeper=sleeper)
    assert len(calls) == 1
    assert refresh.refresh_due(archive, state, now=AT + timedelta(minutes=5), dry_run=True,
                               session_resolver=open_kr, continuous_seconds=240,
                               executor=lambda *a, **k: pytest.fail("dry run")) == [
        {"target": "execution-freshness-kr", "status": "DUE"}]


@pytest.mark.parametrize("settings,expected", [
    ({"continuous_seconds": 240}, 240),
    ({"continuous_seconds": 0}, 0),
    ({"continuous_seconds": -5}, 0),
    ({"continuous_seconds": 241}, 0),
    ({"continuous_seconds": 900}, 0),
    ({"continuous_seconds": True}, 0),
    ({"continuous_seconds": "240"}, 0),
    ({}, 0),
])
def test_budget_is_read_only_from_the_explicit_execution_lane_switch(tmp_path, settings, expected):
    state = tmp_path / "state"
    state.mkdir()
    assert refresh.continuous_budget_seconds(state) == 0
    (state / "execution-refresh-enabled.json").write_text(json.dumps({
        "mode": refresh.EXECUTION_LANE_MODE, "enabled": True, "real_orders_enabled": False, **settings}))
    assert refresh.continuous_budget_seconds(state) == expected
    (state / "execution-refresh-enabled.json").write_text(json.dumps({
        "mode": refresh.EXECUTION_LANE_MODE, "enabled": False, "real_orders_enabled": False, **settings}))
    assert refresh.continuous_budget_seconds(state) == 0
