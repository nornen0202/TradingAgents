from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from json import JSONDecodeError
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from tradingagents.llm_clients import create_llm_client
from tradingagents.llm_clients.role_config import codex_client_kwargs
from tradingagents.dataflows.research_evidence import evidence_review_reason, evidence_risk_count
from tradingagents.scheduled.research_artifact_refs import ResearchArtifactStore, _safe

from .account_models import PortfolioCandidate
from .instrument_identity import resolve_identity


@dataclass(frozen=True)
class PreparedRuleOnlyContext:
    inputs: tuple
    files: tuple[tuple[str, str | None], ...]
    blobs: tuple[str, ...]
    started_at: str
    finished_at: str


def _context_inputs(run_dir, manifest):
    settings = manifest.get("settings") or {}
    run_id = manifest.get("run_id")
    if run_id != run_dir.name:
        return None
    rows = []
    for row in manifest.get("tickers", []):
        if row.get("status") != "success":
            continue
        ticker = row.get("ticker")
        artifacts = row.get("artifacts") or {}
        analysis = artifacts.get("analysis_json")
        final_state = artifacts.get("final_state_json")
        for relative in (analysis, final_state):
            if not isinstance(relative, str):
                continue
            path = PurePosixPath(relative)
            if (not isinstance(ticker, str) or not path.is_relative_to(PurePosixPath("tickers") / ticker)
                    or ".." in path.parts or "\\" in relative or ":" in relative):
                return None
        owner = tuple(row.get(key) for key in ("ticker", "ticker_name", "analysis_date", "trade_date", "decision"))
        try:
            metadata = json.dumps((owner, analysis, final_state), sort_keys=True)
        except (TypeError, ValueError):
            return None
        rows.append(metadata)
    return (run_dir.absolute(), run_id, manifest.get("started_at"),
            settings.get("market_scope") or settings.get("market"), tuple(rows))


def prepare_rule_only_context(run_dir, manifest):
    started_at = datetime.now(timezone.utc).isoformat()
    inputs = _context_inputs(run_dir, manifest)
    if inputs is None:
        return None
    files = {}
    blobs = set()
    try:
        _load_context_by_ticker(run_dir, manifest, files=files, blobs=blobs)
    except Exception:
        # A transient early read may recover before the ordinary portfolio
        # stage. Let that stage read again and handle any remaining error.
        return None
    return PreparedRuleOnlyContext(inputs, tuple(files.items()), tuple(sorted(blobs)),
                                   started_at, datetime.now(timezone.utc).isoformat())


_RECHECK_WORKERS = 16


def _file_digest_matches(path, digest):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest() == digest


def _unchanged_prepared_context(prepared, run_dir, manifest):
    """Re-hash every proven byte after the quote window, concurrently.

    Each file is still read and hashed in full, so same-size edits that restore
    the modification time remain detected. The checks are independent and wait
    mostly on storage and the real-time scanner, so running them together
    shortens the post-quote critical path that sets the age of a fresh quote.
    """
    if prepared.inputs != _context_inputs(run_dir, manifest):
        return False
    try:
        archive = run_dir.parent.parent.parent.resolve()
        run_relative = run_dir.relative_to(run_dir.parent.parent.parent)
        checks = []
        for relative, digest in prepared.files:
            path = _safe(archive, (run_relative / relative).as_posix(), must_exist=digest is not None)
            if digest is None:
                if path.exists():
                    return False
                continue
            checks.append((path, digest))
        for digest in prepared.blobs:
            checks.append((_safe(archive, f"research-snapshots/sha256/{digest[:2]}/{digest}"), digest))
        if len(checks) < 2:
            return all(_file_digest_matches(path, digest) for path, digest in checks)
        with ThreadPoolExecutor(max_workers=min(_RECHECK_WORKERS, len(checks))) as pool:
            return all(pool.map(lambda item: _file_digest_matches(*item), checks))
    except (OSError, ValueError):
        return False


def build_semantic_verdicts(
    *,
    candidates: list[PortfolioCandidate],
    run_dir: Path,
    manifest: dict[str, Any],
    llm_settings: Any | None,
    portfolio_settings: Any,
    prepared_rule_only_context: PreparedRuleOnlyContext | None = None,
) -> tuple[list[PortfolioCandidate], list[dict[str, Any]], list[str]]:
    warnings: list[str] = []

    llm = None
    semantic_llm_enabled = bool(getattr(portfolio_settings, "semantic_judge_enabled", False))
    if (not semantic_llm_enabled and isinstance(prepared_rule_only_context, PreparedRuleOnlyContext)
            and _unchanged_prepared_context(prepared_rule_only_context, run_dir, manifest)):
        contexts = {}
    else:
        contexts = _load_context_by_ticker(run_dir, manifest)
    if semantic_llm_enabled:
        try:
            llm = _create_semantic_llm(llm_settings)
        except Exception as exc:
            warnings.append(_friendly_semantic_warning("semantic_judge_unavailable", exc))

    judged: list[PortfolioCandidate] = []
    verdicts: list[dict[str, Any]] = []
    for candidate in candidates:
        context = contexts.get(candidate.instrument.canonical_ticker) or {}
        base_verdict = _heuristic_verdict(candidate)
        verdict = dict(base_verdict)
        decision_source = "RULE_ONLY"

        should_call_llm = semantic_llm_enabled and llm is not None and _should_call_semantic_llm(candidate)
        if should_call_llm:
            try:
                payload = _invoke_semantic_llm(llm, _build_prompt(candidate, context))
                verdict = _normalize_verdict(base_verdict, payload)
                decision_source = "RULE+DEEP"
            except Exception as exc:
                decision_source = "RULE_ONLY_FALLBACK"
                verdict["review_required"] = True
                verdict["reason_codes"] = list(
                    dict.fromkeys([*verdict.get("reason_codes", []), "semantic_judge_fallback"])
                )
                warnings.append(
                    f"{candidate.instrument.canonical_ticker}: "
                    f"{_friendly_semantic_warning('semantic_judge_failed', exc)}"
                )
        elif semantic_llm_enabled and _should_call_semantic_llm(candidate):
            decision_source = "RULE_ONLY_FALLBACK"
            verdict["review_required"] = True
            verdict["reason_codes"] = list(
                dict.fromkeys([*verdict.get("reason_codes", []), "semantic_judge_skipped"])
            )

        trigger_profile = {
            "primary_trigger_type": verdict["trigger_type"],
            "trigger_horizon": verdict["trigger_horizon"],
            "trigger_quality": verdict["trigger_quality"],
            "entry_readiness": verdict["timing_readiness"],
            "thesis_state": verdict["thesis_state"],
            "semantic_summary": verdict["semantic_summary"],
        }
        reason_codes = tuple(str(item) for item in verdict.get("reason_codes", []))

        judged.append(
            PortfolioCandidate(
                **{
                    **candidate.__dict__,
                    "trigger_profile": trigger_profile,
                    "decision_source": decision_source,
                    "thesis_strength": float(verdict["thesis_strength"]),
                    "timing_readiness": float(verdict["timing_readiness"]),
                    "reason_codes": reason_codes,
                    "review_required": bool(verdict["review_required"]),
                    "rationale": str(verdict["semantic_summary"] or candidate.rationale),
                    "data_health": {
                        **candidate.data_health,
                        "trigger_quality": float(verdict["trigger_quality"]),
                        "decision_source": decision_source,
                        "timing_readiness": float(verdict["timing_readiness"]),
                    },
                }
            )
        )
        verdicts.append(
            {
                "canonical_ticker": candidate.instrument.canonical_ticker,
                "display_name": candidate.instrument.display_name,
                "decision_source": decision_source,
                **verdict,
            }
        )

    return judged, verdicts, warnings


def _friendly_semantic_warning(code: str, exc: Exception | None = None) -> str:
    message = str(exc or "").lower()
    if "refresh token" in message:
        detail = "LLM judge session expired while refreshing credentials."
    elif "timeout" in message:
        detail = "LLM judge timed out before producing a verdict."
    else:
        detail = "LLM judge is unavailable; using rule-only fallback."
    return f"{code}: {detail}"


def _load_context_by_ticker(run_dir: Path, manifest: dict[str, Any], *,
                            files: dict[str, str | None] | None = None,
                            blobs: set[str] | None = None) -> dict[str, dict[str, Any]]:
    loaded: dict[str, dict[str, Any]] = {}
    reference_store = None
    for ticker_summary in manifest.get("tickers", []):
        if ticker_summary.get("status") != "success":
            continue
        artifacts = ticker_summary.get("artifacts") or {}
        analysis_json = artifacts.get("analysis_json")
        final_state_json = artifacts.get("final_state_json")
        if not analysis_json:
            continue

        if isinstance(final_state_json, dict):
            if reference_store is None:
                reference_store = ResearchArtifactStore.from_run_dir(run_dir, now=manifest.get("started_at"))
            analysis_path = reference_store.owner_analysis_path(run_dir, ticker_summary)
        else:
            analysis_path = run_dir / analysis_json
        final_state_path = (run_dir / final_state_json) if final_state_json and not isinstance(final_state_json, dict) else None
        if not analysis_path.exists():
            if files is not None:
                files[analysis_json] = None
            continue

        analysis_payload = _read_context_json(analysis_path, analysis_json, files)
        if isinstance(final_state_json, dict):
            settings = manifest.get("settings") or {}
            final_state_payload = json.loads(reference_store.read_owned(
                final_state_json, key="final_state_json", run_dir=run_dir, row=ticker_summary, analysis=analysis_payload,
                market=settings.get("market_scope") or settings.get("market")))
            if blobs is not None:
                blobs.update(final_state_json[key] for key in
                             ("analysis_sha256", "artifact_sha256", "source_manifest_sha256", "snapshot_sha256"))
        else:
            if final_state_path and final_state_path.exists():
                final_state_payload = _read_context_json(final_state_path, final_state_json, files)
            else:
                final_state_payload = {}
                if final_state_path and files is not None:
                    files[final_state_json] = None
        try:
            identity = resolve_identity(
                str(analysis_payload.get("ticker") or ticker_summary.get("ticker") or ""),
                str(analysis_payload.get("ticker_name") or ticker_summary.get("ticker_name") or "") or None,
            )
        except Exception:
            continue
        loaded[identity.canonical_ticker] = {
            "analysis": analysis_payload,
            "final_state": final_state_payload,
        }
    return loaded


def _read_context_json(path, relative, files):
    if files is None:
        return json.loads(path.read_text(encoding="utf-8"))
    raw = path.read_bytes()
    files[relative] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw.decode("utf-8"))


def _should_call_semantic_llm(candidate: PortfolioCandidate) -> bool:
    if candidate.suggested_action_now not in {"HOLD", "WATCH"}:
        return True
    if candidate.suggested_action_if_triggered not in {"NONE", "WATCH_TRIGGER"}:
        return True
    if candidate.entry_action in {"WAIT", "EXIT"}:
        return True
    if evidence_risk_count(candidate.vendor_health) >= 2:
        return True
    quality_flags = set(candidate.quality_flags)
    return bool({"no_tool_calls_detected", "missing_analysis_for_held_position"} & quality_flags)


def _heuristic_verdict(candidate: PortfolioCandidate) -> dict[str, Any]:
    stance_score = {"BULLISH": 0.86, "NEUTRAL": 0.56, "BEARISH": 0.34}.get(candidate.stance, 0.50)
    setup_score = {"COMPELLING": 0.92, "DEVELOPING": 0.72, "WEAK": 0.42}.get(candidate.setup_quality, 0.55)
    thesis_strength = _clamp((stance_score * 0.42) + (setup_score * 0.28) + (candidate.confidence * 0.30))

    trigger_type = _infer_trigger_type(candidate)
    trigger_horizon = _infer_trigger_horizon(candidate)
    timing_readiness = _infer_timing_readiness(candidate, trigger_type)
    trigger_quality = _infer_trigger_quality(candidate)
    thesis_state = _infer_thesis_state(candidate, timing_readiness)
    reason_codes = _reason_codes(candidate, thesis_state)
    review_required = _review_required(candidate)
    semantic_summary = _semantic_summary(candidate, thesis_state, timing_readiness)

    return {
        "thesis_strength": round(thesis_strength, 4),
        "timing_readiness": round(timing_readiness, 4),
        "trigger_type": trigger_type,
        "trigger_horizon": trigger_horizon,
        "trigger_quality": round(trigger_quality, 4),
        "thesis_state": thesis_state,
        "semantic_summary": semantic_summary,
        "counter_evidence": _counter_evidence(candidate),
        "reason_codes": reason_codes,
        "review_required": review_required,
    }


def _infer_trigger_type(candidate: PortfolioCandidate) -> str:
    joined = " ".join(candidate.trigger_conditions).lower()
    if candidate.entry_action == "EXIT":
        return "exit_execution"
    if any(token in joined for token in ("breakout", "돌파", "추세", "trend")):
        return "breakout_confirmation"
    if any(token in joined for token in ("earnings", "실적", "revision", "guidance", "event")):
        return "event_confirmation"
    if any(token in joined for token in ("support", "invalid", "risk", "리스크", "지지")):
        return "risk_invalidation"
    if candidate.is_held and candidate.stance == "NEUTRAL":
        return "allocation_rebalance"
    return "watch_only"


def _infer_trigger_horizon(candidate: PortfolioCandidate) -> str:
    if candidate.entry_action == "EXIT":
        return "immediate"
    if candidate.entry_action in {"ADD", "STARTER"}:
        return "intraday_to_days"
    if candidate.entry_action == "WAIT":
        return "days_to_weeks"
    return "weeks_to_months"


def _infer_timing_readiness(candidate: PortfolioCandidate, trigger_type: str) -> float:
    base = {
        "ADD": 0.86,
        "STARTER": 0.74,
        "WAIT": 0.38,
        "EXIT": 0.92,
        "NONE": 0.14,
    }.get(candidate.entry_action, 0.25)
    if trigger_type == "breakout_confirmation":
        base += 0.04
    if trigger_type == "watch_only":
        base -= 0.06
    if candidate.is_held and candidate.entry_action == "WAIT":
        base += 0.03
    if evidence_risk_count(candidate.vendor_health) >= 2:
        base -= 0.08
    if "no_tool_calls_detected" in set(candidate.quality_flags):
        base -= 0.15
    return _clamp(base)


def _infer_trigger_quality(candidate: PortfolioCandidate) -> float:
    quality = 0.45
    quality += min(len(candidate.trigger_conditions), 3) * 0.08
    if int(candidate.data_coverage.get("company_news_count", 0) or 0) > 0:
        quality += 0.12
    if int(candidate.data_coverage.get("disclosures_count", 0) or 0) > 0:
        quality += 0.05
    if evidence_risk_count(candidate.vendor_health) >= 2:
        quality -= 0.10
    if "no_tool_calls_detected" in set(candidate.quality_flags):
        quality -= 0.20
    return _clamp(quality)


def _infer_thesis_state(candidate: PortfolioCandidate, timing_readiness: float) -> str:
    if candidate.stance == "BEARISH" and candidate.entry_action == "EXIT":
        return "defensive_exit"
    if candidate.stance == "BULLISH" and candidate.entry_action in {"ADD", "STARTER"} and timing_readiness >= 0.65:
        return "constructive_and_actionable"
    if candidate.stance == "BULLISH":
        return "constructive_but_not_confirmed"
    if candidate.stance == "NEUTRAL":
        return "neutral_watch"
    return "low_quality"


def _reason_codes(candidate: PortfolioCandidate, thesis_state: str) -> list[str]:
    codes: list[str] = []
    if candidate.stance == "BULLISH":
        codes.append("bullish_thesis_intact")
    if candidate.stance == "BEARISH":
        codes.append("bearish_risk_active")
    if candidate.entry_action == "WAIT":
        codes.append("timing_not_confirmed")
    if candidate.is_held:
        codes.append("held_position_context")
    if evidence_risk_count(candidate.vendor_health) >= 2:
        codes.append(evidence_review_reason(candidate.vendor_health) or
                     ("optional_context_incomplete" if "request_evidence" in candidate.vendor_health else "high_fallback_count"))
    if "no_tool_calls_detected" in set(candidate.quality_flags):
        codes.append("tool_coverage_insufficient")
    if thesis_state == "constructive_but_not_confirmed":
        codes.append("conditional_trigger_preferred")
    return list(dict.fromkeys(codes))


def _review_required(candidate: PortfolioCandidate) -> bool:
    quality_flags = set(candidate.quality_flags)
    if "no_tool_calls_detected" in quality_flags:
        return True
    if "missing_analysis_for_held_position" in quality_flags:
        return True
    return evidence_review_reason(candidate.vendor_health) is not None


def _counter_evidence(candidate: PortfolioCandidate) -> list[str]:
    evidence: list[str] = []
    if evidence_risk_count(candidate.vendor_health) >= 2:
        evidence.append("필수 또는 보조 자료 일부 미확보" if "request_evidence" in candidate.vendor_health else "벤더 fallback 비중이 높음")
    if int(candidate.data_coverage.get("company_news_count", 0) or 0) == 0:
        evidence.append("company news coverage 부족")
    if "no_tool_calls_detected" in set(candidate.quality_flags):
        evidence.append("tool call telemetry 부족")
    return evidence


def _semantic_summary(candidate: PortfolioCandidate, thesis_state: str, timing_readiness: float) -> str:
    if thesis_state == "constructive_and_actionable":
        return "논지와 타이밍이 모두 우호적이라 즉시 실행 후보로 볼 수 있습니다."
    if thesis_state == "constructive_but_not_confirmed":
        return "논지는 우호적이지만 아직 실행 타이밍 확인이 부족해 조건부 후보로 두는 편이 안전합니다."
    if thesis_state == "defensive_exit":
        return "약세 리스크와 청산 논리가 동시에 강해 비중 축소 또는 청산 우선순위가 높습니다."
    if thesis_state == "neutral_watch" and timing_readiness < 0.3:
        return "방향성과 타이밍 모두 강하지 않아 관찰 중심이 적절합니다."
    return candidate.rationale


def _build_prompt(candidate: PortfolioCandidate, context: dict[str, Any]) -> str:
    compact_context = {
        "candidate": candidate.to_dict(),
        "analysis": {
            "decision": ((context.get("analysis") or {}).get("decision")),
            "quality_flags": ((context.get("analysis") or {}).get("quality_flags")),
            "tool_telemetry": ((context.get("analysis") or {}).get("tool_telemetry")),
        },
        "final_state_excerpt": {
            "investment_plan": ((context.get("final_state") or {}).get("investment_plan")),
            "trader_investment_plan": ((context.get("final_state") or {}).get("trader_investment_plan")),
            "portfolio_manager_decision": (
                ((context.get("final_state") or {}).get("risk_debate_state") or {}).get("judge_decision")
            ),
        },
    }
    return (
        "You are the semantic timing judge for a portfolio action table.\n"
        "Return exactly one JSON object and nothing else.\n"
        "Be conservative. If thesis is constructive but timing is incomplete, keep timing_readiness below 0.50.\n"
        "Schema: "
        '{"thesis_strength":0.0,"timing_readiness":0.0,"trigger_type":"breakout_confirmation | event_confirmation | risk_invalidation | allocation_rebalance | watch_only | exit_execution",'
        '"trigger_horizon":"intraday_to_days | days_to_weeks | weeks_to_months | immediate | unknown",'
        '"trigger_quality":0.0,"thesis_state":"constructive_and_actionable | constructive_but_not_confirmed | neutral_watch | defensive_exit | low_quality",'
        '"semantic_summary":"...","counter_evidence":["..."],"reason_codes":["snake_case"],"review_required":false}.\n'
        f"Candidate context JSON:\n{json.dumps(compact_context, ensure_ascii=False)}"
    )


def _create_semantic_llm(llm_settings: Any | None) -> Any | None:
    if llm_settings is None:
        return None
    provider = str(getattr(llm_settings, "provider", "") or "").strip().lower()
    model = str(
        getattr(llm_settings, "judge_model", "")
        or getattr(llm_settings, "deep_model", "")
        or ""
    ).strip()
    if not provider or not model:
        return None

    kwargs: dict[str, Any] = {}
    if provider == "codex":
        kwargs = codex_client_kwargs(llm_settings, role="judge")
    return create_llm_client(provider=provider, model=model, **kwargs).get_llm()


def _invoke_semantic_llm(llm: Any, prompt: str) -> Mapping[str, Any]:
    response = llm.invoke(prompt)
    content = getattr(response, "content", response)
    return _extract_json_object(content)


def _normalize_verdict(base: dict[str, Any], payload: Mapping[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    merged["thesis_strength"] = _clamp(_to_float(payload.get("thesis_strength"), base["thesis_strength"]))
    merged["timing_readiness"] = _clamp(_to_float(payload.get("timing_readiness"), base["timing_readiness"]))
    merged["trigger_type"] = _enum_or_default(
        payload.get("trigger_type"),
        {
            "breakout_confirmation",
            "event_confirmation",
            "risk_invalidation",
            "allocation_rebalance",
            "watch_only",
            "exit_execution",
        },
        base["trigger_type"],
    )
    merged["trigger_horizon"] = _enum_or_default(
        payload.get("trigger_horizon"),
        {"intraday_to_days", "days_to_weeks", "weeks_to_months", "immediate", "unknown"},
        base["trigger_horizon"],
    )
    merged["trigger_quality"] = _clamp(_to_float(payload.get("trigger_quality"), base["trigger_quality"]))
    merged["thesis_state"] = _enum_or_default(
        payload.get("thesis_state"),
        {
            "constructive_and_actionable",
            "constructive_but_not_confirmed",
            "neutral_watch",
            "defensive_exit",
            "low_quality",
        },
        base["thesis_state"],
    )
    merged["semantic_summary"] = str(payload.get("semantic_summary") or base["semantic_summary"]).strip()
    merged["counter_evidence"] = _normalize_string_list(payload.get("counter_evidence"), base["counter_evidence"])
    merged["reason_codes"] = _normalize_string_list(payload.get("reason_codes"), base["reason_codes"])
    merged["review_required"] = bool(payload.get("review_required", base["review_required"]))
    return merged


def _extract_json_object(payload: Any) -> Mapping[str, Any]:
    if isinstance(payload, Mapping):
        return payload
    if not isinstance(payload, str) or not payload.strip():
        raise ValueError("semantic judge payload must be a non-empty JSON string")

    text = payload.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, Mapping):
            return parsed
    except JSONDecodeError:
        pass

    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(text[index:])
        except JSONDecodeError:
            continue
        if isinstance(parsed, Mapping):
            return parsed
    raise ValueError("semantic judge did not return a JSON object")


def _normalize_string_list(value: Any, default: list[str]) -> list[str]:
    if not isinstance(value, list):
        return list(default)
    normalized = [str(item).strip() for item in value if str(item).strip()]
    return normalized or list(default)


def _enum_or_default(value: Any, allowed: set[str], default: str) -> str:
    text = str(value or "").strip()
    return text if text in allowed else default


def _to_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _clamp(value: float) -> float:
    return max(0.0, min(float(value), 1.0))
