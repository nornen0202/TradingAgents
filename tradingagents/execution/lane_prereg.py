"""Translate the machine-readable R6 preregistration into R5 policies."""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re

from . import lane_options
from .policy_history import execution_policy_hash
from .prism_autotrader import AutotraderPolicy, policy_payload

DEFAULT_PREREG = Path(__file__).resolve().parents[2] / "Docs" / "prereg" / "lane_prereg_v2.json"
LANES = ("L0", "L1", "L2", "L3", "L4", "L5", "regime")
KIS_SECTOR_LANES = ("L1", "L2", "L3", "L5", "regime")
MARKETS = ("KR", "US")
CAPITAL = {"KR": "kr_initial_capital", "US": "us_initial_capital"}

_DIRECT = {
    "risk_per_trade_pct_of_lane_nav": "risk_per_trade_pct",
    "max_stop_distance_pct_of_entry": "max_stop_distance_pct",
    "max_symbol_weight_pct": "max_symbol_weight_pct",
    "buy_max_premium_pct": "buy_max_premium_pct",
    "breakeven_at_r_multiple": "breakeven_r_multiple",
    "losing_time_stop_days": "losing_time_stop_days",
    "max_daily_new_buys": "max_daily_new_buys",
    "max_slots": "max_slots",
    "max_same_sector": "max_same_sector",
}


_SCHEMAS = {
    "tradingagents.lane_prereg/v1": "",
    "tradingagents.lane_prereg/v2": " supersedes change_note missing_day_policy",
}
_MISSING_TEXT = {
    "missing_session": "a session in the window without a numeric close NAV for both the treatment and the baseline lane",
    "treatment": "all lanes were offline for that session; nothing is reconstructed, positions carry to the next recorded session",
    "return_attribution": "zero paired difference on a missing session; the whole multi-session paired difference on "
                          "the next recorded session",
    "extension": "one extra session for each missing session over either limit; the window must end on a recorded session",
    "if_over_extension": "INCONCLUSIVE",
    "sensitivity": "mean and lower bound of the paired differences without the missing sessions and the first recorded "
                   "session after each run; reported, not used for the verdict",
}
_MISSING_LIMITS = ("max_missing_sessions", "max_consecutive_missing_sessions", "max_extension_sessions",
                   "trade_extension_limit_multiplier")


def _missing_policy(value):
    policy = _keys(value, set(_MISSING_TEXT) | set(_MISSING_LIMITS), "missing_day_policy")
    for field, text in _MISSING_TEXT.items():
        if policy[field] != text:
            raise ValueError(f"Unsupported preregistration missing_day_policy {field}: {policy[field]!r}")
    if any(isinstance(policy[field], bool) or not isinstance(policy[field], int) or policy[field] < 0
           for field in _MISSING_LIMITS) or policy["trade_extension_limit_multiplier"] < 1:
        raise ValueError("Invalid missing_day_policy limits")
    return {field: policy[field] for field in _MISSING_LIMITS}


def _keys(value, keys, name):
    expected = set(keys.split() if isinstance(keys, str) else keys)
    if not isinstance(value, dict):
        raise ValueError(f"{name}: expected object")
    missing, unknown = expected - value.keys(), value.keys() - expected
    if missing or unknown:
        raise ValueError(f"{name}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    return value


def _extract(pattern, value, field):
    match = re.fullmatch(pattern, value) if isinstance(value, str) else None
    if match is None:
        raise ValueError(f"Unsupported preregistration {field}: {value!r}")
    return match.groups()


@dataclass(frozen=True)
class Preregistration:
    raw: bytes
    shared: dict
    index_etfs: dict
    seed_count: int
    window_days: int
    extension_days: int
    hypothesis: dict
    explorations: list
    missing_policy: dict | None = None

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.raw).hexdigest()

    @property
    def seeds(self) -> range:
        start = self.hypothesis["interval"]["seed"]
        return range(start, start + self.seed_count)

    def policies(self, operating: AutotraderPolicy) -> dict[str, AutotraderPolicy]:
        if operating.mode != "shadow":
            raise ValueError("L0 requires an operating shadow policy")
        capital = {field: self.shared[field] for field in CAPITAL.values()}
        control = replace(operating, **capital, telegram_enabled=False, live_orders_confirmed=False)
        costs = {field: getattr(control, field) for field in ("fee_bps", "slippage_bps", "kr_sell_tax_bps")}
        base = AutotraderPolicy(**self.shared, **costs)
        return {
            "L0": control, "L1": base, "L2": replace(base, entry_mode="rules_only"),
            "L3": replace(base, entry_mode="rules_llm_veto"), "L4": base, "L5": base,
            "regime": replace(base, exposure_mode="live"),
        }

    def definitions(self, operating: AutotraderPolicy, market: str) -> dict:
        definitions = {
            lane: {"policy": policy_payload(policy), "policy_hash": execution_policy_hash(policy)}
            for lane, policy in self.policies(operating).items()
        }
        for lane in KIS_SECTOR_LANES:
            definitions[lane]["sector_source"] = "kis_industry"
        definitions["L4"]["index_etf"] = self.index_etfs[market]
        definitions["L5"]["seed_derivation"] = {
            "method": "bootstrap seed + zero-based index; SHA-256(seed, market, L1 ticker, L1 opened_at) seeds each draw",
            "first": self.seeds.start, "count": len(self.seeds),
        }
        return definitions


def read_preregistration(path: Path = DEFAULT_PREREG, *, raw: bytes | None = None) -> Preregistration:
    raw = path.read_bytes() if raw is None else raw
    doc = json.loads(raw)
    version = doc.get("schema") if isinstance(doc, dict) else None
    if version not in _SCHEMAS:
        raise ValueError("Unsupported preregistration schema")
    doc = _keys(doc, "schema status owner_confirmed_at window_trading_days window_starts primary_hypothesis "
                "exploratory_comparisons shared_execution lanes change_rule" + _SCHEMAS[version], "preregistration")
    missing_policy = _missing_policy(doc["missing_day_policy"]) if "missing_day_policy" in doc else None
    shared = _keys(doc["shared_execution"], set(_DIRECT) | set(
        "stop_distance atr stop_fill_buffer_pct quantity target_price trail_after_breakeven universe_exclusions "
        "min_avg_daily_value_20d earnings_blackout_trading_days virtual_capital costs llm_model_change".split()
    ), "shared_execution")
    multipliers = r"(\d+(?:\.\d+)?)"
    stop, atr_period = _extract(r"max\(llm_support_distance, " + multipliers + r" \* ATR(\d+)\)",
                                shared["stop_distance"], "stop_distance")
    trail, trail_period = _extract(r"highest close since entry minus " + multipliers + r" \* ATR(\d+), never lowered",
                                    shared["trail_after_breakeven"], "trail_after_breakeven")
    atr = _keys(shared["atr"], "period smoothing bars", "atr")
    buffer = _keys(shared["stop_fill_buffer_pct"], MARKETS, "stop_fill_buffer_pct")
    if (
        atr != {"period": lane_options._ATR_PERIOD, "smoothing": "wilder", "bars": "daily, through the prior session close"}
        or int(atr_period) != atr["period"] or int(trail_period) != atr["period"]
        or any(buffer[m] != float(lane_options._STOP_BUFFER_PCT[m]) for m in MARKETS)
        or shared["target_price"] is not None
        or shared["universe_exclusions"] != ["cash_like_etf", "bond_etf", "leveraged_etf", "inverse_etf"]
        or shared["quantity"] != "floor(risk_budget / (stop_distance + stop_fill_buffer)), then capped by symbol weight"
        or shared["costs"] != "same fee, slippage and sale tax assumptions as L0"
        or shared["llm_model_change"] != "treated as a policy change; the window restarts"
    ):
        raise ValueError("Preregistered execution assumptions are unsupported by R5")
    liquidity = _keys(shared["min_avg_daily_value_20d"], "KR_krw US_usd", "min_avg_daily_value_20d")
    capital = _keys(shared["virtual_capital"], "KR_krw US_usd", "virtual_capital")
    earnings = _keys(shared["earnings_blackout_trading_days"], "before after", "earnings_blackout_trading_days")
    params = {field: shared[key] for key, field in _DIRECT.items()} | {
        "sizing_mode": "risk", "exit_mode": "breakeven_trail", "universe_filter": "satellite_v1",
        "entry_order": "buy_matrix_total", "atr_stop_multiple": float(stop), "trail_atr_multiple": float(trail),
        "min_avg_daily_value_kr": liquidity["KR_krw"], "min_avg_daily_value_us": liquidity["US_usd"],
        "earnings_blackout_before": earnings["before"], "earnings_blackout_after": earnings["after"],
        "kr_initial_capital": capital["KR_krw"], "us_initial_capital": capital["US_usd"],
    }
    lanes = _keys(doc["lanes"], LANES[:-1], "lanes")
    supported = {
        "L0": {"role": "control", "definition": "current production shadow policy, frozen by hash"},
        "L1": {"role": "primary candidate",
               "entry": "llm_gate, same-day candidates ordered by buy_matrix total_score, top max_daily_new_buys"},
        "L2": {"role": "rules only", "entry": "rules_only (close > MA20 > MA60 and 60-day return > 0)"},
        "L3": {"role": "rules with LLM veto", "entry": "rules_llm_veto"},
        "L4": {"role": "baseline", "definition": "for every L1 fill, the same notional at the same timestamp in the "
               "index ETF, closed when the L1 position closes"},
        "L5": {"role": "null distribution"},
    }
    extra_keys = {"L4": {"index_etf"}, "L5": {"definition"}}
    for name, fields in supported.items():
        lane = _keys(lanes[name], fields.keys() | extra_keys.get(name, set()), name)
        for field, value in fields.items():
            if lane[field] != value:
                raise ValueError(f"Unsupported preregistration {name} {field}: {lane[field]!r}")
    etfs = _keys(lanes["L4"]["index_etf"], MARKETS, "index_etf")
    if any(not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9.]+", symbol) for symbol in etfs.values()):
        raise ValueError("Invalid index ETF symbol")
    count, = _extract(r"for every L1 entry, a random symbol from the same sector and universe, "
                      r"(\d+) fixed seeds, L1 exits and sizing", lanes["L5"]["definition"], "L5 definition")
    hypothesis = _keys(doc["primary_hypothesis"], "id market treatment_lane baseline_lane metric min_edge_pp interval "
                       "min_closed_treatment_trades if_under_min_trades verdicts", "primary_hypothesis")
    interval = _keys(hypothesis["interval"], "method block_days resamples seed one_sided_confidence "
                     "lower_bound_must_be_at_least", "primary_hypothesis.interval")
    if (interval["method"] != "paired circular block bootstrap of daily return differences"
            or hypothesis["metric"] != "cumulative net return on lane NAV over the window, treatment minus baseline, percentage points"
            or hypothesis["market"] not in MARKETS
            or hypothesis["treatment_lane"] not in LANES
            or hypothesis["baseline_lane"] not in LANES
            or hypothesis["verdicts"] != ["ACCEPT", "REJECT", "INCONCLUSIVE"]):
        raise ValueError("Unsupported primary hypothesis")
    extension, = _extract(r"INCONCLUSIVE; extend once to (\d+) trading days, no parameter change",
                           hypothesis["if_under_min_trades"], "if_under_min_trades")
    if not (0 < doc["window_trading_days"] < int(extension) and 0 < int(count)
            and 0 < interval["block_days"] <= doc["window_trading_days"] and interval["resamples"] > 1
            and 0 < interval["one_sided_confidence"] < 1):
        raise ValueError("Invalid window, seeds or bootstrap parameters")
    return Preregistration(raw, params, etfs, int(count), doc["window_trading_days"], int(extension),
                           hypothesis, doc["exploratory_comparisons"], missing_policy)
