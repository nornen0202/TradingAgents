import json

import pytest

from tradingagents.agents.utils.decision_retry import invoke_structured_decision_with_retry


def _valid_decision() -> str:
    return json.dumps(
        {
            "rating": "HOLD",
            "portfolio_stance": "NEUTRAL",
            "entry_action": "WAIT",
            "setup_quality": "DEVELOPING",
            "confidence": 0.6,
            "time_horizon": "medium",
            "entry_logic": "Wait for confirmation above resistance.",
            "exit_logic": "Exit if support fails.",
            "position_sizing": "Keep size modest until confirmation.",
            "risk_limits": "Use defined support as invalidation.",
            "catalysts": ["Earnings follow-through"],
            "invalidators": ["Support break"],
            "watchlist_triggers": ["Breakout on volume"],
            "data_coverage": {
                "company_news_count": 0,
                "disclosures_count": 0,
                "social_source": "unavailable",
                "macro_items_count": 0,
            },
        }
    )


class _Response:
    def __init__(self, content: str):
        self.content = content


class _RepairingLLM:
    def __init__(self):
        self.calls = []
        self.responses = [
            _Response('{"rating":"HOLD"}'),
            _Response(_valid_decision()),
        ]

    def invoke(self, prompt):
        self.calls.append(prompt)
        return self.responses.pop(0)


def test_bad_entry_conditions_do_not_trigger_repair_or_change_the_judgment():
    llm = _RepairingLLM()
    buy = json.loads(_valid_decision()) | {"rating": "BUY", "entry_action": "ADD", "conviction_score": 88}
    llm.responses = [_Response(json.dumps(buy | {"entry_conditions": {"direction": "above"}}))]
    _, result = invoke_structured_decision_with_retry(llm, "Decide.", context="portfolio manager")
    normalized = json.loads(result)
    assert len(llm.calls) == 1
    assert (normalized["rating"], normalized["entry_action"], normalized["conviction_score"]) == ("BUY", "ADD", 88)
    assert normalized["entry_conditions"] == {"invalid": True}


@pytest.mark.parametrize("replacement", [{}, {"entry_conditions": None}])
def test_repair_cannot_drop_a_previously_declared_entry_condition(replacement):
    llm = _RepairingLLM()
    incomplete = {"rating": "HOLD", "entry_conditions": dict(price_level=100, direction="above", close_confirm=True,
                  volume_confirm=True, retest_next_session=True, no_open_buy=True)}
    llm.responses = [_Response(json.dumps(incomplete)), _Response('{"rating":"HOLD"}'),
                     _Response(json.dumps(json.loads(_valid_decision()) | replacement))]
    _, result = invoke_structured_decision_with_retry(llm, "Decide.", context="portfolio manager")
    normalized = json.loads(result)
    assert normalized["rating"] == "HOLD" and normalized["entry_conditions"] == {"invalid": True}
    assert '"entry_conditions": null' in llm.calls[1]


@pytest.mark.parametrize("original,blocked", [
    ('{"entry_conditions": {"price_level": 100},', True),
    ('{"rating": "HOLD", "notes": {"entry_conditions": true}}', False),
    ('{"rating": "HOLD", "entry_conditions": null}', False),
])
def test_only_declared_entry_conditions_survive_repair(original, blocked):
    llm = _RepairingLLM()
    llm.responses = [_Response(original), _Response(_valid_decision())]
    _, result = invoke_structured_decision_with_retry(llm, "Decide.", context="portfolio manager")
    assert json.loads(result).get("entry_conditions") == ({"invalid": True} if blocked else None)


@pytest.mark.parametrize("score", ["81", 81.0, -1, 101, True])
def test_invalid_conviction_score_keeps_buy_without_retry(score):
    buy = {**json.loads(_valid_decision()), "rating": "BUY", "portfolio_stance": "BULLISH", "entry_action": "ADD"}

    def decide(conviction):
        llm = _RepairingLLM()
        llm.responses = [_Response(json.dumps({**buy, "conviction_score": conviction}))] * 4
        _, decision = invoke_structured_decision_with_retry(llm, "Decide.", context="portfolio manager final decision")
        assert len(llm.calls) == 1
        return json.loads(decision)

    valid = decide(81)
    assert (valid["rating"], valid["entry_action"], valid["conviction_score"]) == ("BUY", "ADD", 81)
    assert decide(score) == {**valid, "conviction_score": None}


def test_structured_decision_retry_repairs_missing_required_fields_for_message_prompts():
    llm = _RepairingLLM()

    response, decision_json = invoke_structured_decision_with_retry(
        llm,
        [{"role": "system", "content": "Return a decision."}],
        context="trader execution plan",
    )

    parsed = json.loads(decision_json)
    assert response.content == _valid_decision()
    assert parsed["rating"] == "HOLD"
    assert len(llm.calls) == 2
    assert llm.calls[1][-2]["role"] == "assistant"
    assert llm.calls[1][-2]["content"] == '{"rating":"HOLD"}'
    assert "missing required fields" in llm.calls[1][-1]["content"].lower()
    assert "return only json" in llm.calls[1][-1]["content"].lower()


def test_structured_decision_retry_allows_two_repairs_by_default():
    llm = _RepairingLLM()
    llm.responses = [
        _Response('{"rating":"HOLD"}'),
        _Response('{"rating":"HOLD","confidence":0.5}'),
        _Response(_valid_decision()),
    ]

    _response, decision_json = invoke_structured_decision_with_retry(
        llm,
        [{"role": "system", "content": "Return a decision."}],
        context="trader execution plan",
    )

    parsed = json.loads(decision_json)
    assert parsed["rating"] == "HOLD"
    assert len(llm.calls) == 3
    assert '"portfolio_stance"' in llm.calls[1][-1]["content"]
    assert '"entry_logic"' in llm.calls[2][-1]["content"]


def test_structured_decision_retry_allows_three_repairs_by_default():
    llm = _RepairingLLM()
    llm.responses = [
        _Response('{"rating":"HOLD"}'),
        _Response('{"rating":"HOLD","confidence":0.5}'),
        _Response('{"rating":"HOLD","confidence":0.5,"time_horizon":"medium"}'),
        _Response(_valid_decision()),
    ]

    _response, decision_json = invoke_structured_decision_with_retry(
        llm,
        [{"role": "system", "content": "Return a decision."}],
        context="portfolio manager final decision",
    )

    parsed = json.loads(decision_json)
    assert parsed["rating"] == "HOLD"
    assert len(llm.calls) == 4


def test_structured_decision_retry_returns_safe_fallback_for_codex_provider_marker():
    class FallbackLLM:
        def invoke(self, prompt):
            return _Response(
                "TRADINGAGENTS_CODEX_FALLBACK_RESPONSE\n"
                "Codex app-server did not return a response before timeout."
            )

    _response, decision_json = invoke_structured_decision_with_retry(
        FallbackLLM(),
        [{"role": "system", "content": "Return a decision."}],
        context="portfolio manager final decision",
    )

    parsed = json.loads(decision_json)
    assert parsed["rating"] == "NO_TRADE"
    assert parsed["entry_action"] == "WAIT"
    assert "CODEX_PROVIDER_UNAVAILABLE" in parsed["risk_action_reason_codes"]


def test_structured_decision_retry_returns_safe_fallback_after_exhausted_repairs():
    class InvalidLLM:
        def __init__(self):
            self.calls = 0

        def invoke(self, prompt):
            self.calls += 1
            return _Response('{"rating":"HOLD"}')

    llm = InvalidLLM()
    _response, decision_json = invoke_structured_decision_with_retry(
        llm,
        [{"role": "system", "content": "Return a decision."}],
        context="research manager investment plan",
        max_retries=1,
    )

    parsed = json.loads(decision_json)
    assert parsed["rating"] == "NO_TRADE"
    assert llm.calls == 2
    assert parsed["risk_action_reason_codes"] == ["STRUCTURED_DECISION_INVALID"]
    assert "Codex" not in parsed["entry_logic"]
    assert "schema" in parsed["invalidators"][0]


def test_structured_decision_retry_keeps_transport_failure_distinct_from_invalid_decision():
    class UnavailableLLM:
        def invoke(self, prompt):
            raise RuntimeError("Timed out waiting for Codex app-server")

    _response, decision_json = invoke_structured_decision_with_retry(
        UnavailableLLM(),
        "Return a decision.",
        context="portfolio manager final decision",
    )

    parsed = json.loads(decision_json)
    assert parsed["risk_action_reason_codes"] == ["CODEX_PROVIDER_UNAVAILABLE"]


def test_structured_decision_retry_does_not_relabel_unrecognized_provider_errors():
    class FailingLLM:
        def invoke(self, prompt):
            raise RuntimeError("Authentication failed")

    with pytest.raises(RuntimeError, match="Authentication failed"):
        invoke_structured_decision_with_retry(
            FailingLLM(), "Return a decision.", context="trader execution plan"
        )
