"""Index-mirror and seeded same-sector controls for live shadow lanes."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import random
from statistics import fmean, median
from zoneinfo import ZoneInfo

from .lane_prereg import CAPITAL
from .lane_shadow_storage import ledger, mark_positions, positive, store_nav
from .prism_autotrader import MARKET_ZONES, _derive_stop_and_target, _premium_entry_ceiling, _report_reference_price


def l1_entries(conn, market):
    return [dict(row) for row in conn.execute(
        "SELECT ticker, sector, quantity, buy_price, opened_at, NULL AS closed_at FROM autotrader_positions "
        "WHERE market=? AND mode='shadow' UNION ALL "
        "SELECT ticker, sector, quantity, buy_price, opened_at, closed_at FROM autotrader_trades "
        "WHERE market=? AND mode='shadow' ORDER BY opened_at, ticker", (market, market),
    )]


def advance_mirror(path, snapshot, policy, ticker, entries, *, completed, upstream_ok, intraday_ok):
    """Journal each L1 lot separately, preserving exact notional with fractional ETF shares."""
    market, day = snapshot.market, snapshot.day
    capital = getattr(policy, CAPITAL[market])
    fee, slip = policy.fee_bps / 10_000, policy.slippage_bps / 10_000
    tax = policy.kr_sell_tax_bps / 10_000 if market == "KR" else 0
    with ledger(path, write=True) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS mirror_lots (
            source_ticker TEXT, opened_at TEXT, ticker TEXT NOT NULL, quantity REAL, buy_price REAL,
            debit REAL, closed_at TEXT, sell_price REAL, credit REAL, reason TEXT,
            PRIMARY KEY (source_ticker, opened_at))""")
        for entry in entries:
            key = (entry["ticker"], entry["opened_at"])
            lot = conn.execute("SELECT * FROM mirror_lots WHERE source_ticker=? AND opened_at=?", key).fetchone()
            if lot is None:
                raw = snapshot.mirror_price(ticker, entry["opened_at"])
                notional = entry["quantity"] * entry["buy_price"]
                price = raw * (1 + slip) if raw is not None else None
                conn.execute("INSERT INTO mirror_lots VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, NULL, ?)",
                             (*key, ticker, notional / price if price else None, price,
                              notional * (1 + fee) if price else None, None if price else "MISSING_MIRROR_ENTRY_QUOTE"))
                lot = conn.execute("SELECT * FROM mirror_lots WHERE source_ticker=? AND opened_at=?", key).fetchone()
            if entry["closed_at"] is not None and lot["closed_at"] is None:
                raw = snapshot.mirror_price(ticker, entry["closed_at"])
                price = raw * (1 - slip) if raw is not None else None
                credit = lot["quantity"] * price * (1 - fee - tax) if price and lot["quantity"] is not None else None
                reason = lot["reason"] or (None if credit is not None else "MISSING_MIRROR_EXIT_QUOTE")
                conn.execute("UPDATE mirror_lots SET closed_at=?, sell_price=?, credit=?, reason=? "
                             "WHERE source_ticker=? AND opened_at=?", (entry["closed_at"], price, credit, reason, *key))
        lots = [dict(row) for row in conn.execute("SELECT * FROM mirror_lots")]
        gaps = sorted({lot["reason"] for lot in lots if lot["reason"]})
        cash = capital + sum((lot["credit"] or 0) - (lot["debit"] or 0) for lot in lots)
        if completed:
            nav, missing = None, []
            if intraday_ok:
                opened = [lot for lot in lots if lot["closed_at"] is None and lot["quantity"] is not None]
                nav, missing = mark_positions(cash, opened, snapshot.closing_price)
            reason = ("NO_INTRADAY_PASS" if not intraday_ok else "L1_PASS_FAILED" if not upstream_ok
                      else gaps[0] if gaps else "MISSING_CLOSE" if missing else None)
            zone = ZoneInfo(MARKET_ZONES[market])
            closed = sum(bool(lot["closed_at"] and datetime.fromisoformat(lot["closed_at"]).astimezone(zone).date() == day)
                         for lot in lots)
            store_nav(conn, day, nav if not reason else None, reason, closed, missing or gaps)
        return {"lots": len(lots), "gaps": gaps, "cash": cash}


def seeded_pick(seed, market, entry, pool):
    if not pool:
        return None
    identity = json.dumps([seed, market, entry["ticker"], entry["opened_at"]], separators=(",", ":")).encode()
    rng = random.Random(int.from_bytes(hashlib.sha256(identity).digest()))
    return rng.choice(sorted(pool))


def _sector(value):
    sector = str(value or "").strip().casefold()
    return sector if sector != "unknown" else ""


def _candidate_pool(trader, snapshot, candidates, sector):
    if not sector:
        return {}
    pool = {}
    for candidate in candidates:
        if not isinstance(candidate, dict) or _sector(candidate.get("sector")) != sector:
            continue
        symbol = candidate.get("canonical_ticker")
        if not isinstance(symbol, str) or not (ticker := snapshot.symbol(symbol)):
            continue
        item = {"market": snapshot.market, "ticker": ticker, "earnings_date": None}
        event = trader.earnings_loader(snapshot.market, ticker, candidate)
        item["earnings_date"] = str(event) if event is not None else None
        reason, _ = trader._lane_entry_filter(item, snapshot.day)
        if reason in (None, "EARNINGS_DATE_UNKNOWN"):
            pool.setdefault(ticker, candidate)
    return pool


def _null_exits(state, trader, snapshot, risks):
    market, day, now = snapshot.market, snapshot.day, snapshot.now
    policy = trader.policy
    fee = policy.fee_bps / 10_000
    tax = policy.kr_sell_tax_bps / 10_000 if market == "KR" else 0
    zone = ZoneInfo(MARKET_ZONES[market])
    retained = []
    for pos in state["positions"]:
        price = snapshot.quote(market, pos["ticker"], now)
        if price is not None:
            pos["peak_price"] = max(pos["peak_price"], price)
            pos.update(trader._lane_trail(pos, price, day, zone))
            days = (day - datetime.fromisoformat(pos["opened_at"]).astimezone(zone).date()).days
            reason = trader._position_exit_reason(pos, price=price, days=days, risk=risks.get(pos["ticker"]))
            if reason:
                proceeds = pos["quantity"] * price * (1 - policy.slippage_bps / 10_000) * (1 - fee - tax)
                state["cash"] += proceeds
                state["realized_today"] += proceeds - pos["quantity"] * pos["buy_price"] * (1 + fee)
                state["closed_today"] += 1
                continue
        retained.append(pos)
    state["positions"] = retained


def _null_buy(state, trader, snapshot, entry, ticker, candidate):
    policy = trader.policy
    sector = _sector(entry["sector"])
    positions = state["positions"]
    if (len(positions) >= policy.max_slots or any(pos["ticker"] == ticker for pos in positions)
            or sum(pos["sector"] == sector for pos in positions) >= policy.max_same_sector
            or (policy.max_daily_new_buys and state["bought_today"] >= policy.max_daily_new_buys)):
        return "CAPACITY_OR_DAILY_LIMIT"
    market, now = snapshot.market, snapshot.now
    raw = snapshot.quote(market, ticker, now)
    nav, _ = mark_positions(state["cash"], positions, lambda symbol: snapshot.quote(market, symbol, now))
    if raw is None or nav is None:
        return "MISSING_QUOTE"
    if nav > 0 and state["realized_today"] / nav * 100 <= -policy.max_daily_loss_pct:
        return "DAILY_LOSS_CIRCUIT_BREAKER"
    reference = positive(_report_reference_price(candidate, market, now)) or raw
    if raw > _premium_entry_ceiling(reference, policy.buy_max_premium_pct):
        return "CHASE_LIMIT"
    buy = raw * (1 + policy.slippage_bps / 10_000)
    # The random draw replaces L1's signal selection; the selected name supplies its own support and ATR.
    stop, target = _derive_stop_and_target(candidate, current_price=reference, default_stop_pct=policy.default_stop_loss_pct,
                                           default_target_pct=policy.default_target_profit_pct,
                                           min_stop_pct=policy.min_stop_distance_pct)
    item = {"market": market, "ticker": ticker, "reference_price": reference, "stop_loss": stop, "target_price": target}
    stop, target, reason = trader._lane_levels(item, raw, buy, snapshot.day)
    if reason:
        return reason
    quantity = trader._risk_quantity(market, buy, stop, nav, state["cash"])
    if quantity < 1:
        return "RISK_BUDGET_UNDER_ONE_SHARE"
    state["cash"] -= quantity * buy * (1 + policy.fee_bps / 10_000)
    state["bought_today"] += 1
    positions.append({
        "market": market, "ticker": ticker, "sector": sector, "quantity": quantity, "opened_at": entry["opened_at"],
        "buy_price": buy, "peak_price": buy, "stop_loss": stop, "initial_stop": stop, "target_price": target,
        "breakeven_r": policy.breakeven_r_multiple, "trail_multiple": policy.trail_atr_multiple,
        "breakeven_armed": False, "highest_close": None, "atr_stop": True, "runner_active": False,
    })
    return None


def advance_null(path, snapshot, trader, seeds, entries, candidates, *, completed, upstream_ok, intraday_ok, treatment_nav):
    capital = getattr(trader.policy, CAPITAL[snapshot.market])
    stamp = snapshot.now.isoformat()
    day = snapshot.day.isoformat()
    risks = {snapshot.symbol(row["canonical_ticker"]): str(row.get("risk_action") or "NONE").upper()
             for row in candidates if isinstance(row, dict) and isinstance(row.get("canonical_ticker"), str)}
    with ledger(path, write=True) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS null_state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)")
        row = conn.execute("SELECT payload FROM null_state WHERE id=1").fetchone()
        data = json.loads(row["payload"]) if row else {
            "at": "", "session": "", "skips": {}, "gap": False,
            "attempted_draws": 0, "filled_draws": 0,
            "seeds": [{"cash": capital, "positions": []} for _ in seeds],
        }
        if "attempted_draws" not in data:
            # Older ledgers kept skips and the last processed timestamp only.
            missed = data["skips"].get("MISSED_L1_ENTRY", 0)
            processed = sum(entry["opened_at"] <= data["at"] for entry in entries) - missed
            data["attempted_draws"] = processed * len(seeds)
            data["filled_draws"] = data["attempted_draws"] - (sum(data["skips"].values()) - missed)
        if stamp < data["at"]:
            raise ValueError("Cannot rewind the L5 ledger")
        if day != data["session"]:
            for state in data["seeds"]:
                state.update(bought_today=0, closed_today=0, realized_today=0)
        if stamp > data["at"]:
            recent = [entry for entry in entries if data["at"] < entry["opened_at"] <= stamp]
            current = [entry for entry in recent if entry["opened_at"] == stamp]
            if len(recent) != len(current):
                data["gap"] = True
                data["skips"]["MISSED_L1_ENTRY"] = data["skips"].get("MISSED_L1_ENTRY", 0) + len(recent) - len(current)
            pools = {}
            for entry in current:
                sector = _sector(entry["sector"])
                if sector not in pools:
                    pools[sector] = _candidate_pool(trader, snapshot, candidates, sector)
            if snapshot.open <= snapshot.now < snapshot.close:
                for seed, state in zip(seeds, data["seeds"], strict=True):
                    _null_exits(state, trader, snapshot, risks)
                    for entry in current:
                        pool = pools[_sector(entry["sector"])]
                        ticker = seeded_pick(seed, snapshot.market, entry, pool)
                        reason = (_null_buy(state, trader, snapshot, entry, ticker, pool[ticker])
                                  if ticker is not None else "EMPTY_SECTOR_POOL")
                        data["attempted_draws"] += 1
                        if reason is None:
                            data["filled_draws"] += 1
                        else:
                            data["skips"][reason] = data["skips"].get(reason, 0) + 1
            data.update(at=stamp, session=day)
            conn.execute("INSERT OR REPLACE INTO null_state VALUES (1, ?)", (json.dumps(data, allow_nan=False),))
        attempted, filled = data["attempted_draws"], data["filled_draws"]
        summary = {"seeds": len(seeds), "skips": data["skips"], "matched_ratio": filled / attempted if attempted else 0.0}
        if completed:
            reason = ("NO_INTRADAY_PASS" if not intraday_ok else "L1_PASS_FAILED" if not upstream_ok
                      else "MISSED_L1_ENTRY" if data["gap"] else None)
            missing = []
            if reason is None:
                marks = [mark_positions(state["cash"], state["positions"], snapshot.closing_price)
                         for state in data["seeds"]]
                missing = sorted({ticker for _, gaps in marks for ticker in gaps})
                if missing:
                    reason = "MISSING_CLOSE"
            if reason is None:
                values = [nav for nav, _ in marks]
                summary |= {"mean_nav": fmean(values), "median_nav": median(values),
                            "min_nav": min(values), "max_nav": max(values)}
                if treatment_nav is not None and filled > 0:
                    rank = sum((value < treatment_nav) + 0.5 * (value == treatment_nav) for value in values)
                    summary["treatment_percentile"] = 100 * rank / len(values)
            store_nav(conn, snapshot.day, summary.get("mean_nav"), reason,
                      sum(state["closed_today"] for state in data["seeds"]), summary | {"missing": missing})
        return summary
