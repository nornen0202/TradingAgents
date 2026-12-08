from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from tradingagents.execution import prism_autotrader
from tradingagents.execution.autotrader_replay import Bar, VolumeBar
from tradingagents.execution.lane_options import (
    default_earnings_loader,
    default_instrument_loader,
    earnings_blocked,
    instrument_detail,
    liquidity_detail,
    risk_quantity,
    wilder_atr,
)
from tradingagents.execution.live_guardrails import (
    AccountState,
    EquityCurve,
    EquityPoint,
    LiveRiskLimits,
    TradeProposal,
    evaluate_new_entry,
)
from tradingagents.schemas.execution import EventGuard


@pytest.mark.parametrize("market,currency,open_hour", [("US", "USD", 14), ("KR", "KRW", 0)])
@pytest.mark.parametrize("entry,stop,nav,cash", [
    (100.0, 93.0, 10_000, 10_000),
    (100.0, 98.0, 10_000, 500),
    (30.25, 30.247, 10_000, 8_000),
    (0.73, 0.66, 100, 25),
    (5431.6, 5210.9, 20_000_000, 20_000_000),
])
@pytest.mark.parametrize("risk", [0.033, 0.5, 3])
@pytest.mark.parametrize("weight", [2.75, 20, 100])
def test_whole_share_sizing_matches_live_limits(market, currency, open_hour, entry, stop, nav, cash, risk, weight):
    opened = datetime(2026, 12, 3, open_hour, 30, tzinfo=timezone.utc)
    now = opened + timedelta(hours=1)
    curve = EquityCurve(market, currency, opened, (
        EquityPoint(opened - timedelta(days=1), nav),
        EquityPoint(opened, nav),
        EquityPoint(now, nav),
    ))
    account = AccountState(
        market, currency, "EXAMPLE", now, 0,
        allocated_capital=nav, gross_exposure=nav - cash, symbol_exposure=0,
        daily_new_buys=0, equity_curve=curve,
    )
    limits = LiveRiskLimits(
        satellite_cap_krw=nav, satellite_cap_usd=nav, allowed_markets=(market,),
        max_trade_risk_pct=str(risk), max_symbol_weight_pct=str(weight),
        max_daily_loss_pct=2, max_drawdown_pct="-10", max_daily_new_buys=3,
    )
    proposal = TradeProposal(market, currency, "EXAMPLE", "BUY", nav * 2, str(entry), str(stop), 1)
    live = evaluate_new_entry(limits, account, proposal, as_of=now)
    assert risk_quantity(market, entry, stop, nav, cash, 0, risk, weight) == (live.suggested_quantity or 0)


def test_risk_quantity_accounts_for_fee_cash_bound_and_optional_weight():
    assert risk_quantity("US", 100.0, 98.0, 10_000.0, 300.15, 5.0, 0.5, 0.0) == 3
    assert risk_quantity("US", 100.0, 98.0, 10_000.0, 300.14, 5.0, 0.5, 0.0) == 2
    assert risk_quantity("US", 100.0, 98.0, 10_000.0, 1_000.0, 5.0, 0.5, 1.0) == 1
    assert risk_quantity("US", 100.0, 98.0, 10_000.0, 10_000.0, 0.0, 0.5, 0.0) == 20
    assert risk_quantity("KR", 100.0, 98.0, 10_000.0, 10_000.0, 0.0, 0.5, 0.0) == 16


@pytest.mark.parametrize("entry,stop,nav,cash,fee,risk,weight", [
    (float("nan"), 90, 1000, 1000, 0, 1, 0),
    (100, 100, 1000, 1000, 0, 1, 0),
    (100, 0, 1000, 1000, 0, 1, 0),
    (100, 90, -1000, 1000, 0, 1, 0),
    (100, 90, 1000, 0, 0, 1, 0),
    (100, 90, 1000, 1000, -1, 1, 0),
    (100, 90, 1000, 1000, 0, 0, 0),
    (100, 90, 1000, 1000, 0, 1, 101),
])
def test_invalid_risk_inputs_return_zero(entry, stop, nav, cash, fee, risk, weight):
    assert risk_quantity("US", entry, stop, nav, cash, fee, risk, weight) == 0


def test_atr_uses_wilder_smoothing_with_gaps_and_ignores_future_data():
    first = date(2026, 9, 1)
    previous = first + timedelta(days=15)
    bars = {first + timedelta(days=i): Bar(100, 101, 99, 100) for i in reversed(range(15))}
    bars[previous] = Bar(112, 113, 111, 112)
    bars[previous + timedelta(days=1)] = Bar(10, 1000, 1, 10)
    bars["invalid"] = Bar(10, 1000, 1, 10)
    assert wilder_atr(bars, previous - timedelta(days=1)) == 2
    assert wilder_atr(bars, previous) == pytest.approx((2 * 13 + 13) / 14)


def test_atr_requires_15_observations_and_a_valid_latest_prior_session():
    first = date(2026, 9, 1)
    bars = {first + timedelta(days=i): Bar(100, 101, 99, 100) for i in range(15)}
    assert wilder_atr(bars, first + timedelta(days=13)) is None
    assert wilder_atr(bars, first + timedelta(days=15)) is None
    previous = first + timedelta(days=14)
    bars[previous] = Bar(100, 101, 99, float("inf"))
    assert wilder_atr(bars, previous) is None


def test_liquidity_averages_close_times_volume_on_exactly_20_completed_bars():
    first = date(2026, 9, 1)
    bars = {first: Bar(1, 1, 1, 1)}
    for i in range(1, 21):
        close, volume = (1, 100) if i % 2 else (100, 1)
        bars[first + timedelta(days=i)] = VolumeBar(close, close, close, close, volume)
    assert liquidity_detail(bars, 100) is None
    assert liquidity_detail(bars, 100.01) == "LIQUIDITY_BELOW_MIN"


@pytest.mark.parametrize("latest", [
    Bar(1, 1, 1, 1),
    VolumeBar(1, 1, 1, 1, -1),
    VolumeBar(1, 1, 1, 1, float("nan")),
    VolumeBar(0, 0, 0, 0, 100),
    VolumeBar(1, 1, 1, float("inf"), 100),
])
def test_liquidity_requires_20_verifiable_observations(latest):
    first = date(2026, 9, 1)
    bars = {first + timedelta(days=i): VolumeBar(1, 1, 1, 1, 100) for i in range(19)}
    assert liquidity_detail(bars, 100) == "LIQUIDITY_UNKNOWN"
    bars[first + timedelta(days=19)] = latest
    assert liquidity_detail(bars, 100) == "LIQUIDITY_UNKNOWN"
    assert liquidity_detail(bars, 0) is None


@pytest.mark.parametrize("market,ticker,kind,detail", [
    ("US", "SPY", "ETF", None),
    ("US", "AMEX:xlre", "etf", None),
    ("KR", "102110", "ETF", None),
    ("KR", "069500.KS", "ETF", None),
    ("US", "SGOV", "ETF", "ETF_NOT_ALLOWLISTED"),
    ("US", "SPY", None, "UNCLASSIFIED"),
    ("US", "SPY", "ETN", "ETN"),
    ("US", "SPY", "LEVERAGED", "LEVERAGED"),
    ("US", "AMZN", "STOCK", None),
    ("KR", "000660", "UNKNOWN", "UNCLASSIFIED"),
])
def test_instrument_exclusion_details(market, ticker, kind, detail):
    assert instrument_detail(market, ticker, kind) == detail


@pytest.mark.parametrize("row,kind", [
    ({"rprs_mrkt_kor_name": "ETF"}, "ETF"),
    ({"rprs_mrkt_kor_name": "KOSPI", "bstp_kor_isnm": "ETF 국내주식"}, "ETF"),
    ({"rprs_mrkt_kor_name": "ETN", "bstp_kor_isnm": "ETF 상품"}, "ETN"),
    ({"rprs_mrkt_kor_name": "ETF", "bstp_kor_isnm": "채권 ETN"}, "ETN"),
    ({"rprs_mrkt_kor_name": "KOSPI", "bstp_kor_isnm": "반도체"}, "STOCK"),
    ({"rprs_mrkt_kor_name": "KOSPI", "bstp_kor_isnm": " "}, None),
    ({}, None),
])
def test_kr_kis_classifier(monkeypatch, row, kind):
    def domestic_price(code):
        assert code == "069500"
        return {"rt_cd": "0", "output": row}

    monkeypatch.setattr(prism_autotrader, "_shared_kis_quote_client", lambda: SimpleNamespace(domestic_price=domestic_price))
    assert default_instrument_loader("KR", "KRX:069500") == kind


@pytest.mark.parametrize("row,kind", [
    ({"sgle_item_lvrg_etp_yn": "Y", "prdt_eng_name": "LONG ETF"}, "LEVERAGED"),
    ({"ovrs_stck_etf_risk_drtp_cd": "001", "prdt_eng_name": "SAMPLE ETN"}, "ETN"),
    ({"ovrs_stck_etf_risk_drtp_cd": "001", "sgle_item_lvrg_etp_yn": "N", "prdt_eng_name": "SPDR S&P 500"}, "ETF"),
    ({"prdt_eng_name": "SAMPLE ETF"}, "ETF"),
    ({"prdt_name": "애플", "prdt_eng_name": "APPLE INC", "sgle_item_lvrg_etp_yn": "N"}, "STOCK"),
    ({}, None),
])
def test_us_kis_classifier_tries_exchanges_and_requires_evidence(monkeypatch, row, kind):
    exchanges = []

    def overseas_product_info_raw(symbol, *, exchange):
        assert symbol == "BRK/B"
        exchanges.append(exchange)
        if exchange == "NAS":
            raise RuntimeError("unavailable")
        if exchange == "NYS":
            return {"rt_cd": "1", "output": {"prdt_eng_name": "SAMPLE ETF"}}
        return {"rt_cd": "0", "output": row}

    client = SimpleNamespace(overseas_product_info_raw=overseas_product_info_raw)
    monkeypatch.setattr(prism_autotrader, "_shared_kis_quote_client", lambda: client)
    assert default_instrument_loader("US", "NYSE:BRK-B") == kind
    assert exchanges == ["NAS", "NYS", "AMS"]


def test_unavailable_kis_client_returns_unknown(monkeypatch):
    def unavailable():
        raise RuntimeError("missing configuration")

    monkeypatch.setattr(prism_autotrader, "_shared_kis_quote_client", unavailable)
    assert default_instrument_loader("KR", "069500") is None
    assert default_instrument_loader("US", "SPY") is None


@pytest.mark.parametrize("candidate,expected", [
    ({"earnings_date": "2026-12-04", "event_guard": {"earnings_date": "2026-12-09"}}, date(2026, 12, 4)),
    ({"earnings_date": "invalid", "event_guard": {"earnings_date": "2026-12-09"}}, date(2026, 12, 9)),
    ({"event_guard": EventGuard(earnings_date="2026-12-03")}, date(2026, 12, 3)),
    ({"earnings_date": date(2026, 12, 3)}, date(2026, 12, 3)),
    ({"earnings_date": "20261204", "event_guard": {"earnings_date": "2026-02-30"}}, None),
    ({}, None),
])
def test_default_earnings_loader_reads_candidate_evidence(candidate, expected):
    assert default_earnings_loader("US", "MSFT", candidate) == expected


@pytest.mark.parametrize("day,blocked", [
    (23, False), (24, True), (25, True), (26, False), (27, True), (28, False), (30, True),
])
def test_earnings_window_uses_sessions_around_us_thanksgiving(day, blocked):
    assert earnings_blocked("US", date(2026, 11, day), date(2026, 11, 27), 2, 1) is blocked
    assert not earnings_blocked("US", date(2026, 12, 1), "2026-11-27", 2, 1)


def test_earnings_window_uses_supplemental_kr_holiday_and_non_session_event_date():
    event = date(2026, 7, 18)
    assert not earnings_blocked("KR", date(2026, 7, 14), event, 2, 1)
    assert earnings_blocked("KR", date(2026, 7, 15), event, 2, 1)
    assert earnings_blocked("KR", date(2026, 7, 16), event, 2, 1)
    assert not earnings_blocked("KR", date(2026, 7, 17), event, 2, 1)
    assert earnings_blocked("KR", date(2026, 7, 20), event, 2, 1)
    assert not earnings_blocked("KR", date(2026, 7, 21), event, 2, 1)
    assert not earnings_blocked("KR", date(2026, 7, 20), "invalid", 2, 1)
