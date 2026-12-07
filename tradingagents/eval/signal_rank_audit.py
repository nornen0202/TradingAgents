"""Weekly, point-in-time rank audit of archived full-analysis decisions."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
from hashlib import sha256
import math
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from tradingagents.atomic_io import atomic_write_bytes, atomic_write_json
from tradingagents.backtest import _digest
from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.eval.archive_backtest import MARKETS
from tradingagents.eval.decision_scores import daily_bar_available_at, exchange_sessions, yahoo_bars
from tradingagents.eval.signal_alpha_audit import (
    BOOTSTRAP_SEED, BLOCK_SESSIONS, BOOTSTRAP_REPLICATES, MIN_SAMPLE, SELECTED, TAIL_FRACTION,
    _Bootstrap, _audit_scope, _candidate_references, _load_cohorts, _measure, _prepare_rows, _price_inputs,
)

SCHEMA = "tradingagents.signal-rank/v1"
HORIZONS = (5, 20)
RANDOM_SEED = 20261208
RANDOM_DRAWS = 100
BETA_SESSIONS = 60
BETA_MIN_PAIRS = 30
SCOPES = {
    "all": "점수가 있는 전체 후보",
    "buy_overweight": "BUY + OVERWEIGHT",
    "conditional": "HOLD + WAIT + 조건부 STARTER/ADD",
}
METRICS = ("spearman_ic", "top_minus_bottom", "sector_percentile", "mean_residual_return")


def _beta_estimator(frames, benchmark, market, sessions):
    labels = [label for label, _, _ in sessions]
    available = [daily_bar_available_at(market, label, close) for label, _, close in sessions]

    @lru_cache(maxsize=256)
    def daily_returns(symbol):
        frame = frames.get(symbol)
        if frame is None:
            return np.full(len(labels), np.nan)
        # Removing all copies makes a duplicate a gap. A gap invalidates both adjacent returns.
        close = frame.loc[~frame.index.duplicated(keep=False), "Close"].reindex(labels).astype(float)
        return close.pct_change(fill_method=None).to_numpy()

    base = daily_returns(benchmark)

    @lru_cache(maxsize=16_384)
    def beta_at(ticker, executed_at):
        end = bisect_right(available, executed_at)
        window = slice(max(0, end - BETA_SESSIONS), end)
        market_returns, asset_returns = base[window], daily_returns(ticker)[window]
        valid = np.isfinite(market_returns) & np.isfinite(asset_returns)
        if np.count_nonzero(valid) < BETA_MIN_PAIRS:
            return None
        x, y = market_returns[valid], asset_returns[valid]
        if np.ptp(x) == 0:
            return None
        x = x - x.mean()
        beta = float((x @ (y - y.mean())) / (x @ x))
        return beta if math.isfinite(beta) else None

    return beta_at


def _scope_rows(rows, scope):
    if scope == "buy_overweight":
        return [row for row in rows if row["rating"] in SELECTED]
    if scope == "conditional":
        return [row for row in rows if row["rating"] == "HOLD" and row["entry_action"] == "WAIT"
                and row["conditional_entry_action"] in {"STARTER", "ADD"}]
    return rows


def _priced(row, horizon):
    return row["conviction_score"] is not None and row["returns"][horizon]["status"] == "SCORED"


def _raw(row, horizon):
    return row["returns"][horizon]["raw_return"]


def _eligible_runs(cohorts, evidence, start, end):
    sources_by_key = defaultdict(list)
    for source, cohort in cohorts.items():
        for row in cohort:
            sources_by_key[tuple(row["dedup_key"])].append(source)
    preferred = {}
    for key, sources in sources_by_key.items():
        references = _candidate_references(sources, evidence)
        if references:
            preferred[key] = min(references, key=lambda source: (evidence[source]["rank_published_at"], source))

    runs = {}
    for source, rows in cohorts.items():
        if (not rows or evidence[source]["gaps"] or any(not start <= row["decision_date"] <= end for row in rows)
                or len({row["ticker"] for row in rows}) != len(rows)):
            continue
        # C1 rejects ambiguous overlapping cohorts. Count equivalent full rosters once.
        if all(preferred.get(tuple(row["dedup_key"])) == source for row in rows):
            runs[source] = rows
    return runs


def _sector_pools(source, known_sources, eligible, evidence):
    labels = defaultdict(set)
    for run_id in known_sources:
        for ticker, verified in evidence[run_id]["rank_sectors"].items():
            labels[ticker].update(verified)
    sectors = {ticker: next(iter(verified)) for ticker, verified in labels.items() if len(verified) == 1}
    cohort = eligible[source]
    entry = cohort[0]["entry_session"]
    for row in cohort:
        row["sector"] = sectors.get(row["ticker"])

    pools = defaultdict(dict)
    for run_id in known_sources:
        for row in eligible[run_id]:
            ticker = row["ticker"]
            if ticker in sectors and row["conviction_score"] is not None and row["entry_session"] == entry:
                pools[sectors[ticker]].setdefault(ticker, row)
    return pools


def _sector_percentile(pick, horizon, pools, run_id):
    if not _priced(pick, horizon):
        return None
    ticker = pick["ticker"]
    pool = pools.get(pick["sector"], {})
    peers = sorted(pool.keys() - {ticker})
    if not peers:
        return None
    key = int.from_bytes(sha256(f"{run_id}/{ticker}".encode()).digest()[:8], "big")
    rng = np.random.default_rng([RANDOM_SEED, key])
    drawn = [pool[peer] for peer in rng.choice(peers, size=RANDOM_DRAWS, replace=True)]
    # Keep the ex-ante draw fixed. An unsettled draw invalidates the pick rather than changing its distribution.
    if any(not _priced(peer, horizon) for peer in drawn):
        return None
    samples = np.array([_raw(peer, horizon) for peer in drawn])
    result = _raw(pick, horizon)
    ties = np.isclose(samples, result, rtol=1e-12, atol=1e-14)
    return float(100 * (np.count_nonzero((samples < result) & ~ties) + .5 * np.count_nonzero(ties)) / RANDOM_DRAWS)


def _run_cell(value, n):
    status = "INSUFFICIENT" if n < MIN_SAMPLE else "UNAVAILABLE" if value is None else "OK"
    return {"value": value, "n": n, "status": status}


def _rank_run(rows, horizon, pools, run_id, *, scope="all"):
    ranked = sorted((row for row in rows if row["conviction_score"] is not None),
                    key=lambda row: (row["conviction_score"], row["ticker"]))
    top, bottom = [], []
    spread = None
    if ranked:
        size = math.ceil(len(ranked) * TAIL_FRACTION)
        low, high = ranked[size - 1]["conviction_score"], ranked[-size]["conviction_score"]
        top = [row for row in ranked if row["conviction_score"] >= high]
        bottom = [row for row in ranked if row["conviction_score"] <= low]
        if low < high and all(_priced(row, horizon) for row in top + bottom):
            spread = mean(_raw(row, horizon) for row in top) - mean(_raw(row, horizon) for row in bottom)

    priced = [row for row in ranked if _priced(row, horizon)]
    scores = [row["conviction_score"] for row in priced]
    returns = [_raw(row, horizon) for row in priced]
    ic = None
    if len(set(scores)) > 1 and len(set(returns)) > 1:
        ranks = pd.DataFrame({"score": scores, "return": returns}).rank()
        ic = float(ranks["score"].corr(ranks["return"]))

    picks = top if scope == "all" else ranked
    pick_percentiles = {row["ticker"]: _sector_percentile(row, horizon, pools, run_id) for row in picks}
    observed = [value for value in pick_percentiles.values() if value is not None]

    residuals = [row["returns"][horizon]["residual_return"] for row in priced
                 if row["returns"][horizon]["residual_return"] is not None]
    return {
        "spearman_ic": _run_cell(ic, len(priced)),
        "top_minus_bottom": _run_cell(spread, len(top) + len(bottom) if spread is not None else 0),
        "sector_percentile": _run_cell(mean(observed) if observed else None, len(observed)),
        "pick_sector_percentiles": pick_percentiles,
        "mean_residual_return": _run_cell(mean(residuals) if residuals else None, len(residuals)),
        "n_top": len(top), "n_bottom": len(bottom),
    }


def _summarize(runs, bootstrap):
    summary = {}
    for scope in SCOPES:
        summary[scope] = {}
        for horizon in map(str, HORIZONS):
            points = defaultdict(list)
            for run in runs:
                for metric in METRICS:
                    value = run["scopes"][scope][horizon][metric]["value"]
                    if value is not None:
                        points[metric].append((run["date"], value))
            summary[scope][horizon] = {metric: bootstrap.cell(points[metric]) for metric in METRICS}
    return summary


def run_signal_rank_audit(archive, market, start, end, as_of, output_dir, *, price_snapshot=None, fetch=yahoo_bars):
    archive, market, start, end, cutoff, output = _audit_scope(archive, market, start, end, as_of, output_dir)
    zone, benchmark = MARKETS[market]
    rows, members, cohorts, evidence, inventory, sources = _load_cohorts(
        archive, market, start, end, cutoff, rank_metadata=True)
    start_day, end_day = start.isoformat(), end.isoformat()
    eligible = _eligible_runs(cohorts, evidence, start_day, end_day)
    run_clocks = {source: max(aware_datetime(row["executed_at"]) for row in cohort)
                  for source, cohort in eligible.items()}
    entry_clocks = {tuple(row["dedup_key"]): run_clocks[source]
                    for source, cohort in eligible.items() for row in cohort}
    first = min((date.fromisoformat(row["decision_date"]) for row in members), default=start)
    last = max((date.fromisoformat(row["decision_date"]) for row in members), default=end)
    history_start = min(start, first) - timedelta(days=3 * BETA_SESSIONS)
    sessions = list(exchange_sessions(market, history_start, max(end, last) + timedelta(days=4 * max(HORIZONS))))
    _prepare_rows(members, sessions, cutoff, entry_clocks=entry_clocks)
    scored = [row for row in members if row["conviction_score"] is not None]
    snapshot, frames = _price_inputs(scored, market, cutoff, benchmark, price_snapshot, fetch,
                                     history_first=sessions[0][0])
    diagnostics = _measure(members, cohorts, evidence, frames, benchmark, 0, 0)

    beta_at = _beta_estimator(frames, benchmark, market, sessions)
    ranked_rows = [row for cohort in eligible.values() for row in cohort]
    for row in ranked_rows:
        beta = beta_at(row["ticker"], aware_datetime(row["executed_at"])) if row["conviction_score"] is not None else None
        row["market_beta"] = beta
        for horizon in map(str, HORIZONS):
            result = row["returns"][horizon]
            base = result.get("benchmark_return")
            residual = _raw(row, horizon) - beta * base if _priced(row, horizon) and beta is not None and base is not None else None
            result["residual_return"] = residual if residual is not None and math.isfinite(residual) else None

    runs_by_day = defaultdict(list)
    for source, clock in run_clocks.items():
        runs_by_day[clock.astimezone(ZoneInfo(zone)).date()].append(source)
    runs, weeks = [], defaultdict(list)
    for day, sources_today in sorted(runs_by_day.items()):
        week = (day - timedelta(days=day.weekday())).isoformat()
        for source in sources_today:
            cohort, clock = eligible[source], run_clocks[source]
            known = [other for other in sources_today if other == source or evidence[other]["rank_published_at"] <= clock]
            pools = _sector_pools(source, known, eligible, evidence)
            outcomes = {scope: {horizon: _rank_run(_scope_rows(cohort, scope), horizon, pools, source, scope=scope)
                                for horizon in map(str, HORIZONS)} for scope in SCOPES}
            run = {"run_id": source, "date": day.isoformat(), "decision_at": clock.isoformat(), "week_start": week,
                   "entry_session": cohort[0]["entry_session"], "scopes": outcomes}
            runs.append(run)
            weeks[week].append(run)

    labels = [label for label, _, _ in sessions]
    bootstrap = _Bootstrap(labels[bisect_left(labels, start_day):bisect_left(labels, end_day) + 1])
    data = {
        "schema": SCHEMA,
        "parameters": {"market": market, "benchmark": benchmark, "start": start_day, "end": end_day,
                       "as_of": cutoff.isoformat(), "horizons": list(HORIZONS), "min_sample": MIN_SAMPLE,
                       "tail_fraction": TAIL_FRACTION, "random_seed": RANDOM_SEED, "random_draws": RANDOM_DRAWS,
                       "beta_sessions": BETA_SESSIONS, "beta_min_pairs": BETA_MIN_PAIRS,
                       "bootstrap_seed": BOOTSTRAP_SEED, "bootstrap_replicates": BOOTSTRAP_REPLICATES,
                       "bootstrap_block_sessions": BLOCK_SESSIONS},
        "input_hashes": {"archive_manifests_sha256": _digest(sources), "price_panels_sha256": snapshot["panels_sha256"]},
        "archive_inventory": inventory,
        "coverage": {"verified_judgments": len(rows), "eligible_runs": len(eligible),
                     "excluded_runs": sorted(cohorts.keys() - eligible.keys()),
                     "unscored_judgments": sum(row["conviction_score"] is None for row in ranked_rows)},
        "cohort_diagnostics": diagnostics,
        "summary": _summarize(runs, bootstrap),
        "by_week": {week: _summarize(group, bootstrap) for week, group in sorted(weeks.items())},
        "runs": runs,
        "records": ranked_rows,
    }
    output.mkdir(parents=True, exist_ok=False)
    atomic_write_json(output / "price-inputs.json", snapshot)
    atomic_write_bytes(output / "signal_rank.ko.md", _report(data).encode("utf-8"))
    atomic_write_json(output / "signal_rank.json", data)
    return data


def _report(data):
    params = data["parameters"]
    lines = ["# 주간 신호 순위 감사", "", f"{params['market']} · {params['start']} ~ {params['end']}", "",
             f"정산 기준 · {params['as_of']}", "", "각 칸의 괄호는 유효 실행 수입니다.", ""]
    formats = (".3f", ".2%", ".1f", ".2%")
    for scope, title in SCOPES.items():
        lines.extend([f"## {title}", "",
                      "| 주 시작일 | 보유 거래일 | 순위 IC | 상·하위 수익률 차 | 동일 섹터 백분위 | 베타 차감 수익률 |",
                      "|---|---:|---:|---:|---:|---:|"])
        for week, summary in [("전체", data["summary"]), *data["by_week"].items()]:
            for horizon, metrics in summary[scope].items():
                cells = []
                for metric, fmt in zip(METRICS, formats):
                    cell = metrics[metric]
                    label = cell["status"] if cell["status"] == "INSUFFICIENT" else format(cell["mean"], fmt)
                    cells.append(f"{label} ({cell['n']})")
                lines.append("| " + " | ".join([week, horizon, *cells]) + " |")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--market", required=True, choices=MARKETS)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--as-of", required=True, help="Timezone-aware ISO settlement cutoff")
    parser.add_argument("--output-dir", required=True, type=Path, help="New directory outside the archive")
    parser.add_argument("--price-snapshot", type=Path, help="Replay a prior price-inputs.json without fetching prices")
    args = parser.parse_args(argv)
    try:
        run_signal_rank_audit(args.archive, args.market, args.start, args.end, args.as_of,
                              args.output_dir, price_snapshot=args.price_snapshot)
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
    print(args.output_dir / "signal_rank.json")


if __name__ == "__main__":
    main()
