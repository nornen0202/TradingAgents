"""Signal layer behind each C5 selected-lane entry (A: signal meaning / stage attribution). Read-only archive access.

For each entry row of temporal_provenance.csv: the ticker-level structured decision (rating / entry_action /
conditional_entry_action / primary_setup) from run.json, and the portfolio candidate fields the autotrader gate uses
(portfolio-private/portfolio_candidates.json: suggested_action_now / suggested_action_if_triggered / decision_source),
plus simple flags of trigger-text constraints that a price-level-only trigger cannot express.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

from _common import OUT_DIR, write_csv

FLAGS = ("시초가", "돌파 당일", "종가", "다음 실제 정규장", "재시험", "거래량")


def main() -> int:
    rows = list(csv.DictReader(open(OUT_DIR / "temporal_provenance.csv", encoding="utf-8")))
    out = []
    for x in rows:
        manifest = Path(x["manifest_path"])
        m = json.loads(manifest.read_text(encoding="utf-8"))
        t = next(t for t in m["tickers"] if t["ticker"] == x["ticker"])
        d = json.loads(t["decision"]) if isinstance(t["decision"], str) else t["decision"]
        cands = json.loads((manifest.parent / "portfolio-private" / "portfolio_candidates.json").read_text(encoding="utf-8"))["candidates"]
        c = next((c for c in cands if str(c.get("ticker", "")).startswith(x["ticker"][:6])
                  or str(c.get("canonical_ticker", "")).startswith(x["ticker"][:6])), {})
        text = " ".join(c.get("trigger_conditions") or [])
        out.append({
            "dataset": "historical_research_C5_eval", "ticker": x["ticker"], "entry_session": x["entry_session"],
            "entry_tick_kst": x["entry_tick_kst"], "status": x["status"], "source_run_id": x["source_run_id"],
            "ticker_rating": d.get("rating"), "ticker_entry_action": d.get("entry_action"),
            "ticker_conditional_entry_action": d.get("conditional_entry_action"),
            "ticker_conditional_valid_until": d.get("conditional_entry_valid_until"),
            "ticker_primary_setup": (t.get("execution_contract") or {}).get("primary_setup"),
            "candidate_action_now": c.get("suggested_action_now"),
            "candidate_action_if_triggered": c.get("suggested_action_if_triggered"),
            "candidate_decision_source": c.get("decision_source"),
            "ticker_none_but_candidate_trigger_buy": d.get("conditional_entry_action") == "NONE"
            and c.get("suggested_action_if_triggered") in ("STARTER_IF_TRIGGERED", "ADD_IF_TRIGGERED"),
            "trigger_text_constraints_not_expressible_by_price_level": "|".join(k for k in FLAGS if k in text) or None,
        })
    write_csv("c5_entry_signal_layers.csv", out)
    from collections import Counter
    print(Counter((r["ticker_rating"], r["ticker_entry_action"], r["ticker_conditional_entry_action"]) for r in out))
    print(Counter(r["candidate_action_if_triggered"] for r in out))
    print([r["ticker"] + " " + r["entry_session"] for r in out if r["ticker_none_but_candidate_trigger_buy"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
