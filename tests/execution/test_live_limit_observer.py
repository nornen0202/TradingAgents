"""Offline tests for the observe-only live-limit observer (R10)."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution import live_limit_observer as obs
from tradingagents.execution.live_guardrails import LiveRiskLimits
from tests.execution.test_prism_vts_candidate_path import NormalCli, follow, lane_files, read

@pytest.fixture(autouse=True)
def fresh_run_cache():
    obs.reset_run_cache()
    yield
    obs.reset_run_cache()


NOW = datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc)
SNAPSHOT_AT = NOW - timedelta(minutes=30)
LIMITS = dict(satellite_cap_usd="1000", satellite_cap_krw="1000000", max_trade_risk_pct="1",
              max_daily_loss_pct="3", max_drawdown_pct="-10", max_daily_new_buys=2,
              allowed_markets=["US"], max_symbol_weight_pct="30", effective_at="2026-12-01T00:00:00+00:00")
NAV_KRW, FX = 14_000_000, 1400  # NAV 10,000 USD: far above the cap, so the cap is the risk base.
AMOUNT_NEEDLES = ("14000000", "1400.0", "10000", "1000000")


def limits(**changes):
    values = {key: value for key, value in {**LIMITS, **changes}.items() if key != "effective_at"}
    return LiveRiskLimits(**values)


def view(**changes):
    return {"observed_at": SNAPSHOT_AT, "nav_krw": NAV_KRW, "fx_krw_per_usd": FX, "positions": {},
            "daily_new_buys": 0, **changes}


def candidate(**changes):
    return {"market": "US", "ticker": "AAPL", "source": "shadow", "baseline_id": "run-1",
            "entry_price": 100, "stop_price": 95, "quantity": 1, "quantity_basis": "candidate", **changes}


def evaluate(cand=None, lim=None, account=None):
    return obs.evaluate_candidate(lim if lim is not None else limits(), account or view(), cand or candidate(), NOW)


def test_pass_and_stale_flag_are_reported_separately():
    row = evaluate()
    assert row["would_pass"] is True and row["decision_status"] == "ALLOW" and row["reason_codes"] == []
    assert row["binding_limit"] is None and row["quantity"] == 1 and 0 < row["risk_pct_of_cap"] <= 1
    assert row["snapshot_age_seconds"] == 1800 and row["stale_for_live"] is True  # 30 min > 120 s
    fresh = evaluate(account=view(observed_at=NOW - timedelta(seconds=30)))
    assert fresh["would_pass"] is True and fresh["stale_for_live"] is False and fresh["snapshot_age_seconds"] == 30


def test_trade_risk_limit_resizes_and_is_not_a_pass():
    row = evaluate(candidate(quantity=5))
    assert row["would_pass"] is False and row["resized"] is True and row["decision_status"] == "RESIZE"
    assert "TRADE_RISK_LIMIT" in row["reason_codes"] and row["binding_limit"] == "TRADE_RISK_LIMIT"
    assert 0 < row["suggested_quantity"] < 5 and row["quantity"] == 5


def test_symbol_weight_limit_is_reported():
    row = evaluate(candidate(quantity=4, stop_price=99.9), lim=limits(max_trade_risk_pct="50"))
    assert row["would_pass"] is False and "SYMBOL_WEIGHT_LIMIT" in row["reason_codes"], row


def test_daily_new_buys_blocks():
    row = evaluate(account=view(daily_new_buys=2))
    assert row["would_pass"] is False and row["decision_status"] == "BLOCK"
    assert row["reason_codes"] == ["DAILY_BUY_LIMIT"] and row["binding_limit"] == "DAILY_BUY_LIMIT"


def test_market_not_allowed_needs_no_sizing_or_account():
    row = obs.evaluate_candidate(limits(), None, candidate(market="KR", ticker="005930.KS", stop_price=None), NOW)
    assert row["would_pass"] is False and row["reason_codes"] == ["MARKET_NOT_ALLOWED"]
    assert row["binding_limit"] == "MARKET_NOT_ALLOWED"
    full = obs.evaluate_candidate(limits(), view(), candidate(market="KR", ticker="005930.KS"), NOW)
    assert full["would_pass"] is False and full["reason_codes"] == ["MARKET_NOT_ALLOWED"]


def test_missing_stop_and_sizing_and_account_are_unknown_never_guessed():
    assert evaluate(candidate(stop_price=None))["reason_codes"] == ["STOP_UNAVAILABLE"]
    assert evaluate(candidate(stop_price=None))["would_pass"] is None
    no_size = candidate(quantity=None, slot_fraction=None, max_slots=None, quantity_basis="slot_fraction_of_cap")
    assert evaluate(no_size)["reason_codes"] == ["SIZING_UNAVAILABLE"]
    none = obs.evaluate_candidate(limits(), None, candidate(), NOW)
    assert none["would_pass"] is None and none["reason_codes"] == ["ACCOUNT_STATE_UNAVAILABLE"]
    no_fx = evaluate(account=view(fx_krw_per_usd=None))
    assert no_fx["would_pass"] is None and no_fx["reason_codes"] == ["ACCOUNT_STATE_UNAVAILABLE"]
    future = evaluate(account=view(observed_at=NOW + timedelta(seconds=1)))
    assert future["would_pass"] is None


def test_slot_fraction_sizing_uses_cap_and_slots():
    row = evaluate(candidate(quantity=None, slot_fraction=1.0, max_slots=10, quantity_basis="slot_fraction_of_cap"))
    assert row["quantity"] == 1 and row["quantity_basis"] == "slot_fraction_of_cap"  # 1000/10/100
    tiny = evaluate(candidate(quantity=None, slot_fraction=0.5, max_slots=10, entry_price=100))
    assert tiny["reason_codes"] == ["SIZING_UNAVAILABLE"]


@pytest.mark.parametrize("bad", [None, LiveRiskLimits(), limits(max_trade_risk_pct="abc"), limits(satellite_cap_usd=None)])
def test_missing_or_invalid_limits_are_unavailable(bad):
    row = obs.evaluate_candidate(bad, view(), candidate(), NOW)
    assert row["would_pass"] is None and row["reason_codes"][0] == "LIVE_LIMITS_UNAVAILABLE"


def test_limits_file_loader_missing_invalid_future_and_float(tmp_path):
    path = tmp_path / "live-limits.json"
    assert obs.load_limits(path, NOW) is None
    path.write_text("{broken", encoding="utf-8")
    assert obs.load_limits(path, NOW) is None
    atomic_write_json(path, {**LIMITS, "effective_at": "2026-12-11T00:00:00+00:00"})
    assert obs.load_limits(path, NOW) is None  # Not yet effective.
    atomic_write_json(path, {**LIMITS, "effective_at": None})
    assert obs.load_limits(path, NOW) is None
    before = path.read_bytes()
    atomic_write_json(path, {**LIMITS, "max_trade_risk_pct": 0.5})
    assert obs.load_limits(path, NOW).max_trade_risk_pct == "0.5"
    atomic_write_json(path, LIMITS)
    loaded = obs.load_limits(path, NOW)
    assert loaded.allowed_markets == ["US"] and path.read_bytes() != before
    assert evaluate(lim=loaded)["would_pass"] is True


def walk(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk(item, f"{path}[{index}]")
    else:
        yield path, value


def test_records_carry_no_amounts():
    allowed_numeric = {".quantity", ".suggested_quantity", ".risk_pct_of_cap", ".snapshot_age_seconds"}
    rows = [evaluate(), evaluate(candidate(quantity=5)), evaluate(account=view(daily_new_buys=2)),
            evaluate(candidate(stop_price=None)), obs.evaluate_candidate(limits(), None, candidate(), NOW)]
    for row in rows:
        text = json.dumps(row)
        assert not any(needle in text for needle in AMOUNT_NEEDLES), text
        for path, value in walk(row):
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                assert path in allowed_numeric, path
        assert not [key for key in row if any(part in key for part in ("krw", "usd", "cash", "nav", "equity", "balance"))]


def test_recording_is_atomic_deduplicated_bounded_and_under_the_lane(tmp_path, monkeypatch):
    lane = tmp_path / "autotrader"
    row = evaluate()
    assert obs.record(lane, "US", [row, row]) == 2
    day = lane / "live-limit-observations" / "us" / "2026-12-10.jsonl"
    assert [json.loads(line) for line in day.read_text(encoding="utf-8").splitlines()] == [row, row]
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()) == [
        "autotrader/live-limit-observations/us/2026-12-10.jsonl", "autotrader/live-limit-observations/us/2026-12-10.lock"]
    monkeypatch.setattr(obs, "MAX_FILE_BYTES", day.stat().st_size + 10)
    assert obs.record(lane, "US", [row]) == 0  # Full file: dropped, never truncated or rotated over.
    assert len(day.read_text(encoding="utf-8").splitlines()) == 2


def make_state(tmp_path, *, limits_doc=LIMITS):
    state = tmp_path / "state"
    atomic_write_json(state / "autotrader" / "live-limits.json", limits_doc)
    receipt = {"schema": "tradingagents.prism-vts-candidates/v1", "mode": "kis_vts", "market": "US",
               "real_orders_enabled": False, "baseline_id": "base-1", "produced_at": NOW.isoformat(),
               "entry_expires_at": (NOW + timedelta(hours=4)).isoformat(),
               "entries": {"MSFT": {"reference_price": 100, "stop_loss": 95, "slot_fraction": 1.0,
                                    "requires_native_price": False},
                           "NVDA": {"reference_price": None, "stop_loss": None, "slot_fraction": None,
                                    "requires_native_price": True}}}
    atomic_write_json(state / "autotrader" / "us-vts-candidates.json", receipt)
    return state


def test_observe_tick_records_vts_candidates_once_and_summarizes(tmp_path):
    state, lane = make_state(tmp_path), tmp_path / "state" / "autotrader"
    kwargs = dict(archive=tmp_path / "archive", lane=lane, market="US", now=NOW, production={"blockers": []}, max_slots=10)
    assert obs.observe_tick(**kwargs, locate_account_run=None) == 2
    assert obs.observe_tick(**kwargs, locate_account_run=None) == 0  # Same verdicts: no duplicate rows.
    rows = obs.read_records(lane / "live-limit-observations/us/2026-12-10.jsonl")
    assert [(r["ticker"], r["would_pass"], r["reason_codes"]) for r in rows] == [
        ("MSFT", None, ["ACCOUNT_STATE_UNAVAILABLE"]), ("NVDA", None, ["STOP_UNAVAILABLE"])]
    assert all(r["source"] == "vts_follow" and r["baseline_id"] == "base-1" for r in rows)
    summary = obs.summarize(state)["markets"]
    assert summary["US"]["unknown"] == 2 and summary["US"]["pass"] == 0 and summary["US"]["date"] == "2026-12-10"
    assert ["ACCOUNT_STATE_UNAVAILABLE", 1] in [list(item) for item in summary["US"]["top_reasons"]]
    assert obs.summarize(state, "2026-01-01")["markets"] == {}
    done = subprocess.run([sys.executable, "-m", "tradingagents.execution.live_limit_observer", "summary",
                           "--state-dir", str(state)], capture_output=True, text=True, check=True, timeout=60)
    assert json.loads(done.stdout)["markets"]["US"]["candidates"] == 2


def test_observe_tick_with_account_counts_new_buys_and_reads_shadow_ledger(tmp_path, monkeypatch):
    state, lane = make_state(tmp_path), tmp_path / "state" / "autotrader"
    receipt_path = lane / "us-vts-candidates.json"
    receipt = read(receipt_path)
    receipt["entries"] = {f"T{i}": {"reference_price": 100, "stop_loss": 95, "slot_fraction": 1.0} for i in range(3)}
    atomic_write_json(receipt_path, receipt)
    monkeypatch.setattr(obs, "account_view_from_archive", lambda *args: view(observed_at=NOW - timedelta(seconds=10)))
    rows = obs.observe_tick(archive=tmp_path / "a", lane=lane, market="US", now=NOW, production={"blockers": []},
                            max_slots=10, locate_account_run=lambda: tmp_path / "run")
    written = obs.read_records(lane / "live-limit-observations/us/2026-12-10.jsonl")
    assert rows == 3
    assert [(r["ticker"], r["would_pass"], r["reason_codes"]) for r in written] == [
        ("T0", True, []), ("T1", True, []), ("T2", False, ["DAILY_BUY_LIMIT"])]
    assert all(r["stale_for_live"] is False for r in written)


@pytest.mark.parametrize("production", [{"blockers": ["KILL_SWITCH_ACTIVE"]}, {"blockers": ["PRISM_FOLLOW_LIVE_POLICY_REFUSED"]}])
def test_blocked_production_and_absent_limits_record_nothing(tmp_path, production):
    state, lane = make_state(tmp_path), tmp_path / "state" / "autotrader"
    kwargs = dict(archive=tmp_path, lane=lane, market="US", now=NOW, max_slots=10, locate_account_run=None)
    assert obs.observe_tick(production=production, **kwargs) == 0
    (lane / "live-limits.json").unlink()
    assert obs.observe_tick(production={"blockers": []}, **kwargs) == 0
    assert not (lane / "live-limit-observations").exists()


def test_failing_evaluator_never_propagates(tmp_path, monkeypatch):
    state, lane = make_state(tmp_path), tmp_path / "state" / "autotrader"

    def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(obs, "evaluate_new_entry", broken)
    monkeypatch.setattr(obs, "account_view_from_archive", lambda *args: view())
    written = obs.observe_tick(archive=tmp_path, lane=lane, market="US", now=NOW, production={"blockers": []},
                               max_slots=10, locate_account_run=lambda: tmp_path)
    rows = obs.read_records(lane / "live-limit-observations/us/2026-12-10.jsonl")
    assert written == 2 and rows[0]["reason_codes"] == ["OBSERVER_ERROR"] and rows[0]["would_pass"] is None
    monkeypatch.setattr(obs, "evaluate_candidate", broken)
    (lane / "live-limit-observations/us/2026-12-10.jsonl").unlink()
    assert obs.observe_tick(archive=tmp_path, lane=lane, market="US", now=NOW, production={"blockers": []},
                            max_slots=10, locate_account_run=lambda: tmp_path) == 2
    monkeypatch.setattr(obs, "_vts_candidates", broken)
    assert obs.observe_tick(archive=tmp_path, lane=lane, market="US", now=NOW, production={}, max_slots=10) == 0


def test_shadow_ledger_entries_are_read_only(tmp_path):
    import sqlite3
    archive = tmp_path / "archive"
    db = archive / "paper" / "autotrader.sqlite"
    db.parent.mkdir(parents=True)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE autotrader_positions (market TEXT, ticker TEXT, mode TEXT, quantity INTEGER, "
                     "buy_price REAL, stop_loss REAL, source_run_id TEXT, opened_at TEXT)")
        conn.executemany("INSERT INTO autotrader_positions VALUES (?,?,?,?,?,?,?,?)", [
            ("US", "AAPL", "shadow", 3, 100.0, 95.0, "run-9", NOW.isoformat()),
            ("US", "OLD", "shadow", 3, 100.0, 95.0, "run-8", (NOW - timedelta(days=3)).isoformat()),
            ("US", "VTS", "kis_vts", 3, 100.0, 95.0, "run-7", NOW.isoformat()),
            ("KR", "005930.KS", "shadow", 3, 100.0, 95.0, "run-6", NOW.isoformat())])
    before = db.read_bytes()
    found = obs._shadow_candidates(archive, "US", NOW)
    assert [(c["ticker"], c["quantity"], c["entry_price"], c["stop_price"]) for c in found] == [("AAPL", 3, 100.0, 95.0)]
    assert db.read_bytes() == before and obs._shadow_candidates(tmp_path / "none", "US", NOW) == []


def test_module_has_no_order_capable_imports():
    code = ("import sys, tradingagents.execution.live_limit_observer as m\n"
            "bad = [n for n in sys.modules if n.startswith('tradingagents.execution.') and n.rsplit('.', 1)[1] in "
            "{'kis_demo','kis_demo_us','kis_paper','kis_paper_us','paper_runtime','demo_runtime','prism_autotrader',"
            "'broker_adapter','prism_candidate_runtime','kis_strategy_limits','kis_live_readiness'}]\n"
            "bad += [n for n in ('requests','tradingagents.portfolio.kis') if n in sys.modules]\n"
            "assert not bad, bad")
    root = str(Path(__file__).parents[2])
    subprocess.run([sys.executable, "-c", code], check=True, timeout=60, cwd=root,
                   env={**os.environ, "PYTHONPATH": root})


def test_determinism():
    assert json.dumps(evaluate(), sort_keys=True) == json.dumps(evaluate(), sort_keys=True)


# ----------------------------------------------------------------------------- integration (VTS fixtures)
def live_doc(now):
    return {**LIMITS, "allowed_markets": ["US"], "effective_at": (now - timedelta(days=1)).isoformat()}


def run_variant(root, monkeypatch, market, mode):
    monkeypatch.undo()
    cli = NormalCli(root / mode, monkeypatch, market)
    follow(cli)
    if mode != "off":
        atomic_write_json(cli.lane / "live-limits.json", live_doc(cli.h.now))
    if mode == "failing":
        monkeypatch.setattr(obs, "evaluate_candidate", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    cli.source("production-full", action="WAIT")
    result = cli.run("strategy-kis")
    return cli, result


@pytest.mark.parametrize("market", ["KR", "US"])
def test_tick_outputs_are_byte_identical_with_observer_on_off_and_failing(tmp_path, monkeypatch, market):
    outputs = {}
    for mode in ("off", "on", "failing"):
        cli, result = run_variant(tmp_path, monkeypatch, market, mode)
        outputs[mode] = (
            json.dumps(result, sort_keys=True),
            json.dumps(read(cli.h.archive / "paper/kis-strategy-runtime.json"), sort_keys=True),
            json.dumps(read(cli.receipt), sort_keys=True), json.dumps(cli.h.orders, sort_keys=True, default=str),
            json.dumps(cli.prepared_at_wire, sort_keys=True), cli.lane_policy.read_bytes(),
            (cli.lane / "live-limits.json").read_bytes() if mode != "off" else b"",
        )
        files = lane_files(cli)
        if mode == "off":
            assert not any(name.startswith("live-limit-observations") for name in files)
        elif mode == "on":
            observed = [name for name in files if name.startswith("live-limit-observations/") and name.endswith(".jsonl")]
            assert len(observed) == 1 and observed[0].startswith(f"live-limit-observations/{market.lower()}/")
            rows = obs.read_records(cli.lane / observed[0])
            assert rows and all(r["source"] == "vts_follow" and r["would_pass"] is not True for r in rows), rows
            assert not any(n in (cli.lane / observed[0]).read_text(encoding="utf-8") for n in ("krw", "usd", "cash"))
            if market == "KR":
                assert rows[0]["reason_codes"] == ["MARKET_NOT_ALLOWED"] and rows[0]["would_pass"] is False, rows
            else:  # No archived real-account snapshot in the fixture, and a slot below one share at the cap.
                assert rows[0]["would_pass"] is None and rows[0]["reason_codes"][0] in (
                    "ACCOUNT_STATE_UNAVAILABLE", "SIZING_UNAVAILABLE"), rows
    assert outputs["off"][:6] == outputs["on"][:6] == outputs["failing"][:6]
    assert outputs["on"][6] == outputs["failing"][6]


def test_account_view_reads_the_archived_snapshot_the_trade_plan_reads(tmp_path):
    from tradingagents.execution.paper_runtime import _latest_source
    archive, run_id = tmp_path / "archive", "20261210T140000_us"
    run = archive / "runs" / "2026" / run_id
    started, finished = NOW - timedelta(minutes=40), NOW - timedelta(minutes=20)
    snapshot = {"snapshot_id": "snap-1", "as_of": SNAPSHOT_AT.isoformat(), "snapshot_health": "VALID", "currency": "KRW",
                "account_value_krw": NAV_KRW, "available_cash_krw": 1, "buying_power_krw": 1, "settled_cash_krw": 1,
                "constraints": {"min_cash_buffer_krw": 0}, "pending_orders": [], "warnings": [],
                "positions": [{"canonical_ticker": "HELD", "quantity": 2, "available_qty": 2}],
                "cash_diagnostics": {"fx_quote": {
                    "rate": FX, "observed_at": SNAPSHOT_AT.isoformat(), "base_currency": "USD", "quote_currency": "KRW",
                    "source": "kis.inquire_present_balance.output2.frst_bltn_exrt"}}}
    atomic_write_json(run / "portfolio-private/account_snapshot.json", snapshot)
    atomic_write_json(run / "run.json", {
        "run_id": run_id, "settings": {"market": "us"}, "status": "success", "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "portfolio": {"status": "success", "artifacts": {"account_snapshot_json": "portfolio-private/account_snapshot.json"},
                      "private_coverage_snapshot": {"holding_set_complete": True, "snapshot_id": "snap-1",
                                                    "as_of": SNAPSHOT_AT.isoformat(), "canonical_holding_tickers": ["HELD"]}}})
    located = _latest_source(archive, "us", NOW, required_artifacts=("portfolio-private/account_snapshot.json",))
    assert located == run
    found = obs.account_view_from_archive(archive, located, "US", NOW)
    assert found["observed_at"] == SNAPSHOT_AT and found["positions"] == {"HELD": 2}
    assert evaluate(account=found)["would_pass"] is True
    lane = tmp_path / "state" / "autotrader"
    atomic_write_json(lane / "live-limits.json", LIMITS)
    atomic_write_json(lane / "us-vts-candidates.json", read(make_state(tmp_path / "x") / "autotrader/us-vts-candidates.json"))
    assert obs.observe_tick(archive=archive, lane=lane, market="US", now=NOW, production={"blockers": []},
                            max_slots=10, locate_account_run=lambda: located) == 2
    rows = obs.read_records(lane / "live-limit-observations/us/2026-12-10.jsonl")
    assert (rows[0]["ticker"], rows[0]["would_pass"], rows[0]["stale_for_live"]) == ("MSFT", True, True)
    assert not any(n in json.dumps(rows) for n in AMOUNT_NEEDLES)
    assert obs.account_view_from_archive(archive, tmp_path / "missing", "US", NOW) is None


# ------------------------------------------------------------------------------- review fixes (R10 round 2)
def tick(lane, tickers, account, now, monkeypatch, *, quantity=1):
    receipt_path = lane / "us-vts-candidates.json"
    receipt = read(receipt_path)
    receipt["produced_at"] = now.isoformat()
    receipt["entries"] = {t: {"reference_price": 100, "stop_loss": 95, "slot_fraction": 1.0} for t in tickers}
    atomic_write_json(receipt_path, receipt)
    monkeypatch.setattr(obs, "account_view_from_archive", lambda *args: account)
    return obs.observe_tick(archive=lane, lane=lane, market="US", now=now, production={"blockers": []},
                            max_slots=10, locate_account_run=lambda: lane)


def test_earlier_pass_is_not_erased_by_a_later_unknown_row(tmp_path, monkeypatch):
    make_state(tmp_path)
    lane = tmp_path / "state" / "autotrader"
    day = lane / "live-limit-observations/us/2026-12-10.jsonl"
    fresh = lambda at: view(observed_at=at - timedelta(seconds=10))  # noqa: E731
    tick(lane, ["T0", "T1", "T2"], fresh(NOW), NOW, monkeypatch)
    rows = {r["ticker"]: r for r in obs.read_records(day)}
    assert [rows[t]["would_pass"] for t in ("T0", "T1", "T2")] == [True, True, False]
    assert rows["T2"]["reason_codes"] == ["DAILY_BUY_LIMIT"]
    later = NOW + timedelta(minutes=5)
    tick(lane, ["T0", "T1", "T2"], None, later, monkeypatch)  # No account view: every verdict is null.
    assert [r["would_pass"] for r in obs.read_records(day)[-3:]] == [None, None, None]
    last = later + timedelta(minutes=5)
    tick(lane, ["T2", "T3"], fresh(last), last, monkeypatch)
    final = obs.read_records(day)[-2:]
    assert [(r["ticker"], r["would_pass"], r["reason_codes"]) for r in final] == [
        ("T2", False, ["DAILY_BUY_LIMIT"]), ("T3", False, ["DAILY_BUY_LIMIT"])]


def test_summary_separates_fresh_and_stale_passes(tmp_path):
    lane = tmp_path / "state" / "autotrader"
    rows = [evaluate(candidate(ticker="A"), account=view(observed_at=NOW - timedelta(seconds=30))),
            evaluate(candidate(ticker="B")), evaluate(candidate(ticker="C", quantity=5)),
            obs.evaluate_candidate(limits(), None, candidate(ticker="D"), NOW)]
    assert obs.record(lane, "US", rows) == 4
    summary = obs.summarize(tmp_path / "state")
    market = summary["markets"]["US"]
    assert (market["pass"], market["pass_fresh"], market["pass_stale"]) == (2, 1, 1)
    assert (market["resize"], market["unknown"], market["blocked"]) == (1, 1, 0)
    assert market["stale_for_live_count"] == 2 == summary["stale_for_live_count"]
    assert "stale_for_live" in summary["note"] and "not a statement" in summary["note"]


def test_staleness_compares_the_exact_age():
    just_over = evaluate(account=view(observed_at=NOW - timedelta(seconds=120.5)))
    assert just_over["stale_for_live"] is True and just_over["snapshot_age_seconds"] == 120.5
    assert evaluate(account=view(observed_at=NOW - timedelta(seconds=120)))["stale_for_live"] is False
    assert evaluate(account=view(observed_at=NOW - timedelta(seconds=119.9)))["stale_for_live"] is False


def test_float_age_and_buffer_fields_load_safely(tmp_path):
    path = tmp_path / "live-limits.json"
    atomic_write_json(path, {**LIMITS, "max_snapshot_age_seconds": 120.0, "max_equity_age_seconds": 300.0,
                             "stop_buffer_pct_us": 0.5, "stop_buffer_pct_kr": 0.3})
    loaded = obs.load_limits(path, NOW)
    assert loaded.max_snapshot_age_seconds == 120 and type(loaded.max_snapshot_age_seconds) is int
    assert loaded.max_equity_age_seconds == 300 and loaded.stop_buffer_pct_us == "0.5" and loaded.stop_buffer_pct_kr == "0.3"
    assert evaluate(lim=loaded)["would_pass"] is True
    for bad in (120.5, -1.0, 0.0, float("nan"), float("inf"), -5):
        path.write_text(json.dumps({**LIMITS, "max_snapshot_age_seconds": bad}), encoding="utf-8")
        row = evaluate(lim=obs.load_limits(path, NOW))
        assert row["would_pass"] is None and row["reason_codes"][:2] == ["LIVE_LIMITS_UNAVAILABLE", "INVALID_LIMITS"], (bad, row)
    path.write_text(json.dumps({**LIMITS, "stop_buffer_pct_us": float("nan")}), encoding="utf-8")
    assert evaluate(lim=obs.load_limits(path, NOW))["would_pass"] is None


def test_market_shortcut_runs_only_after_limits_are_validated():
    kr = candidate(market="KR", ticker="005930.KS")
    for broken in (limits(satellite_cap_usd=None), limits(max_trade_risk_pct=None), limits(max_daily_new_buys=None),
                   limits(max_drawdown_pct=None), limits(satellite_cap_usd="0")):
        row = obs.evaluate_candidate(broken, view(), kr, NOW)
        assert row["would_pass"] is None and row["reason_codes"] == ["LIVE_LIMITS_UNAVAILABLE"], row
    assert obs.evaluate_candidate(limits(), view(), kr, NOW)["reason_codes"] == ["MARKET_NOT_ALLOWED"]


def test_candidate_cap_spans_both_sources(tmp_path, monkeypatch):
    make_state(tmp_path)
    lane = tmp_path / "state" / "autotrader"
    monkeypatch.setattr(obs, "_vts_candidates", lambda *a: [candidate(ticker=f"V{i:02d}", source="vts_follow") for i in range(40)])
    monkeypatch.setattr(obs, "_shadow_candidates", lambda *a: [candidate(ticker=f"S{i:02d}") for i in range(40)])
    written = obs.observe_tick(archive=tmp_path, lane=lane, market="US", now=NOW, production={"blockers": []})
    assert written == obs.MAX_CANDIDATES == 50


def test_account_run_scan_is_cached_bounded_and_skipped_without_candidates(tmp_path, monkeypatch):
    make_state(tmp_path)
    lane = tmp_path / "state" / "autotrader"
    calls = []

    def locate():
        calls.append(1)
        raise RuntimeError("scan failed")  # Failures are cached too and never raise.

    clock = [1000.0]
    monkeypatch.setattr(obs.time, "monotonic", lambda: clock[0])
    kwargs = dict(archive=tmp_path, lane=lane, market="US", production={"blockers": []}, max_slots=10, locate_account_run=locate)
    assert obs.observe_tick(now=NOW, **kwargs) == 2 and len(calls) == 1
    clock[0] += 60
    obs.observe_tick(now=NOW + timedelta(seconds=1), **kwargs)
    assert len(calls) == 1  # Inside the TTL: no second scan.
    clock[0] += 61
    obs.observe_tick(now=NOW + timedelta(seconds=2), **kwargs)
    assert len(calls) == 2
    obs.reset_run_cache()
    atomic_write_json(lane / "us-vts-candidates.json", {**read(lane / "us-vts-candidates.json"), "entries": {}})
    assert obs.observe_tick(now=NOW + timedelta(seconds=3), **kwargs) == 0 and len(calls) == 2  # No candidates: no scan.
    (lane / "live-limits.json").unlink()
    obs.reset_run_cache()
    obs.observe_tick(now=NOW, **kwargs)
    assert len(calls) == 2  # No limits file: nothing runs at all.


def test_observer_is_wired_through_one_lazy_observe_only_path():
    import ast
    root = Path(__file__).resolve().parents[2]
    tree = ast.parse((root / "tradingagents/execution/demo_runtime.py").read_text(encoding="utf-8"))
    top_level = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert not [n for n in top_level if "live_limit_observer" in ast.dump(n) or "live_guardrails" in ast.dump(n)]
    hook = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_observe_live_limits")
    inner = [n for n in ast.walk(hook) if isinstance(n, ast.ImportFrom) and "live_limit_observer" in ast.dump(n)]
    assert len(inner) == 1
    importers = set()
    for source in (root / "tradingagents").rglob("*.py"):
        text = source.read_text(encoding="utf-8")
        if "live_guardrails" not in text or source.name == "live_guardrails.py":
            continue
        for node in ast.walk(ast.parse(text)):
            names = [getattr(node, "module", None), *(a.name for a in getattr(node, "names", []))] if isinstance(
                node, (ast.Import, ast.ImportFrom)) else []
            if any(name and "live_guardrails" in name.split(".") for name in names):
                importers.add(source.relative_to(root).as_posix())
    assert importers == {"tradingagents/execution/autotrading_readiness.py", "tradingagents/execution/live_limit_observer.py"}
