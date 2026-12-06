"""Statistical review helpers (independent, stdlib only; no tradingagents import):
- DSR formula check with the five stored inputs; the selected training Sharpe is NOT stored, so only the implied
  Sharpe that reproduces the stored DSR is derived (explicitly NOT a recomputation).
- C1 moving-block bootstrap geometry: calendar labels vs. observed decision dates, per-date inclusion probability,
  and an independent regeneration of the resample index hash from the documented seed/algorithm (numpy, same as C1).
"""
from __future__ import annotations

from datetime import date
import hashlib
import json
import math
import sys

from _common import C1, C5, load_json, write_json

EULER = 0.5772156649015329


def phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def phi_inv(p: float) -> float:
    lo, hi = -40.0, 40.0
    for _ in range(300):
        mid = (lo + hi) / 2
        if phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def dsr(sr, var, n, t, skew, kurt):
    sr0 = math.sqrt(var) * ((1 - EULER) * phi_inv(1 - 1 / n) + EULER * phi_inv(1 - 1 / (n * math.e)))
    denom = 1 - skew * sr + (kurt - 1) * sr ** 2 / 4
    return phi((sr - sr0) * math.sqrt((t - 1) / denom)), sr0


def main() -> int:
    c5 = load_json(C5)
    sel = c5["training"]["selection"]
    inp = sel["dsr_inputs"]
    target = sel["dsr"]
    # implied selected Sharpe by bisection on the monotone region
    lo, hi = -1.0, 2.0
    for _ in range(300):
        mid = (lo + hi) / 2
        if dsr(mid, inp["trial_variance"], inp["trials"], inp["observations"], inp["skewness"], inp["pearson_kurtosis"])[0] < target:
            lo = mid
        else:
            hi = mid
    implied = (lo + hi) / 2
    value, sr0 = dsr(implied, inp["trial_variance"], inp["trials"], inp["observations"], inp["skewness"], inp["pearson_kurtosis"])
    dsr_block = {
        "stored_dsr": target, "stored_inputs": inp,
        "expected_max_sharpe_SR0_from_inputs": sr0,
        "implied_selected_sharpe_daily_unannualized": implied,
        "dsr_at_implied_sharpe": value, "abs_diff": abs(value - target),
        "status": "PARTIAL: formula consistent with stored inputs; selected Sharpe and the 16 trial Sharpes are not stored, "
                  "so trial_variance/skew/kurtosis/Sharpe could NOT be recomputed from training daily returns (UNKNOWN)",
        "training_lanes_stored": "training fold stores only selection + training_replays_sha256; per-lane daily returns absent",
        "interpretation": "DSR~0.0049 = probability-like confidence that the selected Sharpe exceeds the expected max of 16 "
                          "trials under the null; not a probability of future profit; 16 observations, correlated trials",
        "selection_rule_uses_dsr_threshold": False,
    }
    # C1 bootstrap geometry
    boots = {}
    try:
        import numpy as np
    except ImportError:  # pragma: no cover
        np = None
    for market in ("KR", "US"):
        d = load_json(C1[market])
        p = d["parameters"]
        n, L, reps, seed = p["bootstrap_calendar_sessions"], p["bootstrap_block_sessions"], p["bootstrap_replicates"], p["bootstrap_seed"]
        starts = n - L + 1
        incl = [sum(1 for s in range(starts) if s <= i <= s + L - 1) / starts for i in range(n)]
        dates = sorted({r["decision_date"] for r in d["records"]})
        block = {"calendar_sessions": n, "block": L, "replicates": reps, "seed": seed,
                 "observed_decision_dates": len(dates), "first_decision_date": dates[0], "last_decision_date": dates[-1],
                 "request_start": p["start"], "request_end": p["end"],
                 "inclusion_prob_first_index": incl[0], "inclusion_prob_last_index": incl[-1],
                 "inclusion_prob_interior_max": max(incl), "edge_to_interior_ratio": incl[-1] / max(incl),
                 "independent_20_session_blocks_in_calendar": n // L,
                 "missing_dates_compressed": False,
                 "note": "labels span the whole requested calendar (empty pre-10-08 sessions included, not compressed); "
                         "non-circular MBB underweights edge dates (first/last 1/43 vs interior 20/43)"}
        if np is not None:
            rng = np.random.default_rng(seed)
            count = math.ceil(n / L)
            st = rng.integers(n - L + 1, size=(reps, count, 1))
            draws = (st + np.arange(L)).reshape(reps, -1)[:, :n]
            weights = np.stack([np.bincount(x, minlength=n) for x in draws])
            block["resample_weights_sha256"] = hashlib.sha256(weights.astype("<i8").tobytes()).hexdigest()
            block["numpy_version_used_here"] = np.__version__
            block["numpy_version_in_c1"] = p["numpy_version"]
            # share of replicates with zero weight on every observed date
            labels = [None] * n
            boots[market] = block
        boots[market] = block
    churn = {m: load_json(C1[m])["churn"] for m in ("KR", "US")}
    out = {"dsr": dsr_block, "c1_bootstrap": boots, "c1_churn": churn,
           "c1_gate": {m: load_json(C1[m])["gate"] for m in ("KR", "US")}}
    write_json("statistical_checks.json", out)
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
