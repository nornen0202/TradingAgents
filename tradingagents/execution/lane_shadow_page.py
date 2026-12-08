"""Read lane results on demand for the paper performance page."""
from __future__ import annotations

import json
import sqlite3

from .lane_prereg import CAPITAL, LANES, MARKETS, read_preregistration
from .lane_shadow_storage import nav_rows, positive, read_json
from .lane_shadow_verdict import circular_lower_bound
from .paper_performance import build_public_paper_performance


def comparison_payload(shadows, prereg, now):
    curves = {}
    for market in MARKETS:
        state = read_json(shadows._metadata(market), {})
        if not state.get("lanes"):
            continue
        curves[market] = {}
        for lane in LANES:
            try:
                curves[market][lane] = nav_rows(shadows.paths.lane(lane, market, state["epoch"]) / "autotrader.sqlite")
            except (OSError, sqlite3.Error):
                curves[market][lane] = {}
    if not curves:
        return None

    def comparison(market, left, right):
        a, b = (curves.get(market, {}).get(lane, {}) for lane in (left, right))
        if not a or not b:
            return {"value": None}
        days = [day for day, _, close in shadows.sessions(market, min(min(a), min(b)), max(max(a), max(b)))
                if close <= now]
        if not days or any(positive(curve.get(day, {}).get("nav")) is None for curve in (a, b) for day in days):
            return {"value": None}
        definitions = read_json(shadows._metadata(market))["definitions"]
        start_a, start_b = (definitions[lane]["policy"][CAPITAL[market]] for lane in (left, right))
        result = {"value": 100 * (a[days[-1]]["nav"] / start_a - b[days[-1]]["nav"] / start_b)}
        if market == "KR" and (left, right) == ("L1", "L4") and len(days) >= prereg.window_days:
            nav_a, nav_b = ([start, *(rows[day]["nav"] for day in days)]
                            for start, rows in ((start_a, a), (start_b, b)))
            differences = [(end_a / prev_a - end_b / prev_b) * 100
                           for prev_a, end_a, prev_b, end_b in zip(nav_a, nav_a[1:], nav_b, nav_b[1:])]
            result["lower_bound_pp"] = circular_lower_bound(differences, prereg.hypothesis["interval"])
        return result

    def percentile(market):
        rows = curves.get(market, {}).get("L5", {})
        detail = rows[max(rows)].get("detail") if rows else None
        return json.loads(detail).get("treatment_percentile") if detail else None

    comparisons = []
    for label in prereg.explorations:
        if label == "L1 percentile within L5":
            comparisons.extend({"label": f"{market} L5 내 L1 백분위", "value": percentile(market), "unit": "%"}
                               for market in MARKETS)
        elif label == "exposure_mode=live twin vs base lane":
            comparisons.extend({"label": f"{market} 레짐 레인 vs L1", "unit": "%p"} | comparison(market, "regime", "L1")
                               for market in MARKETS)
        else:
            pair = label.split()
            markets, (left, _, right) = ((pair[0],), pair[1:]) if len(pair) == 4 else (MARKETS, pair)
            comparisons.extend({"label": f"{market} {left} vs {right}", "unit": "%p"} | comparison(market, left, right)
                               for market in markets)
    return {"primary": shadows._verdict(now, prereg, *shadows._window()), "exploratory": comparisons}


def publish_performance(shadows, site_dir):
    site_dir = shadows.paths.performance_target(site_dir)
    with shadows._lock():
        prereg = read_preregistration(shadows.prereg_path)
        now = shadows._now()
        comparison = comparison_payload(shadows, prereg, now)
    return build_public_paper_performance(shadows.paths.archive, site_dir, now=now, use_cache=False,
                                         lane_comparison=comparison)
