"""Entry-policy comparison on the *same LLM report candidates*.

Each lane is the real shadow autotrader with one policy switch, the entry policy:

* ``llm_gate`` - today's behaviour: buy only bullish, actionable LLM calls that pass the PRISM gate.
* ``rules_only`` - same LLM-produced candidate list, a plain trend rule decides the entry. It is
  NOT an LLM-free control: the candidate universe, the stop/target levels, the risk-action exits
  for held names and the conditional entry ceilings still come from the LLM report.
* ``rules_llm_veto`` - the trend rule decides, but an explicit LLM objection (bearish stance,
  exit/reduce risk action) blocks the entry.

A pure rules control (population, stop, target, sizing and exit independent of every LLM field) is
a separate experiment that this module does not run; do not read ``rules_only`` as one.

The index ETF (KODEX 200 / SPY) is the fourth line. The report answers two questions:
which lanes beat the ETF net of costs, and whether the LLM lanes beat the rules-only lane.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping

from tradingagents.atomic_io import atomic_write_json

from .autotrader_replay import BarsLoader, replay_autotrader
from .prism_autotrader import ENTRY_MODES, AutotraderPolicy
from .satellite_promotion import PromotionCriteria, evaluate_satellite_promotion, lane_record_from_replay

COMPARISON_SCHEMA = "tradingagents.lane-comparison/v1"
ENTRY_POLICY_DEFINITION = "SAME_LLM_REPORT_CANDIDATES_ENTRY_POLICY_COMPARISON"
LANE_LABELS = {
    "llm_gate": "LLM 게이트(현재 방식)",
    "rules_only": "규칙만",
    "rules_llm_veto": "규칙 + LLM 거부권",
}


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
) -> dict[str, Any]:
    market = market.upper()
    base = policy or AutotraderPolicy()
    criteria = criteria or PromotionCriteria()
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
        if lane not in ENTRY_MODES:
            raise ValueError(f"Unknown lane: {lane}")
        summary = replay_autotrader(archive_dir, market, start, end, bars_loader=cached_loader,
                                    policy=replace(base, entry_mode=lane), sessions=sessions,
                                    benchmark_loader=cached_benchmark if benchmark_loader else None,
                                    policy_source=policy_source)
        gate = evaluate_satellite_promotion(lane_record_from_replay(summary, name=lane), criteria)
        results[lane] = {"summary": summary, "promotion": gate}

    first = next(iter(results.values()))["summary"]
    rules = results.get("rules_only", {}).get("summary")

    def versus_rules(lane: str) -> float | None:
        if rules is None or lane not in results:
            return None
        return round(results[lane]["summary"]["total_return_pct"] - rules["total_return_pct"], 3)

    return {
        "schema": COMPARISON_SCHEMA,
        "market": market,
        "period": first["period"],
        "source_runs": first["source_runs"],
        "benchmark": first["benchmark"],
        "definition": ENTRY_POLICY_DEFINITION,
        "experiment_manifest": first.get("experiment_manifest"),
        "lanes": {lane: {
            "label": LANE_LABELS[lane],
            "policy_sha256": (r["summary"].get("experiment_manifest") or {}).get("policy_sha256"),
            "total_return_pct": r["summary"]["total_return_pct"],
            "max_drawdown_pct": r["summary"]["max_drawdown_pct"],
            "closed_trades": r["summary"]["closed_trades"],
            "win_rate_pct": r["summary"]["win_rate_pct"],
            "average_return_pct": r["summary"]["average_return_pct"],
            "costs_paid": r["summary"]["costs_paid"],
            "sessions_with_exposure": r["summary"]["sessions_with_exposure"],
            "profit_capture": r["summary"].get("profit_capture"),
            "excess_vs_index_pct": r["promotion"]["measured"]["excess_return_pct"],
            "excess_vs_rules_only_pct": versus_rules(lane) if lane != "rules_only" else None,
            "promotion": r["promotion"],
            "trades": r["summary"]["trades"],
        } for lane, r in results.items()},
        "assumptions": first["assumptions"] + [
            "세 레인은 같은 LLM 보고서 후보·같은 비용을 씁니다. 비교 대상은 진입 정책이며, 손절·목표·보유 청산의 일부는 모든 레인에서 LLM 보고서 값을 씁니다.",
            "'규칙만' 레인은 LLM이 전혀 없는 대조군이 아닙니다. 순수 규칙 대조군은 별도 실험이 필요합니다.",
            "관측 거래일·청산 건수는 독립 표본 수가 아니며, 신뢰구간 없이 우열을 단정하지 않습니다.",
            "규칙 레인의 추세 판단은 매매일 전날까지의 일봉만 사용합니다.",
            "재현 결과는 참고용입니다. 실계좌 전환 관문은 전진(shadow) 기록으로만 통과할 수 있습니다.",
        ],
    }


def write_comparison_report(comparison: Mapping[str, Any], out_dir: Path) -> dict[str, Path]:
    out_dir = Path(out_dir)
    period = comparison["period"]
    stem = f"lane-comparison-{comparison['market'].lower()}-{period['start']}-{period['end']}"
    json_path = out_dir / f"{stem}.json"
    atomic_write_json(json_path, dict(comparison))
    bench = comparison["benchmark"]
    missing_endpoint = (bench.get("coverage") or {}).get("missing_endpoint")
    bench_text = (("비교 불가: 요청 구간 " + {"start": "시작", "end": "종료"}.get(missing_endpoint, "양끝") + "일 가격이 없음")
                  if bench["total_return_pct"] is None and missing_endpoint
                  else "가격 없음" if bench["total_return_pct"] is None
                  else f"{bench['total_return_pct']:+.2f}% (최대 낙폭 {bench['max_drawdown_pct']:.2f}%)")

    def pct(value: Any) -> str:
        return "-" if value is None else f"{float(value):+.2f}%"

    rows = []
    for lane in comparison["lanes"].values():
        rows.append(
            f"| {lane['label']} | {pct(lane['total_return_pct'])} | {lane['max_drawdown_pct']:.2f}% | "
            f"{pct(lane['excess_vs_index_pct'])} | {pct(lane['excess_vs_rules_only_pct'])} | {lane['closed_trades']} | "
            f"{'-' if lane['win_rate_pct'] is None else format(lane['win_rate_pct'], '.1f') + '%'} | "
            f"{'통과' if lane['promotion']['eligible'] else '미통과'} |"
        )
    llm_rows = [lane for key, lane in comparison["lanes"].items() if key != "rules_only" and lane["excess_vs_rules_only_pct"] is not None]
    verdict = ("규칙만 레인이 없어 LLM의 기여를 판단할 수 없습니다." if not llm_rows else
               "LLM 레인이 규칙만 레인보다 " + ", ".join(
                   f"{lane['label']} {pct(lane['excess_vs_rules_only_pct'])}" for lane in llm_rows) + " 앞섰습니다(음수면 뒤짐).")
    lines = [
        f"# 진입 방식별 비교 ({comparison['market']}, {period['start']} ~ {period['end']})",
        "",
        f"- 사용한 보고서 {comparison['source_runs']}건, 거래일 {period['sessions']}일",
        f"- 지수 ETF {bench['ticker']} 보유: {bench_text}",
        f"- {verdict}",
        "",
        "| 진입 방식 | 수익률 | 최대 낙폭 | 지수 대비 | 규칙만 대비 | 청산 | 승률 | 실계좌 관문 |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
        *rows,
        "",
        "## 실계좌 관문 미통과 사유",
        *[f"- {lane['label']}: " + ("; ".join(b["message"] for b in lane["promotion"]["blockers"]) or "없음")
          for lane in comparison["lanes"].values()],
        "",
        "## 가정",
        *[f"- {item}" for item in comparison["assumptions"]],
    ]
    md_path = out_dir / f"{stem}.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": md_path}


def main(argv: list[str] | None = None) -> int:
    import argparse

    from .autotrader_replay import _real_kis_client, kis_bars_loader, load_replay_policy
    from .satellite_promotion import load_promotion_criteria

    parser = argparse.ArgumentParser(description="Compare LLM-gate, rules-only and rules+LLM-veto entry lanes on archived reports.")
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--market", choices=("KR", "US", "kr", "us"), required=True)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    parser.add_argument("--state-dir", type=Path, help="Use this lane's enabled.json policy values")
    parser.add_argument("--criteria", type=Path, help="JSON file with promotion criteria (satellite_steps_pct, ...)")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    policy, source = load_replay_policy(args.state_dir) if args.state_dir else (None, None)
    client = _real_kis_client()
    comparison = compare_lanes(args.archive_dir, args.market, args.start, args.end, bars_loader=kis_bars_loader(client),
                               benchmark_loader=kis_bars_loader(client, adjusted=True), policy_source=source,
                               policy=policy, criteria=load_promotion_criteria(args.criteria))
    paths = write_comparison_report(comparison, args.out_dir)
    print(json.dumps({"market": comparison["market"], "period": comparison["period"], "benchmark": comparison["benchmark"],
                      "lanes": {k: {f: v[f] for f in ("total_return_pct", "max_drawdown_pct", "closed_trades")}
                                for k, v in comparison["lanes"].items()},
                      "report": str(paths["markdown"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
