"""Offline tests for the display-only order card (M2), warnings (M5) and target filter (M6)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone

import pytest

from tradingagents.execution.lane_options import (
    default_earnings_loader,
    risk_quantity,
    wilder_atr,
)
from tradingagents.scheduled import mobile_site
from tradingagents.scheduled.mobile_site import (
    _strip_strategy_identifiers,
    assert_strategy_payload_safe,
    assert_strategy_semantics,
    build_mobile_site,
)
from tradingagents.scheduled.order_card import (
    ACTION_LIMIT_EXAMPLE,
    ACTION_NONE,
    ACTION_RAISE_STOP,
    OrderCardSettingsError,
    atr_loader_from_bars,
    build_order_cards,
    load_order_card_settings,
    load_order_card_settings_or_none,
    validate_order_card_settings,
)
from tradingagents.scheduled.trade_plan import _cost_profile, build_trade_plan

NOW = datetime(2026, 10, 2, 3, tzinfo=timezone.utc)
SETTINGS = load_order_card_settings()
CAPITAL = 20_000_000
FEE_KR = round(_cost_profile(None, "KR")["commission_rate"] * 10_000, 6)


def _us_fee() -> float:
    costs = _cost_profile(None, "US")
    return round(((1 + costs["commission_rate"]) * (1 + costs["fx_spread_scenario"]) - 1) * 10_000, 6)


def make_row(ticker="AAA", *, held=False, sector="반도체", levels=None, thesis=None, **extra):
    levels = (
        [
            {"level_type": "PULLBACK", "low": 4700, "high": 5000, "confirmation": "close"},
            {"level_type": "SUPPORT", "price": 4500},
        ]
        if levels is None
        else levels
    )
    row = {
        "ticker": ticker,
        "is_held": held,
        "sector": sector,
        "last_price": 5000,
        "quality": {"investor_state": "CONDITIONAL", "row_valid_until": (NOW + timedelta(hours=1)).isoformat(), "expired_at_build": False},
        "thesis": {"stance": "BUY", "execution_levels": {"levels": levels}, **(thesis or {})},
    }
    row.update(extra)
    return row


_SAME = object()


def make_plan(
    market="KR", *, ticker="AAA", price_high=5000.0, price_low=_SAME, budget=None, fx=None, status="CONDITIONAL",
    fresh=True, action="BUY", valid_until=None, fx_asof=None,
):
    currency = "KRW" if market == "KR" else "USD"
    return {
        "market": market,
        "currency": currency,
        "account_fresh": fresh,
        "account_asof": _at(60),
        "fx_krw_per_usd": fx,
        "fx_asof": fx_asof if fx_asof is not None else ((NOW - timedelta(hours=1)).isoformat() if fx is not None else None),
        "capital_context": {"new_buy_budget_krw": budget},
        "rows": [
            {
                "ticker": ticker,
                "action": action,
                "currency": currency,
                "price_low": price_high if price_low is _SAME else price_low,
                "price_high": price_high,
                "price_kind": "RANGE",
                "status": status,
                "valid_until": valid_until or (NOW + timedelta(days=1)).isoformat(),
                "trigger_conditions": [],
            }
        ],
    }


def _at(minutes):
    return (NOW - timedelta(minutes=minutes)).isoformat()


def valid_gate():
    """The market-level fields the page's own gate (marketExecutionBlocked / planBlocked) needs."""

    return {
        "run_id": "run-1",
        "source_health": "OK",
        "latest_attempt": {"run_id": "run-1", "status": "SUCCESS", "started_at": _at(60)},
        "latest_completed_analysis": {"run_id": "run-1", "status": "SUCCESS", "finished_at": _at(50)},
        "freshness_receipt": {
            "analysis_run_id": "run-1", "market_data_status": "FRESH", "market_data_oldest_at": _at(5),
            "market_data_latest_at": _at(4), "execution_max_age_seconds": 600,
            "account_snapshot_health": "VALID", "account_as_of": _at(60),
        },
        "universe_coverage": {"complete": True},
        "guardrails": {"valid_until": (NOW + timedelta(hours=1)).isoformat()},
    }


def ready_contract():
    gate = valid_gate()
    gate["universe_coverage"] = {
        "status": "COMPLETE", "complete": True, "expected_analysis_count": 3, "analysis_total_count": 3,
        "analysis_successful_count": 3, "missing_holding_count": 0, "missing_watchlist_count": 0,
        "missing_analysis_count": 0, "analysis_failed_count": 0, "ticker_universe_mode": "config",
    }
    gate["provenance"] = {key: "run-1" for key in ("surface_run_id", "manifest_run_id", "universe_source_run_id", "decision_bundle_run_id")}
    gate.update({"manifest_status": "success", "source": {"status": "success"}, "decision_ready": True, "quality": {"decision_ready": True}})
    gate["guardrails"]["decision_ready"] = True
    return gate


def cards_for(rows, plan=None, *, market="KR", settings=SETTINGS, payload_extra=None, **kwargs):
    payload = {"market": market, "rows": rows, **valid_gate(), **(payload_extra or {})}
    kwargs.setdefault("now", NOW)
    return build_order_cards(payload, plan if plan is not None else make_plan(market), settings=settings, **kwargs)


def card_of(rows, plan=None, **kwargs):
    rows = rows if isinstance(rows, list) else [rows]
    return cards_for(rows, plan, **kwargs)["cards"][rows[0]["ticker"]]


def codes(card):
    return [badge["code"] for badge in card["badges"]]


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------


def test_shipped_settings_match_the_owner_confirmed_values():
    assert SETTINGS == {
        "satellite_capital_krw": 20_000_000,
        "risk_per_trade_pct": 0.5,
        "max_stop_distance_pct": 12.0,
        "atr_stop_multiple": 2.0,
        "max_symbol_weight_pct": 20.0,
        "min_target_pct": 5.0,
        "earnings_blackout_before": 3,
        "max_same_sector_holdings": 3,
        "post_stop_cooldown_hours": 24,
        "track_record_min_samples": 30,
        "status": "provisional",
    }


def test_missing_settings_file_is_an_error_and_cards_say_unconfirmed(tmp_path):
    with pytest.raises(OrderCardSettingsError):
        load_order_card_settings(tmp_path / "missing.json")
    assert load_order_card_settings_or_none(tmp_path / "missing.json") is None
    result = cards_for([make_row()], settings=None)
    card = result["cards"]["AAA"]
    assert card["status"] == "설정 미확인"
    assert card["sizing"]["quantity"] is None
    assert card["sizing"]["quantity_label"] == "설정 미확인"
    assert card["today_action"] == ACTION_NONE
    assert result["summary"]["settings_status"] == "설정 미확인"
    assert result["summary"]["settings_unknown_count"] == 1
    assert card["order_ready"] is False and card["execution_authorized"] is False


@pytest.mark.parametrize(
    "mutate",
    [
        lambda s: s.pop("risk_per_trade_pct"),
        lambda s: s.update(unknown_key=1),
        lambda s: s.update(risk_per_trade_pct=True),
        lambda s: s.update(risk_per_trade_pct=0),
        lambda s: s.update(risk_per_trade_pct=101),
        lambda s: s.update(satellite_capital_krw=-1),
        lambda s: s.update(satellite_capital_krw="20000000"),
        lambda s: s.update(max_stop_distance_pct=100),
        lambda s: s.update(earnings_blackout_before=3.5),
        lambda s: s.update(earnings_blackout_before=-1),
        lambda s: s.update(max_same_sector_holdings=0),
        lambda s: s.update(track_record_min_samples=0),
        lambda s: s.update(atr_stop_multiple=float("nan")),
        lambda s: s.update(status=""),
    ],
)
def test_invalid_settings_are_rejected_and_never_defaulted(tmp_path, mutate):
    raw = dict(SETTINGS)
    mutate(raw)
    with pytest.raises(OrderCardSettingsError):
        validate_order_card_settings(raw)
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert load_order_card_settings_or_none(path) is None
    assert cards_for([make_row()], settings=raw)["cards"]["AAA"]["status"] == "설정 미확인"


def test_unparseable_settings_file_is_rejected(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(OrderCardSettingsError):
        load_order_card_settings(path)


# ---------------------------------------------------------------------------
# sizing (golden values against lane_options.risk_quantity)
# ---------------------------------------------------------------------------


def test_kr_wide_stop_uses_trade_risk_bound_and_matches_risk_quantity():
    sizing = card_of(make_row(), make_plan(budget=CAPITAL))["sizing"]
    assert sizing["quantity"] == 183 == risk_quantity("KR", 5000, 4500, CAPITAL, CAPITAL, FEE_KR, 0.5, 20.0)
    assert sizing["entry"] == 5000.0 and sizing["stop"] == 4500.0 and sizing["stop_source"] == "SUPPORT"
    assert sizing["binding_bound"] == "TRADE_RISK_LIMIT"
    assert sizing["one_share_risk"] == pytest.approx(545.0)  # 5000 - 4500 * (1 - 1.0%)
    assert sizing["risk_budget"] == pytest.approx(100_000.0)
    assert sizing["risk_amount"] == pytest.approx(183 * 545.0)
    assert sizing["risk_pct_of_capital"] == pytest.approx(183 * 545.0 / CAPITAL * 100, abs=1e-3)
    assert sizing["notional"] == 183 * 5000
    assert sizing["gap_buffer_pct"] == 1.0
    assert sizing["satellite_capital_krw"] == CAPITAL


def test_kr_tight_stop_is_bound_by_symbol_weight():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 99000, "high": 100000}, {"level_type": "SUPPORT", "price": 99000}])
    sizing = card_of(row, make_plan(price_high=100000.0, budget=CAPITAL))["sizing"]
    assert sizing["quantity"] == 40 == risk_quantity("KR", 100000, 99000, CAPITAL, CAPITAL, FEE_KR, 0.5, 20.0)
    assert sizing["binding_bound"] == "SYMBOL_WEIGHT_LIMIT"


def test_cash_bound_limits_quantity_and_unknown_cash_is_marked():
    bound = card_of(make_row(), make_plan(budget=300_000))["sizing"]
    assert bound["quantity"] == 59 == risk_quantity("KR", 5000, 4500, CAPITAL, 300_000, FEE_KR, 0.5, 20.0)
    assert bound["binding_bound"] == "CAPITAL_LIMIT"
    assert bound["cash_status"] == "확인"
    unknown = card_of(make_row(), make_plan(budget=None))["sizing"]
    assert unknown["cash_status"] == "미확인"
    assert unknown["quantity"] == risk_quantity("KR", 5000, 4500, CAPITAL, CAPITAL, FEE_KR, 0.5, 20.0)


def test_zero_budget_is_a_known_zero_not_unknown_cash():
    sizing = card_of(make_row(), make_plan(budget=0))["sizing"]
    assert sizing["quantity"] == 0 and sizing["cash_status"] == "확인"
    assert sizing["binding_bound"] == "CAPITAL_LIMIT"


def test_one_share_exceeding_the_risk_budget_gives_zero_and_a_warning():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 2_900_000, "high": 3_000_000}, {"level_type": "SUPPORT", "price": 2_700_000}])
    card = card_of(row, make_plan(price_high=3_000_000.0, budget=CAPITAL))
    assert card["sizing"]["quantity"] == 0 == risk_quantity("KR", 3_000_000, 2_700_000, CAPITAL, CAPITAL, FEE_KR, 0.5, 20.0)
    assert card["sizing"]["one_share_risk"] == pytest.approx(327_000.0)
    assert "MIN_QTY_EXCEEDS_RISK" in codes(card)
    assert card["status"] == "매수 보류 권고"
    assert card["sizing"]["quantity_label"].startswith("0주")


def test_stop_too_wide_gives_zero_quantity_and_a_warning():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 4000}])
    card = card_of(row, make_plan(budget=CAPITAL))
    assert card["sizing"]["stop_distance_pct"] == pytest.approx(20.0)
    assert card["sizing"]["quantity"] == 0
    assert "STOP_TOO_WIDE" in codes(card)
    assert card["status"] == "매수 보류 권고"
    assert card["today_action"] == ACTION_NONE


def test_stop_exactly_at_the_limit_is_not_too_wide():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 4400}])
    card = card_of(row, make_plan(budget=CAPITAL))
    assert card["sizing"]["stop_distance_pct"] == pytest.approx(12.0)
    assert "STOP_TOO_WIDE" not in codes(card)
    assert card["sizing"]["quantity"] > 0


def test_no_stop_level_means_no_quantity():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}])
    sizing = card_of(row, make_plan(budget=CAPITAL))["sizing"]
    assert sizing["quantity"] is None and sizing["computed"] is False
    assert sizing["quantity_label"] == "손절 기준 미확인" and sizing["reason"] == "손절 기준 미확인"


def test_support_above_entry_is_not_a_stop():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 5100}])
    assert card_of(row, make_plan(budget=CAPITAL))["sizing"]["quantity"] is None


def test_no_entry_range_is_wait_without_quantity():
    plan = make_plan(price_high=None, budget=CAPITAL)
    card = card_of(make_row(), plan)
    assert card["status"] == "대기" and card["sizing"]["quantity"] is None
    assert card["today_action"] == ACTION_NONE
    sell_plan = make_plan(budget=CAPITAL, action="SELL")
    assert card_of(make_row(), sell_plan)["sizing"]["quantity"] is None
    missing = {"market": "KR", "rows": []}
    assert card_of(make_row(), missing)["status"] == "대기"


def test_us_card_uses_fx_converted_capital_and_us_gap_buffer():
    row = make_row(
        levels=[{"level_type": "PULLBACK", "low": 49, "high": 50, "currency": "USD"}, {"level_type": "SUPPORT", "price": 46, "currency": "USD"}],
    )
    plan = make_plan("US", price_high=50.0, budget=None, fx=1400.0)
    sizing = card_of(row, plan, market="US", fx_krw_per_usd=1400.0)["sizing"]
    nav = CAPITAL / 1400.0
    assert sizing["quantity"] == 16 == risk_quantity("US", 50, 46, nav, nav, _us_fee(), 0.5, 20.0)
    assert sizing["gap_buffer_pct"] == 0.5
    assert sizing["one_share_risk"] == pytest.approx(50 - 46 * 0.995)
    assert sizing["notional"] == 16 * 50
    # A US cash bound is converted from KRW with the same FX.
    capped = card_of(row, make_plan("US", price_high=50.0, budget=140_000.0, fx=1400.0), market="US", fx_krw_per_usd=1400.0)["sizing"]
    assert capped["quantity"] == risk_quantity("US", 50, 46, nav, 100.0, _us_fee(), 0.5, 20.0) == 1
    assert capped["binding_bound"] == "CAPITAL_LIMIT"


def test_us_without_fx_shows_fx_unconfirmed_and_no_quantity():
    row = make_row(levels=[{"level_type": "PULLBACK", "high": 50, "low": 49}, {"level_type": "SUPPORT", "price": 46}])
    card = card_of(row, make_plan("US", price_high=50.0, fx=None), market="US")
    assert card["sizing"]["quantity"] is None
    assert card["sizing"]["quantity_label"] == "환율 미확인"
    assert cards_for([row], make_plan("US", price_high=50.0), market="US")["summary"]["fx_status"] == "환율 미확인"


def test_us_fx_is_taken_from_the_validated_trade_plan_when_not_overridden():
    row = make_row(levels=[{"level_type": "PULLBACK", "high": 50, "low": 49}, {"level_type": "SUPPORT", "price": 46}])
    card = card_of(row, make_plan("US", price_high=50.0, fx=1400.0), market="US")
    assert card["sizing"]["quantity"] == 16


def test_levels_in_a_different_currency_are_ignored_for_the_stop():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 4500, "currency": "USD"}])
    assert card_of(row, make_plan(budget=CAPITAL))["sizing"]["quantity"] is None


def test_nearest_support_below_entry_is_chosen():
    row = make_row(levels=[
        {"level_type": "PULLBACK", "low": 4700, "high": 5000},
        {"level_type": "SUPPORT", "price": 4300},
        {"level_type": "INVALIDATION", "price": 4600},
        {"level_type": "STOP_LOSS", "price": 4500},
    ])
    assert card_of(row, make_plan(budget=CAPITAL))["sizing"]["stop"] == 4600.0


# ---------------------------------------------------------------------------
# ATR
# ---------------------------------------------------------------------------


def test_atr_wider_than_support_wins_and_tighter_atr_loses():
    row, plan = make_row(), make_plan(budget=CAPITAL)
    wide = card_of(row, plan, atr_loader=lambda market, ticker, day: 200.0)["sizing"]  # 5000 - 2*200 = 4600
    assert wide["stop"] == 4500.0 and wide["stop_source"] == "SUPPORT"
    assert wide["atr14"] == 200.0 and wide["atr_stop"] == 4600.0 and wide["atr_status"] == "확인"
    atr_wider = card_of(row, plan, atr_loader=lambda market, ticker, day: 300.0)["sizing"]  # 5000 - 600 = 4400
    assert atr_wider["stop"] == 4400.0 and atr_wider["stop_source"] == "ATR"
    assert atr_wider["quantity"] == risk_quantity("KR", 5000, 4400, CAPITAL, CAPITAL, FEE_KR, 0.5, 20.0)
    assert atr_wider["support_stop"] == 4500.0


def test_atr_alone_can_provide_the_stop_and_absent_atr_is_unconfirmed():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}])
    plan = make_plan(budget=CAPITAL)
    only_atr = card_of(row, plan, atr_loader=lambda *args: 250.0)["sizing"]
    assert only_atr["stop"] == 4500.0 and only_atr["stop_source"] == "ATR"
    absent = card_of(make_row(), plan)["sizing"]
    assert absent["atr_status"] == "미확인" and absent["atr14"] is None
    broken = card_of(make_row(), plan, atr_loader=lambda *args: 1 / 0)["sizing"]
    assert broken["atr_status"] == "미확인" and broken["quantity"] == 183


def test_atr_stop_too_wide_triggers_the_warning():
    card = card_of(make_row(), make_plan(budget=CAPITAL), atr_loader=lambda *args: 700.0)  # 5000 - 1400 = 3600 (28%)
    assert "STOP_TOO_WIDE" in codes(card) and card["sizing"]["quantity"] == 0


def test_atr_loader_from_bars_uses_wilder_atr():
    class Bar:
        def __init__(self, high, low, close):
            self.high, self.low, self.close = high, low, close

    start = date(2026, 8, 3)
    bars = {start + timedelta(days=i): Bar(102 + i % 3, 98 - i % 2, 100) for i in range(30)}
    loader = atr_loader_from_bars(lambda market, ticker: bars)
    as_of = start + timedelta(days=30)
    expected = wilder_atr(bars, start + timedelta(days=29))
    assert expected is not None and loader("KR", "AAA", as_of) == expected
    assert atr_loader_from_bars(lambda market, ticker: None)("KR", "AAA", as_of) is None


# ---------------------------------------------------------------------------
# checklist and status
# ---------------------------------------------------------------------------


def price_check(status, *, level_type="BREAKOUT", price=5000, confirmation="close", observation=None, needed=None):
    check = {"level": {"level_type": level_type, "price": price, "confirmation": confirmation}, "status": status}
    if observation:
        check["observation"] = observation
    if needed:
        check["needed"] = needed
    return check


def ready_row(**overrides):
    row = make_row(
        thesis={
            "execution_levels": {
                "levels": [
                    {"level_type": "PULLBACK", "low": 4700, "high": 5000, "confirmation": "close"},
                    {"level_type": "SUPPORT", "price": 4500},
                ],
                "min_relative_volume": 1.2,
                "vwap_required": True,
            },
            "profit_taking_plan": {"enabled": True, "stage_1_price": 5600},
        },
        relative_volume=1.5,
        vwap_distance_pct=0.4,
        market_data_asof="2026-10-02T02:30:00Z",
        research_plan={
            "status": "DATED_PLAN",
            "price_checks": [price_check("MET", observation={"price": 5100, "session": "2026-10-01"})],
            "price_basis_verified": True,
            "source_expired": False,
            "source_valid_until": (NOW + timedelta(days=1)).isoformat(),
            "missing": [],
            "review_due": False,
        },
        **overrides,
    )
    return row


READY_EXTRAS = dict(
    payload_extra={"market_regime": "uptrend"},
    earnings_loader=lambda market, ticker, row: date(2026, 11, 30),
)


def test_all_items_met_makes_a_ready_candidate_with_a_limit_example():
    card = card_of(ready_row(), make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert [item["met"] for item in card["entry_checklist"]] == [True, True, True, True]
    assert card["status"] == "주문 가능 후보" and card["status_code"] == "READY"
    assert card["today_action"] == ACTION_LIMIT_EXAMPLE
    assert card["sizing"]["quantity_label"] == "183주" and card["sizing"]["reference_only"] is False
    assert not [b for b in card["badges"] if b["severity"] == "warn"]
    assert card["order_ready"] is False and card["execution_authorized"] is False
    assert card["past_performance"] == {"status": "검증 전", "samples": 0, "min_samples": 30}


def test_one_unmet_item_keeps_the_card_waiting():
    row = ready_row()
    row["research_plan"]["price_checks"] = [price_check("NOT_MET", observation={"price": 4900, "session": "2026-10-01"})]
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert card["entry_checklist"][0]["met"] is False and "미충족" in card["entry_checklist"][0]["evidence"]
    assert card["status"] == "대기" and card["today_action"] == ACTION_NONE
    assert card["sizing"]["quantity_label"] == "183주 · 참고용 (조건 충족 전)"


def test_unknown_items_are_not_treated_as_met():
    row = ready_row()
    row["research_plan"]["price_checks"] = [price_check("EVIDENCE_NEEDED", needed="해당 거래일의 검증된 정규장 종가")]
    row["relative_volume"] = None
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    met = {item["label"]: item["met"] for item in card["entry_checklist"]}
    assert met["돌파 5,000 · 종가 확인"] is None
    assert met["상대 거래량 1.2배 이상"] is None
    assert card["status"] == "대기"


def test_volume_and_vwap_items_use_only_structured_numbers():
    row = ready_row()
    row["relative_volume"] = 1.0
    row["vwap_distance_pct"] = -0.3
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    met = {item["label"]: item["met"] for item in card["entry_checklist"]}
    assert met["상대 거래량 1.2배 이상"] is False and met["VWAP 위 유지"] is False
    row["market_data_asof"] = None  # an unusable quote clock makes the live numbers unknown
    stale = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert {item["met"] for item in stale["entry_checklist"] if item["label"] in {"VWAP 위 유지"}} == {None}


def test_free_text_volume_rule_stays_unknown():
    row = ready_row()
    row["thesis"]["execution_levels"].pop("min_relative_volume")
    row["thesis"]["execution_levels"]["levels"][0]["volume_rule"] = "RVOL >= 1.2"
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    volume = next(item for item in card["entry_checklist"] if item["label"] == "거래량 조건")
    assert volume["met"] is None
    assert card["status"] == "대기"


def test_stale_plan_row_makes_freshness_unknown_and_blocks_ready():
    card = card_of(ready_row(), make_plan(budget=CAPITAL, status="RECHECK"), **READY_EXTRAS)
    assert card["entry_checklist"][-1]["label"] == "시세·계좌 최신성" and card["entry_checklist"][-1]["met"] is None
    assert card["status"] == "대기"
    assert card_of(ready_row(), make_plan(budget=CAPITAL, fresh=False), **READY_EXTRAS)["status"] == "대기"


def test_without_structured_prices_text_conditions_are_listed_as_unknown():
    row = make_row(levels=[{"level_type": "SUPPORT", "price": 4500}], thesis={"execution_levels": {"levels": [{"level_type": "SUPPORT", "price": 4500}], "close_confirm_rule": "종가가 5,000원을 넘으면 진입"}})
    plan = make_plan(budget=CAPITAL)
    plan["rows"][0]["trigger_conditions"] = ["거래량 1.5배 이상"]
    card = card_of(row, plan)
    declared = [item for item in card["entry_checklist"] if item["label"] != "시세·계좌 최신성"]
    assert declared and all(item["met"] is None for item in declared)
    assert any("자동 판정 불가" in item["evidence"] for item in declared)
    assert card["status"] == "대기"
    empty = card_of(make_row(levels=[{"level_type": "SUPPORT", "price": 4500}]), make_plan(budget=CAPITAL))
    assert empty["entry_checklist"] == [] and empty["status"] == "대기"
    assert any("구조화된 진입 조건" in reason for reason in empty["reasons"])


def test_reference_role_levels_are_not_required_items():
    row = ready_row()
    row["research_plan"]["price_checks"].append(
        {"level": {"level_type": "BREAKOUT", "price": 5300, "entry_condition_role": "reference"}, "status": "NOT_MET"}
    )
    assert card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)["status"] == "주문 가능 후보"


# ---------------------------------------------------------------------------
# M5 warnings and their unknown counterparts
# ---------------------------------------------------------------------------


def hold_back(card):
    assert card["status"] == "매수 보류 권고"
    assert card["today_action"] == ACTION_NONE
    assert "참고용 · 보류" in card["sizing"]["quantity_label"]
    assert card["sizing"]["reference_only"] is True


def test_earnings_within_three_sessions_warns_and_a_far_future_date_does_not():
    row, plan = ready_row(), make_plan(budget=CAPITAL)
    soon = card_of(row, plan, payload_extra={"market_regime": "uptrend"}, earnings_loader=lambda *args: "2026-10-06")
    assert "EARNINGS_WITHIN_3D" in codes(soon)
    hold_back(soon)
    far = card_of(row, plan, payload_extra={"market_regime": "uptrend"}, earnings_loader=lambda *args: date(2026, 10, 30))
    assert not {"EARNINGS_WITHIN_3D", "EARNINGS_UNKNOWN"} & set(codes(far))
    assert far["status"] == "주문 가능 후보"
    # a past date used to count as "safe"; it says nothing about the next report (see the round-3 tests)
    past = card_of(row, plan, payload_extra={"market_regime": "uptrend"}, earnings_loader=lambda *args: date(2026, 9, 30))
    assert "EARNINGS_UNKNOWN" in codes(past) and "EARNINGS_WITHIN_3D" not in codes(past)


@pytest.mark.parametrize("loader", [None, lambda *args: None, lambda *args: "not-a-date", lambda *args: 1 / 0])
def test_unknown_earnings_date_is_an_info_badge_not_a_warning(loader):
    card = card_of(ready_row(), make_plan(budget=CAPITAL), payload_extra={"market_regime": "uptrend"}, earnings_loader=loader)
    badge = next(b for b in card["badges"] if b["code"] == "EARNINGS_UNKNOWN")
    assert badge["severity"] == "info"
    assert card["status"] == "주문 가능 후보"


def test_default_earnings_loader_reads_the_rows_own_evidence():
    row = ready_row()
    row["earnings_date"] = "2026-10-05"
    card = card_of(row, make_plan(budget=CAPITAL), payload_extra={"market_regime": "uptrend"}, earnings_loader=default_earnings_loader)
    assert "EARNINGS_WITHIN_3D" in codes(card)
    assert "EARNINGS_UNKNOWN" in codes(card_of(ready_row(), make_plan(budget=CAPITAL), earnings_loader=default_earnings_loader))


def test_correction_regime_warns_and_unknown_regime_is_info():
    row, plan = ready_row(), make_plan(budget=CAPITAL)
    warned = card_of(row, plan, payload_extra={"market_regime": "correction"}, earnings_loader=READY_EXTRAS["earnings_loader"])
    assert "REGIME_CORRECTION" in codes(warned)
    hold_back(warned)
    nested = card_of(row, plan, payload_extra={"regime": {"state": "CORRECTION"}}, earnings_loader=READY_EXTRAS["earnings_loader"])
    assert "REGIME_CORRECTION" in codes(nested)
    unknown = card_of(row, plan, earnings_loader=READY_EXTRAS["earnings_loader"])
    assert next(b for b in unknown["badges"] if b["code"] == "REGIME_UNKNOWN")["severity"] == "info"
    assert unknown["status"] == "주문 가능 후보"


def held_rows(count, sector="반도체"):
    return [make_row(f"H{i}", held=True, sector=sector) for i in range(count)]


def test_three_held_names_in_the_sector_warn_and_two_do_not():
    plan = make_plan(budget=CAPITAL)
    three = cards_for([ready_row(), *held_rows(3)], plan, **READY_EXTRAS)["cards"]["AAA"]
    assert "SAME_SECTOR_3PLUS" in codes(three)
    hold_back(three)
    two = cards_for([ready_row(), *held_rows(2)], plan, **READY_EXTRAS)["cards"]["AAA"]
    assert "SAME_SECTOR_3PLUS" not in codes(two)
    other_sector = cards_for([ready_row(), *held_rows(3, sector="은행")], plan, **READY_EXTRAS)["cards"]["AAA"]
    assert "SAME_SECTOR_3PLUS" not in codes(other_sector)


def test_held_status_comes_from_the_account_positions_too():
    positions = [{"canonical_ticker": f"H{i}", "quantity": 5, "available_qty": 5} for i in range(3)]
    rows = [ready_row(), *[make_row(f"H{i}", held=False) for i in range(3)]]
    snapshot = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "positions": positions}
    card = cards_for(rows, make_plan(budget=CAPITAL), account_snapshot=snapshot, **READY_EXTRAS)["cards"]["AAA"]
    assert "SAME_SECTOR_3PLUS" in codes(card)


def test_unknown_sector_is_an_info_badge():
    row = ready_row()
    row["sector"] = ""
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert next(b for b in card["badges"] if b["code"] == "SECTOR_UNKNOWN")["severity"] == "info"
    assert card["status"] == "주문 가능 후보"


def test_recent_stop_out_warns_only_inside_the_cooldown_and_is_unavailable_otherwise():
    plan = make_plan(budget=CAPITAL)
    fresh = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "recent_stop_loss_sells": [{"canonical_ticker": "AAA", "sold_at": (NOW - timedelta(hours=10)).isoformat()}]}
    old = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "recent_stop_loss_sells": [{"canonical_ticker": "AAA", "sold_at": (NOW - timedelta(hours=30)).isoformat()}]}
    other = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "recent_stop_loss_sells": [{"canonical_ticker": "BBB", "sold_at": (NOW - timedelta(hours=1)).isoformat()}]}
    warned = cards_for([ready_row()], plan, account_snapshot=fresh, **READY_EXTRAS)
    assert "RECENT_STOP_OUT_24H" in codes(warned["cards"]["AAA"])
    assert "RECENT_STOP_OUT_24H" not in warned["summary"]["unavailable_checks"]
    hold_back(warned["cards"]["AAA"])
    for snapshot in (old, other):
        result = cards_for([ready_row()], plan, account_snapshot=snapshot, **READY_EXTRAS)
        assert "RECENT_STOP_OUT_24H" not in codes(result["cards"]["AAA"])
    unavailable = cards_for([ready_row()], plan, account_snapshot={"as_of": (NOW - timedelta(hours=1)).isoformat(), "positions": []}, **READY_EXTRAS)
    assert "RECENT_STOP_OUT_24H" not in codes(unavailable["cards"]["AAA"])
    assert "RECENT_STOP_OUT_24H" in unavailable["summary"]["unavailable_checks"]


# ---------------------------------------------------------------------------
# M6 target filter
# ---------------------------------------------------------------------------


def with_profit_plan(price, *, enabled=True):
    row = ready_row()
    row["thesis"]["profit_taking_plan"] = {"enabled": enabled, "stage_1_price": price}
    return row


def test_target_below_five_percent_excludes_the_candidate():
    card = card_of(with_profit_plan(5200), make_plan(budget=CAPITAL), **READY_EXTRAS)  # +4% from the 5,000 entry
    assert "TARGET_BELOW_5PCT" in codes(card)
    assert card["status"] == "권장 제외" and card["status_code"] == "EXCLUDED"
    assert card["today_action"] == ACTION_NONE
    assert card["target"]["upside_pct"] == pytest.approx(4.0)
    assert "참고용 · 제외" in card["sizing"]["quantity_label"]


def test_target_at_or_above_five_percent_is_kept():
    for price in (5250, 6000):
        card = card_of(with_profit_plan(price), make_plan(budget=CAPITAL), **READY_EXTRAS)
        assert not {"TARGET_BELOW_5PCT", "TARGET_UNKNOWN"} & set(codes(card))
        assert card["status"] == "주문 가능 후보"


def test_highest_structured_target_decides_and_take_profit_levels_count():
    row = ready_row()
    row["thesis"]["profit_taking_plan"] = {"enabled": True, "stage_1_price": 5100, "stage_2_price": 5800}
    assert card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)["target"]["price"] == 5800.0
    row = make_row(levels=[
        {"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 4500},
        {"level_type": "TAKE_PROFIT", "price": 5100}, {"level_type": "TRIM", "price": 4800},
    ])
    card = card_of(row, make_plan(budget=CAPITAL))
    assert card["target"]["price"] == 5100.0 and "TARGET_BELOW_5PCT" in codes(card)  # the TRIM below entry is a risk level


def test_unknown_target_is_an_info_badge_and_not_an_exclusion():
    no_plan = ready_row()
    no_plan["thesis"].pop("profit_taking_plan")
    for row in (no_plan, with_profit_plan(5100, enabled=False)):
        card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
        assert next(b for b in card["badges"] if b["code"] == "TARGET_UNKNOWN")["severity"] == "info"
        assert card["status"] == "주문 가능 후보"
        assert card["target"]["status"] == "미확인"


def test_exclusion_beats_hold_back_and_counts_are_summarized():
    rows = [with_profit_plan(5100), ready_row(), ready_row()]
    rows[0]["ticker"], rows[1]["ticker"], rows[2]["ticker"] = "EXC", "RDY", "HLD"
    plan = make_plan(budget=CAPITAL)
    plan["rows"] = [{**plan["rows"][0], "ticker": ticker} for ticker in ("EXC", "RDY", "HLD")]
    rows[1]["thesis"]["profit_taking_plan"] = {"enabled": True, "stage_1_price": 6000}
    rows[2]["thesis"]["profit_taking_plan"] = {"enabled": True, "stage_1_price": 6000}
    rows.append(make_row("WTG", thesis={"stance": "BUY"}))
    plan["rows"].append({**plan["rows"][0], "ticker": "WTG"})

    def loader(market, ticker, row):
        return date(2026, 10, 6) if ticker in {"EXC", "HLD"} else date(2026, 11, 30)

    result = cards_for(rows, plan, payload_extra={"market_regime": "uptrend"}, earnings_loader=loader)
    statuses = {ticker: card["status"] for ticker, card in result["cards"].items()}
    assert statuses == {"EXC": "권장 제외", "RDY": "주문 가능 후보", "HLD": "매수 보류 권고", "WTG": "대기"}
    summary = result["summary"]
    assert (summary["ready_count"], summary["held_back_count"], summary["excluded_count"], summary["wait_count"]) == (1, 1, 1, 1)
    assert summary["card_count"] == 4


# ---------------------------------------------------------------------------
# held rows and today's action
# ---------------------------------------------------------------------------


def held_stop_row(**thesis):
    return make_row(
        "HELD1",
        held=True,
        thesis={"stance": "HOLD", "risk_action_level": {"level_type": "SUPPORT", "price": 4500}, **thesis},
        last_price=5400,
    )


def test_held_row_with_a_higher_trailing_stop_is_a_stop_raise_review():
    row = held_stop_row(profit_taking_plan={"enabled": True, "trailing_stop_price": 4900})
    card = card_of(row, make_plan(ticker="HELD1", action="HOLD", price_high=None))
    assert card["status"] == "보유 점검"
    assert card["today_action"] == ACTION_RAISE_STOP
    assert card["stop_raise"] == {"existing_stop": 4500.0, "proposed_stop": 4900.0, "proposed_source": "TRAILING_STOP_PLAN", "last_price": 5400.0}
    assert card["sizing"]["quantity"] is None


def test_held_row_atr_stop_can_raise_and_lower_candidates_do_not():
    plan = make_plan(ticker="HELD1", action="HOLD", price_high=None)
    raised = card_of(held_stop_row(), plan, atr_loader=lambda *args: 200.0)  # 5400 - 400 = 5000 > 4500
    assert raised["today_action"] == ACTION_RAISE_STOP and raised["stop_raise"]["proposed_source"] == "ATR"
    unchanged = card_of(held_stop_row(), plan, atr_loader=lambda *args: 500.0)  # 5400 - 1000 = 4400 < 4500
    assert unchanged["today_action"] == ACTION_NONE and unchanged["stop_raise"] is None
    no_evidence = card_of(held_stop_row(), plan)
    assert no_evidence["today_action"] == ACTION_NONE
    disabled = card_of(held_stop_row(profit_taking_plan={"enabled": False, "trailing_stop_price": 5000}), plan)
    assert disabled["stop_raise"] is None


def test_held_row_without_an_existing_stop_never_proposes_a_raise():
    row = held_stop_row(profit_taking_plan={"enabled": True, "trailing_stop_price": 4900})
    row["thesis"].pop("risk_action_level")
    assert card_of(row, make_plan(ticker="HELD1", action="HOLD", price_high=None))["stop_raise"] is None


def test_non_held_bearish_row_has_no_order_card_content():
    row = make_row("SELLME", thesis={"stance": "SELL"})
    card = card_of(row, make_plan(ticker="SELLME", action="WAIT", price_high=None))
    assert card["status"] == "해당 없음" and card["badges"] == [] and card["sizing"]["quantity"] is None
    assert card["today_action"] == ACTION_NONE


# ---------------------------------------------------------------------------
# determinism, safety, no order authority
# ---------------------------------------------------------------------------


def everything_result():
    rows = [ready_row(), *held_rows(3), with_profit_plan(5100)]
    rows[-1]["ticker"] = "EXC"
    plan = make_plan(budget=CAPITAL)
    plan["rows"].append({**plan["rows"][0], "ticker": "EXC"})
    snapshot = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "recent_stop_loss_sells": [{"canonical_ticker": "AAA", "sold_at": (NOW - timedelta(hours=2)).isoformat()}], "positions": []}
    return cards_for(
        rows, plan, account_snapshot=snapshot, payload_extra={"market_regime": "correction"},
        earnings_loader=lambda *args: date(2026, 10, 6), atr_loader=lambda *args: 100.0,
    )


def test_same_input_gives_an_identical_result():
    first, second = everything_result(), everything_result()
    assert first == second
    assert json.dumps(first, sort_keys=True, ensure_ascii=False) == json.dumps(second, sort_keys=True, ensure_ascii=False)


def test_inputs_are_not_mutated():
    rows = [ready_row()]
    plan = make_plan(budget=CAPITAL)
    snapshot_rows, snapshot_plan = json.dumps(rows, sort_keys=True), json.dumps(plan, sort_keys=True)
    cards_for(rows, plan, **READY_EXTRAS)
    assert json.dumps(rows, sort_keys=True) == snapshot_rows and json.dumps(plan, sort_keys=True) == snapshot_plan


def test_every_card_and_the_summary_never_authorize_orders():
    result = everything_result()
    assert result["summary"]["order_ready"] is False and result["summary"]["execution_authorized"] is False
    for card in result["cards"].values():
        assert card["order_ready"] is False and card["execution_authorized"] is False


def test_cards_pass_the_strategy_payload_safety_checks_unchanged():
    result = everything_result()
    rows = []
    for ticker, card in result["cards"].items():
        rows.append({"ticker": ticker, "thesis": {"stance": "BUY"}, "execution": {}, "order_card": card})
    payload = {"markets": {"kr": {"rows": rows, "order_card_summary": result["summary"]}}}
    assert_strategy_payload_safe(payload)
    assert_strategy_semantics(payload)
    assert _strip_strategy_identifiers(payload) == payload  # nothing is redacted or removed


def test_build_order_cards_rejects_unsupported_markets():
    with pytest.raises(ValueError):
        build_order_cards({"market": "JP", "rows": []}, {}, settings=SETTINGS, now=NOW)


def test_real_trade_plan_integration_gives_a_card_without_a_stop_or_entry_guess():
    row = {
        "ticker": "AAA",
        "is_held": False,
        "sector": "반도체",
        "last_price": 5000,
        "quality": {"row_valid_until": "2026-10-02T04:00:00Z"},
        "portfolio_action": {
            "action_now": "WATCH", "delta_krw_now": 0,
            "action_if_triggered": "ADD_IF_TRIGGERED", "delta_krw_if_triggered": 600_000,
        },
        "thesis": {
            "stance": "BUY",
            "analysis_asof": "2026-10-02T01:00:00Z",
            "execution_levels": {"levels": [
                {"level_type": "PULLBACK", "low": 4700, "high": 5000, "confirmation": "close"},
                {"level_type": "SUPPORT", "price": 4500},
            ]},
        },
    }
    snapshot = {
        "as_of": "2026-10-02T02:00:00Z", "snapshot_health": "VALID", "pending_orders": [],
        "available_cash_krw": 10_000_000, "buying_power_krw": 10_000_000,
        "constraints": {"min_cash_buffer_krw": 0}, "positions": [],
    }
    payload = {"market": "KR", "rows": [row]}
    plan = build_trade_plan(payload, account_snapshot=snapshot, now=NOW)
    result = build_order_cards(payload, plan, settings=SETTINGS, account_snapshot=snapshot, now=NOW)
    card = result["cards"]["AAA"]
    assert card["sizing"]["entry"] == plan["rows"][0]["price_high"] == 5000.0
    assert card["sizing"]["quantity"] == risk_quantity("KR", 5000, 4500, CAPITAL, 10_000_000, FEE_KR, 0.5, 20.0)
    assert card["sizing"]["binding_bound"] == "TRADE_RISK_LIMIT"
    assert plan["rows"][0]["order_ready"] is False and card["order_ready"] is False
    assert card["status"] == "대기"  # the declared level has no observed close yet


# ---------------------------------------------------------------------------
# site build and rendering
# ---------------------------------------------------------------------------


def _fake_packet(market, **kwargs):
    from tests.scheduled.test_mobile_investment_site import _packet

    result = _packet(market, public=kwargs.get("public", False))
    if not kwargs.get("public", False):
        result["body"]["current"]["private_portfolio_overlay"]["actions"][0]["risk_action_level"] = {"level_type": "SUPPORT", "price": 100}
    return result


def _fake_sources(archive, payload, **kwargs):
    return {
        "status": "EXACT_RUN_ACCOUNT", "fx_status": "BROKER_REFERENCE_RATE",
        "account_snapshot": {
            "as_of": "2026-07-16T09:00:00+09:00", "snapshot_health": "VALID",
            "available_cash_krw": 1000, "buying_power_krw": 1000,
            "constraints": {"min_cash_buffer_krw": 0}, "pending_orders": [],
            "positions": [{"canonical_ticker": "SECRET.HOLD", "quantity": 3.5, "available_qty": 2.5}],
        },
        "fx_krw_per_usd": 1400, "fx_asof": "2026-07-16T09:00:00+09:00",
    }


def _build(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile_site, "build_surface_packet", _fake_packet)
    monkeypatch.setattr(mobile_site, "load_trade_plan_sources", _fake_sources)
    build_mobile_site(site_dir=tmp_path / "site", archive_dir=tmp_path / "archive")
    return json.loads((tmp_path / "site/mobile/strategy.json").read_text(encoding="utf-8"))


def test_site_build_attaches_a_card_to_every_row_and_a_summary(tmp_path, monkeypatch):
    strategy = _build(tmp_path, monkeypatch)
    for key in ("kr", "us"):
        market = strategy["markets"][key]
        assert market["rows"]
        for row in market["rows"]:
            card = row["order_card"]
            assert card["order_ready"] is False and card["execution_authorized"] is False
            assert card["status"] in {"대기", "보유 점검", "해당 없음", "주문 가능 후보", "매수 보류 권고", "권장 제외"}
            assert card["past_performance"]["status"] == "검증 전"
        summary = market["order_card_summary"]
        assert summary["card_count"] == len(market["rows"])
        assert summary["order_ready"] is False
        assert "ATR14" in summary["unavailable_checks"] and "RECENT_STOP_OUT_24H" in summary["unavailable_checks"]
    public = json.loads((tmp_path / "site/mobile/public.json").read_text(encoding="utf-8"))
    assert "order_card" not in json.dumps(public)
    assert "SECRET.HOLD" not in json.dumps(public)


def test_site_build_shows_unconfirmed_settings_instead_of_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile_site, "load_order_card_settings_or_none", lambda *args, **kwargs: None)
    strategy = _build(tmp_path, monkeypatch)
    for key in ("kr", "us"):
        assert strategy["markets"][key]["order_card_summary"]["settings_status"] == "설정 미확인"
        assert all(row["order_card"]["status"] == "설정 미확인" for row in strategy["markets"][key]["rows"])
        assert all(row["order_card"]["sizing"]["quantity"] is None for row in strategy["markets"][key]["rows"])


def test_card_failure_never_breaks_the_strategy_page(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(mobile_site, "build_order_cards", broken)
    strategy = _build(tmp_path, monkeypatch)
    for key in ("kr", "us"):
        market = strategy["markets"][key]
        assert market["order_card_summary"]["settings_status"] == "카드 계산 실패"
        assert all("order_card" not in row for row in market["rows"])


def _js_segment() -> str:
    source = mobile_site._PRIVATE_JS
    return source[source.index("function orderCardBadges"): source.index("function card(row, market, topTickers, marketId)")]


def test_private_js_contains_the_order_card_markers_and_no_inline_handlers():
    source = mobile_site._PRIVATE_JS
    for marker in ("function orderCardBlock", "function orderCardBadges", "주문 카드", "오늘 할 일", "oc-badge", "검증 전", "진입 체크리스트", "${orderCardBlock(orderCard, sizingBlocked)}", "${orderCardBadges(orderCard)}"):
        assert marker in source
    segment = _js_segment()
    assert not re.search(r"\son[a-z]+\s*=", segment)
    assert "innerHTML" not in segment and "eval(" not in segment
    assert "참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다" in segment


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_private_js_parses_and_the_order_card_renders_escaped(tmp_path):
    script = tmp_path / "private.js"
    script.write_text(mobile_site._PRIVATE_JS, encoding="utf-8")
    parsed = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True, timeout=60)
    assert parsed.returncode == 0, parsed.stderr

    result = everything_result()
    card = result["cards"]["AAA"]
    card["badges"].append({"code": "X", "label_ko": "<img src=x onerror=alert(1)>", "severity": "warn"})
    program = (
        _real_js_helpers()
        + "\n"
        + _js_segment()
        + f"\nconst card = {json.dumps(card, ensure_ascii=False)};"
        + "\nconsole.log(JSON.stringify({badges: orderCardBadges(card), block: orderCardBlock(card), none: orderCardBlock(null) + orderCardBadges(null)}));"
    )
    run = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    rendered = json.loads(run.stdout)
    assert "<img" not in rendered["badges"] and "&lt;img" in rendered["badges"]
    assert "주문 카드" in rendered["block"] and "오늘 할 일" in rendered["block"] and "검증 전" in rendered["block"]
    assert "진입 체크리스트" in rendered["block"] and "참고용 정보이며" in rendered["block"]
    assert rendered["none"] == ""


# ---------------------------------------------------------------------------
# review round 2: held add-ons, shared budget, freshness, expiry, text rules,
# stops inside the zone, sector unknowns, minors, JS robustness
# ---------------------------------------------------------------------------


def held_snapshot(ticker, quantity, **extra):
    return {
        "as_of": (NOW - timedelta(hours=1)).isoformat(),
        "positions": [{"canonical_ticker": ticker, "quantity": quantity, "available_qty": quantity}],
        **extra,
    }


def multi_plan(tickers, budget, **kwargs):
    plan = make_plan(budget=budget, **kwargs)
    base = plan["rows"][0]
    plan["rows"] = [{**base, "ticker": ticker} for ticker in tickers]
    return plan


def named_ready_row(ticker, **overrides):
    row = ready_row(**overrides)
    row["ticker"] = ticker
    return row


def checklist_item(card, label):
    return next(item for item in card["entry_checklist"] if item["label"] == label)


FRESH_LABEL = "시세·계좌 최신성"


@pytest.mark.parametrize(
    ("held_quantity", "expected", "binding"),
    [(600, 183, "TRADE_RISK_LIMIT"), (700, 100, "SYMBOL_WEIGHT_LIMIT"), (800, 0, "SYMBOL_WEIGHT_LIMIT"), (900, 0, "SYMBOL_WEIGHT_LIMIT")],
)
def test_held_add_on_buy_counts_the_existing_position_against_the_symbol_weight(held_quantity, expected, binding):
    plan = make_plan(budget=CAPITAL)
    assert card_of(ready_row(), plan, **READY_EXTRAS)["sizing"]["quantity"] == 183  # a new name has no committed value
    card = card_of(ready_row(held=True), plan, account_snapshot=held_snapshot("AAA", held_quantity), **READY_EXTRAS)
    sizing = card["sizing"]
    assert sizing["quantity"] == expected
    assert sizing["binding_bound"] == binding
    assert sizing["held_quantity"] == held_quantity
    assert sizing["held_value"] == held_quantity * 5000.0
    assert sizing["existing_weight_pct"] == pytest.approx(held_quantity * 5000 / CAPITAL * 100)
    if expected == 0:
        assert card["status"] != "주문 가능 후보" and "비중" in sizing["reason"]


def test_held_add_on_with_unknown_quantity_shows_no_quantity():
    plan = make_plan(budget=CAPITAL)
    for snapshot in (None, {"as_of": (NOW - timedelta(hours=1)).isoformat(), "positions": []}):
        card = card_of(ready_row(held=True), plan, account_snapshot=snapshot, **READY_EXTRAS)
        assert card["sizing"]["quantity"] is None and card["sizing"]["computed"] is False
        assert card["sizing"]["quantity_label"] == "보유 수량 미확인"
        assert card["status"] != "주문 가능 후보" and card["today_action"] == ACTION_NONE
    unusable = held_snapshot("AAA", 0)
    assert card_of(ready_row(held=True), plan, account_snapshot=unusable, **READY_EXTRAS)["sizing"]["quantity_label"] == "보유 수량 미확인"


def test_target_filter_applies_to_held_add_on_buys_too():
    row = with_profit_plan(5200)  # +4% from the entry
    row["is_held"] = True
    card = card_of(row, make_plan(budget=CAPITAL), account_snapshot=held_snapshot("AAA", 10), **READY_EXTRAS)
    assert "TARGET_BELOW_5PCT" in codes(card)
    assert card["status"] == "권장 제외" and card["target"]["upside_pct"] == pytest.approx(4.0)
    good = with_profit_plan(6000)
    good["is_held"] = True
    kept = card_of(good, make_plan(budget=CAPITAL), account_snapshot=held_snapshot("AAA", 10), **READY_EXTRAS)
    assert kept["status"] == "주문 가능 후보" and kept["target"]["status"] == "확인"


def test_held_row_without_a_buy_flow_has_no_target_and_stays_a_holding_review():
    card = card_of(held_stop_row(), make_plan(ticker="HELD1", action="HOLD", price_high=None))
    assert card["status"] == "보유 점검" and card["target"] is None


def test_ready_cards_share_the_new_buy_budget_in_plan_priority_order():
    rows = [named_ready_row(ticker) for ticker in ("A", "B", "C", "D")]
    plan = multi_plan(["C", "A", "D", "B"], 1_000_000)  # the plan, not the payload, orders priority
    result = cards_for(rows, plan, **READY_EXTRAS)
    cards, summary = result["cards"], result["summary"]
    assert cards["C"]["sizing"]["quantity"] == 183 and cards["C"]["sizing"]["budget_capped"] is False
    capped = cards["A"]["sizing"]
    assert 0 < capped["quantity"] < 183 and capped["budget_capped"] is True
    assert capped["binding_bound"] == "CAPITAL_LIMIT"
    assert "예산 잔여 기준" in capped["budget_basis"] and "예산 잔여 기준" in cards["C"]["sizing"]["budget_basis"]
    assert capped["budget_before_krw"] == pytest.approx(1_000_000 - 183 * 5000 * (1 + FEE_KR / 10_000), abs=0.01)
    for ticker in ("D", "B"):
        assert cards[ticker]["sizing"]["quantity"] == 0 and cards[ticker]["status"] != "주문 가능 후보"
        assert cards[ticker]["today_action"] == ACTION_NONE
    spent = sum(cards[t]["sizing"]["quantity"] * 5000 * (1 + FEE_KR / 10_000) for t in cards)
    assert spent <= 1_000_000
    assert summary["ready_count"] == 2
    assert summary["budget_krw"] == 1_000_000 and summary["budget_allocated_krw"] == pytest.approx(spent, abs=0.5)
    assert summary["budget_remaining_krw"] == pytest.approx(1_000_000 - spent, abs=0.5)


def test_cards_that_are_not_ready_do_not_consume_the_shared_budget():
    waiting = named_ready_row("N")
    waiting["research_plan"]["price_checks"] = [price_check("NOT_MET", observation={"price": 4900, "session": "2026-10-01"})]
    rows = [waiting, named_ready_row("R")]
    result = cards_for(rows, multi_plan(["N", "R"], 1_000_000), **READY_EXTRAS)
    assert result["cards"]["N"]["status"] == "대기"
    assert result["cards"]["R"]["sizing"]["quantity"] == 183 and result["cards"]["R"]["sizing"]["budget_capped"] is False
    assert result["summary"]["budget_allocated_krw"] == pytest.approx(183 * 5000 * (1 + FEE_KR / 10_000), abs=0.5)


def test_shared_budget_without_a_known_budget_is_marked_and_not_applied():
    rows = [named_ready_row("A"), named_ready_row("B")]
    result = cards_for(rows, multi_plan(["A", "B"], None), **READY_EXTRAS)
    assert [result["cards"][t]["sizing"]["quantity"] for t in ("A", "B")] == [183, 183]
    assert all("예산 미확인" in result["cards"][t]["sizing"]["budget_basis"] for t in ("A", "B"))
    assert result["summary"]["budget_krw"] is None and result["summary"]["budget_allocated_krw"] is None


@pytest.mark.parametrize("status", ["UNSIZED", "NO_QUANTITY", "RECHECK", "BLOCKED", None])
def test_freshness_is_unknown_unless_the_plan_row_is_conditional_or_observe(status):
    card = card_of(ready_row(), make_plan(budget=CAPITAL, status=status), **READY_EXTRAS)
    assert checklist_item(card, FRESH_LABEL)["met"] is None
    assert card["status"] == "대기"


@pytest.mark.parametrize("status", ["CONDITIONAL", "OBSERVE"])
def test_freshness_is_met_for_a_live_conditional_or_observe_row(status):
    card = card_of(ready_row(), make_plan(budget=CAPITAL, status=status), **READY_EXTRAS)
    assert checklist_item(card, FRESH_LABEL)["met"] is True and card["status"] == "주문 가능 후보"


@pytest.mark.parametrize("valid_until", [NOW - timedelta(minutes=1), NOW, "garbage", "", None])
def test_freshness_is_unknown_when_the_plan_row_is_expired_or_undated(valid_until):
    plan = make_plan(budget=CAPITAL)
    plan["rows"][0]["valid_until"] = valid_until.isoformat() if isinstance(valid_until, datetime) else valid_until
    card = card_of(ready_row(), plan, **READY_EXTRAS)
    assert checklist_item(card, FRESH_LABEL)["met"] is None
    assert card["status"] == "대기"


def test_us_fx_older_than_a_day_is_unconfirmed_and_gives_no_quantity():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 49, "high": 50, "currency": "USD"}, {"level_type": "SUPPORT", "price": 46, "currency": "USD"}])
    old = make_plan("US", price_high=50.0, fx=1400.0, fx_asof=(NOW - timedelta(hours=30)).isoformat())
    for override in (None, 1400.0):
        card = card_of(row, old, market="US", fx_krw_per_usd=override)
        assert card["sizing"]["quantity"] is None and card["sizing"]["quantity_label"] == "환율 미확인"
    result = cards_for([row], old, market="US")
    assert result["summary"]["fx_status"] == "환율 미확인"
    ok = make_plan("US", price_high=50.0, fx=1400.0, fx_asof=(NOW - timedelta(hours=23)).isoformat())
    assert card_of(row, ok, market="US")["sizing"]["quantity"] == 16
    undated = make_plan("US", price_high=50.0, fx=1400.0)
    undated["fx_asof"] = None
    assert card_of(row, undated, market="US")["sizing"]["quantity"] is None


def test_expired_source_signal_can_never_be_ready():
    row = ready_row()
    row["research_plan"]["source_expired"] = True
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    expiry = checklist_item(card, "시그널 만료")
    assert expiry["met"] is False
    prices = [item for item in card["entry_checklist"] if item["kind"] == "price"]
    assert prices and all(item["met"] is False for item in prices)
    assert card["status"] == "대기" and card["today_action"] == ACTION_NONE


@pytest.mark.parametrize("flag", ["review_due", "price_basis_verified"])
def test_review_due_or_unverified_price_basis_makes_price_items_unknown(flag):
    row = ready_row()
    row["research_plan"][flag] = True if flag == "review_due" else False
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    prices = [item for item in card["entry_checklist"] if item["kind"] == "price"]
    assert prices and all(item["met"] is None for item in prices)
    assert card["status"] == "대기"
    row["research_plan"].pop(flag)  # an absent flag is not "verified" either
    if flag == "price_basis_verified":
        assert card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)["status"] == "대기"


def test_free_text_stage_rules_stay_unknown_next_to_structured_items():
    row = ready_row()
    row["thesis"]["execution_levels"]["intraday_pilot_rule"] = "장중 거래량이 급증하면 시험 진입"
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    text = [item for item in card["entry_checklist"] if item["kind"] == "text"]
    assert len(text) == 1 and text[0]["met"] is None and "자동 판정 불가" in text[0]["evidence"]
    assert card["status"] == "대기"
    # a rule whose confirmation a structured level already covers is not listed twice
    covered = ready_row()
    covered["thesis"]["execution_levels"]["close_confirm_rule"] = "종가 5,000원 이상 유지"
    result = card_of(covered, make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert not [item for item in result["entry_checklist"] if item["kind"] == "text"]
    assert result["status"] == "주문 가능 후보"


def test_trigger_conditions_stay_unknown_next_to_structured_items():
    plan = make_plan(budget=CAPITAL)
    plan["rows"][0]["trigger_conditions"] = ["거래량 1.5배 이상 동반", "거래량 1.5배 이상 동반", " "]
    card = card_of(ready_row(), plan, **READY_EXTRAS)
    triggers = [item for item in card["entry_checklist"] if item["label"] == "발동 조건"]
    assert len(triggers) == 1 and triggers[0]["met"] is None
    assert card["status"] == "대기"


def test_a_card_without_any_structured_price_item_can_never_be_ready():
    row = make_row(
        levels=[{"level_type": "SUPPORT", "price": 4500}],
        thesis={"execution_levels": {"levels": [{"level_type": "SUPPORT", "price": 4500}], "min_relative_volume": 1.2, "vwap_required": True}},
        relative_volume=1.5,
        vwap_distance_pct=0.4,
        market_data_asof="2026-10-02T02:30:00Z",
    )
    row["thesis"]["profit_taking_plan"] = {"enabled": True, "stage_1_price": 5600}
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert [item["met"] for item in card["entry_checklist"]] == [True, True, True]
    assert card["status"] == "대기" and card["today_action"] == ACTION_NONE
    assert any("구조화된 진입 조건" in reason for reason in card["reasons"])


@pytest.mark.parametrize("support", [4700, 4800, 4999])
def test_a_support_level_inside_the_entry_zone_is_not_a_stop(support):
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": support}])
    sizing = card_of(row, make_plan(budget=CAPITAL, price_low=4700.0))["sizing"]
    assert sizing["quantity"] is None and sizing["computed"] is False
    assert sizing["quantity_label"] == "손절 기준 미확인(진입구간 안)"


def test_a_support_strictly_below_the_zone_bottom_is_a_stop_and_a_lower_one_is_kept():
    plan = make_plan(budget=CAPITAL, price_low=4700.0)
    below = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 4699}])
    assert card_of(below, plan)["sizing"]["stop"] == 4699.0
    mixed = make_row(levels=[
        {"level_type": "PULLBACK", "low": 4700, "high": 5000},
        {"level_type": "SUPPORT", "price": 4800},
        {"level_type": "INVALIDATION", "price": 4500},
    ])
    sizing = card_of(mixed, plan)["sizing"]
    assert sizing["stop"] == 4500.0 and sizing["quantity"] == 183


def test_an_atr_stop_inside_the_entry_zone_is_not_a_stop_either():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}])
    sizing = card_of(row, make_plan(budget=CAPITAL, price_low=4700.0), atr_loader=lambda *args: 50.0)["sizing"]  # 5000 - 100
    assert sizing["quantity"] is None and sizing["quantity_label"] == "손절 기준 미확인(진입구간 안)"


def sector_peers(*sectors):
    return [make_row(f"P{i}", held=True, sector=sector) for i, sector in enumerate(sectors)]


def test_held_rows_without_a_sector_can_hide_a_full_sector():
    rows = [ready_row(), *sector_peers("반도체", "반도체", "")]
    card = cards_for(rows, make_plan(budget=CAPITAL), **READY_EXTRAS)["cards"]["AAA"]
    badge = next(b for b in card["badges"] if b["code"] == "SECTOR_COUNT_UNKNOWN")
    assert badge["severity"] == "info" and "SAME_SECTOR_3PLUS" not in codes(card)
    fine = cards_for([ready_row(), *sector_peers("반도체", "")], make_plan(budget=CAPITAL), **READY_EXTRAS)["cards"]["AAA"]
    assert "SECTOR_COUNT_UNKNOWN" not in codes(fine)


def test_snapshot_positions_without_a_payload_row_can_hide_a_full_sector():
    snapshot = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "positions": [{"canonical_ticker": "ORPHAN", "quantity": 4, "available_qty": 4}]}
    rows = [ready_row(), *sector_peers("반도체", "반도체")]
    card = cards_for(rows, make_plan(budget=CAPITAL), account_snapshot=snapshot, **READY_EXTRAS)["cards"]["AAA"]
    assert "SECTOR_COUNT_UNKNOWN" in codes(card) and "SAME_SECTOR_3PLUS" not in codes(card)
    assert "SECTOR_COUNT_UNKNOWN" not in codes(cards_for(rows, make_plan(budget=CAPITAL), **READY_EXTRAS)["cards"]["AAA"])
    summary = cards_for(rows, make_plan(budget=CAPITAL), account_snapshot=snapshot, **READY_EXTRAS)["summary"]
    assert summary["held_without_sector"] == 0


def test_the_candidate_itself_is_not_counted_as_a_held_peer_of_its_own_sector():
    rows = [ready_row(held=True), *sector_peers("반도체", "반도체")]
    card = cards_for(rows, make_plan(budget=CAPITAL), account_snapshot=held_snapshot("AAA", 10), **READY_EXTRAS)["cards"]["AAA"]
    assert "SAME_SECTOR_3PLUS" not in codes(card)
    three = [ready_row(held=True), *sector_peers("반도체", "반도체", "반도체")]
    assert "SAME_SECTOR_3PLUS" in codes(cards_for(three, make_plan(budget=CAPITAL), account_snapshot=held_snapshot("AAA", 10), **READY_EXTRAS)["cards"]["AAA"])


def test_cash_never_falls_back_to_the_raw_account_snapshot():
    snapshot = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "available_cash_krw": 300_000, "buying_power_krw": 200_000, "positions": []}
    sizing = card_of(make_row(), make_plan(budget=None), account_snapshot=snapshot)["sizing"]
    assert sizing["cash_status"] == "미확인"
    assert sizing["quantity"] == risk_quantity("KR", 5000, 4500, CAPITAL, CAPITAL, FEE_KR, 0.5, 20.0)


def test_a_snapshot_the_plan_rejected_is_not_used_for_cash_or_positions():
    row = {
        "ticker": "AAA", "is_held": False, "sector": "반도체", "last_price": 5000,
        "quality": {"row_valid_until": "2026-10-02T04:00:00Z"},
        "portfolio_action": {"action_now": "WATCH", "delta_krw_now": 0, "action_if_triggered": "ADD_IF_TRIGGERED", "delta_krw_if_triggered": 600_000},
        "thesis": {
            "stance": "BUY", "analysis_asof": "2026-10-02T01:00:00Z",
            "execution_levels": {"levels": [{"level_type": "PULLBACK", "low": 4700, "high": 5000, "confirmation": "close"}, {"level_type": "SUPPORT", "price": 4500}]},
        },
    }
    future = {
        "as_of": (NOW + timedelta(hours=2)).isoformat(), "snapshot_health": "VALID", "pending_orders": [],
        "available_cash_krw": 300_000, "buying_power_krw": 300_000, "constraints": {"min_cash_buffer_krw": 0},
        "positions": [{"canonical_ticker": "AAA", "quantity": 900, "available_qty": 900}],
    }
    payload = {"market": "KR", "rows": [row]}
    plan = build_trade_plan(payload, account_snapshot=future, now=NOW)
    assert plan["capital_context"]["new_buy_budget_krw"] is None
    card = build_order_cards(payload, plan, settings=SETTINGS, account_snapshot=future, now=NOW)["cards"]["AAA"]
    assert card["sizing"]["cash_status"] == "미확인"
    assert card["sizing"]["held_quantity"] is None  # the rejected snapshot's position is not applied
    undated = {key: value for key, value in future.items() if key != "as_of"}
    plan = build_trade_plan(payload, account_snapshot=undated, now=NOW)
    card = build_order_cards(payload, plan, settings=SETTINGS, account_snapshot=undated, now=NOW)["cards"]["AAA"]
    assert card["sizing"]["cash_status"] == "미확인"


@pytest.mark.parametrize("asof", ["2026-10-01T05:00:00Z", "2026-10-02T05:00:00Z", "not-a-time", ""])
def test_quote_time_must_be_a_current_session_time_not_merely_present(asof):
    row = ready_row()
    row["market_data_asof"] = asof
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)  # yesterday, in the future, unparseable, empty
    met = {item["label"]: item["met"] for item in card["entry_checklist"]}
    assert met["상대 거래량 1.2배 이상"] is None and met["VWAP 위 유지"] is None
    assert card["status"] == "대기"


@pytest.mark.parametrize("value", ["degraded", "DEFENSIVE", "mixed", "constructive", "", "  ", 3, None])
def test_unknown_regime_names_are_not_accepted(value):
    card = card_of(ready_row(), make_plan(budget=CAPITAL), payload_extra={"market_regime": value}, earnings_loader=READY_EXTRAS["earnings_loader"])
    assert "REGIME_UNKNOWN" in codes(card) and "REGIME_CORRECTION" not in codes(card)


@pytest.mark.parametrize("value", ["UPTREND", "under pressure", "UNDER_PRESSURE", "under-pressure", "Uptrend"])
def test_known_regime_states_are_accepted(value):
    card = card_of(ready_row(), make_plan(budget=CAPITAL), payload_extra={"market_regime": value}, earnings_loader=READY_EXTRAS["earnings_loader"])
    assert not {"REGIME_UNKNOWN", "REGIME_CORRECTION"} & set(codes(card))


def test_a_stale_earnings_date_is_unknown_not_safe():
    base = dict(payload_extra={"market_regime": "uptrend"})
    for stale in (date(2025, 10, 6), date(2026, 6, 22), "2025-10-06", date(2026, 7, 2)):
        card = card_of(ready_row(), make_plan(budget=CAPITAL), earnings_loader=lambda *args, stale=stale: stale, **base)
        assert "EARNINGS_UNKNOWN" in codes(card) and "EARNINGS_WITHIN_3D" not in codes(card)


def test_every_unavailable_input_shows_its_own_info_badge_on_the_card():
    row = ready_row()
    row["sector"] = ""
    card = card_of(row, make_plan(budget=CAPITAL))
    labels = {badge["code"]: badge["label_ko"] for badge in card["badges"] if badge["severity"] == "info"}
    assert labels["ATR_UNKNOWN"] == "ATR14 미확인"
    assert labels["STOP_OUT_HISTORY_UNKNOWN"] == "최근 손절 이력 미확인"
    assert labels["TRACK_RECORD_UNVERIFIED"] == "이 유형 신호의 과거 성적 검증 전"
    assert labels["EARNINGS_UNKNOWN"] == "실적 발표일 미확인"
    assert labels["REGIME_UNKNOWN"] == "시장 레짐 미확인"
    assert labels["SECTOR_UNKNOWN"] == "섹터 미확인"
    snapshot = {"as_of": (NOW - timedelta(hours=1)).isoformat(), "positions": [], "recent_stop_loss_sells": []}
    known = card_of(ready_row(), make_plan(budget=CAPITAL), account_snapshot=snapshot, atr_loader=lambda *args: 100.0, **READY_EXTRAS)
    assert not {"ATR_UNKNOWN", "STOP_OUT_HISTORY_UNKNOWN", "EARNINGS_UNKNOWN", "REGIME_UNKNOWN", "SECTOR_UNKNOWN"} & set(codes(known))
    assert "TRACK_RECORD_UNVERIFIED" in codes(known)  # there is no verified track record yet


def test_a_stop_inside_the_declared_zone_is_rejected_when_the_plan_row_has_no_zone_bottom():
    row = make_row(levels=[{"level_type": "PULLBACK", "low": 4700, "high": 5000}, {"level_type": "SUPPORT", "price": 4800}])
    sizing = card_of(row, make_plan(budget=CAPITAL, price_low=None))["sizing"]
    assert sizing["quantity"] is None and sizing["quantity_label"] == "손절 기준 미확인(진입구간 안)"


def test_unknown_cash_is_named_in_the_quantity_label():
    card = card_of(ready_row(), make_plan(budget=None), **READY_EXTRAS)
    assert card["status"] == "주문 가능 후보" and card["sizing"]["quantity_label"] == "183주 · 현금 미확인"
    assert card_of(ready_row(), make_plan(budget=CAPITAL), **READY_EXTRAS)["sizing"]["quantity_label"] == "183주"


# ---------------------------------------------------------------------------
# JS robustness and the summary block (real helper functions, not stubs)
# ---------------------------------------------------------------------------


def _real_js_helpers() -> str:
    source = mobile_site._PRIVATE_JS
    simple = "\n".join(re.search(rf"^  const {name} = .*$", source, re.M).group(0) for name in ("esc", "numeric", "fmt"))
    conditions = source[source.index("  function investorText(value)"): source.index("  function humanPlan(value)")]
    plan_money = source[source.index("function planMoney"): source.index("function planPhase")]
    assert "function fullConditions" in conditions
    return simple + "\n" + conditions + "\n" + plan_money


def _run_js(tmp_path, body: str) -> dict:
    program = _real_js_helpers() + "\n" + _js_segment() + "\n" + body
    run = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_order_card_js_skips_null_and_non_object_elements_with_the_real_helpers(tmp_path):
    card = everything_result()["cards"]["AAA"]
    card["badges"] = [None, "text", 7, [], {"code": "GOOD", "label_ko": "정상 배지", "severity": "info"}]
    card["entry_checklist"] = [None, 3, "s", {"label": "정상 항목", "met": True, "evidence": "근거"}]
    card["reasons"] = [None, 5, "이유 하나"]
    body = (
        f"const card = {json.dumps(card, ensure_ascii=False)};"
        "console.log(JSON.stringify({badges: orderCardBadges(card), block: orderCardBlock(card)}));"
    )
    rendered = _run_js(tmp_path, body)
    assert "정상 배지" in rendered["badges"] and rendered["badges"].count("oc-badge ") == 1
    assert "정상 항목" in rendered["block"] and "1/1 충족" in rendered["block"] and "이유 하나" in rendered["block"]
    assert "undefined" not in rendered["badges"] + rendered["block"]
    only_junk = {**card, "badges": [None, 1], "entry_checklist": [None]}
    rendered = _run_js(tmp_path, f"const card = {json.dumps(only_junk, ensure_ascii=False)};console.log(JSON.stringify({{badges: orderCardBadges(card), block: orderCardBlock(card)}}));")
    assert rendered["badges"] == "" and "0/0 충족" in rendered["block"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_order_card_summary_is_rendered_above_the_cards(tmp_path):
    result = cards_for([ready_row()], make_plan(budget=CAPITAL))
    summary = {**result["summary"], "notes": [*result["summary"]["notes"], "<b>메모</b> 하나"]}
    body = (
        f"const summary = {json.dumps(summary, ensure_ascii=False)};"
        "const failed = {settings_status: '카드 계산 실패', error: '<i>boom</i>', notes: []};"
        "const unset = {settings_status: '설정 미확인', notes: []};"
        "console.log(JSON.stringify({ok: orderCardSummary(summary), failed: orderCardSummary(failed), unset: orderCardSummary(unset), none: orderCardSummary(null) + orderCardSummary(7)}));"
    )
    rendered = _run_js(tmp_path, body)
    ok = rendered["ok"]
    for text in ("ATR14 미확인", "최근 손절 이력 미확인", "실적 발표일 미확인", "시장 레짐 미확인", "과거 성적 검증 전", "주문 승인이 아니며"):
        assert text in ok
    assert "<b>" not in ok and "&lt;b&gt;" in ok
    assert "예산" in ok
    assert "카드 계산 실패" in rendered["failed"] and "<i>" not in rendered["failed"]
    assert "설정 미확인" in rendered["unset"] and rendered["none"] == ""
    source = mobile_site._PRIVATE_JS
    assert source.index('<div class="order-summary-container">') < source.index('<div class="cards" id="cards-')
    assert "orderCardSummary(item.order_card_summary, sizingBlocked)" in source


# ---------------------------------------------------------------------------
# review round 3: the page's own execution gate, unverified expiry, past earnings
# ---------------------------------------------------------------------------


def gated(card):
    assert card["status_code"] != "READY" and card["status"] != "주문 가능 후보"
    assert card["today_action"] == ACTION_NONE
    assert card["execution_blocked"] is True
    gate = [item for item in card["entry_checklist"] if item["kind"] == "gate"]
    assert gate and gate[0]["met"] is False
    assert any("현재 주문 없음 · 장중 조건 재확인" in reason for reason in card["reasons"])
    return card


def _mutate(path_to_value):
    def apply(gate):
        for dotted, value in path_to_value.items():
            node = gate
            *parents, leaf = dotted.split(".")
            for key in parents:
                node = node[key]
            if value is _DROP:
                node.pop(leaf, None)
            else:
                node[leaf] = value
        return gate

    return apply


_DROP = object()
_PAST = (NOW - timedelta(hours=3)).isoformat()
GATE_BREAKERS = {
    "attempt_failed": {"latest_attempt.status": "FAILED"},
    "run_id_mismatch": {"latest_completed_analysis.run_id": "other-run"},
    "receipt_run_mismatch": {"freshness_receipt.analysis_run_id": "other-run"},
    "finished_in_future": {"latest_completed_analysis.finished_at": (NOW + timedelta(hours=1)).isoformat()},
    "started_after_finished": {"latest_attempt.started_at": (NOW - timedelta(minutes=10)).isoformat()},
    "source_degraded": {"source_health": "DEGRADED"},
    "universe_incomplete": {"universe_coverage.complete": False},
    "market_data_stale": {"freshness_receipt.market_data_status": "STALE"},
    "market_data_old": {"freshness_receipt.market_data_oldest_at": (NOW - timedelta(minutes=20)).isoformat()},
    "market_data_no_max_age": {"freshness_receipt.execution_max_age_seconds": _DROP},
    "guardrails_expired": {"guardrails.expired_at_build": True},
    "guardrails_valid_until_past": {"guardrails.valid_until": _PAST},
    "guardrails_valid_until_missing": {"guardrails.valid_until": _DROP},
    "account_health": {"freshness_receipt.account_snapshot_health": "STALE"},
    "account_asof_mismatch": {"freshness_receipt.account_as_of": (NOW - timedelta(minutes=61)).isoformat()},
}


@pytest.mark.parametrize("name", sorted(GATE_BREAKERS))
def test_a_card_is_never_ready_when_the_page_execution_gate_blocks(name):
    gate = _mutate(GATE_BREAKERS[name])(valid_gate())
    result = cards_for([ready_row()], make_plan(budget=CAPITAL), payload_extra=gate, earnings_loader=READY_EXTRAS["earnings_loader"])
    gated(result["cards"]["AAA"])
    assert result["summary"]["ready_count"] == 0
    assert result["summary"]["execution_gate"]["blocked"] is True and result["summary"]["execution_gate"]["reasons"]


def test_without_any_gate_evidence_the_card_is_blocked_and_with_it_the_card_is_ready():
    bare = build_order_cards({"market": "KR", "rows": [ready_row()], "market_regime": "uptrend"}, make_plan(budget=CAPITAL), settings=SETTINGS, now=NOW, earnings_loader=READY_EXTRAS["earnings_loader"])
    gated(bare["cards"]["AAA"])
    ok = card_of(ready_row(), make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert ok["status"] == "주문 가능 후보" and ok["execution_blocked"] is False
    assert not [item for item in ok["entry_checklist"] if item["kind"] == "gate"]


def test_an_old_or_mismatched_plan_account_blocks_the_card():
    old = make_plan(budget=CAPITAL)
    old["account_asof"] = (NOW - timedelta(hours=25)).isoformat()
    gate = valid_gate()
    gate["freshness_receipt"]["account_as_of"] = old["account_asof"]
    gated(card_of(ready_row(), old, payload_extra=gate, earnings_loader=READY_EXTRAS["earnings_loader"]))
    mismatch = make_plan(budget=CAPITAL)
    mismatch["account_asof"] = (NOW - timedelta(minutes=30)).isoformat()
    gated(card_of(ready_row(), mismatch, **READY_EXTRAS))
    future = make_plan(budget=CAPITAL)
    future["account_asof"] = (NOW + timedelta(minutes=5)).isoformat()
    gate = valid_gate()
    gate["freshness_receipt"]["account_as_of"] = future["account_asof"]
    gated(card_of(ready_row(), future, payload_extra=gate, earnings_loader=READY_EXTRAS["earnings_loader"]))


ROW_BREAKERS = {
    "expired_at_build": {"expired_at_build": True},
    "row_valid_until_past": {"row_valid_until": _PAST},
    "row_valid_until_missing": {"row_valid_until": None},
    "row_valid_until_garbage": {"row_valid_until": "tomorrow"},
    "state_recheck": {"investor_state": "RECHECK"},
    "state_unavailable": {"investor_state": "UNAVAILABLE"},
    "state_missing": {"investor_state": None},
}


@pytest.mark.parametrize("name", sorted(ROW_BREAKERS))
def test_a_row_the_page_marks_recheck_or_research_is_never_ready(name):
    row = ready_row()
    row["quality"] = {**row["quality"], **ROW_BREAKERS[name]}
    gated(card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS))


def test_a_ready_investor_state_needs_the_complete_immediate_contract():
    contract = ready_contract()
    row = ready_row()
    row["quality"] = {**row["quality"], "investor_state": "READY", "execution_ready": True, "generated_in_current_run": True}
    ok = card_of(row, make_plan(budget=CAPITAL), payload_extra=contract, earnings_loader=READY_EXTRAS["earnings_loader"])
    assert ok["status"] == "주문 가능 후보"
    for key, value in (("execution_ready", False), ("generated_in_current_run", None)):
        broken = ready_row()
        broken["quality"] = {**row["quality"], key: value}
        gated(card_of(broken, make_plan(budget=CAPITAL), payload_extra=contract, earnings_loader=READY_EXTRAS["earnings_loader"]))
    incomplete = _mutate({"universe_coverage.analysis_failed_count": 1})(ready_contract())
    gated(card_of(row, make_plan(budget=CAPITAL), payload_extra=incomplete, earnings_loader=READY_EXTRAS["earnings_loader"]))
    unbound = _mutate({"provenance.manifest_run_id": "other"})(ready_contract())
    gated(card_of(row, make_plan(budget=CAPITAL), payload_extra=unbound, earnings_loader=READY_EXTRAS["earnings_loader"]))


@pytest.mark.parametrize(
    "update",
    [
        {"source_valid_until": None, "missing": ["원래 조건부 신호의 만료 시각 확인"]},
        {"source_valid_until": None},
        {"source_valid_until": "garbage"},
        {"source_expired": None},
        {"source_expired": "false"},
        {"missing": ["원문 공시·발행사 발표와 게시 또는 접수 시각 확인"]},
    ],
)
def test_unverified_or_malformed_signal_expiry_never_allows_ready(update):
    row = ready_row()
    row["research_plan"].update(update)
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    prices = [item for item in card["entry_checklist"] if item["kind"] == "price"]
    assert prices and all(item["met"] is None for item in prices)
    assert card["status"] == "대기" and card["today_action"] == ACTION_NONE


def test_a_source_valid_until_in_the_past_counts_as_expired_even_if_the_flag_says_otherwise():
    row = ready_row()
    row["research_plan"]["source_valid_until"] = _PAST
    card = card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)
    assert checklist_item(card, "시그널 만료")["met"] is False
    assert all(item["met"] is False for item in card["entry_checklist"] if item["kind"] == "price")
    assert card["status"] == "대기"


def test_a_missing_expiry_key_is_unverified_too():
    for key in ("source_expired", "source_valid_until", "missing"):
        row = ready_row()
        row["research_plan"].pop(key)
        assert card_of(row, make_plan(budget=CAPITAL), **READY_EXTRAS)["status"] == "대기"


@pytest.mark.parametrize("past", [date(2026, 10, 1), date(2026, 9, 30), date(2026, 7, 2), date(2026, 6, 22), date(2025, 10, 6), "2026-08-01"])
def test_a_past_earnings_date_proves_nothing_about_the_next_report(past):
    result = cards_for([ready_row()], make_plan(budget=CAPITAL), payload_extra={"market_regime": "uptrend"}, earnings_loader=lambda *args: past)
    card = result["cards"]["AAA"]
    badge = next(b for b in card["badges"] if b["code"] == "EARNINGS_UNKNOWN")
    assert badge["severity"] == "info" and "EARNINGS_WITHIN_3D" not in codes(card)
    assert "EARNINGS_DATE" in result["summary"]["unavailable_checks"]
    assert card["status"] == "주문 가능 후보"  # unknown stays an info badge


def test_only_a_future_date_outside_the_blackout_window_clears_the_earnings_check():
    result = cards_for([ready_row()], make_plan(budget=CAPITAL), **READY_EXTRAS)  # 2026-11-30
    assert "EARNINGS_UNKNOWN" not in codes(result["cards"]["AAA"])
    assert "EARNINGS_DATE" not in result["summary"]["unavailable_checks"]
    soon = cards_for([ready_row()], make_plan(budget=CAPITAL), payload_extra={"market_regime": "uptrend"}, earnings_loader=lambda *args: date(2026, 10, 6))
    assert "EARNINGS_WITHIN_3D" in codes(soon["cards"]["AAA"])


# ---------------------------------------------------------------------------
# JS: the page's own gate wins over the card
# ---------------------------------------------------------------------------


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_order_card_js_renders_a_blocked_state_when_the_page_gate_blocks(tmp_path):
    result = cards_for([ready_row()], make_plan(budget=CAPITAL), **READY_EXTRAS)
    card = result["cards"]["AAA"]
    assert card["status"] == "주문 가능 후보" and card["sizing"]["quantity_label"] == "183주"
    body = (
        f"const card = {json.dumps(card, ensure_ascii=False)}; const summary = {json.dumps(result['summary'], ensure_ascii=False)};"
        "console.log(JSON.stringify({open: orderCardBlock(card, false), blocked: orderCardBlock(card, true),"
        " summaryOpen: orderCardSummary(summary, false), summaryBlocked: orderCardSummary(summary, true)}));"
    )
    rendered = _run_js(tmp_path, body)
    assert "주문 가능 후보" in rendered["open"] and "183주" in rendered["open"] and "지정가 주문 예시" in rendered["open"]
    blocked = rendered["blocked"]
    assert "현재 주문 없음 · 장중 조건 재확인" in blocked
    for text in ("주문 가능 후보", "183주", "지정가 주문 예시", "권장 수량</dt><dd>183"):
        assert text not in blocked
    assert "참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다" in blocked
    assert "현재 주문 없음 · 장중 조건 재확인" in rendered["summaryBlocked"]
    assert "주문 가능 후보" not in rendered["summaryBlocked"] and "신규 매수 예산" not in rendered["summaryBlocked"]
    assert "주문 가능 후보" in rendered["summaryOpen"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_a_card_blocked_at_build_time_renders_blocked_even_without_a_view_time_gate(tmp_path):
    gate = _mutate(GATE_BREAKERS["attempt_failed"])(valid_gate())
    card = cards_for([ready_row()], make_plan(budget=CAPITAL), payload_extra=gate, earnings_loader=READY_EXTRAS["earnings_loader"])["cards"]["AAA"]
    rendered = _run_js(tmp_path, f"const card = {json.dumps(card, ensure_ascii=False)}; console.log(JSON.stringify({{block: orderCardBlock(card, false)}}));")
    assert "현재 주문 없음 · 장중 조건 재확인" in rendered["block"] and "지정가 주문 예시" not in rendered["block"]


def test_page_wires_the_gate_into_the_card_the_today_line_and_the_summary():
    source = mobile_site._PRIVATE_JS
    assert "${orderCardBlock(orderCard, sizingBlocked)}" in source
    assert "orderCardSummary(item.order_card_summary, sizingBlocked)" in source
    today = source[source.index("const todayCard = summaryRow?.order_card;"):]
    line = today[today.index("oc-today-line") - 120: today.index("oc-today-line") + 260]
    assert "rowBlocked" in line and "현재 주문 없음 · 장중 조건 재확인" in line
