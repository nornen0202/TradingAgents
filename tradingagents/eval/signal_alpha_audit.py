"""Read-only, point-in-time audit of archived full-analysis signals."""
from __future__ import annotations

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from importlib.metadata import version
import json
import math
from pathlib import Path
from statistics import mean, median
import subprocess
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from tradingagents.atomic_io import atomic_write_bytes, atomic_write_json
from tradingagents.backtest import _day, _digest
from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.eval.archive_backtest import MARKETS, _judgments, _price_panel
from tradingagents.eval.decision_scores import _asset_return, daily_bar_available_at, exchange_sessions, yahoo_bars
from tradingagents.execution.prism_autotrader import AutotraderPolicy
from tradingagents.portfolio.gates import infer_market_regime

HORIZONS = (1, 5, 10, 20)
RATINGS = ("BUY", "OVERWEIGHT", "HOLD", "UNDERWEIGHT", "SELL", "NO_TRADE", "REVIEW")
SELECTED = ("BUY", "OVERWEIGHT")
BLOCK_SESSIONS = 20
BOOTSTRAP_REPLICATES = 2_000
BOOTSTRAP_SEED = 20261203
MIN_SAMPLE = 30
CI_PERCENTILES = (2.5, 97.5)
MIN_VALID_REPLICATE_FRACTION = 0.95
TAIL_FRACTION = 0.2
GATE_HORIZONS = (5, 20)
GATE_THRESHOLD = 0.0
GATE_METRIC = "net_candidate_excess"
EXCESS_FIELDS = ("market_excess", "candidate_excess", "net_market_excess", GATE_METRIC)
SCHEMA = "tradingagents.signal-alpha/v1"


def _code_revision():
    repo = Path(__file__).resolve().parents[2]
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=repo, text=True)
    except (OSError, subprocess.CalledProcessError):
        return {"head": None, "dirty": None}
    return {"head": head, "dirty": bool(dirty.strip())}


def _finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _label(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def _signal_metadata(row, entry_open, cutoff):
    row["score"] = _finite(row["score"])
    reported = _label(row.pop("reported_action"))
    entry = _label(row["entry_action"])
    conditional = _label(row["conditional_entry_action"])
    row.update(entry_action=entry, conditional_entry_action=conditional)
    if entry == "WAIT" and conditional in {"STARTER", "ADD"}:
        row["action"] = f"{conditional}_IF_TRIGGERED"
    elif reported and reported.endswith("_IF_TRIGGERED"):
        row["action"] = reported
    else:
        row["action"] = entry or reported
    regime = _label(row.pop("row_market_regime"))
    run_regime = _label(row.pop("run_market_regime"))
    batch = row.pop("batch_metrics")
    finished = aware_datetime(row.pop("ticker_phase_finished_at"))
    if regime:
        regime_source = "original_judgment"
    elif finished is not None and aware_datetime(row["executed_at"]) <= finished <= min(cutoff, entry_open):
        batch = batch if isinstance(batch, dict) else {}
        regime = run_regime or _label(batch.get("market_regime"))
        regime_source = "run_manifest" if regime else None
        if regime is None and (batch.get("stance_distribution") or batch.get("entry_action_distribution")):
            try:
                regime = infer_market_regime(batch)
                regime_source = "run_batch_inferred"
            except (TypeError, ValueError, AttributeError):
                pass
    else:
        regime_source = None
    row.update(market_regime=regime or "UNKNOWN", market_regime_source=regime_source)


def _prepare_rows(rows, sessions, cutoff, *, entry_clocks=None):
    openings = [slot[1] for slot in sessions]
    for row in rows:
        executed_at = aware_datetime(row["executed_at"])
        entry_clock = executed_at if entry_clocks is None else entry_clocks.get(tuple(row["dedup_key"]), executed_at)
        position = bisect_right(openings, entry_clock)
        entry, opening, _ = sessions[position]
        _signal_metadata(row, opening, cutoff)
        row.update(entry_session=entry, entry_at=opening.isoformat(), returns={})
        for horizon in HORIZONS:
            last, _, close = sessions[position + horizon - 1]
            available = daily_bar_available_at(row["market"], last, close)
            row["returns"][str(horizon)] = {
                "exit_session": last, "exit_close_at": close.isoformat(), "available_at": available.isoformat(),
                "status": "PENDING" if cutoff < available else "PRICE_MISSING",
            }


def _price_inputs(rows, market, cutoff, benchmark, snapshot_file, fetch, *, history_first=None):
    windows = [(row["entry_session"], result["exit_session"]) for row in rows
               for result in row["returns"].values() if result["status"] != "PENDING"]
    first = min((start for start, _ in windows), default=None)
    last = max((end for _, end in windows), default=None)
    if first is not None and history_first is not None:
        first = min(first, history_first)
    symbols = sorted({benchmark, *(row["ticker"] for row in rows
                                   if row["returns"]["1"]["status"] != "PENDING")}) if windows else []
    identity = {"schema": SCHEMA, "source": "Yahoo adjusted daily OHLC", "market": market,
                "as_of": cutoff.isoformat(), "first": first, "last": last, "symbols": symbols}
    if snapshot_file is None:
        panels = {symbol: _price_panel(symbol, first, last, fetch) for symbol in symbols}
    else:
        prior = json.loads(Path(snapshot_file).read_bytes())
        if not isinstance(prior, dict):
            raise ValueError("Price snapshot must be a JSON object.")
        panels = prior.get("panels")
        if (prior.get("identity") != identity or not isinstance(panels, dict) or sorted(panels) != symbols
                or prior.get("panels_sha256") != _digest(panels)):
            raise ValueError("Price snapshot identity, symbols or hash differs.")
    # Recheck snapshot rows locally too. Retain duplicate dates so the shared price reader rejects them.
    frames = {}
    for symbol, panel in panels.items():
        if not isinstance(panel, dict):
            raise ValueError(f"Invalid price panel for {symbol}.")
        if "error" in panel:
            if set(panel) != {"error"} or not isinstance(panel["error"], str):
                raise ValueError(f"Invalid price error in snapshot for {symbol}.")
            continue
        if not isinstance(panel.get("bars"), list):
            raise ValueError(f"Invalid price bars in snapshot for {symbol}.")
        bars = pd.DataFrame(panel["bars"], columns=["Date", "Open", "Close"]).set_index("Date")
        canonical = _price_panel(symbol, first, last, lambda *_: bars)
        if canonical != panel:
            raise ValueError(f"Invalid bars in price snapshot for {symbol}.")
        frames[symbol] = bars
    return {"identity": identity, "panels": panels, "panels_sha256": _digest(panels)}, frames


def _candidate_references(sources, evidence):
    if len(sources) == 1:
        return sources
    if any(evidence[source]["gaps"] for source in sources):
        return []
    keys_by_source = {source: evidence[source]["keys"] for source in sources}
    largest = max(keys_by_source.values(), key=len)
    if any(not keys <= largest for keys in keys_by_source.values()):
        return []
    # A contained, verified copy adds no independent judgment to compete with
    # the complete roster. Equal rosters are interchangeable references.
    return [source for source, keys in keys_by_source.items() if keys == largest]


def _measure(rows, cohorts, evidence, frames, benchmark, buy_cost, sell_cost):
    @lru_cache(maxsize=16_384)
    def window_return(symbol, entry, last):
        bars = frames.get(symbol)
        if bars is None:
            return None
        try:
            window = bars.loc[[entry] if entry == last else [entry, last]]
        except KeyError:
            return None
        return _finite(_asset_return(window, entry, last, "Open"))

    for row in rows:
        for result in row["returns"].values():
            if result["status"] == "PENDING":
                continue
            entry, last = row["entry_session"], result["exit_session"]
            raw = window_return(row["ticker"], entry, last)
            base = window_return(benchmark, entry, last)
            result["benchmark_return"] = base
            result["benchmark_status"] = "SCORED" if base is not None else "PRICE_MISSING"
            if raw is not None:
                net = (1 + raw) * (1 - sell_cost) / (1 + buy_cost) - 1
                result.update(status="SCORED", raw_return=raw, net_return=net,
                              market_excess=None if base is None else raw - base,
                              net_market_excess=None if base is None else net - base)
    diagnostics = {}
    sources_by_key = defaultdict(list)
    for source, cohort in cohorts.items():
        for row in cohort:
            sources_by_key[tuple(row["dedup_key"])].append(source)
        counts = Counter(row["ticker"] for row in cohort)
        gaps = evidence[source]["gaps"]
        tickers = sorted(counts.keys() | {ticker for _, ticker in gaps if ticker is not None})
        coverage = {
            "claimed_keys": [list(key) for key in sorted(evidence[source]["keys"])],
            "candidate_tickers": tickers,
            "candidate_count": len(tickers),
            "candidate_verified_count": len(counts),
            "unidentified_evidence_count": sum(count for (_, ticker), count in gaps.items() if ticker is None),
            "evidence_gaps": [
                {"reason": reason, "ticker": ticker, "count": gaps[reason, ticker]}
                for reason, ticker in sorted(gaps, key=lambda gap: (gap[0], gap[1] or ""))
            ],
            "by_horizon": {},
        }
        diagnostics[source] = coverage
        for horizon in map(str, HORIZONS):
            outcomes = [row["returns"][horizon] for row in cohort]
            eligible = [result["raw_return"] for result in outcomes if result["status"] == "SCORED"]
            priced = {row["ticker"] for row, result in zip(cohort, outcomes) if result["status"] == "SCORED"}
            if gaps:
                status = "INCOMPLETE_COHORT_EVIDENCE"
            elif len(counts) < 2:
                status = "TOO_FEW_CANDIDATES"
            elif len(counts) != len(cohort):
                status = "MULTIPLE_JUDGMENTS_PER_TICKER"
            elif any(result["status"] == "PENDING" for result in outcomes):
                status = "PENDING"
            elif len(eligible) != len(cohort):
                status = "PRICE_MISSING"
            else:
                status = "SCORED"
            coverage["by_horizon"][horizon] = {
                "candidate_status": status, "candidate_priced_count": len(priced),
                "candidate_return": mean(eligible) if status == "SCORED" else None,
            }

    for row in rows:
        sources = sources_by_key[tuple(row["dedup_key"])]
        references = _candidate_references(sources, evidence)
        row.update(candidate_sources=sources, candidate_reference_sources=references)
        for horizon, result in row["returns"].items():
            result.update(candidate_excess=None, net_candidate_excess=None)
            if not references:
                result.update(candidate_status="AMBIGUOUS_COHORT_MEMBERSHIP", candidate_count=None,
                              candidate_verified_count=None, candidate_priced_count=None, candidate_return=None)
                continue
            coverage = diagnostics[references[0]]
            result.update(coverage["by_horizon"][horizon], candidate_count=coverage["candidate_count"],
                          candidate_verified_count=coverage["candidate_verified_count"])
            baseline = result["candidate_return"]
            if baseline is not None:
                result.update(candidate_excess=result["raw_return"] - baseline,
                              net_candidate_excess=result["net_return"] - baseline)
    return diagnostics


class _Bootstrap:
    """Share date resamples across cells so comparisons retain same-day dependence."""
    def __init__(self, labels):
        self.labels = labels
        self.weights = None
        size = len(labels)
        if size >= 2 * BLOCK_SESSIONS:
            rng = np.random.default_rng(BOOTSTRAP_SEED)
            count = math.ceil(size / BLOCK_SESSIONS)
            starts = rng.integers(size - BLOCK_SESSIONS + 1, size=(BOOTSTRAP_REPLICATES, count, 1))
            draws = (starts + np.arange(BLOCK_SESSIONS)).reshape(BOOTSTRAP_REPLICATES, -1)[:, :size]
            self.weights = np.stack([np.bincount(draw, minlength=size) for draw in draws])

    def indices(self, points):
        return np.array([bisect_left(self.labels, day) for day, _ in points], dtype=int)

    def averages(self, indices, values):
        days, inverse = np.unique(indices, return_inverse=True)
        weights = self.weights[:, days]
        sums = weights @ np.bincount(inverse, weights=values)
        counts = weights @ np.bincount(inverse)
        return np.divide(sums, counts, out=np.full(len(sums), np.nan), where=counts != 0)

    def cell(self, points, control=None):
        values = [value for _, value in points]
        indices = self.indices(points)
        estimate = mean(values) if values else None
        result = {"n": len(values), "n_dates": len(set(indices)), "mean": estimate,
                  "median": median(values) if values and control is None else None, "ci95": None}
        series = [(indices, values)]
        if control is not None:
            control_indices = self.indices(control)
            control_values = [value for _, value in control]
            series.append((control_indices, control_values))
            result.update(n_control=len(control), n_control_dates=len(set(control_indices)),
                          mean=estimate - mean(control_values) if values and control_values else None)
        if any(len(group) < MIN_SAMPLE for _, group in series):
            return result | {"status": "INSUFFICIENT"}
        if self.weights is None or any(index.max() - index.min() < BLOCK_SESSIONS for index, _ in series):
            return result | {"status": "LIMITED_DATES"}
        replicates = self.averages(indices, values)
        if control is not None:
            replicates -= self.averages(control_indices, control_values)
        usable = replicates[np.isfinite(replicates)]
        result["bootstrap_valid_replicates"] = len(usable)
        if len(usable) < BOOTSTRAP_REPLICATES * MIN_VALID_REPLICATE_FRACTION:
            return result | {"status": "LIMITED_DATES"}
        return result | {"status": "OK", "ci95": np.percentile(usable, CI_PERCENTILES).tolist()}


def _daily_rank(rows, horizon):
    days = defaultdict(list)
    for row in rows:
        raw = row["returns"][horizon].get("raw_return")
        if row["score"] is not None and raw is not None:
            days[row["decision_date"]].append((row["score"], raw))
    records = []
    for day, pairs in sorted(days.items()):
        pairs.sort()
        scores, returns = zip(*pairs)
        ic = None
        if len(set(scores)) > 1 and len(set(returns)) > 1:
            ranks = pd.DataFrame({"score": scores, "return": returns}).rank()
            ic = float(ranks.corr().iloc[0, 1])
        size = math.ceil(len(pairs) * TAIL_FRACTION)
        low, high = scores[size - 1], scores[-size]
        spread = None
        if low < high:
            spread = mean(value for score, value in pairs if score >= high) - mean(
                value for score, value in pairs if score <= low)
        records.append({"date": day, "n": len(pairs), "spearman_ic": ic, "top_minus_bottom": spread})
    return records


def _summarize(rows, bootstrap, *, include_daily=False):
    stats = {}
    for horizon in map(str, HORIZONS):
        groups = {rating: defaultdict(list) for rating in RATINGS}
        for row in rows:
            result = row["returns"][horizon]
            for field in EXCESS_FIELDS:
                if result.get(field) is not None:
                    groups[row["rating"]][field].append((row["decision_date"], result[field]))
        rank = _daily_rank(rows, horizon)
        by_rating = {rating: {field: bootstrap.cell(fields[field]) for field in EXCESS_FIELDS}
                     for rating, fields in groups.items()}
        selected = {field: [point for rating in SELECTED for point in groups[rating][field]] for field in EXCESS_FIELDS}
        rest = {field: [point for rating in RATINGS if rating not in SELECTED for point in groups[rating][field]]
                for field in EXCESS_FIELDS}
        stats[horizon] = {
            "outcomes": dict(Counter(row["returns"][horizon]["status"] for row in rows)),
            "candidate_outcomes": dict(Counter(row["returns"][horizon]["candidate_status"] for row in rows)),
            "by_rating": by_rating,
            "selected": {field: bootstrap.cell(selected[field]) for field in EXCESS_FIELDS},
            "selected_minus_rest": {field: bootstrap.cell(selected[field], rest[field]) for field in EXCESS_FIELDS},
            **{field: bootstrap.cell([(day["date"], day[field]) for day in rank if day[field] is not None])
               for field in ("spearman_ic", "top_minus_bottom")},
        }
        if include_daily:
            stats[horizon]["daily_ranks"] = rank
    return stats


def _churn(rows, bootstrap):
    previous = {}
    flips = []
    for row in sorted(rows, key=lambda row: row["dedup_key"][2]):
        selected = row["rating"] in SELECTED
        ticker = row["ticker"]
        if ticker in previous:
            flips.append((row["decision_date"], int(previous[ticker] != selected)))
        previous[ticker] = selected
    return bootstrap.cell(flips) | {"flips": sum(value for _, value in flips)}


def _gate(summary):
    outcomes = {}
    for horizon in map(str, GATE_HORIZONS):
        cell = summary[horizon]["selected"][GATE_METRIC]
        interval = cell["ci95"]
        verdict = "INCONCLUSIVE"
        if interval is not None:
            if interval[0] >= GATE_THRESHOLD:
                verdict = "PASS"
            elif interval[1] < GATE_THRESHOLD:
                verdict = "FAIL"
        outcomes[horizon] = {"verdict": verdict, **cell}
    verdicts = {result["verdict"] for result in outcomes.values()}
    verdict = "FAIL" if "FAIL" in verdicts else "PASS" if verdicts == {"PASS"} else "INCONCLUSIVE"
    return {"verdict": verdict, "by_horizon": outcomes, "criteria": {
        "ratings": SELECTED, "horizons": GATE_HORIZONS, "metric": GATE_METRIC, "threshold": GATE_THRESHOLD,
        "pass": "all lower bounds >= threshold", "fail": "any upper bound < threshold",
        "otherwise": "INCONCLUSIVE",
    }}


def _audit_scope(archive, market, start, end, as_of, output_dir):
    start, end = _day(start), _day(end)
    market = market.upper()
    if market not in MARKETS:
        raise ValueError("Market must be KR or US.")
    zone, _ = MARKETS[market]
    cutoff = aware_datetime(as_of)
    if (cutoff is None or cutoff > datetime.now(timezone.utc) or start > end
            or end > cutoff.astimezone(ZoneInfo(zone)).date()):
        raise ValueError("Use ordered dates and a non-future timezone-aware cutoff.")
    cutoff = cutoff.astimezone(timezone.utc)
    archive, output = Path(archive).resolve(), Path(output_dir).resolve()
    if output.is_relative_to(archive):
        raise ValueError("Output directory must be outside the read-only archive.")
    if output.exists():
        raise ValueError("Output directory must be new.")
    return archive, market, start, end, cutoff, output


def _load_cohorts(archive, market, start, end, cutoff, *, rank_metadata=False):
    evidence = {}
    judgments, inventory, sources = _judgments(archive, start, end, cutoff, full_market=market,
                                               candidate_evidence=evidence, rank_metadata=rank_metadata)
    first_day, last_day = start.isoformat(), end.isoformat()
    rows = [row for row in judgments if first_day <= row["decision_date"] <= last_day]
    by_key = {tuple(row["dedup_key"]): row for row in judgments}
    selected_keys = {tuple(row["dedup_key"]) for row in rows}
    cohorts = {}
    member_keys = set()
    for source, coverage in sorted(evidence.items()):
        keys = coverage["keys"]
        if keys.isdisjoint(selected_keys) and not (coverage["overlaps_date_range"] and coverage["gaps"]):
            continue
        verified = keys & by_key.keys()
        cohorts[source] = [by_key[key] for key in sorted(verified)]
        member_keys.update(verified)
    members = [by_key[key] for key in sorted(member_keys)]
    return rows, members, cohorts, evidence, inventory, sources


def run_signal_alpha_audit(archive, market, start, end, as_of, output_dir, *, price_snapshot=None, fetch=yahoo_bars):
    archive, market, start, end, cutoff, output = _audit_scope(archive, market, start, end, as_of, output_dir)
    _, benchmark = MARKETS[market]
    revision = _code_revision()
    rows, members, cohorts, evidence, inventory, sources = _load_cohorts(archive, market, start, end, cutoff)
    first_day, last_day = start.isoformat(), end.isoformat()
    first = min((date.fromisoformat(row["decision_date"]) for row in members), default=start)
    last = max((date.fromisoformat(row["decision_date"]) for row in members), default=end)
    sessions = list(exchange_sessions(market, min(start, first), max(end, last) + timedelta(days=4 * max(HORIZONS))))
    _prepare_rows(members, sessions, cutoff)
    snapshot, frames = _price_inputs(members, market, cutoff, benchmark, price_snapshot, fetch)
    policy = AutotraderPolicy()
    buy_bps = policy.fee_bps + policy.slippage_bps
    sell_bps = buy_bps + (policy.kr_sell_tax_bps if market == "KR" else 0)
    cohort_diagnostics = _measure(members, cohorts, evidence, frames, benchmark, buy_bps / 10_000, sell_bps / 10_000)

    labels = [label for label, _, _ in sessions]
    bootstrap = _Bootstrap(labels[bisect_left(labels, first_day):bisect_left(labels, last_day) + 1])
    monthly, regimes = defaultdict(list), defaultdict(list)
    for row in rows:
        monthly[row["decision_date"][:7]].append(row)
        regimes[row["market_regime"]].append(row)
    summary = _summarize(rows, bootstrap, include_daily=True)
    data = {
        "schema": SCHEMA, "code_revision": revision,
        "input_hashes": {"archive_manifests_sha256": _digest(sources), "price_panels_sha256": snapshot["panels_sha256"]},
        "parameters": {"market": market, "benchmark": benchmark, "start": start.isoformat(), "end": end.isoformat(),
                       "as_of": cutoff.isoformat(), "horizons": HORIZONS,
                       "fee_bps_per_side": policy.fee_bps, "slippage_bps_per_side": policy.slippage_bps,
                       "buy_cost_bps": buy_bps, "sell_cost_bps": sell_bps, "kr_sell_tax_bps": policy.kr_sell_tax_bps,
                       "bootstrap_seed": BOOTSTRAP_SEED, "bootstrap_replicates": BOOTSTRAP_REPLICATES,
                       "bootstrap_block_sessions": BLOCK_SESSIONS, "bootstrap_calendar_sessions": len(bootstrap.labels),
                       "ci_percentiles": CI_PERCENTILES, "min_sample": MIN_SAMPLE, "tail_fraction": TAIL_FRACTION,
                       "min_valid_replicate_fraction": MIN_VALID_REPLICATE_FRACTION,
                       "exchange_calendar_version": version("exchange-calendars"),
                       "numpy_version": version("numpy"), "pandas_version": version("pandas")},
        "archive_inventory": inventory, "archive_inputs": sources,
        "cohorts": {source: [row["dedup_key"] for row in cohort] for source, cohort in cohorts.items()},
        "cohort_diagnostics": cohort_diagnostics,
        "gate": _gate(summary), "summary": summary, "churn": _churn(rows, bootstrap),
        "by_month": {key: _summarize(group, bootstrap) for key, group in sorted(monthly.items())},
        "by_market_regime": {key: _summarize(group, bootstrap) for key, group in sorted(regimes.items())},
        "cohort_only_records": [row for row in members if not first_day <= row["decision_date"] <= last_day],
        "records": rows,
    }
    report = _report(data)
    output.mkdir(parents=True, exist_ok=False)
    atomic_write_json(output / "price-inputs.json", snapshot)
    atomic_write_bytes(output / "signal_alpha.ko.md", report.encode("utf-8"))
    atomic_write_json(output / "signal_alpha.json", data)
    return data


def _display(value, spec=".2%"):
    return "—" if value is None else format(value, spec)


def _report(data):
    params = data["parameters"]
    lines = [
        "# 신호 수준 알파 감사", "",
        f"{params['market']} · {params['start']} ~ {params['end']} · 정산 기준 {params['as_of']}",
        f"원판단 {len(data['records']):,}건 · 게이트 0 **{data['gate']['verdict']}**", "",
        f"코드 HEAD `{data['code_revision']['head']}` · dirty `{data['code_revision']['dirty']}`",
        f"가격 입력 SHA-256 `{data['input_hashes']['price_panels_sha256']}`",
        f"원장 입력 SHA-256 `{data['input_hashes']['archive_manifests_sha256']}`",
        f"시장 기준 {params['benchmark']} · 진입 비용 {params['buy_cost_bps']:g} bp · "
        f"청산 비용 {params['sell_cost_bps']:g} bp",
        f"{params['bootstrap_block_sessions']}거래일 블록 · 재표집 {params['bootstrap_replicates']:,}회 · "
        f"시드 {params['bootstrap_seed']} · 최소 표본 {params['min_sample']}", "",
        "## BUY + OVERWEIGHT 게이트", "",
        "| 보유 거래일 | 후보 대비 비용 차감 평균 | 95% 구간 | 표본 | 상태 | 판정 |",
        "|---:|---:|---:|---:|---|---|",
    ]
    for horizon, cell in data["gate"]["by_horizon"].items():
        interval = " ~ ".join(map(_display, cell["ci95"])) if cell["ci95"] is not None else "—"
        lines.append(f"| {horizon} | {_display(cell['mean'])} | {interval} | {cell['n']} | "
                     f"{cell['status']} | {cell['verdict']} |")
    lines.extend([
        "", "두 기간 모두 하한이 0 이상이면 PASS, 어느 한 기간의 상한이 0 미만이면 FAIL이다.",
        "그 외는 INCONCLUSIVE다.", "", "## 후보 비교 검증", "",
        "| 거래일 | 후보 비교 상태 | 실행 수 |",
        "|---:|---|---:|",
    ])
    diagnostics = data["cohort_diagnostics"]
    for horizon in map(str, HORIZONS):
        counts = Counter(run["by_horizon"][horizon]["candidate_status"] for run in diagnostics.values())
        for status, count in sorted(counts.items()):
            lines.append(f"| {horizon} | {status} | {count} |")
    missing = [run for run in diagnostics.values() if run["evidence_gaps"]]
    if missing:
        reasons = Counter()
        for run in missing:
            for gap in run["evidence_gaps"]:
                reasons[gap["reason"]] += gap["count"]
        lines.extend(["", f"후보 증거 결측 실행 {len(missing)}건", "",
                      "| 사유 | 건수 |", "|---|---:|"])
        lines.extend(f"| {reason} | {count} |" for reason, count in sorted(reasons.items()))
    ambiguous = sum(not row["candidate_reference_sources"] for row in data["records"])
    lines.extend(["", f"복수 실행의 후보 소속을 확정할 수 없는 원판단 {ambiguous}건"])
    lines.extend([
        "", "실행별 후보 티커와 확인·정산 개수는 JSON의 `cohort_diagnostics`에 기록한다.",
        "", "## 전체 지표", "",
        "| 거래일 | 등급 | 후보 대비 평균 | 중앙값 | 표본 | 상태 |",
        "|---:|---|---:|---:|---:|---|",
    ])
    for horizon, stats in data["summary"].items():
        for rating, fields in stats["by_rating"].items():
            cell = fields["candidate_excess"]
            lines.append(f"| {horizon} | {rating} | {_display(cell['mean'])} | {_display(cell['median'])} | "
                         f"{cell['n']} | {cell['status']} |")
    lines.extend(["", "| 거래일 | 선택군 − 나머지 | 평균 순위 IC | 상위 − 하위 20% |",
                  "|---:|---:|---:|---:|"])
    for horizon, stats in data["summary"].items():
        cells = (stats["selected_minus_rest"]["candidate_excess"], stats["spearman_ic"], stats["top_minus_bottom"])
        display = [f"{_display(cell['mean'], '.3f' if index == 1 else '.2%')} ({cell['n']}, {cell['status']})"
                   for index, cell in enumerate(cells)]
        lines.append(f"| {horizon} | {' | '.join(display)} |")
    churn = data["churn"]
    lines.extend(["", f"동일 종목의 다음 원판단에서 선택군 여부 전환 "
                  f"{_display(churn['mean'])} ({churn['flips']}/{churn['n']}, {churn['status']})",
                  "", "## 월별·국면별 BUY + OVERWEIGHT", "",
                  "| 구분 | 값 | 거래일 | 후보 대비 비용 차감 평균 | 표본 | 상태 |",
                  "|---|---|---:|---:|---:|---|"])
    for heading, key in (("월", "by_month"), ("국면", "by_market_regime")):
        for label, group in data[key].items():
            label = label.replace("|", "\\|").replace("\n", " ").replace("\r", " ")
            for horizon, stats in group.items():
                cell = stats["selected"][GATE_METRIC]
                lines.append(f"| {heading} | {label} | {horizon} | {_display(cell['mean'])} | "
                             f"{cell['n']} | {cell['status']} |")
    lines.extend([
        "", "## 해석 한계", "",
        "- 각 종목은 원판단 이후 첫 정규장 시가로 진입하고 그 세션을 1거래일로 센다.",
        "- 같은 실행의 원분석 후보 전체가 확인될 때 동일 가중 평균을 계산한다. 종목별 진입 세션이 다를 수 있다.",
        "  후보 증거 또는 해당 기간 가격이 결측이면 후보 비교와 게이트 표본에서 제외한다.",
        "- 비용 차감 지표의 비교 대상은 세전·비용 차감 전 수익률이다. 조건부 행동과 손절·목표·슬롯은 체결에 반영하지 않는다.",
        "- 점수가 기록된 원분석만 순위 통계에 들어간다. 배치에서 추정한 국면은 모델 판단 분포의 영향을 받는다.",
        "- 20거래일 블록 구간은 날짜 의존성을 근사한다. 표본이 30개 미만이면 INSUFFICIENT이며",
        "  독립된 날짜 범위가 좁거나 유효한 재표집이 적으면 LIMITED_DATES로 표시한다.",
        "- 조정 일봉의 사후 수정, 원장 선별 및 가격 결측은 결과를 바꿀 수 있다. PASS는 실제 수익성을 보장하지 않는다.",
    ])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--market", required=True, choices=MARKETS)
    parser.add_argument("--start", required=True, help="First local judgment date (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="Last local judgment date (YYYY-MM-DD)")
    parser.add_argument("--as-of", required=True, help="Timezone-aware ISO settlement cutoff")
    parser.add_argument("--output-dir", required=True, type=Path, help="New directory outside the archive")
    parser.add_argument("--price-snapshot", type=Path, help="Replay a prior price-inputs.json without fetching prices")
    args = parser.parse_args(argv)
    try:
        run_signal_alpha_audit(args.archive, args.market, args.start, args.end, args.as_of,
                               args.output_dir, price_snapshot=args.price_snapshot)
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
    print(args.output_dir / "signal_alpha.json")


if __name__ == "__main__":
    main()
