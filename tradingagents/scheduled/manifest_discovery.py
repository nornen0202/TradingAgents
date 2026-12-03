"""Discard unchanged overlay manifests before loading full-research candidates.

The index is only a negative discovery cache. Every returned full manifest is
read from disk again and still needs the caller's date/coverage/quality checks.
It never caches a selected source, decision, quote, or approval.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import json
import os
from pathlib import Path
import time

from tradingagents.atomic_io import atomic_write_json


SCHEMA = "tradingagents.run-mode-discovery/v1"
# A finished run's manifest is never rewritten. An overlay entry that was already
# confirmed this long ago is not stat'ed again: on the USB archive each stat is a
# seek, and thousands of old runs made every refresh wait minutes before it began.
_SETTLED_SECONDS = 15 * 60
# Every entry is still re-checked against disk at least this often; entries were
# first seen at different times, so the re-checks spread across refreshes.
_RECHECK_SECONDS = 24 * 3600
_NEGATIVE_MODES = {"overlay_only", "portfolio_only", "selective_rerun_only"}


def _signature(path: Path) -> list[int]:
    stat = path.stat()
    return [stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino]


def _number(value, default):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= time.time() - value:
        return value
    return default


def _trusted_without_stat(cached, modes, now) -> bool:
    """Old, recently re-verified negative entries need no per-file stat."""
    if not (isinstance(cached, dict) and isinstance(cached.get("mode"), str)
            and cached["mode"] in _NEGATIVE_MODES and cached["mode"] not in modes
            and isinstance(cached.get("signature"), list)):
        return False
    seen_at, verified_at = cached.get("seen_at"), cached.get("verified_at")
    return all(isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= now - value
               for value in (seen_at, verified_at)) and (
        now - seen_at >= _SETTLED_SECONDS and now - verified_at < _RECHECK_SECONDS)


def _load_index(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("schema") == SCHEMA and isinstance(payload.get("entries"), dict):
            return payload["entries"]
    except (OSError, ValueError, AttributeError):
        pass
    return {}


def _directories_desc(root):
    try:
        with os.scandir(root) as entries:
            return sorted((Path(entry.path) for entry in entries if entry.is_dir()), reverse=True)
    except (FileNotFoundError, NotADirectoryError):
        return []


def full_manifests_desc(archive_dir: Path, *, modes=None, write_index: bool = True) -> list[tuple[dict, Path]]:
    """Discover original manifests; read-only callers can suppress cache writes."""
    modes = {"full"} if modes is None else set(modes)
    runs_dir = archive_dir / "runs"
    if not runs_dir.exists():
        return []
    physical_runs = runs_dir.resolve()
    index_path = archive_dir / ".run-mode-discovery.json"
    previous = _load_index(index_path)
    current, selected = {}, []
    def inspect(directory):
        path = directory / "run.json"
        relative = path.relative_to(physical_runs)
        key = relative.as_posix()
        cached = previous.get(key)
        now = time.time()
        if _trusted_without_stat(cached, modes, now):
            return key, cached, None
        try:
            signature = _signature(path)
        except FileNotFoundError:
            return key, None, None
        if (isinstance(cached, dict) and cached.get("signature") == signature
                and isinstance(cached.get("mode"), str)
                and cached["mode"] in _NEGATIVE_MODES
                and cached["mode"] not in modes):
            return key, {**cached, "seen_at": _number(cached.get("seen_at"), now), "verified_at": now}, None
        # A malformed changed file fails just as an uncached archive scan.
        manifest = json.loads(path.read_text(encoding="utf-8"))
        mode = str((manifest.get("settings") or {}).get("run_mode") or "full").strip().lower()
        try:
            unchanged = signature == _signature(path)
        except FileNotFoundError:
            unchanged = False
        seen_at = (_number(cached.get("seen_at"), now)
                   if isinstance(cached, dict) and cached.get("signature") == signature else now)
        entry = ({"signature": signature, "mode": mode, "seen_at": seen_at, "verified_at": now}
                 if unchanged else None)
        return key, entry, (manifest, runs_dir / relative.parent) if mode in modes else None

    directories = (directory for year in _directories_desc(physical_runs) for directory in _directories_desc(year))
    workers = 8 if os.name == "nt" else 1
    # Bound Windows metadata I/O and preserve canonical result and error order.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while batch := list(islice(directories, workers * 2)):
            for key, entry, candidate in pool.map(inspect, batch):
                if entry is not None:
                    current[key] = entry
                if candidate is not None:
                    selected.append(candidate)
    if write_index and current != previous:
        try:
            # Concurrent discovery may replace this optional index; each next
            # reader enumerates and re-stats every original file regardless.
            atomic_write_json(index_path, {"schema": SCHEMA, "entries": current})
        except OSError:
            pass  # Read-only archives retain the exact uncached selection.
    return selected
