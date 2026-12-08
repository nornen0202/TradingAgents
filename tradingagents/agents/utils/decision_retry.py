from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from tradingagents.schemas import StructuredDecisionValidationError, ensure_structured_decision_json
from tradingagents.schemas.decision import _extract_json_object
from .decision_provenance import mark_trace_unverified, record_decision_input as _record_decision_input

_CODEX_FALLBACK_MARKER = "TRADINGAGENTS_CODEX_FALLBACK_RESPONSE"


def record_decision_input(*args, **kwargs):
    try:
        _record_decision_input(*args, **kwargs)
    except Exception:
        mark_trace_unverified()


def invoke_structured_decision_with_retry(
    llm: Any,
    prompt: str | Sequence[BaseMessage | Mapping[str, Any]],
    *,
    context: str,
    max_retries: int = 3,
) -> tuple[Any, str]:
    """Invoke an LLM and repair structured-decision validation failures."""
    try:
        response = llm.invoke(prompt)
    except Exception as exc:
        if not _is_recoverable_codex_provider_error(exc):
            record_decision_input(context, 0, "PROVIDER_EXCEPTION")
            raise
        decision_json = _fallback_structured_decision_json(context=context, reason=str(exc))
        record_decision_input(context, 0, "PROVIDER_FALLBACK", normalized=decision_json)
        return AIMessage(content=decision_json), decision_json
    last_content = str(getattr(response, "content", "") or "")
    last_error: StructuredDecisionValidationError | None = None
    had_entry_conditions = False

    for _attempt in range(max(0, max_retries) + 1):
        if _is_codex_fallback_response(last_content):
            decision_json = _fallback_structured_decision_json(context=context, reason=last_content,
                                                               had_entry_conditions=had_entry_conditions)
            record_decision_input(context, _attempt, "PROVIDER_FALLBACK", text=last_content, normalized=decision_json)
            return response, decision_json
        try:
            fields = _extract_json_object(last_content)
            if had_entry_conditions and fields.get("entry_conditions") is None:
                fields = {**fields, "entry_conditions": {"invalid": True}}
            decision_json = ensure_structured_decision_json(fields)
            record_decision_input(context, _attempt, "VALIDATED_REPAIR" if _attempt else "VALIDATED_INITIAL",
                                  text=last_content, normalized=decision_json)
            return response, decision_json
        except StructuredDecisionValidationError as exc:
            had_entry_conditions = had_entry_conditions or _declared_entry_conditions(last_content)
            last_error = exc
            record_decision_input(context, _attempt, "VALIDATION_REJECTED", text=last_content)
            if _attempt >= max(0, max_retries):
                decision_json = _fallback_structured_decision_json(
                    context=context,
                    reason=str(exc),
                    reason_code="STRUCTURED_DECISION_INVALID",
                    had_entry_conditions=had_entry_conditions,
                )
                record_decision_input(context, _attempt, "STRUCTURAL_FALLBACK", normalized=decision_json)
                return AIMessage(content=decision_json), decision_json
            repair_prompt = _build_repair_prompt(
                context=context,
                validation_error=str(exc),
                invalid_response=last_content,
            )
            try:
                response = llm.invoke(_append_repair_request(prompt, last_content, repair_prompt))
            except Exception as repair_exc:
                if not _is_recoverable_codex_provider_error(repair_exc):
                    record_decision_input(context, _attempt + 1, "PROVIDER_EXCEPTION")
                    raise
                decision_json = _fallback_structured_decision_json(context=context, reason=str(repair_exc),
                                                                   had_entry_conditions=had_entry_conditions)
                record_decision_input(context, _attempt + 1, "PROVIDER_FALLBACK", normalized=decision_json)
                return AIMessage(content=decision_json), decision_json
            last_content = str(getattr(response, "content", "") or "")

    raise last_error or StructuredDecisionValidationError("Structured decision validation failed.")


def _declared_entry_conditions(content: str) -> bool:
    try:
        fields, _ = json.JSONDecoder().raw_decode(content[content.index("{"):])
    except ValueError:
        # A truncated outer object can still declare a constraint that repair must preserve.
        return bool(re.search(r'"entry_conditions"\s*:\s*(?!null\b)\S', content))
    return fields.get("entry_conditions") is not None


def _build_repair_prompt(*, context: str, validation_error: str, invalid_response: str) -> str:
    skeleton = _required_decision_skeleton()
    return (
        f"The previous {context} response failed TradingAgents structured-decision validation: "
        f"{validation_error}\n\n"
        "Repair the response now. Preserve the investment conclusion when possible, but return "
        "one complete JSON object that includes every required field from the decision schema. "
        "Preserve any original entry_conditions with price_level, direction, close_confirm, volume_confirm, "
        "retest_next_session and no_open_buy. Use null only when no entry conditions were supplied. "
        "Return only JSON, with no markdown fences or prose. Use this top-level JSON shape and "
        "fill every placeholder with specific, evidence-grounded content:\n"
        f"{skeleton}\n\n"
        f"Previous invalid response:\n{invalid_response}"
    )


def _required_decision_skeleton() -> str:
    return (
        "{\n"
        '  "rating": "HOLD",\n'
        '  "portfolio_stance": "NEUTRAL",\n'
        '  "entry_action": "WAIT",\n'
        '  "conditional_entry_action": "NONE",\n'
        '  "conditional_entry_valid_until": null,\n'
        '  "entry_conditions": null,\n'
        '  "setup_quality": "DEVELOPING",\n'
        '  "confidence": 0.50,\n'
        '  "time_horizon": "medium",\n'
        '  "entry_logic": "State the entry condition.",\n'
        '  "exit_logic": "State the exit or stop condition.",\n'
        '  "position_sizing": "State the sizing rule.",\n'
        '  "risk_limits": "State the risk limit.",\n'
        '  "catalysts": ["List concrete bullish or neutral catalysts."],\n'
        '  "invalidators": ["List concrete invalidation conditions."],\n'
        '  "watchlist_triggers": ["List concrete trigger conditions."],\n'
        '  "data_coverage": {\n'
        '    "company_news_count": 0,\n'
        '    "disclosures_count": 0,\n'
        '    "social_source": "unavailable",\n'
        '    "macro_items_count": 0\n'
        "  }\n"
        "}"
    )


def _append_repair_request(
    prompt: str | Sequence[BaseMessage | Mapping[str, Any]],
    invalid_response: str,
    repair_prompt: str,
) -> str | list[BaseMessage | Mapping[str, Any]]:
    if isinstance(prompt, str):
        return f"{prompt}\n\n{repair_prompt}"

    repaired: list[BaseMessage | Mapping[str, Any]] = list(prompt)
    if repaired and isinstance(repaired[0], BaseMessage):
        repaired.append(AIMessage(content=invalid_response))
        repaired.append(HumanMessage(content=repair_prompt))
    else:
        repaired.append({"role": "assistant", "content": invalid_response})
        repaired.append({"role": "user", "content": repair_prompt})
    return repaired


def _is_codex_fallback_response(content: str) -> bool:
    return _CODEX_FALLBACK_MARKER in str(content or "")


def _is_recoverable_codex_provider_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return (
        "timed out waiting for codex app-server" in text
        or "codex app-server closed unexpectedly" in text
        or "codex returned malformed structured output" in text
    )


def _fallback_structured_decision_json(
    *, context: str, reason: str, reason_code: str = "CODEX_PROVIDER_UNAVAILABLE", had_entry_conditions: bool = False
) -> str:
    provider_unavailable = reason_code == "CODEX_PROVIDER_UNAVAILABLE"
    cause = "Codex provider fallback" if provider_unavailable else "structured-output validation fallback"
    invalidator = (
        "Codex provider timeout or malformed structured output prevented validated analysis."
        if provider_unavailable else
        "The LLM decision did not satisfy the required schema after bounded repair attempts."
    )
    payload = {
        **({"entry_conditions": {"invalid": True}} if had_entry_conditions else {}),
        "rating": "NO_TRADE",
        "portfolio_stance": "NEUTRAL",
        "entry_action": "WAIT",
        "risk_action": "NONE",
        "risk_action_reason": "No validated LLM decision was available for this step.",
        "risk_action_reason_codes": [reason_code],
        "risk_action_confidence": 0.1,
        "risk_action_level": None,
        "profit_taking_plan": {"enabled": False, "reason_codes": [reason_code]},
        "setup_quality": "WEAK",
        "confidence": 0.1,
        "time_horizon": "short",
        "entry_logic": (
            f"Do not initiate a new trade from the {context}; {cause} was used "
            "because no validated LLM synthesis was available."
        ),
        "exit_logic": "Keep existing risk controls unchanged and rerun the analysis before making a new decision.",
        "position_sizing": "Use 0% new capital until a validated analysis succeeds.",
        "risk_limits": "Treat this as a watchlist-only placeholder; require a successful rerun before execution.",
        "catalysts": ["Successful rerun with validated analyst and decision output."],
        "invalidators": [invalidator],
        "watchlist_triggers": ["Rerun the analysis and require a schema-validated decision before execution."],
        "data_coverage": {
            "company_news_count": 0,
            "disclosures_count": 0,
            "social_source": "unavailable",
            "macro_items_count": 0,
        },
        "execution_levels": {
            "intraday_pilot_rule": "No pilot entry while the decision is an unvalidated fallback.",
            "close_confirm_rule": "Require a successful rerun before any close-confirmed entry.",
            "next_day_followthrough_rule": "Reassess on the next run with validated data and LLM synthesis.",
            "failed_breakout_rule": "Block new buying until a validated decision is available.",
            "trim_rule": "Use existing portfolio risk rules; this fallback does not create a new trim signal.",
            "levels": [],
            "min_relative_volume": None,
            "vwap_required": False,
            "earliest_pilot_time_local": "10:30",
            "funding_priority": "low",
            "entry_window": "mid",
            "trigger_quality": "weak",
        },
        "fallback_reason": str(reason or "")[:500],
    }
    return ensure_structured_decision_json(json.dumps(payload, ensure_ascii=False))
