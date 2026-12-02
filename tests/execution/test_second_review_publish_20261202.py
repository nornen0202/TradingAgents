"""Second external review (Gemini, 2026-12-01), P1-05/P1-06: a failed site build must not destroy the live tree,
one build shares one run-clock scan, and the health check sees a stuck publisher, refresher, intent or disk."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3

import pytest

from tradingagents.execution.automation_health import evaluate_health
from tradingagents.scheduled import site as site_module

NOW = datetime(2026, 12, 1, 1, 30, tzinfo=timezone.utc)  # 10:30 KST


def _open_kr(market, now):
    return {"is_open": market == "KR", "phase": "regular" if market == "KR" else "closed"}


def _closed(market, now):
    return {"is_open": False, "phase": "closed"}


def _keys(report):
    return {item["key"] for item in report["issues"]}


@pytest.fixture(autouse=True)
def _roomy_disk(monkeypatch):
    from collections import namedtuple
    usage = namedtuple("usage", "total used free")
    monkeypatch.setattr("tradingagents.execution.automation_health.shutil.disk_usage",
                        lambda path: usage(10**12, 0, 10**12))


def _receipt(state, **fields):
    state.mkdir(parents=True, exist_ok=True)
    (state / "publication.json").write_text(json.dumps(fields), encoding="utf-8")


def test_stuck_publisher_states_are_reported_even_with_markets_closed(tmp_path):
    state, archive = tmp_path / "state", tmp_path / "archive"
    old = lambda hours: (NOW - timedelta(hours=hours)).isoformat()
    _receipt(state, status="BUILDING", build_started_at=old(3))
    assert "PUBLISH_BUILD_STUCK" in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))
    _receipt(state, status="BUILDING", build_started_at=old(0.5))
    assert not _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))
    _receipt(state, status="BUILD_FAILED", failed_at=old(1), error="ValueError: boom")
    assert "PUBLISH_BUILD_FAILED" in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))
    _receipt(state, status="PAGES_PENDING", pushed_at=old(4), commit="abcdef123456789")
    assert "PUBLISH_PAGES_PENDING_STUCK" in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))
    # A healthy, verified publication (or a deliberately paused publisher that left one) raises nothing.
    _receipt(state, status="DELIVERY_VERIFIED", verified_at=old(100))
    assert not _keys(evaluate_health(archive, state, now=NOW, session_resolver=_closed))


def test_refresh_kis_lane_is_watched_only_when_enabled(tmp_path):
    state, archive = tmp_path / "state", tmp_path / "archive"
    state.mkdir()
    assert not any("refresh-kis" in k for k in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr)))
    (state / "execution-refresh-enabled.json").write_text(
        json.dumps({"enabled": True, "real_orders_enabled": False}), encoding="utf-8")
    assert "WORKER_MISSING:refresh-kis" in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))
    log = state / "refresh-kis.log"
    log.write_text("x", encoding="utf-8")
    os.utime(log, ((NOW - timedelta(minutes=40)).timestamp(),) * 2)
    assert "WORKER_STALE:refresh-kis" in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))
    os.utime(log, ((NOW - timedelta(minutes=1)).timestamp(),) * 2)
    assert "WORKER_STALE:refresh-kis" not in _keys(evaluate_health(archive, state, now=NOW, session_resolver=_open_kr))


def _intents(archive, rows):
    db = archive / "paper" / "autotrader.sqlite"
    db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE autotrader_order_intents (intent_id TEXT, market TEXT, ticker TEXT, side TEXT, "
                     "mode TEXT, status TEXT, updated_at TEXT)")
        conn.executemany("INSERT INTO autotrader_order_intents VALUES (?,?,?,?,?,?,?)", rows)


def test_intent_stuck_in_submitting_is_reported_and_a_fresh_one_is_not(tmp_path):
    state, archive = tmp_path / "state", tmp_path / "archive"
    state.mkdir()
    _intents(archive, [("a", "KR", "111111.KS", "SELL", "shadow", "SUBMITTING", (NOW - timedelta(minutes=30)).isoformat()),
                       ("b", "KR", "222222.KS", "BUY", "shadow", "SUBMITTING", (NOW - timedelta(minutes=1)).isoformat()),
                       ("c", "KR", "333333.KS", "BUY", "shadow", "SUBMITTED", (NOW - timedelta(hours=9)).isoformat())])
    report = evaluate_health(archive, state, now=NOW, session_resolver=_closed)
    issue = next(i for i in report["issues"] if i["key"] == "ORDER_INTENT_STUCK_SUBMITTING")
    assert [row["ticker"] for row in issue["intents"]] == ["111111.KS"] and issue["severity"] == "warning"
    _intents_vts = archive / "paper" / "autotrader.sqlite"
    with sqlite3.connect(_intents_vts) as conn:
        conn.execute("UPDATE autotrader_order_intents SET mode='vts' WHERE intent_id='a'")
    assert next(i for i in evaluate_health(archive, state, now=NOW, session_resolver=_closed)["issues"]
                if i["key"] == "ORDER_INTENT_STUCK_SUBMITTING")["severity"] == "critical"


def test_low_disk_space_warns_then_goes_critical(tmp_path):
    state, archive = tmp_path / "state", tmp_path / "archive"
    state.mkdir()
    gib = 1024**3
    report = evaluate_health(archive, state, now=NOW, session_resolver=_closed, disk_free=lambda p: 6 * gib)
    assert {i["severity"] for i in report["issues"] if i["key"].startswith("DISK_LOW")} == {"warning"}
    report = evaluate_health(archive, state, now=NOW, session_resolver=_closed, disk_free=lambda p: 2 * gib)
    assert {i["severity"] for i in report["issues"] if i["key"].startswith("DISK_LOW")} == {"critical"}
    assert not any(k.startswith("DISK_LOW") for k in _keys(
        evaluate_health(archive, state, now=NOW, session_resolver=_closed, disk_free=lambda p: 50 * gib)))


# --- site build ----------------------------------------------------------------------------------------

def _fake_tree(site_dir, **_):
    (site_dir / "assets").mkdir(parents=True)
    (site_dir / "index.html").write_text("new", encoding="utf-8")
    return []


def test_a_failed_build_leaves_the_previous_site_in_place(tmp_path, monkeypatch):
    live = tmp_path / "site"
    live.mkdir()
    (live / "index.html").write_text("old", encoding="utf-8")

    def broken(archive, staging, settings, **kwargs):
        (staging / "assets").mkdir(parents=True)
        (staging / "index.html").write_text("partial", encoding="utf-8")
        raise RuntimeError("mobile builder crashed")

    monkeypatch.setattr(site_module, "_build_site_tree", broken)
    with pytest.raises(RuntimeError):
        site_module.build_site(tmp_path / "archive", live, object())
    assert (live / "index.html").read_text(encoding="utf-8") == "old"
    assert not (tmp_path / "site.building").exists()


def test_a_successful_build_replaces_the_site_and_clears_scratch_folders(tmp_path, monkeypatch):
    live = tmp_path / "site"
    live.mkdir()
    (live / "stale.html").write_text("old", encoding="utf-8")
    monkeypatch.setattr(site_module, "_build_site_tree",
                        lambda archive, staging, settings, **kw: _fake_tree(staging))
    site_module.build_site(tmp_path / "archive", live, object())
    assert (live / "index.html").read_text(encoding="utf-8") == "new" and not (live / "stale.html").exists()
    assert not (tmp_path / "site.building").exists() and not (tmp_path / "site.previous").exists()


def test_one_build_scans_run_clocks_once_for_every_surface(tmp_path, monkeypatch):
    from tradingagents.work import packet

    runs = tmp_path / "runs" / "2026"
    for name, market in (("20261201T010000_kr_full", "kr"), ("20261201T020000_us_full", "us")):
        (runs / name).mkdir(parents=True)
        (runs / name / "run.json").write_text(json.dumps(
            {"run_id": name, "settings": {"market": market}, "started_at": "2026-12-01T01:00:00+00:00"}), encoding="utf-8")
    scans = []
    original = packet._scan_run_clocks
    monkeypatch.setattr(packet, "_scan_run_clocks", lambda root: scans.append(root) or original(root))
    with packet.run_clock_index_scope():
        for market in ("kr", "us", "kr", "us"):
            packet._market_sources(tmp_path, market)
    assert len(scans) == 1
    packet._market_sources(tmp_path, "kr")
    packet._market_sources(tmp_path, "us")
    assert len(scans) == 3  # outside a build nothing is cached
