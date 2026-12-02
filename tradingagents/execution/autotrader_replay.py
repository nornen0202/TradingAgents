"""Replay archived research runs through the real shadow autotrader.

The existing ``tradingagents.backtest`` scores decisions; it never buys, sizes,
stops or pays costs, so it cannot say what following the reports would have
earned. This module answers that question with the *same* code that trades the
shadow lane: it copies the archived ``run.json`` and
``portfolio_candidates.json`` files into a scratch archive, steps a fake clock
through each exchange session and lets :class:`PrismAutoTrader` queue, fill and
exit exactly as it would live. Only the price source is historical daily bars.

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

from contextlib import closing
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta, timezone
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
from tradingagents.charting.bars import finite
from tradingagents.dataflows.intraday.us_symbols import canonical_symbol

from .prism_autotrader import (
    DEFAULT_MARKET_REGIME,
    ENTRY_MODES,
    MARKET_ZONES,
    RULES_HISTORY_CALENDAR_DAYS,
    AutotraderPolicy,
    PrismAutoTrader,
    summarize_profit_capture,
)
from .rules_signal import PURE_RULES_PARAMETERS, pure_rules_trade_plan

REPLAY_SCHEMA = "tradingagents.autotrader-replay/v1"
BENCHMARKS = {"KR": "069500", "US": "SPY"}  # KODEX 200, SPDR S&P 500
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


BarsLoader = Callable[[str, str, date, date], Mapping[date, Bar]]


def _price_bar(opening: Any, high: Any, low: Any, close: Any) -> Bar | None:
    prices = [finite(value) for value in (opening, high, low, close)]
    if any(value is None for value in prices):
        return None
    o, h, l, c = prices
    return Bar(o, h, l, c) if 0 < l <= min(o, c) <= max(o, c) <= h else None


def _replay_ticker(value: Any, market: str) -> str | None:
    if not isinstance(value, str):
        return None
    ticker = canonical_symbol(value)
    if market == "KR":
        return ticker[:6] if re.fullmatch(r"[0-9]{6}(?:\.(?:KS|KQ))?", ticker) else None
    return ticker if re.fullmatch(r"[A-Z][A-Z0-9.-]{0,14}", ticker) else None


def archived_bars_loader(path: Path, market: str) -> BarsLoader:
    """Open a frozen, unadjusted daily price panel for an offline replay."""
    market = market.upper()
    payload = json.loads(Path(path).read_bytes())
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
        bar = _price_bar(row.get("open"), row.get("high"), row.get("low"), row.get("close"))
        key = ticker, day
        if day.isoformat() != row["date"] or bar is None or key in conflicts:
            continue
        by_day = prices.setdefault(ticker, {})
        if day in by_day and by_day[day] != bar:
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


class _SessionReplayTrader(PrismAutoTrader):
    """Keep research inputs out of the production policy and candidate code."""

    def __init__(self, *args: Any, clock_state: Mapping[str, Any], pure_rules: bool, **kwargs: Any) -> None:
        self._clock_state = clock_state
        self._pure_rules = pure_rules
        super().__init__(*args, **kwargs)

    def _report_time(self, now: datetime) -> datetime:
        return min(now, self._clock_state["opened"] - timedelta(microseconds=1))

    def _latest_market_run(self, market: str, now: datetime) -> tuple[Path | None, dict[str, Any] | None]:
        if self._pure_rules:
            return None, None
        return super()._latest_market_run(market, self._report_time(now))

    def _analysis_lineage(self, manifest: Mapping[str, Any] | None, market: str, now: datetime):
        cutoff = self._report_time(now)
        root, overrides = super()._analysis_lineage(manifest, market, cutoff)
        return (root if root and root[1] and root[1] <= cutoff else None), overrides


def _queue_pure_rules_entries(
    trader: PrismAutoTrader, market: str, day: date, opened: datetime, previous_day: date,
    universe: tuple[str, ...], history: BarsLoader,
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
            # The shared simulator polls at open + 1 minute. Expire the plan before
            # the next tick so a missing opening quote cannot fill later in the day.
            conn.execute(
                "INSERT INTO autotrader_pending_entries (intent_id, market, ticker, display_name, mode, "
                "reference_price, max_entry_price, stop_loss, target_price, slot_fraction, buy_score, regime, "
                "source_run_id, analysis_run_id, status, created_at, expires_at, updated_at) "
                "VALUES (?,?,?,?,'shadow',?,?,?,?,?,?,?,?,?,'QUEUED',?,?,?)",
                (intent, market, ticker, ticker, plan.reference_price, band, plan.stop_price, plan.target_price,
                 plan.slot_fraction, plan.score, DEFAULT_MARKET_REGIME, source, source, created,
                 (opened + timedelta(minutes=2)).isoformat(), opened.isoformat()),
            )


def _sessions(market: str, start: date, end: date) -> list[tuple[date, datetime, datetime]]:
    from tradingagents.calendar_access import get_exchange_calendar
    from tradingagents.scheduled.market_calendar import default_calendar_name, is_supplemental_market_holiday

    calendar = get_exchange_calendar(default_calendar_name(market))
    rows = []
    for day in calendar.sessions_in_range(start, end):
        session_day = day.date()
        if is_supplemental_market_holiday(market=market, session_date=session_day):
            continue
        rows.append((session_day, calendar.session_open(day).to_pydatetime(), calendar.session_close(day).to_pydatetime()))
    return rows


def _copy_runs(
    archive_dir: Path, scratch: Path, market: str, start: date, end: date, *, before: datetime | None = None,
) -> list[dict[str, Any]]:
    """Copy only the two small files the trader reads, for runs that finished in range."""
    copied = []
    runs_root = Path(archive_dir) / "runs"
    if not runs_root.is_dir():
        return copied
    for manifest_path in sorted(runs_root.glob("*/*/run.json")):
        run_dir = manifest_path.parent
        candidates = run_dir / "portfolio-private" / "portfolio_candidates.json"
        if not candidates.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if str((manifest.get("settings") or {}).get("market") or "").upper() != market:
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
        snapshot = _copy_one_run(manifest_path, scratch)
        copied.append({"run_id": manifest.get("run_id") or run_dir.name, "finished_at": finished.isoformat(),
                       "manifest_sha256": hashlib.sha256((snapshot / "run.json").read_bytes()).hexdigest(),
                       "candidates_sha256": hashlib.sha256((snapshot / "portfolio-private" / candidates.name).read_bytes()).hexdigest()})
        # A republished overlay is only tradable through the full analysis it descends from, which may
        # have finished before the window; the trader reads that run to date the analysis.
        _copy_lineage(runs_root, scratch, manifest)
    return copied


def _copy_one_run(manifest_path: Path, scratch: Path) -> Path:
    run_dir = manifest_path.parent
    target = scratch / "runs" / run_dir.parent.name / run_dir.name
    (target / "portfolio-private").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_path, target / "run.json")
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
        _copy_one_run(found, scratch)
        try:
            current = json.loads(found.read_text(encoding="utf-8"))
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
    if len(priced) < 2:
        return None, []
    base = priced[0].open
    # The curve starts at the first open (1.0): a first-day loss is a drawdown from
    # the capital the strategy started with, not from that day's close.
    curve = [1.0] + [bar.close / base for bar in priced]
    return (priced[-1].close / base - 1.0) * 100.0, curve


def _benchmark_summary(bars_loader: BarsLoader, market: str, ticker: str, days: list[date]) -> dict[str, Any]:
    """Benchmark return over the *requested* sessions, or an explicit "not comparable".

    A benchmark that lacks the first or last requested session would silently
    measure a shorter period than the strategy, so no return is reported then.
    """
    try:
        bars = bars_loader(market, ticker, days[0], days[-1]) or {}
    except Exception:
        bars = {}
    priced = [day for day in days if day in bars]
    endpoints = bool(days) and days[0] in bars and days[-1] in bars
    value, curve = _bench_return(bars, days) if endpoints else (None, [])
    return {
        "ticker": ticker,
        "total_return_pct": None if value is None else round(value, 3),
        "max_drawdown_pct": round(_max_drawdown(curve), 3) if curve else None,
        "comparable": value is not None,
        "coverage": {
            "requested_sessions": len(days), "priced_sessions": len(priced),
            "first_priced": priced[0].isoformat() if priced else None,
            "last_priced": priced[-1].isoformat() if priced else None,
            "missing_endpoint": None if endpoints else (
                "start" if days and days[0] not in bars else "end"),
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


def _code_revision() -> dict[str, Any]:
    supplied = os.getenv("TRADINGAGENTS_SOURCE_SHA", "").strip()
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
    policy: AutotraderPolicy | None = None,
    sessions: list[tuple[date, datetime, datetime]] | None = None,
    work_dir: Path | None = None,
    benchmark_loader: BarsLoader | None = None,
    policy_source: str | None = None,
    entry_mode: str | None = None,
    universe_path: Path | None = None,
    reports_at_open: bool = False,
) -> dict[str, Any]:
    """Run the shadow autotrader over archived runs and return a scored summary.

    ``bars_loader`` supplies the prices the strategy trades at; they must be the prices the archived reports
    quoted, so the stop and target levels in a report mean the same thing in the replay. ``benchmark_loader``
    supplies the comparison index (dividend- and split-adjusted); it defaults to ``bars_loader``.
    ``policy_source`` records which policy file the values came from, so a silent fallback to defaults shows.
    ``entry_mode="pure_rules"`` queues price-only signals for the next open. ``reports_at_open`` freezes
    the available reports before each open when comparing against that control.
    """
    market = market.upper()
    base_policy = policy or AutotraderPolicy()
    entry_mode = base_policy.entry_mode if entry_mode is None else entry_mode
    pure_rules = entry_mode == PURE_RULES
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
    warmup_start = first_day - timedelta(days=RULES_HISTORY_CALENDAR_DAYS + 10)
    allowed_days, previous_day = set(days), None
    if strict_replay:
        warmup = _sessions(market, warmup_start, first_day - timedelta(days=1))
        allowed_days.update(day for day, _, _ in warmup)
        previous_day = warmup[-1][0] if warmup else None
    revision = _code_revision()
    owned = work_dir is None
    scratch = Path(work_dir or tempfile.mkdtemp(prefix="autotrader-replay-"))
    try:
        runs = [] if pure_rules else _copy_runs(
            Path(archive_dir), scratch, market, start, end, before=sessions[-1][1] if reports_at_open else None)
        db_path = scratch / "paper" / "autotrader.sqlite"
        if pure_rules and db_path.exists():
            raise ValueError("pure_rules requires a fresh replay ledger")
        clock: dict[str, Any] = {"now": sessions[0][1], "phase": "open", "day": sessions[0][0],
                                "mid_held": set(), "mid_quoted": set(),
                                "high_targets": {}, "high_quoted": set()}
        bars_cache: dict[str, Mapping[date, Bar]] = {}
        history_cache: dict[str, Mapping[date, Bar]] = {}

        def validate_prices(bars: Mapping[date, Bar], start_day: date, end_day: date) -> dict[date, Bar]:
            return {day: clean for day, bar in bars.items()
                    if type(day) is date and start_day <= day <= end_day and day in allowed_days
                    and (clean := _price_bar(getattr(bar, "open", None), getattr(bar, "high", None),
                                             getattr(bar, "low", None), getattr(bar, "close", None))) is not None}

        def history(_market: str, ticker: str, start_day: date, end_day: date) -> Mapping[date, Bar]:
            """Long look-back bars for rules, with the date range enforced locally."""
            if ticker not in history_cache:
                try:
                    loaded = bars_loader(market, ticker, warmup_start, last_day) or {}
                    history_cache[ticker] = validate_prices(loaded, warmup_start, last_day) if strict_replay else loaded
                except Exception:
                    history_cache[ticker] = {}
            return {d: b for d, b in history_cache[ticker].items() if start_day <= d <= end_day}

        def bars_for(ticker: str) -> Mapping[date, Bar]:
            if ticker not in bars_cache:
                try:
                    load = history if pure_rules else bars_loader
                    quote_start = first_day - timedelta(days=7)
                    loaded = load(market, ticker, quote_start, last_day) or {}
                    bars_cache[ticker] = (validate_prices(loaded, quote_start, last_day)
                                          if reports_at_open and not pure_rules else loaded)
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

        def quote(_market: str, ticker: str, _now: datetime) -> float | None:
            bar = bars_for(ticker).get(clock["day"])
            if bar is None:
                return None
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

        options = {"clock_state": clock, "pure_rules": pure_rules} if strict_replay else {}
        trader_type = _SessionReplayTrader if options else PrismAutoTrader
        trader = trader_type(
            scratch, scratch / "state", policy=policy, clock=lambda: clock["now"],
            session_resolver=lambda market, now_local: {"is_open": True, "phase": "regular"},
            quote_loader=quote, bars_loader=history, **options,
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
        for day, opened, closed in sessions:
            clock.update(day=day, opened=opened)
            if pure_rules and previous_day is not None:
                _queue_pure_rules_entries(trader, market, day, opened, previous_day, universe, history)
            previous_day = day
            midday = opened + (closed - opened) / 2
            afternoon = midday + (closed - midday) / 2
            for phase, at in (("open", opened + timedelta(minutes=1)), ("mid", midday), ("high", afternoon),
                              ("close", closed - timedelta(minutes=1))):
                clock.update(now=at, phase=phase)
                if phase == "mid":
                    clock["mid_held"], clock["mid_quoted"] = held(), set()
                if phase == "high":
                    clock["high_targets"], clock["high_quoted"] = held_targets(), set()
                trader.tick_market(market)
            with closing(sqlite3.connect(db_path)) as conn:
                cash = float(conn.execute("SELECT cash FROM autotrader_accounts WHERE market=?", (market,)).fetchone()[0])
                positions = conn.execute(
                    "SELECT ticker, quantity, current_price FROM autotrader_positions WHERE market=? AND mode='shadow'",
                    (market,)).fetchall()
            value = cash
            marked = 0.0
            for ticker, quantity, current in positions:
                bar = bars_for(str(ticker)).get(day)
                marked += int(quantity) * (bar.close if bar else float(current))
            value += marked
            equity.append((day.isoformat(), value))
            exposure_shares.append(marked / value if value > 0 else 0.0)
            # Exposure means a position was actually held at the close; a flat
            # account that still carries realised P&L is not exposed.
            held_at_close.append(bool(positions))

        with closing(sqlite3.connect(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            trades = [dict(r) for r in conn.execute(
                "SELECT ticker, quantity, buy_price, sell_price, fee_and_tax, net_pnl, return_pct, holding_days, "
                "exit_reason, opened_at, closed_at, source_run_id, max_favorable_pct FROM autotrader_trades "
                "WHERE market=? ORDER BY closed_at",
                (market,))]
            open_positions = [dict(r) for r in conn.execute(
                "SELECT ticker, quantity, buy_price, current_price, opened_at, source_run_id FROM autotrader_positions "
                "WHERE market=? AND mode='shadow' ORDER BY opened_at", (market,))]
            pending = {str(r[0]): int(r[1]) for r in conn.execute(
                "SELECT status, COUNT(*) FROM autotrader_pending_entries WHERE market=? GROUP BY status", (market,))}
        recorded_runs = {run["run_id"] for run in runs}
        lineage_inputs = {
            path.relative_to(scratch).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for run_json in sorted((scratch / "runs").glob("*/*/run.json")) if run_json.parent.name not in recorded_runs
            for path in (run_json, run_json.parent / "portfolio-private" / "portfolio_candidates.json") if path.is_file()
        } if not pure_rules else {}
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
        return validate_prices(loaded, start, end) if strict_replay else loaded

    benchmark = _benchmark_summary(load_benchmark, market, bench_ticker, days)
    # Open positions still owe a sale: value them net of the sell-side slippage, fee and (KR) tax so a
    # strategy cannot look better by simply not closing its book at the end of the window.
    sell_drag = (policy.slippage_bps + policy.fee_bps + (policy.kr_sell_tax_bps if market == "KR" else 0.0)) / 10_000.0
    exit_cost = 0.0
    for position in open_positions:
        bar = bars_for(str(position["ticker"])).get(days[-1])
        exit_cost += int(position["quantity"]) * (bar.close if bar else float(position["current_price"])) * sell_drag
    liquidated = final - exit_cost
    exposure_pct = sum(exposure_shares) / len(exposure_shares) * 100.0
    total_return_pct = (final / capital - 1.0) * 100.0
    corporate_actions = {
        ticker: jumps for ticker, bars in sorted(bars_cache.items()) if (jumps := _suspected_corporate_actions(bars))}
    policy_data = {k: v for k, v in asdict(policy).items() if k != "live_orders_confirmed"}
    policy_data["entry_mode"] = entry_mode
    parameters = {"market": market, "start": start.isoformat(), "end": end.isoformat(), "policy": policy_data,
                  "report_cutoff": "no_reports" if pure_rules else "before_open" if reports_at_open else "tick",
                  "source_stale_since": os.getenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "").strip() or None}
    if pure_rules:
        parameters.update(universe=universe_receipt, pure_rules=dict(PURE_RULES_PARAMETERS))
    return {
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
            "가격은 일봉(시가·저가·종가)만 사용합니다. 장중 5분 점검은 시가, 장중 저가(보유 종목만), 종가 세 번으로 근사합니다.",
            "손절은 장중 저가에 체결된 것으로 계산해 손실을 크게 잡고, 같은 날 저가 손절이 먼저 검사됩니다. 손절에 걸리지 않은 보유 종목은 당일 고가가 목표가에 닿으면 목표가에 체결된 것으로 인정합니다(고가에 체결로 계산하지 않음).",
            "전략 일봉은 비수정 가격을 씁니다. 일봉에서 분할로 의심되는 급변이 있으면 price_basis에 표시합니다. "
            + ("비교 지수는 수정주가(배당·분할 반영)로 계산합니다." if benchmark_loader
               else "비교 지수는 전략과 같은 가격 기준으로 계산합니다."),
            "기말 보유분의 매도 슬리피지·수수료·세금을 반영한 수익률을 liquidated_total_return_pct로 함께 기록합니다. 승격 판단은 둘 중 보수적인 값을 씁니다.",
            "수수료·슬리피지·한국 매도세는 실제 shadow 정책 값을 그대로 씁니다.",
            ("순수 규칙은 직전 정규장까지의 일봉으로 판단하고 다음 정규장 시가에만 진입합니다. 보고서 입력은 없습니다."
             if pure_rules else "보고서는 당시 아카이브에 저장된 것만 쓰며, 이후 수정된 결과를 미리 보지 않습니다."),
            "일봉 근사입니다. 정오 저가 손절은 오후에 생긴 저가를 정오에 당겨 쓰므로, 재투자 가능한 전체 포트폴리오 수익률의 하한이 아닙니다. 장중 인과성이 필요한 성과는 분봉 재생으로 따로 검증해야 합니다.",
            "비교 지수는 요청 구간의 첫날 시가와 마지막 날 종가가 모두 있을 때만 수익률을 냅니다. 지수 추종 비용은 반영하지 않습니다.",
        ],
        "evidence_class": "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY",
    }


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


def kis_bars_loader(client: Any | None = None, *, adjusted: bool = False) -> BarsLoader:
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
                rows.update(_rows(payload, "KR", window_start, cursor))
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
                    chunk = _rows(payload, "US", start, cursor)
                    if not chunk:
                        break
                    found.update(chunk)
                    cursor = min(chunk) - timedelta(days=1)
                if found:
                    rows = found
                    break
        return {day: Bar(r["open"], r["high"], r["low"], r["price"]) for day, r in rows.items()}

    return load


def _cli_bars(archive_dir: Path, market: str, daily_bars: Path | None, pure_rules: bool) -> tuple[BarsLoader, BarsLoader | None]:
    if daily_bars is not None or pure_rules:
        path = daily_bars or archive_dir / "replay" / f"daily-bars-{market.lower()}.json"
        return archived_bars_loader(path, market), None
    client = _real_kis_client()
    return kis_bars_loader(client), kis_bars_loader(client, adjusted=True)


def write_replay_report(summary: Mapping[str, Any], out_dir: Path) -> dict[str, Path]:
    """Persist the JSON summary and a short Korean markdown read-out."""
    out_dir = Path(out_dir)
    mode_suffix = "-pure-rules" if summary.get("policy", {}).get("entry_mode") == PURE_RULES else ""
    stem = f"autotrader-replay-{summary['market'].lower()}-{summary['period']['start']}-{summary['period']['end']}{mode_suffix}"
    json_path = out_dir / f"{stem}.json"
    atomic_write_json(json_path, dict(summary))
    bench = summary["benchmark"]
    unit = "원" if summary["market"] == "KR" else "USD"
    lines = [
        f"# 자동매매 규칙 재현 백테스트 ({summary['market']}, {summary['period']['start']} ~ {summary['period']['end']})",
        "",
        f"- 사용한 보고서: {summary['source_runs']}건, 거래일 {summary['period']['sessions']}일",
        f"- 전략 수익률: {summary['total_return_pct']:+.2f}% (최대 낙폭 {summary['max_drawdown_pct']:.2f}%)",
        f"- 비교 지수 {bench['ticker']}: "
        + ("가격 없음" if bench["total_return_pct"] is None else
           f"{bench['total_return_pct']:+.2f}% (최대 낙폭 {bench['max_drawdown_pct']:.2f}%)"),
        f"- 청산 거래 {summary['closed_trades']}건, 승률 "
        + ("-" if summary["win_rate_pct"] is None else f"{summary['win_rate_pct']:.1f}%")
        + f", 실현 손익 {summary['realized_pnl']:,.0f}{unit}, 비용 {summary['costs_paid']:,.0f}{unit}",
        f"- 보유 종목이 있던 거래일: {summary['sessions_with_exposure']}일",
        "",
        "## 가정",
        *[f"- {item}" for item in summary["assumptions"]],
        *([f"- {MFE_NOTE}"] if summary.get("mfe_measurement", {}).get("is_lower_bound") else []),
        "",
        "## 청산 거래",
        "| 종목 | 수량 | 매수가 | 매도가 | 수익률 | 보유일 | 사유 |",
        "|---|---:|---:|---:|---:|---:|---|",
        *[f"| {t['ticker']} | {t['quantity']} | {t['buy_price']:,.2f} | {t['sell_price']:,.2f} | "
          f"{t['return_pct']:+.2f}% | {t['holding_days']} | {t['exit_reason']} |" for t in summary["trades"]],
    ]
    md_path = out_dir / f"{stem}.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": md_path}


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
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    pure_rules = args.entry_mode == PURE_RULES
    if args.universe is not None and not pure_rules:
        parser.error("--universe requires --entry-mode pure_rules")
    policy, source = None, None
    if args.state_dir:
        policy, source = load_replay_policy(args.state_dir)
    try:
        bars, benchmark = _cli_bars(args.archive_dir, args.market, args.daily_bars, pure_rules)
        summary = replay_autotrader(args.archive_dir, args.market, args.start, args.end, bars_loader=bars,
                                    benchmark_loader=benchmark, policy=policy, policy_source=source,
                                    entry_mode=args.entry_mode, universe_path=args.universe)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    paths = write_replay_report(summary, args.out_dir)
    print(json.dumps({k: summary[k] for k in ("market", "period", "source_runs", "total_return_pct",
                                              "max_drawdown_pct", "benchmark", "closed_trades", "win_rate_pct")}
                     | {"report": str(paths["markdown"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
