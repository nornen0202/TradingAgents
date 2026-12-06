"""Shared helpers for the Claude independent validation scripts (offline only).

All scripts:
- refuse network access (socket.connect is replaced with a function that raises),
- read original research artifacts read-only,
- write only to OUT_DIR (a new folder under independent-audit-20261206/claude/<run-id>/).
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import socket
import sys
from decimal import Decimal, getcontext
from pathlib import Path

getcontext().prec = 50

HERE = Path(__file__).resolve().parent
OWNED = HERE.parent                      # research/independent-validation/20261206/claude
WORKTREE = OWNED.parents[3]              # repo root of the review worktree
if str(WORKTREE) not in sys.path:
    sys.path.insert(0, str(WORKTREE))

RESEARCH = Path(os.environ.get("TA_RESEARCH_ROOT", "G:/TradingAgentsData/research"))
ARCHIVE = Path(os.environ.get("TA_ARCHIVE_ROOT", "G:/TradingAgentsData/archive"))
RUN_ID = os.environ.get("CLAUDE_AUDIT_RUN_ID", "20261206T031904Z")
OUT_DIR = Path(os.environ.get(
    "CLAUDE_AUDIT_OUT", f"G:/TradingAgentsData/research/independent-audit-20261206/claude/{RUN_ID}"))

C1 = {m: RESEARCH / "signal-alpha-offline-20261203" / m / "signal_alpha.json" for m in ("KR", "US")}
C1_PRICES = {m: RESEARCH / "signal-alpha-offline-20261203" / m / "price-inputs.json" for m in ("KR", "US")}
C5 = RESEARCH / "exit-design-20261203" / "exit_design_study.json"
C3 = RESEARCH / "replay-compare-20261203" / "autotrader-replay-kr-2026-12-02-2026-12-02-compare-modes.json"
DAILY_KR = RESEARCH / "replay-inputs-20261203" / "daily-bars-kr.json"
MINUTE_ROOT = RESEARCH / "minute-bars-20261203"

# Hashes asserted by the instruction document (document claims, not our computation).
CLAIMED_SHA256 = {
    "C1_KR": "1a44a5e119696cb6653789bb2272431d1d4d71302f79e1b602ba69e113c130ea",
    "C1_US": "769078270bdf14aa9002539f87729048da27501b3b7bd74059a1919e82d0ed5b",
    "C5": "1635a80e0f9d168ffb02263e440bbac33746fe109669f0930b05869d9c7ba4c4",
    "C3": "c454c24a35d6fc3455c70df8389466801c67fd4b56d62eefa2cb8f1dff15b38f",
}


def _blocked(*_args, **_kwargs):  # pragma: no cover - defensive
    raise RuntimeError("NETWORK_BLOCKED: independent validation is offline only")


socket.socket.connect = _blocked  # type: ignore[assignment]
socket.socket.connect_ex = _blocked  # type: ignore[assignment]
socket.create_connection = _blocked  # type: ignore[assignment]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    with open(path, "rb") as fh:
        return json.loads(fh.read())


def D(value) -> Decimal:
    """Exact Decimal of a JSON number (via repr, so float binary noise is preserved as stored)."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("bool is not a number")
    return Decimal(repr(value)) if isinstance(value, float) else Decimal(value)


def out_path(name: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    if path.exists() and os.environ.get("CLAUDE_AUDIT_ALLOW_REWRITE") != "1":
        raise FileExistsError(f"{path} exists; refusing to overwrite (set CLAUDE_AUDIT_ALLOW_REWRITE=1 for own reruns)")
    return path


def write_csv(name: str, rows: list[dict], fields: list[str] | None = None) -> Path:
    path = out_path(name)
    fields = fields or list(dict.fromkeys(k for row in rows for k in row))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in fields})
    return path


def write_json(name: str, data) -> Path:
    path = out_path(name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, default=str)
        fh.write("\n")
    return path


def verdict_num(diff: Decimal, tol: Decimal) -> str:
    return "PASS" if abs(diff) <= tol else "FAIL"
