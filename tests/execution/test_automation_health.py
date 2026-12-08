from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from types import SimpleNamespace

import pytest

from tradingagents.execution import automation_health
from tradingagents.execution.automation_health import evaluate_health, run_health_check


@pytest.fixture(autouse=True)
def _roomy_disk(monkeypatch):
    """Disk headroom is checked against the real volume; keep these tests independent of the runner's disk."""
    from collections import namedtuple
    usage = namedtuple("usage", "total used free")
    monkeypatch.setattr("tradingagents.execution.automation_health.shutil.disk_usage",
                        lambda path: usage(10**12, 0, 10**12))

NOW = datetime(2026, 12, 1, 1, 30, tzinfo=timezone.utc)  # 10:30 KST, KR regular session


def _open_kr(market, now):
    return {"is_open": market == "KR", "phase": "regular" if market == "KR" else "closed"}


def _closed(market, now):
    return {"is_open": False, "phase": "closed"}


def _policy(state: Path, **extra):
    lane = state / "autotrader"
    lane.mkdir(parents=True, exist_ok=True)
    (lane / "enabled.json").write_text(json.dumps({"enabled": True, "mode": "shadow", **extra}), encoding="utf-8")


def _touch(path: Path, when: datetime):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")
    os.utime(path, (when.timestamp(), when.timestamp()))


def _ledger(archive: Path, opened: list[str]):
    db = archive / "paper" / "autotrader.sqlite"
    db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE autotrader_positions (mode TEXT, opened_at TEXT)")
        conn.execute("CREATE TABLE autotrader_trades (mode TEXT, opened_at TEXT)")
        conn.executemany("INSERT INTO autotrader_positions VALUES ('shadow', ?)", [(o,) for o in opened])


def _keys(report):
    return {item["key"] for item in report["issues"]}


def _minute_receipt(state, markets):
    path = state / "health" / "minute-collection.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": "tradingagents.minute-collection/v1", "markets": markets}), encoding="utf-8")


def _minute_result(day, status="failed", *, finished=None):
    return {"status": status, "started_at": f"{day}T22:00:00+00:00",
            "finished_at": finished or f"{day}T22:10:00+00:00"}


def test_minute_collection_alerts_across_holiday_and_clears_after_retry(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    markets = {
        "US": {"2026-11-25": _minute_result("2026-11-25"), "2026-11-27": _minute_result("2026-11-27")},
        "KR": {"2026-11-27": _minute_result("2026-11-27")},
    }
    _minute_receipt(state, markets)
    messages = []

    def send(message):
        messages.append(message)
        return True

    report = run_health_check(archive, state, now=NOW, session_resolver=_closed, sender=send)
    minute_issue, = [item for item in report["issues"] if item["key"].startswith("MINUTE_COLLECTION_FAILED")]
    assert minute_issue["key"] == "MINUTE_COLLECTION_FAILED:US"
    assert minute_issue["session_dates"] == ["2026-11-25", "2026-11-27"]
    assert report["notified"] and len(messages) == 1

    markets["US"]["2026-11-27"] = _minute_result("2026-11-27", "success")
    _minute_receipt(state, markets)
    report = run_health_check(archive, state, now=NOW + timedelta(minutes=1), session_resolver=_closed, sender=send)
    assert "MINUTE_COLLECTION_FAILED:US" not in _keys(report)
    assert report["notified"] and len(messages) == 2


@pytest.mark.parametrize("history", [
    {},
    {"2026-11-27": _minute_result("2026-11-27")},  # a retry can only leave one result on a session date
    {"2026-11-25": _minute_result("2026-11-25"), "2026-11-26": _minute_result("2026-11-26")},
    {"2026-11-25": _minute_result("2026-11-25"), "2026-11-30": _minute_result("2026-11-30")},
    {"2026-11-27": _minute_result("2026-11-27"), "2026-11-30": {"status": "failed"}},
    {"2026-11-27": _minute_result("2026-11-27"), "2026-11-30": {
        "status": "failed", "started_at": "2026-11-30T20:00:00+00:00", "finished_at": "2026-11-30T22:10:00+00:00",
    }},
    {"2026-11-27": _minute_result("2026-11-27"),
     "2026-11-30": _minute_result("2026-11-30", finished="2026-12-02T22:10:00+00:00")},
    {"2026-11-27": _minute_result("2026-11-27"), "2026-12-02": _minute_result("2026-12-02")},
])
def test_minute_collection_alert_requires_two_observed_adjacent_completed_sessions(tmp_path, history):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _minute_receipt(state, {"US": history})
    report = evaluate_health(archive, state, now=NOW, session_resolver=_closed)
    assert "MINUTE_COLLECTION_FAILED:US" not in _keys(report)


def test_halt_file_is_critical_even_when_markets_are_closed(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state)
    (state / "autotrader" / "HALT").write_text("Pause this engine order submissions.\n", encoding="utf-8")
    report = evaluate_health(archive, state, now=NOW, session_resolver=_closed)
    halt = next(i for i in report["issues"] if i["key"] == "AUTOTRADER_HALT")
    assert report["status"] == "CRITICAL"
    assert halt["note"] == "Pause this engine order submissions."
    # The no-entry check is about the strategy; a halted lane already explains it.
    assert "NO_ENTRIES_7D" not in _keys(report)


def test_stale_worker_only_reported_during_regular_session(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    _touch(state / "autotrader.log", NOW - timedelta(minutes=2))
    _touch(state / "paper.log", NOW - timedelta(days=3))
    open_report = evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)
    assert "WORKER_STALE:paper" in _keys(open_report)
    assert "WORKER_STALE:autotrader" not in _keys(open_report)
    # strategy-kis has no enabled.json, so it is not expected to run.
    assert not any(k.endswith("strategy-kis") for k in _keys(open_report))
    closed_report = evaluate_health(archive, state, now=NOW, session_resolver=_closed)
    assert "WORKER_STALE:paper" not in _keys(closed_report)


def test_enabled_lane_without_log_is_missing(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    report = evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)
    assert "WORKER_MISSING:autotrader" in _keys(report)
    assert "AUTOTRADER_RECEIPT_STALE:KR" in _keys(report)


def test_receipt_blockers_exclude_kill_switch_duplicate(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    _touch(state / "autotrader.log", NOW)
    receipt = archive / "paper" / "autotrader-status.json"
    receipt.parent.mkdir(parents=True)
    receipt.write_text(json.dumps({"markets": {"KR": {
        "checked_at": NOW.isoformat(), "blockers": ["KILL_SWITCH_ACTIVE", "STALE_QUOTES"]}}}), encoding="utf-8")
    report = evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)
    blocked = next(i for i in report["issues"] if i["key"] == "AUTOTRADER_BLOCKED:KR")
    assert blocked["blockers"] == ["STALE_QUOTES"]
    assert "AUTOTRADER_RECEIPT_STALE:KR" not in _keys(report)


def test_no_entries_in_seven_days_warns_unless_season_is_new(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state)
    _ledger(archive, [(NOW - timedelta(days=9)).isoformat()])
    assert "NO_ENTRIES_7D" in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))
    _policy(state, season_started_at=(NOW - timedelta(days=2)).isoformat())
    assert "NO_ENTRIES_7D" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))
    _policy(state)
    _ledger_path = archive / "paper" / "autotrader.sqlite"
    with sqlite3.connect(_ledger_path) as conn:
        conn.execute("INSERT INTO autotrader_positions VALUES ('shadow', ?)", ((NOW - timedelta(days=1)).isoformat(),))
    assert "NO_ENTRIES_7D" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))


def test_alerts_are_sent_once_then_realerted_and_cleared(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    halt = state / "autotrader" / "HALT"
    halt.write_text("paused", encoding="utf-8")
    sent: list[str] = []

    def sender(text):
        sent.append(text)
        return True

    first = run_health_check(archive, state, now=NOW, sender=sender, session_resolver=_closed)
    assert first["notified"] is True and len(sent) == 1 and "HALT" in sent[0]
    run_health_check(archive, state, now=NOW + timedelta(minutes=10), sender=sender, session_resolver=_closed)
    assert len(sent) == 1  # deduplicated
    run_health_check(archive, state, now=NOW + timedelta(hours=7), sender=sender, session_resolver=_closed)
    assert len(sent) == 2  # long-standing problem is repeated
    halt.unlink()
    cleared = run_health_check(archive, state, now=NOW + timedelta(hours=8), sender=sender, session_resolver=_closed)
    assert len(sent) == 3 and "해소됨: AUTOTRADER_HALT" in sent[2]
    assert cleared["status"] == "OK"
    assert json.loads((state / "health" / "alerts.json").read_text(encoding="utf-8"))["active"] == {}


def test_failed_send_is_retried_next_run(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, kill_switch=True, season_started_at=NOW.isoformat())
    report = run_health_check(archive, state, now=NOW, sender=lambda text: False, session_resolver=_closed)
    assert report["notified"] is False
    assert report["pending_notifications"] == ["AUTOTRADER_KILL_SWITCH"]
    sent = []
    run_health_check(archive, state, now=NOW + timedelta(minutes=10),
                     sender=lambda text: sent.append(text) or True, session_resolver=_closed)
    assert len(sent) == 1


def test_dry_run_writes_nothing(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, kill_switch=True)
    run_health_check(archive, state, now=NOW, sender=lambda text: True, session_resolver=_closed, dry_run=True)
    assert not (state / "health").exists()


def test_calendar_failure_does_not_hide_halt(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state)
    (state / "autotrader" / "HALT").write_text("x", encoding="utf-8")

    def broken(market, now):
        raise RuntimeError("calendar down")

    report = evaluate_health(archive, state, now=NOW, session_resolver=broken)
    assert "AUTOTRADER_HALT" in _keys(report)


def test_quote_misses_during_the_session_raise_a_warning(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    _touch(state / "autotrader.log", NOW)
    receipt = archive / "paper" / "autotrader-status.json"
    receipt.parent.mkdir(parents=True)
    receipt.write_text(json.dumps({"markets": {"KR": {
        "checked_at": NOW.isoformat(), "session_open": True, "blockers": [],
        "quote_misses": ["003350.KS", "180640.KS"]}}}), encoding="utf-8")
    report = evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)
    issue = next(i for i in report["issues"] if i["key"] == "AUTOTRADER_QUOTES_MISSING:KR")
    assert issue["tickers"] == ["003350.KS", "180640.KS"]


def _history(state: Path, rows):
    path = state / "execution-refresh" / "kr-history.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_refreshes_landing_with_expired_quotes_raise_a_warning(tmp_path):
    # 2026-12-01 01:00-03:10 KST: every US refresh finished with quotes older
    # than the 120 s execution limit, so strategy signals were always expired.
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    _touch(state / "autotrader.log", NOW)
    slow = [{"finished_at": (NOW - timedelta(minutes=m)).isoformat(), "status": "COMPLETED",
             "elapsed_seconds": 700, "market_data_age_at_finish_seconds": 190} for m in (20, 10, 1)]
    _history(state, slow)
    issue = next(i for i in evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)["issues"]
                 if i["key"] == "EXECUTION_DATA_STALE_ON_ARRIVAL:KR")
    assert issue["stale"] == 3 and issue["median_elapsed"] == 700
    fast = [dict(row, elapsed_seconds=60, market_data_age_at_finish_seconds=70) for row in slow]
    _history(state, fast)
    assert "EXECUTION_DATA_STALE_ON_ARRIVAL:KR" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))
    old = [dict(row, finished_at=(NOW - timedelta(hours=2)).isoformat()) for row in slow]
    _history(state, old)
    assert "EXECUTION_DATA_STALE_ON_ARRIVAL:KR" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))


def test_partial_refreshes_are_reported_as_missing_candidates_not_as_slow_quotes(tmp_path):
    # 2026-12-07: every KR refresh took under a minute but omitted one or two unresearched
    # candidates. No age is recorded for those, and the order lanes skip such a source.
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    _touch(state / "autotrader.log", NOW)
    partial = [{"finished_at": (NOW - timedelta(minutes=m)).isoformat(), "status": "COMPLETED_PARTIAL",
                "elapsed_seconds": 45, "market_data_age_at_finish_seconds": None} for m in (20, 10, 1)]
    _history(state, partial)
    report = evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)
    issue = next(i for i in report["issues"] if i["key"] == "EXECUTION_SOURCE_PARTIAL:KR")
    assert (issue["checked"], issue["partial"]) == (3, 3)
    assert "EXECUTION_DATA_STALE_ON_ARRIVAL:KR" not in _keys(report)
    complete = [dict(row, status="COMPLETED", market_data_age_at_finish_seconds=60) for row in partial]
    _history(state, complete + partial[:1])
    assert "EXECUTION_SOURCE_PARTIAL:KR" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))
    # Slow complete refreshes still warn when partial ones are mixed in.
    slow = [dict(row, market_data_age_at_finish_seconds=190) for row in complete]
    _history(state, slow + partial)
    keys = _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))
    assert {"EXECUTION_DATA_STALE_ON_ARRIVAL:KR", "EXECUTION_SOURCE_PARTIAL:KR"} <= set(keys)


def test_health_reports_a_stale_source_revision_without_blocking_itself(tmp_path, monkeypatch):
    # R12: when the launcher cannot fetch, health still runs from the last verified revision.
    archive, state = tmp_path / "archive", tmp_path / "state"
    _policy(state, season_started_at=NOW.isoformat())
    monkeypatch.setenv("TRADINGAGENTS_SOURCE_SHA", "a" * 40)
    monkeypatch.setenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "2026-12-01T00:00:00+00:00")
    result = evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)
    issue = next(i for i in result["issues"] if i["key"] == "SOURCE_REVISION_STALE")
    assert issue["severity"] == "warning" and issue["source_revision"] == "a" * 8
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_STALE_SINCE")
    assert "SOURCE_REVISION_STALE" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))


def _publication(state, status="BUILDING", age=3):
    state.mkdir(parents=True, exist_ok=True)
    (state / "publication.json").write_text(json.dumps({
        "status": status, "build_started_at": (NOW - timedelta(hours=age)).isoformat(),
        "failed_at": NOW.isoformat(), "verified_at": NOW.isoformat(),
    }), encoding="utf-8")


def test_publication_incident_ignores_elapsed_hours_but_reports_change_and_recovery(tmp_path):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _publication(state)
    sent = []
    def send(text):
        return sent.append(text) or True
    run_health_check(archive, state, now=NOW, sender=send, session_resolver=_closed)
    first = json.loads((state / "health/alerts.json").read_text())["incidents"]["PUBLISH_BUILD_STUCK"]
    result = run_health_check(archive, state, now=NOW + timedelta(hours=7), sender=send, session_resolver=_closed)
    assert len(sent) == 1
    assert result["publication_incidents"]["PUBLISH_BUILD_STUCK"]["incident_id"] == first["incident_id"]
    assert "첫 발생" in sent[0] and "복구 조건" in sent[0]
    run_health_check(archive, state, now=NOW + timedelta(hours=25), sender=send, session_resolver=_closed)
    assert len(sent) == 2
    _publication(state, status="BUILD_FAILED")
    run_health_check(archive, state, now=NOW + timedelta(hours=26), sender=send, session_resolver=_closed)
    assert len(sent) == 3 and "실패" in sent[-1]
    _publication(state, status="DELIVERY_VERIFIED")
    run_health_check(archive, state, now=NOW + timedelta(hours=27), sender=send, session_resolver=_closed)
    assert len(sent) == 4 and "해소됨" in sent[-1]


def test_health_retry_keeps_exact_delivery_after_restart(tmp_path, monkeypatch):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _publication(state)
    calls = []
    def delivery(state_dir, pending):
        calls.append(pending.copy())
        return {"status": "NOT_SENT" if len(calls) == 1 else "SENT"}
    monkeypatch.setattr("tradingagents.execution.automation_health._deliver_health", delivery)
    run_health_check(archive, state, now=NOW, session_resolver=_closed)
    run_health_check(archive, state, now=NOW + timedelta(hours=7), session_resolver=_closed)
    assert calls[0] == calls[1]


def test_unknown_health_delivery_never_replayed_and_does_not_block_new_critical(tmp_path, monkeypatch):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _publication(state)
    calls = []
    def delivery(state_dir, pending):
        calls.append(pending.copy())
        return {"status": "DELIVERY_UNKNOWN" if len(calls) == 1 else "SENT"}
    monkeypatch.setattr("tradingagents.execution.automation_health._deliver_health", delivery)
    first = run_health_check(archive, state, now=NOW, session_resolver=_closed)
    assert first["uncertain_deliveries"] and not first["notified"]
    run_health_check(archive, state, now=NOW + timedelta(hours=25), session_resolver=_closed)
    assert len(calls) == 1
    _policy(state, kill_switch=True, season_started_at=NOW.isoformat())
    run_health_check(archive, state, now=NOW + timedelta(hours=26), session_resolver=_closed)
    assert len(calls) == 2 and calls[-1]["due_keys"] == ["AUTOTRADER_KILL_SWITCH"]


@pytest.mark.parametrize("status", ["PAGES_PENDING", "BUILDING", "", "PUSHED"])
def test_publication_recovery_requires_verified_receipt(tmp_path, status):
    archive, state = tmp_path / "archive", tmp_path / "state"
    _publication(state)
    sent = []
    def send(text):
        return sent.append(text) or True
    run_health_check(archive, state, now=NOW, sender=send, session_resolver=_closed)
    _publication(state, status=status, age=0)
    result = run_health_check(archive, state, now=NOW + timedelta(minutes=1), sender=send, session_resolver=_closed)
    assert len(sent) == 1 and result["status"] == "WARN"
    assert result["publication_recovery_pending"] == ["PUBLISH_BUILD_STUCK"]


def test_health_honors_rate_limit_across_restarts(tmp_path, monkeypatch):
    from tradingagents.notifications.telegram import TelegramNotSent
    archive, state = tmp_path / "archive", tmp_path / "state"
    _publication(state)
    calls = []
    def delivery(state_dir, pending):
        calls.append(pending["delivery_id"])
        if len(calls) == 1:
            raise TelegramNotSent("rate limited", code="TELEGRAM_RATE_LIMITED", retry_after=900)
        return {"status": "SENT"}
    monkeypatch.setattr("tradingagents.execution.automation_health._deliver_health", delivery)
    run_health_check(archive, state, now=NOW, session_resolver=_closed)
    result = run_health_check(archive, state, now=NOW + timedelta(minutes=10), session_resolver=_closed)
    assert result["delivery"]["status"] == "RETRY_DEFERRED" and len(calls) == 1
    run_health_check(archive, state, now=NOW + timedelta(minutes=15), session_resolver=_closed)
    assert len(calls) == 2 and calls[0] == calls[1]


def test_corrupt_health_ledger_cannot_trigger_duplicate_send(tmp_path):
    from tradingagents.notifications.telegram import NotificationError
    archive, state = tmp_path / "archive", tmp_path / "state"
    _publication(state)
    path = state / "health/alerts.json"
    path.parent.mkdir()
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(NotificationError, match="refusing a possible duplicate"):
        run_health_check(archive, state, now=NOW, session_resolver=_closed,
                         sender=lambda text: pytest.fail("Must not send with corrupt history"))
    assert path.read_text(encoding="utf-8") == "{broken"


@pytest.fixture
def task_query(monkeypatch):
    rows = {}
    monkeypatch.setattr(automation_health, "os", SimpleNamespace(name="nt", environ=os.environ, getenv=os.getenv))

    def query(command, **kwargs):
        assert "Schedule.Service" in command[-1]
        assert kwargs["timeout"] == 20
        if rows.get("failure"):
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return SimpleNamespace(stdout=json.dumps({name.lower(): row for name, row in rows.items()}).encode())

    monkeypatch.setattr(automation_health.subprocess, "run", query)
    return rows


def test_scheduled_task_results_are_persisted_with_numeric_codes(tmp_path, task_query):
    names = automation_health.SCHEDULED_TASK_NAMES
    last_run = (NOW - timedelta(minutes=20)).isoformat()
    task_query.update({name: {"enabled": True, "last_run_at": last_run, "last_task_result": 0} for name in names})
    task_query[names[1]]["last_task_result"] = 7
    task_query[names[2]]["last_run_at"] = (NOW + timedelta(days=1)).isoformat()
    task_query[names[3]] = {"enabled": False, "last_task_result": 267011}

    report = run_health_check(tmp_path / "archive", tmp_path, now=NOW, session_resolver=_closed,
                              check_scheduled_tasks=True, sender=lambda text: pytest.fail("Unexpected alert"))
    tasks = report["scheduled_tasks"]
    assert report["status"] == "OK"
    assert tasks[names[0]] == {"registered": True, "enabled": True, "last_run_at": last_run, "last_task_result": 0}
    assert tasks[names[1]]["last_task_result"] == 7
    assert tasks[names[2]]["last_run_at"] is None and tasks[names[2]]["last_task_result"] is None
    assert tasks[names[3]] == {"registered": True, "enabled": False, "last_run_at": None, "last_task_result": None}
    assert json.loads((tmp_path / "health/status.json").read_text(encoding="utf-8"))["scheduled_tasks"] == tasks


def test_empty_scheduler_warns_once_and_query_failure_does_not_clear_missing_tasks(tmp_path, task_query):
    sent = []

    def check(minutes):
        return run_health_check(tmp_path / "archive", tmp_path, now=NOW + timedelta(minutes=minutes),
                                session_resolver=_closed, check_scheduled_tasks=True,
                                sender=lambda text: sent.append(text) or True)

    names = automation_health.SCHEDULED_TASK_NAMES
    missing = {f"SCHEDULED_TASK_MISSING:{name}" for name in names}
    report = check(0)
    assert report["status"] == "WARN" and _keys(report) == missing
    assert all(row["registered"] is False for row in report["scheduled_tasks"].values())
    check(1)
    assert len(sent) == 1

    task_query["failure"] = True
    report = check(2)
    assert _keys(report) == {"SCHEDULED_TASK_QUERY_FAILED"}
    assert all(row["registered"] is None for row in report["scheduled_tasks"].values())
    assert len(sent) == 2 and "해소됨" not in sent[-1]

    task_query.clear()
    task_query.update({name: {} for name in names})
    assert check(3)["status"] == "OK"
    assert len(sent) == 3 and all(f"해소됨: {key}" in sent[-1] for key in missing)


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell required")
def test_windows_task_query_includes_hidden_tasks_and_reports_never_run(monkeypatch):
    run = subprocess.run
    scheduler = r"""
function New-Object {
    param($ComObject)
    if ($ComObject -ne 'Schedule.Service') { throw 'Unexpected COM object' }
    $service = [pscustomobject]@{}
    $service | Add-Member -MemberType ScriptMethod -Name Connect -Value {}
    $service | Add-Member -MemberType ScriptMethod -Name GetFolder -Value {
        param($path)
        if ($path -ne '\TradingAgents') { throw 'Unexpected folder' }
        $folder = [pscustomobject]@{}
        $folder | Add-Member -MemberType ScriptMethod -Name GetTasks -Value {
            param($flags)
            if ($flags -ne 1) { throw 'Hidden tasks were excluded' }
            [pscustomobject]@{Name='LOCALAUTOMATION-HEALTH'; Enabled=$true; LastRunTime=[datetime]'1999-11-30'; LastTaskResult=267011}
            [pscustomobject]@{Name='Unrelated'; Enabled=$true; LastRunTime=[datetime]::Now; LastTaskResult=0}
        }
        $folder
    }
    $service
}
"""

    def run_with_fake_scheduler(command, **kwargs):
        return run([*command[:-1], scheduler + command[-1]], **kwargs)

    monkeypatch.setattr(automation_health.subprocess, "run", run_with_fake_scheduler)
    tasks, issues = automation_health._scheduled_task_health(NOW)
    assert tasks["LocalAutomation-health"] == {
        "registered": True, "enabled": True, "last_run_at": None, "last_task_result": None,
    }
    assert "Unrelated" not in tasks
    assert _keys({"issues": issues}) == {
        f"SCHEDULED_TASK_MISSING:{name}" for name in automation_health.SCHEDULED_TASK_NAMES[1:]
    }
