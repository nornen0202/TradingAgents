"""Holding-period calibration for the VTS round-trip target (read-only, stdout only).

Reads closed/open shadow trades from the shadow autotrader ledger (SQLite ``mode=ro``) and an
optional KR replay JSON, then reports holding-day quantiles, the exit-reason mix and a seeded
Monte Carlo range for the time to ``--target`` completed VTS round trips under the rule of at
most one new entry per market per session. It writes nothing and calls no network or broker.

    PYTHONPATH=. python tools/vts_roundtrip_calibration.py --ledger <archive>/paper/autotrader.sqlite \
        --replay <archive>/replay/autotrader-replay-kr-....json --as-of 2026-12-10T00:30:00+09:00
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import random
import sqlite3
import statistics
import sys
from zoneinfo import ZoneInfo

from tradingagents.execution.vts_roundtrips import classify_exit_reason

ZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}
# Approximate exchange holidays inside the simulation horizon (assumption, not a calendar feed).
HOLIDAYS = {
    "KR": {date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1)},
    "US": {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18)},
}


def _moment(value):
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _day(value, market):
    return _moment(value).astimezone(ZoneInfo(ZONES[market])).date()


def _is_session(day, market):
    return day.weekday() < 5 and day not in HOLIDAYS[market]


def _next_session(day, market):
    while not _is_session(day, market):
        day += timedelta(days=1)
    return day


def load_ledger(path, as_of):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        closed = [dict(r) for r in db.execute(
            "SELECT market,ticker,mode,holding_days,exit_reason,opened_at,closed_at FROM autotrader_trades WHERE mode='shadow'")]
        opened = [dict(r) for r in db.execute(
            "SELECT market,ticker,mode,opened_at FROM autotrader_positions WHERE mode='shadow'")]
        buys = [dict(r) for r in db.execute(
            "SELECT market,created_at FROM autotrader_order_intents WHERE mode='shadow' AND side='BUY' AND status='SUBMITTED'")]
        sessions = [dict(r) for r in db.execute(
            "SELECT DISTINCT market,session_date FROM autotrader_equity_curve WHERE mode='shadow'")]
    finally:
        db.close()
    for row in opened:
        row["age_days"] = (as_of.astimezone(ZoneInfo(ZONES[row["market"]])).date() - _day(row["opened_at"], row["market"])).days
    return closed, opened, buys, sessions


def load_replay(path):
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    market = document["market"].upper()
    closed = [{"market": market, "holding_days": t["holding_days"], "exit_reason": t["exit_reason"],
               "opened_at": t["opened_at"], "closed_at": t["closed_at"]} for t in document["trades"]]
    end = datetime.fromisoformat(document["period"]["end"] + "T23:59:59+00:00")
    opened = [{"market": market, "age_days": (end.date() - _moment(p["opened_at"]).date()).days}
              for p in document["open_positions"]]
    return closed, opened, document["period"]


def quantiles(values):
    values = sorted(values)
    if not values:
        return None
    qs = statistics.quantiles(values, n=4, method="inclusive") if len(values) > 1 else [values[0]] * 3
    return {"n": len(values), "median": statistics.median(values), "p25": qs[0], "p75": qs[2],
            "max": values[-1], "mean": round(statistics.fmean(values), 2)}


def kaplan_meier(closed_days, censored_days):
    """Return [(t, S(t))] steps with open positions right-censored at their current age."""
    survival, steps = 1.0, []
    for t in sorted(set(closed_days)):
        at_risk = sum(d >= t for d in closed_days) + sum(c >= t for c in censored_days)
        survival *= 1 - sum(d == t for d in closed_days) / at_risk
        steps.append((t, survival))
    return steps


def km_median(steps):
    return next((t for t, s in steps if s <= 0.5), None)


def km_sampler(steps, follow_up):
    def draw(rng):
        u = rng.random()
        for t, s in steps:
            if s <= u:
                return t
        return follow_up  # mass beyond the last observed exit: a lower bound, flagged in the output
    return draw


def empirical_sampler(values):
    values = list(values)
    return lambda rng: rng.choice(values)


def simulate(*, start, target, entry_probability, sampler, sims, seed, horizon_days=400):
    """Calendar days from ``start`` to ``target`` completed round trips (None when not reached)."""
    rng, results = random.Random(seed), []
    for _ in range(sims):
        exits = []
        for market in ZONES:
            day = _next_session(start, market)
            for _ in range(horizon_days):
                if rng.random() < entry_probability[market]:
                    exit_day = _next_session(day + timedelta(days=max(0, int(sampler(rng)))), market)
                    exits.append(exit_day)
                day = _next_session(day + timedelta(days=1), market)
                if (day - start).days > horizon_days:
                    break
        exits.sort()
        results.append((exits[target - 1] - start).days if len(exits) >= target else None)
    return results


def percentile(values, q):
    known = sorted(v for v in values if v is not None)
    if not known or len(known) < len(values) * 0.9:
        return None
    return known[min(len(known) - 1, int(q * len(known)))]


def entry_rates(buys, sessions):
    """Share of recorded shadow sessions (equity-curve rows) since the first buy with at least one BUY."""
    rates = {}
    for market in ZONES:
        days = {_day(b["created_at"], market) for b in buys if b["market"] == market}
        recorded = {date.fromisoformat(r["session_date"]) for r in sessions if r["market"] == market}
        window = {d for d in recorded if days and d >= min(days)}
        hit = len(days & window) if window else len(days)
        rates[market] = {"buys": sum(b["market"] == market for b in buys), "buy_days": len(days),
                         "sessions": len(window), "p_entry_day": round(hit / len(window), 3) if window else 0.0}
    return rates


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--replay")
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--season-start", default="2026-12-08T10:17:28+09:00")
    parser.add_argument("--target", type=int, default=20)
    parser.add_argument("--sims", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=20261210)
    args = parser.parse_args(argv)
    as_of, season = _moment(args.as_of), _moment(args.season_start)
    closed, opened, buys, sessions = load_ledger(args.ledger, as_of)
    start = as_of.astimezone(ZoneInfo("Asia/Seoul")).date()
    out = {"as_of": args.as_of, "seed": args.seed, "sims": args.sims, "target": args.target}
    out["ledger"] = {
        "closed": quantiles([r["holding_days"] for r in closed]),
        "closed_by_market": {m: quantiles([r["holding_days"] for r in closed if r["market"] == m]) for m in ZONES},
        "closed_since_season_start": sum(_moment(r["closed_at"]) >= season for r in closed),
        "opened_and_closed_in_season": sum(_moment(r["opened_at"]) >= season for r in closed),
        "exit_reason_mix": dict(Counter(classify_exit_reason(r["exit_reason"]) for r in closed)),
        "open_positions": len(opened), "open_age_days": quantiles([r["age_days"] for r in opened]),
        "entry_rates": entry_rates(buys, sessions),
    }
    steps = kaplan_meier([r["holding_days"] for r in closed], [r["age_days"] for r in opened])
    out["ledger"]["km_median_days"] = km_median(steps)
    follow_up = max([r["holding_days"] for r in closed] + [r["age_days"] for r in opened] + [0])
    samplers = {"ledger_closed_empirical": empirical_sampler([r["holding_days"] for r in closed]),
                "ledger_km_censoring_adjusted": km_sampler(steps, follow_up)}
    if args.replay:
        r_closed, r_open, period = load_replay(args.replay)
        out["replay"] = {"period": period, "closed": quantiles([r["holding_days"] for r in r_closed]),
                         "exit_reason_mix": dict(Counter(classify_exit_reason(r["exit_reason"]) for r in r_closed)),
                         "open_positions": len(r_open), "open_age_days": quantiles([r["age_days"] for r in r_open])}
        samplers["replay_kr_empirical"] = empirical_sampler([r["holding_days"] for r in r_closed])
    observed = {m: out["ledger"]["entry_rates"][m]["p_entry_day"] for m in ZONES}
    out["simulation"] = {"start": start.isoformat(), "entry_probability_observed": observed, "calendar_days_to_target": {}}
    for label, probability in (("observed_entry_rate", observed),
                               ("half_observed_entry_rate", {m: p / 2 for m, p in observed.items()}),
                               ("one_entry_every_session", {m: 1.0 for m in ZONES})):
        for name, sampler in samplers.items():
            runs = simulate(start=start, target=args.target, entry_probability=probability, sampler=sampler,
                            sims=args.sims, seed=args.seed)
            out["simulation"]["calendar_days_to_target"][f"{label}|{name}"] = {
                q: percentile(runs, p) for q, p in (("p10", .1), ("p50", .5), ("p90", .9))}
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
