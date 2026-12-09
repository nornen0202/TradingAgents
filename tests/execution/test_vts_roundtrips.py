"""VTS round-trip aggregator: fixture ledgers only; no network, no operating state."""
from datetime import timedelta
import hashlib
import json
import re
import socket
import sqlite3

import pytest

from tradingagents.execution import demo_runtime as runtime
from tradingagents.execution import strategy_settlement, vts_roundtrips as rt
from tests.execution.test_demo_runtime import Harness

AMOUNT_KEY = re.compile(r"(_krw|_usd|amount|balance|nav|cash)", re.I)
D1, D2, D3, D4 = (f"2026-12-{day:02d}T10:00:00+09:00" for day in (10, 11, 14, 15))
AS_OF = "2026-12-16T09:00:00+09:00"


def make_ledger(tmp_path, market="KR"):
    """An empty ledger with the real writers' schema (journal, paper, strategy, settlement tables)."""
    h = Harness(tmp_path / "schema", market)
    path = tmp_path / "state" / "kis-strategy" / rt.LEDGER_NAMES[market]
    path.parent.mkdir(parents=True, exist_ok=True)
    with h.factory(market, path, lambda: h.now, (h.ticker,), h.credentials.scope()) as broker:
        runtime.initialize(broker.db)
        strategy_settlement._initialize(broker.db)
    return path


def add_order(path, oid, ticker, side, prepared, limit, observations=(), *, qty=1, request="ACKNOWLEDGED",
              state="PREPARED", evidence=None):
    """observations: (observed_at, cumulative_filled, cumulative_notional_or_None, status)."""
    terms = {"ticker": ticker[:6], "side": side, "quantity": qty, "limit_price": limit}
    with sqlite3.connect(path) as db:
        db.execute("INSERT INTO strategy_attempts VALUES (?,?,?,?,?,?)",
                   (oid, ticker, "run-1", prepared, json.dumps(terms, sort_keys=True), state))
        if request:
            db.execute("INSERT INTO requests VALUES (?,?,?,?,?)", (oid, "fp", request, "{}", prepared))
        for observed, filled, notional, status in observations:
            payload = {"filled_qty": filled, "fill_notional": notional, "status": status,
                       "remaining_qty": qty - filled, "observed_at": observed, "ingested_at": observed}
            db.execute("INSERT INTO paper_observations VALUES (?,?,?)", (oid, observed, json.dumps(payload, sort_keys=True)))
        if evidence is not None:
            db.execute("INSERT INTO strategy_source_evidence VALUES (?,?)", (oid, json.dumps(evidence, sort_keys=True)))


def filled(at, notional, qty=1):
    return [(at, qty, notional, "FILLED")]


def report(tmp_path, **kwargs):
    return rt.build_report(tmp_path / "state", as_of=AS_OF, **kwargs)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def keys(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from keys(item)
    elif isinstance(value, list):
        for item in value:
            yield from keys(item)


def test_fifo_pairs_oldest_buy_first_and_leaves_the_other_ticker_open(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b-a", "005930.KS", "BUY", D1, 70000, filled(D1, 69990))
    add_order(ledger, "b-b", "005930.KS", "BUY", D2, 70500, filled(D2, 70500))
    add_order(ledger, "b-c", "000660.KS", "BUY", D2, 190000, filled(D2, 190000))
    add_order(ledger, "s-x", "005930.KS", "SELL", D3, 71000, filled(D3, 71100))
    add_order(ledger, "s-y", "005930.KS", "SELL", D4, 70000, filled(D4, 70200))
    result = report(tmp_path)
    first, second = result["round_trips"]
    assert (first["entry_order"], first["exit_order"]) == ("b-a", "s-x")
    assert (second["entry_order"], second["exit_order"]) == ("b-b", "s-y")
    assert first["holding_days"] == 4 and second["holding_days"] == 4
    assert first["gross_pnl_pct"] == pytest.approx((71100 / 69990 - 1) * 100, abs=1e-4)
    assert first["slippage_vs_limit_bps"]["entry"] == pytest.approx(-1.43, abs=0.01)
    assert first["slippage_vs_limit_bps"]["exit"] == pytest.approx(-14.08, abs=0.01)
    assert first["slippage_vs_limit_bps"]["total"] == pytest.approx(-15.51, abs=0.01)
    assert second["gross_pnl_pct"] == pytest.approx((70200 / 70500 - 1) * 100, abs=1e-4)
    assert result["counts"]["completed_round_trips"] == 2 and result["counts"]["open_lots"] == 1
    assert result["open_lots"][0]["ticker"] == "000660.KS" and result["open_lots"][0]["held_days"] == 5
    assert result["aggregates"]["hit_rate_gross"] == {"n": 2, "hit_rate_pct": 50.0}
    assert result["progress"]["progress_pct"] == 10.0


def test_partial_fills_become_separate_one_share_lots_with_incremental_prices(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b-2", "005930.KS", "BUY", D1, 100,
              [("2026-12-10T10:00:00+09:00", 1, 100, "PARTIAL"), ("2026-12-11T10:00:00+09:00", 2, 202, "FILLED")], qty=2)
    add_order(ledger, "s-2", "005930.KS", "SELL", D3, 100, filled(D3, 220, qty=2), qty=2)
    trips = report(tmp_path)["round_trips"]
    assert len(trips) == 2
    # unit prices 100 and 102 (incremental notional 202 - 100) against a unit exit price of 110
    assert [t["gross_pnl_pct"] for t in trips] == pytest.approx([10.0, (110 / 102 - 1) * 100], abs=1e-4)
    assert [t["holding_days"] for t in trips] == [4, 3]


def test_open_lot_unfilled_and_rejected_orders_are_counted_not_paired(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "held", "005930.KS", "BUY", D1, 70000, filled(D1, 70000))
    add_order(ledger, "rej", "000660.KS", "BUY", D2, 190000, request="REJECTED")
    add_order(ledger, "ns", "000660.KS", "BUY", D2, 190000, request="NOT_SENT", state="NOT_SENT")
    add_order(ledger, "blk", "035420.KS", "BUY", D2, 190000, request=None, state="BLOCKED")
    add_order(ledger, "cxl", "035720.KS", "BUY", D3, 50000, [(D3, 0, 0, "CANCELLED")])
    result = report(tmp_path)
    assert result["counts"]["completed_round_trips"] == 0 and result["round_trips"] == []
    assert result["counts"]["open_lots"] == 1
    assert result["counts"]["unfilled_status_distribution"] == {"BLOCKED": 1, "CANCELLED": 1, "NOT_SENT": 1, "REJECTED": 1}
    assert result["progress"]["estimated_completion_date"] == rt.UNKNOWN


def test_sell_without_a_buy_is_an_orphan_and_never_a_round_trip(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "s", "005930.KS", "SELL", D1, 70000, filled(D1, 70000))
    result = report(tmp_path)
    assert result["counts"]["orphan_sell_units"] == 1 and result["round_trips"] == []


def test_missing_evidence_is_reported_as_unknown_never_invented(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b", "005930.KS", "BUY", D1, 70000, filled(D1, 70000))
    add_order(ledger, "s", "005930.KS", "SELL", D3, 71000, [(D3, 1, None, "FILLED")], evidence={"decision_now": "EXIT_NOW"})
    add_order(ledger, "b2", "000660.KS", "BUY", D1, 190000, filled(D1, 190000))
    add_order(ledger, "s2", "000660.KS", "SELL", D3, 190000, filled(D3, 190000),
              evidence={"decision_now": "EXIT_NOW"}, request="ACKNOWLEDGED")
    trip = next(t for t in report(tmp_path)["round_trips"] if t["ticker"] == "005930.KS")
    assert trip["gross_pnl_pct"] == rt.UNKNOWN and trip["net_pnl_pct"] == rt.UNKNOWN
    assert trip["slippage_vs_reference_bps"] == {"entry": rt.UNKNOWN, "exit": rt.UNKNOWN, "total": rt.UNKNOWN}
    assert trip["slippage_vs_limit_bps"]["exit"] == rt.UNKNOWN
    assert trip["exit_reason"] == "other"
    other = next(t for t in report(tmp_path)["round_trips"] if t["ticker"] == "000660.KS")
    assert other["net_pnl_pct"] == rt.UNKNOWN and other["gross_pnl_pct"] == 0
    stats = report(tmp_path)["aggregates"]["slippage_vs_reference_bps_total"]
    assert stats == {"n": 0, "median": rt.UNKNOWN, "mean": rt.UNKNOWN}


def test_reference_price_and_reviewed_costs_are_used_only_when_stored(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b", "005930.KS", "BUY", D1, 70000, filled(D1, 70100),
              evidence={"prism_candidate": {"reference_price": 70000}})
    add_order(ledger, "s", "005930.KS", "SELL", D3, 71000, filled(D3, 71000),
              evidence={"decision_now": "STOP_LOSS_NOW", "signal": {"signal_price": 71000}})
    document = {"fills": [{"commission": 10.0, "tax": 0.0, "fx_cost": 0.0, "other_cost": 0.0},
                          ]}
    with sqlite3.connect(ledger) as db:
        db.execute("INSERT INTO strategy_settlements VALUES (?,?,?,?,?)", ("r1", "b", None, D3, json.dumps(document)))
        db.execute("INSERT INTO strategy_settlements VALUES (?,?,?,?,?)", ("r2", "s", None, D3, json.dumps(document)))
    trip = report(tmp_path)["round_trips"][0]
    assert trip["slippage_vs_reference_bps"]["entry"] == pytest.approx(14.29, abs=0.01)
    assert trip["slippage_vs_reference_bps"]["exit"] == 0 and trip["exit_reason"] == "stop"
    gross = (71000 / 70100 - 1) * 100
    assert trip["net_pnl_pct"] == pytest.approx(gross - 20 / 70100 * 100, abs=1e-4)


def test_exit_reason_classification_and_source_tags(tmp_path):
    assert rt.classify_exit_reason("손절가 도달 (1.00)") == "stop"
    assert rt.classify_exit_reason("AI 리스크 청산 (STOP_LOSS)") == "stop"
    assert rt.classify_exit_reason("목표가 달성 (1.00)") == "target"
    assert rt.classify_exit_reason("주도주 고점 대비 -10.0% 트레일링 청산") == "runner"
    assert rt.classify_exit_reason("30일 보유 손실 시간청산 (-1.00%)") == "time"
    assert rt.classify_exit_reason("") == "other"
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b", "005930.KS", "BUY", D1, 70000, filled(D1, 70000))
    add_order(ledger, "strategy-prism-exit-v1:KR:005930.KS:abc", "005930.KS", "SELL", D3, 70000, filled(D3, 70000),
              evidence={"decision_now": "EXIT_NOW"})
    trip = report(tmp_path)["round_trips"][0]
    assert (trip["exit_reason"], trip["exit_source"]) == (rt.UNKNOWN, "prism_risk_exit")


def test_estimate_needs_three_completions_then_extrapolates_the_observed_rate(tmp_path):
    ledger = make_ledger(tmp_path)
    for i in range(3):
        day = 10 + i
        add_order(ledger, f"b{i}", "005930.KS", "BUY", f"2026-12-{day:02d}T10:00:00+09:00", 100,
                  filled(f"2026-12-{day:02d}T10:00:00+09:00", 100))
        add_order(ledger, f"s{i}", "005930.KS", "SELL", f"2026-12-{day:02d}T11:00:00+09:00", 100,
                  filled(f"2026-12-{day:02d}T11:00:00+09:00", 101))
    progress = report(tmp_path)["progress"]
    assert progress["completed"] == 3 and progress["progress_pct"] == 15.0
    # 3 completions over 5.96 days; 17 more at that rate
    assert progress["estimated_completion_date"] != rt.UNKNOWN
    assert "단순 추정" in progress["estimate_basis"]


def test_report_is_deterministic_and_contains_no_amount_keys(tmp_path):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b", "005930.KS", "BUY", D1, 70000, filled(D1, 70000))
    add_order(ledger, "s", "005930.KS", "SELL", D3, 71000, filled(D3, 71000))
    first, second = report(tmp_path), report(tmp_path)
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert rt.render_markdown(first) == rt.render_markdown(second)
    assert not [key for key in keys(first) if AMOUNT_KEY.search(key)]
    text = json.dumps(first, ensure_ascii=False) + rt.render_markdown(first)
    assert "70000" not in text and "71000" not in text  # no raw prices or order amounts leave the module


def test_ledgers_are_opened_read_only_and_stay_byte_identical(tmp_path, monkeypatch):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b", "005930.KS", "BUY", D1, 70000, filled(D1, 70000))
    before = (sha(ledger), ledger.stat().st_mtime_ns, sorted(p.name for p in ledger.parent.iterdir()))
    opened = []
    original = sqlite3.connect

    def spy(target, *args, **kwargs):
        opened.append((str(target), kwargs.get("uri")))
        return original(target, *args, **kwargs)

    monkeypatch.setattr(rt.sqlite3, "connect", spy)
    report(tmp_path)
    assert opened and all(uri is True and target.endswith("?mode=ro") for target, uri in opened)
    monkeypatch.undo()
    db = rt.open_readonly(ledger)
    try:
        with pytest.raises(sqlite3.OperationalError):
            db.execute("INSERT INTO paper_observations VALUES ('x','y','z')")
    finally:
        db.close()
    after = (sha(ledger), ledger.stat().st_mtime_ns, sorted(p.name for p in ledger.parent.iterdir()))
    assert after == before  # no journal/wal side files either


def test_missing_ledgers_are_reported_without_creating_files(tmp_path):
    (tmp_path / "state" / "kis-strategy").mkdir(parents=True)
    result = report(tmp_path)
    assert result["ledgers"]["KR"]["status"] == "원장 없음" and result["counts"]["attempts"] == 0
    assert list((tmp_path / "state" / "kis-strategy").iterdir()) == []


def test_no_network_is_used(tmp_path, monkeypatch):
    ledger = make_ledger(tmp_path)
    add_order(ledger, "b", "005930.KS", "BUY", D1, 70000, filled(D1, 70000))

    def blocked(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    assert report(tmp_path)["counts"]["open_lots"] == 1


@pytest.mark.parametrize("market", ["KR", "US"])
def test_real_writer_round_trip_is_aggregated_through_the_cli(tmp_path, market, capsys):
    h = Harness(tmp_path, market)
    assert h.tick()["orders"][0]["status"] == "ACKNOWLEDGED"
    h.now += timedelta(seconds=20)
    h.fill(amount=h.price - 1)
    assert h.tick()["orders"][0]["status"] == "FILLED"
    h.now += timedelta(seconds=20)
    h.source("fixture-2", action="EXIT_NOW", qty=5)
    h.tick()
    h.now += timedelta(seconds=20)
    h.fill("2", amount=h.price + 2)
    assert h.tick()["owned"][h.ticker] == 0
    state = tmp_path / "operating-state"
    (state / "kis-strategy").mkdir(parents=True)
    ledger = h.root / rt.LEDGER_NAMES[market]
    target = state / "kis-strategy" / rt.LEDGER_NAMES[market]
    target.write_bytes(ledger.read_bytes())
    digest = sha(target)
    out = tmp_path / "report-out"
    assert rt.main(["--state-dir", str(state), "--out-dir", str(out), "--as-of", AS_OF]) == 0
    document = json.loads((out / "vts_roundtrips.json").read_text(encoding="utf-8"))
    (trip,) = document["round_trips"]
    assert (trip["market"], trip["ticker"]) == (market, h.ticker)
    assert trip["gross_pnl_pct"] == pytest.approx(((h.price + 2) / (h.price - 1) - 1) * 100, abs=1e-3)
    assert trip["exit_reason"] == rt.UNKNOWN and trip["net_pnl_pct"] == rt.UNKNOWN
    assert document["counts"]["completed_round_trips"] == 1 and document["counts"]["open_lots"] == 0
    assert "라운드트립" in (out / "vts_roundtrips.md").read_text(encoding="utf-8")
    assert sha(target) == digest
    assert rt.main(["--state-dir", str(state), "--as-of", AS_OF]) == 0
    assert "VTS 라운드트립 집계" in capsys.readouterr().out


def test_cli_refuses_output_inside_archive_or_state(tmp_path):
    state = tmp_path / "state"
    (state / "kis-strategy").mkdir(parents=True)
    for bad in (tmp_path / "archive" / "x", state / "reports"):
        with pytest.raises(SystemExit):
            rt.main(["--state-dir", str(state), "--out-dir", str(bad), "--as-of", AS_OF])
        assert not bad.exists()
    assert rt.main(["--state-dir", str(state), "--as-of", "2026-12-16T09:00:00"]) == 2  # naive clock rejected
