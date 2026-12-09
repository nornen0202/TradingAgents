"""Isolated paths, session marks and point-in-time market data for R6."""
from __future__ import annotations

from contextlib import closing, contextmanager
from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from functools import cached_property
import json
import os
from pathlib import Path
import sqlite3
import stat

from tradingagents.charting.bars import finite
from tradingagents.research_calendar import research_sessions

from .autotrader_replay import VolumeBar, _price_bar, kis_bars_loader
from .lane_options import _product_row, default_instrument_loader
from .lane_prereg import LANES, MARKETS
from .prism_autotrader import RULES_HISTORY_CALENDAR_DAYS, _load_kr_last_price, _load_us_last_price


def _check_node(path: Path) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if (path.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (not stat.S_ISDIR(info.st_mode) and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1))):
        raise ValueError(f"Unsafe lane path (link, reparse point or special file): {path}")


class LanePaths:
    def __init__(self, archive: Path, state: Path, lanes: Path | None = None):
        self.archive = archive.resolve()
        self.operating = (state / "autotrader").resolve()
        self.operating_ledger = (self.archive / "paper" / "autotrader.sqlite").resolve()
        self.operating_files = [(self.operating / name).resolve() for name in ("enabled.json", "HALT", "policy-history.json")]
        default = self.operating / "lanes"
        proposed = Path(os.path.abspath(lanes or default))
        root = proposed.parent.resolve() / proposed.name
        if root == default:
            _check_node(root)
        else:
            if (root.is_relative_to(self.operating) or self.operating.is_relative_to(root)
                    or self.archive.is_relative_to(root)):
                raise ValueError(f"Lane directory overlaps operating state or archive: {root}")
        self.root = root
        self.check()

    def check(self):
        # Check directories before descending so a junction cannot lead into operating state.
        _check_node(self.root)
        root = self.root.resolve()
        protected = [self.operating_ledger, *self.operating_files]
        if root == self.operating or any(path.is_relative_to(root) for path in protected):
            raise ValueError(f"Lane directory overlaps operating state: {root}")
        pending = [self.root]
        while pending:
            directory = pending.pop()
            if not directory.exists():
                continue
            if not directory.is_dir():
                raise ValueError(f"Expected lane directory: {directory}")
            for path in directory.iterdir():
                _check_node(path)
                if path.resolve() in protected:
                    raise ValueError(f"Lane path resolves to an operating file: {path}")
                if path.is_dir():
                    pending.append(path)

    def history(self, path: Path) -> Path:
        target = path.parent.resolve() / path.name
        if target.parent != self.root or target.is_relative_to(self.archive) or target.name.lower() == "window.json":
            raise ValueError("Choose a dedicated R6 policy-history file directly inside the lanes root, outside the archive")
        _check_node(target)
        if target.exists() and not target.is_file():
            raise ValueError(f"Expected a dedicated R6 policy-history file: {target}")
        return target

    def lane(self, lane: str, market: str, epoch: int) -> Path:
        if lane not in LANES or market not in MARKETS or type(epoch) is not int or epoch < 1:
            raise ValueError("Invalid lane location")
        return self.root / lane / market / f"epoch-{epoch}"

    def performance_target(self, site: Path) -> Path:
        target = site.resolve() / "paper"
        for path in (target, target / "index.html", target / "performance.json"):
            _check_node(path)
        if target.is_relative_to(self.operating) or target.is_relative_to(self.archive):
            raise ValueError("Choose a site output directory outside operating state and archive")
        return target.parent


@contextmanager
def ledger(path: Path, *, write=False):
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
    database = path if write else f"{path.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(database, uri=not write, timeout=10)) as conn, conn:
        conn.row_factory = sqlite3.Row
        if write:
            conn.execute("BEGIN IMMEDIATE")
        yield conn


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return default


def positive(value):
    number = finite(value)
    return number if number is not None and number > 0 else None


def sector_name(value):
    name = value.strip() if isinstance(value, str) else ""
    return name if name and name.upper() != "UNKNOWN" else None


def default_sector_loader(market, symbol, *, client):
    """Read the industry name for a KIS-normalized symbol."""
    if market == "KR":
        return sector_name(_product_row(client.domestic_price(symbol)).get("bstp_kor_isnm"))
    for exchange in ("NAS", "NYS", "AMS"):
        try:
            payload = client.overseas_price_detail(symbol, exchange=exchange)
        except Exception:
            continue
        if isinstance(payload, tuple):
            payload = payload[0] if payload else None
        if name := sector_name(_product_row(payload).get("e_icod")):
            return name
    return None


class MarketSnapshot:
    """A single quote per listing and immutable completed-history evidence per session."""

    def __init__(self, directory, market, session, now, *, quotes=None, bars=None, instruments=None, sectors=None,
                 sessions=research_sessions, clock=None, token_cache_path=None):
        self.path = directory / "market-data.sqlite"
        self.market, self.session, self.now = market, session, now
        self.day, self.open, self.close = session
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.token_cache_path = token_cache_path
        self.quote_loader = quotes
        self.bars_loader = bars
        self.instrument_loader = instruments or self._live_instrument
        self.sector_loader = sectors or self._live_sector
        self.sessions = sessions
        self.prices = {}
        self.histories = {}
        self.classifications = {}
        self.sectors = {}
        self.errors = []
        with ledger(self.path, write=True) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS instruments (ticker TEXT PRIMARY KEY, kind TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS sectors (ticker TEXT PRIMARY KEY, name TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS bars (session TEXT, ticker TEXT, through TEXT, payload TEXT, "
                         "PRIMARY KEY (session, ticker, through))")
            conn.execute("CREATE TABLE IF NOT EXISTS mirror_quotes (at TEXT, ticker TEXT, price REAL, PRIMARY KEY(at, ticker))")
            conn.execute("CREATE TABLE IF NOT EXISTS intraday_passes (epoch INTEGER, session TEXT, lane TEXT, "
                         "PRIMARY KEY (epoch, session, lane))")

    @cached_property
    def daily_loader(self):
        return self.bars_loader or kis_bars_loader(self.client, require_volume=False)

    @cached_property
    def prior_sessions(self):
        start = self.day - timedelta(days=RULES_HISTORY_CALENDAR_DAYS)
        return {day for day, _, close in self.sessions(self.market, start, self.day - timedelta(days=1))
                if close <= self.now}

    @cached_property
    def client(self):
        from tradingagents.portfolio.kis import KisClient
        return KisClient.from_api_keys(environment="real", token_cache_path=self.token_cache_path,
                                       min_request_interval_seconds=1.05)

    def _live_quote(self, market, ticker):
        if market == "KR":
            # KIS uses the six-digit code for both boards. The adapter requires a suffix.
            if not ticker.endswith((".KS", ".KQ")):
                ticker += ".KS"
            return _load_kr_last_price(ticker, client=self.client, clock=self.clock)
        return _load_us_last_price(ticker, client=self.client, clock=self.clock)

    def _live_instrument(self, market, ticker):
        return default_instrument_loader(market, ticker, client=self.client)

    def _live_sector(self, market, ticker):
        return default_sector_loader(market, ticker, client=self.client)

    def symbol(self, ticker):
        symbol = ticker.strip().upper().split(":")[-1]
        if self.market == "KR":
            return symbol.removesuffix(".KS").removesuffix(".KQ")
        from tradingagents.dataflows.intraday.us_symbols import kis_symbol
        return kis_symbol(symbol)

    def _load(self, what, ticker, source, default=None):
        try:
            return source()
        except Exception as exc:
            self.errors.append({"source": what, "ticker": ticker, "error": type(exc).__name__})
            return default

    def quote(self, market, ticker, now):
        if market != self.market:
            raise ValueError("Snapshot market mismatch")
        symbol = self.symbol(ticker)
        if symbol not in self.prices:
            if self.quote_loader is None:
                quote_symbol = ticker.strip().upper().split(":")[-1] if market == "KR" else symbol
                load = lambda: self._live_quote(market, quote_symbol)
            else:
                load = lambda: self.quote_loader(market, symbol, self.now)
            self.prices[symbol] = positive(self._load("quote", symbol, load))
        return self.prices[symbol]

    def instrument(self, market, ticker):
        if market != self.market:
            raise ValueError("Snapshot market mismatch")
        symbol = self.symbol(ticker)
        if symbol not in self.classifications:
            with ledger(self.path) as conn:
                row = conn.execute("SELECT kind FROM instruments WHERE ticker IN (?, ?) "
                                   "ORDER BY kind IS NULL LIMIT 1", (symbol, f"{self.day}:{symbol}")).fetchone()
            if row is None:
                kind = self._load("instrument", symbol, lambda: self.instrument_loader(market, symbol))
                # Keep unknown classifications for this day only so an outage is recoverable.
                if not isinstance(kind, str) or not kind.strip():
                    kind = None
                    symbol_key = f"{self.day}:{symbol}"
                else:
                    symbol_key = symbol
                with ledger(self.path, write=True) as conn:
                    conn.execute("INSERT OR IGNORE INTO instruments VALUES (?, ?)", (symbol_key, kind))
            else:
                kind = row["kind"]
            self.classifications[symbol] = kind
        return self.classifications[symbol]

    def sector(self, market, ticker):
        if market != self.market:
            raise ValueError("Snapshot market mismatch")
        symbol = self.symbol(ticker)
        if not symbol:
            return None
        if symbol not in self.sectors:
            daily_key = f"{self.day}:{symbol}"
            with ledger(self.path) as conn:
                row = conn.execute("SELECT name FROM sectors WHERE ticker IN (?, ?) "
                                   "ORDER BY name IS NULL LIMIT 1", (symbol, daily_key)).fetchone()
            if row is None:
                name = sector_name(self._load("sector", symbol, lambda: self.sector_loader(market, symbol)))
                # A successful lookup is stable; empty results can be retried next session.
                with ledger(self.path, write=True) as conn:
                    conn.execute("INSERT OR IGNORE INTO sectors VALUES (?, ?)", (symbol if name else daily_key, name))
            else:
                name = row["name"]
            self.sectors[symbol] = name
        return self.sectors[symbol]

    def _history(self, ticker, *, completed):
        symbol = self.symbol(ticker)
        key = (symbol, completed)
        if key in self.histories:
            return self.histories[key]
        end = self.day if completed else self.day - timedelta(days=1)
        start = self.day if completed else self.day - timedelta(days=RULES_HISTORY_CALENDAR_DAYS)
        lookup = (self.day.isoformat(), symbol, end.isoformat())
        with ledger(self.path) as conn:
            row = conn.execute("SELECT payload FROM bars WHERE session=? AND ticker=? AND through=?", lookup).fetchone()
        cached = json.loads(row["payload"]) if row is not None else {}
        if cached:
            history = {date.fromisoformat(d): VolumeBar(*values) for d, values in cached.items()}
        else:
            raw = self._load("bars", symbol, lambda: self.daily_loader(self.market, symbol, start, end), {})
            history = {}
            permitted = {self.day} if completed else self.prior_sessions
            for day, item in (raw.items() if isinstance(raw, Mapping) else ()):
                if type(day) is date and day in permitted:
                    volume = finite(getattr(item, "volume", None))
                    bar = _price_bar(*(getattr(item, field, None) for field in ("open", "high", "low", "close")), volume)
                    if bar is not None:
                        history[day] = VolumeBar(bar.open, bar.high, bar.low, bar.close, getattr(bar, "volume", None))
            # Retry empty responses on the next pass, including previously cached empty histories.
            if history:
                payload = {str(day): [bar.open, bar.high, bar.low, bar.close, bar.volume] for day, bar in history.items()}
                with ledger(self.path, write=True) as conn:
                    conn.execute("INSERT OR REPLACE INTO bars VALUES (?, ?, ?, ?)", (*lookup, json.dumps(payload)))
        self.histories[key] = history
        return history

    def prior_bars(self, ticker):
        return self._history(ticker, completed=False)

    def bars(self, market, ticker, start, end):
        if market != self.market:
            raise ValueError("Snapshot market mismatch")
        return {day: bar for day, bar in self.prior_bars(ticker).items() if start <= day <= end}

    def closing_price(self, ticker):
        if self.now < self.close:
            raise ValueError("Closing marks require a completed session")
        bar = self._history(ticker, completed=True).get(self.day)
        return positive(bar.close) if bar else None

    def capture_mirror_quote(self, ticker):
        at = self.now.isoformat()
        price = positive(self.mirror_price(ticker, at))
        if price is not None:
            self.prices[self.symbol(ticker)] = price
        elif (price := self.quote(self.market, ticker, self.now)) is not None:
            with ledger(self.path, write=True) as conn:
                conn.execute("INSERT OR REPLACE INTO mirror_quotes VALUES (?, ?, ?)", (at, ticker, price))
        return price

    def mirror_price(self, ticker, at):
        with ledger(self.path) as conn:
            row = conn.execute("SELECT price FROM mirror_quotes WHERE at=? AND ticker=?", (at, ticker)).fetchone()
        return row["price"] if row else None

    def record_intraday_pass(self, epoch, lane):
        with ledger(self.path, write=True) as conn:
            conn.execute("INSERT OR IGNORE INTO intraday_passes VALUES (?, ?, ?)", (epoch, str(self.day), lane))

    def has_intraday_pass(self, epoch, lane):
        if lane in {"L4", "L5"}:
            lane = "L1"
        with ledger(self.path) as conn:
            return conn.execute("SELECT 1 FROM intraday_passes WHERE epoch=? AND session=? AND lane=?",
                                (epoch, str(self.day), lane)).fetchone() is not None


def _ensure_nav(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS lane_daily_nav (session TEXT PRIMARY KEY, nav REAL, reason TEXT, "
                 "closed_trades INTEGER NOT NULL, detail TEXT)")


def store_nav(conn, day, nav, reason, closed_trades, detail=None):
    _ensure_nav(conn)
    conn.execute(
        "INSERT INTO lane_daily_nav VALUES (?, ?, ?, ?, ?) ON CONFLICT(session) DO UPDATE SET "
        "nav=excluded.nav, reason=excluded.reason, closed_trades=excluded.closed_trades, detail=excluded.detail "
        "WHERE lane_daily_nav.nav IS NULL",
        (day.isoformat(), nav, reason, closed_trades, json.dumps(detail) if detail is not None else None),
    )


def nav_rows(path):
    if not path.is_file():
        return {}
    with ledger(path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='lane_daily_nav'").fetchone():
            return {}
        return {date.fromisoformat(row["session"]): dict(row)
                for row in conn.execute("SELECT * FROM lane_daily_nav ORDER BY session")}


def mark_positions(cash, positions, price):
    marks = [(pos, price(pos["ticker"])) for pos in positions]
    missing = sorted({pos["ticker"] for pos, mark in marks if mark is None})
    if missing:
        return None, missing
    return cash + sum(pos["quantity"] * mark for pos, mark in marks), []
