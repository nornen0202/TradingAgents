"""Measure agreement across saved scheduled-analysis runs for the same inputs."""
from __future__ import annotations

import argparse
from collections.abc import Sequence
from itertools import combinations
import json
from math import comb
from pathlib import Path

from tradingagents.schemas.decision import DecisionRating, EntryAction
from tradingagents.scheduled.strategy_research_sources import _decision


def _decisions_by_ticker(run: dict) -> dict[str, dict]:
    rows = run.get("tickers", [])
    if not isinstance(rows, list):
        raise ValueError("expected a tickers list")
    decisions = {}
    for row in rows:
        ticker = row.get("ticker") if isinstance(row, dict) else None
        if not isinstance(ticker, str) or not (ticker := ticker.strip().upper()):
            continue
        if ticker in decisions or row.get("status", "success") != "success":
            decisions[ticker] = {}
            continue
        decision = _decision(row)
        decisions[ticker] = decision if isinstance(decision, dict) else {}
    return decisions


def _top5(decisions: dict[str, dict], tickers: set[str]) -> set[str]:
    scores = {ticker: decision.get("conviction_score") for ticker, decision in decisions.items()}
    if scores.keys() != tickers or not all(type(score) is int and 0 <= score <= 100 for score in scores.values()):
        return set()
    return set(sorted(scores, key=lambda ticker: (-scores[ticker], ticker))[:5])


def _agreement(matched: int, compared: int, possible: int) -> dict:
    return {"matched": matched, "compared": compared, "possible": possible,
            "rate": matched / compared if compared else None}


def decision_consistency(runs: Sequence[dict]) -> dict:
    """Compare unordered run pairs and report agreement and coverage for each metric.

    Each argument is a run.json payload or equivalent ticker list for the same
    market and fixed input batch. The caller supplies the independent runs.
    """
    decisions = [_decisions_by_ticker(run) for run in runs]
    tickers = set().union(*decisions)
    pairs = comb(len(decisions), 2)
    result = {"runs": len(decisions), "tickers": len(tickers)}
    for field, labels in (("rating", tuple(DecisionRating)), ("entry_action", tuple(EntryAction))):
        matched = compared = 0
        for left, right in combinations(decisions, 2):
            for ticker in left.keys() & right.keys():
                a, b = left[ticker].get(field), right[ticker].get(field)
                if a in labels and b in labels:
                    matched += a == b
                    compared += 1
        result[field] = _agreement(matched, compared, len(tickers) * pairs)

    ranked = [top for run in decisions if (top := _top5(run, tickers))]
    slots = min(5, len(tickers))
    matched = sum(len(left & right) for left, right in combinations(ranked, 2))
    result["top5"] = _agreement(matched, slots * comb(len(ranked), 2), slots * pairs)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path, metavar="run.json")
    args = parser.parse_args(argv)
    runs = []
    seen = set()
    try:
        for path in args.runs:
            resolved = path.resolve()
            if resolved in seen:
                raise ValueError(f"{path}: duplicate run file")
            seen.add(resolved)
            run = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(run, dict):
                raise ValueError(f"{path}: expected a JSON object")
            runs.append(run)
        result = decision_consistency(runs)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
