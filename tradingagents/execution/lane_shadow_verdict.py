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


def calculate_verdict(prereg, sessions, treatment, baseline, opening_nav):
    """Use exchange session labels in order, including dates with absent ledger rows."""
    hypothesis = prereg.hypothesis
    original = sessions[:prereg.window_days]
    required = hypothesis["min_closed_treatment_trades"]

    def counts(days):
        return sum(treatment.get(day, {}).get("closed_trades", 0) for day in days)

    def missing(days):
        return [str(day) for day in days if any(positive(curve.get(day, {}).get("nav")) is None
                                                for curve in (treatment, baseline))]

    result = {"id": hypothesis["id"], "market": hypothesis["market"],
              "treatment_lane": hypothesis["treatment_lane"], "baseline_lane": hypothesis["baseline_lane"],
              "sessions": len(original), "target_sessions": prereg.window_days, "closed_trades": counts(original),
              "min_closed_trades": required}
    if len(original) < prereg.window_days:
        return result | {"status": "진행 중"}
    if (absent := missing(original)) or any(positive(value) is None for value in opening_nav):
        return result | {"status": "INCONCLUSIVE", "reason": "MISSING_NAV_OR_SESSION",
                         "missing_sessions": absent, "missing_opening_nav": any(value is None for value in opening_nav)}
    days = original
    if result["closed_trades"] < required:
        days = sessions[:prereg.extension_days]
        result.update(sessions=len(days), target_sessions=prereg.extension_days, closed_trades=counts(days), extended=True)
        if absent := missing(days):
            return result | {"status": "INCONCLUSIVE", "reason": "MISSING_NAV_OR_SESSION", "missing_sessions": absent}
        if len(days) < prereg.extension_days:
            return result | {"status": "INCONCLUSIVE", "reason": "TOO_FEW_TRADES", "extension_in_progress": True}
        if result["closed_trades"] < required:
            return result | {"status": "INCONCLUSIVE", "reason": "TOO_FEW_TRADES"}
    left = [opening_nav[0], *(treatment[day]["nav"] for day in days)]
    right = [opening_nav[1], *(baseline[day]["nav"] for day in days)]
    differences = [(a / x - b / y) * 100 for x, a, y, b in zip(left, left[1:], right, right[1:])]
    a0, a1, b0, b1 = (Decimal(str(value)) for value in (left[0], left[-1], right[0], right[-1]))
    edge = (a1 / a0 - b1 / b0) * 100
    interval = hypothesis["interval"]
    lower = circular_lower_bound(differences, interval)
    return result | {
        "status": ("ACCEPT" if edge >= Decimal(str(hypothesis["min_edge_pp"]))
                   and lower >= interval["lower_bound_must_be_at_least"] else "REJECT"),
        "edge_pp": float(edge), "min_edge_pp": hypothesis["min_edge_pp"],
        "mean_daily_difference_pp": fmean(differences), "lower_bound_pp": lower,
        "min_lower_bound_pp": interval["lower_bound_must_be_at_least"],
    }
