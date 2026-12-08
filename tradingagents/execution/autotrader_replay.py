"""Replay archived research runs through the real shadow autotrader.

The existing ``tradingagents.backtest`` scores decisions; it never buys, sizes,
stops or pays costs, so it cannot say what following the reports would have
earned. This module answers that question with the *same* code that trades the
shadow lane: it copies the archived ``run.json`` and
``portfolio_candidates.json`` files into a scratch archive, steps a fake clock
through each exchange session and lets :class:`PrismAutoTrader` queue, fill and
exit using the same policy. The default uses historical daily bars. Minute
mode reads the C2 archive and resolves fills at the next regular minute open
after a five-minute check.

Intraday path per session (conservative for a long-only book):

1. open + 1 minute: every quote is the session open (gap fills, gap stops).
2. midday: held names are quoted at the session low, so a stop that the
   five-minute lane would have hit is hit here too. Names not held get no
   quote, so no entry is filled at a favourable intraday low.
3. afternoon: a name that is still held and whose session high reached its
   target is quoted at the target price (a limit sell fills at its limit, never
   at the high). The stop is always tested first, so a day that touched both
   levels counts as stopped out: the order inside a day is unknown.
4. close - 1 minute: every quote is the session close.

A stop fills at the low, not at the stop price, so losses are overstated. The
summary says so. Fees, slippage and the KR sell tax come from the policy.
"""
from __future__ import annotations

from bisect import bisect_left
from contextlib import closing
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from functools import partial
import hashlib
import json
import re
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
from typing import Any, Callable, Iterable, Mapping
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json
from tradingagents.charting.bars import finite, instant
from tradingagents.dataflows.intraday.us_symbols import canonical_symbol
from tradingagents.dataflows.minute_store import load_minute_bars

from .exit_design_plan import ATR_SESSIONS, ExitDesign
from .minute_replay import CHECK_INTERVAL, MIN_COVERAGE, MinuteBarsLoader, MinuteReplay, summarize_exits
from .prism_autotrader import (
    DEFAULT_MARKET_REGIME,
    ENTRY_MODES,
    MARKET_ZONES,
    RULES_HISTORY_CALENDAR_DAYS,
    AutotraderPolicy,
    PrismAutoTrader,
    policy_payload,
    risk_exit_reason,
    summarize_profit_capture,
)
from .rules_signal import PURE_RULES_PARAMETERS, pure_rules_trade_plan

REPLAY_SCHEMA = "tradingagents.autotrader-replay/v1"
PRICE_MODES = ("daily", "minute")
BENCHMARKS = {"KR": "069500", "US": "SPY"}  # KODEX 200, SPDR S&P 500
KR_DOMESTIC_EQUITY_ETF = "kr_domestic_equity_etf"
PURE_RULES = "pure_rules"
# Individual securities in the repo's published 2019 ETF cohort (research_sources.UNIVERSE).
REPRESENTATIVE_TICKERS = {
    "KR": ("000660", "005380", "005930", "035420", "055550"),
    "US": ("AAPL", "AMZN", "BRK-B", "META", "MSFT"),
}
MFE_NOTE = "최대 유리 변동(MFE)은 재현 보유 구간의 시가·저가·도달한 목표가·종가에서 관측한 하한입니다."


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True)
class VolumeBar(Bar):
    """A daily candle with reported share volume; legacy Bar serializes as OHLC."""

    volume: float | None = None


BarsLoader = Callable[[str, str, date, date], Mapping[date, Bar]]


def _price_bar(opening: Any, high: Any, low: Any, close: Any, volume: Any = None) -> Bar | None:
    prices = [finite(value) for value in (opening, high, low, close)]
    if any(value is None for value in prices):
        return None
    o, h, l, c = prices
    if not 0 < l <= min(o, c) <= max(o, c) <= h:
        return None
    volume = finite(volume)
    if volume is not None and volume >= 0:
        return VolumeBar(o, h, l, c, volume)
    return Bar(o, h, l, c)


def _replay_ticker(value: Any, market: str) -> str | None:
    if not isinstance(value, str):
        return None
    ticker = canonical_symbol(value)
    if market == "KR":
        return ticker[:6] if re.fullmatch(r"[0-9]{6}(?:\.(?:KS|KQ))?", ticker) else None
    return ticker if re.fullmatch(r"[A-Z][A-Z0-9.-]{0,14}", ticker) else None


def archived_bars_loader(path: Path, market: str, *, raw: bytes | None = None) -> BarsLoader:
    """Open a frozen, unadjusted daily price panel for an offline replay."""
    market = market.upper()
    payload = json.loads(Path(path).read_bytes() if raw is None else raw)
    if (not isinstance(payload, dict) or payload.get("market") != market
            or payload.get("price_basis") != "unadjusted" or not isinstance(payload.get("rows"), list)):
        raise ValueError(f"{path}: expected {market} unadjusted daily price rows")
    prices: dict[str, dict[date, Bar]] = {}
    conflicts: set[tuple[str, date]] = set()
    for row in payload["rows"]:
        if not isinstance(row, dict) or (ticker := _replay_ticker(row.get("ticker"), market)) is None:
            continue
        try:
            day = date.fromisoformat(row.get("date"))
        except (TypeError, ValueError):
            continue
        bar = _price_bar(row.get("open"), row.get("high"), row.get("low"), row.get("close"), row.get("volume"))
        key = ticker, day
        if day.isoformat() != row["date"] or bar is None or key in conflicts:
            continue
        by_day = prices.setdefault(ticker, {})
        if day in by_day and by_day[day] != bar:
            prior = by_day[day]
            if (bar.open, bar.high, bar.low, bar.close) == (prior.open, prior.high, prior.low, prior.close):
                by_day[day] = Bar(bar.open, bar.high, bar.low, bar.close)
                continue
            conflicts.add(key)
            del by_day[day]
        else:
            by_day[day] = bar

    def load(request_market: str, ticker: str, start: date, end: date) -> dict[date, Bar]:
        if request_market.upper() != market:
            return {}
        return {day: bar for day, bar in prices.get(_replay_ticker(ticker, market), {}).items() if start <= day <= end}

    return load


def _rules_universe(path: Path | None, market: str) -> tuple[tuple[str, ...], str | None]:
    if path is None:
        return REPRESENTATIVE_TICKERS[market], None
    raw = Path(path).read_bytes()
    values = json.loads(raw)
    if not isinstance(values, list) or not values:
        raise ValueError(f"{path}: expected a nonempty JSON list of {market} tickers")
    tickers = {_replay_ticker(value, market) for value in values}
    if None in tickers:
        raise ValueError(f"{path}: invalid {market} ticker")
    return tuple(sorted(ticker for ticker in tickers if ticker is not None)), hashlib.sha256(raw).hexdigest()


@dataclass
class _PreparedRuns:
    """A read-only snapshot shared by otherwise independent research ledgers."""

    root: Path
    receipts: list[dict[str, Any]]
    reports: dict = field(default_factory=dict)
    lineages: dict = field(default_factory=dict)


@dataclass(frozen=True)
class _ReplayStudy:
    prepared: _PreparedRuns
    design: ExitDesign | None
    revision: Mapping[str, Any]
    minute_days: frozenset[date] | None = None


class _DailyReplayTrader(PrismAutoTrader):
    def _entry_quote(self, market: str, ticker: str, now: datetime, *, require_fresh: bool = False) -> float | None:
        return self.quote_loader(market, ticker, now, entry=True, require_fresh=require_fresh)


class _SessionReplayTrader(_DailyReplayTrader):
    """Keep research inputs out of the production policy and candidate code."""

    def __init__(
        self, *args: Any, clock_state: Mapping[str, Any], pure_rules: bool,
        minute: MinuteReplay | None, study: _ReplayStudy | None = None,
        report_start: datetime | None = None, session_days: tuple[date, ...] = (), **kwargs: Any,
    ) -> None:
        self._clock_state = clock_state
        self._pure_rules = pure_rules
        self._minute = minute
        self._study = study
        self._report_start = report_start
        self._session_days = session_days
        self._session_index = {day: index for index, day in enumerate(session_days)}
        self.missing_atr: set[tuple[str, date]] = set()
        super().__init__(*args, **kwargs)
        if study is not None:
            # The ledger and state paths have already been anchored to this replay's scratch directory.
            self.archive_dir = study.prepared.root

    def _entry_observation_due(self, ticker: str) -> bool:
        if self._minute is None:
            return super()._entry_observation_due(ticker)
        if self._minute.uses_minute(ticker):
            return self._clock_state["now"] in self._minute.checks
        return self._clock_state["phase"] is not None

    def _shadow_fill(self, ticker: str, side: str, price: float, now: datetime) -> tuple[float, datetime] | None:
        if self._minute is None:
            return super()._shadow_fill(ticker, side, price, now)
        return self._minute.fill(ticker, side, price, now)

    def _defer_shadow_buys(self, now: datetime) -> bool:
        return self._minute is not None and now in self._minute.checks

    def _report_time(self, now: datetime) -> datetime:
        return min(now, self._clock_state["opened"] - timedelta(microseconds=1))

    def _latest_market_run(self, market: str, now: datetime) -> tuple[Path | None, dict[str, Any] | None]:
        if self._pure_rules:
            return None, None
        cutoff = self._report_time(now)
        if self._study is None:
            return super()._latest_market_run(market, cutoff)
        cache = self._study.prepared.reports
        key = market, cutoff, self.policy.session_entry_ttl_hours
        if key not in cache:
            cache[key] = super()._latest_market_run(market, cutoff)
        path, manifest = cache[key]
        if manifest and (finished := instant(manifest.get("finished_at"))) and finished >= self._report_start:
            return path, manifest
        return None, None

    def _analysis_lineage(self, manifest: Mapping[str, Any] | None, market: str, now: datetime):
        cutoff = self._report_time(now)
        if self._study is None:
            root, overrides = super()._analysis_lineage(manifest, market, cutoff)
            return (root if root and root[1] and root[1] <= cutoff else None), overrides
        if not manifest:
            return None, {}
        cache = self._study.prepared.lineages
        key = market, cutoff, manifest.get("run_id")
        if key not in cache:
            cache[key] = super()._analysis_lineage(manifest, market, cutoff)
        root, overrides = cache[key]
        return (
            root if root and root[1] and self._report_start <= root[1] <= cutoff else None,
            {ticker: origin for ticker, origin in overrides.items()
             if origin[1] and self._report_start <= origin[1] <= cutoff},
        )

    def _position_levels(self, pending, raw_fill, effective_buy):
        design = self._study.design if self._study else None
        if design is None:
            return super()._position_levels(pending, raw_fill, effective_buy)
        if design.atr_multiple is None:
            stop, target = super()._position_levels(pending, raw_fill, effective_buy)
        else:
            day = self._clock_state["day"]
            ticker, market = pending["ticker"], pending["market"]
            index = bisect_left(self._session_days, day)
            days = self._session_days[max(0, index - ATR_SESSIONS - 1):index]
            bars = self._daily_bars(market, ticker, day)
            atr = _completed_atr14(bars, days)
            if atr is None:
                self.missing_atr.add((ticker, day))
            stop = raw_fill - design.atr_multiple * atr if atr is not None else 0.0
            target = float(pending["target_price"])
        return stop, target if design.target == "policy" else 0.0

    def _position_exit_reason(self, position, *, price, days, risk):
        design = self._study.design if self._study else None
        if design is None:
            return super()._position_exit_reason(position, price=price, days=days, risk=risk)
        zone = ZoneInfo(MARKET_ZONES[position["market"]])
        opened = datetime.fromisoformat(position["opened_at"]).astimezone(zone).date()
        held = self._session_index[self._clock_state["day"]] - self._session_index[opened]
        return risk_exit_reason(
            price=price, entry=float(position["buy_price"]), stop=float(position["stop_loss"]),
            target=float(position["target_price"]) if design.target == "policy" else math.inf,
            peak=float(position["peak_price"]), runner=bool(position["runner_active"]), days=-1,
            risk=risk, policy=self.policy, absolute_stop_pct=7.0 if design.atr_multiple is None else None,
            time_exit=f"거래일 시간청산 ({held})" if held >= design.time_stop_sessions else None,
        )


def _completed_atr14(bars: Mapping[date, Bar], days: tuple[date, ...]) -> float | None:
    if len(days) != ATR_SESSIONS + 1 or any(day not in bars for day in days):
        return None
    recent = [bars[day] for day in days]
    return math.fsum(max(bar.high - bar.low, abs(bar.high - prior.close), abs(bar.low - prior.close))
                     for prior, bar in zip(recent, recent[1:])) / ATR_SESSIONS


def _queue_pure_rules_entries(
    trader: PrismAutoTrader, market: str, day: date, opened: datetime, previous_day: date,
    universe: tuple[str, ...], history: BarsLoader, *, minute: MinuteReplay | None = None,
) -> None:
    policy = trader.policy
    source = f"{PURE_RULES}:{previous_day.isoformat()}"
    with closing(sqlite3.connect(trader.db_path)) as conn, conn:
        held = {ticker for (ticker,) in conn.execute(
            "SELECT ticker FROM autotrader_positions WHERE market=? AND mode='shadow'", (market,))}
        for offset, ticker in enumerate(universe, -len(universe)):
            if ticker in held or trader._recent_loss_exit(conn, market, ticker, opened):
                continue
            prior = history(market, ticker, day - timedelta(days=RULES_HISTORY_CALENDAR_DAYS), previous_day)
            if previous_day not in prior:
                continue
            plan = pure_rules_trade_plan(prior, day, min_stop_pct=policy.min_stop_distance_pct)
            if plan is None:
                continue
            intent = hashlib.sha256(f"{source}|{market}|{ticker}".encode()).hexdigest()[:32]
            band = plan.reference_price * (1 + policy.buy_max_premium_pct / 100)
            # The shared queue orders ties by creation time. Use ticker order
            # for plans whose trend scores are equal.
            created = (opened + timedelta(microseconds=offset)).isoformat()
            # Opening-only control. Minute plans must survive their first policy
            # check at open+5m; fallback names keep the daily open+1m window.
            expiry = (opened + CHECK_INTERVAL + timedelta(microseconds=1) if minute and minute.uses_minute(ticker)
                      else opened + timedelta(minutes=2))
            conn.execute(
                "INSERT INTO autotrader_pending_entries (intent_id, market, ticker, display_name, mode, "
                "reference_price, max_entry_price, stop_loss, target_price, slot_fraction, buy_score, regime, "
                "source_run_id, analysis_run_id, status, created_at, expires_at, updated_at) "
                "VALUES (?,?,?,?,'shadow',?,?,?,?,?,?,?,?,?,'QUEUED',?,?,?)",
                (intent, market, ticker, ticker, plan.reference_price, band, plan.stop_price, plan.target_price,
                 plan.slot_fraction, plan.score, DEFAULT_MARKET_REGIME, source, source, created,
                 expiry.isoformat(), opened.isoformat()),
            )


def _sessions(market: str, start: date, end: date) -> list[tuple[date, datetime, datetime]]:
    from tradingagents.research_calendar import research_sessions

    return research_sessions(market, start, end)


def _validate_minute_sessions(market: str, sessions: list[tuple[date, datetime, datetime]]) -> None:
    zone = ZoneInfo(MARKET_ZONES[market])
    for day, opened, closed in sessions:
        for bound in (opened, closed):
            if (bound.utcoffset() is None or bound.second or bound.microsecond
                    or bound.astimezone(zone).date() != day):
                raise ValueError("Minute replay session bounds must be aware, local to the session date and minute-aligned")
        if opened >= closed:
            raise ValueError("Minute replay requires a positive session duration")


def _copy_runs(
    archive_dir: Path, scratch: Path, market: str, start: date, end: date, *, before: datetime | None = None,
    inspect_manifest: Callable[[dict, str, bytes], None] | None = None,
) -> list[dict[str, Any]]:
    """Copy only the two small files the trader reads, for runs that finished in range."""
    copied = []
    runs_root = Path(archive_dir) / "runs"
    if not runs_root.is_dir():
        return copied
    for manifest_path in sorted(runs_root.glob("*/*/run.json")):
        run_dir = manifest_path.parent
        candidates = run_dir / "portfolio-private" / "portfolio_candidates.json"
        has_candidates = candidates.is_file()
        if not has_candidates and inspect_manifest is None:
            continue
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
        if finished.tzinfo is None or (before is not None and finished >= before):
            continue
        local_day = finished.astimezone(ZoneInfo(MARKET_ZONES[market])).date()
        if not start - timedelta(days=3) <= local_day <= end:
            continue
        if inspect_manifest is not None:
            inspect_manifest(manifest, run_dir.name, raw)
        if not has_candidates:
            continue
        snapshot = _copy_one_run(manifest_path, scratch, manifest_bytes=raw)
        copied.append({"run_id": manifest.get("run_id") or run_dir.name, "finished_at": finished.isoformat(),
                       **({"status": manifest.get("status")} if inspect_manifest else {}),
                       "manifest_sha256": hashlib.sha256(raw).hexdigest(),
                       "candidates_sha256": hashlib.sha256((snapshot / "portfolio-private" / candidates.name).read_bytes()).hexdigest()})
        # A republished overlay is only tradable through the full analysis it descends from, which may
        # have finished before the window; the trader reads that run to date the analysis.
        _copy_lineage(runs_root, scratch, manifest)
    return copied


def _copy_one_run(manifest_path: Path, scratch: Path, *, manifest_bytes: bytes | None = None) -> Path:
    run_dir = manifest_path.parent
    target = scratch / "runs" / run_dir.parent.name / run_dir.name
    (target / "portfolio-private").mkdir(parents=True, exist_ok=True)
    if manifest_bytes is None:
        shutil.copyfile(manifest_path, target / "run.json")
    else:
        (target / "run.json").write_bytes(manifest_bytes)
    candidates = run_dir / "portfolio-private" / "portfolio_candidates.json"
    if candidates.is_file():
        shutil.copyfile(candidates, target / "portfolio-private" / "portfolio_candidates.json")
    return target


def _copy_lineage(runs_root: Path, scratch: Path, manifest: Mapping[str, Any]) -> None:
    current = manifest
    for _ in range(64):
        mode = str((current.get("settings") or {}).get("run_mode") or "full").strip().lower()
        source = str(current.get("overlay_source_run_id") or "").strip()
        if mode not in {"overlay_only", "selective_rerun_only"} or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,200}", source):
            return
        found = next(iter(runs_root.glob(f"*/{source}/run.json")), None)
        if found is None:
            return
        run_dir = found.parent
        cached = scratch / "runs" / run_dir.parent.name / run_dir.name / "run.json"
        if not cached.is_file():
            _copy_one_run(found, scratch)
        try:
            current = json.loads(cached.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return


def _max_drawdown(values: Iterable[float]) -> float:
    peak, worst = -math.inf, 0.0
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = min(worst, value / peak - 1.0)
    return worst * 100.0


def _bench_return(bars: Mapping[date, Bar], days: list[date]) -> tuple[float | None, list[float]]:
    priced = [bars[d] for d in days if d in bars]
    if not priced:
        return None, []
    base = float(priced[0].open)
    # The curve starts at the first open (1.0): a first-day loss is a drawdown from
    # the capital the strategy started with, not from that day's close.
    curve = [1.0] + [float(bar.close) / base for bar in priced]
    return (curve[-1] - 1.0) * 100.0, curve


def _benchmark_summary(bars_loader: BarsLoader, market: str, ticker: str, days: list[date]) -> dict[str, Any]:
    """Measure benchmark performance over the requested sessions.

    ``comparable`` refers to the endpoint return. Drawdown uses the first open
    and every requested session's close, so it requires a complete price path.
    """
    try:
        bars = bars_loader(market, ticker, days[0], days[-1]) or {}
    except Exception:
        bars = {}
    close_bars = {day: bars[day] for day in days if day in bars and (finite(bars[day].close) or 0) > 0}
    priced = list(close_bars)
    start_priced = bool(days) and days[0] in close_bars and (finite(bars[days[0]].open) or 0) > 0
    endpoints = start_priced and days[-1] in close_bars
    path_complete = endpoints and len(priced) == len(days)
    value, curve = _bench_return(close_bars, days) if endpoints else (None, [])
    return {
        "ticker": ticker,
        "total_return_pct": None if value is None else round(value, 3),
        "max_drawdown_pct": round(_max_drawdown(curve), 3) if path_complete and curve else None,
        "comparable": value is not None,
        "path_complete": path_complete,
        "coverage": {
            "requested_sessions": len(days), "priced_sessions": len(priced),
            "first_priced": priced[0].isoformat() if priced else None,
            "last_priced": priced[-1].isoformat() if priced else None,
            "missing_endpoint": None if endpoints else (
                "start" if days and not start_priced else "end"),
        },
        "price_sha256": _bars_digest(bars),
    }


def _suspected_corporate_actions(bars: Mapping[date, Bar], threshold: float = 0.35) -> list[dict[str, Any]]:
    """Close-to-next-open jumps this large in a daily series are far likelier a split than a market move."""
    days = sorted(bars)
    jumps = []
    for previous, current in zip(days, days[1:]):
        before, after = bars[previous].close, bars[current].open
        if before > 0 and abs(after / before - 1.0) >= threshold:
            jumps.append({"date": current.isoformat(), "close_to_open_pct": round((after / before - 1.0) * 100.0, 1)})
    return jumps


def _bars_digest(bars: Mapping[date, Bar]) -> str:
    rows = [[day.isoformat(), bar.open, bar.high, bar.low, bar.close] for day, bar in sorted(bars.items())]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode("utf-8")).hexdigest()


def _code_revision(*, checkout_only: bool = False) -> dict[str, Any]:
    supplied = "" if checkout_only else os.getenv("TRADINGAGENTS_SOURCE_SHA", "").strip()
    root = Path(__file__).resolve().parents[2]
    reasons = []

    def git(*args: str) -> str | None:
        try:
            completed = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                                       encoding="utf-8", errors="replace", timeout=5)
            return completed.stdout.strip()
        except (OSError, subprocess.SubprocessError) as exc:
            reasons.append(f"git {args[0]}: {type(exc).__name__}")
            return None

    head, status = None, None
    if (root / ".git").exists():
        head = git("rev-parse", "HEAD")
        status = git("status", "--porcelain", "--untracked-files=normal")
        if head == "":
            reasons.append("git rev-parse: empty HEAD")
    else:
        reasons.append("source checkout has no .git entry")
    if supplied and supplied != head:
        if head:
            reasons.append("TRADINGAGENTS_SOURCE_SHA differs from checkout HEAD")
        status = None
    return {"code_revision": supplied or head or "unknown",
            "code_revision_dirty": None if status is None else bool(status),
            "code_revision_reason": "; ".join(reasons) or None}


def replay_autotrader(
    archive_dir: Path,
    market: str,
    start: date,
    end: date,
    *,
    bars_loader: BarsLoader,
    instrument_loader: Callable[[str, str], str | None] | None = None,
    earnings_loader: Callable[[str, str, Mapping], date | str | None] | None = None,
    policy: AutotraderPolicy | None = None,
    sessions: list[tuple[date, datetime, datetime]] | None = None,
    work_dir: Path | None = None,
    benchmark_loader: BarsLoader | None = None,
    policy_source: str | None = None,
    entry_mode: str | None = None,
    universe_path: Path | None = None,
    reports_at_open: bool = False,
    price_mode: str = "daily",
    minute_bars_loader: MinuteBarsLoader | None = None,
    _study: _ReplayStudy | None = None,
) -> dict[str, Any]:
    """Run the shadow autotrader over archived runs and return a scored summary.

    ``bars_loader`` supplies the prices the strategy trades at; they must be the prices the archived reports
    quoted, so the stop and target levels in a report mean the same thing in the replay. ``benchmark_loader``
    supplies the comparison index (dividend- and split-adjusted); it defaults to ``bars_loader``.
    ``policy_source`` records which policy file the values came from, so a silent fallback to defaults shows.
    ``entry_mode="pure_rules"`` queues price-only signals for the next open. ``reports_at_open`` freezes
    the available reports before each open when comparing against that control. Minute mode always
    freezes reports before the open and takes one C2 series per ticker and local date.
    Supply frozen classifications through ``instrument_loader`` for satellite_v1. Missing
    classifications are recorded as UNCLASSIFIED. Historical replay never queries today's product metadata.
    """
    market = market.upper()
    base_policy = policy or AutotraderPolicy()
    entry_mode = base_policy.entry_mode if entry_mode is None else entry_mode
    pure_rules = entry_mode == PURE_RULES
    if price_mode not in PRICE_MODES:
        raise ValueError(f"Unsupported replay price_mode: {price_mode}")
    minute = None
    if price_mode == "minute":
        if minute_bars_loader is None:
            raise ValueError("minute price mode requires a minute_bars_loader")
        minute = MinuteReplay(market, minute_bars_loader)
    reports_at_open = reports_at_open or minute is not None or _study is not None
    strict_replay = pure_rules or reports_at_open
    if entry_mode not in ENTRY_MODES and not pure_rules:
        raise ValueError(f"Unsupported replay entry_mode: {entry_mode}")
    if universe_path is not None and not pure_rules:
        raise ValueError("universe_path requires pure_rules")
    policy = replace(base_policy, mode="shadow", enabled=True, kill_switch=False, telegram_enabled=False)
    if pure_rules:
        # No report gate or minimum-one-share exception in the price-only control.
        policy = replace(policy, entry_mode="llm_gate", one_share_nav_ceiling=0)
    elif policy.entry_mode != entry_mode:
        policy = replace(policy, entry_mode=entry_mode)
    sessions = sessions if sessions is not None else _sessions(market, start, end)
    if not sessions:
        raise ValueError("No exchange sessions in the requested range")
    days = [session[0] for session in sessions]
    first_day, last_day = days[0], days[-1]
    if strict_replay and (days != sorted(set(days)) or not start <= first_day <= last_day <= end):
        raise ValueError("Replay sessions must be unique, ordered and within the requested range")
    if minute:
        _validate_minute_sessions(market, sessions)
    warmup_start = first_day - timedelta(days=RULES_HISTORY_CALENDAR_DAYS + 10)
    allowed_days, previous_day, warmup = set(days), None, []
    if strict_replay:
        warmup = _sessions(market, warmup_start, first_day - timedelta(days=1))
        allowed_days.update(day for day, _, _ in warmup)
        previous_day = warmup[-1][0] if warmup else None
    revision = _study.revision if _study else _code_revision()
    owned = work_dir is None
    scratch = Path(work_dir or tempfile.mkdtemp(prefix="autotrader-replay-"))
    try:
        db_path = scratch / "paper" / "autotrader.sqlite"
        if (minute or _study) and scratch.resolve().is_relative_to(Path(archive_dir).resolve()):
            raise ValueError("minute or study replay requires a scratch directory outside the input archive")
        if (minute or _study) and db_path.exists():
            raise ValueError("minute or study replay requires a fresh replay ledger")
        runs = [] if pure_rules or _study else _copy_runs(
            Path(archive_dir), scratch, market, start, end, before=sessions[-1][1] if reports_at_open else None)
        if pure_rules and db_path.exists():
            raise ValueError("pure_rules requires a fresh replay ledger")
        clock: dict[str, Any] = {"now": sessions[0][1], "phase": "open", "day": sessions[0][0],
                                "mid_held": set(), "mid_quoted": set(),
                                "high_targets": {}, "high_quoted": set()}
        bars_cache: dict[str, Mapping[date, Bar]] = {}
        history_cache: dict[str, Mapping[date, Bar]] = {}
        lane_history_digests: dict[str, dict[str, str]] = {}

        def validate_prices(bars: Mapping[date, Bar], start_day: date, end_day: date) -> dict[date, Bar]:
            return {day: clean for day, bar in bars.items()
                    if type(day) is date and start_day <= day <= end_day and day in allowed_days
                    and (clean := _price_bar(getattr(bar, "open", None), getattr(bar, "high", None),
                                             getattr(bar, "low", None), getattr(bar, "close", None),
                                             getattr(bar, "volume", None))) is not None}

        def history(_market: str, ticker: str, start_day: date, end_day: date) -> Mapping[date, Bar]:
            """Long look-back bars for rules, with the date range enforced locally."""
            if not history_cache.get(ticker):
                try:
                    loaded = bars_loader(market, ticker, warmup_start, last_day) or {}
                    history_cache[ticker] = validate_prices(loaded, warmup_start, last_day) if strict_replay else loaded
                except Exception:
                    history_cache[ticker] = {}
            return {d: b for d, b in history_cache[ticker].items() if start_day <= d <= end_day}

        def lane_history(_market, ticker, start_day, end_day):
            cutoff = min(end_day, clock["day"] - timedelta(days=1))
            loaded = bars_loader(market, ticker, start_day, cutoff) or {}
            prior = {d: b for d, b in loaded.items()
                     if type(d) is date and start_day <= d <= cutoff and (not strict_replay or d in allowed_days)}
            rows = [[d.isoformat(), *(finite(getattr(bar, k, None)) for k in ("open", "high", "low", "close", "volume"))]
                    for d, bar in sorted(prior.items())]
            digest = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
            lane_history_digests.setdefault(ticker, {})[f"{start_day}/{cutoff}"] = digest
            return prior

        def bars_for(ticker: str) -> Mapping[date, Bar]:
            if ticker not in bars_cache:
                try:
                    load = history if pure_rules else bars_loader
                    quote_start = first_day - timedelta(days=7)
                    loaded = load(market, ticker, quote_start, last_day) or {}
                    bars_cache[ticker] = (validate_prices(loaded, quote_start, last_day)
                                          if (reports_at_open and not pure_rules) or policy.has_lane_options else loaded)
                except Exception:
                    bars_cache[ticker] = {}
            return bars_cache[ticker]

        def held() -> set[str]:
            if not db_path.is_file():
                return set()
            with closing(sqlite3.connect(db_path)) as conn:
                return {str(r[0]).upper() for r in conn.execute(
                    "SELECT ticker FROM autotrader_positions WHERE market=? AND mode='shadow'", (market,))}

        def held_targets() -> dict[str, float]:
            if not db_path.is_file():
                return {}
            with closing(sqlite3.connect(db_path)) as conn:
                return {str(r[0]).upper(): float(r[1]) for r in conn.execute(
                    "SELECT ticker, target_price FROM autotrader_positions WHERE market=? AND mode='shadow' "
                    "AND target_price IS NOT NULL AND target_price > 0", (market,))}

        def quote(_market: str, ticker: str, _now: datetime, *, entry=False, require_fresh=False) -> float | None:
            if minute:
                if minute.uses_minute(ticker):
                    return minute.observation(ticker, _now)
                if clock["phase"] is None:
                    return None
            if require_fresh and clock["phase"] != "open":
                return None
            bar = bars_for(ticker).get(clock["day"])
            if bar is None:
                return None
            if minute and entry:
                return minute.daily_entry_observation(bar.open, _now, require_fresh=require_fresh)
            if clock["phase"] == "open":
                return bar.open
            if clock["phase"] == "close":
                return bar.close
            if clock["phase"] == "high":
                # Only a still-held name whose high reached its target is quoted, once, at the target price.
                name = ticker.upper()
                target = clock["high_targets"].get(name)
                if target is None or name in clock["high_quoted"] or bar.high < target:
                    return None
                clock["high_quoted"].add(name)
                return target
            # The trader marks and stops held names first, so only a name's first mid-tick quote is
            # the low. A later quote (a re-entry candidate or queued fill for a name just stopped
            # out) gets None; the sale is not yet committed, so asking the database would still
            # report it as held.
            name = ticker.upper()
            if name in clock["mid_quoted"] or name not in clock["mid_held"]:
                return None
            clock["mid_quoted"].add(name)
            return bar.low

        def fill_price_evidence(checked_at: datetime, filled_at: datetime) -> dict[str, str | None]:
            if filled_at > checked_at:
                return {"source": "REPLAY_MINUTE_OPEN", "observed_at": filled_at.isoformat()}
            if clock["phase"] == "open":
                return {"source": "REPLAY_DAILY_OPEN", "observed_at": clock["opened"].isoformat()}
            source = {
                "mid": "REPLAY_DAILY_LOW_UNVERIFIED_TIME",
                "high": "REPLAY_DAILY_TARGET_UNVERIFIED_TIME",
                "close": "REPLAY_DAILY_CLOSE_UNVERIFIED_TIME",
            }[clock["phase"]]
            return {"source": source, "observed_at": None}

        options = {"clock_state": clock, "pure_rules": pure_rules, "minute": minute} if strict_replay else {}
        if _study:
            options.update(
                study=_study, report_start=datetime.combine(start, datetime.min.time(), ZoneInfo(MARKET_ZONES[market])),
                session_days=tuple(day for day, _, _ in warmup) + tuple(days),
            )
        trader_type = _SessionReplayTrader if options else _DailyReplayTrader
        trader = trader_type(
            scratch, scratch / "state", policy=policy, clock=lambda: clock["now"],
            session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
            quote_loader=quote, bars_loader=lane_history if policy.has_lane_options else history,
            fill_price_evidence=fill_price_evidence,
            instrument_loader=instrument_loader or (lambda market, ticker: None), earnings_loader=earnings_loader,
            **options,
        )
        universe: tuple[str, ...] = ()
        universe_receipt = None
        if pure_rules:
            requested, universe_sha = _rules_universe(universe_path, market)
            if universe_path is None:
                universe = tuple(t for t in requested if history(market, t, warmup_start, first_day - timedelta(days=1)))
            else:
                universe = requested
            universe_receipt = {"source": "configured_file" if universe_path else "market_representatives_with_prior_prices",
                                "requested_tickers": list(requested), "tickers": list(universe),
                                "eligibility_before": first_day.isoformat(), "file_sha256": universe_sha}
        equity: list[tuple[str, float]] = []
        held_at_close: list[bool] = []
        exposure_shares: list[float] = []
        last_trade_id = 0
        last_marks: dict[str, float] = {}
        verified_curve: list[dict[str, Any]] = []
        sell_factor = _net_sale_factor(policy, market)
        for day, opened, closed in sessions:
            clock.update(day=day, opened=opened)
            if minute:
                minute.start_session(day, opened, closed)
            if pure_rules and previous_day is not None:
                _queue_pure_rules_entries(trader, market, day, opened, previous_day, universe, history, minute=minute)
            previous_day = day
            midday = opened + (closed - opened) / 2
            afternoon = midday + (closed - midday) / 2
            ticks = (("open", opened + timedelta(minutes=1)), ("mid", midday), ("high", afternoon),
                     ("close", closed - timedelta(minutes=1)))
            if minute:
                # The shared ledger settles a minute order one minute after its check.
                # Align the fallback ticks to whole minutes so none can interleave.
                phases = {at.replace(second=0, microsecond=0): phase for phase, at in ticks if opened <= at < closed}
                checks = (minute.checks if _study is None or _study.minute_days is None or day in _study.minute_days
                          else set())
                ticks = tuple((phases.get(at), at) for at in sorted(phases.keys() | checks))
            for phase, at in ticks:
                clock.update(now=at, phase=phase)
                if phase == "mid":
                    clock["mid_held"], clock["mid_quoted"] = held(), set()
                if phase == "high":
                    clock["high_targets"], clock["high_quoted"] = held_targets(), set()
                trader.tick_market(market)
            with closing(sqlite3.connect(db_path)) as conn:
                cash = float(conn.execute("SELECT cash FROM autotrader_accounts WHERE market=?", (market,)).fetchone()[0])
                positions = conn.execute(
                    "SELECT ticker, quantity, current_price, buy_price, opened_at "
                    "FROM autotrader_positions WHERE market=? AND mode='shadow'",
                    (market,)).fetchall()
                if minute:
                    for trade_id, *trade in conn.execute(
                        "SELECT id, ticker, buy_price, opened_at, sell_price, closed_at FROM autotrader_trades "
                        "WHERE market=? AND mode='shadow' AND id>? ORDER BY id", (market, last_trade_id),
                    ):
                        minute.observe_holding(*trade)
                        last_trade_id = trade_id
            marked = 0.0
            verified_marks = {}
            verified_marked = 0.0
            unpriced = []
            last_marks = {}
            for ticker, quantity, current, buy_price, opened_at in positions:
                bar = bars_for(ticker).get(day)
                observed = minute.close_mark(ticker) if minute else None
                close_price = observed if observed is not None else bar.close if bar else float(current)
                last_marks[ticker] = close_price
                marked += int(quantity) * close_price
                if _study:
                    observed_close = _session_close_mark(minute, ticker, bar)
                    if observed_close is None:
                        unpriced.append(ticker)
                    else:
                        verified_marks[ticker] = observed_close
                        verified_marked += int(quantity) * observed_close
                if minute:
                    minute.observe_holding(ticker, buy_price, opened_at)
            if minute:
                minute.finish_session()
            value = cash + marked
            if _study:
                verified_equity = None if unpriced else cash + verified_marked
                verified_curve.append({
                    "date": day.isoformat(), "equity": verified_equity,
                    "liquidated_equity": None if unpriced else cash + verified_marked * sell_factor,
                    "exposure": verified_marked / verified_equity if verified_equity else None,
                    "unpriced_positions": sorted(unpriced), "mark_prices": verified_marks,
                })
            equity.append((day.isoformat(), value))
            exposure_shares.append(marked / value if value > 0 else 0.0)
            # Exposure means a position was actually held at the close; a flat
            # account that still carries realised P&L is not exposed.
            held_at_close.append(bool(positions))

        with closing(sqlite3.connect(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            trade_evidence = "initial_stop, risk_budget_at_entry, exit_stop, gapped_below_stop, " if policy.has_lane_options else ""
            position_evidence = "initial_stop, risk_budget_at_entry, stop_loss, breakeven_armed, " if policy.has_lane_options else ""
            trades = [dict(r) for r in conn.execute(
                f"SELECT {trade_evidence}ticker, quantity, buy_price, sell_price, fee_and_tax, net_pnl, return_pct, holding_days, "
                "exit_reason, opened_at, closed_at, source_run_id, max_favorable_pct, fee, tax, slippage, "
                "price_evidence AS fill_price_evidence, original_decision_id, "
                "reconcile_key AS intent_id, 'BUY' AS side FROM autotrader_trades "
                "WHERE market=? ORDER BY closed_at",
                (market,))]
            open_positions = [dict(r) for r in conn.execute(
                f"SELECT {position_evidence}ticker, quantity, buy_price, current_price, opened_at, source_run_id FROM autotrader_positions "
                "WHERE market=? AND mode='shadow' ORDER BY opened_at", (market,))]
            pending = {str(r[0]): int(r[1]) for r in conn.execute(
                "SELECT status, COUNT(*) FROM autotrader_pending_entries WHERE market=? GROUP BY status", (market,))}
            if policy.has_lane_options:
                entry_skips = [dict(r) for r in conn.execute(
                    "SELECT * FROM autotrader_entry_skips WHERE market=? ORDER BY observed_at, intent_id, reason", (market,))]
        if minute:
            for row in [*trades, *open_positions]:
                minute.annotate(row)
            for position in open_positions:
                position["current_price"] = last_marks[position["ticker"]]
        for trade in trades:
            if trade.get("gapped_below_stop") is not None:
                trade["gapped_below_stop"] = bool(trade["gapped_below_stop"])
            if trade["fill_price_evidence"] is not None:
                trade["fill_price_evidence"] = json.loads(trade["fill_price_evidence"])
        recorded_runs = {run["run_id"] for run in runs}
        lineage_inputs = {
            path.relative_to(scratch).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for run_json in sorted((scratch / "runs").glob("*/*/run.json")) if run_json.parent.name not in recorded_runs
            for path in (run_json, run_json.parent / "portfolio-private" / "portfolio_candidates.json") if path.is_file()
        } if not pure_rules and not _study else {}
    finally:
        if owned:
            shutil.rmtree(scratch, ignore_errors=True)

    capital = policy.kr_initial_capital if market == "KR" else policy.us_initial_capital
    bench_ticker = BENCHMARKS[market]
    wins = [t for t in trades if float(t["net_pnl"]) > 0]
    final = equity[-1][1] if equity else capital
    invested_days = sum(1 for flag in held_at_close if flag)
    closed_costs = sum(float(t["fee_and_tax"]) for t in trades)
    # The buy-side fee of a still-open position is a real cost too; it has no
    # closed-trade row yet, so itemise it instead of leaving it out of the table.
    open_buy_fees = sum(float(p["buy_price"]) * int(p["quantity"]) * (policy.fee_bps / 10_000.0)
                        for p in open_positions)
    bench_load = benchmark_loader or bars_loader

    def load_benchmark(market: str, ticker: str, start: date, end: date) -> Mapping[date, Bar]:
        loaded = bench_load(market, ticker, start, end) or {}
        return validate_prices(loaded, start, end) if strict_replay or policy.has_lane_options else loaded

    benchmark = _benchmark_summary(load_benchmark, market, bench_ticker, days)
    # Open positions still owe a sale: value them net of the sell-side slippage, fee and (KR) tax so a
    # strategy cannot look better by simply not closing its book at the end of the window.
    sell_drag = (policy.slippage_bps + policy.fee_bps + (policy.kr_sell_tax_bps if market == "KR" else 0.0)) / 10_000.0
    exit_cost = 0.0
    for position in open_positions:
        exit_cost += int(position["quantity"]) * last_marks[position["ticker"]] * sell_drag
    liquidated = final - exit_cost
    exposure_pct = sum(exposure_shares) / len(exposure_shares) * 100.0
    total_return_pct = (final / capital - 1.0) * 100.0
    corporate_actions = {
        ticker: jumps for ticker, bars in sorted(bars_cache.items()) if (jumps := _suspected_corporate_actions(bars))}
    policy_data = policy_payload(policy)
    del policy_data["live_orders_confirmed"]
    policy_data["entry_mode"] = entry_mode
    parameters = {"market": market, "start": start.isoformat(), "end": end.isoformat(), "policy": policy_data,
                  "report_cutoff": "no_reports" if pure_rules else "before_open" if reports_at_open else "tick",
                  "source_stale_since": os.getenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "").strip() or None}
    if pure_rules:
        parameters.update(universe=universe_receipt, pure_rules=dict(PURE_RULES_PARAMETERS))
    summary = {
        "schema": REPLAY_SCHEMA,
        "market": market,
        "period": {"start": days[0].isoformat(), "end": days[-1].isoformat(), "sessions": len(days)},
        "source_runs": len(runs),
        "policy": policy_data,
        "initial_capital": capital,
        "final_equity": round(final, 4),
        "total_return_pct": round(total_return_pct, 3),
        "liquidated_final_equity": round(liquidated, 4),
        "liquidated_total_return_pct": round((liquidated / capital - 1.0) * 100.0, 3),
        "average_exposure_pct": round(exposure_pct, 3),
        "exposure_adjusted_return_pct": round(total_return_pct / (exposure_pct / 100), 3) if exposure_pct > 0 else None,
        "max_drawdown_pct": round(_max_drawdown([capital, *(v for _, v in equity)]), 3),
        "benchmark": benchmark,
        "policy_source": policy_source,
        "price_basis": {"strategy": "as_quoted_unadjusted", "benchmark": "adjusted" if benchmark_loader else "same_as_strategy",
                        "suspected_corporate_actions": corporate_actions},
        "experiment_manifest": {
            **revision,
            "parameters": parameters,
            "policy_sha256": hashlib.sha256(json.dumps(policy_data, sort_keys=True, default=str).encode("utf-8")).hexdigest(),
            "sessions_sha256": hashlib.sha256(json.dumps(
                [[value.isoformat() for value in session] for session in sessions]).encode("utf-8")).hexdigest(),
            "runs": runs,
            "lineage_inputs": lineage_inputs,
            "price_inputs": {ticker: _bars_digest(bars) for ticker, bars in sorted(bars_cache.items())},
            "history_inputs": {ticker: _bars_digest(bars) for ticker, bars in sorted(history_cache.items())},
            "benchmark_price_sha256": benchmark["price_sha256"],
        },
        "closed_trades": len(trades),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 1) if trades else None,
        "average_return_pct": round(sum(float(t["return_pct"]) for t in trades) / len(trades), 3) if trades else None,
        "realized_pnl": round(sum(float(t["net_pnl"]) for t in trades), 4),
        "profit_capture": summarize_profit_capture(trades),
        "mfe_measurement": {"method": "daily_sampled_lower_bound", "is_lower_bound": True,
                            "observed_prices": ["open", "low", "target_if_reached", "close"]},
        "costs_paid": round(closed_costs + open_buy_fees, 4),
        "costs_breakdown": {"closed_trades_fee_and_tax": round(closed_costs, 4),
                            "open_positions_buy_fees": round(open_buy_fees, 4)},
        "sessions_with_exposure": invested_days,
        "open_positions": open_positions,
        "pending_entry_outcomes": pending,
        "trades": trades,
        "equity_curve": [{"date": d, "equity": round(v, 4)} for d, v in equity],
        "assumptions": [
            *([
                "개장 5분 후부터 5분마다 직전 완성봉 종가를 정책에 전달합니다. 체결에는 점검 1분 뒤 시작하는 정규장 봉의 시가를 씁니다.",
                "정규장 완성봉이 전혀 없는 종목·날짜에는 일봉 시가·저가·목표가·종가 근사를 적용합니다. 일부만 있는 날의 누락 점검이나 체결은 건너뜁니다.",
            ] if minute else [
                "가격은 일봉(시가·저가·종가)만 사용합니다. 장중 5분 점검은 시가, 장중 저가(보유 종목만), 종가 세 번으로 근사합니다.",
                "손절은 장중 저가에 체결된 것으로 계산해 손실을 크게 잡고, 같은 날 저가 손절이 먼저 검사됩니다. 손절에 걸리지 않은 보유 종목은 당일 고가가 목표가에 닿으면 목표가에 체결된 것으로 인정합니다(고가에 체결로 계산하지 않음).",
            ]),
            "전략 일봉은 비수정 가격을 씁니다. 일봉에서 분할로 의심되는 급변이 있으면 price_basis에 표시합니다. "
            + ("비교 지수는 수정주가(배당·분할 반영)로 계산합니다." if benchmark_loader
               else "비교 지수는 전략과 같은 가격 기준으로 계산합니다."),
            "기말 보유분의 매도 슬리피지·수수료·세금을 반영한 수익률을 liquidated_total_return_pct로 함께 기록합니다. 승격 판단은 둘 중 보수적인 값을 씁니다.",
            "수수료·슬리피지·한국 매도세는 실제 shadow 정책 값을 그대로 씁니다.",
            (("순수 규칙은 직전 정규장까지의 일봉으로 판단하고 다음 정규장 첫 점검에서만 진입을 결정합니다."
              if pure_rules else "각 정규장 개장 전에 완료된 보고서를 그날의 판단에 사용합니다.")
             if minute else
             ("순수 규칙은 직전 정규장까지의 일봉으로 판단하고 다음 정규장 시가에만 진입합니다. 보고서 입력은 없습니다."
              if pure_rules else "보고서는 당시 아카이브에 저장된 것만 쓰며, 이후 수정된 결과를 미리 보지 않습니다.")),
            ("분봉이 있는 날에도 점검 사이 가격 접촉을 놓칠 수 있습니다. 일봉으로 근사한 날의 저가·고가는 장중 순서를 보장하지 않습니다."
             if minute else
             "일봉 근사입니다. 정오 저가 손절은 오후에 생긴 저가를 정오에 당겨 쓰므로, 재투자 가능한 전체 포트폴리오 수익률의 하한이 아닙니다. 장중 인과성이 필요한 성과는 분봉 재생으로 따로 검증해야 합니다."),
            "비교 지수 수익률은 요청 구간의 첫날 시가와 마지막 날 종가를 사용합니다. "
            "최대 낙폭은 모든 요청 세션의 종가가 필요합니다. 지수 추종 비용은 반영하지 않습니다.",
        ],
        "evidence_class": "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY",
    }
    if minute:
        _add_minute_evidence(summary, minute)
    if policy.has_lane_options:
        summary["entry_skips"] = entry_skips
        summary["experiment_manifest"]["completed_history_sha256"] = lane_history_digests
    if _study:
        summary["study_valuation"] = {
            "equity_curve": verified_curve,
            "missing_atr": [{"ticker": ticker, "date": day.isoformat()} for ticker, day in sorted(trader.missing_atr)],
        }
    return summary


def _net_sale_factor(policy: AutotraderPolicy, market: str, *, instrument: str = "stock") -> float:
    tax = policy.kr_sell_tax_bps if market == "KR" and instrument != KR_DOMESTIC_EQUITY_ETF else 0.0
    return (1.0 - policy.slippage_bps / 10_000) * (1.0 - (policy.fee_bps + tax) / 10_000)


def _session_close_mark(minute: MinuteReplay | None, ticker: str, daily: Bar | None) -> float | None:
    observed = minute.close_mark(ticker, require_session_close=True) if minute else None
    return observed if observed is not None else daily.close if daily else None


def _add_minute_evidence(summary: dict[str, Any], minute: MinuteReplay) -> None:
    if minute.skipped_late_daily_fallback_entries:
        summary["skipped_late_daily_fallback_entries"] = minute.skipped_late_daily_fallback_entries
    coverage = minute.coverage()
    ratio = coverage["ratio"]
    summary.update(
        price_mode="minute",
        minute_coverage=coverage,
        evidence_class=("MINUTE_REPLAY_RESEARCH_ONLY" if ratio is not None and ratio >= MIN_COVERAGE
                        else "MINUTE_PARTIAL_RESEARCH_ONLY"),
        exit_reason_breakdown=summarize_exits(summary["trades"]),
        mfe_measurement={
            "method": "minute_ohlc_while_held",
            "is_lower_bound": True,
            "observed_prices": ["buy_fill", "held_minute_high", "held_minute_low", "sell_fill"],
            "fallback_excursions": None,
        },
    )
    manifest = summary["experiment_manifest"]
    manifest["minute_price_inputs"] = minute.inputs
    manifest["parameters"].update(
        price_mode="minute", minute_check_interval=5, completed_bar_start_offset_minutes=-1,
        fill_bar_start_offset_minutes=1, minimum_minute_coverage_ratio=MIN_COVERAGE,
    )


def _real_kis_client() -> Any:
    from tradingagents.portfolio.kis import KisClient
    return KisClient.from_api_keys(environment="real")


def load_replay_policy(state_dir: Path) -> tuple[AutotraderPolicy, str]:
    """The lane policy for ``--state-dir`` and the file it came from.

    ``state_dir`` may be the state root or the lane folder itself. A directory with no ``enabled.json`` is an
    error rather than a quiet fall back to dataclass defaults, which would score a different strategy.
    """
    from .prism_autotrader import autotrader_policy_path, load_autotrader_policy

    path = autotrader_policy_path(state_dir)
    if path is None:
        raise SystemExit(f"--state-dir {state_dir}: no autotrader/enabled.json found; refusing to replay with default policy values")
    return load_autotrader_policy(state_dir), str(path)


def kis_bars_loader(client: Any | None = None, *, adjusted: bool = False, require_volume: bool = True) -> BarsLoader:
    """Daily bars from the read-only KIS quotation endpoints already used for research closes.

    ``adjusted=False`` gives the prices as quoted at the time (what an archived report's levels mean); ``True``
    gives dividend- and split-adjusted prices, which is what an index comparison needs. The two KIS flags run
    in opposite directions: domestic ``FID_ORG_ADJ_PRC`` "0" is adjusted, "1" unadjusted; overseas ``MODP`` "1"
    is adjusted, "0" unadjusted.
    """
    from tradingagents.scheduled.strategy_research_prices import _rows
    from tradingagents.dataflows.intraday.us_symbols import kis_symbol

    if client is None:
        from tradingagents.portfolio.kis import KisClient
        client = KisClient.from_api_keys(environment="real")

    def load(market: str, ticker: str, start: date, end: date) -> dict[date, Bar]:
        rows: dict[date, dict[str, float]] = {}
        if market == "KR":
            cursor = end
            while cursor >= start:  # KIS returns at most 100 sessions per call
                window_start = max(start, cursor - timedelta(days=140))
                payload, _ = client.domestic_daily_itemchartprice_with_headers(
                    ticker[:6], start_date=window_start, end_date=cursor, market_division="J",
                    period_division="D", adjusted_price="0" if adjusted else "1")
                rows.update(_rows(payload, "KR", window_start, cursor, require_volume=require_volume))
                cursor = window_start - timedelta(days=1)
        else:
            symbol = kis_symbol(ticker)
            for venue in ("NAS", "NYS", "AMS"):
                cursor = end
                found: dict[date, dict[str, float]] = {}
                while cursor >= start:
                    payload, _ = client.request_json(
                        method="GET", path="/uapi/overseas-price/v1/quotations/dailyprice", tr_id="HHDFS76240000",
                        params={"AUTH": "", "EXCD": venue, "SYMB": symbol, "GUBN": "0",
                                "BYMD": cursor.strftime("%Y%m%d"), "MODP": "1" if adjusted else "0"})
                    chunk = _rows(payload, "US", start, cursor, require_volume=require_volume)
                    if not chunk:
                        break
                    found.update(chunk)
                    cursor = min(chunk) - timedelta(days=1)
                if found:
                    rows = found
                    break
        return {day: VolumeBar(r["open"], r["high"], r["low"], r["price"], r["volume"]) for day, r in rows.items()}

    return load


def _cli_bars(
    archive_dir: Path, market: str, daily_bars: Path | None, pure_rules: bool, *, offline: bool = False,
    require_volume: bool = True,
) -> tuple[BarsLoader, BarsLoader | None]:
    if daily_bars is not None or pure_rules or offline:
        path = daily_bars or archive_dir / "replay" / f"daily-bars-{market.lower()}.json"
        return archived_bars_loader(path, market), None
    client = _real_kis_client()
    return kis_bars_loader(client, require_volume=require_volume), kis_bars_loader(client, adjusted=True)


def _replay_stem(summary: Mapping[str, Any]) -> str:
    mode_suffix = "-pure-rules" if summary.get("policy", {}).get("entry_mode") == PURE_RULES else ""
    return f"autotrader-replay-{summary['market'].lower()}-{summary['period']['start']}-{summary['period']['end']}{mode_suffix}"


def _coverage_text(summary: Mapping[str, Any]) -> str:
    coverage = summary["minute_coverage"]
    ratio = coverage["ratio"]
    percent = f"{ratio:.1%}" if ratio is not None else "표본 없음"
    return f"{coverage['covered_checks']}/{coverage['expected_checks']} ({percent})"


def _metric(value: float | None, format_spec: str) -> str:
    return "-" if value is None else format(value, format_spec)


def _minute_report_lines(summary: Mapping[str, Any]) -> list[str]:
    coverage = summary["minute_coverage"]
    skipped_late = summary.get("skipped_late_daily_fallback_entries", 0)
    return [
        "",
        "## 분봉 증거",
        "",
        f"- 완성봉과 체결봉이 모두 있는 점검 {_coverage_text(summary)}",
        f"- 완성봉이 있는 점검 {coverage['checks_with_completed_bar']}회, 체결봉이 있는 점검 {coverage['checks_with_next_open']}회",
        f"- 일봉으로 근사한 종목·거래일 {coverage['daily_fallback_ticker_sessions']}/{coverage['ticker_sessions']}",
        f"- 다음 봉 시가 부족으로 체결하지 못한 신호 {coverage['signals_without_next_open']}회",
        *([f"- 폐장 전 일봉 대체 점검에서 체결 가능 가격이 없어 보류한 매수 {skipped_late}건"] if skipped_late else []),
        f"- 체결 시 가용 현금 부족으로 미체결된 매수 {summary['pending_entry_outcomes'].get('UNFILLED_INSUFFICIENT_CASH', 0)}건",
        f"- 증거 등급 `{summary['evidence_class']}`",
        "- MFE와 MAE는 보유 시간 안에 끝난 봉의 고가·저가와 체결가로 계산합니다. 보유 중 일봉으로 근사한 날이 있으면 두 값을 생략합니다.",
        "",
        "## 청산 사유별 손익",
        "",
        f"| 사유 | 청산 수 | 순손익 ({'원' if summary['market'] == 'KR' else 'USD'}) | 수수료·세금 | 평균 보유(분) |",
        "|---|---:|---:|---:|---:|",
        *[f"| {row['exit_reason']} | {row['closed_trades']} | {row['net_pnl']:+,.2f} | "
          f"{row['fee_and_tax']:,.2f} | {row['average_holding_minutes']:,.1f} |"
          for row in summary["exit_reason_breakdown"]],
        "",
        "## 청산 거래",
        "",
        "| 종목 | 수량 | 매수가 | 매도가 | 순수익률 | 보유(분) | MFE(%) | MAE(%) | 가격 증거 | 사유 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
        *[f"| {t['ticker']} | {t['quantity']} | {t['buy_price']:,.2f} | {t['sell_price']:,.2f} | "
          f"{t['return_pct']:+.2f}% | {t['holding_minutes']:,.1f} | {_metric(t['max_favorable_pct'], '+.2f')} | "
          f"{_metric(t['max_adverse_pct'], '+.2f')} | {t['price_evidence']} | {t['exit_reason']} |"
          for t in summary["trades"]],
    ]


def write_replay_report(summary: Mapping[str, Any], out_dir: Path) -> dict[str, Path]:
    """Persist the JSON summary and a short Korean markdown read-out."""
    out_dir = Path(out_dir)
    is_minute = summary.get("price_mode") == "minute"
    stem = _replay_stem(summary) + ("-minute" if is_minute else "")
    json_path = out_dir / f"{stem}.json"
    atomic_write_json(json_path, dict(summary))
    bench = summary["benchmark"]
    drawdown = bench.get("max_drawdown_pct")
    drawdown_text = "미확인" if drawdown is None else f"{drawdown:.2f}%"
    unit = "원" if summary["market"] == "KR" else "USD"
    lines = [
        f"# 자동매매 규칙 재현 백테스트 ({summary['market']}, {summary['period']['start']} ~ {summary['period']['end']})",
        "",
        f"- 사용한 보고서: {summary['source_runs']}건, 거래일 {summary['period']['sessions']}일",
        f"- 전략 수익률: {summary['total_return_pct']:+.2f}% (최대 낙폭 {summary['max_drawdown_pct']:.2f}%)",
        f"- 비교 지수 {bench['ticker']}: "
        + ("가격 없음" if bench["total_return_pct"] is None else
           f"{bench['total_return_pct']:+.2f}% (최대 낙폭 {drawdown_text})"),
        f"- 청산 거래 {summary['closed_trades']}건, 승률 "
        + ("-" if summary["win_rate_pct"] is None else f"{summary['win_rate_pct']:.1f}%")
        + f", 실현 손익 {summary['realized_pnl']:,.0f}{unit}, 비용 {summary['costs_paid']:,.0f}{unit}",
        f"- 보유 종목이 있던 거래일: {summary['sessions_with_exposure']}일",
        "",
        "## 가정",
        *[f"- {item}" for item in summary["assumptions"]],
    ]
    if is_minute:
        lines.extend(_minute_report_lines(summary))
    else:
        if summary.get("mfe_measurement", {}).get("is_lower_bound"):
            lines.append(f"- {MFE_NOTE}")
        lines.extend([
            "",
            "## 청산 거래",
            "| 종목 | 수량 | 매수가 | 매도가 | 수익률 | 보유일 | 사유 |",
            "|---|---:|---:|---:|---:|---:|---|",
            *[f"| {t['ticker']} | {t['quantity']} | {t['buy_price']:,.2f} | {t['sell_price']:,.2f} | "
              f"{t['return_pct']:+.2f}% | {t['holding_days']} | {t['exit_reason']} |" for t in summary["trades"]],
        ])
    md_path = out_dir / f"{stem}.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": md_path}


def _write_price_comparison(summaries: Mapping[str, Any], out_dir: Path) -> dict[str, Path]:
    daily, minute = (summaries[mode] for mode in PRICE_MODES)
    stem = _replay_stem(daily) + "-compare-modes"
    json_path, md_path = (out_dir / f"{stem}.{ext}" for ext in ("json", "md"))
    atomic_write_json(json_path, {"schema": "tradingagents.autotrader-price-comparison/v1", "modes": dict(summaries)})
    lines = [
        f"# 일봉·분봉 재생 비교 ({daily['market']}, {daily['period']['start']} ~ {daily['period']['end']})",
        "",
        "두 모드에 같은 정규장, 정책, 일봉 패널과 개장 전에 완료된 판단을 적용했습니다.",
        "",
        "| 지표 | 일봉 | 분봉 |",
        "|---|---:|---:|",
        *[f"| {label} | {_metric(daily[key], spec)} | {_metric(minute[key], spec)} |" for label, key, spec in (
            ("기말 수익률(%)", "total_return_pct", "+.2f"),
            ("기말 보유분 매도 비용 반영 수익률(%)", "liquidated_total_return_pct", "+.2f"),
            ("최대 낙폭(%)", "max_drawdown_pct", ".2f"),
            ("청산 거래 수", "closed_trades", ",d"),
            ("실현 손익", "realized_pnl", "+,.2f"),
            ("수수료·세금", "costs_paid", ",.2f"),
        )],
        f"| 증거 등급 | `{daily['evidence_class']}` | `{minute['evidence_class']}` |",
        *_minute_report_lines(minute),
    ]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": md_path}


def _instrument_snapshot(path: Path, market: str, start: date):
    """Read classifications known before the first replay session."""
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or data.get("market") != market or not isinstance(data.get("instruments"), dict):
        raise ValueError("Expected an instrument snapshot with market, as_of, and instruments")
    as_of = date.fromisoformat(str(data.get("as_of")))
    if as_of >= start:
        raise ValueError("Instrument snapshot must predate the replay start")
    instruments = data["instruments"]
    return lambda m, ticker: instruments.get(ticker) if m == market else None


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Replay archived reports or a price-only control through the shadow autotrader.")
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--market", choices=("KR", "US", "kr", "us"), required=True)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--state-dir", type=Path, help="Use this lane's enabled.json policy values")
    parser.add_argument("--entry-mode", choices=(*ENTRY_MODES, PURE_RULES), help="Override the replay entry mode")
    parser.add_argument("--universe", type=Path, help="JSON ticker list for pure_rules")
    parser.add_argument("--daily-bars", type=Path, help="Replay a local unadjusted daily price panel")
    parser.add_argument("--instrument-snapshot", type=Path,
                        help='Prior classifications for satellite_v1, e.g. {"market":"US","as_of":"2026-10-30","instruments":{"AAPL":"STOCK"}}')
    parser.add_argument("--price-mode", choices=PRICE_MODES, default="daily")
    parser.add_argument("--minute-store", type=Path, help="Root of the read-only C2 minute bar store")
    parser.add_argument("--compare-modes", action="store_true", help="Compare daily and minute with the same before-open cutoff")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    pure_rules = args.entry_mode == PURE_RULES
    if args.universe is not None and not pure_rules:
        parser.error("--universe requires --entry-mode pure_rules")
    uses_minute = args.price_mode == "minute" or args.compare_modes
    if uses_minute and args.minute_store is None:
        parser.error("--minute-store is required for minute replay or --compare-modes")
    if uses_minute and any(args.out_dir.resolve().is_relative_to(root.resolve())
                           for root in (args.archive_dir, args.minute_store)):
        parser.error("--out-dir must be outside the input archive and minute store")
    policy, source = None, None
    if args.state_dir:
        policy, source = load_replay_policy(args.state_dir)
    try:
        bars, benchmark = _cli_bars(args.archive_dir, args.market, args.daily_bars, pure_rules, offline=uses_minute,
                                    require_volume=not (policy and policy.has_lane_options))
        minute_loader = partial(load_minute_bars, args.minute_store) if uses_minute else None
        options = dict(bars_loader=bars, benchmark_loader=benchmark, policy=policy, policy_source=source,
                       entry_mode=args.entry_mode, universe_path=args.universe, minute_bars_loader=minute_loader)
        if args.instrument_snapshot:
            options["instrument_loader"] = _instrument_snapshot(args.instrument_snapshot, args.market.upper(), args.start)
        if args.compare_modes:
            market = args.market.upper()
            sessions = _sessions(market, args.start, args.end)
            if not sessions:
                raise ValueError("No exchange sessions in the requested range")
            with tempfile.TemporaryDirectory(prefix="autotrader-price-compare-") as temp:
                snapshot = Path(temp)
                if not pure_rules:
                    _copy_runs(args.archive_dir, snapshot, market, args.start, args.end, before=sessions[-1][1])
                if args.universe is not None:
                    options["universe_path"] = Path(shutil.copyfile(args.universe, snapshot / "universe.json"))
                summaries = {
                    mode: replay_autotrader(snapshot, market, args.start, args.end, price_mode=mode,
                                            sessions=sessions, reports_at_open=True, **options)
                    for mode in PRICE_MODES
                }
            paths = _write_price_comparison(summaries, args.out_dir)
            print(json.dumps({mode: {"total_return_pct": summary["total_return_pct"],
                                     "evidence_class": summary["evidence_class"]} for mode, summary in summaries.items()}
                             | {"report": str(paths["markdown"])}, ensure_ascii=False))
            return 0
        summary = replay_autotrader(args.archive_dir, args.market, args.start, args.end, price_mode=args.price_mode, **options)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    paths = write_replay_report(summary, args.out_dir)
    print(json.dumps({k: summary[k] for k in ("market", "period", "source_runs", "total_return_pct",
                                              "max_drawdown_pct", "benchmark", "closed_trades", "win_rate_pct")}
                     | {"report": str(paths["markdown"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
