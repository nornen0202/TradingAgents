"""The registered sequential decision and paired circular block bootstrap."""
from __future__ import annotations

from decimal import Decimal
import math
import random
from statistics import fmean

from .lane_shadow_storage import positive


def circular_lower_bound(differences, interval):
    n = len(differences)
    block = interval["block_days"]
    whole, tail = divmod(n, block)
    circular = differences + differences[:block - 1]
    blocks = [sum(circular[i:i + block]) for i in range(n)]
    tails = [sum(circular[i:i + tail]) for i in range(n)] if tail else []
    rng = random.Random(interval["seed"])
    results = sorted(
        (sum(blocks[rng.randrange(n)] for _ in range(whole)) + (tails[rng.randrange(n)] if tail else 0)) / n
        for _ in range(interval["resamples"])
    )
    index = (len(results) - 1) * (1 - interval["one_sided_confidence"])
    low = math.floor(index)
    return results[low] + (results[math.ceil(index)] - results[low]) * (index - low)


_NO_TOLERANCE = {"max_missing_sessions": 0, "max_consecutive_missing_sessions": 0, "max_extension_sessions": 0,
                 "trade_extension_limit_multiplier": 1}


def _runs(flags):
    runs, current = [], 0
    for flag in flags:
        if flag:
            current += 1
        elif current:
            runs.append(current)
            current = 0
    return runs + [current] if current else runs


def _span(sessions, target, recorded, policy, scale):
    """Registered window: target sessions plus one for each missing session over either limit."""
    allowed, cap = policy["max_missing_sessions"] * scale, policy["max_extension_sessions"] * scale
    size = target
    while True:
        if len(sessions) < size:
            return None, size
        flags = [not recorded(day) for day in sessions[:size]]
        runs = _runs(flags)
        over = max(sum(flags) - allowed, sum(max(0, run - policy["max_consecutive_missing_sessions"]) for run in runs), 0)
        wanted = max(target + over, size + int(flags[-1]))
        summary = {"missing_sessions": [str(day) for day, flag in zip(sessions, flags) if flag],
                   "max_consecutive_missing": max(runs, default=0), "extended_for_missing": size - target}
        if wanted > target + cap:
            return False, summary
        if wanted == size:
            return flags, summary
        size = wanted


def calculate_verdict(prereg, sessions, treatment, baseline, opening_nav):
    """Use exchange session labels in order, including dates with absent ledger rows."""
    hypothesis = prereg.hypothesis
    policy = prereg.missing_policy or _NO_TOLERANCE
    required = hypothesis["min_closed_treatment_trades"]

    def counts(days):
        return sum(treatment.get(day, {}).get("closed_trades", 0) for day in days)

    def recorded(day):
        return all(positive(curve.get(day, {}).get("nav")) is not None for curve in (treatment, baseline))

    original = sessions[:prereg.window_days]
    result = {"id": hypothesis["id"], "market": hypothesis["market"],
              "treatment_lane": hypothesis["treatment_lane"], "baseline_lane": hypothesis["baseline_lane"],
              "sessions": len(original), "target_sessions": prereg.window_days, "closed_trades": counts(original),
              "min_closed_trades": required}
    if len(original) < prereg.window_days:
        return result | {"status": "진행 중"}
    opening_missing = any(positive(value) is None for value in opening_nav)
    too_many = "TOO_MANY_MISSING_SESSIONS" if prereg.missing_policy else "MISSING_NAV_OR_SESSION"

    def window(target, scale):
        flags, summary = _span(sessions, target, recorded, policy, scale)
        if flags is None:
            return None, {"target_sessions": summary}
        days = sessions[:target + summary["extended_for_missing"]] if flags else sessions[:target]
        return flags, summary | {"sessions": len(days), "target_sessions": len(days) if flags else target,
                                 "closed_trades": counts(days)}

    flags, summary = window(prereg.window_days, 1)
    if flags is None:
        return result | summary | {"status": "진행 중", "waiting_for_missing_session_extension": True}
    result.update(summary)
    if flags is False or opening_missing:
        return result | {"status": "INCONCLUSIVE", "reason": too_many if flags is False else "MISSING_NAV_OR_SESSION",
                         "missing_opening_nav": any(value is None for value in opening_nav)}
    if result["closed_trades"] < required:
        scale = policy["trade_extension_limit_multiplier"]
        flags, summary = window(prereg.extension_days, scale)
        result["extended"] = True
        if flags is None:
            days = sessions[:prereg.extension_days]
            return result | {"sessions": len(days), "target_sessions": max(prereg.extension_days, summary["target_sessions"]),
                             "closed_trades": counts(days), "status": "INCONCLUSIVE", "reason": "TOO_FEW_TRADES",
                             "extension_in_progress": True}
        result.update(summary)
        if flags is False:
            return result | {"status": "INCONCLUSIVE", "reason": too_many}
        if result["closed_trades"] < required:
            return result | {"status": "INCONCLUSIVE", "reason": "TOO_FEW_TRADES"}
    days = sessions[:len(flags)]
    left, right = opening_nav
    differences, lumped = [], []
    after_gap = False
    for day, absent in zip(days, flags):
        if absent:
            differences.append(0.0)
            lumped.append(True)
            after_gap = True
            continue
        a, b = treatment[day]["nav"], baseline[day]["nav"]
        differences.append((a / left - b / right) * 100)
        lumped.append(after_gap)
        left, right, after_gap = a, b, False
    a0, a1, b0, b1 = (Decimal(str(value)) for value in (*opening_nav[:1], left, *opening_nav[1:], right))
    edge = (a1 / a0 - b1 / b0) * 100
    interval = hypothesis["interval"]
    lower = circular_lower_bound(differences, interval)
    if any(flags):
        clean = [value for value, skip in zip(differences, lumped) if not skip]
        result["sensitivity_without_missing"] = {"sessions": len(clean)} | ({
            "mean_daily_difference_pp": fmean(clean), "lower_bound_pp": circular_lower_bound(clean, interval),
        } if len(clean) >= interval["block_days"] else {})
    return result | {
        "status": ("ACCEPT" if edge >= Decimal(str(hypothesis["min_edge_pp"]))
                   and lower >= interval["lower_bound_must_be_at_least"] else "REJECT"),
        "edge_pp": float(edge), "min_edge_pp": hypothesis["min_edge_pp"],
        "mean_daily_difference_pp": fmean(differences), "lower_bound_pp": lower,
        "min_lower_bound_pp": interval["lower_bound_must_be_at_least"],
    }
