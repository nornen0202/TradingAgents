import json
from pathlib import Path

import pytest

from tradingagents.scheduled import manifest_discovery as discovery


def write(root, identity, mode="full", **extra):
    path = root / "runs" / "2026" / identity / "run.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"run_id": identity, "settings": {"run_mode": mode}, **extra}), encoding="utf-8")
    return path


def test_unchanged_overlays_are_not_reparsed_but_full_sources_are(tmp_path, monkeypatch):
    write(tmp_path, "01-full")
    overlays = [write(tmp_path, f"02-overlay-{i}", "overlay_only") for i in range(20)]
    first = discovery.full_manifests_desc(tmp_path)
    first[0][0]["run_id"] = "caller mutation"
    read = Path.read_text
    reads = []

    def tracked(path, *args, **kwargs):
        reads.append(path)
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", tracked)
    second = discovery.full_manifests_desc(tmp_path)
    assert second[0][0]["run_id"] == "01-full"
    assert all(path not in reads for path in overlays)
    assert tmp_path / "runs/2026/01-full/run.json" in reads


def test_new_changed_and_deleted_files_are_rediscovered(tmp_path):
    overlay = write(tmp_path, "01-change", "overlay_only")
    old_full = write(tmp_path, "02-delete")
    discovery.full_manifests_desc(tmp_path)
    write(tmp_path, "01-change", "full", revision="changed")
    write(tmp_path, "03-new")
    old_full.unlink()
    results = discovery.full_manifests_desc(tmp_path)
    assert [m["run_id"] for m, _ in results] == ["03-new", "01-change"]
    overlay.write_text("broken", encoding="utf-8")
    with pytest.raises(ValueError):
        discovery.full_manifests_desc(tmp_path)


@pytest.mark.parametrize("broken", ["{", "null", "[]", '{"schema":"old","entries":{}}'])
def test_corrupt_index_falls_back_to_original_files(tmp_path, broken):
    write(tmp_path, "full")
    (tmp_path / ".run-mode-discovery.json").write_text(broken, encoding="utf-8")
    assert len(discovery.full_manifests_desc(tmp_path)) == 1


def test_failed_cache_write_does_not_change_candidates(tmp_path, monkeypatch):
    write(tmp_path, "full", status="failed", started_at="2099-01-01")
    def denied(*args):
        raise PermissionError("read-only index")
    monkeypatch.setattr(discovery, "atomic_write_json", denied)
    # Discovery does not approve failed/future data: return the unchanged full
    # manifest so the existing baseline selector applies every original gate.
    result = discovery.full_manifests_desc(tmp_path)
    assert result[0][0]["status"] == "failed"
    assert result[0][0]["started_at"] == "2099-01-01"


def test_malformed_entry_is_reloaded(tmp_path):
    path = write(tmp_path, "full")
    cache = {"schema": discovery.SCHEMA, "entries": {
        "2026/full/run.json": {"signature": discovery._signature(path), "mode": []},
    }}
    (tmp_path / ".run-mode-discovery.json").write_text(json.dumps(cache), encoding="utf-8")
    assert discovery.full_manifests_desc(tmp_path)[0][0]["run_id"] == "full"


def test_file_replacement_during_read_is_not_negative_cached(tmp_path, monkeypatch):
    target = write(tmp_path, "changing", "overlay_only")
    original = Path.read_text
    changed = False
    def replace_after_read(path, *args, **kwargs):
        nonlocal changed
        value = original(path, *args, **kwargs)
        if path == target and not changed:
            changed = True
            write(tmp_path, "changing", "full", revision="new-completion")
        return value
    monkeypatch.setattr(Path, "read_text", replace_after_read)
    assert discovery.full_manifests_desc(tmp_path) == []
    assert discovery.full_manifests_desc(tmp_path)[0][0]["revision"] == "new-completion"


def test_legacy_missing_mode_and_empty_archive(tmp_path):
    assert discovery.full_manifests_desc(tmp_path) == []
    path = write(tmp_path, "legacy")
    path.write_text('{"run_id":"legacy"}', encoding="utf-8")
    assert discovery.full_manifests_desc(tmp_path)[0][0]["run_id"] == "legacy"


@pytest.mark.parametrize("existing_index", [False, True])
def test_read_only_discovery_preserves_index_and_finds_new_full(tmp_path, monkeypatch, existing_index):
    write(tmp_path, "01-full")
    write(tmp_path, "02-changing", "overlay_only")
    if existing_index:
        discovery.full_manifests_desc(tmp_path)
    write(tmp_path, "02-changing", "full", revision="completed")
    write(tmp_path, "03-overlay", "overlay_only")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    monkeypatch.setattr(discovery, "atomic_write_json", lambda *a, **k: pytest.fail("read-only cache"))
    results = discovery.full_manifests_desc(tmp_path, write_index=False)
    assert [m["run_id"] for m, _ in results] == ["02-changing", "01-full"]
    assert results[0][0]["revision"] == "completed"
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_multi_batch_reads_keep_logical_paths_and_rediscover_an_older_correction(tmp_path):
    archive = tmp_path / "archive"
    bridge = tmp_path / "bridge"
    bridge.mkdir()
    logical_archive = bridge / ".." / "archive"
    old = write(archive, "01-old", "overlay_only")
    for number in range(2, 37):
        write(archive, f"{number:02}-full")
    before = discovery.full_manifests_desc(logical_archive)
    assert [row["run_id"] for row, _ in before] == [f"{number:02}-full" for number in range(36, 1, -1)]
    corrected = old.with_name("replacement.json")
    corrected.write_text(json.dumps({"run_id": "01-old", "settings": {"run_mode": "full"}}), encoding="utf-8")
    corrected.replace(old)
    after = discovery.full_manifests_desc(logical_archive, write_index=False)
    assert after[:-1] == before
    assert after[-1][0]["run_id"] == "01-old"
    assert after[-1][1] == logical_archive / "runs/2026/01-old"


def test_settled_overlay_entries_are_not_stat_checked_again_but_recent_and_stale_ones_are(tmp_path, monkeypatch):
    import time
    write(tmp_path, "01-full")
    paths = {name: write(tmp_path, name, "overlay_only") for name in ("02-old", "03-recent", "04-stale")}
    discovery.full_manifests_desc(tmp_path)
    index = tmp_path / ".run-mode-discovery.json"
    cache = json.loads(index.read_text(encoding="utf-8"))
    now = time.time()
    entries = cache["entries"]
    entries["2026/02-old/run.json"].update(seen_at=now - 3600, verified_at=now - 60)
    entries["2026/03-recent/run.json"].update(seen_at=now - 30, verified_at=now - 30)
    entries["2026/04-stale/run.json"].update(seen_at=now - 3 * 86400, verified_at=now - 2 * 86400)
    index.write_text(json.dumps(cache), encoding="utf-8")
    stats = []
    original = discovery._signature
    monkeypatch.setattr(discovery, "_signature", lambda path: stats.append(path) or original(path))
    results = discovery.full_manifests_desc(tmp_path)
    assert [m["run_id"] for m, _ in results] == ["01-full"]
    assert paths["02-old"] not in stats
    assert paths["03-recent"] in stats and paths["04-stale"] in stats
    # Re-checked entries record the new verification time; settled ones keep theirs.
    refreshed = json.loads(index.read_text(encoding="utf-8"))["entries"]
    assert refreshed["2026/04-stale/run.json"]["verified_at"] >= now
    assert refreshed["2026/02-old/run.json"]["verified_at"] == pytest.approx(now - 60, abs=1)


def test_old_index_without_timestamps_is_stat_checked_then_upgraded(tmp_path, monkeypatch):
    path = write(tmp_path, "02-overlay", "overlay_only")
    cache = {"schema": discovery.SCHEMA, "entries": {
        "2026/02-overlay/run.json": {"signature": discovery._signature(path), "mode": "overlay_only"}}}
    (tmp_path / ".run-mode-discovery.json").write_text(json.dumps(cache), encoding="utf-8")
    reads = []
    original = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: reads.append(self) or original(self, *a, **k))
    discovery.full_manifests_desc(tmp_path)
    assert path not in reads  # unchanged signature still avoids parsing
    entry = json.loads((tmp_path / ".run-mode-discovery.json").read_text(encoding="utf-8"))["entries"]["2026/02-overlay/run.json"]
    assert entry["seen_at"] > 0 and entry["verified_at"] > 0
