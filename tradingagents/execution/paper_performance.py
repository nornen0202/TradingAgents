"""Account-agnostic performance data model for the public paper/live trading page.

``build_performance_payload`` reads the autotrader ledger read-only and returns
one document made of ``accounts``. Every account, paper or live, has the same
shape, so a real-money account is just another entry whose ``kind`` is
``"live"`` (rows written with ``mode = 'kis_live'``). Another broker can plug in
by adding a function that returns the same account dictionaries.

The payload never carries account numbers, customer identifiers, broker
responses, order numbers or credentials. ``assert_public_safe`` enforces that
before anything is written.
"""

from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, time as dtime, timedelta, timezone
import json
import math
from pathlib import Path
import sqlite3
from typing import Any, Callable, Iterable
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_bytes, atomic_write_json

SCHEMA = "tradingagents.paper-performance/v1"
KST = ZoneInfo("Asia/Seoul")

CURRENCIES = {"KR": "KRW", "US": "USD"}
MARKET_LABELS = {"KR": "한국", "US": "미국"}
# Which execution venue each ledger mode represents. "live" is real money.
MODES = {
    "shadow": {"kind": "paper", "execution": "local_simulation", "label": "로컬 모의(Shadow)"},
    "kis_vts": {"kind": "paper", "execution": "broker_paper", "label": "KIS 모의투자"},
    "kis_live": {"kind": "live", "execution": "broker_live", "label": "KIS 실계좌"},
}
MARKET_SESSIONS = {  # (timezone, local close) used to place a daily close on the clock
    "KR": ("Asia/Seoul", dtime(15, 30)),
    "US": ("America/New_York", dtime(16, 0)),
}
BENCHMARKS = (
    {"id": "KOSPI", "label": "KOSPI", "symbol": "^KS11", "market": "KR"},
    {"id": "SPX", "label": "S&P 500", "symbol": "^GSPC", "market": "US"},
    {"id": "NASDAQ", "label": "NASDAQ", "symbol": "^IXIC", "market": "US"},
)
FX_SYMBOL = "KRW=X"  # KRW per 1 USD
FORBIDDEN_KEY_FRAGMENTS = (
    "account_no", "account_number", "accountno", "cano", "acnt", "token", "secret", "password",
    "app_key", "appkey", "api_key", "apikey", "customer", "broker_order", "order_no", "intent_id",
)
CACHE_MAX_AGE = timedelta(hours=6)

BenchmarkLoader = Callable[[str, date, date], list[tuple[str, float]]]


# --------------------------------------------------------------------------- helpers

def _f(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def _parse_utc(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def _pct(numerator: float, denominator: float) -> float:
    return numerator / denominator * 100.0 if denominator else 0.0


# --------------------------------------------------------------------------- ledger -> accounts

def _read_ledger(db_path: Path) -> dict[str, list[dict[str, Any]]]:
    tables = {
        "accounts": "SELECT * FROM autotrader_accounts",
        "positions": "SELECT * FROM autotrader_positions ORDER BY opened_at",
        "trades": "SELECT * FROM autotrader_trades ORDER BY closed_at",
        "curve": "SELECT * FROM autotrader_equity_curve ORDER BY observed_at",
        "intents": "SELECT market, mode, status FROM autotrader_order_intents",
        "pending": "SELECT market, mode, status FROM autotrader_pending_entries",
    }
    out: dict[str, list[dict[str, Any]]] = {}
    with closing(sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)) as conn:
        conn.row_factory = sqlite3.Row
        for name, query in tables.items():
            try:
                out[name] = [dict(row) for row in conn.execute(query)]
            except sqlite3.Error:
                out[name] = []
    return out


def _drawdown(curve: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], float]:
    peak = 0.0
    worst = 0.0
    series = []
    for point in curve:
        peak = max(peak, point["nav"])
        depth = _pct(point["nav"] - peak, peak) if peak > 0 else 0.0
        worst = min(worst, depth)
        series.append({"t": point["t"], "dd_pct": round(depth, 3)})
    return series, worst


def _consecutive(flags: Iterable[bool], target: bool) -> int:
    best = run = 0
    for flag in flags:
        run = run + 1 if flag is target else 0
        best = max(best, run)
    return best


def _trade_stats(trades: list[dict[str, Any]]) -> dict[str, Any]:
    ordered = sorted(trades, key=lambda t: t["closed_at"])
    wins = [t for t in ordered if t["return_pct"] > 0]
    losses = [t for t in ordered if t["return_pct"] <= 0]
    gain = sum(t["pnl"] for t in wins)
    loss = sum(t["pnl"] for t in losses)
    avg_win = sum(t["return_pct"] for t in wins) / len(wins) if wins else None
    avg_loss = sum(t["return_pct"] for t in losses) / len(losses) if losses else None
    best = max(ordered, key=lambda t: t["return_pct"], default=None)
    worst = min(ordered, key=lambda t: t["return_pct"], default=None)
    return {
        "closed_trades": len(ordered),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": _round(_pct(len(wins), len(ordered))) if ordered else None,
        "avg_win_pct": _round(avg_win),
        "avg_loss_pct": _round(avg_loss),
        "payoff_ratio": _round(avg_win / abs(avg_loss)) if avg_win is not None and avg_loss else None,
        "profit_factor": _round(gain / abs(loss)) if loss < 0 else None,
        "expectancy_pct": _round(sum(t["return_pct"] for t in ordered) / len(ordered)) if ordered else None,
        "avg_holding_days": _round(sum(t["holding_days"] for t in ordered) / len(ordered), 1) if ordered else None,
        "total_fees": _round(sum(t["fees"] for t in ordered)),
        "best_trade": {"ticker": best["ticker"], "name": best["name"], "return_pct": best["return_pct"]} if best else None,
        "worst_trade": {"ticker": worst["ticker"], "name": worst["name"], "return_pct": worst["return_pct"]} if worst else None,
        "max_consecutive_wins": _consecutive((t["return_pct"] > 0 for t in ordered), True),
        "max_consecutive_losses": _consecutive((t["return_pct"] > 0 for t in ordered), False),
    }


def _daily_stats(curve: list[dict[str, Any]], market: str) -> dict[str, Any]:
    """Day-over-day returns from the last observation of each local session date."""
    zone = ZoneInfo(MARKET_SESSIONS[market][0])
    last_by_day: dict[str, float] = {}
    for point in curve:
        last_by_day[_parse_utc(point["t"]).astimezone(zone).date().isoformat()] = point["nav"]
    days = sorted(last_by_day)
    returns = [
        (days[i], _pct(last_by_day[days[i]] - last_by_day[days[i - 1]], last_by_day[days[i - 1]]))
        for i in range(1, len(days)) if last_by_day[days[i - 1]] > 0
    ]
    values = [r for _, r in returns]
    stats: dict[str, Any] = {
        "observed_days": len(days),
        "best_day": {"date": max(returns, key=lambda r: r[1])[0], "return_pct": _round(max(values), 3)} if values else None,
        "worst_day": {"date": min(returns, key=lambda r: r[1])[0], "return_pct": _round(min(values), 3)} if values else None,
        "up_days": sum(1 for v in values if v > 0),
        "down_days": sum(1 for v in values if v < 0),
        "volatility_pct": None,
        "sharpe": None,
    }
    # Risk-adjusted ratios on a handful of days are noise; publish them only
    # once there are enough daily observations to mean something.
    if len(values) >= 10:
        mean = sum(values) / len(values)
        sd = math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))
        stats["volatility_pct"] = _round(sd * math.sqrt(252), 2)
        stats["sharpe"] = _round(mean / sd * math.sqrt(252), 2) if sd > 0 else None
    return stats


def _account_from_ledger(market: str, mode: str, ledger: dict[str, list[dict[str, Any]]],
                         *, primary_mode: str, now: datetime) -> dict[str, Any] | None:
    positions = [p for p in ledger["positions"] if p["market"] == market and p["mode"] == mode]
    trades = [t for t in ledger["trades"] if t["market"] == market and t["mode"] == mode]
    curve = [c for c in ledger["curve"] if c["market"] == market and c["mode"] == mode]
    intents = [i for i in ledger["intents"] if i["market"] == market and i["mode"] == mode]
    if not (positions or trades or intents):
        return None  # a mode that never traded is not an account worth showing
    meta = MODES.get(mode)
    if meta is None:
        return None
    base = next((a for a in ledger["accounts"] if a["market"] == market), None)
    initial = _f(base["initial_capital"]) if base else (10_000_000.0 if market == "KR" else 10_000.0)

    holdings = []
    for p in positions:
        qty = int(p["quantity"])
        buy, price = _f(p["buy_price"]), _f(p["current_price"])
        opened = _parse_utc(p["opened_at"])
        holdings.append({
            "ticker": p["ticker"],
            "name": p.get("display_name") or p["ticker"],
            "quantity": qty,
            "avg_price": round(buy, 4),
            "price": round(price, 4),
            "cost": round(buy * qty, 2),
            "market_value": round(price * qty, 2),
            "pnl": round((price - buy) * qty, 2),
            "return_pct": round(_pct(price - buy, buy), 2),
            "stop_loss": _round(_f(p.get("stop_loss")) or None, 4),
            "target_price": _round(_f(p.get("target_price")) or None, 4),
            "runner": bool(p.get("runner_active")),
            "opened_at": _iso(opened) if opened else None,
        })
    positions_value = sum(h["market_value"] for h in holdings)
    unrealized = sum(h["pnl"] for h in holdings)

    closed = []
    for t in trades:
        opened, closed_at = _parse_utc(t["opened_at"]), _parse_utc(t["closed_at"])
        closed.append({
            "ticker": t["ticker"],
            "name": t.get("display_name") or t["ticker"],
            "quantity": int(t["quantity"]),
            "buy_price": round(_f(t["buy_price"]), 4),
            "sell_price": round(_f(t["sell_price"]), 4),
            "pnl": round(_f(t["net_pnl"]), 2),
            "return_pct": round(_f(t["return_pct"]), 2),
            "fees": round(_f(t["fee_and_tax"]), 2),
            "holding_days": int(t["holding_days"]),
            "exit_reason": str(t["exit_reason"]),
            "opened_at": _iso(opened) if opened else None,
            "closed_at": _iso(closed_at) if closed_at else None,
        })
    realized = sum(t["pnl"] for t in closed)

    # Cash: the ledger keeps one cash balance per market, which belongs to the
    # mode that traded last. Any other mode falls back to its own last curve point.
    last_curve = curve[-1] if curve else None
    if mode == primary_mode and base:
        cash = _f(base["cash"])
    elif last_curve:
        cash = _f(last_curve["cash"])
    else:
        cash = initial - sum(h["cost"] for h in holdings) + realized
    nav = cash + positions_value

    # Equity curve: the observed points, preceded by the starting capital.
    points = [{"t": _iso(_parse_utc(c["observed_at"])), "nav": round(_f(c["nav"]), 2),
               "cash": round(_f(c["cash"]), 2), "positions_value": round(_f(c["positions_value"]), 2)}
              for c in curve if _parse_utc(c["observed_at"])]
    activity = [x for x in (_parse_utc(h["opened_at"]) for h in holdings) if x] + \
               [x for x in (_parse_utc(t["opened_at"]) for t in closed) if x]
    first_activity = min(activity) if activity else None
    started = min([x for x in [first_activity, _parse_utc(points[0]["t"]) if points else None] if x], default=now)
    if not points or abs(points[0]["nav"] - initial) > 0.005:
        points.insert(0, {"t": _iso(started), "nav": round(initial, 2), "cash": round(initial, 2), "positions_value": 0.0})
    # The live position values move between curve writes; close the curve on them.
    points.append({"t": _iso(now), "nav": round(nav, 2), "cash": round(cash, 2), "positions_value": round(positions_value, 2)})
    for point in points:
        point["return_pct"] = round(_pct(point["nav"] - initial, initial), 3)
    drawdown, mdd = _drawdown(points)

    fills = [{"t": h["opened_at"], "side": "BUY", "ticker": h["ticker"], "name": h["name"], "quantity": h["quantity"],
              "price": h["avg_price"], "amount": h["cost"], "reason": None} for h in holdings]
    for t in closed:
        fills.append({"t": t["opened_at"], "side": "BUY", "ticker": t["ticker"], "name": t["name"], "quantity": t["quantity"],
                      "price": t["buy_price"], "amount": round(t["buy_price"] * t["quantity"], 2), "reason": None})
        fills.append({"t": t["closed_at"], "side": "SELL", "ticker": t["ticker"], "name": t["name"], "quantity": t["quantity"],
                      "price": t["sell_price"], "amount": round(t["sell_price"] * t["quantity"], 2), "reason": t["exit_reason"],
                      "pnl": t["pnl"], "return_pct": t["return_pct"]})
    fills.sort(key=lambda f: (f["t"] or "", f["side"] != "SELL"), reverse=True)

    by_ticker: dict[str, dict[str, Any]] = {}
    for t in closed:
        row = by_ticker.setdefault(t["ticker"], {"ticker": t["ticker"], "name": t["name"], "trades": 0,
                                                 "realized_pnl": 0.0, "open_quantity": 0, "unrealized_pnl": 0.0})
        row["trades"] += 1
        row["realized_pnl"] += t["pnl"]
    for h in holdings:
        row = by_ticker.setdefault(h["ticker"], {"ticker": h["ticker"], "name": h["name"], "trades": 0,
                                                 "realized_pnl": 0.0, "open_quantity": 0, "unrealized_pnl": 0.0})
        row["open_quantity"] += h["quantity"]
        row["unrealized_pnl"] += h["pnl"]
    for row in by_ticker.values():
        row["realized_pnl"] = round(row["realized_pnl"], 2)
        row["unrealized_pnl"] = round(row["unrealized_pnl"], 2)
        row["total_pnl"] = round(row["realized_pnl"] + row["unrealized_pnl"], 2)

    pnl = nav - initial
    stats = {**_trade_stats(closed), **_daily_stats(points, market),
             "open_in_profit": sum(1 for h in holdings if h["pnl"] > 0),
             "open_in_loss": sum(1 for h in holdings if h["pnl"] < 0)}
    for h in holdings:
        h["weight_pct"] = round(_pct(h["market_value"], nav), 2)
    queued = sum(1 for p in ledger["pending"] if p["market"] == market and p["mode"] == mode and p["status"] == "QUEUED")
    return {
        "id": f"{meta['kind']}-{market.lower()}-{mode.replace('_', '-')}",
        "kind": meta["kind"],
        "execution": meta["execution"],
        "mode": mode,
        "label": f"{MARKET_LABELS[market]} · {meta['label']}",
        "market": market,
        "currency": CURRENCIES[market],
        "started_at": _iso(started),
        "as_of": _iso(now),
        "summary": {
            "initial_capital": round(initial, 2),
            "nav": round(nav, 2),
            "cash": round(cash, 2),
            "positions_value": round(positions_value, 2),
            "pnl": round(pnl, 2),
            "return_pct": round(_pct(pnl, initial), 3),
            "realized_pnl": round(realized, 2),
            "unrealized_pnl": round(unrealized, 2),
            "other_pnl": round(pnl - realized - unrealized, 2),
            "cash_ratio_pct": round(_pct(cash, nav), 2),
            "open_positions": len(holdings),
            "queued_entries": queued,
            "max_drawdown_pct": round(mdd, 3),
        },
        "stats": stats,
        "curve": points,
        "drawdown": drawdown,
        "holdings": sorted(holdings, key=lambda h: -h["market_value"]),
        "trades": sorted(closed, key=lambda t: t["closed_at"] or "", reverse=True),
        "fills": fills,
        "by_ticker": sorted(by_ticker.values(), key=lambda r: -r["total_pnl"]),
    }


def read_ledger_accounts(db_path: Path, *, now: datetime) -> list[dict[str, Any]]:
    """Accounts from the autotrader ledger: one per (market, mode) that ever traded."""
    ledger = _read_ledger(Path(db_path))
    accounts = []
    for market in ("KR", "US"):
        latest: dict[str, str] = {}
        for row in ledger["curve"]:
            if row["market"] == market:
                latest[row["mode"]] = max(latest.get(row["mode"], ""), str(row["observed_at"]))
        primary = max(latest, key=latest.get, default="shadow")
        for mode in MODES:
            account = _account_from_ledger(market, mode, ledger, primary_mode=primary, now=now)
            if account:
                accounts.append(account)
    return accounts


# --------------------------------------------------------------------------- benchmarks & FX

def yahoo_loader(symbol: str, start: date, end: date) -> list[tuple[str, float]]:
    import yfinance as yf

    data = yf.Ticker(symbol).history(start=start.isoformat(), end=(end + timedelta(days=1)).isoformat(),
                                     auto_adjust=False, actions=False, timeout=10, raise_errors=True)
    return [(index.date().isoformat(), float(row["Close"])) for index, row in data.iterrows()
            if math.isfinite(float(row["Close"]))]


class CachedLoader:
    """Wrap a loader with a small JSON cache so a failed refresh keeps the last data."""

    def __init__(self, loader: BenchmarkLoader, cache_path: Path | None, *, now: datetime):
        self.loader, self.cache_path, self.now = loader, cache_path, now
        self.stale: set[str] = set()
        try:
            self.cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path and cache_path.is_file() else {}
        except (OSError, ValueError):
            self.cache = {}
        if not isinstance(self.cache, dict):
            self.cache = {}

    def __call__(self, symbol: str, start: date, end: date) -> list[tuple[str, float]]:
        entry = self.cache.get(symbol) if isinstance(self.cache.get(symbol), dict) else None
        fetched = _parse_utc(entry.get("fetched_at")) if entry else None
        covers = bool(entry) and entry.get("start", "9") <= start.isoformat()
        if entry and covers and fetched and self.now - fetched < CACHE_MAX_AGE:
            return [(d, c) for d, c in entry["rows"] if d <= end.isoformat()]
        try:
            rows = [(d, c) for d, c in self.loader(symbol, start, end)]
        except Exception:  # noqa: BLE001 - any provider failure must degrade to cache/none
            rows = []
        if rows:
            self.cache[symbol] = {"fetched_at": _iso(self.now), "start": start.isoformat(), "rows": rows}
            if self.cache_path:
                try:
                    atomic_write_json(self.cache_path, self.cache)
                except OSError:
                    pass
            return rows
        if entry:
            self.stale.add(symbol)
            return [(d, c) for d, c in entry["rows"] if d <= end.isoformat()]
        return []


def _close_instant(market: str, day: str) -> datetime:
    zone, close = MARKET_SESSIONS[market]
    return datetime.combine(date.fromisoformat(day), close, tzinfo=ZoneInfo(zone)).astimezone(timezone.utc)


def _comparison(account_start: datetime, account_return: float, rows: list[tuple[str, float]], market: str,
                bench: dict[str, str], *, stale: bool) -> dict[str, Any] | None:
    """Benchmark path rebased to the account's starting moment.

    The base is the last close at or before the account's start, so a benchmark
    never gets credit for (or is charged with) a move the account did not hold
    through. Points after the base are placed at their session close.
    """
    ordered = sorted((d, c) for d, c in rows if c > 0)
    base = None
    for day, close in ordered:
        if _close_instant(market, day) <= account_start:
            base = (day, close)
    if base is None:
        return None
    series = [{"t": _iso(_close_instant(market, d)), "date": d, "close": round(c, 2)}
              for d, c in ordered if d > base[0]]
    last = series[-1]["close"] if series else base[1]
    bench_return = _pct(last - base[1], base[1])
    return {
        "id": bench["id"], "label": bench["label"], "symbol": bench["symbol"],
        "base_date": base[0], "base_close": round(base[1], 2),
        "series": series,
        "return_pct": round(bench_return, 3),
        "excess_pct": round(account_return - bench_return, 3),
        "stale": stale,
    }


def attach_benchmarks(accounts: list[dict[str, Any]], loader: CachedLoader | None, *, now: datetime) -> None:
    for account in accounts:
        account["comparison"] = []
    if loader is None or not accounts:
        return
    earliest = min(_parse_utc(a["started_at"]) for a in accounts).date() - timedelta(days=10)
    cache: dict[str, list[tuple[str, float]]] = {}
    for bench in BENCHMARKS:
        cache[bench["id"]] = loader(bench["symbol"], earliest, now.date())
    for account in accounts:
        start = _parse_utc(account["started_at"])
        for bench in BENCHMARKS:
            rows = cache[bench["id"]]
            if not rows:
                continue
            item = _comparison(start, account["summary"]["return_pct"], rows, bench["market"], bench,
                               stale=bench["symbol"] in loader.stale)
            if item:
                account["comparison"].append(item)


def combine_accounts(accounts: list[dict[str, Any]], kind: str, fx: float | None, *, now: datetime) -> dict[str, Any] | None:
    """KRW-converted roll-up of every account of one kind, at a single fixed FX rate."""
    group = [a for a in accounts if a["kind"] == kind]
    if len({a["market"] for a in group}) < 2 or not fx or fx <= 0:
        return None

    def rate(account):
        return fx if account["currency"] == "USD" else 1.0

    times = sorted({p["t"] for a in group for p in a["curve"]})
    curve = []
    for t in times:
        nav = cash = positions = 0.0
        for a in group:
            point = None
            for candidate in a["curve"]:  # curves are short; forward-fill the last known point
                if candidate["t"] <= t:
                    point = candidate
            if point is None:
                point = {"nav": a["summary"]["initial_capital"], "cash": a["summary"]["initial_capital"], "positions_value": 0.0}
            nav += point["nav"] * rate(a)
            cash += point["cash"] * rate(a)
            positions += point["positions_value"] * rate(a)
        curve.append({"t": t, "nav": round(nav), "cash": round(cash), "positions_value": round(positions)})
    initial = sum(a["summary"]["initial_capital"] * rate(a) for a in group)
    for point in curve:
        point["return_pct"] = round(_pct(point["nav"] - initial, initial), 3)
    drawdown, mdd = _drawdown(curve)
    nav = sum(a["summary"]["nav"] * rate(a) for a in group)
    realized = sum(a["summary"]["realized_pnl"] * rate(a) for a in group)
    unrealized = sum(a["summary"]["unrealized_pnl"] * rate(a) for a in group)
    cash = sum(a["summary"]["cash"] * rate(a) for a in group)
    meta = {"paper": "모의", "live": "실계좌"}[kind]
    # Trade statistics are ratios and counts, so trades from both markets can be
    # pooled once the money fields are converted to KRW.
    pooled = [{**t, "pnl": t["pnl"] * rate(a), "fees": t["fees"] * rate(a)} for a in group for t in a["trades"]]
    combined_stats = {**_trade_stats(pooled),
                      "open_in_profit": sum(a["stats"]["open_in_profit"] for a in group),
                      "open_in_loss": sum(a["stats"]["open_in_loss"] for a in group),
                      "observed_days": max(a["stats"]["observed_days"] for a in group),
                      "best_day": None, "worst_day": None, "up_days": None, "down_days": None,
                      "volatility_pct": None, "sharpe": None}
    return {
        "id": f"{kind}-all", "kind": kind, "execution": "combined", "mode": "combined",
        "label": f"{meta} 전체(원화 환산)", "market": "ALL", "currency": "KRW",
        "started_at": min(a["started_at"] for a in group), "as_of": _iso(now),
        "fx": {"symbol": FX_SYMBOL, "krw_per_usd": round(fx, 2), "note": "미국 계좌는 같은 환율로 환산해 합산합니다. 환율 변동 손익은 반영하지 않습니다."},
        "summary": {
            "initial_capital": round(initial), "nav": round(nav), "cash": round(cash),
            "positions_value": round(nav - cash), "pnl": round(nav - initial),
            "return_pct": round(_pct(nav - initial, initial), 3),
            "realized_pnl": round(realized), "unrealized_pnl": round(unrealized),
            "other_pnl": round(nav - initial - realized - unrealized),
            "cash_ratio_pct": round(_pct(cash, nav), 2),
            "open_positions": sum(a["summary"]["open_positions"] for a in group),
            "queued_entries": sum(a["summary"]["queued_entries"] for a in group),
            "max_drawdown_pct": round(mdd, 3),
        },
        "stats": combined_stats, "curve": curve, "drawdown": drawdown,
        "holdings": [], "trades": [], "fills": [], "by_ticker": [], "comparison": [],
        "members": [a["id"] for a in group],
    }


# --------------------------------------------------------------------------- public payload

def assert_public_safe(value: Any, path: str = "$") -> None:
    """Refuse any payload with a key that could carry an identifier or credential."""
    if isinstance(value, dict):
        for key, item in value.items():
            lowered = str(key).lower()
            if any(fragment in lowered for fragment in FORBIDDEN_KEY_FRAGMENTS):
                raise ValueError(f"Private field in public paper performance payload: {path}.{key}")
            assert_public_safe(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            assert_public_safe(item, f"{path}[{index}]")


def build_performance_payload(
    archive_dir: Path,
    *,
    now: datetime | None = None,
    benchmark_loader: BenchmarkLoader | None = None,
    use_cache: bool = True,
    lane_comparison: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    paper_dir = Path(archive_dir) / "paper"
    db_path = paper_dir / "autotrader.sqlite"
    accounts = read_ledger_accounts(db_path, now=now) if db_path.is_file() else []
    loader = None
    if benchmark_loader is not None or accounts:
        loader = CachedLoader(benchmark_loader or yahoo_loader,
                              paper_dir / "benchmark-cache.json" if use_cache else None, now=now)
    attach_benchmarks(accounts, loader, now=now)
    fx_rows = loader(FX_SYMBOL, now.date() - timedelta(days=10), now.date()) if loader and accounts else []
    fx = fx_rows[-1][1] if fx_rows else None
    combined = [c for c in (combine_accounts(accounts, kind, fx, now=now) for kind in ("paper", "live")) if c]
    if combined and accounts:
        # Give the roll-up the same benchmark lines, based on its own start.
        attach_benchmarks(combined, loader, now=now)
    payload = {
        "schema": SCHEMA,
        "generated_at": _iso(now),
        "notes": {
            "paper": "모의 계좌는 실제 주문이 아닌 규칙 기반 시뮬레이션이며 슬리피지·수수료를 가정해 계산합니다.",
            "benchmarks": "지수는 계좌 시작 직전 종가를 기준으로 같은 날부터 다시 계산합니다. 지수 데이터가 없으면 비교선을 숨깁니다.",
            "live": "실계좌 거래가 시작되면 같은 형식의 계좌로 이 목록에 추가됩니다.",
        },
        "benchmarks": [{"id": b["id"], "label": b["label"], "symbol": b["symbol"]} for b in BENCHMARKS],
        "accounts": [*combined, *accounts],
    }
    if lane_comparison:
        payload["lane_comparison"] = lane_comparison
    assert_public_safe(payload)
    return payload


def _embed(payload: dict[str, Any]) -> str:
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build_public_paper_performance(
    archive_dir: Path,
    site_dir: Path,
    *,
    now: datetime | None = None,
    benchmark_loader: BenchmarkLoader | None = None,
    use_cache: bool = True,
    lane_comparison: dict[str, Any] | None = None,
) -> Path:
    """Write ``paper/index.html`` and ``paper/performance.json`` under the site."""
    from .paper_performance_page import render_page

    payload = build_performance_payload(archive_dir, now=now, benchmark_loader=benchmark_loader, use_cache=use_cache,
                                        lane_comparison=lane_comparison)
    target = Path(site_dir) / "paper"
    target.mkdir(parents=True, exist_ok=True)
    document = (json.dumps(payload, ensure_ascii=False, indent=1, allow_nan=False) + "\n").encode("utf-8")
    atomic_write_bytes(target / "performance.json", document)
    index = target / "index.html"
    atomic_write_bytes(index, render_page(_embed(payload), show_lanes=bool(lane_comparison)).encode("utf-8"))
    return index
