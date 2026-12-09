"""Offline tests for the trade journal and the three returns (M4)."""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone

import pytest

from tradingagents.scheduled import mobile_site
from tradingagents.scheduled.mobile_site import build_mobile_site
from tradingagents.scheduled.trade_journal import (
    FILLS_UNAVAILABLE_KO,
    FOLLOWED_UNAVAILABLE_KO,
    build_three_returns,
    build_trade_journal,
    load_archived_performance,
    normalize_fills,
    planned_levels,
)

NOW = datetime(2026, 12, 9, 3, tzinfo=timezone.utc)  # KR 12:00 on 2026-12-09, US 22:00 on 2026-12-08
D1, D2, D3 = date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)


def report_row(ticker="AAA", code="BUY_NOW", *, stop=9_000, target=12_000, rationale="실적 개선이 이어집니다. 두 번째 문장입니다.", **extra):
    levels = []
    if stop is not None:
        levels.append({"level_type": "STOP_LOSS", "price": stop})
    if target is not None:
        levels.append({"level_type": "TAKE_PROFIT", "price": target})
    return {
        "ticker": ticker,
        "display_name": f"{ticker} 이름",
        "strategy_code": code,
        "thesis": {"rationale": rationale, "execution_levels": {"levels": levels}},
        **extra,
    }


def fill(day=D1, ticker="AAA", side="BUY", quantity=10, price=10_000, **extra):
    return {"date": day.isoformat(), "ticker": ticker, "side": side, "quantity": quantity, "price": price, **extra}


def rows_by_day(mapping):
    return lambda market, day: mapping.get(day)


def journal(fills, mapping=None, **kwargs):
    kwargs.setdefault("report_rows_for", rows_by_day(mapping or {}))
    kwargs.setdefault("publish_to_site", True)
    return build_trade_journal(market="KR", now=NOW, fills=fills, **kwargs)


def performance(series, benchmarks=("KOSPI",), title="전체 수익률 (현금흐름 보정 TWR)"):
    return {"generated_at": (NOW - timedelta(hours=2)).isoformat(), "reconciliation": {"reconciliation_status": "OK"}, "chart_data": {"series": series, "benchmarks": list(benchmarks), "title": title}}


SERIES = [
    {"date": "2026-12-07", "account_return": 0.00, "KOSPI": 0.00},
    {"date": "2026-12-08", "account_return": 0.02, "KOSPI": 0.01},
    {"date": "2026-12-09", "account_return": 0.0302, "KOSPI": 0.0201},
]


# ---------------------------------------------------------------------------
# matching and the journal line
# ---------------------------------------------------------------------------


def test_followed_buy_carries_the_report_row_levels_and_one_line_rationale():
    result = journal([fill()], {D1: [report_row()]})
    line = result["journal"][0]
    assert line["match"] == "FOLLOWED" and line["match_ko"] == "권고대로"
    assert (line["date"], line["ticker"], line["side"]) == ("2026-12-07", "AAA", "BUY")
    assert "quantity" not in line and "price" not in line and "currency" not in line
    assert line["report"]["action_code"] == "BUY_NOW" and line["report"]["action_ko"] == "매수"
    assert line["report"]["stop_price"] == 9_000 and line["report"]["target_price"] == 12_000
    assert line["rationale_ko"] == "실적 개선이 이어집니다."
    assert line["adherence"]["stop"]["status"] == "OK"
    assert result["summary"]["matches"] == {"FOLLOWED": 1}


def test_unmatched_fills_are_classified_without_guessing():
    result = journal(
        [fill(D1, "AAA"), fill(D1, "ZZZ"), fill(D2, "AAA")],
        {D1: [report_row("AAA")], D2: None},
    )
    by = {(line["date"], line["ticker"]): line for line in result["journal"]}
    assert by[("2026-12-07", "ZZZ")]["match"] == "NOT_IN_REPORT"
    assert by[("2026-12-07", "ZZZ")]["rationale_ko"] == "미확인" and by[("2026-12-07", "ZZZ")]["report"]["stop_price"] is None
    unknown_day = by[("2026-12-08", "AAA")]
    assert unknown_day["match"] == "REPORT_UNAVAILABLE" and unknown_day["match_ko"] == "미확인"
    assert unknown_day["report"]["status"] == "미확인"


def test_report_loader_failures_and_missing_loader_mean_unknown():
    def boom(market, day):
        raise RuntimeError("no archive")

    assert journal([fill()], report_rows_for=boom)["journal"][0]["match"] == "REPORT_UNAVAILABLE"
    assert build_trade_journal(market="KR", now=NOW, fills=[fill()], publish_to_site=True)["journal"][0]["match"] == "REPORT_UNAVAILABLE"


@pytest.mark.parametrize(
    ("side", "code", "expected"),
    [
        ("BUY", "BUY_NOW", "FOLLOWED"),
        ("BUY", "BUY_ON_CONFIRMATION", "FOLLOWED"),
        ("SELL", "SELL", "FOLLOWED"),
        ("SELL", "REDUCE", "FOLLOWED"),
        ("BUY", "SELL", "OPPOSITE"),
        ("BUY", "REDUCE", "OPPOSITE"),
        ("BUY", "AVOID", "OPPOSITE"),
        ("SELL", "BUY_NOW", "OPPOSITE"),
        ("SELL", "AVOID", "FOLLOWED"),
        ("BUY", "HOLD", "NEUTRAL"),
        ("BUY", "WAIT_CLOSE", "NEUTRAL"),
        ("SELL", "WAIT", "NEUTRAL"),
        ("BUY", "MYSTERY", "REPORT_UNAVAILABLE"),
        ("매수", "BUY_NOW", "FOLLOWED"),
        ("buy", "BUY_NOW", "FOLLOWED"),
    ],
)
def test_match_table(side, code, expected):
    assert journal([fill(side=side)], {D1: [report_row(code=code)]})["journal"][0]["match"] == expected


# ---------------------------------------------------------------------------
# plan adherence
# ---------------------------------------------------------------------------


def test_stop_not_honoured_flags():
    mapping = {D1: [report_row("AAA", "BUY_NOW")], D2: [report_row("AAA", "HOLD")]}
    below = journal([fill(D1), fill(D2, side="SELL", price=8_500)], mapping)
    assert below["journal"][-1]["adherence"]["stop"]["status"] == "NOT_HONOURED" and "손절 지연" in below["journal"][-1]["adherence"]["stop"]["text_ko"]
    assert below["summary"]["stop_not_honoured"] == 1
    at_stop = journal([fill(D1), fill(D2, side="SELL", price=9_000)], mapping)["journal"][-1]
    assert at_stop["adherence"]["stop"]["status"] == "OK"
    averaging = journal([fill(D1), fill(D2, price=8_900)], mapping)["journal"][-1]
    assert averaging["adherence"]["stop"]["status"] == "NOT_HONOURED" and "추가 매수" in averaging["adherence"]["stop"]["text_ko"]
    no_stop = journal([fill(D1), fill(D2, side="SELL", price=8_500)], {D1: [report_row(stop=None)], D2: mapping[D2]})["journal"][-1]
    assert no_stop["adherence"]["stop"]["status"] == "UNKNOWN"
    no_buy = journal([fill(D2, side="SELL", price=8_500)], mapping)["journal"][0]
    assert no_buy["adherence"]["stop"]["status"] == "UNKNOWN" and "매수 시점" in no_buy["adherence"]["stop"]["text_ko"]
    first_buy = journal([fill(D1)], mapping)["journal"][0]
    assert first_buy["adherence"]["stop"]["status"] == "OK" and first_buy["report"]["stop_price"] == 9_000


def test_early_profit_taking_needs_a_known_cost_a_known_target_and_a_non_sell_report():
    mapping = {D1: [report_row("AAA", "BUY_NOW")], D2: [report_row("AAA", "HOLD")]}
    early = journal([fill(D1), fill(D2, side="SELL", price=11_000)], mapping)
    sell = early["journal"][-1]
    assert sell["adherence"]["profit_taking"]["status"] == "EARLY" and early["summary"]["early_profit_taking"] == 1
    reached = journal([fill(D1), fill(D2, side="SELL", price=12_500)], mapping)["journal"][-1]
    assert reached["adherence"]["profit_taking"]["status"] == "NOT_EARLY"
    loss = journal([fill(D1), fill(D2, side="SELL", price=9_500)], mapping)["journal"][-1]
    assert loss["adherence"]["profit_taking"]["status"] == "NOT_EARLY"
    no_cost = journal([fill(D2, side="SELL", price=11_000)], mapping)["journal"][0]
    assert no_cost["adherence"]["profit_taking"]["status"] == "UNKNOWN" and "매수 시점" in no_cost["adherence"]["profit_taking"]["text_ko"]
    no_target = journal([fill(D1), fill(D2, side="SELL", price=11_000)], {D1: [report_row(target=None)], D2: mapping[D2]})["journal"][-1]
    assert no_target["adherence"]["profit_taking"]["status"] == "UNKNOWN"
    sell_call = journal([fill(D1), fill(D2, side="SELL", price=11_000)], {D1: [report_row()], D2: [report_row("AAA", "SELL")]})["journal"][-1]
    assert sell_call["adherence"]["profit_taking"]["status"] == "NOT_EARLY"
    buy = journal([fill(D1)], mapping)["journal"][0]
    assert buy["adherence"]["profit_taking"]["status"] == "NOT_APPLICABLE"


def test_a_sell_is_judged_against_the_plan_in_force_at_the_buy_not_a_later_revision():
    buy_plan = report_row("AAA", "BUY_NOW", stop=90, target=150)
    revised = report_row("AAA", "HOLD", stop=115, target=110)
    mapping = {D1: [buy_plan], D2: [revised]}
    sell = journal([fill(D1, price=100), fill(D2, side="SELL", price=120)], mapping)["journal"][-1]
    assert sell["adherence"]["profit_taking"]["status"] == "EARLY"  # plan at the buy was 150
    assert sell["adherence"]["stop"]["status"] == "OK"  # the revised stop of 115 is not applied
    assert sell["report"]["target_price"] == 150 and sell["report"]["stop_price"] == 90
    assert sell["report"]["plan_basis_ko"] == "매수 시점 보고서"
    # with only the revised plan the same fills would read NOT_EARLY (110 < 120): the buy-time plan decides
    revised_only = journal([fill(D1, price=100), fill(D2, side="SELL", price=120)], {D2: [revised]})["journal"][-1]
    assert revised_only["adherence"]["profit_taking"]["status"] == "UNKNOWN"


def test_buy_time_plan_uses_the_latest_earlier_report_within_the_look_back():
    mapping = {D1: [report_row("AAA", "BUY_NOW")], D2: None, D3: [report_row("AAA", "HOLD", target=10_500)]}
    sell = journal([fill(D2), fill(D3, side="SELL", price=11_000)], mapping)["journal"][-1]
    assert sell["adherence"]["profit_taking"]["status"] == "EARLY"  # plan taken from the D1 report
    far = {date(2026, 11, 1): [report_row("AAA", "BUY_NOW")]}
    assert journal([fill(D1)], far)["journal"][0]["report"]["target_price"] is None


def test_sold_out_position_does_not_keep_a_stale_plan_or_cost_basis():
    mapping = {D1: [report_row()], D2: [report_row("AAA", "HOLD")], D3: [report_row("AAA", "HOLD")]}
    result = journal([fill(D1, quantity=10), fill(D2, side="SELL", quantity=10, price=13_000), fill(D3, side="SELL", quantity=5, price=11_000)], mapping)
    assert result["journal"][-1]["adherence"]["profit_taking"]["status"] == "UNKNOWN"


def test_fills_of_a_day_are_ordered_by_execution_time_so_a_sell_never_meets_a_later_buy():
    mapping = {D1: [report_row("AAA", "BUY_NOW")], D2: [report_row("AAA", "HOLD")]}
    early_buy = fill(D2, executed_at="2026-12-08T00:10:00+09:00")
    late_sell = fill(D2, side="SELL", price=11_000, executed_at="2026-12-08T10:00:00+09:00")
    ordered = journal([late_sell, early_buy], {D2: [report_row("AAA", "BUY_NOW")]})
    assert [line["side"] for line in ordered["journal"]] == ["BUY", "SELL"]
    assert ordered["journal"][1]["adherence"]["profit_taking"]["status"] == "EARLY"
    sell_first = fill(D2, side="SELL", price=11_000, executed_at="2026-12-08T09:00:00+09:00")
    late_buy = fill(D2, executed_at="2026-12-08T11:00:00+09:00")
    reordered = journal([late_buy, sell_first], mapping)
    assert [line["side"] for line in reordered["journal"]] == ["SELL", "BUY"]
    assert reordered["journal"][0]["adherence"]["profit_taking"]["status"] == "UNKNOWN"  # no earlier buy
    untimed = journal([fill(D2, side="SELL", price=11_000), fill(D2)], mapping)
    assert [line["side"] for line in untimed["journal"]] == ["SELL", "BUY"]  # stable input order without times


def test_planned_levels_use_only_stop_type_levels_below_the_entry_and_targets_above_it():
    row = report_row(stop=None, target=None)
    row["thesis"]["execution_levels"]["levels"] = [
        {"level_type": "SUPPORT", "price": 100},
        {"level_type": "STOP_LOSS", "price": 90},
        {"level_type": "TAKE_PROFIT", "price": 130},
    ]
    assert planned_levels(row, "KRW", reference=100) == {"stop": 90, "target": 130}
    line = journal([fill(price=100)], {D1: [row]})["journal"][0]
    assert line["report"]["stop_price"] == 90 and line["adherence"]["stop"]["status"] == "OK"
    support_only = report_row(stop=None, target=None)
    support_only["thesis"]["execution_levels"]["levels"] = [{"level_type": "SUPPORT", "price": 90}]
    assert planned_levels(support_only, "KRW", reference=100)["stop"] is None
    above_entry = report_row(stop=105, target=95)
    assert planned_levels(above_entry, "KRW", reference=100) == {"stop": None, "target": None}
    assert journal([fill(price=100)], {D1: [above_entry]})["journal"][0]["adherence"]["stop"]["status"] == "UNKNOWN"
    row["thesis"]["execution_levels"]["levels"] = [
        {"level_type": "SUPPORT", "price": 9_500},
        {"level_type": "INVALIDATION", "low": 9_000},
        {"level_type": "TAKE_PROFIT", "price": 13_000},
        {"level_type": "TAKE_PROFIT", "price": 12_000, "currency": "USD"},
        {"level_type": "RESISTANCE", "price": 20_000},
        "junk",
    ]
    row["portfolio_action"] = {"profit_taking_plan": {"enabled": True, "stage_1_price": 11_500, "stage_2_price": 14_000}}
    assert planned_levels(row, "KRW") == {"stop": 9_000, "target": 11_500}
    assert planned_levels({}, "KRW") == {"stop": None, "target": None}


# ---------------------------------------------------------------------------
# entry reason text
# ---------------------------------------------------------------------------


def test_rationale_comes_only_from_the_report_row_never_from_the_fill():
    line = journal([fill(memo="내가 적은 메모", reason="자유 입력", rationale="사용자 문장")], {D1: [report_row()]})["journal"][0]
    text = json.dumps(line, ensure_ascii=False)
    assert "메모" not in text and "자유 입력" not in text and "사용자 문장" not in text
    assert line["rationale_ko"] == "실적 개선이 이어집니다."
    long_text = "가" * 300
    assert len(journal([fill()], {D1: [report_row(rationale=long_text)]})["journal"][0]["rationale_ko"]) <= 140
    listed = journal([fill()], {D1: [report_row(rationale=[None, "", "리스트 첫 문장"])]})["journal"][0]
    assert listed["rationale_ko"] == "리스트 첫 문장"
    assert journal([fill()], {D1: [report_row(rationale=None)]})["journal"][0]["rationale_ko"] == "미확인"


# ---------------------------------------------------------------------------
# fills: empty, missing, malformed, future
# ---------------------------------------------------------------------------


def test_empty_ledger_and_missing_ledger_are_different_states():
    empty = journal([], {})
    assert empty["fills_status"] == "체결 없음" and empty["journal"] == [] and empty["summary"]["fill_count"] == 0
    missing = build_trade_journal(market="KR", now=NOW, fills=None, performance=performance(SERIES), publish_to_site=True)
    assert missing["fills_status"] == "미확인" and missing["fills_reason_ko"] == FILLS_UNAVAILABLE_KO and missing["journal"] == []
    assert missing["status"] == "PARTIAL" and missing["returns"]["status"] == "OK"
    nothing = build_trade_journal(market="KR", now=NOW, fills=None, publish_to_site=True)
    assert nothing["status"] == "UNAVAILABLE" and nothing["returns"]["rows"] == []


def test_malformed_rows_are_rejected_not_repaired():
    bad = [
        None, "text", 5, [],
        {},
        fill(side="HOLD"),
        fill(quantity=0),
        fill(quantity=-1),
        fill(quantity=True),
        fill(quantity=float("nan")),
        fill(price=None),
        fill(price="abc"),
        fill(price=float("inf")),
        {**fill(), "date": "2026-13-45"},
        {**fill(), "date": "yesterday"},
        {**fill(), "ticker": ""},
        {**fill(), "market": "US"},
    ]
    result = normalize_fills([*bad, fill()], market="KR", now=NOW)
    assert len(result["fills"]) == 1 and result["rejected"] == {"malformed": len(bad)}
    block = journal([*bad, fill()], {D1: [report_row()]})
    assert block["summary"]["fill_count"] == 1 and block["summary"]["rejected"] == {"malformed": len(bad)}


def test_future_dated_fills_never_count():
    tomorrow = D3 + timedelta(days=1)
    later_today = fill(D3, executed_at=(NOW + timedelta(hours=1)).isoformat())
    earlier_today = fill(D3, executed_at=(NOW - timedelta(hours=1)).isoformat())
    result = normalize_fills([fill(tomorrow), later_today, earlier_today, fill(D1)], market="KR", now=NOW)
    assert [f["date"] for f in result["fills"]] == [D1, D3] and result["rejected"] == {"future": 2}
    # US session day: it is still 2026-12-08 in New York at NOW
    us = normalize_fills([fill(D3, market="US"), fill(D2, market="US")], market="US", now=NOW)
    assert [f["date"] for f in us["fills"]] == [D2] and us["rejected"] == {"future": 1}
    block = journal([fill(tomorrow, side="SELL"), fill(D1)], {D1: [report_row()], tomorrow: [report_row()]})
    assert block["summary"]["fill_count"] == 1 and block["summary"]["matches"] == {"FOLLOWED": 1}


def test_future_fills_do_not_feed_a_cost_basis_or_flags():
    block = journal([fill(D3 + timedelta(days=2), price=1), fill(D2, side="SELL", price=11_000)], {D2: [report_row("AAA", "HOLD")]})
    assert block["summary"]["fill_count"] == 1
    assert block["journal"][0]["adherence"]["profit_taking"]["status"] == "UNKNOWN"


def test_duplicate_fill_ids_count_once_and_identical_partial_fills_remain():
    result = normalize_fills([fill(fill_id="f1"), fill(fill_id="f1"), fill(), fill()], market="KR", now=NOW)
    assert len(result["fills"]) == 3 and result["rejected"] == {"duplicate": 1}


# ---------------------------------------------------------------------------
# three returns
# ---------------------------------------------------------------------------


def test_second_return_is_unavailable_and_the_gaps_are_unknown_without_inventing_numbers():
    returns = journal([], performance=performance(SERIES))["returns"]
    assert returns["followed_status"] == "산출 불가" and returns["followed_reason_ko"] == FOLLOWED_UNAVAILABLE_KO
    for row in returns["rows"]:
        assert row["followed_return"] is None and row["gap_discretion"] is None and row["gap_report"] is None
    assert returns["rows"][-1]["actual_return"] == 0.0302 and returns["rows"][-1]["excess_vs_benchmark"] == 0.0101


def test_benchmark_series_is_reused_from_the_engine_payload():
    returns = build_three_returns(performance(SERIES), market="KR", now=NOW)
    assert returns["benchmark"] == "KOSPI" and returns["basis_ko"] == "전체 수익률 (현금흐름 보정 TWR)"
    assert [row["benchmark_return"] for row in returns["rows"]] == [0.0, 0.01, 0.0201]
    assert returns["rows"][1]["actual_day_return"] == 0.02 and returns["rows"][1]["benchmark_day_return"] == 0.01
    assert returns["rows"][2]["benchmark_day_return"] == round(1.0201 / 1.01 - 1, 6)
    skipping = build_three_returns(performance(SERIES, benchmarks=("EMPTY", "KOSPI")), market="KR", now=NOW)
    assert skipping["benchmark"] == "KOSPI"
    no_bench = build_three_returns(performance([{"date": "2026-12-08", "account_return": 0.1}], benchmarks=()), market="KR", now=NOW)
    assert no_bench["benchmark"] is None and no_bench["rows"][0]["benchmark_return"] is None and no_bench["rows"][0]["excess_vs_benchmark"] is None


def test_injected_followed_return_yields_both_gaps():
    followed = {"2026-12-08": 0.015, "2026-12-09": 0.025}
    returns = build_three_returns(performance(SERIES), market="KR", now=NOW, followed_returns=followed)
    assert returns["followed_status"] == "확인" and returns["followed_reason_ko"] is None
    last = returns["rows"][-1]
    assert last["gap_discretion"] == round(0.0302 - 0.025, 6) and last["gap_report"] == round(0.025 - 0.0201, 6)
    assert returns["rows"][0]["followed_return"] is None and returns["rows"][0]["gap_discretion"] is None


def test_future_and_malformed_series_rows_are_excluded():
    series = [*SERIES, {"date": "2026-12-10", "account_return": 0.5, "KOSPI": 0.4}, {"date": "garbage", "account_return": 9}, "junk", {"account_return": 1}]
    returns = build_three_returns(performance(series), market="KR", now=NOW)
    assert [row["date"] for row in returns["rows"]] == ["2026-12-07", "2026-12-08", "2026-12-09"]
    assert build_three_returns(None, market="KR", now=NOW)["status"] == "UNAVAILABLE"
    assert build_three_returns({"chart_data": {"series": "x"}}, market="KR", now=NOW)["rows"] == []
    nan_row = build_three_returns(performance([{"date": "2026-12-08", "account_return": float("nan"), "KOSPI": "x"}]), market="KR", now=NOW)["rows"][0]
    assert nan_row["actual_return"] is None and nan_row["benchmark_return"] is None


def test_daily_rows_are_capped_to_the_most_recent_days():
    base = date(2026, 6, 1)
    series = [{"date": (base + timedelta(days=i)).isoformat(), "account_return": i / 1000, "KOSPI": i / 2000} for i in range(100)]
    returns = build_three_returns(performance(series), market="KR", now=NOW)
    assert len(returns["rows"]) == 60 and returns["rows"][-1]["date"] == (base + timedelta(days=99)).isoformat()


# ---------------------------------------------------------------------------
# invariants
# ---------------------------------------------------------------------------


def test_information_only_deterministic_and_inputs_untouched():
    fills = [fill(D2, side="SELL", price=11_000), fill(D1)]
    mapping = {D1: [report_row()], D2: [report_row("AAA", "HOLD")]}
    perf = performance(SERIES)
    before = copy.deepcopy((fills, mapping, perf))
    first = journal(fills, mapping, performance=perf)
    second = journal(fills, mapping, performance=perf)
    assert first == second and (fills, mapping, perf) == before
    assert first["information_only"] is True and first["order_ready"] is False and first["execution_authorized"] is False
    assert "주문 승인이" in first["disclaimer_ko"]
    assert [line["date"] for line in first["journal"]] == ["2026-12-07", "2026-12-08"]  # sorted regardless of input order
    with pytest.raises(ValueError):
        build_trade_journal(market="JP", now=NOW, fills=[], publish_to_site=True)
    with pytest.raises(ValueError):
        build_trade_journal(market="KR", now=datetime(2026, 12, 9), fills=[], publish_to_site=True)


# ---------------------------------------------------------------------------
# archived performance reader (local files only)
# ---------------------------------------------------------------------------


def _archive(tmp_path, *, artifact=None, generated=None, run_id="run-1", publish=True):
    run_dir = tmp_path / "archive" / "runs" / "2026" / run_id
    run_dir.mkdir(parents=True)
    private = run_dir / "portfolio-private"
    private.mkdir()
    target = private / "account_performance_public.json"
    payload = performance(SERIES)
    payload["generated_at"] = generated or (NOW - timedelta(hours=1)).isoformat()
    target.write_text(json.dumps(payload), encoding="utf-8")
    portfolio = {"artifacts": {"account_performance_public_json": artifact or target.as_posix()}}
    if publish is not None:
        portfolio["account_performance"] = {"publish_to_site": publish}
    manifest = {"run_id": run_id, "portfolio": portfolio}
    (run_dir / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    return tmp_path / "archive", run_dir


def test_archived_performance_loads_from_the_exact_run(tmp_path):
    archive, _ = _archive(tmp_path)
    loaded = load_archived_performance(archive, {"run_id": "run-1"}, now=NOW)
    assert loaded["publish_to_site"] is True and loaded["performance"]["chart_data"]["series"] == SERIES


def test_archived_performance_rejects_unsafe_or_future_artifacts(tmp_path):
    archive, run_dir = _archive(tmp_path / "a")
    assert load_archived_performance(archive, {"run_id": "other"}, now=NOW)["performance"] is None
    assert load_archived_performance(archive, {"run_id": "../x"}, now=NOW)["performance"] is None
    assert load_archived_performance(archive, {}, now=NOW)["performance"] is None
    outside = tmp_path / "elsewhere" / "account_performance_public.json"
    outside.parent.mkdir()
    outside.write_text(json.dumps(performance(SERIES)), encoding="utf-8")
    archive2, _ = _archive(tmp_path / "b", artifact=outside.as_posix())
    assert load_archived_performance(archive2, {"run_id": "run-1"}, now=NOW)["performance"] is None
    archive3, _ = _archive(tmp_path / "c", generated=(NOW + timedelta(hours=1)).isoformat())
    assert load_archived_performance(archive3, {"run_id": "run-1"}, now=NOW)["performance"] is None
    (run_dir / "run.json").write_text("{broken", encoding="utf-8")
    assert load_archived_performance(archive, {"run_id": "run-1"}, now=NOW)["performance"] is None
    assert load_archived_performance(tmp_path / "missing", {"run_id": "run-1"}, now=NOW)["performance"] is None


# ---------------------------------------------------------------------------
# site build wiring: private only
# ---------------------------------------------------------------------------


def _fake_packet(market, **kwargs):
    from tests.scheduled.test_order_card import _fake_packet as order_card_packet

    return order_card_packet(market, **kwargs)


def _fake_sources(archive, payload, **kwargs):
    from tests.scheduled.test_order_card import _fake_sources as order_card_sources

    return order_card_sources(archive, payload, **kwargs)


def _build(tmp_path, monkeypatch, *, perf=None, publish=True):
    monkeypatch.setattr(mobile_site, "build_surface_packet", _fake_packet)
    monkeypatch.setattr(mobile_site, "load_trade_plan_sources", _fake_sources)
    monkeypatch.setattr(mobile_site, "load_archived_performance", lambda *args, **kwargs: {"publish_to_site": publish, "performance": perf})
    build_mobile_site(site_dir=tmp_path / "site", archive_dir=tmp_path / "archive", as_of=datetime(2026, 12, 9, 3, tzinfo=timezone.utc))
    return (
        json.loads((tmp_path / "site/mobile/strategy.json").read_text(encoding="utf-8")),
        json.loads((tmp_path / "site/mobile/public.json").read_text(encoding="utf-8")),
    )


def test_site_build_shows_unconfirmed_fills_and_reuses_the_archived_series(tmp_path, monkeypatch):
    strategy, public = _build(tmp_path, monkeypatch, perf=performance(SERIES))
    for key in ("kr", "us"):
        block = strategy["markets"][key]["trade_journal"]
        assert block["fills_status"] == "미확인" and block["fills_reason_ko"] == FILLS_UNAVAILABLE_KO and block["journal"] == []
        assert block["order_ready"] is False and block["execution_authorized"] is False
        # the US session day is still 2026-12-08 at the build time, so the 12-09 point is a future date there
        expected = 0.0302 if key == "kr" else 0.02
        assert block["returns"]["rows"][-1]["actual_return"] == expected and block["returns"]["followed_status"] == "산출 불가"
    public_text = json.dumps(public, ensure_ascii=False)
    for marker in ("trade_journal", "매매 일지", "followed_return", "actual_return", "fills_status"):
        assert marker not in public_text


def test_site_build_never_emits_the_series_when_the_publish_switch_is_off(tmp_path, monkeypatch):
    strategy, _ = _build(tmp_path, monkeypatch, perf=performance(SERIES), publish=False)
    raw = (tmp_path / "site/mobile/strategy.json").read_text(encoding="utf-8")
    for key in ("kr", "us"):
        block = strategy["markets"][key]["trade_journal"]
        assert block["returns"]["status"] == "WITHHELD" and block["returns"]["reason_ko"] == "미확인(비공개 설정)" and block["returns"]["rows"] == []
    assert "0.0302" not in raw and "0.0201" not in raw


def test_site_build_without_archived_performance_stays_unavailable(tmp_path, monkeypatch):
    strategy, _ = _build(tmp_path, monkeypatch, perf=None)
    block = strategy["markets"]["kr"]["trade_journal"]
    assert block["status"] == "UNAVAILABLE" and block["returns"]["rows"] == []


def test_site_build_survives_a_failing_journal(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(mobile_site, "build_trade_journal", broken)
    strategy, _ = _build(tmp_path, monkeypatch)
    for key in ("kr", "us"):
        block = strategy["markets"][key]["trade_journal"]
        assert block["status"] == "UNAVAILABLE" and block["error"] == "RuntimeError" and block["order_ready"] is False


# ---------------------------------------------------------------------------
# JS
# ---------------------------------------------------------------------------


def _segment() -> str:
    source = mobile_site._PRIVATE_JS
    return source[source.index("function journalPct"): source.index("  function fundedRebalance(item)")]


def _helpers() -> str:
    source = mobile_site._PRIVATE_JS
    return "\n".join(re.search(rf"^  const {name} = .*$", source, re.M).group(0) for name in ("esc", "numeric", "fmt"))


def test_private_js_contains_the_journal_markers_and_no_inline_handlers():
    source = mobile_site._PRIVATE_JS
    for marker in ("function tradeJournalBlock", "journal-container", "tradeJournalBlock(item.trade_journal)", "① 실제 계좌", "② 보고서 그대로", "③ 지수 보유", "①−② 내 재량", "②−③ 보고서", "산출 불가"):
        assert marker in source
    segment = _segment()
    assert not re.search(r"\son[a-z]+\s*=", segment) and "eval(" not in segment


@pytest.mark.skipif(shutil.which("node") is None, reason="node is required for the JS checks")
def test_journal_renders_escaped_and_skips_malformed_elements(tmp_path):
    script = tmp_path / "private.js"
    script.write_text(mobile_site._PRIVATE_JS, encoding="utf-8")
    parsed = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True, timeout=60)
    assert parsed.returncode == 0, parsed.stderr
    block = build_trade_journal(
        market="KR", now=NOW, fills=[fill(D1), fill(D2, side="SELL", price=8_500)],
        report_rows_for=rows_by_day({D1: [report_row(rationale="<img src=x onerror=alert(1)>")], D2: [report_row("AAA", "HOLD")]}),
        performance=performance(SERIES), publish_to_site=True,
    )
    block["journal"] += [None, 4, "x", {"date": "2026-12-09"}]
    block["returns"]["rows"] += [None, "x"]
    program = (
        _helpers() + "\n" + _segment()
        + f"\nconst block = {json.dumps(block, ensure_ascii=False)};"
        + "\nconsole.log(JSON.stringify({html: tradeJournalBlock(block), none: tradeJournalBlock(null) + tradeJournalBlock('x')}));"
    )
    run = subprocess.run(["node", "-e", program], capture_output=True, text=True, timeout=60, encoding="utf-8")
    assert run.returncode == 0, run.stderr
    rendered = json.loads(run.stdout)
    html = rendered["html"]
    assert "<img" not in html and "&lt;img" in html
    assert "② 산출 불가" in html and "손절 지연" in html and "3.02%" in html and "미확인" in html
    assert rendered["none"] == ""


@pytest.mark.parametrize("publish", [False, None, "true", 1])
def test_archived_series_is_not_read_unless_publish_to_site_is_exactly_true(tmp_path, publish, monkeypatch):
    archive, run_dir = _archive(tmp_path, publish=publish)
    reads = []
    real = type(run_dir / "x").read_text

    def spy(self, *args, **kwargs):
        reads.append(self.name)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(type(run_dir / "x"), "read_text", spy)
    loaded = load_archived_performance(archive, {"run_id": "run-1"}, now=NOW)
    assert loaded["performance"] is None and loaded["publish_to_site"] is (publish if isinstance(publish, bool) else None)
    assert "account_performance_public.json" not in reads


def test_withheld_publish_switch_hides_every_account_number_and_fill():
    for flag in (None, False, "true", 1):
        block = build_trade_journal(
            market="KR", now=NOW, fills=[fill(D1)], report_rows_for=rows_by_day({D1: [report_row()]}),
            performance=performance(SERIES), followed_returns={"2026-12-09": 0.02}, publish_to_site=flag,
        )
        assert block["returns"]["status"] == "WITHHELD" and block["returns"]["rows"] == []
        assert block["returns"]["reason_ko"] == "미확인(비공개 설정)" and block["fills_reason_ko"] == "미확인(비공개 설정)"
        assert block["journal"] == [] and block["fills_status"] == "미확인" and block["status"] == "UNAVAILABLE"
        text = json.dumps(block, ensure_ascii=False)
        for number in ("0.0302", "0.0201", "10000"):
            assert number not in text


@pytest.mark.parametrize("status", ["FAILED", "UNAVAILABLE", "", None, "failed"])
def test_unreconciled_performance_is_withheld_but_ok_and_warning_are_shown(status):
    perf = performance(SERIES)
    perf["reconciliation"] = {"reconciliation_status": status}
    returns = build_three_returns(perf, market="KR", now=NOW)
    assert returns["status"] == "WITHHELD" and returns["rows"] == [] and returns["reason_ko"] == "미확인(대사 미검증)"
    missing = dict(perf)
    del missing["reconciliation"]
    assert build_three_returns(missing, market="KR", now=NOW)["status"] == "WITHHELD"
    for good in ("OK", "WARNING", "warning"):
        perf["reconciliation"] = {"reconciliation_status": good}
        assert build_three_returns(perf, market="KR", now=NOW)["status"] == "OK"


def test_journal_never_emits_real_fill_quantities_prices_or_amounts():
    import re as _re

    block = journal(
        [fill(D1, quantity=123, price=10_234), fill(D2, side="SELL", quantity=77, price=11_321)],
        {D1: [report_row()], D2: [report_row("AAA", "HOLD")]},
        performance=performance(SERIES),
    )
    forbidden = _re.compile(r"_krw|_usd|amount|value|cash|(?<!re)balance|notional|quantity", _re.I)

    def walk(value, path="$"):
        if isinstance(value, dict):
            for key, item in value.items():
                assert not forbidden.search(str(key)), f"{path}.{key}"
                assert not (key in {"price", "quantity", "currency"}), f"{path}.{key}"
                walk(item, f"{path}.{key}")
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, f"{path}[{index}]")

    walk(block)
    text = json.dumps(block, ensure_ascii=False)
    for secret in ("10234", "11321", "123,", '"quantity"'):
        assert secret not in text
    line = block["journal"][0]
    assert set(line) == {"date", "ticker", "display_name", "side", "report", "match", "match_ko", "adherence", "rationale_ko"}
    assert line["report"]["stop_price"] == 9_000 and line["report"]["target_price"] == 12_000  # plan reference from the report
    assert block["returns"]["rows"][-1]["actual_return"] == 0.0302  # returns are fractions
