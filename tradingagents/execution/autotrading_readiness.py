"""Build an offline, advisory readiness report from dated local evidence."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import asdict, dataclass, fields, replace
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import subprocess
from typing import Any, Iterable, Sequence
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_bytes
from tradingagents.calendar_access import get_exchange_calendar
from tradingagents.research_calendar import _KRX_SESSION_OVERRIDES
from tradingagents.scheduled.market_calendar import default_calendar_name, is_supplemental_market_holiday

from .autotrader_replay import _benchmark_summary, _suspected_corporate_actions, archived_bars_loader
from .live_guardrails import LiveRiskLimits
from .minute_replay import MinuteReplay, ONE_MINUTE
from .policy_history import analysis_model_ids, policy_hash_with_models, policy_sha256
from .satellite_promotion import PromotionCriteria, evaluate_satellite_promotion, lane_record_from_metrics, load_promotion_criteria


SCHEMA = "tradingagents.autotrading-readiness/v1"
PASS, FAIL, UNKNOWN, NOT_AVAILABLE = "PASS", "FAIL", "UNKNOWN", "NOT_AVAILABLE"
MARKET_ZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}
BENCHMARKS = {"KR": "069500", "US": "SPY"}
MEASUREMENT_CRITERIA = {
    "min_minute_coverage_pct": 80.0,
    "min_match_rate_pct": 90.0,
    "max_monthly_pnl_difference_pct_points": 0.5,
    "min_reconciled_trades": 20,  # matched plus unmatched closes; one matching close is not evidence of 100%
    "required_manifest_fields": ["code_revision", "policy_sha256"],
}
RECONCILIATION_VERSION = "ticker-entry-session-monthly-pnl/v1"
REPLAY_SCHEMA = "tradingagents.autotrader-replay/v1"
COMPARISON_SCHEMA = "tradingagents.lane-comparison/v1"
PRICE_COMPARISON_SCHEMA = "tradingagents.autotrader-price-comparison/v1"
SESSION_TARGET = 63


def _instant(value: Any) -> datetime | None:
    try:
        stamp = datetime.fromisoformat(value) if isinstance(value, str) else value
        if isinstance(stamp, datetime) and stamp.utcoffset() is not None:
            return stamp.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        pass
    return None


def _day(value: Any) -> date | None:
    if isinstance(value, str):
        try:
            day = date.fromisoformat(value)
            if value == day.isoformat():
                return day
        except ValueError:
            pass
    return None


def _number(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            if math.isfinite(value):
                return float(value)
        except OverflowError:
            pass
    return None


def _object(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _read_fill_price_evidence(raw: str | None) -> dict[str, Any] | None:
    try:
        return _object(json.loads(raw)) or None
    except (ValueError, TypeError, RecursionError):
        return None


def _identifier(value: Any) -> str | None:
    if isinstance(value, str) and value.strip().lower() not in {"", "unknown", "none", "n/a", "not_available"}:
        return value.strip()
    return None


def _gate(status: str, criteria: dict, actual: dict, evidence: Iterable[Path], *reasons: str) -> dict:
    return {
        "status": status, "criteria": criteria, "actual": actual,
        "evidence": list(dict.fromkeys(str(path) for path in evidence)),
        "reasons": list(dict.fromkeys(reasons)),
    }


def _combined(statuses: Iterable[str]) -> str:
    statuses = set(statuses)
    return next((status for status in (FAIL, UNKNOWN, NOT_AVAILABLE) if status in statuses), PASS)


@dataclass(frozen=True)
class Artifact:
    path: Path
    status: str
    data: dict[str, Any] | None = None


class Inputs:
    def __init__(self) -> None:
        self.hashes: dict[str, str] = {}
        self._json: dict[Path, Artifact] = {}

    def json(self, path: Path) -> Artifact:
        path = Path(path).absolute()
        if path not in self._json:
            self._json[path] = self._read_json(path)
        return self._json[path]

    def _read_json(self, path: Path) -> Artifact:
        try:
            content = path.read_bytes()
        except FileNotFoundError:
            return Artifact(path, NOT_AVAILABLE)
        except OSError:
            return Artifact(path, UNKNOWN)
        self.hashes[str(path)] = hashlib.sha256(content).hexdigest()
        try:
            raw = json.loads(content)
        except (ValueError, RecursionError):
            return Artifact(path, UNKNOWN)
        return Artifact(path, PASS, raw) if isinstance(raw, dict) else Artifact(path, UNKNOWN)

    def unchanged(self, path: Path) -> bool:
        try:
            return _file_hash(path) == self.hashes.get(str(path))
        except OSError:
            return False


def _file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _code_revision() -> dict[str, Any]:
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "status", "--branch", "--porcelain=v2", "--untracked-files=normal"],
            cwd=Path(__file__).resolve().parents[2], check=True, capture_output=True,
            encoding="utf-8", errors="replace", timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return {"head": None, "dirty": None}
    lines = result.stdout.splitlines()
    head = next((line.removeprefix("# branch.oid ") for line in lines if line.startswith("# branch.oid ")), None)
    return {"head": None if head == "(initial)" else head, "dirty": any(not line.startswith("#") for line in lines)}


@dataclass(frozen=True)
class Calendar:
    market: str
    exchange: Any

    def days(self, first: date, last: date) -> list[date]:
        if first > last:
            return []
        return [
            day for label in self.exchange.sessions_in_range(first.isoformat(), last.isoformat())
            if not is_supplemental_market_holiday(market=self.market, session_date=(day := label.date()))
        ]

    def opening(self, day: date) -> datetime:
        override = _KRX_SESSION_OVERRIDES.get(day) if self.market == "KR" else None
        if override is not None:
            return datetime.combine(day, override[0], ZoneInfo(MARKET_ZONES[self.market])).astimezone(timezone.utc)
        return self.exchange.session_open(day.isoformat()).to_pydatetime()

    def closing(self, day: date) -> datetime:
        override = _KRX_SESSION_OVERRIDES.get(day) if self.market == "KR" else None
        if override is not None:
            return datetime.combine(day, override[1], ZoneInfo(MARKET_ZONES[self.market])).astimezone(timezone.utc)
        return self.exchange.session_close(day.isoformat()).to_pydatetime()


@dataclass(frozen=True)
class Ledger:
    path: Path
    status: str
    reason: str
    account: dict[str, Any] | None = None
    trades: tuple[dict[str, Any], ...] = ()
    curve: tuple[dict[str, Any], ...] = ()
    files: tuple[Path, ...] = ()
    positions: tuple[dict[str, Any], ...] = ()


def _ledger_hashes(path: Path) -> dict[Path, str]:
    hashes = {path: _file_hash(path)}
    wal = path.with_name(path.name + "-wal")
    try:
        hashes[wal] = _file_hash(wal)
    except FileNotFoundError:
        pass
    return hashes


def _pending_sidecars(path: Path) -> list[Path]:
    """Non-empty WAL or rollback-journal files next to a ledger.

    Immutable mode reads neither, so rows that are committed but still only in the WAL, or a write that is
    still in flight, would be missing from the snapshot. A sidecar that cannot be inspected counts as pending.
    """
    pending = []
    for suffix in ("-wal", "-journal"):
        sidecar = path.with_name(path.name + suffix)
        try:
            if sidecar.stat().st_size > 0:
                pending.append(sidecar)
        except FileNotFoundError:
            continue
        except OSError:
            pending.append(sidecar)
    return pending


def _read_ledger(inputs: Inputs, path: Path, market: str) -> Ledger:
    path = path.absolute()
    try:
        before = _ledger_hashes(path)
    except FileNotFoundError:
        return Ledger(path, NOT_AVAILABLE, "LEDGER_NOT_AVAILABLE")
    except OSError:
        return Ledger(path, UNKNOWN, "LEDGER_UNREADABLE")
    inputs.hashes.update({str(file): digest for file, digest in before.items()})
    if _pending_sidecars(path):
        return Ledger(path, UNKNOWN, "LEDGER_WRITE_PENDING", files=tuple(before))
    try:
        # Immutable mode avoids acquiring WAL shared-memory write locks or
        # creating sidecars. Reject evidence if the database or WAL changes.
        uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db:
            db.row_factory = sqlite3.Row
            account = db.execute(
                "SELECT initial_capital, started_at FROM autotrader_accounts WHERE market=?", (market,),
            ).fetchone()
            columns = {row[1] for row in db.execute("PRAGMA table_info(autotrader_trades)")}
            evidence = ", ".join(
                name if name in columns else f"NULL AS {name}"
                for name in ("reconcile_key", "original_decision_id", "fee", "tax", "slippage")
            )
            price_evidence = "price_evidence" if "price_evidence" in columns else "NULL"
            trades = tuple(map(dict, db.execute(
                "SELECT ticker, quantity, buy_price, sell_price, fee_and_tax, net_pnl, exit_reason, "
                f"opened_at, closed_at, intent_id, source_run_id, 'BUY' AS side, {evidence}, "
                f"{price_evidence} AS fill_price_evidence "
                "FROM autotrader_trades WHERE market=? AND mode='shadow' ORDER BY id", (market,),
            )))
            for trade in trades:
                trade["fill_price_evidence"] = _read_fill_price_evidence(trade["fill_price_evidence"])
            curve = tuple(map(dict, db.execute(
                "SELECT session_date, observed_at, nav, positions_value FROM autotrader_equity_curve "
                "WHERE market=? AND mode='shadow' ORDER BY session_date", (market,),
            )))
            positions = tuple(map(dict, db.execute(
                "SELECT ticker, opened_at FROM autotrader_positions WHERE market=? AND mode='shadow'", (market,),
            )))
        if _ledger_hashes(path) != before:
            return Ledger(path, UNKNOWN, "LEDGER_CHANGED_DURING_READ", files=tuple(before))
    except (OSError, sqlite3.Error):
        return Ledger(path, UNKNOWN, "LEDGER_UNREADABLE", files=tuple(before))
    return Ledger(path, PASS, "", dict(account) if account is not None else None, trades, curve, tuple(before),
                  positions)


@dataclass(frozen=True)
class Trade:
    ticker: str
    opened: datetime
    closed: datetime
    pnl: float
    data: dict[str, Any]


def _trades_in_period(
    rows: Iterable[Any], *, first: date, last: date, cutoff: datetime, zone: ZoneInfo,
) -> tuple[list[Trade], int]:
    trades, invalid = [], 0
    for raw in rows:
        row = _object(raw)
        opened, closed = _instant(row.get("opened_at")), _instant(row.get("closed_at"))
        if (opened is not None and opened > cutoff) or (closed is not None and closed > cutoff):
            continue
        if closed is not None and not first <= closed.astimezone(zone).date() <= last:
            continue
        ticker, pnl = _identifier(row.get("ticker")), _number(row.get("net_pnl"))
        if opened is None or closed is None or closed < opened or ticker is None or pnl is None:
            invalid += 1
            continue
        trades.append(Trade(ticker.upper(), opened, closed, pnl, row))
    return trades, invalid


@dataclass(frozen=True)
class Equity:
    day: date
    observed: datetime
    nav: float
    positions: float | None


def _equity_points(ledger: Ledger, cutoff: datetime, zone: ZoneInfo) -> tuple[list[Equity], list[date | None]]:
    points, invalid = [], []
    for row in ledger.curve:
        day, observed = _day(row.get("session_date")), _instant(row.get("observed_at"))
        if (observed is not None and observed > cutoff) or (day is not None and day > cutoff.astimezone(zone).date()):
            continue
        nav, positions = _number(row.get("nav")), _number(row.get("positions_value"))
        if day is None or observed is None or observed.astimezone(zone).date() != day or nav is None or nav < 0:
            invalid.append(day)
            continue
        points.append(Equity(day, observed, nav, positions))
    return points, invalid


def _no_activity_before(ledger: Ledger, previous: list[Equity], start: datetime, initial: float) -> bool:
    """True when the shadow account provably held only its initial cash at ``start``."""
    for row in (*ledger.trades, *ledger.positions):
        opened = _instant(_object(row).get("opened_at"))
        if opened is None or opened < start:
            return False
    return all(point.nav == initial and not point.positions for point in previous)


def _baseline_nav(
    ledger: Ledger, points: list[Equity], start: datetime, first: date, zone: ZoneInfo,
    calendar: Calendar,
) -> float | None:
    return _baseline(ledger, points, start, first, zone, calendar)[0]


def _baseline(
    ledger: Ledger, points: list[Equity], start: datetime, first: date, zone: ZoneInfo,
    calendar: Calendar,
) -> tuple[float | None, str | None]:
    previous = [point for point in points if point.observed <= start]
    if previous and previous[-1].observed == start and previous[-1].nav > 0:
        return previous[-1].nav, "EQUITY_AT_SEASON_START"
    # Require the preceding exchange session, not a stale NAV from weeks ago. The shadow ledger writes a row on
    # every tick, so rows dated on weekends or holidays can follow that session's row and must not hide it.
    earlier = calendar.days(first - timedelta(days=14), first - timedelta(days=1))
    prior_session = [point for point in previous if earlier and point.day == earlier[-1] and point.nav > 0]
    if prior_session:
        return prior_session[-1].nav, "EQUITY_AT_PRIOR_SESSION"
    account = ledger.account or {}
    opened, initial = _instant(account.get("started_at")), _number(account.get("initial_capital"))
    if opened is None or opened > start or not initial or initial <= 0:
        return None, None
    if opened.astimezone(zone).date() == first:
        return initial, "INITIAL_CAPITAL_FIRST_SESSION"
    # The ledger began writing rows with the season: with no trade, position or other NAV before it, the
    # account still held exactly its initial cash.
    if _no_activity_before(ledger, previous, start, initial):
        return initial, "INITIAL_CAPITAL_NO_PRIOR_ACTIVITY"
    return None, None


@dataclass(frozen=True)
class Season:
    original: datetime | None
    effective: datetime | None
    policy_hash: str | None
    status: str
    reason: str
    execution_policy_hash: str | None = None
    analysis_models: dict[str, str] | None = None


def _read_season(policy: Artifact, history: Artifact, market: str, zone: ZoneInfo, cutoff: datetime) -> Season:
    raw = policy.data or {}
    started = _instant(raw.get("season_started_at"))
    if started is None and (day := _day(raw.get("season_started_at"))) is not None:
        started = datetime.combine(day, time.min, zone).astimezone(timezone.utc)
    if started is None or started > cutoff:
        return Season(None, None, None, policy.status if policy.status != PASS else UNKNOWN, "SEASON_START_UNVERIFIED")

    changes = (history.data or {}).get("changes")
    if not isinstance(changes, list):
        reason = "POLICY_HISTORY_NOT_AVAILABLE" if history.status == NOT_AVAILABLE else "POLICY_HISTORY_UNVERIFIED"
        return Season(started, started, None, UNKNOWN, reason)
    known: dict[datetime, tuple[str, str, dict[str, str] | None]] = {}
    for entry in changes:
        row = _object(entry)
        effective = _instant(row.get("effective_at"))
        if effective is not None and effective > cutoff:
            continue
        if row.get("market") in tuple(MARKET_ZONES) and row.get("market") != market:
            continue
        digest = _identifier(row.get("policy_hash"))
        if effective is None or digest is None or row.get("market") not in (None, market):
            return Season(started, started, None, UNKNOWN, "POLICY_HISTORY_UNVERIFIED")
        execution_hash, models = digest, None
        if "analysis_models" in row or "execution_policy_hash" in row:
            execution_hash = _identifier(row.get("execution_policy_hash"))
            raw_models = _object(row.get("analysis_models"))
            try:
                models = analysis_model_ids(raw_models)
            except ValueError:
                models = {}
            if (execution_hash is None or not models or models != raw_models
                    or policy_hash_with_models(execution_hash, models) != digest):
                return Season(started, started, None, UNKNOWN, "POLICY_HISTORY_UNVERIFIED")
        identity = (digest, execution_hash, models)
        if effective in known and known[effective] != identity:
            return Season(started, started, None, UNKNOWN, "POLICY_HISTORY_UNVERIFIED")
        known[effective] = identity
    effective_start, current, execution_hash, models = started, None, None, None
    ordered = sorted(known.items())
    for timestamp, (digest, base_hash, model_ids) in ordered:
        if timestamp > started and current is not None and digest != current:
            effective_start = timestamp
        current, execution_hash, models = digest, base_hash, model_ids
    if not any(timestamp <= started for timestamp in known):
        return Season(started, started, None, UNKNOWN, "POLICY_HISTORY_NOT_ANCHORED")
    config_effective = _instant(raw.get("policy_effective_at"))
    config_hash = _identifier(raw.get("policy_hash"))
    if config_effective is not None and config_effective <= cutoff and config_hash is not None:
        hashes_at_config = [identity[:2] for timestamp, identity in ordered if timestamp <= config_effective]
        if not hashes_at_config or config_hash not in hashes_at_config[-1]:
            return Season(started, effective_start, current, UNKNOWN, "POLICY_HISTORY_CONFLICT")
    return Season(started, effective_start, current, PASS, "", execution_hash, models)


def _check_current_policy(season: Season, policy: Artifact, cutoff: datetime) -> Season:
    """Flag a policy file whose hash differs from the last recorded change, if it was saved by ``cutoff``.

    A file saved after ``cutoff`` may postdate the evaluated period, so it is not compared.
    """
    if season.status != PASS or season.policy_hash is None or policy.status != PASS:
        return season
    try:
        saved = datetime.fromtimestamp(policy.path.stat().st_mtime, timezone.utc)
        current = policy_sha256(policy.path)
    except (OSError, ValueError, TypeError):
        return season
    if saved > cutoff or current == season.execution_policy_hash:
        return season
    return replace(season, status=UNKNOWN, reason="POLICY_CHANGE_UNRECORDED")


@dataclass(frozen=True)
class Replay:
    source: Artifact
    status: str
    reason: str
    first: date | None = None
    last: date | None = None
    summary: dict[str, Any] | None = None
    benchmark: dict[str, Any] | None = None


def _read_replay(source: Artifact, market: str, cutoff: datetime, calendar: Calendar | None) -> Replay:
    if source.data is None:
        return Replay(source, source.status, "REPLAY_NOT_AVAILABLE" if source.status == NOT_AVAILABLE else "REPLAY_UNREADABLE")
    raw = source.data
    if raw.get("schema") == PRICE_COMPARISON_SCHEMA:
        raw = _object(_object(raw.get("modes")).get("minute"))
    if raw.get("market") != market or raw.get("schema") not in (REPLAY_SCHEMA, COMPARISON_SCHEMA):
        return Replay(source, UNKNOWN, "REPLAY_SCHEMA_OR_MARKET_UNVERIFIED")
    period = _object(raw.get("period"))
    first, last = _day(period.get("start")), _day(period.get("end"))
    if first is None or last is None or last < first or calendar is None:
        return Replay(source, UNKNOWN, "REPLAY_PERIOD_UNVERIFIED")
    try:
        sessions = calendar.days(first, last)
        if not sessions or sessions[0] != first or sessions[-1] != last:
            return Replay(source, UNKNOWN, "REPLAY_PERIOD_UNVERIFIED")
        if calendar.closing(last) > cutoff:
            return Replay(source, UNKNOWN, "REPLAY_AFTER_AS_OF")
    except (ValueError, OverflowError):
        return Replay(source, UNKNOWN, "REPLAY_PERIOD_UNVERIFIED")

    summary = raw
    if raw["schema"] == COMPARISON_SCHEMA:
        # Alternate lane trades are counterfactuals and must not be pooled.
        lane = _object(raw.get("lanes")).get("llm_gate")
        summary = _object(lane)
        manifest = _object(summary.get("experiment_manifest"))
        parameters = _object(manifest.get("parameters"))
        summary = {
            **summary,
            "initial_capital": summary.get(
                "initial_capital", _object(parameters.get("policy")).get(f"{market.lower()}_initial_capital"),
            ),
        }
    manifest_parameters = _object(_object(summary.get("experiment_manifest")).get("parameters"))
    if "as_of" in manifest_parameters:
        replay_cutoff = _instant(manifest_parameters["as_of"])
        if replay_cutoff is None or replay_cutoff > cutoff:
            return Replay(source, UNKNOWN, "REPLAY_CUTOFF_UNVERIFIED")
    manifest = _object(summary.get("experiment_manifest"))
    for field in ("available_at", "inputs_available_at", "policy_effective_at", "code_available_at"):
        if field in manifest and ((stamp := _instant(manifest[field])) is None or stamp > cutoff):
            return Replay(source, UNKNOWN, "REPLAY_TEMPORAL_PROVENANCE_UNVERIFIED")
    return Replay(source, PASS, "", first, last, summary, _object(raw.get("benchmark")))


def _minute_check(summary: dict[str, Any]) -> dict:
    evidence_class = _identifier(summary.get("evidence_class"))
    block = _object(summary.get("minute_coverage"))
    fields = ("expected_checks", "covered_checks", "checks_with_completed_bar", "checks_with_next_open",
              "ticker_sessions", "daily_fallback_ticker_sessions")
    counts = {field: block.get(field) for field in fields}
    result = {"status": UNKNOWN, "reason": "MINUTE_COVERAGE_UNVERIFIED", "evidence_class": evidence_class,
              "minute_coverage_pct": None, "raw_counts": counts}
    if evidence_class == "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY":
        return {**result, "status": NOT_AVAILABLE, "reason": "MINUTE_REPLAY_NOT_AVAILABLE"}
    if evidence_class not in {"MINUTE", "MINUTE_REPLAY_RESEARCH_ONLY", "MINUTE_PARTIAL_RESEARCH_ONLY"}:
        return {**result, "reason": "MINUTE_EVIDENCE_CLASS_UNVERIFIED"}
    if any(type(count) is not int or count < 0 for count in counts.values()) or "ratio" not in block:
        return result
    expected, covered, completed, next_open, sessions, fallback = counts.values()
    if (not (covered <= completed <= expected and covered <= next_open <= expected and fallback <= sessions)
            or covered < completed + next_open - expected or (expected and not sessions)
            or (fallback == sessions and (covered or completed or next_open))):
        return {**result, "reason": "MINUTE_COUNTS_CONTRADICT"}
    if expected == 0:
        reason = "MINUTE_NO_EXPECTED_CHECKS" if block["ratio"] is None else "MINUTE_RATIO_CONTRADICTS_COUNTS"
        return {**result, "reason": reason}
    checks_per_session, remainder = divmod(expected, sessions)
    if remainder:
        return result
    minute_capacity = checks_per_session * (sessions - fallback)
    if max(covered, completed, next_open, completed + next_open - covered) > minute_capacity:
        return {**result, "reason": "MINUTE_COUNTS_CONTRADICT"}
    fraction = covered / expected
    stored = _number(block["ratio"])
    if stored is None or not 0 <= stored <= 1 or not math.isclose(stored, fraction, rel_tol=1e-12, abs_tol=1e-12):
        return {**result, "reason": "MINUTE_RATIO_CONTRADICTS_COUNTS"}
    coverage = fraction * 100
    if evidence_class == "MINUTE_PARTIAL_RESEARCH_ONLY":
        status, reason = FAIL, "PARTIAL_MINUTE_REPLAY"
    elif coverage < MEASUREMENT_CRITERIA["min_minute_coverage_pct"]:
        status, reason = FAIL, "MINUTE_COVERAGE_TOO_LOW"
    else:
        status, reason = PASS, ""
    return {**result, "status": status, "reason": reason, "minute_coverage_pct": coverage}


def audit_minute_population(
    *, market: str, sessions, populations, minute_loader, checks=(),
) -> dict:
    """Reconstruct check denominators for separately frozen candidate/holding/called rosters.

    The caller supplies authoritative exchange sessions and a verified local loader.
    Every declared ticker-session is counted, including those with no stored bars.
    """
    sessions = tuple(sessions)
    calendar = {day: (opened, closed) for day, opened, closed in sessions}
    if len(calendar) != len(sessions) or any(
        opened.utcoffset() is None or closed.utcoffset() is None or opened >= closed
        for opened, closed in calendar.values()
    ):
        raise ValueError("sessions must be unique, ordered intraday intervals with offsets")
    counts, fill_evidence = {}, []
    series = {}

    def load(market, ticker, day):
        key = (ticker, day)
        if key not in series:
            series[key] = tuple(minute_loader(market, ticker, day))
        return series[key]

    for name, roster in populations.items():
        engine = MinuteReplay(market, load)
        duplicate_roster_rows = 0
        for day, (opened, closed) in calendar.items():
            requested = [ticker.upper() for ticker in roster.get(day, ())]
            duplicate_roster_rows += len(requested) - len(set(requested))
            engine.start_session(day, opened, closed)
            for ticker in sorted(set(requested)):
                engine.uses_minute(ticker)
            engine.finish_session()
        roles = engine.coverage()
        counts[name] = {
            **roles, "inputs": engine.inputs, "duplicate_roster_rows": duplicate_roster_rows,
            "out_of_calendar_sessions": sorted(day.isoformat() for day in roster.keys() - calendar.keys()),
        }

    engine = MinuteReplay(market, load)
    for check in checks:
        observ, fill = _instant(check.get("checked_at")), _instant(check.get("filled_at"))
        day, ticker = _day(check.get("session_date")), _identifier(check.get("ticker"))
        observed, executed, close = None, None, None
        side = check.get("side")
        if day in calendar and ticker and observ and fill and side in {"BUY", "SELL"}:
            opened, closed = calendar[day]
            engine.start_session(day, opened, closed)
            observed = engine.observation(ticker, observ)
            if observed is not None and fill == observ + ONE_MINUTE:
                candidate = engine.fill(ticker, side, observed, observ)
                if candidate is not None and candidate[1] == fill:
                    executed = candidate[0]
            close = engine.close_mark(ticker, require_session_close=True)
        fill_evidence.append({
            "ticker": ticker, "session_date": day.isoformat() if day else None, "side": side,
            "checked_at": observ.isoformat() if observ else None, "filled_at": fill.isoformat() if fill else None,
            "observed_price": observed, "executable_open": executed, "close_mark": close,
            "status": PASS if executed is not None else UNKNOWN,
        })
    return {"populations": counts, "fills": fill_evidence,
            "status": UNKNOWN if not counts or any(count["duplicate_roster_rows"] or count["out_of_calendar_sessions"]
                                                  for count in counts.values()) else PASS}


def _trade_counts(trades: Iterable[Trade], zone: ZoneInfo) -> Counter:
    return Counter((trade.ticker, trade.opened.astimezone(zone).date()) for trade in trades)


def _unmatched(counts: Counter) -> list[dict]:
    return [
        {"ticker": ticker, "entry_session_date": day.isoformat(), "count": count}
        for (ticker, day), count in sorted(counts.items())
    ]


def _monthly_pnl(trades: Iterable[Trade], zone: ZoneInfo, capital: float) -> dict[str, float]:
    amounts = defaultdict(list)
    for trade in trades:
        amounts[trade.closed.astimezone(zone).strftime("%Y-%m")].append(trade.pnl)
    return {key: math.fsum(values) / capital * 100 for key, values in amounts.items()}


_TRADE_NUMBERS = ("quantity", "buy_price", "sell_price", "fee_and_tax", "fee", "tax", "slippage", "net_pnl")
_TRADE_LABELS = ("original_decision_id", "side", "exit_reason")
_TRADE_TIME = ("opened_at", "closed_at")
_KIS_QUOTE_RECEIPT_WINDOW = timedelta(minutes=2)


def _trade_price_evidence(trade: Trade, zone: ZoneInfo, *, shadow: bool) -> str | None:
    raw = _object(trade.data.get("fill_price_evidence"))
    evidence = {}
    for leg, filled_at in (("entry", trade.opened), ("exit", trade.closed)):
        observation = _object(raw.get(leg))
        source = _identifier(observation.get("source"))
        observed_at = _instant(observation.get("observed_at"))
        if source is None or observed_at is None or source.endswith("_UNVERIFIED_TIME"):
            return None
        if observed_at.astimezone(zone).date() != filled_at.astimezone(zone).date():
            return None
        if source == "REPLAY_MINUTE_OPEN" and observed_at != filled_at:
            return None
        if shadow and source == "KIS_MINUTE_CLOSE":
            if abs(observed_at - filled_at) > _KIS_QUOTE_RECEIPT_WINDOW:
                return None
        elif observed_at > filled_at:
            return None
        evidence[leg] = {"source": source, "observed_at": observed_at.isoformat()}
    return json.dumps(evidence, sort_keys=True)


def _trade_detail(trade: Trade, intent: str | None, zone: ZoneInfo, *, shadow: bool) -> dict:
    numbers = {key: _number(trade.data.get(key)) for key in _TRADE_NUMBERS}
    for field in ("quantity", "buy_price", "sell_price"):
        value = numbers[field]
        if value is not None and (value <= 0 or (field == "quantity" and not value.is_integer())):
            numbers[field] = None
    return {
        **{key: _identifier(trade.data.get(key)) for key in (*_TRADE_LABELS, "source_run_id")},
        **numbers,
        "intent_id": intent,
        "fill_price_evidence": _trade_price_evidence(trade, zone, shadow=shadow),
        "opened_at": trade.opened.isoformat(), "closed_at": trade.closed.isoformat(),
    }


def _inconsistent_trade_pnl(detail: dict) -> bool:
    quantity, buy, sell, net = (detail[field] for field in ("quantity", "buy_price", "sell_price", "net_pnl"))
    fee, tax, costs = (detail[field] for field in ("fee", "tax", "fee_and_tax"))
    if None not in (fee, tax, costs):
        # Three independently rounded amounts can each contribute half a unit at four decimals.
        fee_error = Decimal(str(fee)) + Decimal(str(tax)) - Decimal(str(costs))
        if abs(fee_error) > Decimal("0.00015"):
            return True
    if None in (quantity, buy, sell, net, fee, tax):
        return False
    if costs is None:
        costs = math.fsum((fee, tax))
    # R1 stores the effective sell price, costs and P&L rounded to four decimals.
    # Slippage is already reflected in the effective prices.
    tolerance = 0.00005 * (quantity + 2) + 1e-6
    return not math.isclose(net, quantity * (sell - buy) - costs, rel_tol=0, abs_tol=tolerance)


def trade_reconciliation(shadow: Iterable[Trade], replay: Iterable[Trade], *, market: str, zone: ZoneInfo) -> dict:
    """Build CSV-ready rows. Match shared reconciliation keys, then unique ticker/date pairs.

    Repeated IDs or unresolved same-day multiples remain ambiguous. Comparisons are exact
    across known execution fields. The two price observations may have independent sources.
    """
    def key(trade: Trade) -> tuple:
        ticker = trade.ticker
        if market == "KR" and len(ticker) == 9 and ticker[:6].isdigit() and ticker[6:] in (".KS", ".KQ"):
            ticker = ticker[:6]
        return ticker, trade.opened.astimezone(zone).date().isoformat()

    shadow, replay = tuple(shadow), tuple(replay)
    def intent_id(trade: Trade, index: int) -> str | None:
        order_intent = trade.data.get("intent_id")
        return _identifier(trade.data.get("reconcile_key", order_intent) if index == 0 else order_intent)

    ids = [Counter(intent_id(trade, index) for trade in trades) for index, trades in enumerate((shadow, replay))]
    shared = (ids[0].keys() & ids[1].keys()) - {None}
    unique = {value for value in shared if ids[0][value] == ids[1][value] == 1}
    by_intent = {intent_id(trade, 1): trade for trade in replay}
    groups = defaultdict(lambda: ([], []))
    pairs = []
    for index, trades in enumerate((shadow, replay)):
        for trade in trades:
            intent = intent_id(trade, index)
            if intent in unique:
                if index == 0:
                    method = "RECONCILE_KEY" if "reconcile_key" in trade.data else "INTENT_ID"
                    pairs.append((trade, by_intent[intent], method))
            elif intent is not None and (ids[0][intent] > 1 or ids[1][intent] > 1):
                pairs.append((trade, None, "AMBIGUOUS") if index == 0 else (None, trade, "AMBIGUOUS"))
            else:
                groups[key(trade)][index].append(trade)
    for _, (left, right) in sorted(groups.items()):
        if len(left) == len(right) == 1:
            pairs.append((left[0], right[0], "TICKER_ENTRY_SESSION"))
        else:
            pairs.extend((trade, None, "SHADOW_ONLY" if not right else "AMBIGUOUS") for trade in left)
            pairs.extend((None, trade, "REPLAY_ONLY" if not left else "AMBIGUOUS") for trade in right)
    ledger_rows, month_deltas, month_gross = [], defaultdict(list), defaultdict(list)
    for shadow_trade, replay_trade, match_method in pairs:
        ticker, day = key(shadow_trade or replay_trade)
        left_detail = (
            _trade_detail(shadow_trade, intent_id(shadow_trade, 0), zone, shadow=True) if shadow_trade else {}
        )
        right_detail = (
            _trade_detail(replay_trade, intent_id(replay_trade, 1), zone, shadow=False) if replay_trade else {}
        )
        mismatches, missing = [], []
        status = match_method
        if shadow_trade and replay_trade:
            if match_method != "RECONCILE_KEY":
                missing.append("reconcile_key")
            if left_detail["fill_price_evidence"] is None or right_detail["fill_price_evidence"] is None:
                missing.append("fill_price_evidence")
            for field in (*_TRADE_LABELS, "intent_id", *_TRADE_NUMBERS, *_TRADE_TIME):
                one, two = left_detail[field], right_detail[field]
                if one is None or two is None:
                    missing.append(field)
                elif one != two:
                    mismatches.append(field)
            if key(shadow_trade)[0] != key(replay_trade)[0]:
                mismatches.append("ticker")
            if mismatches:
                status = "DETAIL_MISMATCH"
            elif any(_inconsistent_trade_pnl(detail) for detail in (left_detail, right_detail)):
                status = "DETAIL_INCONSISTENT"
            else:
                status = "DETAIL_NOT_AVAILABLE" if missing else "MATCH"
        amounts: dict[str, float] = defaultdict(float)
        for sign, trade in ((1, shadow_trade), (-1, replay_trade)):
            if trade is not None:
                month = trade.closed.astimezone(zone).strftime("%Y-%m")
                amounts[month] += sign * trade.pnl
        for month, amount in amounts.items():
            month_deltas[month].append(amount)
            month_gross[month].append(abs(amount))
        signed = math.fsum(amounts.values())
        ledger_rows.append({
            "market": market, "ticker": ticker, "entry_session_date": day,
            "currency": "KRW" if market == "KR" else "USD",
            "match_method": match_method, "status": status,
            "mismatches": ",".join(mismatches), "missing_fields": ",".join(missing),
            "signed_pnl_difference": signed, "absolute_pnl_difference": abs(signed),
            **{f"shadow_{field}": value for field, value in left_detail.items()},
            **{f"replay_{field}": value for field, value in right_detail.items()},
        })
    counts = Counter(row["status"] for row in ledger_rows)
    status = FAIL if counts["DETAIL_MISMATCH"] else (PASS if ledger_rows and counts["MATCH"] == len(ledger_rows) else UNKNOWN)
    mismatch_counts = Counter(field for row in ledger_rows if row["mismatches"] for field in row["mismatches"].split(","))
    return {"status": status, "tolerance": "EXACT", "rows": ledger_rows, "counts": dict(counts),
            "mismatch_counts": dict(mismatch_counts),
            "monthly_pnl_difference": {month: {"net": math.fsum(values), "gross": math.fsum(month_gross[month])}
                                       for month, values in sorted(month_deltas.items())}}


def _reconcile(
    replay: Replay, ledger: Ledger, points: list[Equity], cutoff: datetime, zone: ZoneInfo, calendar: Calendar,
    min_trades: int,
) -> dict:
    if ledger.status != PASS:
        return {"status": ledger.status, "reasons": [ledger.reason]}
    summary = replay.summary or {}
    rows, closed = summary.get("trades"), summary.get("closed_trades")
    if not isinstance(rows, list) or type(closed) is not int or closed != len(rows):
        return {"status": UNKNOWN, "reasons": ["REPLAY_TRADE_HISTORY_INCOMPLETE"]}
    first, last = replay.first, replay.last
    period = {"first": first, "last": last, "cutoff": cutoff, "zone": zone}
    shadow, shadow_invalid = _trades_in_period(ledger.trades, **period)
    reproduced, replay_invalid = _trades_in_period(rows, **period)
    left, right = _trade_counts(shadow, zone), _trade_counts(reproduced, zone)
    matched, union = sum((left & right).values()), sum((left | right).values())
    rate = 100 * matched / union if union else None
    reasons = []
    checks = []
    if rate is None or shadow_invalid or replay_invalid:
        checks.append(UNKNOWN)
        reasons.append("TRADE_MATCH_EVIDENCE_INCOMPLETE")
    elif rate < MEASUREMENT_CRITERIA["min_match_rate_pct"]:
        checks.append(FAIL)
        reasons.append("TRADE_MATCH_RATE_TOO_LOW")
    elif union < min_trades:
        checks.append(UNKNOWN)
        reasons.append("RECONCILIATION_SAMPLE_TOO_SMALL")

    shadow_capital = _baseline_nav(ledger, points, calendar.opening(first), first, zone, calendar)
    replay_capital = _number(summary.get("initial_capital"))
    monthly, difference = None, None
    if shadow_capital is None or replay_capital is None or replay_capital <= 0 or shadow_invalid or replay_invalid:
        checks.append(UNKNOWN)
        reasons.append("RECONCILIATION_PNL_UNVERIFIED")
    else:
        try:
            shadow_pnl, replay_pnl = _monthly_pnl(shadow, zone, shadow_capital), _monthly_pnl(reproduced, zone, replay_capital)
            monthly = {
                month: shadow_pnl.get(month, 0.0) - replay_pnl.get(month, 0.0)
                for month in sorted(shadow_pnl.keys() | replay_pnl.keys())
            }
            difference = math.fsum(monthly.values())
            if not math.isfinite(difference) or not all(math.isfinite(value) for value in monthly.values()):
                raise ValueError("nonfinite difference")
        except (ValueError, OverflowError):
            checks.append(UNKNOWN)
            reasons.append("RECONCILIATION_PNL_UNVERIFIED")
            monthly, difference = None, None
        if monthly is not None and any(
            abs(value) > MEASUREMENT_CRITERIA["max_monthly_pnl_difference_pct_points"] + 1e-9
            for value in monthly.values()
        ):
            checks.append(FAIL)
            reasons.append("MONTHLY_PNL_DIFFERENCE_TOO_LARGE")
    market = next(market for market, timezone_name in MARKET_ZONES.items() if timezone_name == zone.key)
    try:
        detail = trade_reconciliation(shadow, reproduced, market=market, zone=zone)
    except (ValueError, OverflowError):
        detail = {"status": UNKNOWN, "reason": "DETAIL_PNL_ARITHMETIC_UNVERIFIED", "rows": []}
    future_sources = sum(
        1 for trade in reproduced for field in ("original_decision_finished_at", "candidate_available_at")
        if field in trade.data and ((stamp := _instant(trade.data[field])) is None or stamp >= trade.opened)
    )
    future_rows = sum(any(stamp is not None and stamp > cutoff for stamp in
                          (_instant(_object(row).get(field)) for field in _TRADE_TIME)) for row in rows)
    return {
        "status": _combined(checks), "reasons": reasons, "version": RECONCILIATION_VERSION,
        "detail": detail, "replay_future_trades": future_rows, "replay_future_source_receipts": future_sources,
        "matched_trades": matched, "match_rate_pct": rate, "reconciled_trades": union,
        "shadow_closed_trades": len(shadow), "replay_closed_trades": len(reproduced),
        "shadow_only": _unmatched(left - right), "replay_only": _unmatched(right - left),
        "shadow_invalid_trades": shadow_invalid, "replay_invalid_trades": replay_invalid,
        "period_pnl_difference_pct_points": difference, "monthly_pnl_difference_pct_points": monthly,
    }


def _measurement_gate(
    replays: list[Replay], ledger: Ledger, points: list[Equity], cutoff: datetime,
    zone: ZoneInfo, calendar: Calendar | None, shadow_policy_hash: str | None, min_trades: int,
    shadow_policy_effective: datetime | None = None, historical_seasons: dict[Path, Season] | None = None,
) -> dict:
    results, reasons = [], []
    for replay in replays:
        result = {"path": str(replay.source.path), "status": replay.status}
        if replay.status != PASS:
            results.append({**result, "reason": replay.reason})
            reasons.append(replay.reason)
            continue
        summary = replay.summary or {}
        manifest = _object(summary.get("experiment_manifest"))
        revision = _identifier(manifest.get("code_revision"))
        digest = _identifier(manifest.get("policy_sha256"))
        history = (historical_seasons or {}).get(replay.source.path)
        effective = history.effective if history else shadow_policy_effective
        policy_hash = (history.execution_policy_hash if history.status == PASS else None) if history else shadow_policy_hash
        policy_known = policy_hash is not None and (effective is None or effective <= calendar.opening(replay.first))
        if not policy_known:
            provenance, provenance_reason = UNKNOWN, "SHADOW_POLICY_UNVERIFIED"
        elif not revision or not digest:
            provenance, provenance_reason = UNKNOWN, "REPLAY_PROVENANCE_UNVERIFIED"
        elif digest != policy_hash:
            provenance, provenance_reason = FAIL, "REPLAY_POLICY_MISMATCH"
        else:
            provenance, provenance_reason = PASS, ""
        minute = _minute_check(summary)
        reconciliation = _reconcile(replay, ledger, points, cutoff, zone, calendar, min_trades)
        details = reconciliation.get("detail")
        detail_check = details["status"] if details else UNKNOWN
        checks = [minute["status"], reconciliation["status"], provenance]
        if details is not None:
            checks.append(detail_check)
            if detail_check != PASS:
                reasons.append("TRADE_DETAIL_MISMATCH" if detail_check == FAIL else "DETAIL_NOT_AVAILABLE")
        if reconciliation.get("replay_future_trades"):
            checks.append(UNKNOWN)
            reasons.append("REPLAY_TRADE_AFTER_AS_OF")
        if reconciliation.get("replay_future_source_receipts"):
            checks.append(UNKNOWN)
            reasons.append("REPLAY_SOURCE_NOT_AVAILABLE_AT_ENTRY")
        results.append({
            **result,
            "status": UNKNOWN if provenance_reason == "SHADOW_POLICY_UNVERIFIED" else _combined(checks),
            "period": {"start": replay.first.isoformat(), "end": replay.last.isoformat()},
            "minute": minute, "reconciliation": reconciliation,
            "provenance": {"status": provenance, "reason": provenance_reason, "code_revision": revision,
                           "policy_sha256": digest},
        })
        if provenance_reason:
            reasons.append(provenance_reason)
    # A supplied daily comparison can still diagnose discrepancies. When
    # minute evidence is supplied, use its own reconciliation and provenance.
    preferred = [
        result for result in results
        if "minute" not in result or result["minute"]["status"] != NOT_AVAILABLE
    ] or results
    for result in preferred:
        if "minute" in result:
            if result["minute"]["reason"]:
                reasons.append(result["minute"]["reason"])
            reasons.extend(result["reconciliation"]["reasons"])
    return _gate(
        _combined(result["status"] for result in preferred) if preferred else NOT_AVAILABLE,
        {**MEASUREMENT_CRITERIA, "min_reconciled_trades": min_trades}, {"replays": results}, [*(r.source.path for r in replays), *ledger.files],
        *(reasons if replays else ["REPLAY_NOT_AVAILABLE"]),
    )


def _signal_gate(source: Artifact | None, market: str, cutoff: datetime) -> tuple[dict, Path | None]:
    criteria = {"required_verdict": PASS, "schema": "tradingagents.signal-alpha/v1", "market": market}
    paths = [source.path] if source else []
    if source is None or source.status == NOT_AVAILABLE:
        return _gate(NOT_AVAILABLE, criteria, {"verdict": NOT_AVAILABLE}, paths, "SIGNAL_AUDIT_NOT_AVAILABLE"), None
    raw = source.data or {}
    parameters = _object(raw.get("parameters"))
    audit_time = _instant(parameters.get("as_of"))
    if (raw.get("schema") != criteria["schema"] or parameters.get("market") != market
            or audit_time is None or audit_time > cutoff):
        return _gate(UNKNOWN, criteria, {"verdict": None}, paths, "SIGNAL_AUDIT_UNVERIFIED"), None
    verdict = _object(raw.get("gate")).get("verdict")
    if verdict not in (PASS, FAIL, "INCONCLUSIVE"):
        return _gate(UNKNOWN, criteria, {"verdict": None}, paths, "SIGNAL_AUDIT_UNVERIFIED"), None
    status = UNKNOWN if verdict == "INCONCLUSIVE" else verdict
    return _gate(status, criteria, {"verdict": verdict, "as_of": audit_time.isoformat()}, paths), source.path


def _criteria(inputs: Inputs, source: Artifact | None) -> PromotionCriteria | None:
    if source is None:
        return load_promotion_criteria(None)
    if source.status != PASS:
        return None
    try:
        criteria = load_promotion_criteria(source.path)
        counts = (criteria.min_sessions, criteria.min_closed_trades)
        limits = (criteria.min_trade_nav_pct, criteria.min_profit_factor)
        returns = (criteria.min_excess_return_pct, criteria.min_total_return_pct)
        flags = (criteria.require_drawdown_not_worse, criteria.require_exposure_adjusted_drawdown)
        if (any(type(n) is not int for n in counts) or any(_number(n) is None or n < 0 for n in limits)
                or any(_number(n) is None for n in returns) or any(type(flag) is not bool for flag in flags)
                or not inputs.unchanged(source.path)):
            return None
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        return None
    return criteria


def _benchmark(
    replays: list[Replay], days: list[date], market: str,
) -> tuple[float | None, float | None, list[Path]]:
    if not days:
        return None, None, []
    first, last = days[0], days[-1]
    candidates: dict[float, list[tuple[float | None, Path]]] = defaultdict(list)
    tickers = ("069500", "069500.KS") if market == "KR" else (BENCHMARKS[market],)
    for replay in replays:
        if replay.status != PASS or (replay.first, replay.last) != (first, last):
            continue
        block = replay.benchmark or {}
        total, drawdown = _number(block.get("total_return_pct")), _number(block.get("max_drawdown_pct"))
        raw_coverage = block.get("coverage")
        coverage = _object(raw_coverage)
        if raw_coverage is not None and (_day(coverage.get("first_priced")) != first
                                        or _day(coverage.get("last_priced")) != last
                                        or coverage.get("missing_endpoint") is not None):
            continue
        if block.get("ticker") not in tickers or block.get("comparable") is False or total is None or total < -100:
            continue
        price_basis = _object((replay.summary or {}).get("price_basis"))
        action_warnings = _object(price_basis.get("suspected_corporate_actions"))
        if (any(action_warnings.get(ticker) for ticker in tickers)
                or ("path_complete" in block and block["path_complete"] is not True)
                or type(coverage.get("priced_sessions")) is not int or coverage["priced_sessions"] != len(days)
                or type(coverage.get("requested_sessions")) is not int or coverage["requested_sessions"] != len(days)
                or drawdown is None or not -100 <= drawdown <= 0):
            drawdown = None
        candidates[total].append((drawdown, replay.source.path))
    paths = [path for values in candidates.values() for _, path in values]
    if len(candidates) != 1:
        return None, None, paths
    (total, values), = candidates.items()
    mdds = {drawdown for drawdown, _ in values if drawdown is not None}
    return total, next(iter(mdds)) if len(mdds) == 1 else None, paths


def _panel_benchmark(
    panel: Artifact | None, market: str, days: list[date],
) -> tuple[float | None, float | None, list[Path], dict[str, Any] | None]:
    """Keep an endpoint return and a complete-path drawdown as separate measurements."""
    if panel is None or panel.status != PASS or not days:
        return None, None, [], None
    try:
        loader = archived_bars_loader(panel.path, market)
        bars = loader(market, BENCHMARKS[market], days[0], days[-1])
        actions = _suspected_corporate_actions({day: bars[day] for day in days if day in bars})
        block = _benchmark_summary(lambda *_: bars, market, BENCHMARKS[market], days)
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        return None, None, [panel.path], None
    total = _number(block.get("total_return_pct"))
    drawdown = None if actions else _number(block.get("max_drawdown_pct"))
    source = {"source": "DAILY_PANEL", "path": str(panel.path), "price_basis": "unadjusted",
              "coverage": block["coverage"], "suspected_corporate_actions": actions,
              "mdd_status": PASS if drawdown is not None else UNKNOWN}
    return total, drawdown, [panel.path], source


def _project_session_date(
    calendar: Calendar, eligible: list[date], recorded: list[Equity], cutoff: datetime,
) -> str | None:
    if len(recorded) >= SESSION_TARGET:
        return recorded[SESSION_TARGET - 1].day.isoformat()
    remaining = SESSION_TARGET - len(recorded)
    future = [day for day in eligible if calendar.closing(day) > cutoff]
    return future[remaining - 1].isoformat() if len(future) >= remaining else None


def _forward_gate(
    ledger: Ledger, points: list[Equity], invalid_equity: list[date | None], season: Season,
    criteria: PromotionCriteria | None, replays: list[Replay], signal_path: Path | None,
    market: str, zone: ZoneInfo, cutoff: datetime, calendar: Calendar | None, evidence: list[Path],
    signal_hash: str | None, panel: Artifact | None = None,
) -> dict:
    thresholds = {
        key: value for key, value in asdict(criteria).items() if key not in ("core_account", "satellite_steps_pct")
    } if criteria else {}
    effective = season.effective
    actual = {
        "season_started_at": season.original.isoformat() if season.original else None,
        "effective_season_started_at": effective.isoformat() if effective else None,
        "policy_hash": season.policy_hash, "policy_continuity": season.status,
        "execution_policy_hash": season.execution_policy_hash, "analysis_models": season.analysis_models,
        "sessions": None, "closed_trades": None, "estimated_63_sessions_date": None, "promotion": None,
    }
    reasons = [reason for reason in (season.reason, ledger.reason) if reason]
    if criteria is None:
        reasons.append("PROMOTION_CRITERIA_UNVERIFIED")
    if calendar is None:
        reasons.append("EXCHANGE_CALENDAR_UNVERIFIED")
    if effective is None or calendar is None or ledger.status != PASS:
        status = NOT_AVAILABLE if season.status == NOT_AVAILABLE or ledger.status == NOT_AVAILABLE else UNKNOWN
        return _gate(status, thresholds, actual, evidence, *reasons)

    try:
        today = cutoff.astimezone(zone).date()
        horizon = min(today + timedelta(days=150), calendar.exchange.last_session.date())
        if today > horizon:
            raise ValueError("as_of is beyond the exchange calendar")
        eligible = [
            day for day in calendar.days(effective.astimezone(zone).date(), horizon)
            if calendar.opening(day) >= effective
        ]
        completed = {day for day in eligible if calendar.closing(day) <= cutoff}
        recorded = sorted((point for point in points if point.day in completed and point.observed >= calendar.opening(point.day)),
                          key=lambda point: point.day)
        actual.update(
            sessions=len(recorded), expected_completed_sessions=len(completed),
            estimated_63_sessions_date=_project_session_date(calendar, eligible, recorded, cutoff),
        )
        baseline, baseline_source = (
            _baseline(ledger, points, calendar.opening(eligible[0]), eligible[0], zone, calendar)
            if recorded else (None, None))
        actual["starting_nav_source"] = baseline_source
    except (ValueError, OverflowError, IndexError):
        return _gate(UNKNOWN, thresholds, actual, evidence, *reasons, "EXCHANGE_CALENDAR_UNVERIFIED")

    if not completed:
        actual["closed_trades"] = 0
        return _gate(UNKNOWN, thresholds, actual, evidence, *reasons, "SHADOW_COMPLETED_SESSIONS_NOT_AVAILABLE")
    first, last = eligible[0], max(completed)
    actual["period"] = {"start": first.isoformat(), "end": last.isoformat()}
    actual["last_equity_session"] = recorded[-1].day.isoformat() if recorded else None
    invalid_equity_count = sum(day is None or day in completed for day in invalid_equity)
    actual["invalid_equity_rows"] = invalid_equity_count
    if len(recorded) < len(completed) or invalid_equity_count:
        reasons.append("SHADOW_EQUITY_COVERAGE_INCOMPLETE")
    trades, invalid_trades = _trades_in_period(ledger.trades, first=first, last=last, cutoff=cutoff, zone=zone)
    policy_trades = [trade for trade in trades if trade.opened >= effective]
    comparable_trades = []
    for trade in policy_trades:
        quantity, price = _number(trade.data.get("quantity")), _number(trade.data.get("buy_price"))
        if (quantity is None or quantity <= 0 or price is None or price <= 0
                or _number(quantity * price) is None or trade.closed.astimezone(zone).date() not in completed):
            invalid_trades += 1
        else:
            comparable_trades.append(trade.data)
    actual.update(
        closed_trades=len(policy_trades), invalid_trade_rows=invalid_trades,
        pre_policy_entries_excluded=len(trades) - len(policy_trades),
    )
    if invalid_trades:
        reasons.append("SHADOW_TRADE_HISTORY_INCOMPLETE")
    sessions = sorted(completed)
    benchmark_return, benchmark_drawdown, benchmark_paths = _benchmark(replays, sessions, market)
    actual["benchmark_source"] = {"source": "REPLAY"} if benchmark_return is not None else None
    if (benchmark_return is None and not benchmark_paths) or (benchmark_return is not None and benchmark_drawdown is None):
        panel_return, panel_drawdown, panel_paths, panel_source = _panel_benchmark(panel, market, sessions)
        if benchmark_return is None or (panel_return is not None and panel_return == benchmark_return):
            benchmark_return, benchmark_drawdown = panel_return, panel_drawdown
            benchmark_paths, actual["benchmark_source"] = panel_paths, panel_source
        if panel_return is None and panel_paths:
            reasons.append("BENCHMARK_PANEL_INCOMPLETE")
            if benchmark_return is None:
                benchmark_paths = []
    if benchmark_return is not None and benchmark_drawdown is None:
        reasons.append("BENCHMARK_MDD_UNVERIFIED")
    actual["benchmark_mdd_status"] = PASS if benchmark_drawdown is not None else UNKNOWN
    if _object(actual["benchmark_source"]).get("suspected_corporate_actions"):
        reasons.append("BENCHMARK_CORPORATE_ACTION_UNVERIFIED")
    evidence = [*evidence, *benchmark_paths]
    if benchmark_return is None:
        reasons.append("BENCHMARK_UNAVAILABLE" if not benchmark_paths else "BENCHMARK_CONFLICT")
    if not recorded:
        return _gate(UNKNOWN, thresholds, actual, evidence, *reasons, "SHADOW_EQUITY_NOT_AVAILABLE")
    if baseline is None:
        reasons.append("SHADOW_STARTING_NAV_UNVERIFIED")
    if criteria is None or baseline is None:
        return _gate(UNKNOWN, thresholds, actual, evidence, *reasons)

    peak, drawdown = baseline, 0.0
    for point in recorded:
        peak = max(peak, point.nav)
        drawdown = min(drawdown, (point.nav / peak - 1) * 100)
    equity_complete = (len(recorded) == len(completed) and not invalid_equity_count
                       and all(point.positions == 0 or point.observed >= calendar.closing(point.day) for point in recorded))
    actual["shadow_mdd_status"] = PASS if equity_complete else UNKNOWN
    metrics = {
        "initial_capital": baseline, "season_return_pct": (recorded[-1].nav / baseline - 1) * 100,
        "max_drawdown_pct": drawdown if equity_complete else None, "closed_trades": len(policy_trades),
        "equity_curve": [
            {"session_date": point.day.isoformat(), "nav": point.nav, "positions_value": point.positions}
            for point in recorded
        ],
    }
    record = lane_record_from_metrics(
        metrics, name="shadow", benchmark_ticker=BENCHMARKS[market], benchmark_return_pct=benchmark_return,
        benchmark_max_drawdown_pct=benchmark_drawdown, trades=comparable_trades,
    )
    exposure_complete = all(
        point.nav > 0 and point.positions is not None and 0 <= point.positions <= point.nav for point in recorded
    )
    record = replace(
        record, market=market, trades_complete=record.trades_complete and invalid_trades == 0,
        average_exposure_pct=record.average_exposure_pct if exposure_complete else None,
    )
    result = evaluate_satellite_promotion(record, criteria, signal_audit_path=signal_path)
    if signal_path is not None and result["input_hashes"]["signal_audit_sha256"] != signal_hash:
        return _gate(UNKNOWN, thresholds, actual, evidence, *reasons, "SIGNAL_AUDIT_CHANGED_DURING_READ")
    actual["promotion"] = {key: result[key] for key in ("eligible", "measured", "blockers")}
    blockers = result["blockers"]
    reasons.extend(item["code"] for item in blockers)
    if (season.status != PASS or invalid_trades or benchmark_return is None or benchmark_drawdown is None
            or not equity_complete):
        status = UNKNOWN
    elif any(item.get("status") == FAIL for item in blockers):
        status = FAIL
    elif len(recorded) < len(completed) or invalid_equity_count:
        status = UNKNOWN
    else:
        status = PASS if result["eligible"] else _combined(item["status"] for item in blockers)
    return _gate(status, thresholds, actual, evidence, *reasons)


def _verified_roundtrip(row: dict, checked_at: datetime) -> bool:
    legs = row.get("legs")
    if not isinstance(legs, list) or len(legs) != 2:
        return False
    ticker = None
    previous = None
    for raw, side in zip(legs, ("BUY", "SELL"), strict=True):
        leg = _object(raw)
        symbol = _identifier(leg.get("ticker"))
        observed, ingested = _instant(leg.get("observed_at")), _instant(leg.get("ingested_at"))
        if (symbol is None or (ticker is not None and symbol != ticker) or leg.get("side") != side
                or leg.get("status") != "FILLED" or leg.get("source") != "KIS_DEMO_BROKER_REPORT"
                or any(type(leg.get(key)) is not int or leg[key] != value for key, value in (
                    ("quantity", 1), ("filled_quantity", 1), ("remaining_quantity", 0),
                ))
                or observed is None or ingested is None or not observed <= ingested <= checked_at
                or (previous is not None and observed < previous)):
            return False
        ticker, previous = symbol, ingested
    return True


def _vts_gate(sources: list[Artifact], market: str, cutoff: datetime) -> dict:
    criteria = {"min_roundtrips": 1, "max_unresolved_unknown_count": 0, "required_reconciliation_status": "VERIFIED"}
    paths = [source.path for source in sources]
    candidates = []
    for source in sources:
        raw = source.data or {}
        if raw.get("mode") != "KIS_DEMO_ROUNDTRIP" or raw.get("real_orders_enabled") is not False:
            continue
        row = _object(_object(raw.get("markets")).get(market))
        checked, published = _instant(row.get("checked_at")), _instant(raw.get("checked_at"))
        if checked is not None and published is not None and checked <= published <= cutoff:
            candidates.append((checked, row, source.path))
    if not candidates:
        missing = all(source.status == NOT_AVAILABLE for source in sources)
        return _gate(
            NOT_AVAILABLE if missing else UNKNOWN, criteria,
            {"receipt_status": "NOT_STARTED" if missing else None, "roundtrips": None,
             "unresolved_unknown_count": None, "reconciliation_status": None},
            paths, "NOT_STARTED" if missing else "VTS_RECEIPT_UNVERIFIED",
        )
    latest, row, path = max(candidates, key=lambda candidate: candidate[0])
    if any(checked == latest and record != row for checked, record, _ in candidates):
        return _gate(UNKNOWN, criteria, {}, paths, "VTS_RECEIPTS_CONFLICT")
    receipt_status = row.get("status")
    if receipt_status not in ("VERIFIED", "ATTENTION", "BLOCKED", "WAITING_SESSION", "RUNNING", "WAITING_POLICY_CAPACITY"):
        receipt_status = None
    legs = row.get("legs")
    unknown_count = sum(_object(leg).get("status") == "UNKNOWN" for leg in legs) if isinstance(legs, list) else 0
    if row.get("blocker") in ("ORDER_UNKNOWN", "ORDER_REPORT_UNKNOWN"):
        unknown_count = max(1, unknown_count)
    verified = receipt_status == "VERIFIED" and not unknown_count and _verified_roundtrip(row, latest)
    actual = {
        "receipt_status": receipt_status, "checked_at": latest.isoformat(),
        "roundtrips": 1 if verified else (0 if receipt_status and receipt_status != "VERIFIED" else None),
        "unresolved_unknown_count": 0 if verified else unknown_count or None,
        "reconciliation_status": "VERIFIED" if verified else UNKNOWN,
    }
    if verified:
        return _gate(PASS, criteria, actual, [path])
    if unknown_count:
        return _gate(FAIL, criteria, actual, [path], "VTS_UNKNOWN_UNRESOLVED")
    return _gate(UNKNOWN, criteria, actual, [path], "VTS_ROUNDTRIP_UNVERIFIED")


def _decimal(value: Any) -> Decimal:
    if type(value) not in (int, str):
        raise ValueError("expected integer or decimal string")
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError("expected a finite number")
    return number


def _limits_gate(source: Artifact | None, market: str, cutoff: datetime) -> dict:
    thresholds = {"configured_limits_required": True, "market": market}
    paths = [source.path] if source else []
    if source is None or source.status == NOT_AVAILABLE:
        return _gate(NOT_AVAILABLE, thresholds, {"configured": False}, paths, "LIMITS_NOT_SET")
    raw = source.data or {}
    effective = _instant(raw.get("effective_at"))
    if effective is None or effective > cutoff:
        return _gate(UNKNOWN, thresholds, {"configured": None}, paths, "LIMITS_EFFECTIVE_TIME_UNVERIFIED")
    limits = LiveRiskLimits(**{field.name: raw[field.name] for field in fields(LiveRiskLimits) if field.name in raw})
    markets = limits.allowed_markets
    caps = {"KR": limits.satellite_cap_krw, "US": limits.satellite_cap_usd}
    percents = (limits.max_trade_risk_pct, limits.max_daily_loss_pct, limits.max_symbol_weight_pct)
    if not isinstance(markets, list) or any(value not in tuple(MARKET_ZONES) for value in markets):
        return _gate(UNKNOWN, thresholds, {"configured": None}, paths, "LIMITS_UNVERIFIED")
    if not markets or any(value is None for value in (
        *percents, limits.max_drawdown_pct, limits.max_daily_new_buys, *(caps[m] for m in markets),
    )):
        return _gate(NOT_AVAILABLE, thresholds, {"configured": False}, paths, "LIMITS_NOT_SET")
    try:
        valid = (
            all(_decimal(caps[m]) > 0 for m in markets)
            and all(0 < _decimal(percent) <= 100 for percent in percents)
            and -100 <= _decimal(limits.max_drawdown_pct) < 0
            and type(limits.max_daily_new_buys) is int and limits.max_daily_new_buys >= 0
        )
    except (InvalidOperation, ValueError):
        valid = False
    if not valid:
        return _gate(UNKNOWN, thresholds, {"configured": None}, paths, "LIMITS_UNVERIFIED")
    if market not in markets:
        return _gate(FAIL, thresholds, {"configured": False}, paths, "MARKET_NOT_IN_LIMITS")
    return _gate(PASS, thresholds, {"configured": True, "effective_at": effective.isoformat()}, paths)


def build_readiness_report(
    *, market: str, archive: Path, runtime: Path, as_of: datetime | str,
    replay_paths: Sequence[Path] = (), signal_audit_path: Path | None = None,
    criteria_path: Path | None = None, live_limits_path: Path | None = None,
    daily_bars_path: Path | None = None, min_reconciled_trades: int | None = None,
) -> dict:
    """Read local evidence and compute all five independent gate states."""
    cutoff = _instant(as_of)
    if market not in MARKET_ZONES or cutoff is None:
        raise ValueError("market must be KR or US and as_of must be ISO with a UTC offset")
    zone = ZoneInfo(MARKET_ZONES[market])
    archive, runtime = Path(archive).absolute(), Path(runtime).absolute()
    inputs = Inputs()
    ledger = _read_ledger(inputs, archive / "paper" / "autotrader.sqlite", market)
    points, invalid_equity = _equity_points(ledger, cutoff, zone)
    policy = inputs.json(runtime / "autotrader" / "enabled.json")
    history = inputs.json(runtime / "autotrader" / "policy-history.json")
    season = _check_current_policy(_read_season(policy, history, market, zone, cutoff), policy, cutoff)
    min_trades = MEASUREMENT_CRITERIA["min_reconciled_trades"] if min_reconciled_trades is None else min_reconciled_trades
    if type(min_trades) is not int or min_trades < 1:
        raise ValueError("min_reconciled_trades must be a positive integer")
    panel_path = daily_bars_path or archive / "replay" / f"daily-bars-{market.lower()}.json"
    panel = inputs.json(panel_path)
    try:
        calendar = Calendar(market, get_exchange_calendar(default_calendar_name(market)))
    except (ImportError, ValueError, OSError):
        calendar = None
    sources = [inputs.json(path) for path in dict.fromkeys(replay_paths)]
    replays = [_read_replay(source, market, cutoff, calendar) for source in sources]
    historical_seasons = {}
    if calendar is not None:
        for replay in replays:
            if replay.status == PASS:
                period_end = min(cutoff, calendar.closing(replay.last))
                historical_seasons[replay.source.path] = _check_current_policy(
                    _read_season(policy, history, market, zone, period_end), policy, period_end,
                )
    signal = inputs.json(signal_audit_path) if signal_audit_path is not None else None
    signal_gate, valid_signal_path = _signal_gate(signal, market, cutoff)
    criteria_source = inputs.json(criteria_path) if criteria_path is not None else None
    criteria = _criteria(inputs, criteria_source)
    forward_files = [
        *(ledger.files or (ledger.path,)), policy.path, history.path,
        *(source.path for source in (signal, criteria_source) if source is not None),
    ]
    vts = [
        inputs.json(archive / "paper" / "kis-roundtrip-validation.json"),
        inputs.json(runtime / "kis-validation" / "roundtrip-status.json"),
    ]
    limits = inputs.json(live_limits_path) if live_limits_path is not None else None
    gates = {
        "0": _measurement_gate(replays, ledger, points, cutoff, zone, calendar,
                               season.execution_policy_hash if season.status == PASS else None, min_trades, season.effective,
                               historical_seasons),
        "1": signal_gate,
        "2": _forward_gate(
            ledger, points, invalid_equity, season, criteria, replays, valid_signal_path, market, zone, cutoff, calendar,
            forward_files, inputs.hashes.get(str(valid_signal_path)), panel,
        ),
        "3": _vts_gate(vts, market, cutoff),
        "4": _limits_gate(limits, market, cutoff),
    }
    blocked = next((key for key, gate in gates.items() if gate["status"] != PASS), None)
    return {
        "schema": SCHEMA, "market": market, "as_of": cutoff.isoformat(),
        "code_revision": _code_revision(), "input_hashes": inputs.hashes,
        "gates": gates, "verdict": PASS if blocked is None else f"BLOCKED_BY_GATE_{blocked}",
    }


_GATE_NAMES = ("측정 신뢰", "신호 우위", "전진 모의 운용", "증권사 모의투자(VTS)", "실계좌 위험 한도")
_NEXT_STEPS = (
    "같은 기간의 분봉 재현 결과와 전진 모의 거래를 대조하고, 누락된 청산이나 월별 손익 차이를 확인하세요.",
    "같은 시장과 기준 시각에 사용할 수 있는 신호 감사 결과를 확인하세요.",
    "정책 적용 이력, 순자산 기록, 같은 기간의 지수 근거를 확인하고 모의 운용 표본을 쌓으세요.",
    "증권사 모의투자의 매수·매도 대사 기록과 미해결 상태를 확인하세요.",
    "소유자가 정한 해당 시장의 위험 한도 설정을 확인하세요.",
)


def _format_number(value: Any, unit: str = "") -> str:
    return f"{value:.2f}{unit}" if _number(value) is not None else "미확인"


def _markdown(report: dict) -> str:
    gates = report["gates"]
    replays = gates["0"]["actual"]["replays"]
    sample = next((r for r in replays if r.get("status") == FAIL and "reconciliation" in r),
                  next((r for r in replays if "reconciliation" in r), {}))
    reconciliation = sample.get("reconciliation") or {}
    forward = gates["2"]["actual"]
    metrics = (forward["promotion"] or {}).get("measured") or {}
    vts = gates["3"]["actual"]
    estimated = forward["estimated_63_sessions_date"]
    pf = "이익만 관측" if metrics.get("profit_factor_unbounded") else _format_number(metrics.get("profit_factor"))
    notes = (
        f"재현 {len(replays)}개, 청산 일치율 {_format_number(reconciliation.get('match_rate_pct'), '%')}, "
        f"기간 손익 차이 {_format_number(reconciliation.get('period_pnl_difference_pct_points'), '%p')}",
        f"감사 판정 {gates['1']['actual']['verdict'] or '미확인'}",
        f"기록 {forward['sessions'] if forward['sessions'] is not None else '미확인'}세션, "
        f"청산 {forward['closed_trades'] if forward['closed_trades'] is not None else '미확인'}건, "
        f"순수익 {_format_number(metrics.get('total_return_pct'), '%')}, "
        f"노출 보정 초과 {_format_number(metrics.get('exposure_adjusted_excess_pct'), '%p')}, "
        f"손익비 {pf}, 최대 낙폭 {_format_number(metrics.get('max_drawdown_pct'), '%')}, "
        f"손절 비율 {_format_number(metrics.get('stop_exit_share_pct'), '%')}",
        f"왕복 {vts.get('roundtrips') if vts.get('roundtrips') is not None else '미확인'}건, "
        f"기록 {vts.get('receipt_status') or '미확인'}",
        "해당 시장의 한도 확인" if gates["4"]["actual"]["configured"] else "해당 시장의 한도 미확인",
    )
    market = "한국" if report["market"] == "KR" else "미국"
    lines = [
        f"# {market} 자동매매 준비도", "", f"분석 기준 시각 `{report['as_of']}`", "",
        f"**전체 판정 `{report['verdict']}`**", "",
        "| 관문 | 판정 | 확인한 내용 |", "| --- | --- | --- |",
    ]
    for index, (name, note) in enumerate(zip(_GATE_NAMES, notes, strict=True)):
        status = gates[str(index)]["status"]
        lines.append(f"| {index} {name} | {status} | {note} |")
    lines.extend([
        "", f"63세션 도달 예상일은 {estimated or '미확인'}입니다.", "",
        "PASS는 기준 충족, FAIL은 기준 미달, UNKNOWN은 판정 보류, NOT_AVAILABLE은 근거 없음입니다.", "",
        "## 다음에 할 일", "",
    ])
    first_block = next((index for index, gate in enumerate(gates.values()) if gate["status"] != PASS), None)
    if first_block is not None:
        lines.append(f"- 관문 {first_block}부터 확인하세요. {_NEXT_STEPS[first_block]}")
    lines.extend([
        "- 거래별 미일치와 적용 기준은 같은 폴더의 `readiness.json`에서 확인할 수 있습니다.",
        "", "이 보고서는 근거 확인용입니다. 주문 권한과 운용 모드는 별도 운영 절차에서 관리합니다.", "",
    ])
    return "\n".join(lines)


def write_readiness_report(report: dict, output_dir: Path) -> None:
    """Publish complete files in a fresh output directory."""
    files = {
        "readiness.json": (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"),
        "readiness.ko.md": _markdown(report).encode("utf-8"),
    }
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    written = []
    try:
        for name, payload in files.items():
            path = output_dir / name
            atomic_write_bytes(path, payload)
            written.append(path)
    except OSError:
        for path in written:
            path.unlink(missing_ok=True)
        output_dir.rmdir()
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market", choices=tuple(MARKET_ZONES), required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--as-of", required=True, help="ISO timestamp with UTC offset")
    parser.add_argument("--output-dir", type=Path, required=True, help="new report directory")
    parser.add_argument("--replay", type=Path, action="append", default=[], help="local replay JSON, repeatable")
    parser.add_argument("--signal-audit", type=Path)
    parser.add_argument("--criteria", type=Path)
    parser.add_argument("--live-limits", type=Path, help="local report-only F3 limits JSON")
    parser.add_argument("--daily-bars", type=Path,
                        help="unadjusted daily panel for the index return (default: ARCHIVE/replay/daily-bars-<market>.json)")
    parser.add_argument("--min-reconciled-trades", type=int, default=MEASUREMENT_CRITERIA["min_reconciled_trades"])
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()
    if any(output.is_relative_to(path.resolve()) for path in (args.archive, args.runtime)):
        parser.error("output directory must be outside the archive and runtime inputs")
    if output.exists():
        parser.error("output directory already exists")
    try:
        report = build_readiness_report(
            market=args.market, archive=args.archive, runtime=args.runtime, as_of=args.as_of,
            replay_paths=args.replay, signal_audit_path=args.signal_audit, criteria_path=args.criteria,
            live_limits_path=args.live_limits, daily_bars_path=args.daily_bars,
            min_reconciled_trades=args.min_reconciled_trades,
        )
        write_readiness_report(report, output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(report["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
