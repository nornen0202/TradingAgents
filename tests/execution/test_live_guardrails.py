import ast
import tokenize
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest

from tradingagents.execution.live_guardrails import (
    AccountState,
    EquityCurve,
    EquityPoint,
    LiveRiskLimits,
    TradeProposal,
    confirm_holdings,
    evaluate_kill_switch,
    evaluate_new_entry,
)


SESSION_OPEN = datetime(2026, 12, 3, 14, 30, tzinfo=timezone.utc)
AS_OF = SESSION_OPEN + timedelta(hours=1)
PREVIOUS_SESSION = SESSION_OPEN - timedelta(days=1)

# 보고서 전용 소비 모듈만 여기에 추가한다
# The order process (demo_runtime, prism_autotrader, brokers) must not depend on the guardrails.
# live_limit_observer is an explicit, observe-only exception: it only records verdicts under the lane
# directory, and demo_runtime reaches it solely through a lazy import inside its swallow-all hook
# (asserted in test_live_limit_observer.py::test_observer_is_wired_through_one_lazy_observe_only_path).
REPORT_ONLY_CONSUMERS = frozenset({
    "tradingagents/execution/autotrading_readiness.py",
    "tradingagents/execution/live_limit_observer.py",
})


@pytest.fixture
def limits():
    return LiveRiskLimits(
        satellite_cap_krw=20_000_000,
        satellite_cap_usd=10_000,
        max_trade_risk_pct=Decimal("0.5"),
        max_daily_loss_pct=2,
        max_drawdown_pct="-10",
        max_daily_new_buys=3,
        allowed_markets=("US",),
        max_symbol_weight_pct=20,
    )


@pytest.fixture
def curve():
    return EquityCurve(
        market="US",
        currency="USD",
        session_open_at=SESSION_OPEN,
        points=(
            EquityPoint(PREVIOUS_SESSION, 10_000),
            EquityPoint(SESSION_OPEN, 10_000),
            EquityPoint(AS_OF, 10_000),
        ),
    )


@pytest.fixture
def account(curve):
    return AccountState(
        market="US",
        currency="USD",
        symbol="EXAMPLE",
        observed_at=AS_OF,
        allocated_capital=10_000,
        gross_exposure=2_000,
        symbol_exposure=400,
        position_quantity=4,
        daily_new_buys=0,
        equity_curve=curve,
    )


@pytest.fixture
def buy():
    return TradeProposal(
        market="US",
        currency="USD",
        symbol="EXAMPLE",
        side="BUY",
        quantity=3,
        entry_price=100,
        stop_price=93,
        quantity_step=1,
    )


def reason_codes(decision):
    return {reason.code for reason in decision.reasons}


def with_equity(curve, *, prior, opening, current):
    return replace(
        curve,
        points=(
            EquityPoint(PREVIOUS_SESSION, prior),
            EquityPoint(SESSION_OPEN, opening),
            EquityPoint(AS_OF, current),
        ),
    )


def test_unconfigured_limits_block_buys_and_allow_verified_reduction(account, buy):
    decision = evaluate_new_entry(LiveRiskLimits(), account, buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert "LIMITS_NOT_SET" in reason_codes(decision)

    sell = replace(
        buy,
        side="SELL",
        quantity=account.position_quantity,
        entry_price=None,
        stop_price=None,
        quantity_step=None,
    )
    reduction = evaluate_new_entry(LiveRiskLimits(), account, sell, as_of=AS_OF)
    assert reduction.status == "ALLOW_REDUCTION"


def test_reduction_can_proceed_with_breached_buy_limits(limits, curve, account, buy):
    restricted_limits = replace(limits, allowed_markets=("KR",), satellite_cap_usd=1)
    stressed_account = replace(
        account,
        daily_new_buys=10,
        equity_curve=with_equity(curve, prior=12_000, opening=10_000, current=8_000),
    )
    decision = evaluate_new_entry(
        restricted_limits, stressed_account, replace(buy, side="SELL"), as_of=AS_OF
    )
    assert decision.status == "ALLOW_REDUCTION"


@pytest.mark.parametrize(("held", "status"), [(0, "BLOCK"), (4, "REDUCTION_UNVERIFIED")])
def test_sell_above_ledger_holdings_suggests_the_held_quantity(account, buy, held, status):
    sell = replace(buy, side="SELL", quantity=5)
    decision = evaluate_new_entry(
        LiveRiskLimits(), replace(account, position_quantity=held), sell, as_of=AS_OF
    )
    assert decision.status == status
    assert reason_codes(decision) == {"UNVERIFIED_REDUCTION"}
    assert decision.reasons[0].actual == sell.quantity
    assert decision.reasons[0].limit == held
    assert decision.suggested_quantity == (None if held == 0 else held)
    assert decision.reconcile_before_new_buys


@pytest.mark.parametrize(
    ("ledger", "broker", "status", "suggested"),
    [
        (4, 2, "REDUCTION_UNVERIFIED", 2),
        (2, 4, "REDUCTION_UNVERIFIED", 2),
        (4, 0, "BLOCK", None),
        (None, 1, "REDUCTION_UNVERIFIED", 1),
        (4, "bad", "REDUCTION_UNVERIFIED", 3),
    ],
)
def test_unverified_sell_uses_the_smaller_of_ledger_and_broker_holdings(
    account, buy, ledger, broker, status, suggested
):
    sell = replace(buy, side="SELL", quantity=3)
    mismatched = replace(account, position_quantity=ledger, broker_confirmed_quantity=broker)
    decision = evaluate_new_entry(LiveRiskLimits(), mismatched, sell, as_of=AS_OF)
    assert decision.status == status
    assert decision.suggested_quantity == suggested
    assert decision.reconcile_before_new_buys


def test_matching_broker_holdings_verify_a_reduction(account, buy):
    confirmed = replace(account, broker_confirmed_quantity="4")
    decision = evaluate_new_entry(LiveRiskLimits(), confirmed, replace(buy, side="SELL"), as_of=AS_OF)
    assert decision.status == "ALLOW_REDUCTION"
    assert not decision.reconcile_before_new_buys


def test_unverified_sell_ignores_holdings_of_another_symbol(account, buy):
    other = replace(account, symbol="OTHER", broker_confirmed_quantity=4)
    decision = evaluate_new_entry(LiveRiskLimits(), other, replace(buy, side="SELL"), as_of=AS_OF)
    assert decision.status == "REDUCTION_UNVERIFIED"
    assert decision.suggested_quantity is None


@pytest.mark.parametrize(
    "observed_at", [AS_OF + timedelta(seconds=1), AS_OF.replace(tzinfo=None)]
)
def test_unverified_sell_ignores_holdings_without_a_valid_past_timestamp(account, buy, observed_at):
    undatable = replace(account, observed_at=observed_at, broker_confirmed_quantity=0)
    decision = evaluate_new_entry(LiveRiskLimits(), undatable, replace(buy, side="SELL"), as_of=AS_OF)
    assert decision.status == "REDUCTION_UNVERIFIED"
    assert decision.suggested_quantity is None
    assert decision.reconcile_before_new_buys


def test_confirm_holdings_retries_twice_before_reporting_missing_evidence():
    calls = []

    def flaky(results):
        def lookup():
            calls.append(None)
            result = results[len(calls) - 1]
            if isinstance(result, Exception):
                raise result
            return result
        return lookup

    assert confirm_holdings(flaky([TimeoutError(), None, "7"])) == "7"
    assert len(calls) == 3
    calls.clear()
    assert confirm_holdings(flaky([TimeoutError(), None, None, "7"])) is None
    assert len(calls) == 3


@pytest.mark.parametrize(
    ("account_changes", "message"),
    [
        ({"position_quantity": None}, "position_quantity must be a finite decimal string, integer, or Decimal"),
        ({"position_quantity": "NaN"}, "position_quantity must be a finite decimal string, integer, or Decimal"),
        ({"position_quantity": 4.0}, "position_quantity must be a finite decimal string, integer, or Decimal"),
        ({"position_quantity": -1}, "position_quantity must be nonnegative"),
        ({"symbol": "DIFFERENT"}, "account and proposal must identify the same market, currency, and symbol"),
        ({"market": "KR"}, "account and proposal must identify the same market, currency, and symbol"),
        ({"currency": "KRW"}, "account and proposal must identify the same market, currency, and symbol"),
        ({"observed_at": AS_OF + timedelta(seconds=1)}, "account observation is after as_of"),
        (
            {"observed_at": AS_OF.replace(tzinfo=None)},
            "account observed_at must be a timezone-aware datetime representable in UTC",
        ),
    ],
)
def test_sell_with_unverified_account_evidence(account, buy, account_changes, message):
    sell = replace(buy, side="SELL")
    decision = evaluate_new_entry(
        LiveRiskLimits(), replace(account, **account_changes), sell, as_of=AS_OF
    )
    assert decision.status == "REDUCTION_UNVERIFIED"
    assert reason_codes(decision) == {"UNVERIFIED_REDUCTION"}
    assert decision.reasons[0].message == message


def test_missing_sell_account_evidence_is_independent_of_limits(limits, buy):
    sell = replace(buy, side="SELL")
    unset = evaluate_new_entry(None, None, sell, as_of=AS_OF)
    malformed = evaluate_new_entry(replace(limits, max_trade_risk_pct=0.5), None, sell, as_of=AS_OF)
    healthy = evaluate_new_entry(limits, None, sell, as_of=AS_OF)
    assert unset == malformed == healthy
    assert unset.status == "REDUCTION_UNVERIFIED"
    assert reason_codes(unset) == {"UNVERIFIED_REDUCTION"}
    assert unset.reasons[0].message == "expected AccountState"


def test_sell_requires_native_proposal_currency(account, buy):
    sell = replace(buy, side="SELL", currency="KRW")
    decision = evaluate_new_entry(LiveRiskLimits(), account, sell, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert reason_codes(decision) == {"INVALID_PROPOSAL"}


def test_verified_sell_does_not_require_buy_only_account_data(account, buy):
    reduction_account = AccountState(
        market=account.market,
        currency=account.currency,
        symbol=account.symbol,
        observed_at=account.observed_at,
        position_quantity=account.position_quantity,
    )
    sell = replace(buy, side="SELL")
    decision = evaluate_new_entry(LiveRiskLimits(), reduction_account, sell, as_of=AS_OF)
    assert decision.status == "ALLOW_REDUCTION"


@pytest.mark.parametrize("side", ["BUY", "SELL"])
@pytest.mark.parametrize("quantity", [0, "-0.1", "NaN", Decimal("Infinity"), True, 0.1])
def test_order_quantity_must_be_positive_finite_and_exact(limits, account, buy, side, quantity):
    decision = evaluate_new_entry(
        limits, account, replace(buy, side=side, quantity=quantity), as_of=AS_OF
    )
    assert decision.status == "BLOCK"
    assert reason_codes(decision) == {"INVALID_PROPOSAL"}


@pytest.mark.parametrize(
    "changes",
    [
        {"side": "SHORT"},
        {"quantity_step": None},
        {"quantity_step": "0"},
        {"quantity": "3.1"},
        {"entry_price": None},
        {"entry_price": Decimal("NaN")},
        {"stop_price": "Infinity"},
        {"stop_price": 0},
        {"stop_price": 100},
        {"stop_price": 101},
    ],
)
def test_new_buy_requires_a_valid_sized_order(limits, account, buy, changes):
    decision = evaluate_new_entry(limits, account, replace(buy, **changes), as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert "INVALID_PROPOSAL" in reason_codes(decision)


@pytest.mark.parametrize(
    "changes",
    [
        {"satellite_cap_usd": None},
        {"max_daily_loss_pct": None},
        {"allowed_markets": ("US", "KR"), "satellite_cap_krw": None},
    ],
)
def test_partial_limits_block_buys(limits, account, buy, changes):
    decision = evaluate_new_entry(replace(limits, **changes), account, buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert "LIMITS_NOT_SET" in reason_codes(decision)


@pytest.mark.parametrize(
    "changes",
    [
        {"max_trade_risk_pct": "NaN"},
        {"max_trade_risk_pct": 0.5},
        {"max_drawdown_pct": 10},
        {"max_daily_new_buys": True},
        {"max_symbol_weight_pct": 101},
    ],
)
def test_invalid_limits_fail_closed(limits, account, buy, changes):
    decision = evaluate_new_entry(replace(limits, **changes), account, buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert "INVALID_LIMITS" in reason_codes(decision)


def test_invalid_input_objects_are_reported_and_limits_never_block_a_reduction(limits, curve, account, buy):
    malformed_limits = {"max_daily_loss_pct": 2}
    assert reason_codes(evaluate_new_entry(limits, None, buy, as_of=AS_OF)) == {"INVALID_ACCOUNT_STATE"}
    assert reason_codes(evaluate_new_entry(limits, account, None, as_of=AS_OF)) == {"INVALID_PROPOSAL"}
    buy_decision = evaluate_new_entry(malformed_limits, account, buy, as_of=AS_OF)
    assert buy_decision.status == "BLOCK"
    assert reason_codes(buy_decision) == {"INVALID_LIMITS"}
    sell_decision = evaluate_new_entry(malformed_limits, account, replace(buy, side="SELL"), as_of=AS_OF)
    assert sell_decision.status == "ALLOW_REDUCTION"
    kill_decision = evaluate_kill_switch(malformed_limits, curve, as_of=AS_OF)
    assert kill_decision.status == "UNKNOWN"
    assert reason_codes(kill_decision) == {"INVALID_LIMITS"}


def test_trade_risk_resize_reports_actual_risk_and_budget(limits, account, buy):
    # US stop buffer 0.5%: risk per share = 100 - 93 * 0.995 = 7.465.
    decision = evaluate_new_entry(limits, account, replace(buy, quantity=10), as_of=AS_OF)
    assert decision.status == "RESIZE"
    assert decision.suggested_quantity == 6
    assert decision.requested_risk == Fraction("74.65")
    trade_risk = next(reason for reason in decision.reasons if reason.code == "TRADE_RISK_LIMIT")
    assert trade_risk.actual == Fraction("74.65")
    assert trade_risk.limit == 50


def test_zero_stop_buffer_restores_the_plain_stop_distance(limits, account, buy):
    decision = evaluate_new_entry(
        replace(limits, stop_buffer_pct_us="0"), account, replace(buy, quantity=10), as_of=AS_OF
    )
    assert decision.suggested_quantity == 7
    assert decision.requested_risk == 70


@pytest.mark.parametrize("buffer", ["-0.1", "100", 0.5, None])
def test_invalid_stop_buffer_fails_closed(limits, account, buy, buffer):
    decision = evaluate_new_entry(replace(limits, stop_buffer_pct_us=buffer), account, buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert reason_codes(decision) == {"INVALID_LIMITS"}


def test_trade_risk_budget_uses_the_lower_of_capital_and_latest_nav(limits, curve, account, buy):
    shrunk = with_equity(curve, prior=8_000, opening=8_000, current=8_000)
    decision = evaluate_new_entry(
        replace(limits, stop_buffer_pct_us="0"), replace(account, equity_curve=shrunk),
        replace(buy, quantity=10), as_of=AS_OF,
    )
    trade_risk = next(reason for reason in decision.reasons if reason.code == "TRADE_RISK_LIMIT")
    assert trade_risk.limit == 40
    assert decision.suggested_quantity == 5


def test_no_resize_when_one_quantity_step_exceeds_risk_budget(limits, account, buy):
    decision = evaluate_new_entry(
        limits, account, replace(buy, quantity=1, stop_price=49), as_of=AS_OF
    )
    assert decision.status == "BLOCK"
    assert "TRADE_RISK_LIMIT" in reason_codes(decision)


def test_fractional_risk_and_quantity_boundaries_are_exact(limits, account, buy):
    fractional_limits = replace(limits, max_trade_risk_pct="0.033", stop_buffer_pct_us="0")
    fractional_account = replace(account, allocated_capital=1_000, gross_exposure=500, symbol_exposure=100)
    fractional_buy = replace(
        buy, quantity="3.3", entry_price="1.13", stop_price=Decimal("1.03"), quantity_step="0.1"
    )

    with localcontext() as context:
        context.prec = 2
        at_limit = evaluate_new_entry(fractional_limits, fractional_account, fractional_buy, as_of=AS_OF)
    assert at_limit.status == "ALLOW"
    assert at_limit.requested_risk == Fraction(33, 100)

    over_limit = evaluate_new_entry(
        fractional_limits, fractional_account, replace(fractional_buy, quantity="3.4"), as_of=AS_OF
    )
    assert over_limit.status == "RESIZE"
    assert over_limit.suggested_quantity == Fraction(33, 10)
    assert over_limit.requested_risk == Fraction(34, 100)


def test_resize_respects_both_cumulative_exposure_limits(limits, account, buy):
    nearly_allocated = replace(account, gross_exposure=9_750, symbol_exposure=1_850)
    decision = evaluate_new_entry(limits, nearly_allocated, buy, as_of=AS_OF)
    assert decision.status == "RESIZE"
    assert decision.suggested_quantity == 1
    assert {"CAPITAL_LIMIT", "SYMBOL_WEIGHT_LIMIT"} <= reason_codes(decision)


def test_new_buy_can_land_exactly_on_both_exposure_limits(limits, account, buy):
    nearly_allocated = replace(account, gross_exposure=9_700, symbol_exposure=1_700)
    decision = evaluate_new_entry(limits, nearly_allocated, buy, as_of=AS_OF)
    assert decision.status == "ALLOW"


def test_enabled_us_ledger_uses_usd_cap(limits, account, buy):
    decision = evaluate_new_entry(
        limits, replace(account, allocated_capital="10000.01"), buy, as_of=AS_OF
    )
    assert decision.status == "BLOCK"
    assert "CAPITAL_LIMIT" in reason_codes(decision)


KR_OPEN = datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc)  # 09:00 KST
KR_AS_OF = KR_OPEN + timedelta(hours=1)


def test_kr_ledger_must_be_enabled_and_uses_krw_cap(limits, account, buy):
    kr_curve = EquityCurve(
        market="KR", currency="KRW", session_open_at=KR_OPEN,
        points=(EquityPoint(KR_OPEN, 20_000_000), EquityPoint(KR_AS_OF, 20_000_000)),
    )
    kr_account = replace(
        account, market="KR", currency="KRW", observed_at=KR_AS_OF, allocated_capital=20_000_000,
        gross_exposure=2_000_000, symbol_exposure=400_000, equity_curve=kr_curve,
    )
    kr_buy = replace(buy, market="KR", currency="KRW", entry_price=10_000, stop_price=9_500)

    disabled = evaluate_new_entry(limits, kr_account, kr_buy, as_of=KR_AS_OF)
    assert disabled.status == "BLOCK"
    assert "MARKET_NOT_ALLOWED" in reason_codes(disabled)

    enabled_limits = replace(limits, allowed_markets=("US", "KR"))
    allowed = evaluate_new_entry(enabled_limits, kr_account, kr_buy, as_of=KR_AS_OF)
    assert allowed.status == "ALLOW"
    assert allowed.requested_risk == 3 * 595  # KR stop buffer 1%: 10,000 - 9,500 * 0.99
    over_cap = evaluate_new_entry(
        enabled_limits, replace(kr_account, allocated_capital=20_000_001), kr_buy, as_of=KR_AS_OF
    )
    assert over_cap.status == "BLOCK"
    assert "CAPITAL_LIMIT" in reason_codes(over_cap)


def test_market_and_currency_pair_must_match_even_when_all_inputs_agree(limits, curve, account, buy):
    mislabelled_account = replace(account, currency="KRW", equity_curve=replace(curve, currency="KRW"))
    mislabelled_buy = replace(buy, currency="KRW")
    assert evaluate_new_entry(limits, mislabelled_account, mislabelled_buy, as_of=AS_OF).status == "BLOCK"


def test_daily_buy_count_limit_is_inclusive(limits, account, buy):
    remaining = evaluate_new_entry(limits, replace(account, daily_new_buys=2), buy, as_of=AS_OF)
    assert remaining.status == "ALLOW"
    reached = evaluate_new_entry(limits, replace(account, daily_new_buys=3), buy, as_of=AS_OF)
    assert reached.status == "BLOCK"
    assert "DAILY_BUY_LIMIT" in reason_codes(reached)


@pytest.mark.parametrize(
    "changes",
    [
        {"allocated_capital": None},
        {"gross_exposure": -1},
        {"symbol_exposure": 2_001},
        {"daily_new_buys": "1.5"},
        {"observed_at": AS_OF + timedelta(seconds=1)},
    ],
)
def test_unverifiable_buy_account_state_blocks_new_risk(limits, account, buy, changes):
    decision = evaluate_new_entry(limits, replace(account, **changes), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert "INVALID_ACCOUNT_STATE" in reason_codes(decision)


@pytest.mark.parametrize(
    ("prior", "opening", "current", "reason", "daily_loss_pct", "drawdown_pct"),
    [
        (10_000, 10_000, 9_800, "DAILY_LOSS_LIMIT", 2, -2),
        (12_500, 11_250, 11_250, "DRAWDOWN_LIMIT", 0, -10),
    ],
)
def test_kill_switch_and_buy_block_at_loss_boundaries(
    limits, curve, account, buy, prior, opening, current, reason, daily_loss_pct, drawdown_pct
):
    stressed_curve = with_equity(curve, prior=prior, opening=opening, current=current)
    kill = evaluate_kill_switch(limits, stressed_curve, as_of=AS_OF)
    assert kill.status == "HALT_TO_SHADOW"
    assert reason_codes(kill) == {reason}
    assert kill.daily_loss_pct == daily_loss_pct
    assert kill.drawdown_pct == drawdown_pct
    expected_threshold = daily_loss_pct if reason == "DAILY_LOSS_LIMIT" else drawdown_pct
    assert kill.reasons[0].actual == kill.reasons[0].limit == expected_threshold

    decision = evaluate_new_entry(limits, replace(account, equity_curve=stressed_curve), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert reason in reason_codes(decision)


@pytest.mark.parametrize("current", [0, -500])
def test_total_loss_still_reports_both_halt_reasons(limits, curve, current):
    wiped = with_equity(curve, prior=10_000, opening=10_000, current=current)
    decision = evaluate_kill_switch(limits, wiped, as_of=AS_OF)
    assert decision.status == "HALT_TO_SHADOW"
    assert reason_codes(decision) == {"DAILY_LOSS_LIMIT", "DRAWDOWN_LIMIT"}


def test_kill_switch_holds_just_above_daily_loss_boundary(limits, curve):
    healthy_curve = with_equity(curve, prior=10_000, opening=10_000, current="9800.01")
    decision = evaluate_kill_switch(limits, healthy_curve, as_of=AS_OF)
    assert decision.status == "HOLD"
    assert decision.daily_loss_pct == Fraction(19999, 10000)


def test_kill_switch_is_unknown_when_thresholds_are_unset(curve):
    decision = evaluate_kill_switch(LiveRiskLimits(), curve, as_of=AS_OF)
    assert decision.status == "UNKNOWN"
    assert "LIMITS_NOT_SET" in reason_codes(decision)


@pytest.mark.parametrize("drawdown_limit", [None, "NaN"])
def test_configured_loss_threshold_can_halt_when_the_other_is_unusable(limits, curve, drawdown_limit):
    partial_limits = replace(limits, max_drawdown_pct=drawdown_limit)
    breached = with_equity(curve, prior=10_000, opening=10_000, current=9_800)
    decision = evaluate_kill_switch(partial_limits, breached, as_of=AS_OF)
    assert decision.status == "HALT_TO_SHADOW"
    assert "DAILY_LOSS_LIMIT" in reason_codes(decision)
    assert evaluate_kill_switch(partial_limits, curve, as_of=AS_OF).status == "UNKNOWN"


@pytest.mark.parametrize(
    "points",
    [
        (),
        (EquityPoint(PREVIOUS_SESSION, 10_000), EquityPoint(AS_OF, 10_000)),
        (EquityPoint(SESSION_OPEN, 10_000), EquityPoint(SESSION_OPEN, 10_000)),
        (EquityPoint(AS_OF, 10_000), EquityPoint(SESSION_OPEN, 10_000)),
        (EquityPoint(SESSION_OPEN, "NaN"), EquityPoint(AS_OF, 10_000)),
        (EquityPoint(SESSION_OPEN, 0), EquityPoint(AS_OF, 10_000)),
        (EquityPoint(SESSION_OPEN, 10_000), EquityPoint(AS_OF.replace(tzinfo=None), 10_000)),
        (
            EquityPoint(SESSION_OPEN, 10_000),
            EquityPoint(AS_OF, 10_000),
            EquityPoint(AS_OF + timedelta(seconds=1), 50_000),
        ),
    ],
)
def test_unverifiable_equity_curve_blocks_buy_and_cannot_support_a_kill_verdict(
    limits, curve, account, buy, points
):
    invalid_curve = replace(curve, points=points)
    kill = evaluate_kill_switch(limits, invalid_curve, as_of=AS_OF)
    assert kill.status == "UNKNOWN"
    assert "INVALID_EQUITY_CURVE" in reason_codes(kill)
    assert kill.daily_loss_pct is None
    assert kill.drawdown_pct is None

    decision = evaluate_new_entry(limits, replace(account, equity_curve=invalid_curve), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"


@pytest.mark.parametrize("changes", [{"market": "KR", "currency": "KRW"}, {"points": None}])
def test_buy_requires_equity_from_the_same_market_and_currency(limits, curve, account, buy, changes):
    wrong_curve = replace(curve, **changes)
    decision = evaluate_new_entry(limits, replace(account, equity_curve=wrong_curve), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"


def test_buy_requires_account_and_equity_to_share_a_timestamp(limits, curve, account, buy):
    older_curve = replace(curve, points=curve.points[:-1])
    decision = evaluate_new_entry(limits, replace(account, equity_curve=older_curve), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"


@pytest.mark.parametrize(("age", "status"), [(120, "ALLOW"), (121, "BLOCK")])
def test_buy_requires_a_recent_account_snapshot(limits, curve, account, buy, age, status):
    observed = AS_OF - timedelta(seconds=age)
    snapshot_curve = replace(curve, points=(*curve.points[:2], EquityPoint(observed, 10_000)))
    decision = evaluate_new_entry(
        limits, replace(account, observed_at=observed, equity_curve=snapshot_curve), buy, as_of=AS_OF
    )
    assert decision.status == status
    if status == "BLOCK":
        assert reason_codes(decision) == {"STALE_ACCOUNT_STATE"}
        assert decision.reasons[0].actual == age
        assert decision.reasons[0].limit == 120


@pytest.mark.parametrize(("age", "status"), [(300, "HOLD"), (301, "UNKNOWN")])
def test_kill_switch_needs_a_nav_point_from_the_last_five_minutes(limits, curve, age, status):
    observed = AS_OF - timedelta(seconds=age)
    aged = replace(curve, points=(*curve.points[:2], EquityPoint(observed, 10_000)))
    decision = evaluate_kill_switch(limits, aged, as_of=AS_OF)
    assert decision.status == status
    if status == "UNKNOWN":
        assert reason_codes(decision) == {"INVALID_EQUITY_CURVE"}


def test_previous_session_curve_cannot_support_a_verdict_or_a_buy(limits, curve, account, buy):
    yesterday = replace(
        curve, session_open_at=PREVIOUS_SESSION,
        points=(EquityPoint(PREVIOUS_SESSION, 10_000), EquityPoint(AS_OF, 10_000)),
    )
    assert evaluate_kill_switch(limits, yesterday, as_of=AS_OF).status == "UNKNOWN"
    decision = evaluate_new_entry(limits, replace(account, equity_curve=yesterday), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert "INVALID_EQUITY_CURVE" in reason_codes(decision)


def test_us_session_day_follows_new_york_time_across_utc_midnight(limits):
    us_open = datetime(2026, 12, 3, 14, 30, tzinfo=timezone.utc)  # 09:30 ET
    late = datetime(2026, 12, 4, 0, 30, tzinfo=timezone.utc)  # 19:30 ET, same trading day
    late_curve = EquityCurve("US", "USD", us_open, (EquityPoint(us_open, 10_000), EquityPoint(late, 10_000)))
    assert evaluate_kill_switch(limits, late_curve, as_of=late).status == "HOLD"


@pytest.mark.parametrize("changes", [{"max_snapshot_age_seconds": 0}, {"max_snapshot_age_seconds": True}])
def test_invalid_snapshot_age_limit_fails_closed(limits, account, buy, changes):
    decision = evaluate_new_entry(replace(limits, **changes), account, buy, as_of=AS_OF)
    assert reason_codes(decision) == {"INVALID_LIMITS"}


def test_invalid_nav_age_limit_reports_unknown(limits, curve):
    decision = evaluate_kill_switch(replace(limits, max_equity_age_seconds=-1), curve, as_of=AS_OF)
    assert decision.status == "UNKNOWN"
    assert reason_codes(decision) == {"INVALID_LIMITS"}


def test_buy_is_blocked_while_ledger_and_broker_holdings_disagree(limits, account, buy):
    decision = evaluate_new_entry(limits, replace(account, broker_confirmed_quantity=3), buy, as_of=AS_OF)
    assert decision.status == "BLOCK"
    assert reason_codes(decision) == {"INVALID_ACCOUNT_STATE"}


def _live_guardrail_reference_locations(root, report_only_consumers):
    sources = list(root.glob("*.py"))
    for directory in ("tradingagents", "cli", "tools", "plugins"):
        sources.extend((root / directory).rglob("*.py"))

    locations = set()
    for source in sources:
        relative_path = source.relative_to(root).as_posix()
        if (
            not source.is_file()
            or relative_path == "tradingagents/execution/live_guardrails.py"
            or relative_path in report_only_consumers
        ):
            continue
        with tokenize.open(source) as source_file:
            contents = source_file.read()
        tree = ast.parse(contents, filename=str(source))
        lines = {
            line_number
            for line_number, line in enumerate(contents.splitlines(), start=1)
            if "live_guardrails" in line
        }
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            module = node.module if isinstance(node, ast.ImportFrom) else None
            names = [module, *(alias.name for alias in node.names)]
            if any(name and "live_guardrails" in name.split(".") for name in names):
                lines.add(node.lineno)
        locations.update(f"{relative_path}:{line_number}" for line_number in lines)
    return locations


def test_live_guardrail_reference_scan_finds_imports_and_respects_allow_list(tmp_path):
    sources = {
        "tools/dynamic.py": 'import importlib\nimportlib.import_module("tradingagents.execution.live_guardrails")',
        "cli/static.py": "import tradingagents.execution.live_guardrails",
        "plugins/static.py": "from tradingagents.execution import (\n    live_guardrails,\n)",
        "test.py": "# live_guardrails",
    }
    excluded_sources = (
        "tradingagents/execution/live_guardrails.py",
        "tests/test_example.py",
        "Docs/example.py",
    )
    for path, source in sources.items():
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"{source}\n", encoding="utf-8")
    for path in excluded_sources:
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("# live_guardrails\n", encoding="utf-8")

    assert _live_guardrail_reference_locations(tmp_path, frozenset()) == {
        "tools/dynamic.py:2",
        "cli/static.py:1",
        "plugins/static.py:1",
        "plugins/static.py:2",
        "test.py:1",
    }
    assert not _live_guardrail_reference_locations(tmp_path, frozenset(sources))


def test_production_modules_do_not_reference_live_guardrails():
    root = Path(__file__).resolve().parents[2]
    locations = _live_guardrail_reference_locations(root, REPORT_ONLY_CONSUMERS)
    assert not locations, "\n".join(sorted(locations))
