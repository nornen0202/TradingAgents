"""Record the shadow autotrader policy hash so the readiness report can verify policy continuity.

The hash is the one ``autotrader_replay`` writes as ``experiment_manifest.policy_sha256``: SHA-256 of the
policy fields loaded from ``enabled.json`` (sorted JSON, ``live_orders_confirmed`` excluded). A replay of
the same ``enabled.json`` therefore carries the same hash as the shadow season it is reconciled against.

This module never edits ``enabled.json``. ``record`` appends one entry to a ``policy-history.json`` file the
operator names explicitly, and only when the hash differs from the last applicable entry.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

from tradingagents.atomic_io import atomic_write_bytes

from .prism_autotrader import AutotraderPolicy

MARKETS = ("KR", "US")


def policy_sha256(enabled_json: Path) -> str:
    """Hash the policy in ``enabled_json`` exactly as a replay of that file would."""
    raw = json.loads(Path(enabled_json).read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        raise ValueError(f"{enabled_json}: expected a JSON object")
    allowed = set(AutotraderPolicy.__dataclass_fields__)
    policy = AutotraderPolicy(**{key: value for key, value in raw.items() if key in allowed})
    data = {key: value for key, value in asdict(policy).items() if key != "live_orders_confirmed"}
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.utcoffset() is not None else None


def _last_hash(changes: list[dict[str, Any]], market: str | None) -> str | None:
    applicable = [
        (when, row["policy_hash"]) for row in changes
        if (when := _instant(row.get("effective_at"))) is not None and row.get("market") in (None, market)
    ]
    return max(applicable)[1] if applicable else None


def record_policy_change(
    enabled_json: Path, history: Path, *, market: str | None = None, effective_at: datetime | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Append the current policy hash to ``history`` unless it already is the latest entry.

    The first entry defaults to the season start in ``enabled.json`` so it anchors the season; later entries
    default to ``now``. Returns ``{"status": "RECORDED" | "UNCHANGED", "entry": ...}``.
    """
    if market is not None and market not in MARKETS:
        raise ValueError("market must be KR, US or omitted for both")
    digest = policy_sha256(enabled_json)
    path = Path(history)
    payload: dict[str, Any] = {"changes": []}
    if path.exists():
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("changes"), list):
            raise ValueError(f"{path}: expected an object with a changes list")
    changes = payload["changes"]
    if _last_hash(changes, market) == digest:
        return {"status": "UNCHANGED", "policy_hash": digest}
    if effective_at is None:
        if not any(row.get("market") in (None, market) for row in changes):
            season = json.loads(Path(enabled_json).read_text(encoding="utf-8-sig")).get("season_started_at")
            effective_at = _instant(season)
        effective_at = effective_at or (now or datetime.now(timezone.utc))
    if effective_at.utcoffset() is None:
        raise ValueError("effective_at must include a UTC offset")
    entry = {"effective_at": effective_at.isoformat(), "policy_hash": digest}
    if market is not None:
        entry["market"] = market
    changes.append(entry)
    atomic_write_bytes(path, (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return {"status": "RECORDED", "entry": entry}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("hash", help="print the policy hash of an enabled.json")
    show.add_argument("--enabled-json", type=Path, required=True)
    record = sub.add_parser("record", help="append the policy hash to policy-history.json if it changed")
    record.add_argument("--enabled-json", type=Path, required=True)
    record.add_argument("--history", type=Path, required=True)
    record.add_argument("--market", choices=MARKETS, help="omit to apply to both markets")
    record.add_argument("--effective-at", help="ISO timestamp with UTC offset (default: season start, then now)")
    args = parser.parse_args(argv)
    try:
        if args.command == "hash":
            print(policy_sha256(args.enabled_json))
            return 0
        effective = None
        if args.effective_at is not None and (effective := _instant(args.effective_at)) is None:
            parser.error("--effective-at must be ISO with a UTC offset")
        result = record_policy_change(args.enabled_json, args.history, market=args.market, effective_at=effective)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
