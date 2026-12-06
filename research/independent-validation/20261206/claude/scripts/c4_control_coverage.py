"""Independent decomposition of the C4 pure_rules control (NO_CONTROL_ENTRIES) in the C5 evaluation fold, plus
ETF price completeness. The rule is re-implemented from the documented order (no import) and, separately,
compared with fork/main trend_entry_signal/pure_rules_trade_plan as a same-implementation regression column.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
import json
import sys

from _common import C5, DAILY_KR, D, load_json, sha256_file, write_csv, write_json

UNIVERSE = ("000660", "005380", "005930", "035420", "055550")


def main() -> int:
    c5 = load_json(C5)
    ev = c5["evaluation"]
    pol = c5["parameters"]["policy"]
    lane = next(l for l in ev["lanes"] if l["key"] == ev["selected"])
    days = [date.fromisoformat(p["date"]) for p in lane["equity_curve"]]
    daily = load_json(DAILY_KR)
    bars = defaultdict(dict)
    for r in daily["rows"]:
        bars[r["ticker"]][date.fromisoformat(r["date"])] = {k: D(r[k]) for k in ("open", "high", "low", "close")}
    calendar = sorted(bars["069500"])
    first = days[0]
    warmup_start = first - timedelta(days=220 + 10)
    allowed = {d for d in calendar if warmup_start <= d < first} | set(days)

    from tradingagents.execution.rules_signal import pure_rules_trade_plan, trend_entry_signal
    from tradingagents.execution.autotrader_replay import Bar

    rows = []
    summary = defaultdict(int)
    for i, day in enumerate(days):
        prev_day = max(d for d in calendar if d < day)
        for t in UNIVERSE:
            tb = bars.get(t, {})
            hist = {d: b for d, b in tb.items() if d in allowed and day - timedelta(days=220) <= d <= prev_day}
            stage, reasons, plan = None, [], None
            if t not in bars:
                stage = "UNIVERSE_NO_PRICES"
            elif not any(warmup_start <= d < first for d in tb):
                stage = "NO_PRIOR_HISTORY_BEFORE_START"
            elif prev_day not in hist:
                stage = "PREVIOUS_SESSION_PRICE_MISSING"
            else:
                closes = [hist[d]["close"] for d in sorted(hist) if hist[d]["close"] > 0]
                if len(closes) < 61:
                    stage = f"WARMUP_INSUFFICIENT:{len(closes)}<61"
                else:
                    last = closes[-1]
                    ma20 = sum(closes[-20:]) / 20
                    ma60 = sum(closes[-60:]) / 60
                    ret60 = (last / closes[-61] - 1) * 100
                    ext = (last / ma20 - 1) * 100
                    if not last > ma20 > ma60:
                        reasons.append("close>MA20>MA60 false")
                    if ret60 <= 0:
                        reasons.append("ret60<=0")
                    if ext > 15:
                        reasons.append("extension>15%")
                    stage = "TREND_FILTER_FAIL" if reasons else "SIGNAL_ELIGIBLE"
                    if not reasons:
                        recent = [hist[d] for d in sorted(hist)][-15:]
                        atr = sum(max(b["high"] - b["low"], abs(b["high"] - a["close"]), abs(b["low"] - a["close"]))
                                  for a, b in zip(recent, recent[1:])) / 14
                        stop_pct_sig = Decimal(6)
                        if ma20 < last:
                            stop_pct_sig = max(Decimal(3), min(Decimal(7), (last - ma20 * Decimal("0.99")) / last * 100))
                        stop_pct = min(Decimal(7), max(D(pol["min_stop_distance_pct"]), stop_pct_sig, 200 * atr / last))
                        plan = {"reference": last, "stop": last * (1 - stop_pct / 100),
                                "target": last * (1 + stop_pct * 2 / 100), "slot_fraction": min(Decimal(1), 2 / stop_pct)}
                        bar = tb.get(day)
                        if bar is None:
                            stage = "ENTRY_DAY_PRICE_MISSING"
                        else:
                            o = bar["open"]
                            band = last * (1 + D(pol["buy_max_premium_pct"]) / 100)
                            budget = min(D(pol["kr_initial_capital"]) * Decimal("0.98"), D(pol["kr_initial_capital"]) / D(pol["max_slots"]) * plan["slot_fraction"])
                            unit = o * (1 + D(pol["slippage_bps"]) / 10000) * (1 + D(pol["fee_bps"]) / 10000)
                            if o <= plan["stop"]:
                                stage = "OPEN_BELOW_STOP"
                            elif o > band:
                                stage = "OPEN_GAP_ABOVE_BAND"
                            elif int(budget / unit) <= 0:
                                stage = "WHOLE_SHARE_BUDGET_ZERO"
                            else:
                                stage = "WOULD_REACH_EXECUTION_CHECKS"
            # same-implementation regression column
            sig = trend_entry_signal({d: Bar(*(float(b[k]) for k in ("open", "high", "low", "close"))) for d, b in hist.items()}, day) if hist else None
            plan_impl = pure_rules_trade_plan({d: Bar(*(float(b[k]) for k in ("open", "high", "low", "close"))) for d, b in hist.items()},
                                              day, min_stop_pct=float(pol["min_stop_distance_pct"])) if hist else None
            summary[stage.split(":")[0]] += 1
            rows.append({
                "dataset": "historical_research_C5_eval", "lane": "C4 pure_rules (control)", "session": day.isoformat(),
                "previous_session": prev_day.isoformat(), "ticker": t, "in_universe": True,
                "history_closes_in_window": len(hist), "first_blocking_stage": stage,
                "all_trend_reasons": "|".join(reasons),
                "plan": json.dumps({k: str(v) for k, v in plan.items()}) if plan else None,
                "impl_trend_entry_signal_eligible": sig.eligible if sig else None,
                "impl_reasons": "|".join(sig.reasons) if sig else None,
                "impl_plan_is_none": plan_impl is None,
                "independent_vs_impl": ("MATCH" if sig is not None and (sig.eligible == (stage != "TREND_FILTER_FAIL" and not stage.startswith(("WARMUP", "PREVIOUS", "NO_", "UNIVERSE")))) else "MISMATCH"),
            })
    # ETF completeness
    etf = bars["069500"]
    etf_rows = [{"dataset": "historical_research_C5_eval", "lane": "ETF 069500", "session": d.isoformat(),
                 "ticker": "069500", "first_blocking_stage": "PRICED" if d in etf else "PRICE_MISSING",
                 "all_trend_reasons": None, "plan": None, "history_closes_in_window": None, "previous_session": None,
                 "in_universe": None, "impl_trend_entry_signal_eligible": None, "impl_reasons": None, "impl_plan_is_none": None,
                 "independent_vs_impl": None} for d in days]
    write_csv("control_coverage.csv", rows + etf_rows)
    verdict = ("NORMAL_WATCH_ON_COMPLETE_DATA" if summary.get("TREND_FILTER_FAIL", 0) == len(rows) else "NOT_PURE_WATCH")
    result = {"universe": UNIVERSE, "sessions": len(days), "stage_counts": dict(summary),
              "independent_vs_impl_mismatches": sum(r["independent_vs_impl"] == "MISMATCH" for r in rows),
              "orig_pure_rules": {k: ev["pure_rules"][k] for k in ("status", "entries", "pending_entry_outcomes", "net_return_pct")},
              "c4_interpretation": verdict,
              "etf_priced_sessions": sum(d in etf for d in days), "etf_requested_sessions": len(days),
              "etf_distribution_input": "NOT_AVAILABLE (no distribution/dividend file in C5 inputs)",
              "inputs": {"daily_bars_sha256": sha256_file(DAILY_KR), "c5_sha256": sha256_file(C5)}}
    write_json("c4_control_summary.json", result)
    print(json.dumps(result, indent=1, default=str))
    by_reason = defaultdict(int)
    for r in rows:
        by_reason[r["all_trend_reasons"]] += 1
    print(dict(by_reason))
    return 0


if __name__ == "__main__":
    sys.exit(main())
