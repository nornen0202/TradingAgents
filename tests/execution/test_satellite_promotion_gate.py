"""Offline fixtures for the satellite promotion gate and the C1 JSON contract."""

from dataclasses import replace
from hashlib import sha256
import json
import math
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tradingagents.execution import satellite_promotion
from tradingagents.execution.satellite_promotion import (
    LaneRecord,
    PromotionCriteria,
    _code_revision,
    evaluate_satellite_promotion,
    lane_record_from_metrics,
    lane_record_from_replay,
    load_promotion_criteria,
)


@pytest.fixture
def lane():
    return LaneRecord(
        name="rules_only",
        evidence="forward",
        sessions=63,
        initial_capital=10_000_000.0,
        total_return_pct=12.0,
        max_drawdown_pct=-4.0,
        benchmark_ticker="069500",
        benchmark_return_pct=8.0,
        benchmark_max_drawdown_pct=-9.0,
        trade_notionals=(500_000.0,) * 40,
        trade_net_pnls=(60_000.0,) * 24 + (-30_000.0,) * 16,
        average_exposure_pct=60.0,
        trade_exit_reasons=("목표가 달성 (10,000.00)",) * 24 + ("손절가 도달 (9,000.00)",) * 16,
        market="KR",
    )


def _write_audit(path, *, market="KR", verdict="PASS"):
    path.write_text(json.dumps({"parameters": {"market": market}, "gate": {"verdict": verdict}}), encoding="utf-8")
    return path


@pytest.fixture
def passing_audit(tmp_path):
    return _write_audit(tmp_path / "signal_alpha.json")


@pytest.fixture
def fresh_code_revision():
    _code_revision.cache_clear()
    yield
    _code_revision.cache_clear()


@pytest.fixture
def revision_checkout(tmp_path, monkeypatch, fresh_code_revision):
    monkeypatch.setattr(satellite_promotion, "__file__", str(tmp_path / "tradingagents/execution/satellite_promotion.py"))
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_SHA", raising=False)
    return tmp_path


def _blocker(result, code):
    return next(blocker for blocker in result["blockers"] if blocker["code"] == code)


@pytest.mark.parametrize(("total_return", "eligible"), [(6.0, False), (6.5, False), (6.6, True)])
def test_default_exposure_adjusted_excess_requires_more_than_one_and_a_half_points(
        lane, passing_audit, total_return, eligible):
    fully_invested = replace(lane, total_return_pct=total_return, benchmark_return_pct=5.0, average_exposure_pct=100.0)
    result = evaluate_satellite_promotion(fully_invested, signal_audit_path=passing_audit)

    assert result["eligible"] is eligible
    codes = {blocker["code"] for blocker in result["blockers"]}
    assert ("EXPOSURE_ADJUSTED_EXCESS_TOO_LOW" in codes) is not eligible


def test_down_market_cash_lane_fails_exposure_adjusted_excess(lane, passing_audit):
    cash_lane = replace(lane, total_return_pct=-2.0, benchmark_return_pct=-20.0,
                        max_drawdown_pct=-1.0, benchmark_max_drawdown_pct=-20.0, average_exposure_pct=5.0)
    result = evaluate_satellite_promotion(cash_lane, signal_audit_path=passing_audit)

    assert not result["eligible"]
    assert result["measured"]["excess_return_pct"] == 18.0
    assert result["measured"]["exposure_adjusted_benchmark_return_pct"] == -1.0
    assert result["measured"]["exposure_adjusted_excess_pct"] == -1.0
    blocker = _blocker(result, "EXPOSURE_ADJUSTED_EXCESS_TOO_LOW")
    assert blocker["message"]
    assert (blocker["actual"], blocker["threshold"], blocker["status"]) == (-1.0, 1.5, "FAIL")


def test_positive_adjusted_excess_pf_trade_count_and_signal_pass(lane, passing_audit, fresh_code_revision):
    result = evaluate_satellite_promotion(lane, signal_audit_path=passing_audit)

    assert result["eligible"] and result["blockers"] == []
    assert result["schema"] == "tradingagents.satellite-promotion/v1"
    assert result["measured"]["sized_closed_trades"] == result["criteria"]["min_closed_trades"] == 40
    assert result["measured"]["profit_factor"] == 3.0
    assert result["measured"]["exposure_adjusted_excess_pct"] == pytest.approx(7.2)
    assert result["measured"]["signal_audit"] == {
        "status": "AVAILABLE", "market": "KR", "verdict": "PASS",
        "schema": None, "as_of": None, "start": None, "end": None,
    }
    assert set(result["code_revision"]) == {"head", "dirty", "reason"}
    assert result["input_hashes"]["signal_audit_sha256"] == sha256(passing_audit.read_bytes()).hexdigest()
    assert len(result["input_hashes"]["lane_record_sha256"]) == 64
    assert len(result["input_hashes"]["criteria_sha256"]) == 64


def test_exposure_adjusted_excess_is_strict_and_missing_exposure_is_unknown(lane, passing_audit):
    equal = replace(lane, total_return_pct=-1.0, benchmark_return_pct=-20.0, average_exposure_pct=5.0,
                    max_drawdown_pct=-1.0, benchmark_max_drawdown_pct=-20.0)
    result = evaluate_satellite_promotion(equal, PromotionCriteria(min_total_return_pct=-2.0),
                                          signal_audit_path=passing_audit)
    assert [blocker["code"] for blocker in result["blockers"]] == ["EXPOSURE_ADJUSTED_EXCESS_TOO_LOW"]
    assert _blocker(result, "EXPOSURE_ADJUSTED_EXCESS_TOO_LOW")["actual"] == 0.0

    criteria = PromotionCriteria(require_exposure_adjusted_drawdown=False)
    result = evaluate_satellite_promotion(replace(lane, average_exposure_pct=None), criteria,
                                          signal_audit_path=passing_audit)
    assert _blocker(result, "EXPOSURE_UNAVAILABLE")["status"] == "UNKNOWN"


@pytest.mark.parametrize(("stop_count", "eligible"), [(60, True), (61, False)])
def test_stop_exit_share_uses_all_closed_trades(lane, passing_audit, stop_count, eligible):
    stop_reasons = ("손절가 도달 (9,000.00)", "절대 손절 한도 도달 (-7.1%)", "AI 리스크 청산 (STOP_LOSS)")
    other_reasons = ("목표가 달성 (10,000.00)", "AI 리스크 청산 (EXIT)", "주도주 고점 대비 -8.0% 트레일링 청산")
    reasons = (stop_reasons * 21)[:stop_count] + (other_reasons * 14)[:100 - stop_count]
    # The 60 small trades count in the exit share, and only the 40 sizeable trades satisfy the sample floor.
    record = replace(lane, trade_notionals=(50_000.0,) * 60 + (500_000.0,) * 40,
                     trade_net_pnls=(60_000.0,) * 75 + (-30_000.0,) * 25, trade_exit_reasons=reasons)
    result = evaluate_satellite_promotion(record, signal_audit_path=passing_audit)
    assert result["eligible"] is eligible
    assert result["measured"]["stop_exit_share_pct"] == stop_count
    if not eligible:
        blocker = _blocker(result, "STOP_EXIT_SHARE_TOO_HIGH")
        assert (blocker["actual"], blocker["threshold"]) == (61.0, 60.0)


@pytest.mark.parametrize("reason", [None, " ", "UNKNOWN"])
def test_missing_exit_reason_is_unknown(lane, passing_audit, reason):
    record = replace(lane, trade_exit_reasons=lane.trade_exit_reasons[:-1] + (reason,))
    result = evaluate_satellite_promotion(record, signal_audit_path=passing_audit)

    assert not result["eligible"]
    assert result["measured"]["stop_exit_share_pct"] is None
    assert _blocker(result, "STOP_EXIT_SHARE_UNAVAILABLE")["status"] == "UNKNOWN"


def test_unknown_exit_reason_blocks_stop_share(lane, passing_audit):
    record = replace(lane, trade_exit_reasons=lane.trade_exit_reasons[:-1] + ("stop loss hit",))
    result = evaluate_satellite_promotion(record, signal_audit_path=passing_audit)

    assert not result["eligible"]
    assert result["measured"]["stop_exit_share_pct"] is None
    assert _blocker(result, "STOP_EXIT_SHARE_UNAVAILABLE")["status"] == "UNKNOWN"


def test_all_known_non_stop_exit_labels_allow_promotion(lane, passing_audit):
    reasons = (
        "목표가 달성 (10,000.00)",
        "AI 리스크 청산 (EXIT)",
        "주도주 본전 보호선 이탈",
        "주도주 고점 대비 -8.0% 트레일링 청산",
        " 15일 보유 손실 시간청산 (-2.10%) ",
    )
    record = replace(lane, trade_exit_reasons=reasons * 8)
    result = evaluate_satellite_promotion(record, signal_audit_path=passing_audit)

    assert result["eligible"]
    assert result["measured"]["stop_exit_share_pct"] == 0.0


def test_unrecognized_cut_loss_majority_never_passes(lane, passing_audit):
    record = replace(lane, trade_notionals=(500_000.0,) * 100,
                     trade_net_pnls=(60_000.0,) * 39 + (-30_000.0,) * 61,
                     trade_exit_reasons=("CUT_LOSS",) * 61 + ("TARGET",) * 39)
    result = evaluate_satellite_promotion(record, signal_audit_path=passing_audit)

    assert not result["eligible"]
    assert result["measured"]["stop_exit_share_pct"] is None
    assert [blocker["code"] for blocker in result["blockers"]] == ["STOP_EXIT_SHARE_UNAVAILABLE"]


@pytest.mark.parametrize("supplied_path", [False, True])
def test_missing_signal_audit_blocks(lane, tmp_path, supplied_path):
    path = tmp_path / "missing.json" if supplied_path else None
    result = evaluate_satellite_promotion(lane, signal_audit_path=path)

    assert not result["eligible"]
    assert _blocker(result, "SIGNAL_AUDIT_NOT_AVAILABLE")["status"] == "NOT_AVAILABLE"
    assert result["input_hashes"]["signal_audit_sha256"] is None


@pytest.mark.parametrize("contents", [
    b"{", b"\xff", b"[]", b'{"market": "KR", "verdict": "PASS"}',
    b'{"parameters": {"market": "KR"}, "gate": {}}',
    b'{"parameters": {"market": "KR"}, "gate": {"verdict": "UNKNOWN"}}',
])
def test_unreadable_signal_audit_blocks(lane, tmp_path, contents):
    path = tmp_path / "signal_alpha.json"
    path.write_bytes(contents)
    result = evaluate_satellite_promotion(lane, signal_audit_path=path)

    assert not result["eligible"]
    assert _blocker(result, "SIGNAL_AUDIT_UNREADABLE")["status"] == "UNKNOWN"
    assert result["input_hashes"]["signal_audit_sha256"] == sha256(contents).hexdigest()


@pytest.mark.parametrize(("audit_market", "verdict", "code"), [
    ("US", "PASS", "SIGNAL_AUDIT_MARKET_MISMATCH"),
    ("KR", "FAIL", "SIGNAL_AUDIT_VERDICT_MISMATCH"),
    ("KR", "INCONCLUSIVE", "SIGNAL_AUDIT_VERDICT_MISMATCH"),
])
def test_signal_audit_requires_matching_market_and_verdict(lane, tmp_path, audit_market, verdict, code):
    path = _write_audit(tmp_path / "signal_alpha.json", market=audit_market, verdict=verdict)
    result = evaluate_satellite_promotion(lane, signal_audit_path=path)

    assert not result["eligible"]
    blocker = _blocker(result, code)
    assert blocker["actual"] != blocker["threshold"]


def test_signal_audit_provenance_is_optional_and_informational(lane, passing_audit):
    dates = {"as_of": "2026-12-02T15:30:00+09:00", "start": "2026-01-01", "end": "2026-11-30"}
    absent = evaluate_satellite_promotion(lane, signal_audit_path=passing_audit)
    for key in ("schema", *dates):
        assert absent["measured"]["signal_audit"][key] is None

    schema = "fixture.signal-alpha/v99"
    data = {"schema": schema, "parameters": {"market": "KR", **dates}, "gate": {"verdict": "PASS"}}
    passing_audit.write_text(json.dumps(data), encoding="utf-8")
    present = evaluate_satellite_promotion(lane, signal_audit_path=passing_audit)

    assert present["eligible"] and absent["eligible"]
    assert present["measured"]["signal_audit"] == {
        "status": "AVAILABLE", "market": "KR", "verdict": "PASS", "schema": schema, **dates,
    }


def test_code_revision_without_git_records_reason(revision_checkout, monkeypatch):
    git = Mock()
    monkeypatch.setattr(satellite_promotion.subprocess, "run", git)

    assert _code_revision() == {"head": None, "dirty": None, "reason": "source checkout has no .git entry"}
    git.assert_not_called()


@pytest.mark.parametrize("matching_head", [False, True])
def test_code_revision_prefers_supplied_source_sha(revision_checkout, monkeypatch, matching_head):
    (revision_checkout / ".git").mkdir()
    checkout_head = "a" * 40
    supplied = checkout_head if matching_head else "b" * 40
    monkeypatch.setenv("TRADINGAGENTS_SOURCE_SHA", f" {supplied} ")
    git = Mock(return_value=SimpleNamespace(stdout=f"# branch.oid {checkout_head}\n? source.py\n"))
    monkeypatch.setattr(satellite_promotion.subprocess, "run", git)

    assert _code_revision() == {
        "head": supplied,
        "dirty": True if matching_head else None,
        "reason": None if matching_head else "TRADINGAGENTS_SOURCE_SHA differs from checkout HEAD",
    }


def test_two_evaluations_share_cached_code_revision(lane, passing_audit, revision_checkout, monkeypatch):
    (revision_checkout / ".git").mkdir()
    head = "a" * 40
    git = Mock(return_value=SimpleNamespace(stdout=f"# branch.oid {head}\n"))
    monkeypatch.setattr(satellite_promotion.subprocess, "run", git)

    first = evaluate_satellite_promotion(lane, signal_audit_path=passing_audit)
    second = evaluate_satellite_promotion(lane, signal_audit_path=passing_audit)

    assert first["code_revision"] == second["code_revision"] == {"head": head, "dirty": False, "reason": None}
    assert first["code_revision"] is not second["code_revision"]
    git.assert_called_once()


@pytest.mark.parametrize("field", ["average_exposure_pct", "total_return_pct", "trade_net_pnls", "sessions"])
def test_non_finite_metrics_still_block(lane, passing_audit, field):
    value = lane.trade_net_pnls[:-1] + (math.nan,) if field == "trade_net_pnls" else math.nan
    result = evaluate_satellite_promotion(replace(lane, **{field: value}), signal_audit_path=passing_audit)

    assert not result["eligible"]
    assert _blocker(result, "NON_FINITE_METRICS")["actual"][field] == "nan"
    json.dumps(result, allow_nan=False)


def test_legacy_criteria_file_preserves_values_and_inherits_new_defaults(tmp_path):
    path = tmp_path / "legacy.json"
    path.write_text(json.dumps({"min_closed_trades": 20, "satellite_steps_pct": [10, 20],
                                "core_account": "ISA", "extension": True}), encoding="utf-8")
    loaded = load_promotion_criteria(path)

    assert loaded == PromotionCriteria(min_closed_trades=20, satellite_steps_pct=(10, 20), core_account="ISA")
    assert PromotionCriteria().min_closed_trades == 40
    assert loaded.require_exposure_adjusted_excess
    assert loaded.min_exposure_adjusted_excess_pct == 1.5
    assert loaded.max_stop_exit_share_pct == 60.0
    assert loaded.required_signal_verdict == "PASS"


@pytest.mark.parametrize("explicit_trades", [False, True])
def test_adapters_preserve_market_and_refuse_partial_trade_reasons(passing_audit, explicit_trades):
    trades = [{"quantity": 10, "buy_price": 100.0, "net_pnl": -10.0, "exit_reason": "손절가 도달 (90.00)"}]
    replay = lane_record_from_replay({"market": "KR", "trades": trades, "average_exposure_pct": 5.0,
                                      "benchmark": {"ticker": "069500", "total_return_pct": -20.0}})
    forward = lane_record_from_metrics({"market": "KR", "closed_trades": 2, "recent_trades": trades},
                                       benchmark_ticker="069500", benchmark_return_pct=-20.0,
                                       benchmark_max_drawdown_pct=-20.0,
                                       trades=trades if explicit_trades else None)
    assert forward.market == replay.market == "KR"
    assert forward.trade_exit_reasons == replay.trade_exit_reasons == ("손절가 도달 (90.00)",)
    assert replay.average_exposure_pct == 5.0
    assert evaluate_satellite_promotion(replay, signal_audit_path=passing_audit)["measured"]["stop_exit_share_pct"] == 100.0
    result = evaluate_satellite_promotion(forward, signal_audit_path=passing_audit)
    assert _blocker(result, "TRADE_HISTORY_INCOMPLETE")["status"] == "UNKNOWN"
    assert _blocker(result, "STOP_EXIT_SHARE_UNAVAILABLE")["status"] == "UNKNOWN"
