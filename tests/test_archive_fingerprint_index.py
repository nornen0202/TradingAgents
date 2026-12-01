"""R11: an unchanged archive must not be re-read in full to decide whether to publish."""
import json
import os
from pathlib import Path

import pytest

from tradingagents import local_automation as local


@pytest.fixture
def archive(tmp_path, monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_PRISM_TELEGRAM_ARCHIVE_DIR", raising=False)
    monkeypatch.delenv("TRADINGAGENTS_YOUTUBE_ARCHIVE_DIR", raising=False)
    monkeypatch.setenv("TRADINGAGENTS_SCHEDULED_CONSUMER_STATE_ROOT", str(tmp_path / "state"))
    (tmp_path / "state").mkdir()
    root = tmp_path / "archive"
    for index in range(3100):
        path = root / "runs" / "2026" / f"20260101T0000{index % 60:02d}_run-{index}" / "run.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"run_id": path.parent.name, "status": "success", "n": index}))
        old = path.stat().st_mtime - 3600  # quiet for longer than the racy window
        os.utime(path, (old, old))
    return root


class _ReadCounter:
    def __init__(self, monkeypatch):
        self.calls = []
        original = Path.read_bytes

        def counting(path):
            self.calls.append(path.name)
            return original(path)

        monkeypatch.setattr(Path, "read_bytes", counting)

    def manifests(self):
        return sum(1 for name in self.calls if name == "run.json")


def test_unchanged_publish_does_not_read_all_manifests(archive, monkeypatch):
    first = local.archive_fingerprint(archive)
    counter = _ReadCounter(monkeypatch)
    assert local.archive_fingerprint(archive) == first
    assert counter.manifests() == 0


def test_one_changed_report_rereads_only_that_manifest(archive, monkeypatch):
    first = local.archive_fingerprint(archive)
    changed = next((archive / "runs/2026").glob("*_run-7/run.json"))
    changed.write_text(json.dumps({"run_id": changed.parent.name, "status": "success", "n": "edited"}))
    old = changed.stat().st_mtime - 3600
    os.utime(changed, (old, old))
    counter = _ReadCounter(monkeypatch)
    second = local.archive_fingerprint(archive)
    assert second != first
    assert counter.manifests() == 1
    assert local.archive_fingerprint(archive) == second


def test_fingerprint_matches_a_cold_computation(archive, monkeypatch, tmp_path):
    warm = local.archive_fingerprint(archive)
    local.archive_fingerprint(archive)
    (tmp_path / "state" / "archive-fingerprint-index.json").unlink()
    assert local.archive_fingerprint(archive) == warm


def test_a_file_changed_in_the_same_instant_is_never_served_from_the_cache(tmp_path, monkeypatch):
    monkeypatch.delenv("TRADINGAGENTS_PRISM_TELEGRAM_ARCHIVE_DIR", raising=False)
    monkeypatch.delenv("TRADINGAGENTS_YOUTUBE_ARCHIVE_DIR", raising=False)
    monkeypatch.setenv("TRADINGAGENTS_SCHEDULED_CONSUMER_STATE_ROOT", str(tmp_path / "state"))
    (tmp_path / "state").mkdir()
    path = tmp_path / "archive/runs/2026/20260101T000000_run/run.json"
    path.parent.mkdir(parents=True)
    path.write_text('{"status": "a"}')
    first = local.archive_fingerprint(tmp_path / "archive")
    stat = path.stat()
    path.write_text('{"status": "b"}')  # same size, and the mtime is put back
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert local.archive_fingerprint(tmp_path / "archive") != first


def test_corrupt_index_is_ignored_and_rebuilt(archive, tmp_path):
    first = local.archive_fingerprint(archive)
    (tmp_path / "state" / "archive-fingerprint-index.json").write_text("{broken")
    assert local.archive_fingerprint(archive) == first
