from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from tradingagents.charting.bars import instant
from tradingagents.dataflows import minute_store as store
from tradingagents.portfolio import kis


NOW = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
FIRST, LAST = date(2026, 12, 1), date(2026, 12, 3)


def _run(archive, name, *, market="US", status="success", finished="2026-12-02T12:00:00-05:00",
         candidates=("AAPL",), folder="runs/2026", manifest_text=None, candidates_text=None):
    run = archive / folder / name
    run.mkdir(parents=True)
    manifest = {"settings": {"market": market}, "status": status}
    if finished is not None:
        manifest["finished_at"] = finished
    (run / "run.json").write_text(manifest_text or json.dumps(manifest), encoding="utf-8")
    if candidates_text is not None:
        (run / "portfolio-private").mkdir()
        (run / "portfolio-private" / "portfolio_candidates.json").write_text(candidates_text, encoding="utf-8")
    elif candidates is not None:
        (run / "portfolio-private").mkdir()
        rows = [{"canonical_ticker": ticker} for ticker in candidates] + [{"broker_symbol": "BRK"}, {}, 7]
        (run / "portfolio-private" / "portfolio_candidates.json").write_text(
            json.dumps({"candidates": rows}), encoding="utf-8")
    return run


@pytest.fixture
def archive(tmp_path):
    root = (tmp_path / "archive").resolve()
    _run(root, "20261202T160000_match_a", candidates=("AAPL", "MSFT"))
    _run(root, "20261202T170000_match_b", candidates=("NVDA",))
    _run(root, "20261202T150000_other_market", market="KR")
    _run(root, "20261202T140000_failed", status="failed")
    _run(root, "20261203T020000_utc_next_day", finished="2026-12-03T03:00:00+00:00", candidates=("TSLA",))
    _run(root, "20261204T100000_next_local_day", finished="2026-12-04T10:00:00-05:00")
    _run(root, "20261202T130000_no_candidates", candidates=None)
    _run(root, "20261202T120000_candidates_not_list", candidates_text=json.dumps({"candidates": "x"}))
    _run(root, "20261202T110000_no_finished", finished=None)
    _run(root, "20261202T100000_future", finished="2026-12-20T10:00:00-05:00")
    _run(root, "20261101T100000_old_by_name")
    _run(root, "20261220T100000_new_by_name")
    _run(root, "manual_run_without_date", folder="runs", candidates=("KO",))
    _run(root, "20261202T090000_corrupt", manifest_text="{not json")
    return root


def legacy_candidate_runs(archive, market, first, last, now):
    """The pre-cache implementation with its 8 day directory-name pad."""
    runs = archive / "runs"
    first_hint, last_hint = store._lookback_start(first, 8), last + timedelta(days=2)
    lower_hint, upper_hint = first_hint.strftime("%Y%m%d"), last_hint.strftime("%Y%m%d")
    found = []
    for folder in [runs, *(runs / str(year) for year in range(first_hint.year, last_hint.year + 1))]:
        if not folder.is_dir():
            continue
        for manifest_path in sorted(folder.glob("*/run.json")):
            run_dir = manifest_path.parent
            hint = run_dir.name[:8]
            if hint.isdigit() and len(hint) == 8 and not lower_hint <= hint <= upper_hint:
                continue
            manifest_raw = manifest_path.read_bytes()
            manifest = store._archive_object(manifest_raw)
            settings = manifest.get("settings")
            if (not isinstance(settings, dict) or str(settings.get("market")).upper() != market
                    or str(manifest.get("status")).lower() not in {"success", "partial_failure", "partial", "degraded"}):
                continue
            finished = instant(manifest.get("finished_at"))
            if finished is None or finished > now:
                continue
            local_day = finished.astimezone(store._ZONES[market]).date()
            if not first <= local_day <= last:
                continue
            path = run_dir / "portfolio-private" / "portfolio_candidates.json"
            if not path.is_file():
                continue
            raw = path.read_bytes()
            candidates = store._archive_object(raw).get("candidates")
            if not isinstance(candidates, list):
                continue
            found.append((local_day, [row.get("canonical_ticker") or row.get("broker_symbol") or row.get("ticker")
                                      for row in candidates if isinstance(row, dict)],
                          {"run_id": run_dir.name, "manifest_sha256": store._sha(manifest_raw),
                           "candidates_sha256": store._sha(raw)}))
    return found


def scan(archive, cache=None, market="US"):
    stats = {}
    return store._candidate_runs(archive, market, FIRST, LAST, NOW, cache, stats), stats


def test_uncached_cold_warm_and_legacy_prefilter_agree(archive, tmp_path):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    legacy = legacy_candidate_runs(archive, "US", FIRST, LAST, NOW)
    plain, plain_stats = scan(archive)
    cold, cold_stats = scan(archive, cache)
    warm, warm_stats = scan(archive, cache)
    assert plain == legacy == cold == warm
    assert {entry[2]["run_id"] for entry in plain} == {
        "20261202T160000_match_a", "20261202T170000_match_b", "20261203T020000_utc_next_day", "manual_run_without_date"}
    assert next(entry[1] for entry in plain if entry[2]["run_id"] == "20261202T160000_match_a") == [
        "AAPL", "MSFT", "BRK", None]
    assert plain_stats["cache_hits"] == 0 and plain_stats["read"] == plain_stats["runs_seen"]
    assert cold_stats["cache_hits"] == 0 and cache.is_file()
    assert warm_stats["cache_hits"] == warm_stats["runs_seen"] == cold_stats["runs_seen"] and warm_stats["read"] == 0
    assert set(warm_stats) == {"runs_seen", "cache_hits", "read", "seconds"}
    # The same cache serves the other market and still matches the uncached output.
    assert scan(archive, cache, "KR")[0] == scan(archive, None, "KR")[0] == legacy_candidate_runs(
        archive, "KR", FIRST, LAST, NOW)


def test_name_prefilter_pads_the_window_by_two_days_only(archive):
    _run(archive, "20261129T100000_edge", candidates=("A",))
    _run(archive, "20261128T100000_too_early", candidates=("B",))
    found, stats = scan(archive)
    names = [entry[2]["run_id"] for entry in found]
    assert "20261128T100000_too_early" not in names and "20261129T100000_edge" in names
    assert stats["runs_seen"] == len(list(archive.glob("runs/**/run.json"))) - 3  # 20261101, 20261220, 20261128


def test_warm_scan_opens_no_unchanged_run_files_and_rereads_changed_run(archive, tmp_path, monkeypatch):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    expected, _ = scan(archive, cache)
    opened = []
    original = Path.read_bytes

    def spy(self):
        opened.append(self)
        return original(self)

    monkeypatch.setattr(Path, "read_bytes", spy)
    warm, stats = scan(archive, cache)
    assert warm == expected and stats["read"] == 0
    assert not [path for path in opened if path.name in {"run.json", "portfolio_candidates.json"}]

    changed = archive / "runs" / "2026" / "20261202T170000_match_b"
    manifest = json.loads((changed / "run.json").read_text(encoding="utf-8"))
    manifest["status"] = "degraded"
    manifest["note"] = "size changes"
    (changed / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    opened.clear()
    result, stats = scan(archive, cache)
    assert [path.parent.name for path in opened if path.name == "run.json"] == [changed.name]
    assert stats["read"] == 1 and stats["cache_hits"] == stats["runs_seen"] - 1
    assert result == legacy_candidate_runs(archive, "US", FIRST, LAST, NOW)
    # A changed candidates file is re-read too, while the unchanged manifest is not.
    (changed / "portfolio-private" / "portfolio_candidates.json").write_text(
        json.dumps({"candidates": [{"ticker": "AMD"}]}), encoding="utf-8")
    opened.clear()
    result, _ = scan(archive, cache)
    assert [path.name for path in opened if path.parent.name in {changed.name, "portfolio-private"}] == [
        "portfolio_candidates.json"]
    assert result == legacy_candidate_runs(archive, "US", FIRST, LAST, NOW)
    assert any(entry[1] == ["AMD"] for entry in result)


def test_negative_facts_are_cached_so_rejected_runs_are_not_reopened(archive, tmp_path, monkeypatch):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    scan(archive, cache)
    entries = json.loads(cache.read_text(encoding="utf-8"))["runs"]
    assert entries["20261202T140000_failed"]["status"] == "failed"
    assert entries["20261202T110000_no_finished"]["finished_at"] is None
    assert entries["20261202T090000_corrupt"]["market"] is None
    assert entries["20261202T160000_match_a"]["symbols"] == ["AAPL", "MSFT", "BRK", None]
    assert entries["manual_run_without_date"]["status"] == "success"  # undated names age by manifest mtime


@pytest.mark.parametrize("content", [b"{broken", b"[]", b'{"schema": "other", "runs": {}}',
                                     b'{"schema": "tradingagents.minute-scan-cache/v1", "runs": []}',
                                     b'{"schema": "tradingagents.minute-scan-cache/v1", "runs": {"20261202T160000_match_a": {"x": 1}}}'])
def test_corrupt_or_malformed_cache_is_ignored_and_replaced(archive, tmp_path, content):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(content)
    result, stats = scan(archive, cache)
    assert result == legacy_candidate_runs(archive, "US", FIRST, LAST, NOW) and stats["cache_hits"] == 0
    assert json.loads(cache.read_text(encoding="utf-8"))["schema"] == "tradingagents.minute-scan-cache/v1"
    assert scan(archive, cache)[1]["read"] == 0


@pytest.mark.parametrize("missing", ["market", "finished_at", "candidates_mtime_ns", "candidates_size",
                                     "candidates_sha256", "has_candidates", "symbols", "manifest_sha256"])
def test_cache_entry_with_a_missing_key_is_rebuilt_instead_of_raising(archive, tmp_path, missing):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    scan(archive, cache)
    payload = json.loads(cache.read_text(encoding="utf-8"))
    del payload["runs"]["20261202T160000_match_a"][missing]  # the manifest stamp still matches
    cache.write_text(json.dumps(payload), encoding="utf-8")
    result, stats = scan(archive, cache)
    assert result == legacy_candidate_runs(archive, "US", FIRST, LAST, NOW)
    assert stats["read"] >= 1
    assert missing in json.loads(cache.read_text(encoding="utf-8"))["runs"]["20261202T160000_match_a"]


def test_no_cache_without_state_dir_and_no_write_when_nothing_changed(archive, tmp_path, monkeypatch):
    before = sorted(path for path in tmp_path.rglob("*"))
    scan(archive)
    assert sorted(path for path in tmp_path.rglob("*")) == before
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    scan(archive, cache)
    writes = []
    monkeypatch.setattr(store, "atomic_write_json", lambda *args, **kwargs: writes.append(args))
    scan(archive, cache)
    assert writes == []


def test_cache_is_pruned_to_thirty_days_by_directory_name(archive, tmp_path):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    scan(archive, cache)
    payload = json.loads(cache.read_text(encoding="utf-8"))
    template = payload["runs"]["20261202T160000_match_a"]
    cutoff = (NOW.date() - timedelta(days=30)).strftime("%Y%m%d")
    stale, edge = "20261001T000000_stale", f"{cutoff}T000000_edge"
    payload["runs"].update({stale: template, edge: template, "undated": template,
                            "undated_old": {**template, "manifest_mtime_ns": 1_000_000_000}})
    cache.write_text(json.dumps(payload), encoding="utf-8")
    _run(archive, "20261202T180000_new_run", candidates=("IBM",))
    scan(archive, cache)
    runs = json.loads(cache.read_text(encoding="utf-8"))["runs"]
    assert edge in runs and "20261202T180000_new_run" in runs
    assert stale not in runs and "undated_old" not in runs and "undated" in runs


def test_cache_write_is_atomic_locked_and_outside_archive(archive, tmp_path, monkeypatch):
    cache = tmp_path / "state" / "health" / "minute-scan-cache.json"
    calls, locks = [], []
    real_write, real_lock = store.atomic_write_json, store.interprocess_file_lock

    def write(path, payload, **kwargs):
        calls.append(Path(path))
        return real_write(path, payload, **kwargs)

    def lock(path, **kwargs):
        locks.append(Path(path))
        return real_lock(path, **kwargs)

    monkeypatch.setattr(store, "atomic_write_json", write)
    monkeypatch.setattr(store, "interprocess_file_lock", lock)
    archive_files = sorted(archive.rglob("*"))
    scan(archive, cache)
    assert calls == [cache] and locks == [cache.with_suffix(".lock")]
    assert not cache.resolve().is_relative_to(archive) and sorted(archive.rglob("*")) == archive_files
    assert [path.name for path in cache.parent.iterdir() if path.suffix == ".tmp" or path.name.endswith(".tmp")] == []
    with pytest.raises(ValueError, match="outside the read-only archive"):
        scan(archive, archive / "health" / "minute-scan-cache.json")
    assert not (archive / "health").exists()


def test_cache_write_failure_does_not_fail_the_scan(archive, tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(store, "atomic_write_json", broken)
    result, _ = scan(archive, tmp_path / "state" / "health" / "minute-scan-cache.json")
    assert result == legacy_candidate_runs(archive, "US", FIRST, LAST, NOW)


@pytest.fixture
def cli(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(requests.sessions.Session, "request", lambda *a, **k: pytest.fail("network"))
    monkeypatch.setattr(store, "_now", lambda: datetime(2026, 12, 4, 2, tzinfo=timezone.utc))
    client = Mock(spec=kis.KisClient)
    client.overseas_time_itemchartprice.return_value = ({"output2": []}, {})
    monkeypatch.setattr(kis.KisClient, "from_api_keys", Mock(return_value=client))

    def invoke(*flags):
        store.main(["collect", "--market", "US", "--date", "2026-12-03", "--root", str(tmp_path / "output"), *flags])
        return json.loads(Path(json.loads(capsys.readouterr().out)["note"]).read_text(encoding="utf-8"))

    return invoke


def test_collection_note_reports_scan_and_state_dir_holds_the_cache(cli, archive, tmp_path):
    state = tmp_path / "state"
    before = sorted(archive.rglob("*"))
    note = cli("--from-archive", str(archive), "--state-dir", str(state))
    assert set(note["scan"]) == {"runs_seen", "cache_hits", "read", "seconds"}
    assert note["scan"]["cache_hits"] == 0 and note["scan"]["read"] == note["scan"]["runs_seen"] > 0
    assert (state / "health" / "minute-scan-cache.json").is_file()
    warm = cli("--from-archive", str(archive), "--state-dir", str(state))
    assert warm["scan"]["read"] == 0 and warm["scan"]["cache_hits"] == warm["scan"]["runs_seen"]
    assert warm["universe"] == note["universe"]
    assert sorted(archive.rglob("*")) == before
    other = tmp_path / "other_state"
    assert cli("--from-archive", str(archive))["scan"]["cache_hits"] == 0
    assert not other.exists() and sorted(state.rglob("*.json")) == [
        state / "health" / "minute-collection.json", state / "health" / "minute-scan-cache.json"]


def test_state_dir_inside_the_archive_is_rejected(cli, archive):
    with pytest.raises(SystemExit):
        cli("--from-archive", str(archive), "--state-dir", str(archive / "state"))
