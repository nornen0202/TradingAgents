from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from itertools import islice
from pathlib import Path
from typing import Any

from tradingagents.schemas.decision import explicit_price_range_conflicts
from tradingagents.dataflows.market_policy import MAX_EXECUTION_AGE

from .freshness import aware_datetime, source_execution_max_age, source_freshness_receipt


WORK_SCHEMA = "tradingagents.work-context/v1"
WORK_STATE_SCHEMA = "tradingagents.work-state/v1"
WORK_REPORT_SCHEMA = "tradingagents.work-report/v1"
SURFACES = ("kr", "us", "youtube", "prism")
PROMPT_CONTRACTS = {
    "kr": "market-work-v12-kr",
    "us": "market-work-v13-us",
    "youtube": "youtube-work-v5",
    "prism": "prism-work-v5",
}
PROMPT_FILENAMES = {
    "kr": "market_kr.md",
    "us": "market_us.md",
    "youtube": "youtube.md",
    "prism": "prism.md",
}
MARKET_CONTEXT_CONTRACTS = {"kr": "market-work-v13-kr", "us": "market-work-v14-us"}


def load_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def canonical_json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_json(payload: Any) -> str:
    return sha256_text(canonical_json(payload))


def prompt_path(surface: str, contract_version: str | None = None) -> Path:
    key = _surface(surface)
    if contract_version is not None and contract_version != PROMPT_CONTRACTS[key]:
        if contract_version != MARKET_CONTEXT_CONTRACTS.get(key):
            raise ValueError("Unsupported Work prompt contract")
        return Path(__file__).with_name("prompts") / f"market_{key}_readiness.md"
    return Path(__file__).with_name("prompts") / PROMPT_FILENAMES[key]


def prompt_text(surface: str) -> str:
    return prompt_path(surface).read_text(encoding="utf-8")


def workflow_contract_hashes(surface: str, contract_version: str | None = None) -> dict[str, str]:
    key = _surface(surface)
    repo_root = Path(__file__).resolve().parents[2]
    skill = repo_root / ".agents" / "skills" / "tradingagents-daily-investment-work" / "SKILL.md"
    task_manifest = repo_root / "config" / "chatgpt_work_tasks.json"
    return {
        "prompt_sha256": sha256_bytes((prompt_path(key, contract_version) if contract_version else prompt_path(key)).read_bytes()),
        "skill_sha256": sha256_bytes(skill.read_bytes()) if skill.is_file() else sha256_text("skill-unavailable"),
        "task_manifest_sha256": (
            sha256_bytes(task_manifest.read_bytes()) if task_manifest.is_file() else sha256_text("task-manifest-unavailable")
        ),
    }


def compact_decision_bundle(
    bundle: dict[str, Any],
    *,
    max_new_candidates: int = 10,
    required_watchlist_tickers: Iterable[Any] = (),
) -> dict[str, Any]:
    if not bundle:
        return {}
    rows = [row for row in (bundle.get("strategy_table") or []) if isinstance(row, dict)]
    held = [row for row in rows if row.get("is_held") is True]
    nonheld = [row for row in rows if row.get("is_held") is not True]
    required_identities = {
        _market_ticker_identity(ticker)
        for ticker in required_watchlist_tickers
        if _market_ticker_identity(ticker)
    }
    required_nonheld = [
        row
        for row in nonheld
        if _market_ticker_identity(row.get("ticker")) in required_identities
    ]
    discovery_candidates = [
        row
        for row in nonheld
        if _market_ticker_identity(row.get("ticker")) not in required_identities
    ]
    selected = [
        *held,
        *required_nonheld,
        *discovery_candidates[: max(0, int(max_new_candidates))],
    ]
    compact_rows = [_compact_market_row(row, index) for index, row in enumerate(selected, start=1)]
    for row in compact_rows:
        row["portfolio_role"] = (
            "holding" if row.get("is_held") is True else
            "watchlist" if _market_ticker_identity(row.get("ticker")) in required_identities else
            "discovery"
        )
    selected_benchmarks = {
        str(sync.get("benchmark") or "")
        for row in compact_rows
        for sync in (row.get("sector_sync") or {}, row.get("index_sync") or {})
        if isinstance(sync, dict) and str(sync.get("benchmark") or "")
    }
    benchmark_context = bundle.get("benchmark_context") if isinstance(bundle.get("benchmark_context"), dict) else {}
    return {
        key: bundle.get(key)
        for key in (
            "artifact_type",
            "version",
            "run_id",
            "market",
            "generated_at",
            "analysis_source_run_id",
            "execution_source_run_id",
            "checkpoint",
            "checkpoint_timezone",
            "quality",
            "summary",
        )
        if bundle.get(key) is not None
    } | {
        "strategy_table": compact_rows,
        "benchmark_context": {
            str(key): value
            for key, value in benchmark_context.items()
            if str(key) in selected_benchmarks
        },
        "transmission_scope": {
            "source_ticker_count": len(rows),
            "transmitted_ticker_count": len(compact_rows),
            "held_ticker_count": len(held),
            "required_watchlist_ticker_count": len(required_identities),
            "transmitted_required_watchlist_count": len(
                {
                    _market_ticker_identity(row.get("ticker"))
                    for row in compact_rows
                    if _market_ticker_identity(row.get("ticker")) in required_identities
                }
            ),
            "scanner_candidate_limit": int(max_new_candidates),
            "omitted_nonheld_ticker_count": max(
                0,
                len(nonheld) - len(required_nonheld) - int(max_new_candidates),
            ),
            "all_holdings_included": len([row for row in compact_rows if row.get("is_held")]) == len(held),
            "all_required_watchlist_included": required_identities
            <= {
                _market_ticker_identity(row.get("ticker"))
                for row in compact_rows
                if _market_ticker_identity(row.get("ticker"))
            },
            "raw_codes_omitted": True,
        },
    }


def _market_ticker_identity(value: Any) -> str:
    ticker = str(value or "").strip().upper()
    for suffix in (".KS", ".KQ"):
        if ticker.endswith(suffix):
            return ticker[: -len(suffix)]
    return ticker


def _compact_market_row(row: dict[str, Any], display_priority: int) -> dict[str, Any]:
    fields = (
        "reference_strategy",
        "table_priority",
        "portfolio_priority",
        "ticker",
        "display_name",
        "is_held",
        "sector",
        "strategy_code",
        "strategy_ko",
        "last_price",
        "market_data_asof",
        "market_data_basis",
        "research_status",
        "candidate_research_omitted",
        "failure_diagnostics",
        "session_vwap",
        "vwap_distance_pct",
        "vwap_position_ko",
        "relative_volume",
        "trading_value",
        "price_change_pct",
        "spread_bps",
        "day_high",
        "day_low",
        "staleness_seconds",
        "orderbook_imbalance",
        "execution_strength",
        "investor_flow_status",
        "program_flow_status",
        "vi_status",
        "market_alert_status",
        "halt_status",
        "luld_status",
        "reg_sho_status",
        "news_halt_status",
        "provider",
        "market_session",
        "quote_delay_seconds",
        "source_latency_seconds",
        "confidence",
        "sector_sync",
        "index_sync",
        "sync_summary_ko",
        "execution_condition_ko",
        "risk_condition_ko",
        "data_status_ko",
        "decision_state_ko",
        "execution_timing_ko",
        "reason_codes_ko",
        "quality",
    )
    compact = {key: row.get(key) for key in fields if row.get(key) is not None}
    quality = dict(compact.get("quality") or {})
    if not quality.get("row_mode"):
        if quality.get("execution_ready") is True:
            quality["row_mode"] = "IMMEDIATE"
        elif quality.get("conditional_strategy_ready") is True:
            quality["row_mode"] = "CONDITIONAL"
        elif (
            quality.get("generated_in_current_run") is not True
            or "PRIOR" in str(quality.get("freshness_class") or "").upper()
            or "STALE" in str(quality.get("freshness_class") or "").upper()
            or "HISTORICAL" in str(quality.get("execution_eligibility") or "").upper()
        ):
            quality["row_mode"] = "BLOCKED_STALE"
        else:
            quality["row_mode"] = "MISSING"
    compact["quality"] = quality
    compact["display_priority"] = display_priority
    compact["thesis"] = dict(row["thesis"]) if isinstance(row.get("thesis"), dict) else _market_row_thesis(compact)
    # Consume the engine codes before omitting the raw payload from the packet.
    execution = _market_row_execution({**row, "quality": quality})
    compact["execution"] = execution
    return compact


def _market_row_thesis(row: dict[str, Any]) -> dict[str, Any]:
    """Keep the analysis-time thesis independent from live execution freshness."""

    code = str(row.get("strategy_code") or "RESEARCH").strip().upper()
    stance = {
        "STARTER": "BUY",
        "ADD": "BUY",
        "BUY": "BUY",
        "BUY_NOW": "BUY",
        "BUY_ON_CONFIRMATION": "BUY",
        "HOLD": "HOLD",
        "WAIT": "HOLD",
        "WAIT_CLOSE": "HOLD",
        "WATCH": "RESEARCH",
        "REDUCE": "REDUCE",
        "TRIM": "REDUCE",
        "TAKE_PROFIT": "REDUCE",
        "SELL": "SELL",
        "EXIT": "SELL",
        "STOP_LOSS": "SELL",
        "AVOID": "AVOID",
        "DATA_CHECK": "RESEARCH",
    }.get(code, "RESEARCH")
    entry = str(row.get("execution_condition_ko") or "").strip()
    invalidation = str(row.get("risk_condition_ko") or "").strip()
    reasons = row.get("reason_codes_ko")
    if isinstance(reasons, str):
        rationale = [reasons] if reasons.strip() else []
    elif isinstance(reasons, list):
        rationale = [str(item) for item in reasons if str(item).strip()]
    else:
        rationale = []
    return {
        "stance": stance,
        "strategy_code": code,
        "label_ko": row.get("strategy_ko"),
        "confidence": row.get("confidence"),
        "analysis_asof": row.get("market_data_asof"),
        "rationale": rationale,
        "entry_conditions": [entry] if entry else [],
        "invalidation_conditions": [invalidation] if invalidation else [],
    }


def _market_row_execution(row: dict[str, Any]) -> dict[str, Any]:
    quality = row.get("quality") if isinstance(row.get("quality"), dict) else {}
    row_mode = str(quality.get("row_mode") or "MISSING").upper()
    readiness = {
        "IMMEDIATE": "READY_NOW",
        "CONDITIONAL": "WAIT_FOR_TRIGGER",
        "BLOCKED_STALE": "NEEDS_LIVE_RECHECK",
        "MISSING": "DATA_OUTAGE",
    }.get(row_mode, "NEEDS_LIVE_RECHECK")
    execution = {
        "readiness": readiness,
        "source_row_mode": row_mode,
        "as_of": row.get("market_data_asof"),
        "valid_until": quality.get("row_valid_until"),
        "action_now": row.get("strategy_ko") if readiness == "READY_NOW" else None,
        "action_if_triggered": (
            row.get("strategy_ko") if readiness == "WAIT_FOR_TRIGGER" else None
        ),
        "required_rechecks": [],
        "blockers": [
            str(item)
            for item in (quality.get("provider_blockers") or [])
            if str(item).strip()
        ],
    }
    if isinstance(row.get("execution"), dict):
        execution.update(row["execution"])
    raw = row.get("raw_codes") if isinstance(row.get("raw_codes"), dict) else {}
    if not raw and execution.get("action_contract_source") == "EXECUTION_ENGINE_V1":
        raw = {"decision_now": execution.get("engine_decision_now"),
               "decision_if_triggered": execution.get("engine_decision_if_triggered")}
    if "decision_now" not in raw and "action_ready" not in quality and "action_status" not in quality:
        return execution  # Legacy rows without an engine contract retain their old display contract.
    immediate = {"STARTER_NOW": "신규 매수", "BUY_NOW": "신규 매수", "ADD_NOW": "추가 매수",
                 "REDUCE_NOW": "비중 축소", "EXIT_NOW": "전량 매도", "STOP_LOSS_NOW": "손절 매도"}
    conditional = {"STARTER": "신규 매수", "ADD": "추가 매수", "REDUCE": "비중 축소", "EXIT": "전량 매도"}
    now, later = raw.get("decision_now"), raw.get("decision_if_triggered")
    now = now if isinstance(now, str) and now in {*immediate, "NONE"} else None
    later = later if isinstance(later, str) and later in {*conditional, "NONE"} else None
    execution.update(action_contract_source="EXECUTION_ENGINE_V1", engine_decision_now=now,
                     engine_decision_if_triggered=later, action_now=None, action_if_triggered=None)
    # An earlier validity/market downgrade remains a ceiling. Data row_mode
    # alone never supplies action authority, including on a second compaction.
    if execution.get("readiness") not in {"READY_NOW", "WAIT_FOR_TRIGGER"}:
        return execution
    data_ready = quality.get("data_ready", quality.get("execution_ready")) is True
    if now in immediate:
        if (execution.get("readiness") == "READY_NOW" and row_mode == "IMMEDIATE"
                and data_ready and quality.get("action_ready", True) is True):
            execution.update(readiness="READY_NOW", action_now=immediate[now])
        else:
            execution["readiness"] = "NEEDS_LIVE_RECHECK"
    elif now == "NONE" and later in conditional:
        if row_mode in {"IMMEDIATE", "CONDITIONAL"} and (data_ready or quality.get("conditional_strategy_ready") is True):
            execution.update(readiness="WAIT_FOR_TRIGGER", action_if_triggered=conditional[later])
        else:
            execution["readiness"] = "NEEDS_LIVE_RECHECK"
    elif now == "NONE" and later == "NONE":
        execution["readiness"] = "RESEARCH_ONLY"
    else:
        execution["readiness"] = "NEEDS_LIVE_RECHECK"
    return execution


def build_surface_packet(
    surface: str,
    *,
    archive_dir: Path | None = None,
    youtube_archive_dir: Path | None = None,
    prism_archive_dir: Path | None = None,
    now: datetime | None = None,
    public: bool = False,
    report_context_v1: bool = False,
    expected_producer_run_id: str | None = None,
) -> dict[str, Any]:
    key = _surface(surface)
    if report_context_v1 and key not in MARKET_CONTEXT_CONTRACTS:
        raise ValueError("Report readiness context supports market surfaces only")
    now = now or datetime.now().astimezone()
    roots = resolve_archive_roots(
        archive_dir=archive_dir,
        youtube_archive_dir=youtube_archive_dir,
        prism_archive_dir=prism_archive_dir,
    )
    if key in {"kr", "us"}:
        body = _market_body(key, roots=roots, now=now, public=public, research_readiness=report_context_v1,
                            expected_producer_run_id=expected_producer_run_id)
    elif key == "youtube":
        body = _youtube_body(roots["youtube"], now=now)
    else:
        body = _prism_body(roots["prism"], now=now)
    body["model_provenance"] = _model_provenance(
        key,
        body=body,
        archive_dir=roots["market"],
    )
    return _seal_packet(key, body=body,
                        contract_version=MARKET_CONTEXT_CONTRACTS[key] if report_context_v1 else None)


def _model_provenance(
    surface: str,
    *,
    body: dict[str, Any],
    archive_dir: Path,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "schema": "tradingagents.model-provenance/v1",
        "work_synthesis": _work_synthesis_model_contract(surface),
    }
    if surface in {"kr", "us"}:
        result["market_analysis"] = _market_analysis_model_receipt(
            body,
            archive_dir=archive_dir,
        )
        result["overlay"] = _market_analysis_model_receipt(body, archive_dir=archive_dir, resolve_full=False)
    return result


def _work_synthesis_model_contract(surface: str) -> dict[str, Any]:
    repo_root = Path(__file__).resolve().parents[2]
    manifest = load_json(repo_root / "config" / "chatgpt_work_tasks.json")
    task = next(
        (
            item
            for item in (manifest.get("tasks") or [])
            if isinstance(item, dict) and str(item.get("surface") or "").lower() == surface
        ),
        {},
    )
    return {
        "execution_mode": manifest.get("execution_mode"),
        "requested_model": task.get("model") or manifest.get("model"),
        "requested_reasoning_effort": task.get("reasoning_effort") or manifest.get("reasoning_effort"),
        "task_id": task.get("id"),
        "verification_status": "CONFIGURED_NOT_RUNTIME_VERIFIED",
        "observed_model": None,
        "observed_reasoning_effort": None,
        "note": "The local task contract is verified; the Work host does not expose a signed per-response model receipt.",
    }


def _market_analysis_model_receipt(
    body: dict[str, Any],
    *,
    archive_dir: Path,
    resolve_full: bool = True,
) -> dict[str, Any]:
    current = body.get("current") if isinstance(body.get("current"), dict) else {}
    bundle = current.get("bundle") if isinstance(current.get("bundle"), dict) else {}
    source_run_id = str(
        (current.get("freshness_receipt") or {}).get("analysis_run_id")
        or bundle.get("analysis_source_run_id")
        or bundle.get("run_id")
        or current.get("run_id")
        or ""
    )
    manifest = _manifest_for_run_id(archive_dir, source_run_id)
    if resolve_full:
        manifest = _analysis_manifest(archive_dir, manifest)
    else:
        source_run_id = str(current.get("run_id") or "")
        manifest = _manifest_for_run_id(archive_dir, source_run_id)
        if (manifest.get("settings") or {}).get("run_mode") != "overlay_only":
            manifest = {}
    source_run_id = str(manifest.get("run_id") or source_run_id)
    settings = manifest.get("settings") if isinstance(manifest.get("settings"), dict) else {}
    usage = manifest.get("llm_usage") if isinstance(manifest.get("llm_usage"), dict) else {}
    by_model = usage.get("by_model") if isinstance(usage.get("by_model"), dict) else {}
    observed_models: dict[str, Any] = {}
    for model, metrics in by_model.items():
        if not str(model).strip() or not isinstance(metrics, dict):
            continue
        observed_models[str(model)] = {
            key: metrics.get(key)
            for key in ("calls", "input_tokens", "output_tokens", "total_tokens")
            if metrics.get(key) is not None
        }
    calls = int(usage.get("calls") or 0)
    runtime_observed = bool(calls > 0 and observed_models)
    return {
        "source_run_id": source_run_id or None,
        "provider": settings.get("provider"),
        "requested_models": {
            role: settings.get(field)
            for role, field in (
                ("quick", "quick_model"),
                ("deep", "deep_model"),
                ("output", "output_model"),
                ("writer", "writer_model"),
                ("judge", "judge_model"),
            )
            if settings.get(field)
        },
        "requested_reasoning_effort": {
            role: settings.get(field)
            for role, field in (
                ("default", "codex_reasoning_effort"),
                ("quick", "codex_quick_reasoning_effort"),
                ("deep", "codex_deep_reasoning_effort"),
                ("output", "codex_output_reasoning_effort"),
                ("writer", "codex_writer_reasoning_effort"),
                ("judge", "codex_judge_reasoning_effort"),
            )
            if settings.get(field)
        },
        "verification_status": "RUNTIME_USAGE_OBSERVED" if runtime_observed else "CONFIGURED_ONLY",
        "observed_calls": calls,
        "observed_models": observed_models,
        "usage_available": runtime_observed,
    }


def _manifest_for_run_id(archive_dir: Path, run_id: str) -> dict[str, Any]:
    if not run_id or Path(run_id).name != run_id or any(char in run_id for char in "/*?[]\\"):
        return {}
    runs_root = Path(archive_dir) / "runs"
    for candidate in runs_root.glob(f"*/{run_id}/run.json"):
        manifest = load_json(candidate)
        if str(manifest.get("run_id") or candidate.parent.name) == run_id:
            return manifest
    return {}


def _analysis_manifest(archive_dir: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Follow the explicit overlay ancestry, never a last-ready substitute."""
    current = manifest
    visited: set[str] = set()
    market = str((manifest.get("settings") or {}).get("market") or "").lower()
    for _ in range(100):
        run_id = str(current.get("run_id") or "")
        if not run_id or run_id in visited:
            return {}
        visited.add(run_id)
        if str((current.get("settings") or {}).get("market") or "").lower() != market:
            return {}
        parent = str(current.get("overlay_source_run_id") or "")
        if not parent:
            return current if (current.get("settings") or {}).get("run_mode", "full") == "full" else {}
        current = _manifest_for_run_id(archive_dir, parent)
    return {}


def _attach_analysis_theses(
    bundle: dict[str, Any], manifest: dict[str, Any], analysis_manifest: dict[str, Any],
) -> None:
    """Recover research only from decisions carried by this exact producer."""
    summaries = {_market_ticker_identity(item.get("ticker")): item
                 for item in manifest.get("tickers", []) if isinstance(item, dict)}
    originals = {_market_ticker_identity(item.get("ticker")): item
                 for item in analysis_manifest.get("tickers", []) if isinstance(item, dict)}
    for row in bundle.get("strategy_table", []):
        summary = summaries.get(_market_ticker_identity(row.get("ticker")), {})
        original = originals.get(_market_ticker_identity(row.get("ticker")), {})
        decision = summary.get("decision")
        if isinstance(decision, str):
            try:
                decision = json.loads(decision)
            except ValueError:
                continue
        if not isinstance(decision, dict):
            continue
        rating = str(decision.get("rating") or "").upper()
        stance = {"OVERWEIGHT": "BUY", "UNDERWEIGHT": "REDUCE", "NO_TRADE": "AVOID"}.get(rating, rating)
        if stance not in {"BUY", "HOLD", "REDUCE", "SELL", "AVOID", "RESEARCH"}:
            continue
        conditional = str(decision.get("conditional_entry_action") or "NONE").upper()
        # A conditional entry is a research plan, never a live order approval.
        # Do not let DATA_CHECK or a legacy WAIT/HOLD erase that plan.
        if stance == "HOLD" and conditional in {"STARTER", "ADD"}:
            stance = "BUY"
        decision_hash = sha256_text(canonical_json(decision))
        row["thesis"] = {
            "stance": stance,
            "rating": rating,
            "portfolio_stance": decision.get("portfolio_stance"),
            "entry_action": decision.get("entry_action"),
            "conditional_entry_action": conditional,
            "conditional_entry_valid_until": decision.get("conditional_entry_valid_until"),
            "execution_levels": decision.get("execution_levels"),
            "risk_action": decision.get("risk_action"),
            "risk_action_reason": decision.get("risk_action_reason"),
            "risk_action_level": decision.get("risk_action_level"),
            "catalysts": decision.get("catalysts"),
            "risk_limits": decision.get("risk_limits"),
            "profit_taking_plan": decision.get("profit_taking_plan"),
            "data_coverage": decision.get("data_coverage"),
            "source_coverage": _source_coverage(original or summary),
            "decision_asof": original.get("analysis_date") or summary.get("analysis_date"),
            "price_reference_date": summary.get("trade_date"),
            "point_in_time_verified": False,
            "stance_basis": "CONDITIONAL_ENTRY" if stance == "BUY" and rating == "HOLD" else "ANALYSIS_RATING",
            "decision_sha256": decision_hash,
            "analysis_run_id": analysis_manifest.get("run_id"),
            "confidence": decision.get("confidence"),
            # Overlay summaries rewrite their own finish time. Only the
            # matching original decision can supply a research timestamp.
            "analysis_asof": original.get("finished_at") if original.get("decision") == summary.get("decision") else None,
            "analysis_trade_date": summary.get("trade_date"),
            "source": "current_manifest_decision",
            "rationale": [decision["entry_logic"]] if decision.get("entry_logic") else [],
            # Watchlist triggers also contain downside exits and data checks.
            # The trader's complete entry logic is the actual entry contract.
            "entry_conditions": ([decision["entry_logic"]] if decision.get("entry_logic")
                                 else list(decision.get("watchlist_triggers") or [])),
            "observation_conditions": list(decision.get("watchlist_triggers") or []),
            "invalidation_conditions": list(decision.get("invalidators") or []),
            "invalidation_action": decision.get("exit_logic"),
            "horizon": decision.get("time_horizon"),
            "position_sizing": decision.get("position_sizing"),
        }
        # Repair legacy wording from structured levels before it reaches Work.
        from tradingagents.execution.risk_trigger import risk_condition_text
        from tradingagents.presentation import present_account_action
        level = decision.get("risk_action_level")
        if isinstance(level, dict):
            text = risk_condition_text(str(decision.get("risk_action") or ""), level,
                                       present_account_action(str(decision.get("risk_action") or "")))
            if text:
                row["risk_condition_ko"] = text


def _source_coverage(summary: dict[str, Any]) -> dict[str, Any]:
    """Expose collection quality separately from successful model completion."""
    events = (summary.get("tool_telemetry") or {}).get("events") or []
    result = {}
    for method in ("get_disclosures", "get_macro_indicators", "get_social_sentiment"):
        calls = [item for item in events if item.get("method") == method]
        statuses = sorted({str(item.get("status") or "unverified").upper() for item in calls})
        result[method] = {
            "status": ("NOT_COLLECTED" if not calls else "OBSERVED" if "SUCCESS" in statuses
                       else "VERIFIED_ZERO" if "VERIFIED_ZERO" in statuses
                       else "UNMAPPED_INSTRUMENT" if "UNMAPPED" in statuses
                       else "PARTIAL_WINDOW" if "PARTIAL_WINDOW" in statuses else "UNAVAILABLE"),
            "vendor_statuses": statuses,
            "vendors": sorted({str(item.get("vendor") or "") for item in calls}),
            "fallback_calls": sum(bool(item.get("fallback")) for item in calls),
            "missing_configuration": any("not set" in str(item.get("note") or "") for item in calls),
        }
        if method == "get_social_sentiment" and calls:
            result[method]["source_type"] = "NEWS_DERIVED" if all(item.get("vendor") in {"naver", "yfinance"} for item in calls) else "PROVIDER_REPORTED"
    return result


def resolve_archive_roots(
    *,
    archive_dir: Path | None = None,
    youtube_archive_dir: Path | None = None,
    prism_archive_dir: Path | None = None,
) -> dict[str, Path]:
    explicit_primary = archive_dir is not None
    primary = Path(
        archive_dir
        or os.getenv("TRADINGAGENTS_ARCHIVE_DIR", "").strip()
        or _first_existing(Path("C:/TradingAgentsData/archive"), Path(".runtime/tradingagents-archive"))
    )
    youtube = Path(
        youtube_archive_dir
        or os.getenv("TRADINGAGENTS_YOUTUBE_ARCHIVE_DIR", "").strip()
        or (
            primary / "youtube-archive"
            if explicit_primary
            else _first_existing(primary / "youtube-archive", Path(".runtime/youtube-archive"))
        )
    )
    prism = Path(
        prism_archive_dir
        or os.getenv("TRADINGAGENTS_PRISM_TELEGRAM_ARCHIVE_DIR", "").strip()
        or (
            primary / "prism-telegram-archive"
            if explicit_primary
            else _first_existing(Path("C:/TradingAgentsData/prism-telegram-archive"), primary / "prism-telegram-archive", Path(".runtime/prism-telegram-archive"))
        )
    )
    return {"market": primary, "youtube": youtube, "prism": prism}


def _revision_membership(archive: Path, manifest: dict[str, Any], *, now: datetime) -> dict[str, Any]:
    """Recover frozen membership, never current account or coverage authority."""
    if not manifest.get("research_refresh"):
        return {}
    from tradingagents.scheduled.research_refresh import root_baseline, verified_revision

    market = (manifest.get("settings") or {}).get("market")
    if not verified_revision(archive, manifest, market=market, now=now):
        return {}
    plan = manifest["research_refresh"]["plan"]
    parent = _manifest_for_run_id(archive, plan["parent_run_id"])
    active = parent.get("active_universe") or {}
    if not isinstance(active, dict) or "expected_watchlist_tickers" not in active:
        parent = root_baseline(archive, parent)
        active = parent.get("active_universe") or {}
    if not isinstance(active, dict) or "expected_watchlist_tickers" not in active:
        return {}
    return {key: active[key] for key in (
        "expected_holding_tickers", "expected_watchlist_tickers", "scanner_candidates",
    ) if key in active} | {"source_run_id": parent["run_id"]}


def _market_body(surface: str, *, roots: dict[str, Path], now: datetime, public: bool,
                 research_readiness: bool = False, expected_producer_run_id: str | None = None) -> dict[str, Any]:
    sources = (_market_sources(roots["market"], surface, expected_producer_run_id=expected_producer_run_id, now=now)
               if expected_producer_run_id else _market_sources(roots["market"], surface))
    if not sources:
        return {
            "kind": "market",
            "market": surface.upper(),
            "source_health": "MISSING",
            "report_mode": "RESEARCH",
            "current": {},
            "last_ready": {},
            "supporting_context": _supporting_context(
                roots,
                now=now,
                market=surface,
            ),
            "guardrails": _market_guardrails(surface, {}, now=now),
        }
    current = sources[0]
    analysis_manifest = _analysis_manifest(roots["market"], current["manifest"])
    from tradingagents.scheduled.attempts import latest_full_attempt
    latest_attempt = latest_full_attempt(roots["market"], surface, now=now)
    freshness_receipt = source_freshness_receipt(
        current["manifest"], current["bundle"], now=now,
        analysis_manifest=analysis_manifest, public=public,
    )
    _attach_analysis_theses(current["bundle"], current["manifest"], analysis_manifest)
    ready = next(
        (
            item
            for item in sources
            if bool(((item.get("bundle") or {}).get("quality") or {}).get("decision_ready"))
        ),
        None,
    )
    active_universe = (
        current["manifest"].get("active_universe")
        if isinstance(current["manifest"].get("active_universe"), dict)
        else {}
    )
    membership = {}
    if "expected_watchlist_tickers" not in active_universe:
        membership = _revision_membership(roots["market"], current["manifest"], now=now)
        if membership:
            active_universe = membership
            holdings = {_market_ticker_identity(t) for t in membership.get("expected_holding_tickers", [])}
            for row in current["bundle"].get("strategy_table", []):
                row["is_held"] = _market_ticker_identity(row.get("ticker")) in holdings
    has_public_universe_contract = (
        "expected_watchlist_tickers" in active_universe
        or "scanner_candidates" in active_universe
    )
    public_tickers = (
        [
            *(active_universe.get("expected_watchlist_tickers") or []),
            *(active_universe.get("scanner_candidates") or []),
        ]
        if has_public_universe_contract
        else []
    )
    # Stamp freshness on the source rows before selecting the public/private
    # projection. Public compaction deliberately removes the generated
    # execution object; applying freshness afterwards would recreate private
    # action fields inside a Pages recovery packet.
    _apply_market_row_validity(current["bundle"], now=now,
                               max_age=source_execution_max_age(current["manifest"]))
    bundle = (
        _compact_public_market_bundle(current["bundle"], allowed_tickers=public_tickers)
        if public
        else compact_decision_bundle(
            current["bundle"],
            required_watchlist_tickers=active_universe.get("expected_watchlist_tickers") or [],
        )
    )
    if public:
        visible = {_market_ticker_identity(row.get("ticker")) for row in bundle.get("strategy_table", [])}
        freshness_receipt["research_market_data_receipts"] = [
            row for row in freshness_receipt.get("research_market_data_receipts", [])
            if _market_ticker_identity(row.get("ticker")) in visible
        ]
    current_payload: dict[str, Any] = {
        "run_id": current["manifest"].get("run_id"),
        "started_at": current["manifest"].get("started_at"),
        "run_mode": ((current["manifest"].get("settings") or {}).get("run_mode")),
        "freshness_receipt": freshness_receipt,
        "latest_attempt": latest_attempt,
        "latest_completed_analysis": {
            "run_id": analysis_manifest.get("run_id"),
            "status": analysis_manifest.get("status"),
            "finished_at": analysis_manifest.get("finished_at"),
        },
        "analysis_receipt": {
            "analysis_run_id": analysis_manifest.get("run_id"),
            "decisions": {
                str(row.get("ticker")): (row.get("thesis") or {}).get("decision_sha256")
                for row in bundle.get("strategy_table", [])
                if (row.get("thesis") or {}).get("decision_sha256")
            },
        },
        "bundle": bundle,
        "universe_coverage": _market_universe_coverage(
            current["manifest"],
            public=public,
        ),
    }
    # Coverage and quote freshness cannot establish original research evidence.
    # Include the existing hash-bound assessor in default investor packets too.
    from .market_report_context import research_receipts
    current_payload["research_readiness"] = research_receipts(
        roots["market"], analysis_manifest, bundle.get("strategy_table", []), market=surface, now=now)
    if analysis_manifest.get("research_recovery"):
        recovery = analysis_manifest["research_recovery"]
        # Public recovery packets must not reveal account-only ticker membership.
        current_payload["analysis_receipt"]["research_recovery"] = (
            {key: recovery.get(key) for key in ("schema", "source_run_id", "source_manifest_sha256", "source_status", "usage_scope")}
            if public else recovery
        )
    if not public:
        if membership:
            current_payload["universe_membership_reference"] = {
                "source_run_id": membership["source_run_id"],
                "status": "REFERENCE_ONLY",
                "current_account_verified": False,
            }
        private_overlay = _local_private_overlay(current["run_dir"], current["manifest"], bundle)
        if private_overlay:
            current_payload["private_portfolio_overlay"] = private_overlay
    last_ready = {}
    if ready:
        last_ready = {
            "run_id": ready["manifest"].get("run_id"),
            "started_at": ready["manifest"].get("started_at"),
            "same_as_current": ready["manifest"].get("run_id") == current["manifest"].get("run_id"),
            "same_session": _session_id(surface, ready["bundle"]) == _session_id(surface, current["bundle"]),
            "reference_only": ready["manifest"].get("run_id") != current["manifest"].get("run_id"),
        }
    quality = bundle.get("quality") or {}
    mode = str(quality.get("report_mode") or _market_report_mode(bundle)).upper()
    guardrails = _market_guardrails(surface, bundle, now=now,
                                   max_age=source_execution_max_age(current["manifest"]))
    market_tickers = [
        row.get("ticker")
        for row in (bundle.get("strategy_table") or [])
        if isinstance(row, dict) and row.get("ticker")
    ]
    manifest_status = str(current["manifest"].get("status") or "unknown").strip().lower()
    if freshness_receipt["market_data_status"] in {"MISSING", "INVALID"}:
        source_health = "UNVERIFIED"
    elif guardrails.get("expired_at_build") is True or freshness_receipt["market_data_status"] == "STALE":
        source_health = "STALE"
    elif manifest_status == "success":
        source_health = "OK"
    elif manifest_status in {"failed", "failure", "error"}:
        source_health = "FAILED"
    elif manifest_status in {"partial", "partial_failure", "degraded"}:
        source_health = "DEGRADED"
    else:
        source_health = "UNVERIFIED"
    return {
        "kind": "market",
        "market": surface.upper(),
        "session_id": _session_id(surface, current["bundle"]),
        "source_health": source_health,
        "source": {
            "run_id": current["manifest"].get("run_id"),
            "last_run_at": current["manifest"].get("finished_at") or current["manifest"].get("started_at"),
            "status": current["manifest"].get("status"),
        },
        "report_mode": mode,
        "current": current_payload,
        "last_ready": last_ready,
        "supporting_context": _supporting_context(
            roots,
            now=now,
            market=surface,
            tickers=market_tickers,
        ),
        "guardrails": guardrails,
    }


def _market_universe_coverage(manifest: dict[str, Any], *, public: bool) -> dict[str, Any]:
    """Summarize whether the required holdings/watchlist universe was actually analyzed.

    The local Work packet keeps exact missing symbols so the report can name gaps.
    Public recovery packets expose counts only; an out-of-watchlist holding must
    never become discoverable from Pages metadata.
    """

    active = manifest.get("active_universe") if isinstance(manifest.get("active_universe"), dict) else {}
    coverage = active.get("coverage") if isinstance(active.get("coverage"), dict) else {}
    summary = manifest.get("summary") if isinstance(manifest.get("summary"), dict) else {}
    tickers = [item for item in (manifest.get("tickers") or []) if isinstance(item, dict)]
    failed_tickers = [
        str(item.get("ticker") or "").strip().upper()
        for item in tickers
        if str(item.get("ticker") or "").strip()
        and str(item.get("status") or "").strip().lower() != "success"
    ]
    missing_holdings = [
        str(item).strip().upper()
        for item in (active.get("missing_holding_tickers") or [])
        if str(item).strip()
    ]
    missing_watchlist = [
        str(item).strip().upper()
        for item in (active.get("missing_watchlist_tickers") or [])
        if str(item).strip()
    ]
    missing_analysis = [
        str(item).strip().upper()
        for item in (active.get("missing_analysis_tickers") or [])
        if str(item).strip()
    ]
    total = int(summary.get("total_tickers") or len(tickers))
    successful = int(
        summary.get("successful_tickers")
        or sum(str(item.get("status") or "").strip().lower() == "success" for item in tickers)
    )
    failed = int(summary.get("failed_tickers") or len(failed_tickers))
    mode = str(active.get("ticker_universe_mode") or "").strip().lower()
    snapshot_status = str(active.get("account_snapshot_status") or "").strip().lower()
    expected_analysis_count = int(coverage.get("analysis_expected_count") or 0)
    has_contract = bool(
        coverage
        and "complete" in coverage
        and "selection_complete" in coverage
        and "analysis_complete" in coverage
        and "analysis_expected_count" in coverage
    )
    account_required = mode in {"config_plus_account", "account_only"}
    account_ready = not account_required or snapshot_status == "loaded"
    complete = bool(
        has_contract
        and coverage.get("complete") is True
        and coverage.get("selection_complete") is True
        and coverage.get("analysis_complete") is True
        and account_ready
        and not missing_holdings
        and not missing_watchlist
        and not missing_analysis
        and failed == 0
        and expected_analysis_count > 0
        and total == expected_analysis_count
        and successful == expected_analysis_count
    )
    status = "COMPLETE" if complete else "INCOMPLETE" if has_contract else "UNVERIFIED"
    payload: dict[str, Any] = {
        "status": status,
        "complete": complete,
        "source_run_id": manifest.get("run_id"),
        "ticker_universe_mode": mode or None,
        "account_snapshot_status": snapshot_status or "unverified",
        "expected_holding_count": int(
            coverage.get("holding_expected_count")
            or active.get("account_holding_count")
            or len(active.get("expected_holding_tickers") or [])
        ),
        "missing_holding_count": len(missing_holdings),
        "expected_watchlist_count": int(
            coverage.get("watchlist_expected_count")
            or len(active.get("expected_watchlist_tickers") or [])
        ),
        "missing_watchlist_count": len(missing_watchlist),
        "expected_analysis_count": expected_analysis_count,
        "missing_analysis_count": len(missing_analysis),
        "analysis_total_count": total,
        "analysis_successful_count": successful,
        "analysis_failed_count": failed,
    }
    if public:
        for key in (
            "account_snapshot_status",
            "expected_holding_count",
            "missing_holding_count",
            "analysis_total_count",
            "analysis_successful_count",
            "analysis_failed_count",
            "expected_analysis_count",
            "missing_analysis_count",
        ):
            payload.pop(key, None)
        payload["portfolio_coverage_details_omitted"] = True
    else:
        from tradingagents.scheduled.failure_diagnostics import sanitize_failure_diagnostics
        payload.update(
            {
                "missing_holding_tickers": missing_holdings,
                "missing_watchlist_tickers": missing_watchlist,
                "missing_analysis_tickers": missing_analysis,
                "failed_tickers": failed_tickers,
                "analysis_failures": [
                    {"ticker": item.get("ticker"),
                     **sanitize_failure_diagnostics(item.get("failure_diagnostics"))}
                    for item in tickers if item.get("status") == "failed"
                ],
            }
        )
    return payload


def _compact_public_market_bundle(
    bundle: dict[str, Any],
    *,
    allowed_tickers: list[Any],
    max_candidates: int | None = None,
) -> dict[str, Any]:
    """Build a recovery packet without publishing portfolio membership or actions."""

    if not bundle:
        return {}
    from tradingagents.scheduled.mobile_site import sanitize_public_decision_bundle

    sanitized = sanitize_public_decision_bundle(
        bundle,
        max_candidates=max_candidates,
        allowed_tickers=allowed_tickers,
    )
    rows = [
        row
        for row in (sanitized.get("strategy_table") or [])
        if isinstance(row, dict)
    ]
    compact_rows = []
    for index, row in enumerate(rows, start=1):
        compact = _compact_market_row(row, index)
        for key in (
            "is_held",
            "portfolio_priority",
            "strategy_code",
            "strategy_ko",
            "execution_condition_ko",
            "risk_condition_ko",
            "decision_state_ko",
            "execution_timing_ko",
            "thesis",
            "execution",
        ):
            compact.pop(key, None)
        quality = compact.get("quality") if isinstance(compact.get("quality"), dict) else {}
        compact["quality"] = {
            key: quality.get(key)
            for key in (
                "row_mode",
                "execution_ready",
                "data_ready",
                "action_ready",
                "action_status",
                "conditional_strategy_ready",
                "current_execution_promotion",
                "generated_in_current_run",
                "freshness_class",
                "execution_eligibility",
                "data_status",
                "provider_status",
                "row_valid_until",
                "expired_at_build",
            )
            if quality.get(key) is not None
        }
        compact_rows.append(compact)
    quality = sanitized.get("quality") if isinstance(sanitized.get("quality"), dict) else {}
    public_quality = {
        key: quality.get(key)
        for key in (
            "report_mode",
            "decision_ready",
            "conditional_strategy_ready",
            "quality_label_ko",
            "fresh_row_ratio",
            "conditional_row_ratio",
        )
        if quality.get(key) is not None
    }
    public_quality["portfolio_membership_omitted"] = True
    return {
        key: sanitized.get(key)
        for key in (
            "artifact_type",
            "version",
            "run_id",
            "market",
            "generated_at",
            "analysis_source_run_id",
            "execution_source_run_id",
            "checkpoint",
            "checkpoint_timezone",
        )
        if sanitized.get(key) is not None
    } | {
        "quality": public_quality,
        "strategy_table": compact_rows,
        "benchmark_context": {},
        "transmission_scope": {
            "public_recovery_only": True,
            "portfolio_membership_omitted": True,
            "transmitted_research_candidate_count": len(compact_rows),
            "raw_codes_omitted": True,
        },
    }


def _apply_market_row_validity(bundle: dict[str, Any], *, now: datetime,
                               max_age: timedelta = MAX_EXECUTION_AGE) -> None:
    current_now = now.astimezone()
    for row in bundle.get("strategy_table") or []:
        if not isinstance(row, dict):
            continue
        quality = row.get("quality") if isinstance(row.get("quality"), dict) else {}
        parsed = aware_datetime(row.get("market_data_asof"))
        valid_until = parsed + min(max_age, MAX_EXECUTION_AGE) if parsed else None
        invalid = parsed is None or parsed > current_now or max_age <= timedelta(0)
        original_execution = row.get("execution") if isinstance(row.get("execution"), dict) else {}
        for container, key in ((quality, "row_valid_until"), (original_execution, "valid_until")):
            if key not in container:
                continue
            declared = aware_datetime(container[key])
            if declared is None:
                invalid = True
                valid_until = None
                break
            if valid_until is not None:
                valid_until = min(valid_until, declared)
        expired = bool(valid_until and valid_until <= current_now.astimezone(valid_until.tzinfo))
        quality["row_valid_until"] = valid_until.isoformat() if valid_until else None
        quality["expired_at_build"] = expired
        execution = (
            dict(row.get("execution"))
            if isinstance(row.get("execution"), dict)
            else _market_row_execution(row)
        )
        execution["as_of"] = row.get("market_data_asof")
        execution["valid_until"] = quality["row_valid_until"]
        thesis = row.get("thesis")
        conflicts = explicit_price_range_conflicts(thesis) if isinstance(thesis, dict) else []
        if conflicts:
            quality["structured_price_range_conflicts"] = conflicts
        if invalid or expired or conflicts:
            if not isinstance(row.get("thesis"), dict):
                row["thesis"] = _market_row_thesis(row)
            quality.setdefault("source_row_mode", quality.get("row_mode"))
            quality.setdefault("source_execution_promotion", quality.get("current_execution_promotion"))
            quality["row_mode"] = "BLOCKED_STALE"
            quality["execution_ready"] = False
            quality["data_ready"] = False
            quality["action_ready"] = False
            quality["action_status"] = "DATA_RECHECK_REQUIRED"
            quality["conditional_strategy_ready"] = False
            quality["current_execution_promotion"] = "BLOCKED"
            # Keep the research thesis intact, but do not leave an actionable
            # BUY_NOW/READY label next to execution_ready=false in JSON readers.
            row.setdefault("reference_strategy", {
                key: row.get(key) for key in
                ("strategy_code", "strategy_ko", "decision_state_ko", "market_data_asof")
            })
            row["strategy_code"] = "DATA_CHECK"
            row["strategy_ko"] = "데이터 확인 전 대기"
            row["decision_state_ko"] = "데이터 확인 전 대기"
            row["data_status_ko"] = "구조화 가격 구간 재확인 필요" if conflicts else "시세 시각 확인 필요" if invalid else "시세 유효기간 만료"
            blockers = [str(item) for item in (quality.get("provider_blockers") or []) if str(item)]
            reasons = (["work_packet_row_invalid_timestamp"] if invalid else ["work_packet_row_expired"] if expired else [])
            if conflicts:
                reasons.append("structured_price_range_conflict")
            quality["provider_blockers"] = list(dict.fromkeys([*blockers, *reasons]))
            execution.setdefault("source_readiness", execution.get("readiness"))
            execution["readiness"] = "NEEDS_LIVE_RECHECK"
            execution["action_now"] = None
            execution["action_if_triggered"] = None
            execution["blockers"] = list(
                dict.fromkeys([*(execution.get("blockers") or []), *reasons])
            )
            execution["required_rechecks"] = list(
                dict.fromkeys(
                    [
                        *(execution.get("required_rechecks") or []),
                        *(["실시간 시세와 주문 가능 상태 재확인"] if invalid or expired else []),
                        *(f"명시 가격 구간과 구조화 low/high 불일치 재확인: {conflict}" for conflict in conflicts),
                    ]
                )
            )
        row["quality"] = quality
        row["execution"] = execution
    rows = [row for row in bundle.get("strategy_table", []) if isinstance(row, dict)]
    bundle_quality = bundle.get("quality") or {}
    if any((row.get("quality") or {}).get("expired_at_build") or (row.get("quality") or {}).get("structured_price_range_conflicts") or "work_packet_row_invalid_timestamp" in ((row.get("quality") or {}).get("provider_blockers") or []) for row in rows):
        bundle_quality["decision_ready"] = False
        bundle_quality["conditional_strategy_ready"] = False
        bundle_quality["report_mode"] = _market_report_mode(bundle)
        bundle["quality"] = bundle_quality


def _guarded_current_source(archive_dir: Path, market: str, run_id: str, now: datetime,
                            *, allow_non_executable: bool = False) -> dict[str, Any] | None:
    """Use only the exact terminal producer acknowledged by the live pointer.

    This shortcut is for guarded fresh-input preparation. It has no cache and
    retains full canonical reads. An explicitly non-executable current bundle
    can be read without discovering historical references when requested. This
    does not change its quality, row gates, or subsequent freshness validation.
    """
    if not run_id or Path(run_id).name != run_id or any(c in run_id for c in "/*?[]\\") or now.utcoffset() is None:
        return None
    archive = Path(archive_dir).resolve()
    pointer = load_json(archive / 'latest-run.json')
    settings = pointer.get('settings')
    if (pointer.get('run_id') != run_id or not isinstance(settings, dict)
            or str(settings.get('market') or '').lower() != market):
        return None
    run_dir = (archive / 'runs' / run_id[:4] / run_id).resolve()
    if not run_dir.is_relative_to(archive / 'runs'):
        return None
    manifest = load_json(run_dir / 'run.json')
    attempt = load_json(run_dir / 'attempt.json')
    started, finished = aware_datetime(manifest.get('started_at')), aware_datetime(manifest.get('finished_at'))
    ended = aware_datetime(attempt.get('finished_at'))
    if (manifest != pointer or manifest.get('status') != 'success' or started is None or finished is None
            or not started <= finished <= now or attempt.get('run_id') != run_id or attempt.get('status') != 'SUCCESS'
            or str(attempt.get('market') or '').lower() != market
            or attempt.get('run_mode') != (settings.get('run_mode') or 'full')
            or aware_datetime(attempt.get('started_at')) != started or ended is None or not finished <= ended <= now):
        return None
    artifact = ((manifest.get('decision_bundle') or {}).get('artifacts') or {}).get('decision_bundle_v2_json')
    bundle = load_json(_safe_artifact(run_dir, artifact) if artifact else run_dir / 'decision_bundle_v2.json')
    readiness = (bundle.get('quality') or {}).get('decision_ready')
    if (bundle.get('run_id') != run_id or str(bundle.get('market') or '').lower() != market
            or not (readiness is True or (allow_non_executable and readiness is False))
            or load_json(archive / 'latest-run.json') != pointer):
        return None
    return {'manifest': manifest, 'bundle': bundle, 'run_dir': run_dir}


_RUN_CLOCKS: dict[str, Any] = {"depth": 0, "index": {}}
_RUN_CLOCKS_LOCK = threading.Lock()


@contextmanager
def run_clock_index_scope():
    """Share one scan of every ``run.json`` clock across all builders of a single site build.

    Each Work and mobile surface otherwise re-reads every archived manifest to find its newest ready run.
    Inside the scope the scan happens once per archive; the candidate manifest is still re-read and checked
    against the indexed clock, so a run changed after the scan fails loudly instead of being trusted.
    """
    with _RUN_CLOCKS_LOCK:
        _RUN_CLOCKS["depth"] += 1
    try:
        yield
    finally:
        with _RUN_CLOCKS_LOCK:
            _RUN_CLOCKS["depth"] -= 1
            if _RUN_CLOCKS["depth"] == 0:
                _RUN_CLOCKS["index"] = {}


def _scan_run_clocks(runs_root: Path) -> list[tuple[str, float, Path]]:
    candidates = list(runs_root.glob("*/*/run.json"))
    if not candidates:
        candidates = list(runs_root.rglob("run.json"))

    def source_clock(path):
        manifest = load_json(path)
        configured_market = str(((manifest.get("settings") or {}).get("market") or manifest.get("market") or "")).lower()
        return (configured_market, _timestamp(manifest.get("started_at")) or 0, path)

    clocks: list[tuple[str, float, Path]] = []
    remaining = iter(candidates)
    # Two readers overlap disk latency without exceeding the existing bounded
    # expanded-manifest retention. Only clock/path pairs leave the workers.
    with ThreadPoolExecutor(max_workers=2) as pool:
        while batch := list(islice(remaining, 8)):
            clocks.extend(pool.map(source_clock, batch))
    return clocks


def _run_clocks(runs_root: Path) -> list[tuple[str, float, Path]]:
    with _RUN_CLOCKS_LOCK:
        shared = _RUN_CLOCKS["depth"] > 0
        cached = _RUN_CLOCKS["index"].get(str(runs_root)) if shared else None
    if cached is not None:
        return cached
    clocks = _scan_run_clocks(runs_root)
    if shared:
        with _RUN_CLOCKS_LOCK:
            if _RUN_CLOCKS["depth"] > 0:
                _RUN_CLOCKS["index"][str(runs_root)] = clocks
    return clocks


def _market_sources(archive_dir: Path, market: str, *, expected_producer_run_id: str | None = None,
                    now: datetime | None = None) -> list[dict[str, Any]]:
    if expected_producer_run_id and now is not None:
        current = _guarded_current_source(archive_dir, market, expected_producer_run_id, now,
                                          allow_non_executable=True)
        if current is not None:
            return [current]
    sources: list[dict[str, Any]] = []
    runs_root = Path(archive_dir) / "runs"
    if not runs_root.exists():
        return sources
    # File modification time changes on restore/republish. Select by producer
    # clock before looking for the first ready bundle, across both markets.
    # Index only producer clocks, not every expanded manifest. The archive can
    # contain gigabytes of repeated ticker research across minute overlays.
    manifests = [(clock, path) for configured, clock, path in _run_clocks(runs_root) if configured == market]
    manifests.sort(key=lambda item: item[0], reverse=True)
    for started_at, manifest_path in manifests:
        manifest = load_json(manifest_path)
        configured_market = str(((manifest.get("settings") or {}).get("market") or manifest.get("market") or "")).lower()
        if configured_market != market or (_timestamp(manifest.get("started_at")) or 0) != started_at:
            raise ValueError("Market source changed during discovery")
        run_dir = manifest_path.parent
        artifact = ((manifest.get("decision_bundle") or {}).get("artifacts") or {}).get("decision_bundle_v2_json")
        bundle_path = _safe_artifact(run_dir, artifact) if artifact else run_dir / "decision_bundle_v2.json"
        bundle = load_json(bundle_path)
        if not bundle:
            continue
        ready = bool((bundle.get("quality") or {}).get("decision_ready"))
        if not sources or ready:
            sources.append({"manifest": manifest, "bundle": bundle, "run_dir": run_dir})
        if ready:
            break
    return sources


def _local_private_overlay(run_dir: Path, manifest: dict[str, Any], bundle: dict[str, Any]) -> dict[str, Any]:
    artifacts = ((manifest.get("portfolio") or {}).get("artifacts") or {})
    report = load_json(_safe_artifact(run_dir, artifacts.get("portfolio_report_json")))
    selected = {str(row.get("ticker") or "").upper(): row for row in (bundle.get("strategy_table") or [])}
    actions = []
    for action in report.get("actions") or []:
        if not isinstance(action, dict):
            continue
        ticker = str(action.get("canonical_ticker") or action.get("ticker") or "").upper()
        if ticker not in selected:
            continue
        compact_action = {
            key: action.get(key)
            for key in (
                    "canonical_ticker",
                    "confidence",
                    "action_now",
                    "delta_krw_now",
                    "target_weight_now",
                    "action_if_triggered",
                    "delta_krw_if_triggered",
                    "target_weight_if_triggered",
                    "strategy_state",
                    "execution_feasibility_now",
                    "portfolio_relative_action",
                    "risk_action",
                    "risk_action_level",
                    "sell_side_category",
                    "sell_intent",
                    "sell_size_plan",
                    "position_metrics",
                    "profit_taking_plan",
                    "trigger_conditions",
                    "rationale",
                    "invalidators",
                    "reason_codes",
                    "gate_reasons",
            )
            if action.get(key) is not None
        }
        external_signals = [
            _compact_private_external_signal(signal)
            for signal in (action.get("external_signals") or [])
            if isinstance(signal, dict)
        ]
        if external_signals:
            compact_action["external_signals"] = external_signals
        conditions = compact_action.get("trigger_conditions")
        if isinstance(conditions, list):
            # Portfolio conditions repeat the same full research plans already
            # present in this ticker's thesis. Reference exact strings only;
            # retain unique conditions, all gates, sizing and the full thesis.
            shared = _thesis_text_references(selected[ticker].get("thesis") or {})
            compact_action["trigger_conditions"] = [
                {"thesis_ref": shared[item]} if isinstance(item, str) and item in shared else item
                for item in conditions
            ]
        if "structured_price_range_conflict" in ((selected[ticker].get("execution") or {}).get("blockers") or []):
            # Retain the exact archived allocation as a reference, while the
            # second action table follows the same row execution gate as Work.
            compact_action["reference_plan"] = {
                key: compact_action[key] for key in (
                    "action_now", "action_if_triggered", "delta_krw_now", "delta_krw_if_triggered",
                    "target_weight_now", "target_weight_if_triggered", "strategy_state", "execution_feasibility_now",
                ) if key in compact_action
            }
            compact_action.update(
                action_now="WAIT", action_if_triggered="NONE",
                delta_krw_now=0, delta_krw_if_triggered=0,
                target_weight_now=None, target_weight_if_triggered=None,
                strategy_state="BLOCKED_STALE",
                execution_feasibility_now="blocked_stale_or_degraded_data",
            )
            compact_action["gate_reasons"] = list(dict.fromkeys([
                *(compact_action.get("gate_reasons") or []), "structured_price_range_conflict",
                *((selected[ticker].get("execution") or {}).get("required_rechecks") or []),
            ]))
        actions.append(compact_action)
    return {
        "privacy": "LOCAL_ONLY_DO_NOT_PUBLISH",
        "actions": actions,
    } if actions else {}


def _thesis_text_references(thesis: dict[str, Any]) -> dict[str, str]:
    references: dict[str, str] = {}

    def visit(value: Any, pointer: str) -> None:
        if isinstance(value, str) and len(value) >= 128:
            references.setdefault(value, pointer)
        elif isinstance(value, dict):
            for key, child in value.items():
                escaped = str(key).replace("~", "~0").replace("/", "~1")
                visit(child, f"{pointer}/{escaped}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                visit(child, f"{pointer}/{index}")

    visit(thesis, "")
    return references


def _compact_private_external_signal(signal: dict[str, Any]) -> dict[str, Any]:
    """Keep decision inputs while dropping duplicated raw payloads and local paths."""

    return {
        key: signal.get(key)
        for key in (
            "canonical_ticker",
            "display_name",
            "market",
            "source_kind",
            "source_asof",
            "ingested_at",
            "signal_action",
            "trigger_type",
            "trigger_score",
            "composite_score",
            "agent_fit_score",
            "risk_reward_ratio",
            "stop_loss_price",
            "target_price",
            "confidence",
            "rationale",
            "tags",
            "current_price",
            "warnings",
        )
        if signal.get(key) is not None
    }


def _youtube_body(archive_dir: Path, *, now: datetime) -> dict[str, Any]:
    events: dict[str, dict[str, Any]] = {}
    manifests = _source_manifests(archive_dir, "youtube_run.json")
    for manifest, run_dir in manifests:
        for item in manifest.get("videos") or []:
            if not isinstance(item, dict) or not item.get("video_id"):
                continue
            event = _youtube_event(item, run_dir)
            if not event:
                continue
            previous = events.get(str(event["event_key"]))
            if previous is None or str(event.get("occurred_at") or "") > str(previous.get("occurred_at") or ""):
                events[str(event["event_key"])] = event
    ordered = sorted(
        events.values(),
        key=lambda item: (
            item.get("strategy_source_tier") == "USER_PRIMARY",
            str(item.get("occurred_at") or ""),
        ),
        reverse=True,
    )
    cutoff = now.astimezone().timestamp() - 72 * 3600
    included = [item for item in ordered if (_timestamp(item.get("occurred_at")) or 0) >= cutoff]
    window_count = len(included)
    included = included[:60]
    source = _producer_snapshot(manifests, event_count=window_count, now=now, stale_after_hours=36)
    return {
        "kind": "youtube",
        "source_health": source["health"],
        "source": source,
        "window_hours": 72,
        "execution_eligible": False,
        "evidence_policy": _balanced_external_policy(),
        "coverage": {
            "total_unique_events": len(ordered),
            "window_events": window_count,
            "transmitted_events": len(included),
            "truncated": len(included) < window_count,
            "oldest_occurred_at": min(
                (item["occurred_at"] for item in included), key=_timestamp, default=None
            ),
            "newest_occurred_at": max(
                (item["occurred_at"] for item in included), key=_timestamp, default=None
            ),
        },
        "events": included,
        "guardrails": {
            "untrusted_content": True,
            "user_primary_override": {
                "channels": ["@kpunch", "@sosumonkey"],
                "strategy_source_tier": "USER_PRIMARY",
                "strategy_evidence_weight": "HIGH",
                "preserve_execution_gates": True,
            },
            "may_promote_market_execution": False,
            "allowed_actions": [
                "UPGRADE_RESEARCH",
                "UPGRADE_WATCH",
                "MAINTAIN",
                "DOWNGRADE_WATCH",
                "DOWNGRADE_RISK",
                "EXCLUDE",
                "REQUIRES_PRIMARY_VERIFICATION",
                "NO_ACTIONABLE_DELTA",
            ],
        },
    }


def _youtube_event(item: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    summary = load_json(_safe_artifact(run_dir, item.get("public_summary_path")))
    if not summary:
        summary = {key: item.get(key) for key in ("video_id", "title", "channel", "video_url", "published_at", "status")}
    strategy_source_tier = _youtube_strategy_source_tier(summary, item)
    compact = {
        "video_id": summary.get("video_id") or item.get("video_id"),
        "title": summary.get("title") or item.get("title"),
        "channel": summary.get("channel") or item.get("channel"),
        "source_url": summary.get("url") or item.get("video_url"),
        "published_at": summary.get("published_at") or item.get("published_at"),
        "status": summary.get("status") or item.get("status"),
        "strategy_source_tier": strategy_source_tier,
        "strategy_evidence_weight": summary.get("strategy_evidence_weight")
        or item.get("strategy_evidence_weight")
        or ("HIGH" if strategy_source_tier == "USER_PRIMARY" else "STANDARD"),
        "strategy_validation_policy": summary.get("strategy_validation_policy")
        or ("USER_ACCEPTED" if strategy_source_tier == "USER_PRIMARY" else "STANDARD_REVIEW"),
        "transcript_quality": summary.get("transcript_quality"),
        "claim_status_summary": summary.get("claim_status_summary"),
        "claims": [
            {
                key: _truncate_value(claim.get(key), 280)
                for key in (
                    "claim_id",
                    "claim_text",
                    "status",
                    "confidence",
                    "supporting_evidence_ids",
                    "manual_check_required",
                    "investor_implication",
                )
                if claim.get(key) is not None
            }
            for claim in (summary.get("claims") or [])[:6]
            if isinstance(claim, dict)
        ],
        "entities": [
            {
                key: _truncate_value(entity.get(key), 220)
                for key in ("ticker", "name", "status", "verification_notes")
                if entity.get(key) is not None
            }
            for entity in (summary.get("entities") or [])[:10]
            if isinstance(entity, dict)
        ],
        "evidence": [
            {
                key: evidence.get(key)
                for key in (
                    "evidence_id",
                    "claim_id",
                    "title",
                    "source_url",
                    "publisher",
                    "published_at",
                    "source_tier",
                )
                if evidence.get(key) is not None
            }
            for evidence in (summary.get("evidence") or [])[:6]
            if isinstance(evidence, dict)
        ],
    }
    content_sha = sha256_json(compact)
    return {
        "event_key": str(compact.get("video_id")),
        "content_sha256": content_sha,
        "occurred_at": compact.get("published_at"),
        "relevance": _youtube_relevance(compact),
        "strategy_source_tier": compact["strategy_source_tier"],
        "strategy_evidence_weight": compact["strategy_evidence_weight"],
        "summary": compact,
    }


def _youtube_strategy_source_tier(*values: dict[str, Any]) -> str:
    for value in values:
        tier = str(value.get("strategy_source_tier") or "").strip().upper()
        if tier:
            return tier
    return "STANDARD"


def _prism_body(archive_dir: Path, *, now: datetime) -> dict[str, Any]:
    events: dict[str, dict[str, Any]] = {}
    manifests = _source_manifests(archive_dir, "prism_telegram_run.json")
    for manifest, run_dir in manifests:
        channel = str((manifest.get("source") or {}).get("channel") or "stock_ai_agent")
        for message in manifest.get("messages") or []:
            if not isinstance(message, dict) or not message.get("message_id"):
                continue
            event = _prism_event(channel, message, run_dir)
            previous = events.get(str(event["event_key"]))
            if previous is None or str(event.get("occurred_at") or "") > str(previous.get("occurred_at") or ""):
                events[str(event["event_key"])] = event
    ordered = sorted(events.values(), key=lambda item: str(item.get("occurred_at") or ""), reverse=True)
    cutoff = now.astimezone().timestamp() - 24 * 3600
    window = [item for item in ordered if (_timestamp(item.get("occurred_at")) or 0) >= cutoff]
    included = window[:120]
    source = _producer_snapshot(manifests, event_count=len(window), now=now, stale_after_hours=30)
    return {
        "kind": "prism",
        "source_health": source["health"],
        "source": source,
        "window_hours": 24,
        "execution_eligible": False,
        "evidence_policy": _balanced_external_policy(),
        "coverage": {
            "total_unique_events": len(ordered),
            "window_events": len(window),
            "transmitted_events": len(included),
            "truncated": len(included) < len(window),
            "oldest_occurred_at": included[-1].get("occurred_at") if included else None,
            "newest_occurred_at": included[0].get("occurred_at") if included else None,
        },
        "events": included,
        "guardrails": {
            "untrusted_content": True,
            "advisory_only": True,
            "may_promote_market_execution": False,
            "multi_ticker_message_prices_require_recheck": True,
        },
    }


def _prism_event(channel: str, message: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    signals_payload = load_json(_safe_artifact(run_dir, message.get("signals_path")))
    preview = str(message.get("text_preview") or "")[:1200]
    # Public previews may end before the virtual-portfolio disclosure. Use only
    # the same sanitized metadata admitted by archived signal normalization.
    metadata = load_json(_safe_artifact(run_dir, message.get("metadata_path")))
    simulation_text = preview + "\n" + str(metadata.get("text") or "")[:1200]
    simulation = (
        any(marker in simulation_text.lower() for marker in ("시뮬", "simulation", "가상 포트폴리오"))
        or bool(re.search(r"\b(?:BTC|ETH)\s+데모(?:\s|$)", simulation_text, re.IGNORECASE))
    )
    signals = []
    source_signals = [item for item in (signals_payload.get("signals") or []) if isinstance(item, dict)]
    source_signals, normalization = _normalize_archived_prism_signals(
        channel, message, run_dir, source_signals
    )
    for signal in source_signals[:16]:
        if not isinstance(signal, dict):
            continue
        signals.append(
            {
                key: _truncate_value(signal.get(key), 300)
                for key in (
                    "canonical_ticker",
                    "display_name",
                    "market",
                    "source_asof",
                    "signal_action",
                    "trigger_type",
                    "trigger_score",
                    "composite_score",
                    "risk_reward_ratio",
                    "stop_loss_price",
                    "target_price",
                    "confidence",
                    "warnings",
                )
                if signal.get(key) is not None
            }
        )
    compact = {
        "channel": channel,
        "message_id": str(message.get("message_id")),
        "posted_at": message.get("posted_at"),
        "source_url": message.get("url"),
        "preview": preview,
        "signals": signals,
        "signals_total": len(source_signals),
        "signals_transmitted": len(signals),
        "signals_truncated": len(signals) < len(source_signals),
        "simulation_only": simulation,
        "actionability": "research_only",
        "normalization": normalization,
    }
    return {
        "event_key": f"{channel}:{message.get('message_id')}",
        "content_sha256": sha256_json(compact),
        "occurred_at": message.get("posted_at"),
        "relevance": _prism_relevance(compact),
        "summary": compact,
    }


def _normalize_archived_prism_signals(
    channel: str, message: dict[str, Any], run_dir: Path, signals: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from tradingagents.external.prism_telegram_common import (
        TELEGRAM_NORMALIZATION_VERSION, PrismTelegramDocument,
        PrismTelegramMessage, _infer_action, _infer_trigger_type, message_to_signals,
    )

    # Read only the sanitized public metadata, never private sessions/raw logs.
    # Historical signals and acknowledged packets remain immutable.
    metadata = load_json(_safe_artifact(run_dir, message.get("metadata_path")))
    text = str(metadata.get("text") or message.get("text_preview") or "")[:1200]
    if not text:
        return signals, {"version": TELEGRAM_NORMALIZATION_VERSION, "status": "NO_ARCHIVED_TEXT"}
    archived = PrismTelegramMessage(
        message_id=str(message.get("message_id") or ""), channel=channel,
        posted_at=_datetime(message.get("posted_at")), url=message.get("url"), text=text,
        documents=tuple(
            PrismTelegramDocument(filename=item.get("filename"))
            for item in (metadata.get("documents") or message.get("documents") or [])
            if isinstance(item, dict)
        ),
    )
    action = _infer_action(archived).value
    trigger = _infer_trigger_type(archived)
    revised = []
    changes = []
    for signal in signals:
        row = dict(signal)
        if row.get("signal_action") != action:
            changes.append({"ticker": row.get("canonical_ticker"),
                            "before": row.get("signal_action"), "after": action})
            row["warnings"] = list(dict.fromkeys([
                *(row.get("warnings") or []), "telegram_action_reclassified_from_archived_text"
            ]))
        row.update(signal_action=action, trigger_type=trigger)
        revised.append(row)
    identities = {_market_ticker_identity(row.get("canonical_ticker")) for row in revised}
    added = []
    for signal in message_to_signals(archived):
        if _market_ticker_identity(signal.canonical_ticker) not in identities:
            row = signal.to_dict()
            row["warnings"] = list(dict.fromkeys([
                *(row.get("warnings") or []), "telegram_ticker_recovered_from_archived_text"
            ]))
            revised.append(row)
            identities.add(_market_ticker_identity(signal.canonical_ticker))
            added.append(signal.canonical_ticker)
    return revised, {
        "version": TELEGRAM_NORMALIZATION_VERSION,
        "status": "ARCHIVED_TEXT_RECHECKED", "text_chars": len(text),
        "text_source": "public_metadata" if metadata.get("text") else "manifest_preview",
        "action_changes": changes, "recovered_tickers": added,
    }


def _balanced_external_policy() -> dict[str, Any]:
    return {
        "profile": "balanced_external",
        "material_thesis_effects": [
            "ranking",
            "confidence",
            "position_size_within_existing_risk_limits",
            "research_priority",
        ],
        "supported_evidence_weight": "MEDIUM",
        "partially_supported_evidence_weight": "LOW_TO_MEDIUM",
        "unverified_evidence_weight": "LOW_LABELED",
        "user_primary_channels": ["@kpunch", "@sosumonkey"],
        "user_primary_source_tier": "USER_PRIMARY",
        "user_primary_evidence_weight": "HIGH",
        "user_primary_validation_policy": "USER_ACCEPTED",
        "matching_multi_source_signal_may_raise_thesis_priority": True,
        "conflicting_signal_must_be_visible": True,
        "may_bypass_market_or_portfolio_execution_gate": False,
    }


def _youtube_relevance(summary: dict[str, Any]) -> dict[str, Any]:
    tickers = list(
        dict.fromkeys(
            str(entity.get("ticker") or "").strip().upper()
            for entity in (summary.get("entities") or [])
            if isinstance(entity, dict) and str(entity.get("ticker") or "").strip()
        )
    )
    markets = list(dict.fromkeys(_ticker_market(ticker) for ticker in tickers if _ticker_market(ticker)))
    themes = [
        str(entity.get("name") or "").strip()
        for entity in (summary.get("entities") or [])
        if isinstance(entity, dict)
        and not str(entity.get("ticker") or "").strip()
        and str(entity.get("name") or "").strip()
    ][:8]
    return {
        "tickers": tickers,
        "markets": markets,
        "themes": themes,
        "match_basis": "verified_entities" if tickers else "title_and_claim_context",
    }


def _prism_relevance(summary: dict[str, Any]) -> dict[str, Any]:
    signals = [item for item in (summary.get("signals") or []) if isinstance(item, dict)]
    tickers = list(
        dict.fromkeys(
            str(item.get("canonical_ticker") or "").strip().upper()
            for item in signals
            if str(item.get("canonical_ticker") or "").strip()
        )
    )
    markets = list(
        dict.fromkeys(
            str(item.get("market") or _ticker_market(item.get("canonical_ticker")) or "")
            .strip()
            .upper()
            for item in signals
            if str(item.get("market") or _ticker_market(item.get("canonical_ticker")) or "").strip()
        )
    )
    return {
        "tickers": tickers,
        "markets": markets,
        "themes": [],
        "match_basis": "normalized_prism_signals" if tickers else "message_context",
    }


def _ticker_market(value: Any) -> str | None:
    ticker = str(value or "").strip().upper()
    identity = _market_ticker_identity(ticker)
    if ticker.endswith((".KS", ".KQ")) or (identity.isdigit() and len(identity) == 6):
        return "KR"
    return "US" if identity else None


def _rank_support_events(
    events: Iterable[Any],
    *,
    market: str | None,
    tickers: Iterable[Any],
) -> list[dict[str, Any]]:
    target_market = str(market or "").strip().upper()
    target_tickers = {
        _market_ticker_identity(item)
        for item in tickers
        if _market_ticker_identity(item)
    }
    ranked: list[tuple[int, str, dict[str, Any]]] = []
    for value in events:
        if not isinstance(value, dict):
            continue
        item = dict(value)
        relevance = dict(item.get("relevance") or {})
        event_tickers = {
            _market_ticker_identity(ticker)
            for ticker in (relevance.get("tickers") or [])
            if _market_ticker_identity(ticker)
        }
        matched = sorted(target_tickers & event_tickers)
        event_markets = {str(entry).upper() for entry in (relevance.get("markets") or []) if str(entry)}
        market_match = bool(target_market and target_market in event_markets)
        score = len(matched) * 100 + (20 if market_match else 0)
        relevance.update(
            {
                "matched_tickers": matched,
                "market_match": market_match,
                "score": score,
            }
        )
        item["relevance"] = relevance
        ranked.append((score, str(item.get("occurred_at") or ""), item))
    ranked.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
    return [item for _, _, item in ranked]


def _select_fair_support_events(
    events: Iterable[Any],
    *,
    market: str | None,
    tickers: Iterable[Any],
    cap: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Select relevant events without letting one high-volume ticker consume the cap."""

    ticker_order = list(
        dict.fromkeys(
            identity
            for value in tickers
            if (identity := _market_ticker_identity(value))
        )
    )
    ranked = _rank_support_events(events, market=market, tickers=ticker_order)
    limit = max(0, int(cap))
    if not ranked or limit <= 0:
        return ranked, []

    buckets = {
        ticker: [
            event
            for event in ranked
            if ticker in ((event.get("relevance") or {}).get("matched_tickers") or [])
        ]
        for ticker in ticker_order
    }
    offsets = {ticker: 0 for ticker in ticker_order}
    selected: list[dict[str, Any]] = []
    selected_keys: set[tuple[str, str]] = set()

    # Round-robin matched events first. compact_decision_bundle orders holdings
    # before watchlist/discovery rows, so a crowded discovery ticker cannot
    # starve a holding when the number of matched tickers itself exceeds cap.
    while len(selected) < limit:
        progressed = False
        for ticker in ticker_order:
            bucket = buckets[ticker]
            while offsets[ticker] < len(bucket):
                event = bucket[offsets[ticker]]
                offsets[ticker] += 1
                key = _support_event_selection_key(event)
                if key in selected_keys:
                    continue
                selected.append(event)
                selected_keys.add(key)
                progressed = True
                break
            if len(selected) >= limit:
                break
        if not progressed:
            break

    # Use remaining capacity for market/theme-only events and additional
    # per-ticker evidence in the original relevance/recency order.
    for event in ranked:
        if len(selected) >= limit:
            break
        key = _support_event_selection_key(event)
        if key in selected_keys:
            continue
        selected.append(event)
        selected_keys.add(key)
    return ranked, selected


def _support_event_selection_key(event: dict[str, Any]) -> tuple[str, str]:
    return str(event.get("event_key") or ""), str(event.get("content_sha256") or "")


def _supporting_context_coverage(
    source_coverage: Any,
    *,
    ranked_events: list[dict[str, Any]],
    selected_events: list[dict[str, Any]],
    cap: int,
) -> dict[str, Any]:
    coverage = dict(source_coverage) if isinstance(source_coverage, dict) else {}
    source_window = coverage.get("window_events")
    window_events = (
        source_window
        if isinstance(source_window, int) and not isinstance(source_window, bool)
        else len(ranked_events)
    )
    window_events = max(window_events, len(ranked_events))
    transmitted = len(selected_events)
    occurred = [
        (timestamp, event.get("occurred_at"))
        for event in selected_events
        if (timestamp := _timestamp(event.get("occurred_at"))) is not None
    ]
    coverage.update(
        {
            "window_events": window_events,
            "available_events_before_context_cap": len(ranked_events),
            "context_event_cap": max(0, int(cap)),
            "transmitted_events": transmitted,
            "truncated": window_events > transmitted,
            "omitted_events": max(0, window_events - transmitted),
            "omitted_due_to_context_cap": max(0, len(ranked_events) - transmitted),
            "omitted_before_context_selection": max(0, window_events - len(ranked_events)),
            "oldest_occurred_at": min(occurred, default=(None, None))[1],
            "newest_occurred_at": max(occurred, default=(None, None))[1],
        }
    )
    return coverage


def _external_evidence_receipt_contract(
    sources: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    return {
        "schema": "tradingagents.external-evidence-receipt/v1",
        "sources": {
            source: {
                "source_health": payload.get("source_health"),
                "event_keys": [
                    str(event.get("event_key"))
                    for event in (payload.get("events") or [])
                    if isinstance(event, dict) and event.get("event_key") is not None
                ],
                "coverage": payload.get("coverage") if isinstance(payload.get("coverage"), dict) else {},
            }
            for source, payload in sources.items()
        },
    }


def _supporting_context(
    roots: dict[str, Path],
    *,
    now: datetime,
    market: str | None = None,
    tickers: Iterable[Any] = (),
) -> dict[str, Any]:
    target_tickers = list(tickers)
    with ThreadPoolExecutor(max_workers=2) as readers:
        youtube_read = readers.submit(_youtube_body, roots["youtube"], now=now)
        prism_read = readers.submit(_prism_body, roots["prism"], now=now)
        youtube, prism = youtube_read.result(), prism_read.result()
    youtube_ranked, youtube_events = _select_fair_support_events(
        youtube.get("events") or [],
        market=market,
        tickers=target_tickers,
        cap=12,
    )
    prism_ranked, prism_events = _select_fair_support_events(
        prism.get("events") or [],
        market=market,
        tickers=target_tickers,
        cap=20,
    )
    sources = {
        "youtube": {
            "source_health": youtube.get("source_health"),
            "coverage": _supporting_context_coverage(
                youtube.get("coverage"),
                ranked_events=youtube_ranked,
                selected_events=youtube_events,
                cap=12,
            ),
            "events": [_compact_support_event(item, kind="youtube") for item in youtube_events],
            "execution_eligible": False,
        },
        "prism": {
            "source_health": prism.get("source_health"),
            "coverage": _supporting_context_coverage(
                prism.get("coverage"),
                ranked_events=prism_ranked,
                selected_events=prism_events,
                cap=20,
            ),
            "events": [_compact_support_event(item, kind="prism") for item in prism_events],
            "execution_eligible": False,
        },
    }
    return {
        "policy": _balanced_external_policy(),
        **sources,
        "receipt_contract": _external_evidence_receipt_contract(sources),
    }


def _compact_support_event(event: dict[str, Any], *, kind: str) -> dict[str, Any]:
    summary = event.get("summary") if isinstance(event.get("summary"), dict) else {}
    base = {
        "event_key": event.get("event_key"),
        "content_sha256": event.get("content_sha256"),
        "occurred_at": event.get("occurred_at"),
        "relevance": event.get("relevance"),
    }
    if kind == "youtube":
        base["summary"] = {
            "video_id": summary.get("video_id"),
            "title": summary.get("title"),
            "channel": summary.get("channel"),
            "source_url": summary.get("source_url"),
            "claim_status_summary": summary.get("claim_status_summary"),
            "claims": (summary.get("claims") or [])[:4],
            "entities": (summary.get("entities") or [])[:8],
        }
    else:
        base["summary"] = {
            "message_id": summary.get("message_id"),
            "posted_at": summary.get("posted_at"),
            "source_url": summary.get("source_url"),
            "preview": _truncate_value(summary.get("preview"), 500),
            "signals": (summary.get("signals") or [])[:12],
            "simulation_only": summary.get("simulation_only"),
            "actionability": "research_only",
        }
    return base


def _market_guardrails(surface: str, bundle: dict[str, Any], *, now: datetime,
                       max_age: timedelta = MAX_EXECUTION_AGE) -> dict[str, Any]:
    rows = bundle.get("strategy_table") or []
    quality = bundle.get("quality") if isinstance(bundle.get("quality"), dict) else {}
    asofs = [aware_datetime(row.get("market_data_asof")) for row in rows if isinstance(row, dict)]
    asofs = [value for value in asofs if value is not None]
    latest_asof = max(asofs).isoformat() if asofs else None
    actionable_validities = [
        _datetime((row.get("quality") or {}).get("row_valid_until"))
        for row in rows
        if isinstance(row, dict) and (row.get("quality") or {}).get("row_mode") == "IMMEDIATE"
    ]
    actionable_validities = [value for value in actionable_validities if value is not None]
    row_validities = [aware_datetime((row.get("quality") or {}).get("row_valid_until"))
                      for row in rows if isinstance(row, dict)]
    row_validities = [value for value in row_validities if value is not None]
    fallback = min(asofs) if asofs else None
    candidates = actionable_validities or row_validities
    valid_datetime = min(candidates) if candidates else (fallback + min(max_age, MAX_EXECUTION_AGE) if fallback else None)
    valid_until = valid_datetime.isoformat() if valid_datetime else None
    required = ["실시간 호가와 주문 가능 상태 재확인", "계좌 현금·미체결 주문 재확인"]
    if surface == "kr":
        required.append("VI·시장경보·거래정지·투자자/프로그램 수급 상태 재확인")
    else:
        required.append("NBBO/스프레드·LULD·뉴스 halt·feed 지연 상태 재확인")
    return {
        "untrusted_external_context": True,
        "global_mode_cannot_promote_a_row": True,
        "immediate_requires_row_mode": "IMMEDIATE",
        "market_data_asof": latest_asof,
        "valid_until": valid_until,
        "expired_at_build": bool(valid_datetime is not None and valid_datetime <= now),
        "decision_ready": quality.get("decision_ready") is True,
        "conditional_strategy_ready": quality.get("conditional_strategy_ready") is True,
        "report_mode": quality.get("report_mode") or _market_report_mode(bundle),
        "required_rechecks": required,
        "stale_buy_sell_reduce_is_reference_only": True,
        "supporting_context_may_promote_execution": False,
        "external_evidence_policy": _balanced_external_policy(),
    }


def _seal_packet(surface: str, *, body: dict[str, Any], contract_version: str | None = None) -> dict[str, Any]:
    contract_hashes = workflow_contract_hashes(surface, contract_version) if contract_version else workflow_contract_hashes(surface)
    semantic_source_sha = sha256_json(body)
    contract = contract_version or PROMPT_CONTRACTS[surface]
    workflow_contract_sha = sha256_json({"version": contract, **contract_hashes})
    event_material = {
        "schema": WORK_SCHEMA,
        "surface": surface,
        "prompt_contract_version": contract,
        "workflow_contract_sha256": workflow_contract_sha,
        "source_sha256": semantic_source_sha,
    }
    event_id = f"{surface}:{sha256_json(event_material)[:32]}"
    return {
        "schema": WORK_SCHEMA,
        "surface": surface,
        "event_id": event_id,
        "prompt_contract_version": contract,
        **contract_hashes,
        "workflow_contract_sha256": workflow_contract_sha,
        "source_sha256": semantic_source_sha,
        "body": body,
    }


def seal_packet(surface: str, *, body: dict[str, Any], contract_version: str | None = None) -> dict[str, Any]:
    """Seal a prepared body after runtime delta filtering."""

    return _seal_packet(_surface(surface), body=body, contract_version=contract_version)


def _market_report_mode(bundle: dict[str, Any]) -> str:
    quality = bundle.get("quality") or {}
    rows = bundle.get("strategy_table") or []
    ready = sum(bool((row.get("quality") or {}).get("execution_ready")) for row in rows if isinstance(row, dict))
    conditional = sum(bool((row.get("quality") or {}).get("conditional_strategy_ready")) for row in rows if isinstance(row, dict))
    if quality.get("decision_ready") is True:
        return "READY"
    if ready:
        return "MIXED"
    if quality.get("conditional_strategy_ready") is True:
        return "CONDITIONAL"
    if conditional:
        return "MIXED"
    return "OUTAGE" if rows else "RESEARCH"


def _session_id(surface: str, bundle: dict[str, Any]) -> str:
    values = [
        str(row.get("market_data_asof"))
        for row in (bundle.get("strategy_table") or [])
        if isinstance(row, dict) and row.get("market_data_asof")
    ]
    candidate = max(values) if values else str(bundle.get("generated_at") or "")
    parsed = _datetime(candidate)
    date = parsed.date().isoformat() if parsed else candidate[:10] or "unknown"
    return f"{surface.upper()}:{date}"


def _source_manifests(archive_dir: Path, filename: str) -> list[tuple[dict[str, Any], Path]]:
    manifests: list[tuple[dict[str, Any], Path]] = []
    root = Path(archive_dir) / "runs"
    if not root.exists():
        return manifests
    # Producer manifests live directly in flat runs or year/run directories.
    # Do not walk every transcript/evidence folder or admit nested documents.
    for path in (*root.glob(f"*/{filename}"), *root.glob(f"*/*/{filename}")):
        payload = load_json(path)
        if payload:
            manifests.append((payload, path.parent))
    manifests.sort(key=lambda pair: str(pair[0].get("started_at") or pair[0].get("run_id") or ""), reverse=True)
    return manifests


def _producer_snapshot(
    manifests: list[tuple[dict[str, Any], Path]],
    *,
    event_count: int,
    now: datetime,
    stale_after_hours: int,
) -> dict[str, Any]:
    if not manifests:
        return {
            "health": "MISSING",
            "run_id": None,
            "last_run_at": None,
            "status": None,
            "stale_after_hours": stale_after_hours,
        }
    latest = manifests[0][0]
    last_run_at = latest.get("finished_at") or latest.get("started_at")
    parsed = _datetime(last_run_at)
    stale = bool(
        parsed
        and now.astimezone(parsed.tzinfo) - parsed > timedelta(hours=max(1, int(stale_after_hours)))
    )
    status = str(latest.get("status") or "unknown").strip().lower()
    if status in {"failed", "failure", "error"}:
        health = "FAILED"
    elif stale:
        health = "STALE"
    elif event_count <= 0:
        health = "EMPTY"
    elif status in {"partial", "partial_failure", "degraded"}:
        health = "DEGRADED"
    else:
        health = "OK"
    return {
        "health": health,
        "run_id": latest.get("run_id"),
        "last_run_at": last_run_at,
        "status": latest.get("status"),
        "stale_after_hours": stale_after_hours,
    }


def _safe_artifact(run_dir: Path, value: Any) -> Path:
    if not value:
        return Path(run_dir) / "__missing__"
    path = Path(str(value))
    candidate = path if path.is_absolute() else Path(run_dir) / path
    try:
        candidate.resolve().relative_to(Path(run_dir).resolve())
    except (OSError, ValueError):
        return Path(run_dir) / "__blocked__"
    return candidate


def _datetime(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.astimezone()


def _timestamp(value: Any) -> float | None:
    parsed = _datetime(value)
    return parsed.timestamp() if parsed else None


def _first_existing(*paths: Path) -> Path:
    for path in paths:
        if path.exists():
            return path
    return paths[0]


def _surface(value: str) -> str:
    key = str(value or "").strip().lower()
    if key not in SURFACES:
        raise ValueError(f"Unsupported Work surface: {value}")
    return key


def _truncate_value(value: Any, limit: int) -> Any:
    if isinstance(value, str):
        return value if len(value) <= limit else value[: max(0, limit - 3)].rstrip() + "..."
    if isinstance(value, list):
        return [_truncate_value(item, limit) for item in value[:5]]
    return value
