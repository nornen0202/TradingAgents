"""(1) Input-freeze check: recompute, from the live archive read-only, the input digests the original C1/C5 runs recorded.
(2) Temporal provenance of every C5 selected-lane entry: source run manifest clocks vs. the session open cutoff.

Independent re-implementation of the selection rules (no tradingagents import). Archive files are opened read-only.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import re
import sys
from zoneinfo import ZoneInfo

from _common import ARCHIVE, C1, C5, load_json, sha256_file, write_csv, write_json

KST = ZoneInfo("Asia/Seoul")
NY = ZoneInfo("America/New_York")
RUN_RE = re.compile(r"\d{8}T\d{6}_[A-Za-z0-9_-]+")


def aware(value):
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return out if out.utcoffset() is not None else None
    except (TypeError, ValueError):
        return None


def digest_c5(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def digest_c1(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str, allow_nan=False).encode()).hexdigest()


def c1_sources(market: str, start: date, end: date, cutoff: datetime):
    root = (ARCHIVE / "runs").resolve()
    first, last = start - timedelta(days=7), end + timedelta(days=2)
    out = []
    for folder in [root, *(root / str(y) for y in range(first.year, last.year + 1))]:
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            name = path.name
            if not (RUN_RE.fullmatch(name) and first.strftime("%Y%m%d") <= name[:8] <= last.strftime("%Y%m%d")):
                continue
            if "overlay" in name.lower():
                continue
            try:
                raw = (path / "run.json").read_bytes()
                manifest = json.loads(raw)
            except (OSError, ValueError):
                continue
            if not isinstance(manifest, dict) or not manifest:
                continue
            settings = manifest.get("settings") or {}
            if (settings.get("run_mode") or manifest.get("run_mode")) == "overlay_only":
                continue
            if str(settings.get("market") or "").upper() != market:
                continue
            s, e = aware(manifest.get("started_at")), aware(manifest.get("finished_at"))
            if (manifest.get("run_id") != name or s is None or e is None or not s <= e <= cutoff
                    or manifest.get("status") not in {"success", "partial_failure", "partial", "degraded"}):
                continue
            out.append({"run_id": name, "market": market, "manifest_sha256": hashlib.sha256(raw).hexdigest()})
    return out


def c5_inputs(market: str, start: date, end: date, before: datetime):
    runs_root = ARCHIVE / "runs"
    receipts, manifests = [], []
    for manifest_path in sorted(runs_root.glob("*/*/run.json")):
        run_dir = manifest_path.parent
        cand = run_dir / "portfolio-private" / "portfolio_candidates.json"
        try:
            raw = manifest_path.read_bytes()
            manifest = json.loads(raw)
        except (OSError, ValueError):
            continue
        settings = manifest.get("settings") if isinstance(manifest, dict) else None
        if not isinstance(settings, dict) or str(settings.get("market") or "").upper() != market:
            continue
        try:
            finished = datetime.fromisoformat(str(manifest.get("finished_at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if finished.tzinfo is None or finished >= before:
            continue
        if not start - timedelta(days=3) <= finished.astimezone(KST).date() <= end:
            continue
        b, e = aware(manifest.get("started_at")), aware(manifest.get("finished_at"))
        if (manifest.get("run_id") == run_dir.name and b is not None and e is not None and b <= e
                and manifest.get("status") in ("success", "partial_failure", "partial", "degraded")):
            manifests.append((e.isoformat(), run_dir.name, hashlib.sha256(raw).hexdigest()))
        if cand.is_file():
            receipts.append({"run_id": manifest.get("run_id") or run_dir.name, "finished_at": finished.isoformat(),
                             "status": manifest.get("status"), "manifest_sha256": hashlib.sha256(raw).hexdigest(),
                             "candidates_sha256": hashlib.sha256(cand.read_bytes()).hexdigest()})
    return receipts, manifests


def find_run(run_id: str):
    hits = list((ARCHIVE / "runs").glob(f"*/{run_id}/run.json"))
    return hits[0] if len(hits) == 1 else None


def main() -> int:
    freeze = []
    for market in ("KR", "US"):
        data = load_json(C1[market])
        p = data["parameters"]
        src = c1_sources(market, date.fromisoformat(p["start"]), date.fromisoformat(p["end"]), aware(p["as_of"]))
        got = digest_c1(src)
        claimed = data["input_hashes"]["archive_manifests_sha256"]
        stored_ids = [row["run_id"] for row in data["archive_inputs"]]
        freeze.append({"check": f"C1_{market} archive_manifests_sha256", "claimed_in_result": claimed, "recomputed": got,
                       "runs_recomputed": len(src), "runs_in_result": len(stored_ids),
                       "same_run_list": [r["run_id"] for r in src] == stored_ids,
                       "status": "PASS" if got == claimed else "FAIL",
                       "method": "independent reimplementation of _judgments source selection; live archive read-only"})
    c5 = load_json(C5)
    p = c5["parameters"]
    receipts, manifests = c5_inputs("KR", date.fromisoformat(p["train_start"]), date.fromisoformat(p["evaluation_end"]),
                                    aware(p["as_of"]) + timedelta(microseconds=1))
    for name, value, claimed in (
        ("C5 replay_sources_sha256", digest_c5(receipts), c5["input_hashes"]["replay_sources_sha256"]),
        ("C5 archive_manifest_sha256", digest_c5(manifests), c5["input_hashes"]["archive_manifest_sha256"]),
    ):
        freeze.append({"check": name, "claimed_in_result": claimed, "recomputed": value,
                       "runs_recomputed": len(receipts) if "replay" in name else len(manifests), "runs_in_result": None,
                       "same_run_list": None, "status": "PASS" if value == claimed else "FAIL",
                       "method": "independent reimplementation of _copy_runs/_ArchiveInventory.observe; live archive read-only"})

    # ------------------------------------------------------------------ temporal provenance
    ev = c5["evaluation"]
    lane = next(l for l in ev["lanes"] if l["key"] == ev["selected"])
    rows = []
    for kind, items in (("closed", lane["trades"]), ("open", lane["open_positions"])):
        for t in items:
            run_id = t["source_run_id"]
            opened = aware(t["opened_at"])
            day = opened.astimezone(KST).date()
            id_local = datetime.strptime(run_id[:15], "%Y%m%dT%H%M%S").replace(tzinfo=KST)
            path = find_run(run_id)
            manifest, sha = {}, None
            if path is not None:
                raw = path.read_bytes()
                sha = hashlib.sha256(raw).hexdigest()
                manifest = json.loads(raw)
            settings = manifest.get("settings") or {}
            started, finished = aware(manifest.get("started_at")), aware(manifest.get("finished_at"))
            # KRX regular session open on the entry day: 09:00 KST, except the CSAT day (10:00 KST).
            open_hour = 10 if day == date(2026, 11, 19) else 9
            session_open = datetime(day.year, day.month, day.day, open_hour, 0, tzinfo=KST)
            cutoff = session_open - timedelta(microseconds=1)
            tick = row_finished = None
            for r in manifest.get("tickers") or []:
                if isinstance(r, dict) and str(r.get("ticker", "")).upper().startswith(t["ticker"][:6]):
                    tick = r
                    row_finished = aware(r.get("finished_at"))
            checked = aware(t["entry_execution"]["checked_at"])
            parent = manifest.get("overlay_source_run_id")
            causal_report = finished is not None and finished <= cutoff
            id_started_match = started is not None and abs((started - id_local).total_seconds()) < 1
            phase = opened.astimezone(KST).strftime("%H:%M")
            rows.append({
                "dataset": "historical_research_C5_eval", "lane": ev["selected"], "status": kind, "ticker": t["ticker"],
                "entry_session": day.isoformat(), "opened_at_utc": opened.astimezone(timezone.utc).isoformat(),
                "opened_at_kst": opened.astimezone(KST).isoformat(), "entry_tick_kst": phase,
                "checked_at": t["entry_execution"]["checked_at"], "checked_equals_fill": checked == opened,
                "price_evidence": t["entry_execution"]["price_evidence"],
                "source_run_id": run_id, "run_id_clock_as_kst": id_local.isoformat(),
                "run_id_clock_in_utc": id_local.astimezone(timezone.utc).isoformat(),
                "manifest_path": str(path) if path else None, "manifest_sha256": sha,
                "manifest_timezone_setting": settings.get("timezone"), "run_mode": settings.get("run_mode") or manifest.get("run_mode"),
                "manifest_status": manifest.get("status"),
                "manifest_started_at": manifest.get("started_at"), "manifest_finished_at": manifest.get("finished_at"),
                "run_id_matches_started_at_in_KST": id_started_match,
                "ticker_row_finished_at": tick.get("finished_at") if tick else None,
                "ticker_row_status": tick.get("status") if tick else None,
                "overlay_source_run_id": parent,
                "session_open_kst": session_open.isoformat(), "preopen_cutoff": cutoff.isoformat(),
                "report_finished_before_open": causal_report,
                "ticker_row_finished_before_open": (row_finished <= cutoff) if row_finished else None,
                "entry_after_report": (finished is not None and finished < opened),
                "observation_contract": ("DAILY_FALLBACK same-bar check/fill (approximation); close-tick entry uses the daily close "
                                         "at 15:29 KST, before the 15:30 close is observable" if phase == "15:29" else
                                         "DAILY_FALLBACK open+1m at daily open (approximation)" if phase in ("09:01", "10:01") else "other"),
                "verdict": ("PASS" if causal_report and kind and id_started_match else
                            "TEMPORAL_PROVENANCE_UNVERIFIED" if path is None else "FAIL"),
            })
    a1 = [r for r in rows if r["ticker"] in ("003230.KS", "033780.KS") and r["source_run_id"] in (
        "20261127T045657_local-scheduler-kr-full", "20261130T045635_local-scheduler-kr-full")]
    write_csv("temporal_provenance.csv", rows)
    write_json("input_freeze_check.json", {"checks": freeze, "a1_rows": a1})
    print(json.dumps(freeze, indent=1))
    for r in rows:
        print(r["ticker"], r["entry_session"], r["entry_tick_kst"], r["source_run_id"][:15], r["manifest_timezone_setting"],
              r["manifest_started_at"], r["manifest_finished_at"], r["ticker_row_finished_at"], r["run_mode"],
              r["overlay_source_run_id"], r["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
