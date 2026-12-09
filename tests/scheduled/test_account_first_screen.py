"""Offline tests for the account first screen (M1): "이번 주 할 일"."""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest

from tradingagents.scheduled import mobile_site
from tradingagents.scheduled.account_first_screen import (
    AccountRulesError,
    build_account_first_screens,
    classify_instrument,
    load_account_rules,
    load_account_rules_or_none,
    market_regime,
    validate_account_rules,
)
from tradingagents.scheduled.mobile_site import build_mobile_site

NOW = datetime(2026, 12, 9, 3, tzinfo=timezone.utc)
RULES = load_account_rules()
CAPITAL = 20_000_000


def row(ticker, *, price=10_000, sector="반도체", name=None, asof=None, **extra):
    return {
        "ticker": ticker,
        "display_name": name or ticker,
        "sector": sector,
        "last_price": price,
        "market_data_asof": (asof or NOW - timedelta(minutes=5)).isoformat(),
        **extra,
    }


def snapshot(*positions, asof=None):
    return {
        "as_of": (asof or NOW - timedelta(hours=1)).isoformat(),
        "positions": [{"canonical_ticker": t, "quantity": q, "available_qty": q} for t, q in positions],
    }


def kr_input(rows, positions, *, regime=None, funded=None, plan=None, snap=None):
    payload = {"market": "KR", "rows": rows}
    if regime is not None:
        payload["market_regime"] = regime
    return {
        "payload": payload,
        "account_snapshot": snap if snap is not None else snapshot(*positions),
        "trade_plan": plan or {},
        "funded_rebalance": funded or {},
    }


def screen(inputs, *, rules=RULES, capital=CAPITAL, market="KR"):
    return build_account_first_screens(inputs, rules=rules, satellite_capital_krw=capital, now=NOW)[market]


def cell(block, code):
    return next(item for item in block["cells"] if item["code"] == code)


def etf_row(ticker="069500", price=10_000):
    return row(ticker, price=price, sector="ETF 국내주식", name="KODEX 200")


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------


def test_shipped_rules_are_the_owner_confirmed_values():
    assert RULES == {"core_target_pct": 85, "satellite_target_pct": 15, "rebalance_drift_pct": 5, "status": "provisional"}


@pytest.mark.parametrize(
    "mutate",
    [
        lambda raw: raw.pop("core_target_pct"),
        lambda raw: raw.update(extra=1),
        lambda raw: raw.update(core_target_pct=True),
        lambda raw: raw.update(core_target_pct="85"),
        lambda raw: raw.update(core_target_pct=float("nan")),
        lambda raw: raw.update(core_target_pct=0, satellite_target_pct=100),
        lambda raw: raw.update(satellite_target_pct=20),
        lambda raw: raw.update(rebalance_drift_pct=0),
        lambda raw: raw.update(rebalance_drift_pct=60),
        lambda raw: raw.update(status=" "),
    ],
)
def test_rules_validation_is_strict(mutate):
    raw = dict(RULES)
    mutate(raw)
    with pytest.raises(AccountRulesError):
        validate_account_rules(raw)


def test_rules_loader_rejects_missing_and_corrupt_files(tmp_path):
    with pytest.raises(AccountRulesError):
        load_account_rules(tmp_path / "missing.json")
    assert load_account_rules_or_none(tmp_path / "missing.json") is None
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert load_account_rules_or_none(bad) is None
    with pytest.raises(AccountRulesError):
        validate_account_rules([1, 2])


def test_missing_rules_show_unconfirmed_and_no_numbers():
    inputs = {"KR": kr_input([etf_row(), row("AAA")], [("069500", 70), ("AAA", 30)])}
    block = screen(inputs, rules=None)
    assert block["settings_status"] == "설정 미확인" and block["rules"] is None
    rebalance = cell(block, "REBALANCE")
    assert rebalance["status"] == "UNKNOWN" and rebalance["metrics"] == {}
    # the satellite limit does not depend on the ratio rules
    assert cell(block, "SATELLITE_LIMIT")["metrics"]["remaining_pct"] is not None


def test_missing_satellite_capital_shows_unconfirmed():
    block = screen({"KR": kr_input([row("AAA")], [("AAA", 10)])}, capital=None)
    limit = cell(block, "SATELLITE_LIMIT")
    assert limit["status"] == "UNKNOWN" and "remaining_pct" not in limit["metrics"]
    assert block["settings_status"] == "설정 미확인"


# ---------------------------------------------------------------------------
# classification
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("candidate", "market", "expected"),
    [
        ({"sector": "ETF 국내주식"}, "KR", "CORE"),
        ({"sector": "반도체", "display_name": "TIGER 미국S&P500"}, "KR", "CORE"),
        ({"sector": "Technology", "display_name": "TIGER Inc"}, "US", "SATELLITE"),  # brand prefixes are KR-only
        ({"sector": "", "display_name": "KODEX 200"}, None, None),
        ({"sector": "반도체", "display_name": "SPDR S&P 500 ETF Trust"}, "US", "CORE"),
        ({"sector": "반도체", "display_name": "삼성전자"}, "KR", "SATELLITE"),
        ({"instrument_type": "etf", "sector": "반도체"}, "KR", "CORE"),
        ({"instrument_type": "Common Stock"}, "US", "SATELLITE"),
        ({"sector": "", "display_name": "이름만"}, "KR", None),
        ({}, "KR", None),
        (None, "KR", None),
        # placeholder sectors are not single-stock evidence
        *[({"sector": placeholder, "display_name": "이름"}, "KR", None) for placeholder in ("UNKNOWN", "unknown", "확인되지 않음", "미확인", "N/A", "n/a", "-", "  ", "None")],
        # ETN, leveraged, inverse and futures products are never core and never guessed
        ({"sector": "ETF 국내주식", "display_name": "KODEX 레버리지"}, "KR", None),
        ({"sector": "ETF", "display_name": "KODEX 200선물인버스2X"}, "KR", None),
        ({"sector": "ETF", "display_name": "ProShares Ultra S&P500 2X ETF"}, "US", None),
        ({"instrument_type": "ETN", "display_name": "삼성 KOSPI200 ETN"}, "KR", None),
        ({"sector": "ETF", "display_name": "KODEX 골드선물(H)"}, "KR", None),
        ({"sector": "반도체", "display_name": "SOXL 3X Leveraged"}, "US", None),
    ],
)
def test_classification_never_guesses(candidate, market, expected):
    assert classify_instrument(candidate, market) == expected


def test_complex_products_make_the_book_unknown_with_their_own_reason():
    leveraged = row("LEV", sector="ETF 국내주식", name="KODEX 레버리지")
    block = screen({"KR": kr_input([row("AAA", price=50_000), leveraged], [("AAA", 100), ("LEV", 5)])})
    limit = cell(block, "SATELLITE_LIMIT")
    assert limit["status"] == "UNKNOWN" and any("레버리지" in line for line in limit["details_ko"])
    assert cell(block, "REBALANCE")["status"] == "UNKNOWN"
    placeholder = screen({"KR": kr_input([row("AAA", sector="미확인")], [("AAA", 10)])})
    assert cell(placeholder, "SATELLITE_LIMIT")["status"] == "UNKNOWN"


def test_pending_buy_orders_are_shown_separately_or_marked_unreflected():
    base = kr_input([row("AAA", price=50_000), row("BBB", price=100_000), etf_row()], [("AAA", 100)])
    base["account_snapshot"]["pending_orders"] = [
        {"canonical_ticker": "BBB", "side": "buy", "remaining_qty": 10},      # 1,000,000 satellite
        {"canonical_ticker": "069500", "side": "buy", "remaining_qty": 5},    # core: no satellite use
        {"canonical_ticker": "AAA", "side": "sell", "remaining_qty": 50},     # sells are ignored
    ]
    limit = cell(screen({"KR": base}), "SATELLITE_LIMIT")
    assert limit["metrics"]["used_pct_of_limit"] == 25.0 and limit["metrics"]["remaining_pct"] == 75.0
    assert limit["metrics"]["pending_pct_of_limit"] == 5.0 and limit["metrics"]["remaining_after_pending_pct"] == 70.0
    assert "미체결 매수 반영 시 잔여 70.0%" in limit["summary_ko"]
    unvalued = kr_input([row("AAA", price=50_000)], [("AAA", 100)])
    unvalued["account_snapshot"]["pending_orders"] = [{"canonical_ticker": "ZZZ", "side": "buy", "remaining_qty": 3}]
    limit = cell(screen({"KR": unvalued}), "SATELLITE_LIMIT")
    assert limit["status"] == "UNDER" and "미체결 주문 미반영(1건 평가 불가)" in limit["summary_ko"]
    assert "remaining_after_pending_pct" not in limit["metrics"] and limit["metrics"]["pending_unpriced_count"] == 1
    none_pending = kr_input([row("AAA", price=50_000)], [("AAA", 100)])
    none_pending["account_snapshot"]["pending_orders"] = []
    assert "미체결" not in cell(screen({"KR": none_pending}), "SATELLITE_LIMIT")["summary_ko"]


# ---------------------------------------------------------------------------
# rebalance cell
# ---------------------------------------------------------------------------


def test_rebalance_needed_when_core_is_below_the_band():
    inputs = {"KR": kr_input([etf_row(), row("AAA")], [("069500", 70), ("AAA", 30)])}  # 70 / 30
    rebalance = cell(screen(inputs), "REBALANCE")
    assert rebalance["status"] == "NEEDED" and rebalance["status_ko"] == "필요"
    assert rebalance["metrics"]["core_pct"] == 70.0 and rebalance["metrics"]["drift_pct_points"] == -15.0
    assert any("위성 비중 초과" in line for line in rebalance["details_ko"])


def test_rebalance_needed_when_core_is_above_the_band():
    inputs = {"KR": kr_input([etf_row(), row("AAA")], [("069500", 95), ("AAA", 5)])}
    rebalance = cell(screen(inputs), "REBALANCE")
    assert rebalance["status"] == "NEEDED" and any("위성 비중 부족" in line for line in rebalance["details_ko"])


@pytest.mark.parametrize(("core", "satellite", "expected"), [(85, 15, "NOT_NEEDED"), (80, 20, "NOT_NEEDED"), (90, 10, "NOT_NEEDED"), (79, 21, "NEEDED")])
def test_rebalance_band_boundary_is_inclusive_of_the_drift(core, satellite, expected):
    inputs = {"KR": kr_input([etf_row(), row("AAA")], [("069500", core), ("AAA", satellite)])}
    assert cell(screen(inputs), "REBALANCE")["status"] == expected


def test_rebalance_reports_the_existing_funded_rebalance_and_cash_policy():
    funded = {"status": "CONDITIONAL_FUNDED", "sell_legs": [{}], "buy_legs": [{}, {}]}
    plan = {"capital_context": {"cash_buffer_shortfall_krw": 1_500_000}}
    inputs = {"KR": kr_input([etf_row(), row("AAA")], [("069500", 85), ("AAA", 15)], funded=funded, plan=plan)}
    rebalance = cell(screen(inputs), "REBALANCE")
    text = " ".join(rebalance["details_ko"])
    assert "교체 검토안 3건" in text and "부족" in text and "1,500,000" not in text
    assert rebalance["metrics"]["reserve_status"] == "SHORTFALL"
    unavailable = {"KR": kr_input([etf_row(), row("AAA")], [("069500", 85), ("AAA", 15)], funded={"status": "UNAVAILABLE", "reason": "계좌 확인 불가"})}
    assert "계좌 확인 불가" in " ".join(cell(screen(unavailable), "REBALANCE")["details_ko"])
    assert "미확인" in " ".join(cell(screen(unavailable), "REBALANCE")["details_ko"])  # cash policy unknown


def test_rebalance_is_unknown_without_any_snapshot_or_holdings():
    no_snapshot = {"KR": {"payload": {"rows": [row("AAA")]}, "account_snapshot": None}}
    assert cell(screen(no_snapshot), "REBALANCE")["status"] == "UNKNOWN"
    empty = {"KR": kr_input([row("AAA")], [])}
    assert cell(screen(empty), "REBALANCE")["status"] == "UNKNOWN"
    future = {"KR": kr_input([row("AAA")], [("AAA", 1)], snap=snapshot(("AAA", 1), asof=NOW + timedelta(hours=1)))}
    assert cell(screen(future), "REBALANCE")["status"] == "UNKNOWN"
    undated = {"KR": kr_input([row("AAA")], [("AAA", 1)], snap={"as_of": "later", "positions": [{"canonical_ticker": "AAA", "quantity": 1}]})}
    assert cell(screen(undated), "SATELLITE_LIMIT")["status"] == "UNKNOWN"


# ---------------------------------------------------------------------------
# satellite limit cell
# ---------------------------------------------------------------------------


def test_satellite_limit_under_exact_and_over():
    under = cell(screen({"KR": kr_input([row("AAA", price=50_000)], [("AAA", 100)])}), "SATELLITE_LIMIT")  # 5,000,000 used
    assert under["status"] == "UNDER" and under["metrics"]["used_pct_of_limit"] == 25.0 and under["metrics"]["remaining_pct"] == 75.0 and under["metrics"]["over_limit"] is False
    exact = cell(screen({"KR": kr_input([row("AAA", price=100_000)], [("AAA", 200)])}), "SATELLITE_LIMIT")  # 20,000,000
    assert exact["status"] == "EXHAUSTED" and exact["metrics"]["used_pct_of_limit"] == 100.0 and exact["metrics"]["remaining_pct"] == 0 and exact["metrics"]["over_limit"] is False
    over = cell(screen({"KR": kr_input([row("AAA", price=100_000)], [("AAA", 250)])}), "SATELLITE_LIMIT")  # 25,000,000
    assert over["status"] == "OVER" and over["metrics"]["remaining_pct"] == 0 and over["metrics"]["over_limit"] is True and over["metrics"]["over_pct_of_limit"] == 25.0
    assert "초과" in over["summary_ko"]


def test_core_etf_holdings_do_not_use_satellite_capital():
    inputs = {"KR": kr_input([etf_row(price=1_000_000), row("AAA", price=10_000)], [("069500", 100), ("AAA", 10)])}
    limit = cell(screen(inputs), "SATELLITE_LIMIT")
    assert limit["metrics"]["used_pct_of_limit"] == 0.5 and limit["status"] == "UNDER"


def test_unclassifiable_or_unpriced_holdings_make_the_limit_unknown_not_a_guess():
    for bad_row in (
        row("BBB", sector="", name="BBB"),            # cannot tell ETF from stock
        row("BBB", price=None),                       # no price
        row("BBB", asof=NOW + timedelta(minutes=1)),  # future quote time
    ):
        inputs = {"KR": kr_input([row("AAA", price=50_000), bad_row], [("AAA", 100), ("BBB", 5)])}
        block = screen(inputs)
        limit = cell(block, "SATELLITE_LIMIT")
        assert limit["status"] == "UNKNOWN" and "remaining_pct" not in limit["metrics"]
        assert limit["metrics"]["known_used_pct_of_limit"] == 25.0
        assert cell(block, "REBALANCE")["status"] == "UNKNOWN"
    missing_row = {"KR": kr_input([row("AAA")], [("AAA", 1), ("ZZZ", 1)])}
    assert cell(screen(missing_row), "SATELLITE_LIMIT")["status"] == "UNKNOWN"


def test_us_holdings_need_a_fresh_fx_rate_and_are_pooled_with_kr():
    us_plan = {"fx_krw_per_usd": 1400, "fx_asof": (NOW - timedelta(hours=2)).isoformat()}
    inputs = {
        "KR": kr_input([row("AAA", price=50_000)], [("AAA", 100)]),
        "US": {"payload": {"market": "US", "rows": [row("MSFT", price=100, sector="Technology")]}, "account_snapshot": snapshot(("MSFT", 10)), "trade_plan": us_plan},
    }
    blocks = build_account_first_screens(inputs, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW)
    for market in ("KR", "US"):
        limit = cell(blocks[market], "SATELLITE_LIMIT")
        assert limit["metrics"]["used_pct_of_limit"] == 32.0
        assert any("합산" in note for note in blocks[market]["notes_ko"])
    stale = {**inputs, "US": {**inputs["US"], "trade_plan": {**us_plan, "fx_asof": (NOW - timedelta(hours=30)).isoformat()}}}
    stale_limit = cell(build_account_first_screens(stale, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW)["KR"], "SATELLITE_LIMIT")
    assert stale_limit["status"] == "UNKNOWN"
    missing_us = {"KR": inputs["KR"], "US": {"payload": {"rows": []}, "account_snapshot": None}}
    assert cell(build_account_first_screens(missing_us, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW)["KR"], "SATELLITE_LIMIT")["status"] == "UNKNOWN"


def test_same_ticker_in_both_snapshots_counts_once_and_conflicts_are_unknown():
    same = {
        "KR": kr_input([row("AAA", price=50_000)], [("AAA", 100)]),
        "US": {"payload": {"rows": [row("AAA", price=50_000)]}, "account_snapshot": snapshot(("AAA", 100)), "trade_plan": {}},
    }
    assert cell(build_account_first_screens(same, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW)["KR"], "SATELLITE_LIMIT")["metrics"]["used_pct_of_limit"] == 25.0
    conflict = {**same, "US": {**same["US"], "account_snapshot": snapshot(("AAA", 7))}}
    assert cell(build_account_first_screens(conflict, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW)["KR"], "SATELLITE_LIMIT")["status"] == "UNKNOWN"


# ---------------------------------------------------------------------------
# regime gate and tax placeholder
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("regime", "status", "wording"),
    [
        ("correction", "STOPPED", "멈추는"),
        ("CORRECTION", "STOPPED", "멈추는"),
        ("under_pressure", "CAUTION", "보수적"),
        ({"state": "Under Pressure"}, "CAUTION", "보수적"),
        ("uptrend", "ALLOWED", "제한이 없습니다"),
        ("sideways", "UNKNOWN", "미확인"),
        (None, "UNKNOWN", "미확인"),
        (42, "UNKNOWN", "미확인"),
    ],
)
def test_regime_gate(regime, status, wording):
    block = screen({"KR": kr_input([row("AAA")], [("AAA", 1)], regime=regime)})
    gate = cell(block, "SATELLITE_BUY_GATE")
    assert gate["status"] == status and wording in gate["summary_ko"]


def test_regime_helper_ignores_unknown_values():
    assert market_regime({"regime": "correction"}) == "CORRECTION"
    assert market_regime({"regime": "bull"}) is None and market_regime({}) is None


def test_tax_account_cell_is_only_a_direct_check_placeholder():
    tax = cell(screen({"KR": kr_input([row("AAA")], [("AAA", 1)])}), "TAX_ACCOUNT_LIMIT")
    assert tax["status_ko"] == "직접 확인" and tax["metrics"] == {}
    assert not re.search(r"\d", tax["summary_ko"])


# ---------------------------------------------------------------------------
# invariants
# ---------------------------------------------------------------------------


def test_blocks_are_information_only_and_deterministic_without_mutating_inputs():
    inputs = {"KR": kr_input([etf_row(), row("AAA")], [("069500", 85), ("AAA", 15)], regime="correction")}
    before = copy.deepcopy(inputs)
    first = screen(inputs)
    second = screen(inputs)
    assert first == second and inputs == before
    assert first["information_only"] is True and first["order_ready"] is False and first["execution_authorized"] is False
    assert "주문 승인이" in first["disclaimer_ko"]
    assert [item["code"] for item in first["cells"]] == ["REBALANCE", "SATELLITE_LIMIT", "SATELLITE_BUY_GATE", "TAX_ACCOUNT_LIMIT"]
    with pytest.raises(ValueError):
        build_account_first_screens(inputs, rules=RULES, satellite_capital_krw=CAPITAL, now=datetime(2026, 12, 9))


FORBIDDEN_KEY = re.compile(r"_krw|_usd|amount|value|cash|(?<!re)balance|notional", re.I)
ALLOWED_KEYS = {"satellite_capital_krw"}  # the configured limit itself
AMOUNT_TEXT = re.compile(r"\d[\d,]*\s*(?:원|KRW|USD|달러)")


def _walk(value, path="$"):
    """Yield (path, key, leaf) for every key and leaf of a nested payload."""

    if isinstance(value, dict):
        for key, item in value.items():
            yield path, key, None
            yield from _walk(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk(item, f"{path}[{index}]")
    else:
        yield path, None, value


def assert_no_account_amounts(payload, limit):
    for path, key, leaf in _walk(payload):
        if key is not None:
            assert key in ALLOWED_KEYS or not FORBIDDEN_KEY.search(str(key)), f"amount-like key {path}.{key}"
        elif isinstance(leaf, (int, float)) and not isinstance(leaf, bool):
            assert abs(leaf) <= limit, f"numeric leaf above the limit at {path}: {leaf}"
        elif isinstance(leaf, str):
            # the only currency text allowed is the configured limit itself
            found = AMOUNT_TEXT.findall(leaf)
            assert all(item.replace(" ", "") == f"{limit:,.0f}원" for item in found), f"amount text at {path}: {found}"


def test_the_emitted_block_carries_no_absolute_account_amounts():
    funded = {"status": "CONDITIONAL_FUNDED", "sell_legs": [{"net_funding_krw": 987_654_321}], "buy_legs": []}
    plan = {"capital_context": {"cash_buffer_shortfall_krw": 7_777_777, "account_value_krw": 123_456_789}}
    base = kr_input([row("AAA", price=50_000), row("BBB", price=100_000), etf_row(price=9_999_999)], [("AAA", 100), ("069500", 100)], funded=funded, plan=plan)
    base["account_snapshot"]["pending_orders"] = [{"canonical_ticker": "BBB", "side": "buy", "remaining_qty": 10}]
    inputs = {
        "KR": base,
        "US": {"payload": {"rows": [row("MSFT", price=412.5, sector="Technology")]}, "account_snapshot": snapshot(("MSFT", 33)),
               "trade_plan": {"fx_krw_per_usd": 1400, "fx_asof": (NOW - timedelta(hours=1)).isoformat()}},
    }
    for blocks in (
        build_account_first_screens(inputs, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW),
        build_account_first_screens({"KR": kr_input([row("AAA", price=900_000)], [("AAA", 400)])}, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW),  # over the limit
        build_account_first_screens({"KR": kr_input([row("AAA", sector="")], [("AAA", 400)])}, rules=RULES, satellite_capital_krw=CAPITAL, now=NOW),  # unknown path
    ):
        for block in blocks.values():
            assert_no_account_amounts(block, CAPITAL)
    # the walker itself rejects what it should
    with pytest.raises(AssertionError):
        assert_no_account_amounts({"x": {"used_krw": 1}}, CAPITAL)
    with pytest.raises(AssertionError):
        assert_no_account_amounts({"x": [CAPITAL + 1]}, CAPITAL)
    with pytest.raises(AssertionError):
        assert_no_account_amounts({"x": "사용 5,000,000원"}, CAPITAL)
    # the limit itself is the one allowed figure
    block = screen(inputs)
    assert cell(block, "SATELLITE_LIMIT")["metrics"]["satellite_capital_krw"] == CAPITAL
    raw = json.dumps(block, ensure_ascii=False)
    for secret in ("987654321", "7777777", "123456789", "9999999", "50000", "5000000", "412.5"):
        assert secret not in raw.replace(",", "")


def test_old_snapshot_gets_a_note_but_still_computes():
    old = kr_input([row("AAA", price=50_000)], [("AAA", 100)], snap=snapshot(("AAA", 100), asof=NOW - timedelta(hours=30)))
    block = screen({"KR": old})
    assert any("24시간" in note for note in block["notes_ko"])
    assert cell(block, "SATELLITE_LIMIT")["metrics"]["used_pct_of_limit"] == 25.0


def test_modules_import_no_execution_or_broker_module():
    program = (
        "import sys\n"
        "import tradingagents.scheduled.account_first_screen, tradingagents.scheduled.trade_journal\n"
        "banned = ('prism_autotrader', 'live_guardrails', 'demo_', 'kis_', 'paper_', 'broker_adapter')\n"
        "bad = [name for name in sys.modules if name.startswith('tradingagents') and any(part in name.split('.')[-1] for part in banned)]\n"
        "assert not bad, bad\n"
        "assert 'tradingagents.execution' not in sys.modules\n"
    )
    run = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr


# ---------------------------------------------------------------------------
# site build wiring: private only
# ---------------------------------------------------------------------------


def _fake_packet(market, **kwargs):
    from tests.scheduled.test_order_card import _fake_packet as order_card_packet

    return order_card_packet(market, **kwargs)


def _fake_sources(archive, payload, **kwargs):
    from tests.scheduled.test_order_card import _fake_sources as order_card_sources

    return order_card_sources(archive, payload, **kwargs)


def _build(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile_site, "build_surface_packet", _fake_packet)
    monkeypatch.setattr(mobile_site, "load_trade_plan_sources", _fake_sources)
    build_mobile_site(site_dir=tmp_path / "site", archive_dir=tmp_path / "archive", as_of=datetime(2026, 7, 16, 10, tzinfo=timezone.utc))
    return (
        json.loads((tmp_path / "site/mobile/strategy.json").read_text(encoding="utf-8")),
        json.loads((tmp_path / "site/mobile/public.json").read_text(encoding="utf-8")),
    )


def test_site_build_attaches_the_block_to_the_private_payload_only(tmp_path, monkeypatch):
    strategy, public = _build(tmp_path, monkeypatch)
    for key in ("kr", "us"):
        block = strategy["markets"][key]["account_first_screen"]
        assert block["title_ko"] == "이번 주 할 일" and block["order_ready"] is False and block["execution_authorized"] is False
        assert block["settings_status"] == "확인"
        assert [item["code"] for item in block["cells"]][-1] == "TAX_ACCOUNT_LIMIT"
        assert_no_account_amounts(block, CAPITAL)
        # the fake snapshot holds one position without a report row: the amounts stay unconfirmed
        assert cell(block, "SATELLITE_LIMIT")["status"] == "UNKNOWN"
        assert cell(block, "SATELLITE_BUY_GATE")["status"] == "UNKNOWN"
    public_text = json.dumps(public, ensure_ascii=False)
    for marker in ("account_first_screen", "이번 주 할 일", "SATELLITE_LIMIT", "trade_journal", "REBALANCE"):
        assert marker not in public_text


def test_site_build_survives_a_failing_block_and_unreadable_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile_site, "load_account_rules_or_none", lambda *args, **kwargs: None)
    strategy, _ = _build(tmp_path, monkeypatch)
    assert strategy["markets"]["kr"]["account_first_screen"]["settings_status"] == "설정 미확인"
    assert cell(strategy["markets"]["kr"]["account_first_screen"], "REBALANCE")["status"] == "UNKNOWN"

    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(mobile_site, "build_account_first_screens", broken)
    strategy, _ = _build(tmp_path, monkeypatch)
    for key in ("kr", "us"):
        failed = strategy["markets"][key]["account_first_screen"]
        assert failed["settings_status"] == "계산 실패" and failed["cells"] == [] and failed["order_ready"] is False


# ---------------------------------------------------------------------------
# JS
# ---------------------------------------------------------------------------


def _js(name_from: str, name_to: str) -> str:
    source = mobile_site._PRIVATE_JS
    return source[source.index(name_from): source.index(name_to)]


def _helpers() -> str:
    source = mobile_site._PRIVATE_JS
    return "\n".join(re.search(rf"^  const {name} = .*$", source, re.M).group(0) for name in ("esc", "numeric", "fmt"))


def test_private_js_contains_the_first_screen_markers_and_no_inline_handlers():
    source = mobile_site._PRIVATE_JS
    for marker in ("function firstScreenBlock", "first-screen-container", "이번 주 할 일", "item.account_first_screen"):
        assert marker in source
    segment = _js("function fsToken", "function journalPct")
    assert not re.search(r"\son[a-z]+\s*=", segment) and "eval(" not in segment
    # the first block of the market panel comes right after the head, before the clock and the cards
    mount = source[source.index("panel.innerHTML = '<div class=\"market-head\">"):]
    assert mount.index("first-screen-container") < mount.index("snapshot-clock") < mount.index("funded-container")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_first_screen_renders_escaped_and_skips_malformed_elements(tmp_path):
    script = tmp_path / "private.js"
    script.write_text(mobile_site._PRIVATE_JS, encoding="utf-8")
    parsed = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True, timeout=60)
    assert parsed.returncode == 0, parsed.stderr
    block = screen({"KR": kr_input([etf_row(), row("AAA")], [("069500", 70), ("AAA", 30)])})
    block["cells"][0]["summary_ko"] = "<img src=x onerror=alert(1)>"
    block["cells"][0]["status"] = "NEEDED\"><script>"
    block["cells"] += [None, 7, "text", {"title_ko": "빈 칸", "details_ko": [None, 3, "정상 줄"]}]
    program = (
        _helpers() + "\n" + _js("function fsToken", "function journalPct")
        + f"\nconst block = {json.dumps(block, ensure_ascii=False)};"
        + "\nconsole.log(JSON.stringify({html: firstScreenBlock(block), none: firstScreenBlock(null) + firstScreenBlock('x')}));"
    )
    run = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    rendered = json.loads(run.stdout)
    html = rendered["html"]
    assert "<img" not in html and "&lt;img" in html and "<script>" not in html
    assert "이번 주 할 일" in html and "직접 확인" in html and "정상 줄" in html and "주문 승인이" in html
    assert rendered["none"] == ""
