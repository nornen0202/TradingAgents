"""Compare documented C1/C3/C5 values with the preserved original JSON (read-only, offline).

usage: python real_data_reproduction.py <research_root> <output_json>
Every row: expected (from the 2026-12-06 instructions), actual (from the original bytes), status, source_hash.
"""
import hashlib, json, math, sys
from collections import Counter
from pathlib import Path

research, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(name, expected, actual, source, digest, tol=0.0):
    if isinstance(expected, float) and isinstance(actual, (int, float)):
        ok = math.isclose(expected, actual, rel_tol=tol or 1e-12, abs_tol=tol or 1e-12)
    else:
        ok = expected == actual
    rows.append({"item": name, "expected": expected, "actual": actual, "difference": None if ok else "MISMATCH",
                 "status": "MATCH" if ok else "MISMATCH", "source": source, "source_sha256": digest})


for market, exp in {
    "KR": dict(records=993, HOLD=733, UNDERWEIGHT=257, NO_TRADE=3, BUYOW=0, starter=323, hold_wait_none=410,
               uw_wait_none=257, nt_wait_none=3, scored=0, cohorts=71),
    "US": dict(records=1104, HOLD=965, UNDERWEIGHT=137, NO_TRADE=2, BUYOW=0, starter=458, hold_wait_none=507,
               uw_wait_none=137, nt_wait_none=2, scored=0, cohorts=47),
}.items():
    path = research / "signal-alpha-offline-20261203" / market / "signal_alpha.json"
    digest = sha(path)
    d = json.loads(path.read_text(encoding="utf-8"))
    recs = d["records"]
    rating = Counter(r["rating"] for r in recs)
    combo = Counter((r["rating"], r["entry_action"], r["conditional_entry_action"]) for r in recs)
    src = f"C1_{market}"
    check(f"{src}/code_revision", "74a0117f14be6f3d8c4631d6c727bd9d74cd1509", d["code_revision"]["head"], str(path), digest)
    check(f"{src}/records", exp["records"], len(recs), str(path), digest)
    for g in ("HOLD", "UNDERWEIGHT", "NO_TRADE"):
        check(f"{src}/rating_{g}", exp[g], rating.get(g, 0), str(path), digest)
    check(f"{src}/rating_BUY_OVERWEIGHT", 0, rating.get("BUY", 0) + rating.get("OVERWEIGHT", 0), str(path), digest)
    check(f"{src}/HOLD_WAIT_STARTER", exp["starter"], combo[("HOLD", "WAIT", "STARTER")], str(path), digest)
    check(f"{src}/HOLD_WAIT_NONE", exp["hold_wait_none"], combo[("HOLD", "WAIT", "NONE")], str(path), digest)
    check(f"{src}/UNDERWEIGHT_WAIT_NONE", exp["uw_wait_none"], combo[("UNDERWEIGHT", "WAIT", "NONE")], str(path), digest)
    check(f"{src}/NO_TRADE_WAIT_NONE", exp["nt_wait_none"], combo[("NO_TRADE", "WAIT", "NONE")], str(path), digest)
    check(f"{src}/entry_action_all_WAIT", True, all(r["entry_action"] == "WAIT" for r in recs), str(path), digest)
    check(f"{src}/numeric_score_records", exp["scored"], sum(isinstance(r.get("score"), (int, float)) for r in recs), str(path), digest)
    check(f"{src}/gate_verdict", "INCONCLUSIVE", d["gate"]["verdict"], str(path), digest)
    check(f"{src}/first_decision_date", "2026-10-08", min(r["decision_date"] for r in recs), str(path), digest)
    n_cohort = len(d["cohorts"])
    check(f"{src}/cohorts", exp["cohorts"], n_cohort, str(path), digest)

path = research / "exit-design-20261203" / "exit_design_study.json"
digest = sha(path)
d = json.loads(path.read_text(encoding="utf-8"))
ev, tr = d["evaluation"], d["training"]
lane = next(l for l in ev["lanes"] if l["key"] == ev["selected"])
cov = lane["minute_coverage"]
s = str(path)
for name, exp, act in [
    ("file_sha256", "1635a80e0f9d168ffb02263e440bbac33746fe109669f0930b05869d9c7ba4c4", digest),
    ("code_revision", "bcb60485f78f81dc04732e66a46f66a692d67e48", d["code_revision"]),
    ("preregistration_commit_0", "d54c5db7a9a83e12df0004b2ad142c0904bdc57a", d["preregistration_commits"][0]),
    ("preregistration_commit_1", "6e9031d1eb9f4174fc62ab067170ba704267750c", d["preregistration_commits"][1]),
    ("grid_sha256", "0ae52feae714085eab8e1a3fc81476bc4a54a3af344a542f5d802e8301d8c61e", d["grid_sha256"]),
    ("grid_size", 16, len(d["grid"])),
    ("selected", "atr2.0/policy/10", ev["selected"]),
    ("train_requested", 40, tr["coverage"]["requested_sessions"]),
    ("train_report_sessions", 11, tr["coverage"]["sessions_with_preopen_report"]),
    ("train_measured", 16, tr["coverage"]["measurement_sessions"]),
    ("eval_requested", 23, ev["coverage"]["requested_sessions"]),
    ("eval_report_sessions", 13, ev["coverage"]["sessions_with_preopen_report"]),
    ("eval_measured", 21, ev["coverage"]["measurement_sessions"]),
    ("eval_first_session", "2026-11-04", ev["coverage"]["first_observed_session"]),
    ("eval_last_session", "2026-12-02", ev["coverage"]["last_observed_session"]),
    ("dsr", 0.0048662821702707875, tr["selection"]["dsr"]),
    ("dsr_trials", 16, tr["selection"]["dsr_inputs"]["trials"]),
    ("dsr_observations", 16, tr["selection"]["dsr_inputs"]["observations"]),
    ("net_return_pct", 1.9676160847500235, lane["net_return_pct"]),
    ("profit_factor", 1.7417957577898047, lane["profit_factor"]),
    ("payoff_ratio", 0.8708978788949022, lane["payoff_ratio"]),
    ("win_rate_pct", 66.66666666666666, lane["win_rate_pct"]),
    ("entries", 21, lane["entries"]),
    ("closed_trades", 15, lane["closed_trades"]),
    ("open_positions", 6, len(lane["open_positions"])),
    ("open_positions_daily_fallback", 6, sum(p["price_evidence"] == "DAILY_FALLBACK" for p in lane["open_positions"])),
    ("mean_exposure_pct", 25.11851617909093, lane["mean_exposure_pct"]),
    ("minute_expected_checks", 22484, cov["expected_checks"]),
    ("minute_completed_bar", 532, cov["checks_with_completed_bar"]),
    ("minute_next_open", 525, cov["checks_with_next_open"]),
    ("minute_covered", 525, cov["covered_checks"]),
    ("minute_ratio", 0.023349937733499377, cov["ratio"]),
    ("ticker_sessions", 292, cov["ticker_sessions"]),
    ("daily_fallback_ticker_sessions", 285, cov["daily_fallback_ticker_sessions"]),
    ("minute_ratio_recomputed", 525 / 22484, cov["ratio"]),
    ("evidence_class", "MINUTE_PARTIAL_RESEARCH_ONLY", lane["evidence_class"]),
    ("etf_net_return_pct_legacy_cost_path", -8.498501365949995, ev["benchmark"]["net_return_pct"]),
    ("etf_quantity", 108, ev["benchmark"]["quantity"]),
    ("c4_status", "NO_CONTROL_ENTRIES", ev["pure_rules"]["status"]),
    ("excess_vs_benchmark_pp", 10.466117450700018, lane["excess_vs_benchmark_pct_points"]),
    ("exposure_adjusted_return_pct", 7.833329288725661, lane["exposure_adjusted_return_pct"]),
]:
    check(f"C5/{name}", exp, act, s, digest)
check("C5/entries_eq_closed_plus_open", True, lane["entries"] == lane["closed_trades"] + len(lane["open_positions"]), s, digest)
# Arithmetic cross-check of the ETF sale-tax-only correction (documentation says -8.31686063175)
q, close, cap = 108, 84135.0, 10_000_000.0
slip = 5 / 10_000
fix = q * close * (1 - slip) * 0.002 / cap * 100
rows.append({"item": "ETF/tax_only_correction_pp", "expected": 0.1816407342, "actual": fix,
             "status": "MATCH" if math.isclose(fix, 0.1816407342, abs_tol=1e-9) else "MISMATCH",
             "difference": None, "source": s, "source_sha256": digest})
rows.append({"item": "ETF/corrected_net_return_pct", "expected": -8.31686063175,
             "actual": ev["benchmark"]["net_return_pct"] + fix,
             "status": "MATCH" if math.isclose(ev["benchmark"]["net_return_pct"] + fix, -8.31686063175, abs_tol=1e-8) else "MISMATCH",
             "difference": None, "source": s, "source_sha256": digest})

c3 = research / "replay-compare-20261203" / "autotrader-replay-kr-2026-12-02-2026-12-02-compare-modes.json"
rows.append({"item": "C3/file_sha256", "expected": "c454c24a35d6fc3455c70df8389466801c67fd4b56d62eefa2cb8f1dff15b38f",
             "actual": sha(c3), "status": "MATCH" if sha(c3) == "c454c24a35d6fc3455c70df8389466801c67fd4b56d62eefa2cb8f1dff15b38f" else "MISMATCH",
             "difference": None, "source": str(c3), "source_sha256": sha(c3)})

summary = Counter(r["status"] for r in rows)
out.write_text(json.dumps({"schema": "tradingagents.real-data-reproduction/v1", "summary": dict(summary), "rows": rows},
                          ensure_ascii=False, indent=2), encoding="utf-8")
print(dict(summary))
for r in rows:
    if r["status"] != "MATCH":
        print("MISMATCH", r["item"], r["expected"], r["actual"])
