"""Replay entry policies and optionally compare them with a fixed-universe control.

Each lane is the real shadow autotrader with one policy switch, the entry policy:

* ``llm_gate`` - today's behaviour: buy only bullish, actionable LLM calls that pass the PRISM gate.
* ``rules_only`` - a trend rule decides entry on the LLM-produced candidate list. Report fields
  still inform conditional entries and risk-action exits for held names.
* ``rules_llm_veto`` - the trend rule decides, but an explicit LLM objection (bearish stance,
  exit/reduce risk action) blocks the entry.
* ``pure_rules`` - optional fixed-universe control. Prior OHLC alone determines its signals.
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timezone
from itertools import combinations
import json
import math
from pathlib import Path
import random
from statistics import fmean, quantiles
from typing import Any, Mapping

from tradingagents.atomic_io import atomic_write_json

from .autotrader_replay import MFE_NOTE, PURE_RULES, BarsLoader, replay_autotrader
from .prism_autotrader import ENTRY_MODES, AutotraderPolicy
from .satellite_promotion import PromotionCriteria, evaluate_satellite_promotion, lane_record_from_replay

COMPARISON_SCHEMA = "tradingagents.lane-comparison/v1"
ENTRY_POLICY_DEFINITION = "SAME_LLM_REPORT_CANDIDATES_ENTRY_POLICY_COMPARISON"
CONTROL_DEFINITION = "FIXED_UNIVERSE_PURE_RULES_CONTROL_COMPARISON"
BOOTSTRAP_SETTINGS = {"method": "moving_block_percentile", "block_sessions": 20, "minimum_paired_sessions": 40,
                      "confidence_pct": 95, "resamples": 5000, "seed": 20261203}
LANE_LABELS = {
    "llm_gate": "LLM 게이트(현재 방식)",
    "rules_only": "규칙만",
    "rules_llm_veto": "규칙 + LLM 거부권",
    PURE_RULES: "순수 규칙(고정 유니버스)",
}


def _daily_returns(summary: Mapping[str, Any]) -> dict[str, float | None]:
    previous = summary["initial_capital"]
    returns = {}
    for row in summary["equity_curve"]:
        day, equity = row["date"], row["equity"]
        if day in returns:
            raise ValueError(f"Duplicate equity session: {day}")
        returns[day] = ((equity / previous - 1) * 100
                        if previous > 0 and math.isfinite(previous) and math.isfinite(equity) else None)
        previous = equity
    return returns


def _paired_interval(left: Mapping[str, float | None], right: Mapping[str, float | None]) -> dict[str, Any]:
    """Resample contiguous blocks of session-matched percentage-point differences."""
    paired_days = sorted(left.keys() & right.keys())
    differences = [left[day] - right[day] for day in paired_days
                   if left[day] is not None and right[day] is not None]
    count = len(differences)
    result = {"paired_sessions": count, "mean_daily_difference_pct": round(fmean(differences), 8) if count else None,
              "ci95_pct": None}
    if count != len(left) or count != len(right):
        return result | {"status": "incomplete_pairs"}
    if count < BOOTSTRAP_SETTINGS["minimum_paired_sessions"]:
        return result | {"status": "insufficient_sessions"}

    length = BOOTSTRAP_SETTINGS["block_sessions"]
    blocks, remainder = divmod(count, length)
    starts = range(count - length + 1)
    block_sums = [sum(differences[i:i + length]) for i in starts]
    tails = [sum(differences[i:i + remainder]) for i in starts] if remainder else []
    rng = random.Random(BOOTSTRAP_SETTINGS["seed"])
    means = [(sum(rng.choices(block_sums, k=blocks)) + (rng.choice(tails) if tails else 0.0)) / count
             for _ in range(BOOTSTRAP_SETTINGS["resamples"])]
    lower, *_, upper = quantiles(means, n=40, method="inclusive")  # 2.5th and 97.5th percentiles
    return result | {"status": "ok", "ci95_pct": [round(lower, 8), round(upper, 8)]}


def compare_lanes(
    archive_dir: Path,
    market: str,
    start: date,
    end: date,
    *,
    bars_loader: BarsLoader,
    policy: AutotraderPolicy | None = None,
    lanes: tuple[str, ...] = ENTRY_MODES,
    criteria: PromotionCriteria | None = None,
    sessions: list[tuple[date, datetime, datetime]] | None = None,
    benchmark_loader: BarsLoader | None = None,
    policy_source: str | None = None,
    universe_path: Path | None = None,
) -> dict[str, Any]:
    market = market.upper()
    base = policy or AutotraderPolicy()
    criteria = criteria or PromotionCriteria()
    if not lanes or len(set(lanes)) != len(lanes) or any(lane not in LANE_LABELS for lane in lanes):
        raise ValueError("Select distinct replay lanes from: " + ", ".join(LANE_LABELS))
    with_control = PURE_RULES in lanes
    if universe_path is not None and not with_control:
        raise ValueError("universe_path requires the pure_rules lane")
    cache: dict[tuple[str, date, date], Mapping[date, Any]] = {}
    bench_cache: dict[tuple[str, date, date], Mapping[date, Any]] = {}

    def cached_loader(m: str, ticker: str, s: date, e: date) -> Mapping[date, Any]:
        key = (ticker, s, e)
        if key not in cache:
            cache[key] = bars_loader(m, ticker, s, e) or {}
        return cache[key]

    def cached_benchmark(m: str, ticker: str, s: date, e: date) -> Mapping[date, Any]:
        key = (ticker, s, e)
        if key not in bench_cache:
            bench_cache[key] = (benchmark_loader or bars_loader)(m, ticker, s, e) or {}
        return bench_cache[key]

    results: dict[str, Any] = {}
    for lane in lanes:
        summary = replay_autotrader(archive_dir, market, start, end, bars_loader=cached_loader,
                                    policy=base, entry_mode=lane, sessions=sessions,
                                    benchmark_loader=cached_benchmark if benchmark_loader else None,
                                    policy_source=policy_source, reports_at_open=with_control,
                                    universe_path=universe_path if lane == PURE_RULES else None)
        gate = evaluate_satellite_promotion(lane_record_from_replay(summary, name=lane), criteria)
        results[lane] = {"summary": summary, "promotion": gate}

    first = next(iter(results.values()))["summary"]
    rules = results.get("rules_only", {}).get("summary")
    daily_returns = {lane: _daily_returns(result["summary"]) for lane, result in results.items()}

    def versus_rules(lane: str) -> float | None:
        if rules is None or lane not in results:
            return None
        return round(results[lane]["summary"]["total_return_pct"] - rules["total_return_pct"], 3)

    return {
        "schema": COMPARISON_SCHEMA,
        "market": market,
        "period": first["period"],
        "source_runs": max(r["summary"]["source_runs"] for r in results.values()),
        "benchmark": first["benchmark"],
        "definition": CONTROL_DEFINITION if with_control else ENTRY_POLICY_DEFINITION,
        "experiment_manifest": first.get("experiment_manifest"),
        "comparison_parameters": {"lanes": list(lanes), "bootstrap": dict(BOOTSTRAP_SETTINGS),
                                  "promotion_criteria": asdict(criteria)},
        "paired_daily_return_differences": [
            {"lane": lane, "reference_lane": reference, **_paired_interval(daily_returns[lane], daily_returns[reference])}
            for lane, reference in combinations(lanes, 2)
        ],
        "mfe_measurement": first["mfe_measurement"],
        "lanes": {lane: {
            "label": LANE_LABELS[lane],
            "policy_sha256": (r["summary"].get("experiment_manifest") or {}).get("policy_sha256"),
            "experiment_manifest": r["summary"]["experiment_manifest"],
            "total_return_pct": r["summary"]["total_return_pct"],
            "max_drawdown_pct": r["summary"]["max_drawdown_pct"],
            "closed_trades": r["summary"]["closed_trades"],
            "win_rate_pct": r["summary"]["win_rate_pct"],
            "average_return_pct": r["summary"]["average_return_pct"],
            "costs_paid": r["summary"]["costs_paid"],
            "sessions_with_exposure": r["summary"]["sessions_with_exposure"],
            "average_exposure_pct": r["summary"]["average_exposure_pct"],
            "exposure_adjusted_return_pct": r["summary"]["exposure_adjusted_return_pct"],
            "daily_returns_pct": daily_returns[lane],
            "profit_capture": r["summary"].get("profit_capture"),
            "excess_vs_index_pct": r["promotion"]["measured"]["excess_return_pct"],
            "excess_vs_rules_only_pct": versus_rules(lane) if lane != "rules_only" else None,
            "promotion": r["promotion"],
            "trades": r["summary"]["trades"],
        } for lane, r in results.items()},
        "assumptions": first["assumptions"] + ([
            "순수 규칙은 고정 유니버스의 직전 정규장까지의 일봉을 쓰며, 보고서 레인은 각 시가 직전까지 완료된 보고서를 씁니다.",
            "후보 모집단과 ATR 청산·수량 규칙이 함께 달라지므로 레인 차이에는 이 효과가 섞입니다. 고정 목록과 가격 가용성에는 생존 편향이 있을 수 있습니다.",
        ] if with_control else [
            "세 레인은 같은 LLM 보고서 후보·같은 비용으로 진입 정책을 비교합니다. 조건부 진입과 보유 청산에 일부 보고서 필드를 사용합니다.",
        ]) + [
            "일별 종가 순자산 수익률의 차이를 짝지어 20거래일 블록으로 재표집합니다. 40거래일 미만이면 구간을 표시하지 않습니다.",
            "평균 투자 비중은 정규장 종가 평가액 기준입니다. 노출 보정 수익률은 기간 수익률을 평균 투자 비중으로 나눈 값입니다.",
            "규칙 레인의 추세 판단은 매매일 전날까지의 일봉만 사용합니다.",
            MFE_NOTE,
            "재현 결과는 참고용입니다. 실계좌 전환 관문은 전진(shadow) 기록으로만 통과할 수 있습니다.",
        ],
    }


def write_comparison_report(comparison: Mapping[str, Any], out_dir: Path) -> dict[str, Path]:
    out_dir = Path(out_dir)
    period = comparison["period"]
    suffix = "-pure-rules" if PURE_RULES in comparison["lanes"] else ""
    stem = f"lane-comparison-{comparison['market'].lower()}-{period['start']}-{period['end']}{suffix}"
    json_path = out_dir / f"{stem}.json"
    atomic_write_json(json_path, dict(comparison))
    bench = comparison["benchmark"]
    missing_endpoint = (bench.get("coverage") or {}).get("missing_endpoint")
    bench_text = (("비교 불가: 요청 구간 " + {"start": "시작", "end": "종료"}.get(missing_endpoint, "양끝") + "일 가격이 없음")
                  if bench["total_return_pct"] is None and missing_endpoint
                  else "가격 없음" if bench["total_return_pct"] is None
                  else f"{bench['total_return_pct']:+.2f}% (최대 낙폭 "
                       f"{'미확인(경로 불완전)' if bench['max_drawdown_pct'] is None else format(bench['max_drawdown_pct'], '.2f') + '%'})")

    def pct(value: Any) -> str:
        return "-" if value is None else f"{float(value):+.2f}%"

    rows = []
    for lane in comparison["lanes"].values():
        rows.append(
            f"| {lane['label']} | {pct(lane['total_return_pct'])} | {lane['max_drawdown_pct']:.2f}% | "
            f"{pct(lane['excess_vs_index_pct'])} | {pct(lane['excess_vs_rules_only_pct'])} | {lane['closed_trades']} | "
            f"{'-' if lane['win_rate_pct'] is None else format(lane['win_rate_pct'], '.1f') + '%'} | "
            f"{pct(lane.get('average_exposure_pct'))} | {pct(lane.get('exposure_adjusted_return_pct'))} | "
            f"{'통과' if lane['promotion']['eligible'] else '미통과'} |"
        )

    def pp(value: float | None) -> str:
        return "-" if value is None else f"{value:+.4f}%p"

    pair_rows = []
    for pair in comparison.get("paired_daily_return_differences", []):
        interval = pair["ci95_pct"]
        if interval is None:
            ci_text = "짝지은 관측 부족" if pair["status"] == "insufficient_sessions" else "일별 자료 누락"
        else:
            ci_text = f"{pp(interval[0])} ~ {pp(interval[1])}"
        pair_rows.append(
            f"| {LANE_LABELS[pair['lane']]} | {LANE_LABELS[pair['reference_lane']]} | {pair['paired_sessions']} | "
            f"{pp(pair['mean_daily_difference_pct'])} | {ci_text} |"
        )
    definition_text = ("고정 유니버스 순수 규칙과 보관 보고서 레인의 성과를 비교합니다." if suffix else
                       "같은 보고서 후보에서 진입 정책의 성과를 비교합니다.")
    lines = [
        f"# 진입 방식별 비교 ({comparison['market']}, {period['start']} ~ {period['end']})",
        "",
        f"- 사용한 보고서 {comparison['source_runs']}건, 거래일 {period['sessions']}일",
        f"- 지수 ETF {bench['ticker']} 보유: {bench_text}",
        f"- {definition_text}",
        "",
        "| 진입 방식 | 수익률 | 최대 낙폭 | 지수 대비 | 규칙만 대비 | 청산 | 승률 | 평균 투자 비중 | 노출 보정 수익률 | 실계좌 관문 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        *rows,
        "",
    ]
    if pair_rows:
        lines.extend([
            "## 일별 수익률 차이",
            "",
            "| 레인 | 비교 기준 | 짝지은 거래일 | 일별 평균 차이 | 20거래일 블록 95% 구간 |",
            "|---|---|---:|---:|---:|",
            *pair_rows,
            "",
        ])
    lines.extend([
        "## 실계좌 관문 미통과 사유",
        *[f"- {lane['label']}: " + ("; ".join(b["message"] for b in lane["promotion"]["blockers"]) or "없음")
          for lane in comparison["lanes"].values()],
        "",
        "## 가정",
        *[f"- {item}" for item in comparison["assumptions"]],
    ])
    md_path = out_dir / f"{stem}.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": md_path}


def main(argv: list[str] | None = None) -> int:
    import argparse

    from .autotrader_replay import _cli_bars, load_replay_policy
    from .satellite_promotion import load_promotion_criteria

    parser = argparse.ArgumentParser(description="Compare archived-report entry lanes and an optional price-only control.")
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--market", choices=("KR", "US", "kr", "us"), required=True)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--state-dir", type=Path, help="Use this lane's enabled.json policy values")
    parser.add_argument("--criteria", type=Path, help="JSON file with promotion criteria (satellite_steps_pct, ...)")
    parser.add_argument("--include-pure-rules", action="store_true", help="Add the fixed-universe price-only control")
    parser.add_argument("--universe", type=Path, help="Override the pure_rules universe with a JSON ticker list")
    parser.add_argument("--daily-bars", type=Path, help="Replay a local unadjusted daily price panel")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.universe is not None and not args.include_pure_rules:
        parser.error("--universe requires --include-pure-rules")
    policy, source = load_replay_policy(args.state_dir) if args.state_dir else (None, None)
    lanes = (*ENTRY_MODES, PURE_RULES) if args.include_pure_rules else ENTRY_MODES
    try:
        bars, benchmark = _cli_bars(args.archive_dir, args.market, args.daily_bars, args.include_pure_rules)
        comparison = compare_lanes(args.archive_dir, args.market, args.start, args.end, bars_loader=bars,
                                   benchmark_loader=benchmark, policy_source=source, lanes=lanes, universe_path=args.universe,
                                   policy=policy, criteria=load_promotion_criteria(args.criteria))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    paths = write_comparison_report(comparison, args.out_dir)
    print(json.dumps({"market": comparison["market"], "period": comparison["period"], "benchmark": comparison["benchmark"],
                      "lanes": {k: {f: v[f] for f in ("total_return_pct", "max_drawdown_pct", "closed_trades")}
                                for k, v in comparison["lanes"].items()},
                      "report": str(paths["markdown"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
