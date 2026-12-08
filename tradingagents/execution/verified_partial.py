"""The one partial refresh the KIS demo strategy lane may consume.

A Korean overlay can finish without a few optional candidates that never had
research in its full run. Holdings and every other name are complete in that
case. Any other partial result stays refused.
"""
import json
from pathlib import Path

from tradingagents.charting.bars import instant
from tradingagents.scheduled.research_recovery import verified_candidate_partial
from tradingagents.scheduled.runner import _verified_completed_partial_overlay

OMITTED_REASON = "CANDIDATE_RESEARCH_OMITTED"
_ZERO_COUNTS = ("holding_missing_count", "watchlist_missing_count", "analysis_missing_count",
                "analysis_unexpected_count", "analysis_duplicate_count")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def strategy_omissions(archive, source, market, now, owned):
    """Return the omitted candidates of a usable partial source, or ``()`` to refuse it.

    ``owned`` is the demo strategy's own position book. Each of those names has to be
    researched in this source, so a partial run never hides a possible exit.
    """
    try:
        manifest = _read(Path(source) / "run.json")
        if market != "KR" or manifest["run_id"] != Path(source).name or not _verified_completed_partial_overlay(manifest):
            return ()
        omitted = manifest["overlay_universe"]["missing_candidate_tickers"]
        active = manifest["active_universe"]
        coverage = active["coverage"]
        if (coverage["selection_complete"] is not True or coverage["fresh_snapshot_complete"] is not True
                or any(coverage[name] != 0 for name in _ZERO_COUNTS)
                or coverage["analysis_failed_count"] != len(omitted)):
            return ()
        missing = {ticker[:6] for ticker in omitted}
        holdings = {ticker[:6] for ticker in active.get("expected_holding_tickers") or []}
        researched = {row["ticker"][:6] for row in manifest["tickers"] if row.get("status") == "success"}
        held = {ticker[:6] for ticker, quantity in owned.items() if quantity}
        if len(missing) != len(omitted) or missing & (holdings | researched) or not held <= researched:
            return ()
        root = manifest["overlay_universe"]["baseline_run_id"]
        full = _read(Path(archive) / "runs" / root[:4] / root / "run.json")
        if (full.get("run_id") != root or instant(full["finished_at"]) > instant(manifest["started_at"])
                or verified_candidate_partial(archive, full, now=now) != omitted):
            return ()
        return tuple(omitted)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return ()
