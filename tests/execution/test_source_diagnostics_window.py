"""The source-age window is parametrized; its default stays 120 s for every other consumer."""
import ast
from datetime import timedelta
import inspect

import pytest

from tradingagents.execution import paper_runtime, refresh_runtime, source_handoff
from tradingagents.execution.source_diagnostics import diagnose_source
from tests.execution.test_refresh_evidence_age import _run_with_ages
from tests.execution.test_refresh_runtime import AT


def _diagnose(tmp_path, age, **kwargs):
    # The source was generated "now" (well inside its separate 600 s window); only the row is old.
    run = _run_with_ages(tmp_path, f"age-{age}", AT, [age])
    return diagnose_source(run, AT, include_proposals=False, **kwargs)


def test_default_window_is_120_seconds_exclusive(tmp_path):
    assert inspect.signature(diagnose_source).parameters["max_age_seconds"].default == 120
    assert _diagnose(tmp_path, 119)["blockers"] == []
    for age in (120, 121):
        result = _diagnose(tmp_path, age)
        assert result["blockers"] == ["SOURCE_SIGNALS_EXPIRED_OR_UNDATED"] and result["fresh_rows"] == 0


@pytest.mark.parametrize("age, fresh", [(121, True), (150, True), (239, True), (240, False), (241, False)])
def test_extended_window_is_strict_and_applies_only_when_requested(tmp_path, age, fresh):
    result = _diagnose(tmp_path, age, max_age_seconds=240)
    assert (result["fresh_rows"] == 1) is fresh
    assert result["blockers"] == ([] if fresh else ["SOURCE_SIGNALS_EXPIRED_OR_UNDATED"])
    # The same rows are still expired for a caller that does not opt in.
    assert _diagnose(tmp_path, age)["blockers"] == ["SOURCE_SIGNALS_EXPIRED_OR_UNDATED"]


def test_execution_window_of_the_generated_stamp_is_not_widened(tmp_path):
    run = _run_with_ages(tmp_path, "old-generation", AT - timedelta(seconds=600), [0])
    result = diagnose_source(run, AT, include_proposals=False, max_age_seconds=240)
    assert result["blockers"] == ["SOURCE_EXECUTION_EXPIRED"]


def test_other_consumers_do_not_opt_in_to_the_extended_window():
    for module in (paper_runtime, refresh_runtime, source_handoff):
        calls = [node for node in ast.walk(ast.parse(inspect.getsource(module)))
                 if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "diagnose_source"]
        assert calls, module.__name__
        assert all(keyword.arg != "max_age_seconds" for call in calls for keyword in call.keywords), module.__name__
