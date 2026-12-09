"""Collect and read immutable, exchange-local KIS regular-session minute bars."""

from __future__ import annotations

import argparse
from calendar import monthrange
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import time
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo
from zlib import error as ZlibError

from requests import RequestException

from tradingagents.atomic_io import atomic_write_bytes, atomic_write_json, interprocess_file_lock
from tradingagents.charting.bars import finite, instant
from tradingagents.dataflows.intraday.us_symbols import canonical_symbol, kis_symbol
from tradingagents.portfolio.kis import KisApiError, KisClient
from tradingagents.research_calendar import research_sessions


_ZONES = {"KR": ZoneInfo("Asia/Seoul"), "US": ZoneInfo("America/New_York")}
_BENCHMARKS = {"KR": "069500", "US": "SPY"}
_CLOCK_FIELDS = {"KR": ("stck_bsop_date", "stck_cntg_hour"), "US": ("xymd", "xhms")}
_PRICE_FIELDS = {
    "KR": ("stck_oprc", "stck_hgpr", "stck_lwpr", "stck_prpr", "cntg_vol"),
    "US": ("open", "high", "low", "last", "evol"),
}
_ONE_MINUTE = timedelta(minutes=1)
_PAGE_SIZE = 120
_MAX_US_PAGES = 512
_REQUEST_INTERVAL_SECONDS = 1.05
_INCOMPLETE = {"cursor_stalled", "page_limit"}


@dataclass(frozen=True)
class MinuteBar:
    """A 1-minute KIS candle with an exchange-local timestamp and UTC ingestion time."""

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    source: str
    fetched_at: datetime


class MinuteStoreIntegrityError(ValueError):
    """A published gzip file has a missing or invalid checksum or bar record."""


def _ticker(market: str, value: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"Invalid {market} ticker {value!r}.")
    if market == "KR":
        match = re.fullmatch(r"A?([0-9][0-9A-Z]{5})(?:\.(?:KS|KQ))?", value.strip().upper())
        if match:
            return match[1]
    elif market == "US":
        symbol = canonical_symbol(value)
        stem = symbol.split(".")[0]
        if (re.fullmatch(r"[A-Z][A-Z0-9.-]{0,19}", symbol) and ".." not in symbol and not symbol.endswith(".")
                and stem not in {"CON", "PRN", "AUX", "NUL"} and not re.fullmatch(r"(?:COM|LPT)[1-9]", stem)):
            return symbol
    raise ValueError(f"Invalid {market} ticker {value!r}.")


def _day(value: date | str) -> date:
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return date.fromisoformat(value)
    raise ValueError("Use YYYY-MM-DD for the exchange-local session date.")


def _inside(root: Path, path: Path) -> Path:
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Path is outside its root: {path}")
    return path


def _native_path(path: Path) -> Path:
    # The checksum and atomic temporary sibling can push an otherwise usable
    # output path past Win32 MAX_PATH on hosts without long paths enabled.
    value = str(path)
    if os.name != "nt" or value.startswith("\\\\?\\"):
        return path
    if value.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + value[2:])
    return Path("\\\\?\\" + value)


def _bar_path(root: Path, market: str, ticker: str, day: date) -> Path:
    return _inside(root, root / market / day.isoformat() / f"{ticker}.jsonl.gz")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sidecar(path: Path, suffix: str) -> Path:
    return path.with_name(path.name + suffix)


def _ohlcv(raw: Any) -> tuple[float, float, float, float, int] | None:
    opening, high, low, close, volume = (finite(value) for value in raw)
    if opening is None or high is None or low is None or close is None or volume is None:
        return None
    if low <= 0 or low > min(opening, close) or high < max(opening, close) or volume < 0 or not volume.is_integer():
        return None
    return opening, high, low, close, int(volume)


def _bar_values(bar: MinuteBar) -> tuple[float, float, float, float, int]:
    return bar.open, bar.high, bar.low, bar.close, bar.volume


def _bar_rows(bars: list[MinuteBar], *, include_fetched_at: bool) -> bytes:
    lines = []
    for bar in bars:
        row = dict(zip(("open", "high", "low", "close", "volume"), _bar_values(bar)))
        row.update(timestamp=bar.timestamp.isoformat(), source=bar.source)
        if include_fetched_at:
            row["fetched_at"] = bar.fetched_at.isoformat()
        lines.append(_json_bytes(row) + b"\n")
    return b"".join(lines)


def _read_bars(path: Path, market: str, day: date) -> list[MinuteBar]:
    try:
        compressed = path.read_bytes()
        digest = _sidecar(path, ".sha256").read_text(encoding="ascii").strip()
        if digest != _sha(compressed):
            raise ValueError("SHA-256 mismatch")
        bars: list[MinuteBar] = []
        for line in gzip.decompress(compressed).splitlines():
            row = json.loads(line)
            stamp, fetched = instant(row["timestamp"]), instant(row["fetched_at"])
            values = _ohlcv(row[key] for key in ("open", "high", "low", "close", "volume"))
            source = row["source"]
            if (stamp is None or stamp.date() != day
                    or stamp.utcoffset() != stamp.astimezone(_ZONES[market]).utcoffset()
                    or fetched is None or stamp + _ONE_MINUTE > fetched or values is None
                    or not isinstance(source, str) or not source
                    or (bars and stamp <= bars[-1].timestamp)):
                raise ValueError("Invalid bar date, order, ingestion time or OHLCV")
            bars.append(MinuteBar(stamp.astimezone(_ZONES[market]), *values, source, fetched.astimezone(timezone.utc)))
        if not bars:
            raise ValueError("Empty published bar file")
        return bars
    except (OSError, EOFError, TypeError, ValueError, KeyError, ZlibError) as exc:
        raise MinuteStoreIntegrityError(f"Cannot verify {path}: {exc}") from exc


def load_minute_bars(root: str | Path, market: str, ticker: str, day: date | str) -> list[MinuteBar]:
    """Load the canonical 1-minute OHLCV series in ascending timestamp order.

    Market is ``KR`` or ``US`` and day is an exchange-local date or YYYY-MM-DD.
    KR tickers accept a six-character KRX code, an optional A prefix and an
    optional .KS/.KQ suffix. US tickers use their uppercase canonical spelling.
    ``timestamp`` is the KIS candle's local minute label in Asia/Seoul or
    America/New_York. The store treats it as the start for completion checks
    (``timestamp + 1 minute``) and retains labels equal to the session close.
    ``fetched_at`` is an aware UTC datetime.
    A missing series returns []. A published series with failed verification
    raises MinuteStoreIntegrityError. Conflicts are excluded from this API.
    The caller applies its decision and evaluation cutoffs to the loaded bars.
    """
    if market not in _ZONES:
        raise ValueError("Market must be KR or US.")
    day = _day(day)
    path = _bar_path(_native_path(Path(root).resolve()), market, _ticker(market, ticker), day)
    return _read_bars(path, market, day) if path.exists() else []


def _publish(root: Path, market: str, ticker: str, day: date, bars: list[MinuteBar], note: dict) -> dict:
    root = _native_path(root)
    path = _bar_path(root, market, ticker, day)
    content = _bar_rows(bars, include_fetched_at=False)
    with interprocess_file_lock(path.parent / ".minute-store.lock"):
        status = "written"
        if path.exists():
            current = _read_bars(path, market, day)
            if content == _bar_rows(current, include_fetched_at=False):
                return {"status": "unchanged", "path": path.relative_to(root).as_posix()}
            status = "conflict"
            path = path.with_name(f"{ticker}.conflict.{_sha(content)}.jsonl.gz")
            _inside(root, path)
            if path.exists():
                if content != _bar_rows(_read_bars(path, market, day), include_fetched_at=False):
                    raise MinuteStoreIntegrityError(f"Content does not match conflict path: {path}")
                return {"status": status, "path": path.relative_to(root).as_posix()}

        compressed = gzip.compress(_bar_rows(bars, include_fetched_at=True), mtime=0)
        digest = _sha(compressed)
        result = {"status": status, "path": path.relative_to(root).as_posix()}
        # The gzip file marks publication. Interrupted writes before that point
        # leave no visible series and can stage the sidecars again on retry.
        atomic_write_bytes(_sidecar(path, ".sha256"), (digest + "\n").encode("ascii"))
        atomic_write_json(_sidecar(path, ".note.json"), {**note, **result, "gzip_sha256": digest})
        atomic_write_bytes(path, compressed)
        return result


def _clock(row: dict, market: str) -> datetime | None:
    date_key, time_key = _CLOCK_FIELDS[market]
    day, clock = str(row.get(date_key) or ""), str(row.get(time_key) or "")
    if not re.fullmatch(r"[0-9]{8}", day) or not re.fullmatch(r"[0-9]{6}", clock):
        return None
    try:
        return datetime.strptime(day + clock, "%Y%m%d%H%M%S").replace(tzinfo=_ZONES[market])
    except ValueError:
        return None


def _lower_keys(row: Any) -> dict:
    return {str(key).lower(): value for key, value in row.items()} if isinstance(row, dict) else {}


def _normalize(pages: list[list], market: str, sessions: dict, source: str, fetched: datetime) -> tuple[dict, dict]:
    selected: dict[datetime, MinuteBar] = {}
    conflicts: set[datetime] = set()
    rejected: Counter = Counter()
    for page in pages:
        for raw in page:
            row = _lower_keys(raw)
            stamp = _clock(row, market)
            if stamp is None:
                rejected["missing_or_invalid_time"] += 1
                continue
            if stamp + _ONE_MINUTE > fetched:
                rejected["future_or_unfinished"] += 1
                continue
            bounds = sessions.get(stamp.date())
            if bounds is None:
                rejected["outside_requested_dates"] += 1
                continue
            if not bounds[0] <= stamp <= bounds[1]:
                rejected["outside_regular_session"] += 1
                continue
            values = _ohlcv(row.get(key) for key in _PRICE_FIELDS[market])
            if values is None:
                rejected["invalid_ohlcv"] += 1
                continue
            previous = selected.get(stamp)
            if stamp in conflicts:
                rejected["conflicting_timestamp"] += 1
            elif previous is None:
                selected[stamp] = MinuteBar(stamp, *values, source, fetched)
            elif _bar_values(previous) == values:
                rejected["duplicate_timestamp"] += 1
            else:
                del selected[stamp]
                conflicts.add(stamp)
                rejected["conflicting_timestamp"] += 2

    bars: dict[date, list[MinuteBar]] = defaultdict(list)
    for stamp in sorted(selected):
        bars[stamp.date()].append(selected[stamp])
    return dict(bars), dict(rejected)


def _page(payload: dict) -> list:
    rows = payload.get("output2")
    if rows is None:
        return []
    if not isinstance(rows, list):
        raise KisApiError("KIS minute chart output2 must be an array.")
    return rows


def _page_times(rows: list, market: str, cursor: datetime) -> list[datetime]:
    return [stamp for row in rows if (stamp := _clock(_lower_keys(row), market)) is not None and stamp <= cursor]


def _domestic_pages(client: KisClient, ticker: str, bounds: tuple[datetime, datetime]) -> tuple[list[list], str]:
    opening, cursor = bounds
    pages = []
    for _ in range(10):
        payload, headers = client.domestic_time_dailychartprice(
            ticker, day=opening.date(), input_hour=cursor.strftime("%H%M%S"),
        )
        rows = _page(payload)
        pages.append(rows)
        if not rows:
            return pages, "empty_page"
        eligible = _page_times(rows, "KR", cursor)
        times = [stamp for stamp in eligible if stamp.date() == opening.date()]
        if (times and min(times) <= opening) or (eligible and not times):
            return pages, "session_start"
        more = headers.get("tr_cont") in {"M", "F"} or len(rows) >= _PAGE_SIZE
        if not times and (more or len(pages) > 1):
            return pages, "cursor_stalled"
        if not more:
            return pages, "short_page"
        cursor = min(times) - _ONE_MINUTE
    return pages, "page_limit"


def _overseas_pages(
    client: KisClient, ticker: str, opening: datetime, now: datetime,
) -> tuple[list[list], str, str | None]:
    symbol = kis_symbol(ticker)
    exchanges = ("AMS", "NAS", "NYS") if ticker == "SPY" else ("NAS", "NYS", "AMS")
    lookup_errors = []
    for exchange in exchanges:
        try:
            payload, _ = client.overseas_time_itemchartprice(
                symbol, exchange=exchange, nmin="1", nrec=str(_PAGE_SIZE), include_previous="1",
            )
        except KisApiError as exc:
            lookup_errors.append(exc)
            continue
        rows = _page(payload)
        if rows:
            break
    else:
        if len(lookup_errors) == len(exchanges):
            raise lookup_errors[-1]
        return [[]], "empty_page", None

    cursor = now
    pages = []
    for index in range(_MAX_US_PAGES):
        pages.append(rows)
        if not rows:
            return pages, "empty_page", exchange
        times = _page_times(rows, "US", cursor)
        if not times:
            return pages, "cursor_stalled", exchange
        oldest = min(times)
        if oldest <= opening:
            return pages, "session_start", exchange
        if index + 1 == _MAX_US_PAGES:
            break
        cursor = oldest - _ONE_MINUTE
        payload, _ = client.overseas_time_itemchartprice(
            symbol, exchange=exchange, nmin="1", nrec=str(_PAGE_SIZE), include_previous="1",
            next_flag="1", keyb=cursor.strftime("%Y%m%d%H%M%S"),
        )
        rows = _page(payload)
    return pages, "page_limit", exchange


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _lookback_start(day: date, days: int) -> date:
    return date.fromordinal(max(1, day.toordinal() - days + 1))


def _retention_start(market: str, today: date) -> date:
    months = today.year * 12 + today.month - 1 - (12 if market == "KR" else 1)
    year, month = divmod(months, 12)
    return date(year, month + 1, min(today.day, monthrange(year, month + 1)[1]))


def _sessions(market: str, first: date, last: date, now: datetime) -> dict[date, tuple[datetime, datetime]]:
    zone = _ZONES[market]
    return {day: (opening.astimezone(zone), close.astimezone(zone))
            for day, opening, close in reversed(research_sessions(market, first, last))
            if close + _ONE_MINUTE <= now}


_ACCEPTED_RUN_STATUS = frozenset({"success", "partial_failure", "partial", "degraded"})
_SCAN_CACHE_SCHEMA = "tradingagents.minute-scan-cache/v1"
_SCAN_CACHE_DAYS = 30


def _file_stamp(path: Path) -> tuple[int, int] | None:
    """(mtime_ns, size) of a regular file, or None when it is absent or not a regular file."""
    try:
        info = path.stat()
    except OSError:
        return None
    return (info.st_mtime_ns, info.st_size) if stat.S_ISREG(info.st_mode) else None


def _scan_entry_is_valid(entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    # Every key must be present; only its value may be null. A missing key would later raise KeyError.
    def integer(key: str, *, nullable: bool = False) -> bool:
        if key not in entry:
            return False
        value = entry[key]
        return (value is None and nullable) or (type(value) is int)
    def text(key: str, *, nullable: bool = False) -> bool:
        if key not in entry:
            return False
        value = entry[key]
        return (value is None and nullable) or isinstance(value, str)
    if not (integer("manifest_mtime_ns") and integer("manifest_size") and text("market", nullable=True)
            and text("status") and text("finished_at", nullable=True) and text("manifest_sha256")
            and type(entry.get("candidates_checked")) is bool):
        return False
    if not entry["candidates_checked"]:
        return True
    return (integer("candidates_mtime_ns", nullable=True) and integer("candidates_size", nullable=True)
            and "has_candidates" in entry and type(entry["has_candidates"]) is bool
            and "symbols" in entry and isinstance(entry["symbols"], list)
            and text("candidates_sha256", nullable=True))


def _load_scan_cache(path: Path | None) -> dict[str, dict]:
    # The cache only accelerates the scan: any unreadable or malformed content is treated as empty.
    if path is None:
        return {}
    try:
        payload = _archive_object(path.read_bytes())
    except OSError:
        return {}
    runs = payload.get("runs") if payload.get("schema") == _SCAN_CACHE_SCHEMA else None
    if not isinstance(runs, dict):
        return {}
    return {name: entry for name, entry in runs.items() if isinstance(name, str) and _scan_entry_is_valid(entry)}


def _prune_scan_cache(entries: dict[str, dict], now: datetime) -> dict[str, dict]:
    # Age a run by the UTC date in its directory name; names without one age by manifest mtime.
    cutoff = now.astimezone(timezone.utc).date() - timedelta(days=_SCAN_CACHE_DAYS)

    def recent(name: str, entry: dict) -> bool:
        if re.fullmatch(r"[0-9]{8}", name[:8]):
            return name[:8] >= cutoff.strftime("%Y%m%d")
        return entry["manifest_mtime_ns"] >= datetime.combine(cutoff, datetime.min.time(), timezone.utc).timestamp() * 1e9

    return {name: entry for name, entry in entries.items() if recent(name, entry)}


def _store_scan_cache(path: Path, loaded: dict[str, dict], refreshed: dict[str, dict], now: datetime) -> None:
    # Best effort: a cache that cannot be written must not fail a collection.
    try:
        with interprocess_file_lock(path.with_suffix(".lock")):
            merged = _prune_scan_cache({**_load_scan_cache(path), **refreshed}, now)
            if merged != loaded:
                atomic_write_json(path, {"schema": _SCAN_CACHE_SCHEMA, "runs": merged}, indent=None)
    except (OSError, TimeoutError):
        pass


def _manifest_facts(raw: bytes, stamp: tuple[int, int]) -> dict:
    manifest = _archive_object(raw)
    settings = manifest.get("settings")
    finished = instant(manifest.get("finished_at"))
    return {
        "manifest_mtime_ns": stamp[0], "manifest_size": stamp[1], "manifest_sha256": _sha(raw),
        "market": str(settings.get("market")).upper() if isinstance(settings, dict) else None,
        "status": str(manifest.get("status")).lower(),
        "finished_at": finished.isoformat() if finished is not None else None,
        "candidates_checked": False,
    }


def _candidate_facts(entry: dict, stamp: tuple[int, int] | None, raw: bytes | None) -> dict:
    facts = {**entry, "candidates_checked": True, "candidates_mtime_ns": stamp[0] if stamp else None,
             "candidates_size": stamp[1] if stamp else None, "has_candidates": False, "symbols": [],
             "candidates_sha256": None}
    if raw is not None:
        candidates = _archive_object(raw).get("candidates")
        if isinstance(candidates, list):
            facts.update(has_candidates=True, candidates_sha256=_sha(raw), symbols=[
                row.get("canonical_ticker") or row.get("broker_symbol") or row.get("ticker")
                for row in candidates if isinstance(row, dict)])
    return facts


def _candidate_runs(
    archive: Path, market: str, first: date, last: date, now: datetime,
    cache_path: Path | None = None, scan: dict | None = None,
) -> list[tuple]:
    started = time.monotonic()
    runs = _inside(archive, archive / "runs")
    seen = hits = 0
    found = []
    refreshed: dict[str, dict] = {}
    if cache_path is not None and cache_path.resolve().is_relative_to(archive):
        raise ValueError("Use a state directory outside the read-only archive.")
    loaded = _load_scan_cache(cache_path)
    if runs.is_dir():
        # Directory clocks identify possible matches. The manifest's finished_at
        # controls inclusion across midnight and across UTC/local date differences.
        # A run directory is stamped with its UTC start; it finishes hours later, not days.
        first_hint, last_hint = _lookback_start(first, 3), last + timedelta(days=2)
        lower_hint, upper_hint = first_hint.strftime("%Y%m%d"), last_hint.strftime("%Y%m%d")
        search_roots = [runs, *(runs / str(year) for year in range(first_hint.year, last_hint.year + 1))]
        for folder in search_roots:
            if not _inside(archive, folder).is_dir():
                continue
            for manifest_path in sorted(folder.glob("*/run.json")):
                run_dir = manifest_path.parent
                hint = run_dir.name[:8]
                if re.fullmatch(r"[0-9]{8}", hint) and not lower_hint <= hint <= upper_hint:
                    continue
                seen += 1
                read = False
                info = _inside(archive, manifest_path).stat()
                stamp = (info.st_mtime_ns, info.st_size)
                entry = loaded.get(run_dir.name)
                if entry is None or (entry["manifest_mtime_ns"], entry["manifest_size"]) != stamp:
                    entry, read = _manifest_facts(_inside(archive, manifest_path).read_bytes(), stamp), True
                if entry["market"] == market and entry["status"] in _ACCEPTED_RUN_STATUS:
                    finished = instant(entry["finished_at"])
                    if finished is not None and finished <= now:
                        local_day = finished.astimezone(_ZONES[market]).date()
                        if first <= local_day <= last:
                            candidates_path = _inside(archive, run_dir / "portfolio-private" / "portfolio_candidates.json")
                            current = _file_stamp(candidates_path)
                            if not (entry["candidates_checked"]
                                    and (entry["candidates_mtime_ns"], entry["candidates_size"]) == (current or (None, None))):
                                raw = candidates_path.read_bytes() if current is not None else None
                                entry, read = _candidate_facts(entry, current, raw), True
                            if entry["has_candidates"]:
                                found.append((local_day, entry["symbols"], {
                                    "run_id": run_dir.name, "manifest_sha256": entry["manifest_sha256"],
                                    "candidates_sha256": entry["candidates_sha256"]}))
                if read:
                    refreshed[run_dir.name] = entry
                else:
                    hits += 1
    if cache_path is not None and refreshed:
        _store_scan_cache(cache_path, loaded, refreshed, now)
    if scan is not None:
        scan.update(runs_seen=seen, cache_hits=hits, read=seen - hits, seconds=round(time.monotonic() - started, 3))
    return found


def _archive_object(raw: bytes) -> dict:
    try:
        payload = json.loads(raw)
    except ValueError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _shadow_rows(
    archive: Path, market: str, *, include_pending: bool,
) -> tuple[list[tuple], list[tuple], str]:
    path = _inside(archive, archive / "paper" / "autotrader.sqlite")
    if not path.is_file():
        return [], [], "missing"
    with path.open("rb") as stream:
        header = stream.read(20)
    # SQLite's mode=ro can still create WAL shared-memory files. The project's
    # shadow archive uses rollback journaling, which can be read without writes.
    if not header.startswith(b"SQLite format 3\0") or header[18:20] != b"\x01\x01":
        raise ValueError("Shadow input must be a SQLite snapshot using rollback journaling.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
        rows = db.execute(
            "SELECT ticker, opened_at, NULL, 1 FROM autotrader_positions WHERE market=? AND mode='shadow' AND quantity>0 "
            "UNION ALL SELECT ticker, opened_at, closed_at, 0 FROM autotrader_trades "
            "WHERE market=? AND mode='shadow' AND quantity>0",
            (market, market),
        ).fetchall()
        pending = []
        if include_pending and db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='autotrader_pending_entries'"
        ).fetchone():
            pending = db.execute(
                "SELECT ticker, created_at, updated_at, expires_at FROM autotrader_pending_entries "
                "WHERE market=? AND mode='shadow' AND status='QUEUED'",
                (market,),
            ).fetchall()
    return rows, pending, "read"


def _universe(
    archive: Path, market: str, sessions: dict, now: datetime, lookback_days: int, *, include_pending: bool,
    cache_path: Path | None = None, scan: dict | None = None,
) -> dict:
    candidates = _candidate_runs(archive, market, _lookback_start(min(sessions), lookback_days), max(sessions), now,
                                 cache_path, scan)
    positions, pending, shadow_status = _shadow_rows(archive, market, include_pending=include_pending)
    result = {}
    for day, (opening, close) in sessions.items():
        start = _lookback_start(day, lookback_days)
        chosen = [entry for entry in candidates if start <= entry[0] <= day]
        held = []
        for ticker, opened_raw, closed_raw, is_open in positions:
            opened, closed = instant(opened_raw), instant(closed_raw)
            if (opened is not None and opened <= close
                    and (is_open or (closed is not None and max(opened, opening) <= closed <= now))):
                held.append(ticker)
        queued = []
        for ticker, created_raw, updated_raw, expires_raw in pending:
            created, updated, expires = map(instant, (created_raw, updated_raw, expires_raw))
            if (created is not None and updated is not None and expires is not None
                    and created <= updated <= now < expires and updated.astimezone(_ZONES[market]).date() <= day):
                queued.append(ticker)
        tickers = {_BENCHMARKS[market]}
        invalid = 0
        for ticker in [*held, *queued, *(ticker for _, entries, _ in chosen for ticker in entries)]:
            try:
                tickers.add(_ticker(market, ticker))
            except ValueError:
                invalid += 1
        result[day] = {
            "tickers": sorted(tickers), "candidate_inputs": [row[2] for row in chosen],
            "shadow_input_sha256": _sha(_json_bytes(sorted(held, key=str))), "shadow_status": shadow_status,
            "invalid_tickers": invalid,
        }
        if include_pending:
            result[day]["shadow_pending_sha256"] = _sha(_json_bytes(sorted(queued, key=str)))
    return result


def _code_revision() -> dict:
    repo = Path(__file__).resolve().parents[2]
    head = os.getenv("TRADINGAGENTS_SOURCE_SHA") or "unknown"
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, stderr=subprocess.DEVNULL,
                                       text=True, timeout=5).strip()
        status = subprocess.check_output(
            ["git", "--no-optional-locks", "status", "--porcelain", "--untracked-files=normal"],
            cwd=repo, stderr=subprocess.DEVNULL, timeout=5,
        )
        return {"head": head, "dirty": bool(status)}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"head": head, "dirty": None, "reason": type(exc).__name__}


def _collect(args: argparse.Namespace) -> int:
    now = _now()
    market, last = args.market, args.date
    local_today = now.astimezone(_ZONES[market]).date()
    if last > local_today:
        raise ValueError("Requested date is in the future in the exchange timezone.")
    root = args.root.resolve()
    archive = (args.from_archive or Path(os.getenv("TRADINGAGENTS_ARCHIVE_DIR") or "archive")).resolve()
    if root.is_relative_to(archive) or archive.is_relative_to(root):
        raise ValueError("Use an output root outside the read-only archive.")
    receipt_path = args.state_dir / "health" / "minute-collection.json" if args.state_dir else None
    if receipt_path is not None:
        for path in (receipt_path, receipt_path.with_suffix(".lock")):
            if path.resolve().is_relative_to(archive):
                raise ValueError("Use a state directory outside the read-only archive.")
        for path in (receipt_path.with_name("minute-scan-cache.json"), receipt_path.with_name("minute-scan-cache.lock")):
            if path.resolve().is_relative_to(archive):
                raise ValueError("Use a state directory outside the read-only archive.")

    retention = _retention_start(market, local_today)
    first = last if args.command == "collect" else retention
    if args.days is not None:
        first = max(_lookback_start(last, args.days), retention)
    if last < retention:
        first = retention
    sessions = _sessions(market, first, last, now)
    if receipt_path is None or not sessions:
        return _run_collection(args, now, root, archive, first, sessions)

    summary = {"status": "failed", "started_at": now.isoformat(), "ticker_count": 0,
               "bar_count": 0, "failed_tickers": []}
    try:
        return _run_collection(args, now, root, archive, first, sessions, summary)
    except Exception as exc:
        summary["error_type"] = type(exc).__name__
        raise
    finally:
        summary["finished_at"] = _now().isoformat()
        _write_collection_summary(receipt_path, market, last, summary)


def _write_collection_summary(path: Path, market: str, day: date, summary: dict) -> None:
    schema = "tradingagents.minute-collection/v1"
    with interprocess_file_lock(path.with_suffix(".lock")):
        try:
            payload = _archive_object(path.read_bytes())
        except FileNotFoundError:
            payload = {}
        by_market = payload.get("markets") if payload.get("schema") == schema else None
        if not isinstance(by_market, dict):
            by_market = {}
        history = by_market.get(market)
        if not isinstance(history, dict):
            history = {}
        key = day.isoformat()
        prior = history.get(key)
        prior_start = instant(prior.get("started_at")) if isinstance(prior, dict) else None
        if prior_start is not None and prior_start > instant(summary["started_at"]):
            return
        history[key] = summary
        # Keep a bounded per-market history, keyed by session so retries replace a result.
        by_market[market] = dict(sorted(history.items())[-10:])
        atomic_write_json(path, {"schema": schema, "markets": by_market})


def _run_collection(
    args: argparse.Namespace, now: datetime, root: Path, archive: Path, first: date,
    sessions: dict, summary: dict | None = None,
) -> int:
    market, last = args.market, args.date
    if args.from_archive and not archive.is_dir():
        raise ValueError("Archive directory does not exist.")
    if args.tickers:
        tickers = sorted({_ticker(market, ticker) for ticker in args.tickers})
        universe = {day: {"tickers": tickers} for day in sessions}
        scan = {}
    else:
        state_dir = getattr(args, "state_dir", None)
        cache_path = state_dir / "health" / "minute-scan-cache.json" if state_dir is not None else None
        scan = {}
        universe = (_universe(archive, market, sessions, now, args.lookback_days,
                              include_pending=summary is not None, cache_path=cache_path, scan=scan)
                    if sessions else {})

    parameters = {
        "command": args.command, "market": market, "requested_date": last.isoformat(),
        "first_date": first.isoformat(), "backfill_days": args.days, "interval_minutes": 1,
        "page_size": _PAGE_SIZE, "min_request_interval_seconds": _REQUEST_INTERVAL_SECONDS,
        "from_archive": None if args.tickers else str(archive), "lookback_days": args.lookback_days,
        "tickers": args.tickers,
    }
    revision = _code_revision()
    jobs = [(ticker, [day]) for day, entry in universe.items() for ticker in entry["tickers"]]
    if market == "US":
        days_by_ticker = defaultdict(list)
        for ticker, days in jobs:
            days_by_ticker[ticker].extend(days)
        jobs = list(days_by_ticker.items())
    fetches = []
    if summary is not None:
        summary.update(ticker_count=len(jobs), failed_tickers=sorted(ticker for ticker, _ in jobs))
    if jobs:
        client = KisClient.from_api_keys(environment="real", min_request_interval_seconds=_REQUEST_INTERVAL_SECONDS)
    for ticker, days in jobs:
        entry = {"ticker": ticker, "dates": [day.isoformat() for day in days], "outputs": []}
        fetches.append(entry)
        try:
            exchange = None
            if market == "KR":
                pages, stop = _domestic_pages(client, ticker, sessions[days[0]])
                source = "kis:FHKST03010230"
            else:
                pages, stop, exchange = _overseas_pages(client, ticker, sessions[min(days)][0], now)
                source = f"kis:HHDFS76950200:{exchange}" if exchange else "kis:HHDFS76950200"
            fetched = _now()
            bars, rejected = _normalize(pages, market, {day: sessions[day] for day in days}, source, fetched)
            entry.update(source=source, pages=len(pages), stop=stop, rejected=rejected,
                         fetched_at=fetched.isoformat(), page_rows_sha256=_sha(_json_bytes(pages)))
            if stop in _INCOMPLETE:
                entry["error"] = "Pagination did not establish an end of the requested series."
                continue
            for day in days:
                series = bars.get(day)
                output = {"day": day.isoformat(), "bars": len(series or []), "status": "empty"}
                if series:
                    opening, close = sessions[day]
                    note = {
                        "code_revision": revision,
                        "parameters": {**parameters, "ticker": ticker, "day": day.isoformat(), "exchange": exchange,
                                       "session_open": opening.isoformat(), "session_close": close.isoformat()},
                        "input_sha256": {"page_rows": entry["page_rows_sha256"],
                                         "universe": _sha(_json_bytes(universe[day]))},
                        "rejected": rejected, "bars": len(series), "fetched_at": entry["fetched_at"],
                    }
                    output.update(_publish(root, market, ticker, day, series, note))
                entry["outputs"].append(output)
        except (KisApiError, RequestException, OSError, ValueError) as exc:
            entry["error"] = str(exc)

    note_path = root / "_notes" / f"{market}-{last}-{uuid4().hex}.json"
    errors = sum("error" in entry for entry in fetches)
    atomic_write_json(_inside(_native_path(root), _native_path(note_path)), {
        "schema": "tradingagents.minute-store-run/v1", "code_revision": revision,
        "parameters": parameters, "started_at": now.isoformat(),
        "universe": {day.isoformat(): entry for day, entry in universe.items()},
        "fetches": fetches, "errors": errors, "scan": scan or None,
        "no_sessions": None if sessions else "outside_retention" if first > last else "closed_or_unfinished",
    })
    print(json.dumps({"note": str(note_path), "sessions": len(sessions), "errors": errors}))
    if summary is not None:
        failed = []
        for entry in fetches:
            bars = sum(output["bars"] for output in entry["outputs"] if output["status"] in {"written", "unchanged"})
            summary["bar_count"] += bars
            if not bars or "error" in entry:
                failed.append(entry["ticker"])
        summary.update(status="failed" if failed else "success", failed_tickers=sorted(failed))
        return int(bool(failed))
    return int(errors > 0)


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Enter a positive integer.")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for command in ("collect", "backfill"):
        sub = subcommands.add_parser(command)
        sub.add_argument("--market", choices=tuple(_ZONES), required=True)
        sub.add_argument("--date", type=_day, required=True, help="Most recent exchange-local session date")
        sub.add_argument("--root", type=Path, required=True, help="Output directory outside the read-only archive")
        symbols = sub.add_mutually_exclusive_group()
        symbols.add_argument("--tickers", nargs="+")
        symbols.add_argument("--from-archive", type=Path)
        sub.add_argument("--lookback-days", type=_positive_int, default=5, help="Calendar days of archive candidates")
        if command == "backfill":
            sub.set_defaults(state_dir=None)
            sub.add_argument("--days", type=_positive_int, help="Calendar days to scan, capped by KIS retention")
        else:
            sub.set_defaults(days=None)
            sub.add_argument("--state-dir", type=Path,
                             help="Enable scheduled archive collection and write a session health summary")
    args = parser.parse_args(argv)
    if args.state_dir is not None and not args.from_archive:
        parser.error("--state-dir requires --from-archive")
    try:
        return _collect(args)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
