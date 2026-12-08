"""Offline audits of original judgment rows and captured execution opportunities."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from collections.abc import Mapping
from datetime import date, timezone
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from tradingagents.backtest import _digest
from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.decision_provenance import research_origin
from tradingagents.eval.archive_backtest import MARKETS, _GRADES, _RUN, _judgments, _run_ids
from tradingagents.eval.signal_alpha_audit import HORIZONS, SELECTED, _finite
from tradingagents.execution.prism_autotrader import (
    AutotraderPolicy, _NOW_BUY_ACTIONS, _conditional_entry_plan, evaluate_prism_buy_gate, policy_payload,
)
from tradingagents.scheduled.strategy_research_sources import ResearchArchive, _decision, _read


RECEIPTS = ("research_reuse", "overlay_research_source")
CROSSWALK = ("market", "month", "quick_model", "deep_model", "output_model", "prompt_version", "origin",
             "rating", "portfolio_stance", "entry_action", "conditional_entry_action", "risk_action")
EXECUTION_STAGES = (
    "original_analysis", "candidate_contract", "buy_intent", "lineage_and_ttl", "buy_gate", "queued",
    "trigger_price_session_data", "capital_and_quantity", "research_fill", "closed_or_valued",
)
STAGE_CLOCKS = ("checked_at", "queued_at", "observed_at", "filled_at", "closed_at", "valued_at", "available_at")


def receipt_origin(manifest, row):
    base, _ = research_origin(manifest, row)
    if any(field in row and (not isinstance(row[field], Mapping) or not row[field]) for field in RECEIPTS):
        return base, "PROVENANCE_UNVERIFIED"
    if all(field in row for field in RECEIPTS):
        return base, "PROVENANCE_UNVERIFIED"
    return base, None


def _row_diagnostics(row, decision, finished, began):
    diagnostics = []
    if row.get("status") != "success":
        diagnostics.append("ANALYSIS_UNVERIFIED")
    if not isinstance(decision.get("rating"), str) or decision["rating"] not in _GRADES:
        diagnostics.append("RATING_UNPARSEABLE")
    if finished is None or began is None or began > finished:
        diagnostics.append("COMPLETION_TIME_UNVERIFIED")
    if not isinstance(row.get("ticker"), str) or not row["ticker"].strip():
        diagnostics.append("TICKER_UNVERIFIED")
    metrics, flags = row.get("metrics") or {}, row.get("quality_flags") or []
    if not isinstance(metrics, dict) or metrics.get("llm_fallback_calls"):
        diagnostics.append("LLM_FALLBACK_UNVERIFIED")
    if not isinstance(flags, (list, tuple, str)) or "decision_unvalidated" in flags:
        diagnostics.append("DECISION_SCHEMA_UNVERIFIED")
    return diagnostics


def _overlay_source_finished(root, source_id, market):
    """Find an exact, dated manifest in either archive layout."""
    if not _RUN.fullmatch(source_id):
        return None
    for folder in (root / source_id[:4], root):
        try:
            path = (folder / source_id / "run.json").resolve()
        except (OSError, RuntimeError):
            continue
        if not path.is_relative_to(root):
            continue
        manifest, _ = _read(path)
        settings = manifest.get("settings")
        if (manifest.get("run_id") != source_id or not isinstance(settings, Mapping)
                or str(settings.get("market") or "").upper() != market):
            continue
        started = aware_datetime(manifest.get("started_at"))
        finished = aware_datetime(manifest.get("finished_at"))
        if started is not None and finished is not None and started <= finished:
            return finished
    return None


def _disposition(*, malformed, market_matches, in_scope, receipt_issue, origin, copy_verified, overlay_run,
                 overlay_verified, finalization, canonical, competing, already_claimed, eligible):
    if malformed:
        return "UNVERIFIED", "INVALID_TICKER_ROW"
    if not market_matches or in_scope is False:
        return "OUT_OF_SCOPE", "MARKET_OR_DATE_OUT_OF_SCOPE"
    if receipt_issue:
        return "UNVERIFIED", receipt_issue
    if overlay_run and not finalization:
        if overlay_verified:
            return "EXPECTED_EXCLUSION", "OVERLAY_ONLY_RUN"
        return "UNVERIFIED", "OVERLAY_SOURCE_UNVERIFIED"
    if origin in ("overlay_only", "reused_full") or finalization:
        if copy_verified:
            return "EXPECTED_EXCLUSION", "FINALIZATION_ONLY" if finalization else "REUSED_OR_OVERLAY"
        return "UNVERIFIED", "PROVENANCE_UNVERIFIED"
    if competing:
        return "CONFLICT", "CONFLICTING_JUDGMENTS"
    if canonical and not already_claimed and in_scope:
        return "ADOPTED", "VERIFIED_C1_ORIGINAL"
    if eligible:
        return "EXPECTED_EXCLUSION", "DUPLICATE_ORIGINAL"
    return "UNVERIFIED", "ORIGINAL_JUDGMENT_UNVERIFIED"


def audit_signal_funnel(archive: Path, c1_report: Mapping) -> dict:
    """Trace all raw rows in the C1 discovery window without altering the C1 selection."""
    parameters = c1_report["parameters"]
    market = parameters["market"]
    start, end = (date.fromisoformat(parameters[field]) for field in ("start", "end"))
    cutoff = aware_datetime(parameters["as_of"])
    if cutoff is None or start > end:
        raise ValueError("C1 period and cutoff must be verified")
    zone = ZoneInfo(MARKETS[market][0])
    root = (archive / "runs").resolve()
    eligible_rows, roster = {}, {}
    judgments, inventory, inputs = _judgments(
        archive, start, end, cutoff, full_market=market, candidate_evidence=roster, eligible_rows=eligible_rows,
    )
    accepted = {tuple(item["dedup_key"]): item for item in judgments}
    provenance = ResearchArchive(archive, market, cutoff)
    find_overlay_source = cache(_overlay_source_finished)
    rows, runs, chosen = [], [], set()
    for run_id, directory in _run_ids(root, start, end):
        path = directory / "run.json"
        if not path.resolve().is_relative_to(root):
            runs.append({"run_id": run_id, "status": "PATH_UNVERIFIED"})
            continue
        manifest, raw = _read(path)
        if not manifest or not isinstance(manifest.get("tickers"), list):
            runs.append({"run_id": run_id, "status": "ROSTER_UNVERIFIED"})
            continue
        settings = manifest.get("settings") or {}
        settings = settings if isinstance(settings, Mapping) else {}
        manifest = {**manifest, "settings": settings}
        source_market = str(settings.get("market") or "").upper()
        overlay_run = research_origin(manifest, {})[0] == "overlay_only"
        overlay_source_id = manifest.get("overlay_source_run_id")
        raw_rows = manifest["tickers"]
        summary = manifest.get("summary")
        summary = summary if isinstance(summary, Mapping) else {}
        declared = summary.get("total_tickers")
        count_mismatch = "total_tickers" in summary and (type(declared) is not int or declared != len(raw_rows))
        relative, digest = path.relative_to(root).as_posix(), sha256(raw).hexdigest()
        runs.append({"run_id": run_id, "manifest": relative, "manifest_sha256": digest,
                     "market": source_market, "raw_count": len(raw_rows), "declared_count": declared,
                     "status": "DECLARED_COUNT_MISMATCH" if count_mismatch else "ROSTER_OBSERVED"})
        recovery = manifest.get("research_recovery") or {}
        finalization = isinstance(recovery, Mapping) and recovery.get("finalization_only") is True
        for index, raw_row in enumerate(raw_rows):
            row = raw_row if isinstance(raw_row, dict) else {}
            decision = _decision(row) if row else None
            decision = decision if isinstance(decision, dict) else {}
            stamp = aware_datetime(row.get("finished_at"))
            began = aware_datetime(row.get("started_at"))
            day = stamp.astimezone(zone).date() if stamp else None
            in_scope = start <= day <= end and stamp <= cutoff if day else None
            kind, issue = receipt_origin(manifest, row)
            candidate = eligible_rows.get((relative, index))
            key = tuple(candidate["dedup_key"]) if candidate else None
            original = accepted.get(key)
            copy_verified = overlay_verified = False
            if source_market == market and not issue and in_scope:
                if kind == "reused_full" or finalization:
                    copy_verified = provenance.origin(run_id, row) is not None
                elif overlay_run:
                    receipt = row.get("overlay_research_source", {})
                    for source_id in (overlay_source_id, receipt.get("source_run_id")):
                        if isinstance(source_id, str) and source_id != run_id:
                            source_finished = find_overlay_source(root, source_id, market)
                            if source_finished is not None and source_finished <= stamp and source_finished < cutoff:
                                overlay_verified = True
                                break
            disposition, reason = _disposition(
                malformed=not isinstance(raw_row, dict), market_matches=source_market == market or not source_market,
                in_scope=in_scope, receipt_issue=issue, origin=kind, copy_verified=copy_verified, finalization=finalization,
                overlay_run=overlay_run, overlay_verified=overlay_verified,
                canonical=candidate is not None and original is candidate, competing=key is not None and original is None,
                already_claimed=key in chosen, eligible=candidate is not None,
            )
            if disposition == "ADOPTED":
                chosen.add(key)
            diagnostics = _row_diagnostics(row, decision, stamp, began)
            if not source_market:
                diagnostics.append("MARKET_UNVERIFIED")
            if overlay_run and isinstance(raw_row, dict) and not any(field in row for field in RECEIPTS):
                diagnostics.append("ROW_RECEIPT_ABSENT")
            if finalization:
                diagnostics.append("FINALIZATION_ONLY")
            if recovery and kind == "full" and not finalization:
                diagnostics.append("RETRY_NEW_JUDGMENT")
            rows.append({
                "market": source_market, "month": day.isoformat()[:7] if day else None,
                **{field: settings.get(field) for field in ("quick_model", "deep_model", "output_model", "prompt_version")},
                "origin": kind, "run_id": run_id, "manifest": relative, "manifest_sha256": digest, "row_index": index,
                "ticker": candidate["ticker"] if candidate else row.get("ticker") if isinstance(row.get("ticker"), str) else None,
                "completed_at": stamp.astimezone(timezone.utc).isoformat() if stamp else None,
                "state": disposition, "reason": reason, "diagnostics": sorted(set([*diagnostics, reason])),
                "decision_key": key, "decision_sha256": candidate["original_decision_sha256"] if candidate else None,
                **{field: decision[field] if isinstance(decision.get(field), str) else None for field in CROSSWALK[-5:]},
                "score": _finite(candidate["score"]) if candidate else _finite(decision.get("score")),
                "score_source": ("structured_decision" if decision.get("score") is not None else
                                 "raw_row" if row.get("score") is not None else None),
            })
    records = c1_report["records"]
    report_ids = {tuple(row["dedup_key"]) for row in records}
    states = Counter(row["state"] for row in rows)
    states_by_row_market = defaultdict(Counter)
    for row in rows:
        states_by_row_market[row["market"]][row["state"]] += 1
    target_market_raw_count = sum(run["raw_count"] for run in runs if run.get("market") == market)
    count_mismatches = {run.get("market") for run in runs if run["status"] == "DECLARED_COUNT_MISMATCH"}
    target_market_conserved = (market not in count_mismatches
                               and sum(states_by_row_market.get(market, {}).values()) == target_market_raw_count)
    adopted = [row for row in rows if row["state"] == "ADOPTED"]
    groups = Counter(tuple(row[field] for field in CROSSWALK) for row in adopted)
    denominators = Counter(tuple(row[field] for field in CROSSWALK[:7]) for row in adopted)
    crosswalk = [
        {**dict(zip(CROSSWALK, key)), "count": count, "denominator": denominators[key[:7]], "ratio": count / denominators[key[:7]]}
        for key, count in sorted(groups.items(), key=lambda item: repr(item[0]))
    ]
    horizons = {}
    for horizon in map(str, HORIZONS):
        summary = c1_report["summary"][horizon]
        horizons[horizon] = {"settlement": summary["outcomes"], "candidate_settlement": summary["candidate_outcomes"],
                             "selected_market_excess": summary["selected"]["market_excess"],
                             "selected_net_candidate_excess": summary["selected"]["net_candidate_excess"]}
    archived_digest = c1_report.get("input_hashes", {}).get("archive_manifests_sha256")
    report_content = {(tuple(row["dedup_key"]), row["source"], row["original_decision_sha256"]) for row in records}
    adopted_content = {(row["decision_key"], row["run_id"], row["decision_sha256"]) for row in adopted}
    source_verified = archived_digest == _digest(inputs) and report_content == adopted_content
    conservation = (sum(states.values()) == len(rows) == sum(run.get("raw_count", 0) for run in runs)
                    and not count_mismatches and target_market_conserved
                    and len(report_ids) == len(records) and chosen == report_ids)
    scores = [row["score"] for row in adopted if row["score"] is not None]
    return {
        "status": "PASS" if conservation and source_verified
        and all(run["status"] == "ROSTER_OBSERVED" for run in runs) else "UNKNOWN",
        "same_c1_source_bytes": source_verified,
        "market": market, "parameters": parameters, "raw_count": len(rows), "states": dict(states), "runs": runs,
        "states_by_row_market": {label: dict(totals) for label, totals in states_by_row_market.items()},
        "target_market_raw_count": target_market_raw_count, "target_market_denominator_conserved": target_market_conserved,
        "denominator_conserved": conservation, "report_only_keys": sorted(report_ids - chosen),
        "audit_only_keys": sorted(chosen - report_ids),
        "archive_adopted": inventory.get("채택 원판단"), "records": len(records),
        "cohort_only_records": len(c1_report.get("cohort_only_records", ())),
        "raw_rating_counts": dict(Counter(row["rating"] for row in rows if row["market"] == market)),
        "c1_selected": sum(row["rating"] in SELECTED for row in records), "selected_ratings": SELECTED,
        "horizons": horizons, "cohorts": c1_report["cohort_diagnostics"], "gate": c1_report["gate"],
        "score": {"n": len(scores), "min": min(scores, default=None), "max": max(scores, default=None),
                  "ic_status": "AS_REPORTED" if scores else "NOT_AVAILABLE"},
        "inputs": inputs, "rows": rows, "crosswalk": crosswalk,
    }


def _execution_receipt_issue(observed, cutoff, candidate_available) -> str | None:
    stamps = [aware_datetime(observed[field]) for field in STAGE_CLOCKS if field in observed]
    if cutoff is None or candidate_available is None or not stamps or any(stamp is None for stamp in stamps):
        return "STAGE_TIME_UNVERIFIED"
    if any(stamp > cutoff for stamp in stamps):
        return "STAGE_AFTER_ANALYSIS_CUTOFF"
    if any(stamp < candidate_available for stamp in stamps):
        return "STAGE_BEFORE_CANDIDATE_PUBLICATION"
    return None


def trace_execution(snapshot: Mapping) -> dict:
    """Audit one captured candidate and its receipts; synthetic rows stay outside the funnel."""
    candidate = snapshot.get("candidate")
    contract = snapshot.get("contract")
    stage = {name: "NOT_AVAILABLE" for name in EXECUTION_STAGES}
    reasons = []
    if snapshot.get("synthetic") is True:
        reasons.append("SYNTHETIC_CONTROL")
    original = aware_datetime(snapshot.get("original_decision_finished_at"))
    opportunity = aware_datetime(snapshot.get("opportunity_at"))
    receipt = aware_datetime(snapshot.get("candidate_available_at"))
    published = aware_datetime(snapshot.get("published_at", snapshot.get("candidate_available_at")))
    cutoff_value = snapshot.get("analysis_as_of", snapshot.get("as_of"))
    cutoff = aware_datetime(cutoff_value)
    expiry = aware_datetime(snapshot.get("expires_at"))
    original_in_scope = original is not None and (cutoff_value is None or (cutoff is not None and original <= cutoff))
    stage["original_analysis"] = "PASS" if original_in_scope and snapshot.get("decision_key") else "UNKNOWN"
    if isinstance(candidate, Mapping) and isinstance(contract, Mapping) and contract:
        stage["candidate_contract"] = "PASS"
        immediate = str(candidate.get("suggested_action_now") or candidate.get("action_now") or "").upper()
        triggered_action = str(candidate.get("suggested_action_if_triggered") or candidate.get("action_if_triggered") or "").upper()
        conditional = triggered_action in {"STARTER_IF_TRIGGERED", "ADD_IF_TRIGGERED"}
        stage["buy_intent"] = "PASS" if immediate in _NOW_BUY_ACTIONS or conditional else "FAIL"
        if stage["buy_intent"] == "FAIL":
            reasons.append("NO_EXPLICIT_BUY_INTENT")
    if opportunity:
        lineage = "PASS"
        if any(stamp is not None and stamp > opportunity for stamp in (original, receipt, published)):
            lineage = "FAIL"
            reasons.append("SOURCE_NOT_AVAILABLE_AT_OPPORTUNITY")
        if published is not None and original is not None and published > original:
            lineage = "FAIL"
            reasons.append("PUBLICATION_AFTER_ORIGINAL_COMPLETION")
        if cutoff is not None and opportunity > cutoff:
            lineage = "FAIL"
            reasons.append("OPPORTUNITY_AFTER_ANALYSIS_CUTOFF")
        if (None in (original, receipt, published, expiry) or snapshot.get("lineage_verified") is not True
                or (cutoff_value is not None and cutoff is None)):
            lineage = "UNKNOWN" if lineage != "FAIL" else "FAIL"
            reasons.append("LINEAGE_OR_TTL_UNVERIFIED")
        elif opportunity >= expiry:
            lineage = "FAIL"
            reasons.append("EXPIRED")
        stage["lineage_and_ttl"] = lineage
    gate_inputs = snapshot.get("gate_inputs")
    if stage["buy_intent"] == stage["lineage_and_ttl"] == "PASS" and isinstance(gate_inputs, Mapping):
        required = {"current_price", "regime", "slots_used", "max_slots", "same_sector_count", "max_same_sector", "policy"}
        if required <= gate_inputs.keys():
            defaults = dict(gate_inputs)
            policy = defaults["policy"]
            if isinstance(policy, Mapping):
                expected = set(AutotraderPolicy.__dataclass_fields__)
                required_fields = policy_payload(AutotraderPolicy()).keys()
                policy = AutotraderPolicy(**policy) if required_fields <= policy.keys() <= expected else None
            price = _finite(defaults["current_price"])
            if isinstance(policy, AutotraderPolicy) and price is not None and price > 0:
                plan = _conditional_entry_plan(candidate)
                if plan and "pullback_high" in plan:
                    price = min(price, float(plan["pullback_high"]))
                elif plan and "breakout_low" in plan:
                    price = max(price, float(plan["breakout_low"]))
                options = {key: defaults[key] for key in required - {"current_price", "policy"}}
                result = evaluate_prism_buy_gate(candidate, **options, current_price=price, policy=policy,
                                                 defer_trigger=True, evaluate_entry_conditions=True)
                stage["buy_gate"] = "PASS" if result.allowed else "FAIL"
                reasons.extend(result.reasons)
            else:
                reasons.append("POLICY_OR_REFERENCE_PRICE_UNVERIFIED")
    for name in EXECUTION_STAGES[5:]:
        observed = snapshot.get(name)
        if isinstance(observed, Mapping) and observed.get("status") in {"PASS", "FAIL", "UNKNOWN"} and observed.get("receipt"):
            stage[name] = observed["status"]
            reasons.extend(observed.get("reasons", ()))
            if stage[name] == "PASS" and (issue := _execution_receipt_issue(observed, cutoff, receipt)):
                stage[name] = "UNKNOWN"
                reasons.append(issue)
    first = next((name for name, state in stage.items() if state != "PASS"), None)
    return {"decision_key": snapshot.get("decision_key"), "intent_id": snapshot.get("intent_id"),
            "synthetic": snapshot.get("synthetic") is True, "first_blocked_stage": first,
            "reasons": list(dict.fromkeys(reasons)), "stages": stage}


def execution_funnel(snapshots) -> dict:
    rows = [trace_execution(snapshot) for snapshot in snapshots]
    measured = [row for row in rows if not row["synthetic"]]
    return {"status": "MEASURED" if measured else "NOT_AVAILABLE", "opportunities": len(measured),
            "synthetic_controls": len(rows) - len(measured),
            "by_stage": {stage: dict(Counter(row["stages"][stage] for row in measured)) for stage in EXECUTION_STAGES},
            "rows": rows}




def write_signal_funnel(output: Path, result: Mapping) -> None:
    """Write a complete funnel into a fresh research directory."""
    output.mkdir(parents=True, exist_ok=False)
    target_states = result["states_by_row_market"].get(result["market"], {})
    funnel_columns = ["stage", "count", "denominator", "target_market_count", "target_market_denominator"]
    detail = {"signal_crosswalk.csv": result["crosswalk"], "exclusions.csv": result["rows"],
              "signal_funnel.csv": [{"stage": state, "count": count, "denominator": result["raw_count"],
                                     "target_market_count": target_states.get(state, 0),
                                     "target_market_denominator": result["target_market_raw_count"]}
                                    for state, count in result["states"].items()]}
    for filename, rows in detail.items():
        columns = (funnel_columns if filename == "signal_funnel.csv" else
                   list(dict.fromkeys(key for row in rows for key in row)) or ["status"])
        with (output / filename).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
    payload = {key: value for key, value in result.items() if key not in {"rows", "crosswalk"}}
    with (output / "signal_funnel.json").open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--c1-report", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    source, output = args.archive.resolve(), args.output_dir.resolve()
    if output.is_relative_to(source) or output.is_relative_to(args.c1_report.resolve().parent):
        parser.error("use a new output directory outside the input locations")
    result = audit_signal_funnel(source, json.loads(args.c1_report.read_text(encoding="utf-8")))
    write_signal_funnel(output, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
