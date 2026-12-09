"""Owner-approved VTS strategy lane: a broker *instance* may accept a signal up to 240 s old.

Quote, account and order-deadline ages stay on the immutable policy (120 s)."""
from dataclasses import asdict
from datetime import datetime, timedelta

import pytest

from tradingagents.execution.kis_demo import DemoError
from tradingagents.execution.kis_paper import KisPaperBroker, PaperOrderPolicy
from tradingagents.execution.kis_paper_us import KisPaperUSBroker, USPaperOrderPolicy
from tradingagents.execution.kis_strategy_limits import broker_policy_fields
from tests.execution import test_kis_paper as kr, test_kis_paper_us as us

CASES = {"KR": kr, "US": us}


def _stamp(module, seconds_before):
    now = datetime.fromisoformat(module.NOW)
    return (now - timedelta(seconds=seconds_before)).isoformat()


def _signal_aged(module, broker, age):
    args = module.order(broker)
    args["signal"]["available_at"] = _stamp(module, age)
    return args


@pytest.fixture(params=["KR", "US"])
def case(request):
    return CASES[request.param]


def test_default_broker_still_rejects_a_121_second_old_signal(tmp_path, case):
    b, _, s, _ = case.make(tmp_path)
    assert b.signal_max_age_seconds is None
    with pytest.raises(DemoError, match="Signal future, stale or expired"):
        b.submit(**_signal_aged(case, b, 121))
    assert not s.calls
    b.close()


@pytest.mark.parametrize("age", [119, 121, 200, 239])
def test_instance_limit_accepts_signals_below_240_seconds(tmp_path, case, age):
    b, _, s, _ = case.make(tmp_path, case.ack())
    b.signal_max_age_seconds = 240
    assert b.submit(**_signal_aged(case, b, age))["status"] == "ACKNOWLEDGED"
    assert len(s.calls) == 2
    b.close()


@pytest.mark.parametrize("age", [240, 241, 600])
def test_instance_limit_is_exclusive_at_240_seconds(tmp_path, case, age):
    b, _, s, _ = case.make(tmp_path)
    b.signal_max_age_seconds = 240
    with pytest.raises(DemoError, match="Signal future, stale or expired"):
        b.submit(**_signal_aged(case, b, age))
    assert not s.calls
    b.close()


@pytest.mark.parametrize("field,age", [("observed_at", 121), ("observed_at", 200)])
def test_order_time_quote_stays_on_120_seconds_even_with_the_instance_limit(tmp_path, case, field, age):
    b, _, s, _ = case.make(tmp_path)
    b.signal_max_age_seconds = 240
    args = _signal_aged(case, b, 150)
    args["quote"][field] = _stamp(case, age)
    with pytest.raises(DemoError):
        b.submit(**args)
    assert not s.calls
    b.close()


def test_order_time_account_stays_on_120_seconds_even_with_the_instance_limit(tmp_path, case):
    b, _, s, _ = case.make(tmp_path)
    b.signal_max_age_seconds = 240
    args = _signal_aged(case, b, 150)
    args["account"]["observed_at"] = _stamp(case, 121)
    with pytest.raises(DemoError):
        b.submit(**args)
    assert not s.calls
    b.close()


@pytest.mark.parametrize("bad", [0, -1, 119, 241, 1000, True, False, 240.0, 150.5, "240", float("nan")])
def test_invalid_instance_limit_is_rejected_before_any_request(tmp_path, case, bad):
    b, _, s, _ = case.make(tmp_path)
    b.signal_max_age_seconds = bad
    with pytest.raises(DemoError, match="Invalid signal age limit"):
        b.submit(**_signal_aged(case, b, 10))
    assert not s.calls
    b.close()


def test_instance_limit_equal_to_the_policy_age_is_the_default_behaviour(tmp_path, case):
    b, _, s, _ = case.make(tmp_path)
    b.signal_max_age_seconds = 120
    with pytest.raises(DemoError, match="Signal future, stale or expired"):
        b.submit(**_signal_aged(case, b, 120))
    assert not s.calls
    b.close()


def test_policy_and_journal_policy_row_are_unchanged_by_the_instance_limit(tmp_path, case):
    policy = PaperOrderPolicy(("005930",)) if case is kr else USPaperOrderPolicy((("AAPL", "NASD"),))
    b, c, s, moment = case.make(tmp_path, case.ack(), policy=policy)
    fields_before, frozen_before = broker_policy_fields(policy), asdict(policy)
    stored_before = b.db.execute("SELECT scope, policy FROM paper_policy").fetchall()
    b.signal_max_age_seconds = 240
    b.submit(**_signal_aged(case, b, 200))
    assert broker_policy_fields(policy) == fields_before and asdict(policy) == frozen_before
    assert not any("signal" in key for key in frozen_before)
    assert policy.max_quote_age_seconds == 120
    assert [tuple(row) for row in b.db.execute("SELECT scope, policy FROM paper_policy")] == [tuple(r) for r in stored_before]
    b.close()
    # The identical policy must still bind to the same journal (no "Policy changed").
    cls = KisPaperBroker if case is kr else KisPaperUSBroker
    path = tmp_path / ("vts.sqlite" if case is kr else "vts-us.sqlite")
    again = cls(path, c, policy, paper_enabled=True, clock=lambda: moment[0])
    assert again.signal_max_age_seconds is None
    again.close()
