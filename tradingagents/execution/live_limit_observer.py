"""Observe-only record of whether the real account would have passed the live-limit evaluator.

For each PRISM follow candidate (VTS candidate receipt entries, shadow ledger entries) this asks the
unchanged ``live_guardrails.evaluate_new_entry`` "would a real, funded satellite sleeve have accepted
this buy given the latest archived real-account snapshot?" and appends the verdict to a lane-private
JSONL file. It never sends, queues, authorizes, modifies or blocks an order, makes no network or broker
call, and writes no currency amount: only shares, percentages of the satellite cap, booleans and codes.

Files: ``<lane>/live-limit-observations/<market>/<YYYY-MM-DD>.jsonl`` (lane = ``<state>/autotrader``).
``<lane>/live-limits.json`` is only read; the observer is inactive while that file does not exist.
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
import time
from contextlib import closing
from dataclasses import fields
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_bytes, interprocess_file_lock

from .live_guardrails import (
    AccountState, EquityCurve, EquityPoint, LiveRiskLimits, TradeProposal, evaluate_new_entry,
)

SCHEMA = "tradingagents.live-limit-observation/v1"
DIR_NAME = "live-limit-observations"
LIMITS_FILE = "live-limits.json"
MAX_FILE_BYTES = 2 * 1024 * 1024  # One file per market and day; recording stops once it is full.
MAX_LIMITS_BYTES = 64 * 1024
MAX_CANDIDATES = 50  # Per tick and market, across both sources.
RECEIPT_MAX_AGE_SECONDS = 600
RUN_CACHE_TTL_SECONDS = 120  # The archive scan behind ``locate_account_run`` runs at most this often per market.
_RUN_CACHE: dict[tuple[str, str], tuple[float, Path | None]] = {}
_ZONES = {"KR": ZoneInfo("Asia/Seoul"), "US": ZoneInfo("America/New_York")}
_NATIVE = {"KR": "KRW", "US": "USD"}
_LIMITS_UNAVAILABLE_CODES = {"LIMITS_NOT_SET", "INVALID_LIMITS"}
_ACCOUNT_UNAVAILABLE_CODES = {"INVALID_ACCOUNT_STATE", "INVALID_EQUITY_CURVE"}
_NUMERIC_LIMIT_FIELDS = (
    "satellite_cap_krw", "satellite_cap_usd", "max_trade_risk_pct", "max_daily_loss_pct",
    "max_drawdown_pct", "max_symbol_weight_pct", "stop_buffer_pct_kr", "stop_buffer_pct_us",
)
_AGE_LIMIT_FIELDS = ("max_snapshot_age_seconds", "max_equity_age_seconds")


def _instant(value: object) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo is not None else None


def _decimal(value: object) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


# --------------------------------------------------------------------------------------- limits
def load_limits(path: Path, as_of: datetime) -> LiveRiskLimits | None:
    """Read ``live-limits.json`` (never written). ``None`` when missing, invalid or not yet effective."""
    try:
        if path.stat().st_size > MAX_LIMITS_BYTES:
            return None
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            return None
        effective = _instant(raw.get("effective_at"))
        if effective is None or effective > as_of:
            return None
        values = {field.name: raw[field.name] for field in fields(LiveRiskLimits) if field.name in raw}
        for name in _NUMERIC_LIMIT_FIELDS:
            if type(values.get(name)) is float:  # repr round-trips; the evaluator accepts str, not float.
                values[name] = repr(values[name])
        for name in _AGE_LIMIT_FIELDS:
            value = values.get(name)
            # An integral JSON float (120.0) is the integer it says; anything else (120.5, NaN, inf,
            # negative, zero) stays as given, so the evaluator rejects it as INVALID_LIMITS.
            if type(value) is float and math.isfinite(value) and value.is_integer():
                values[name] = int(value)
        return LiveRiskLimits(**values)
    except (OSError, ValueError, TypeError):
        return None


# ----------------------------------------------------------------------------------- account view
def account_view_from_archive(archive: Path, run_dir: Path, market: str, now: datetime) -> dict | None:
    """Latest archived real-account snapshot via the trade plan's own exact-run reader (no new reads)."""
    from tradingagents.scheduled.trade_plan_sources import load_trade_plan_sources

    run_id = Path(run_dir).name
    sources = load_trade_plan_sources(
        Path(archive), {"market": market, "run_id": run_id, "source": {"run_id": run_id}}, analysis_as_of=now)
    snapshot = sources.get("account_snapshot")
    if not isinstance(snapshot, dict):
        return None
    observed = _instant(snapshot.get("as_of"))
    if observed is None:
        return None
    return {
        "observed_at": observed,
        "nav_krw": snapshot.get("account_value_krw"),
        "fx_krw_per_usd": sources.get("fx_krw_per_usd"),
        "positions": {p["canonical_ticker"]: p["quantity"] for p in snapshot.get("positions") or []},
        "daily_new_buys": 0,
    }


def reset_run_cache() -> None:
    _RUN_CACHE.clear()


def _located_run(archive: Path, market: str, locate) -> Path | None:
    """Newest archived run with an account snapshot; scanned at most once per TTL and market."""
    key, stamp = (market, str(archive)), time.monotonic()
    hit = _RUN_CACHE.get(key)
    if hit is not None and 0 <= stamp - hit[0] < RUN_CACHE_TTL_SECONDS:
        return hit[1]
    try:
        run = locate()
    except Exception:
        run = None
    _RUN_CACHE[key] = (stamp, run)
    return run


def _limits_complete(limits: LiveRiskLimits) -> bool:
    """True when every limit the evaluator requires is present and plausible (presence check only)."""
    markets = limits.allowed_markets
    if not isinstance(markets, (list, tuple)) or not markets or any(m not in ("KR", "US") for m in markets):
        return False
    caps = {"KR": limits.satellite_cap_krw, "US": limits.satellite_cap_usd}
    for market in markets:
        cap = _decimal(caps[market])
        if cap is None or cap <= 0:
            return False
    required = (limits.max_trade_risk_pct, limits.max_symbol_weight_pct, limits.max_daily_loss_pct,
                limits.max_drawdown_pct)
    return (all(_decimal(value) is not None for value in required)
            and type(limits.max_daily_new_buys) is int and limits.max_daily_new_buys >= 0)


def _native_nav(view: dict, market: str) -> Decimal | None:
    nav = _decimal(view.get("nav_krw"))
    if nav is None or nav <= 0:
        return None
    if market == "KR":
        return nav
    fx = _decimal(view.get("fx_krw_per_usd"))
    return nav / fx if fx is not None and fx > 0 else None


# --------------------------------------------------------------------------------------- evaluate
def _record(as_of: datetime, candidate: dict, **fields_: Any) -> dict:
    base = {
        "schema": SCHEMA, "observed_at": as_of.isoformat(), "market": candidate.get("market"),
        "ticker": candidate.get("ticker"), "source": candidate.get("source"),
        "baseline_id": candidate.get("baseline_id"), "would_pass": None, "resized": False,
        "decision_status": None, "reason_codes": [], "binding_limit": None,
        "quantity": None, "suggested_quantity": None, "risk_pct_of_cap": None,
        "quantity_basis": candidate.get("quantity_basis"), "snapshot_age_seconds": None,
        "stale_for_live": None, "loss_limits_observed": False,
    }
    base.update(fields_)
    return base


def _percent(value: Fraction | None) -> float | None:
    return None if value is None else round(float(value), 4)


def _whole(value: object) -> int | float | None:
    number = _decimal(value)
    if number is None:
        return None
    return int(number) if number == number.to_integral_value() else float(number)


def _sized_quantity(limits: LiveRiskLimits, candidate: dict, entry: Decimal | None, cap: Decimal | None) -> int | None:
    explicit = _decimal(candidate.get("quantity"))
    if explicit is not None:
        return int(explicit) if explicit > 0 and explicit == explicit.to_integral_value() else None
    slot, slots = _decimal(candidate.get("slot_fraction")), _decimal(candidate.get("max_slots"))
    if None in (slot, slots, entry, cap) or slot <= 0 or slots <= 0 or entry <= 0:
        return None
    shares = int((cap / slots * slot) // entry)
    return shares if shares >= 1 else None


def evaluate_candidate(limits: LiveRiskLimits | None, account_view: dict | None, candidate: dict, as_of: datetime) -> dict:
    """Pure: one candidate in, one amount-free record out. ``as_of`` is the tick time."""
    market = candidate.get("market")
    if limits is None:
        return _record(as_of, candidate, reason_codes=["LIVE_LIMITS_UNAVAILABLE"])
    if not _limits_complete(limits):
        return _record(as_of, candidate, reason_codes=["LIVE_LIMITS_UNAVAILABLE"])
    if market not in limits.allowed_markets:
        # Same verdict the evaluator gives; settled once the limits are valid, so a market that is not
        # allowed needs no sizing or account state.
        return _record(as_of, candidate, would_pass=False, decision_status="BLOCK",
                       reason_codes=["MARKET_NOT_ALLOWED"], binding_limit="MARKET_NOT_ALLOWED")
    cap = _decimal({"KR": limits.satellite_cap_krw, "US": limits.satellite_cap_usd}.get(market))
    if cap is None or cap <= 0:
        return _record(as_of, candidate, reason_codes=["LIVE_LIMITS_UNAVAILABLE"])
    stop, entry = _decimal(candidate.get("stop_price")), _decimal(candidate.get("entry_price"))
    if stop is None or stop <= 0:
        return _record(as_of, candidate, reason_codes=["STOP_UNAVAILABLE"])
    quantity = _sized_quantity(limits, candidate, entry, cap)
    if quantity is None:
        return _record(as_of, candidate, reason_codes=["SIZING_UNAVAILABLE"])
    nav = _native_nav(account_view or {}, market) if account_view else None
    held = (account_view or {}).get("positions")
    observed = (account_view or {}).get("observed_at")
    if nav is None or not isinstance(held, dict) or not isinstance(observed, datetime) or observed > as_of:
        return _record(as_of, candidate, quantity=quantity, reason_codes=["ACCOUNT_STATE_UNAVAILABLE"])

    elapsed = as_of - observed
    age = round(elapsed.total_seconds(), 3)
    max_age = limits.max_snapshot_age_seconds
    stale = elapsed > timedelta(seconds=max_age) if type(max_age) is int and max_age > 0 else None
    currency, ticker = _NATIVE[market], candidate["ticker"]
    # The sleeve is evaluated as if funded at its cap with nothing committed yet; the real account's
    # other holdings are not satellite exposure. The loss limits see a single NAV point, so they are
    # not really observed (``loss_limits_observed`` stays false).
    account = AccountState(
        market=market, currency=currency, symbol=ticker, observed_at=observed,
        position_quantity=Decimal(str(held.get(ticker, 0))), allocated_capital=cap,
        gross_exposure=Decimal(0), symbol_exposure=Decimal(0),
        daily_new_buys=int((account_view or {}).get("daily_new_buys") or 0),
        equity_curve=EquityCurve(market, currency, observed, (EquityPoint(observed, nav),)),
    )
    proposal = TradeProposal(market, currency, ticker, "BUY", quantity, entry, stop, 1)
    common = {"quantity": quantity, "snapshot_age_seconds": age, "stale_for_live": stale}
    try:
        decision = evaluate_new_entry(limits, account, proposal, as_of=observed)
    except Exception:
        return _record(as_of, candidate, reason_codes=["OBSERVER_ERROR"], **common)
    codes = [reason.code for reason in decision.reasons]
    common.update(decision_status=decision.status, reason_codes=codes,
                  risk_pct_of_cap=_percent(None if decision.requested_risk is None or not cap
                                           else 100 * decision.requested_risk / Fraction(cap)))
    if set(codes) & _LIMITS_UNAVAILABLE_CODES:
        return _record(as_of, candidate, **{**common, "reason_codes": ["LIVE_LIMITS_UNAVAILABLE", *codes]})
    if set(codes) & _ACCOUNT_UNAVAILABLE_CODES or "INVALID_PROPOSAL" in codes:
        unavailable = "SIZING_UNAVAILABLE" if "INVALID_PROPOSAL" in codes else "ACCOUNT_STATE_UNAVAILABLE"
        return _record(as_of, candidate, **{**common, "reason_codes": [unavailable, *codes]})
    suggested = decision.suggested_quantity
    return _record(
        as_of, candidate, **common, would_pass=decision.status == "ALLOW", resized=decision.status == "RESIZE",
        binding_limit=codes[0] if codes and decision.status != "ALLOW" else None,
        suggested_quantity=_whole(Decimal(suggested.numerator) / Decimal(suggested.denominator)) if suggested is not None else None)


# ---------------------------------------------------------------------------------------- storage
def _day_path(lane: Path, market: str, as_of: datetime) -> Path:
    day = as_of.astimezone(_ZONES[market]).date().isoformat()
    return Path(lane) / DIR_NAME / market.lower() / f"{day}.jsonl"


def read_records(path: Path) -> list[dict]:
    try:
        if path.stat().st_size > MAX_FILE_BYTES * 2:
            return []
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    records = []
    for line in lines:
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            records.append(value)
    return records


def record(lane: Path, market: str, records: list[dict]) -> int:
    """Append records to the market/day file atomically under a lock; bounded; returns rows written.

    The day file is chosen from the first record's ``observed_at`` in the market's local time.
    """
    if market not in _ZONES or not records:
        return 0
    stamp = _instant(records[0].get("observed_at"))
    if stamp is None:
        return 0
    path = _day_path(lane, market, stamp)
    with interprocess_file_lock(path.with_suffix(".lock"), timeout=2):
        try:
            existing = path.read_bytes()
        except FileNotFoundError:
            existing = b""
        addition = b"".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
            for row in records)
        if len(existing) + len(addition) > MAX_FILE_BYTES:
            return 0
        atomic_write_bytes(path, existing + addition)
    return len(records)


def _verdict(row: dict) -> tuple:
    return (row.get("would_pass"), tuple(row.get("reason_codes") or ()), row.get("quantity"), row.get("resized"))


# ----------------------------------------------------------------------------------- candidates
def _vts_candidates(lane: Path, market: str, now: datetime, max_slots: object) -> list[dict]:
    try:
        receipt = json.loads((Path(lane) / f"{market.lower()}-vts-candidates.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    produced = _instant(receipt.get("produced_at")) if isinstance(receipt, dict) else None
    expires = _instant(receipt.get("entry_expires_at")) if isinstance(receipt, dict) else None
    if (produced is None or receipt.get("market") != market or receipt.get("real_orders_enabled") is not False
            or not (0 <= (now - produced).total_seconds() <= RECEIPT_MAX_AGE_SECONDS)
            or (expires is not None and now >= expires) or not isinstance(receipt.get("entries"), dict)):
        return []
    slots = min(10, max_slots) if type(max_slots) is int and max_slots > 0 else None
    result = []
    for ticker in sorted(receipt["entries"])[:MAX_CANDIDATES]:
        entry = receipt["entries"][ticker]
        if not isinstance(entry, dict):
            continue
        result.append({
            "market": market, "ticker": ticker, "source": "vts_follow", "baseline_id": receipt.get("baseline_id"),
            "entry_price": entry.get("reference_price"), "stop_price": entry.get("stop_loss"),
            "quantity": entry.get("quantity"), "slot_fraction": entry.get("slot_fraction"), "max_slots": slots,
            "quantity_basis": "candidate" if entry.get("quantity") is not None else "slot_fraction_of_cap",
        })
    return result


def _shadow_candidates(archive: Path, market: str, now: datetime) -> list[dict]:
    db = Path(archive) / "paper" / "autotrader.sqlite"
    if not db.is_file():
        return []
    try:
        with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)) as conn:
            rows = conn.execute(
                "SELECT ticker, quantity, buy_price, stop_loss, source_run_id, opened_at FROM autotrader_positions "
                "WHERE market=? AND mode='shadow' ORDER BY opened_at DESC, ticker LIMIT ?",
                (market, MAX_CANDIDATES * 4)).fetchall()
    except sqlite3.Error:
        return []
    today = now.astimezone(_ZONES[market]).date()
    result = []
    for ticker, quantity, price, stop, run_id, opened_at in sorted(rows, key=lambda row: row[0]):
        opened = _instant(opened_at)
        if opened is None or opened.astimezone(_ZONES[market]).date() != today or len(result) >= MAX_CANDIDATES:
            continue
        result.append({"market": market, "ticker": ticker, "source": "shadow", "baseline_id": run_id,
                       "entry_price": price, "stop_price": stop, "quantity": quantity, "quantity_basis": "candidate"})
    return result


# --------------------------------------------------------------------------------------- the hook
def observe_tick(*, archive: Path, lane: Path, market: str, now: datetime, production: dict | None,
                 max_slots: object = None, locate_account_run=None) -> int:
    """Observe one tick's candidates. Never raises; never touches orders; returns records written."""
    try:
        if market not in _ZONES or (production or {}).get("blockers") or now.tzinfo is None:
            return 0
        limits_path = Path(lane) / LIMITS_FILE
        if not limits_path.is_file():
            return 0  # Opt-in: nothing is recorded until the owner provides live-limits.json.
        candidates = (_vts_candidates(lane, market, now, max_slots) + _shadow_candidates(archive, market, now)
                      )[:MAX_CANDIDATES]
        if not candidates:
            return 0
        limits = load_limits(limits_path, now)
        view = None
        if limits is not None and locate_account_run is not None:
            try:
                run_dir = _located_run(archive, market, locate_account_run)
                view = account_view_from_archive(archive, run_dir, market, now) if run_dir else None
            except Exception:
                view = None
        path = _day_path(lane, market, now)
        latest: dict[tuple, dict] = {}
        for row in read_records(path):
            latest[(row.get("ticker"), row.get("source"), row.get("baseline_id"))] = row
        # A pass counts as a buy for the day even if a later row for that name is null or blocked.
        passed_today = {row.get("ticker") for row in read_records(path) if row.get("would_pass") is True}
        written = []
        for candidate in candidates:
            key = (candidate["ticker"], candidate["source"], candidate.get("baseline_id"))
            bought = len(passed_today - {candidate["ticker"]})
            candidate_view = None if view is None else {**view, "daily_new_buys": bought}
            try:
                row = evaluate_candidate(limits, candidate_view, candidate, now)
            except Exception:
                row = _record(now, candidate, reason_codes=["OBSERVER_ERROR"])
            previous = latest.get(key)
            if previous is not None and _verdict(previous) == _verdict(row):
                continue
            latest[key] = row
            if row.get("would_pass") is True:
                passed_today.add(candidate["ticker"])
            written.append(row)
        return record(lane, market, written)
    except Exception:
        return 0


# ---------------------------------------------------------------------------------------- summary
SUMMARY_NOTE = ("A pass is given the archived account snapshot it was evaluated on; a pass with "
                "stale_for_live true was evaluated on a snapshot older than the live limit and is not a "
                "statement about the account at order time.")


def summarize(state_dir: Path, date: str | None = None) -> dict:
    """Per-market verdict counts from the last row per candidate; no amounts."""
    root = Path(state_dir) / "autotrader" / DIR_NAME
    markets: dict[str, Any] = {}
    stale_total = 0
    for market in sorted(_ZONES):
        folder = root / market.lower()
        files = sorted(folder.glob("*.jsonl")) if folder.is_dir() else []
        chosen = next((f for f in files if date and f.stem == date), None) if date else (files[-1] if files else None)
        if chosen is None:
            continue
        latest: dict[tuple, dict] = {}
        for row in read_records(chosen):
            latest[(row.get("ticker"), row.get("source"))] = row
        counts = {"pass": 0, "pass_fresh": 0, "pass_stale": 0, "resize": 0, "blocked": 0, "unknown": 0}
        reasons: dict[str, int] = {}
        stale = 0
        for row in latest.values():
            stale += row.get("stale_for_live") is True
            if row.get("would_pass") is True:
                counts["pass"] += 1
                counts["pass_stale" if row.get("stale_for_live") is True else "pass_fresh"] += 1
            elif row.get("would_pass") is None:
                counts["unknown"] += 1
            elif row.get("resized"):
                counts["resize"] += 1
            else:
                counts["blocked"] += 1
            for code in row.get("reason_codes") or []:
                reasons[code] = reasons.get(code, 0) + 1
        stale_total += stale
        markets[market] = {"date": chosen.stem, "candidates": len(latest), **counts, "stale_for_live_count": stale,
                           "top_reasons": sorted(reasons.items(), key=lambda item: (-item[1], item[0]))[:5]}
    return {"markets": markets, "stale_for_live_count": stale_total, "note": SUMMARY_NOTE}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="live_limit_observer", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    summary = sub.add_parser("summary", help="counts of pass/resize/blocked/unknown per market (no amounts)")
    summary.add_argument("--state-dir", type=Path, required=True)
    summary.add_argument("--date", help="YYYY-MM-DD in the market's local date; default: latest file")
    args = parser.parse_args(argv)
    print(json.dumps(summarize(args.state_dir, args.date), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
