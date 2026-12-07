from contextlib import closing
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3

import pytest

from tradingagents.execution.autotrader_replay import Bar, _benchmark_summary
from tradingagents.execution.autotrading_readiness import build_readiness_report, main
from tradingagents.execution.prism_autotrader import initialize_autotrader_db


START = "2026-11-16"
MIDDLE = "2026-11-17"
END = "2026-11-18"
AS_OF = f"{END}T17:00:00+09:00"
POLICY_HASH = "a" * 64
NEXT_POLICY_HASH = "b" * 64


def _at(day, hour):
    return f"{day}T{hour}:00:00+09:00"


def _json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def _policy(workspace, policy_hash=POLICY_HASH):
    return _json(workspace / "runtime" / "autotrader" / "enabled.json", {
        "enabled": True,
        "mode": "shadow",
        "live_orders_confirmed": False,
        "season_started_at": _at(START, "08"),
        "policy_hash": policy_hash,
    })


def _policy_history(workspace, *changes):
    return _json(workspace / "runtime" / "autotrader" / "policy-history.json", {"changes": [
        {"effective_at": instant, "policy_hash": policy_hash, "market": market}
        for instant, policy_hash, market in changes
    ]})


def _snapshot(db, day, nav, *, observed_at=None, exposure=0.10, market="KR", mode="shadow"):
    positions_value = nav * exposure
    db.execute(
        "INSERT INTO autotrader_equity_curve (market, mode, session_date, observed_at, nav, cash, "
        "positions_value, return_pct, open_slots) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (market, mode, day, _at(day, "16") if observed_at is None else observed_at,
         nav, nav - positions_value, positions_value, (nav / 1000.0 - 1.0) * 100.0, int(exposure > 0)),
    )


def _trade(db, ticker, opened_at, closed_at, pnl, *, market="KR", mode="shadow", reason="TARGET"):
    db.execute(
        "INSERT INTO autotrader_trades (market, mode, ticker, opened_at, closed_at, quantity, buy_price, "
        "sell_price, fee_and_tax, net_pnl, return_pct, slot_fraction, holding_days, exit_reason) "
        "VALUES (?, ?, ?, ?, ?, 1, 50, ?, 0, ?, ?, 1, 1, ?)",
        (market, mode, ticker, opened_at, closed_at, 50 + pnl, pnl, pnl / 50 * 100, reason),
    )


def _replay_trade(ticker, opened_at, closed_at, net_pnl):
    return {"ticker": ticker, "opened_at": opened_at, "closed_at": closed_at, "net_pnl": net_pnl}


def _replay(workspace, *, trades=None, start=START, end=END, index_return=-1.0, coverage=85.0):
    if trades is None:
        trades = [
            _replay_trade("005930", _at(START, "09"), _at(MIDDLE, "15"), 10),
            _replay_trade("000660", _at(MIDDLE, "09"), _at(END, "15"), -2),
        ]
    return _json(workspace / "minute-replay.json", {
        "schema": "tradingagents.autotrader-replay/v1",
        "market": "KR",
        "period": {"start": start, "end": end},
        "initial_capital": 1000.0,
        # The shape C3 (minute replay) writes: a class name and a 0-1 ratio inside minute_coverage.
        "evidence_class": "MINUTE_REPLAY_RESEARCH_ONLY",
        "minute_coverage": {
            "expected_checks": 1000, "covered_checks": None if coverage is None else round(coverage * 10),
            "ratio": None if coverage is None else coverage / 100,
            "checks_with_completed_bar": None if coverage is None else round(coverage * 10),
            "checks_with_next_open": None if coverage is None else round(coverage * 10),
            "ticker_sessions": 4, "daily_fallback_ticker_sessions": 0,
        },
        "closed_trades": len(trades),
        "trades": trades,
        "benchmark": {
            "ticker": "069500.KS", "total_return_pct": index_return, "max_drawdown_pct": -20.0,
            "comparable": True,
            "coverage": {"requested_sessions": 3, "priced_sessions": 3,
                         "first_priced": start, "last_priced": end, "missing_endpoint": None},
        },
        "experiment_manifest": {
            "code_revision": "1" * 40,
            "policy_sha256": POLICY_HASH,
        },
    })


def _signal(workspace, *, as_of=AS_OF, verdict="PASS", market="KR"):
    return _json(workspace / "signal_alpha.json", {
        "schema": "tradingagents.signal-alpha/v1",
        "parameters": {"market": market, "as_of": as_of},
        "gate": {"verdict": verdict},
    })


def _report(workspace, **inputs):
    # Fixtures reconcile two closes; the 20-close minimum has its own test.
    inputs.setdefault("min_reconciled_trades", 1)
    return build_readiness_report(
        market="KR", archive=workspace / "archive", runtime=workspace / "runtime", as_of=AS_OF, **inputs,
    )


def _ledger_path(workspace):
    return workspace / "archive" / "paper" / "autotrader.sqlite"


@pytest.fixture
def workspace(tmp_path):
    ledger = _ledger_path(tmp_path)
    initialize_autotrader_db(ledger)
    with closing(sqlite3.connect(ledger)) as db, db:
        db.execute(
            "UPDATE autotrader_accounts SET initial_capital=1000, cash=7000, started_at=?, updated_at=? "
            "WHERE market='KR'", (_at(START, "08"), _at(END, "18")),
        )
        _snapshot(db, START, 1000)
        _snapshot(db, MIDDLE, 1010)
        _snapshot(db, END, 1008)
        _trade(db, "005930", _at(START, "09"), _at(MIDDLE, "15"), 10)
        _trade(db, "000660", _at(MIDDLE, "09"), _at(END, "15"), -2, reason="STOP_LOSS")
        _trade(db, "035420", _at(START, "09"), _at(MIDDLE, "15"), 50, mode="kis_vts")
        _trade(db, "AAPL", _at(START, "23"), _at(MIDDLE, "23"), 50, market="US")
    _policy(tmp_path)
    _policy_history(tmp_path, (_at(START, "08"), POLICY_HASH, "KR"))
    return tmp_path


@pytest.fixture
def complete_trade_evidence():
    def fields(row):
        ticker = row["ticker"]
        return {"original_decision_id": f"decision-{ticker}", "intent_id": f"intent-{ticker}", "side": "BUY",
                "fill_price_evidence": {
                    "entry": {"source": "FIXTURE", "observed_at": row["opened_at"]},
                    "exit": {"source": "FIXTURE", "observed_at": row["closed_at"]},
                },
                "fee": 0, "tax": 0, "slippage": 0, "fee_and_tax": 0,
                "quantity": 1, "buy_price": 50, "sell_price": 50 + row["net_pnl"],
                "exit_reason": "TARGET" if ticker == "005930" else "STOP_LOSS"}

    def replay(workspace, **options):
        with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
            db.row_factory = sqlite3.Row
            for row in db.execute("SELECT * FROM autotrader_trades WHERE market='KR' AND mode='shadow'").fetchall():
                receipt = fields(row)
                db.execute(
                    "UPDATE autotrader_trades SET reconcile_key=?, original_decision_id=?, "
                    "intent_id=?, price_evidence=?, fee=0, tax=0, slippage=0 WHERE id=?",
                    (receipt["intent_id"], receipt["original_decision_id"], f"sell-{row['id']}",
                     json.dumps(receipt["fill_price_evidence"]), row["id"]),
                )
        path = _replay(workspace, **options)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["trades"] = [{**row, **fields(row)} for row in data["trades"]]
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    return replay


@pytest.mark.parametrize("field, value", [("quantity", 2), ("buy_price", 51), ("exit_reason", "DIFFERENT")])
def test_reconciliation_fails_for_trade_detail_mismatch(workspace, complete_trade_evidence, field, value):
    replay = complete_trade_evidence(workspace)
    data = json.loads(replay.read_text(encoding="utf-8"))
    data["trades"][0][field] = value
    _json(replay, data)
    gate = _report(workspace, replay_paths=(replay,))["gates"]["0"]
    assert gate["status"] == "FAIL"
    assert gate["actual"]["replays"][0]["reconciliation"]["detail"]["mismatch_counts"] == {field: 1}


@pytest.mark.parametrize("legacy_schema", [False, True])
def test_reconciliation_leaves_legacy_evidence_unknown(workspace, complete_trade_evidence, legacy_schema):
    replay = complete_trade_evidence(workspace)
    fields = ("reconcile_key", "original_decision_id", "price_evidence", "fee", "tax", "slippage")
    path = _ledger_path(workspace)
    with closing(sqlite3.connect(path)) as db, db:
        if legacy_schema:
            for field in fields:
                db.execute(f"ALTER TABLE autotrader_trades DROP COLUMN {field}")
        else:
            assignments = ", ".join(f"{field}=NULL" for field in fields)
            db.execute(f"UPDATE autotrader_trades SET {assignments} WHERE ticker='005930'")
    before = sha256(path.read_bytes()).hexdigest()
    gate = _report(workspace, replay_paths=(replay,))["gates"]["0"]
    assert sha256(path.read_bytes()).hexdigest() == before
    assert gate["status"] == "UNKNOWN"
    counts = gate["actual"]["replays"][0]["reconciliation"]["detail"]["counts"]
    assert counts == ({"DETAIL_NOT_AVAILABLE": 2} if legacy_schema else {"MATCH": 1, "DETAIL_NOT_AVAILABLE": 1})


@pytest.mark.parametrize("observed_at", [None, "bad-date", _at(MIDDLE, "16")])
def test_reconciliation_requires_dated_price_evidence(workspace, complete_trade_evidence, observed_at):
    replay = complete_trade_evidence(workspace)
    data = json.loads(replay.read_text(encoding="utf-8"))
    data["trades"][0]["fill_price_evidence"]["exit"]["observed_at"] = observed_at
    _json(replay, data)
    gate = _report(workspace, replay_paths=(replay,))["gates"]["0"]
    assert gate["status"] == "UNKNOWN"
    counts = gate["actual"]["replays"][0]["reconciliation"]["detail"]["counts"]
    assert counts == {"MATCH": 1, "DETAIL_NOT_AVAILABLE": 1}


@pytest.mark.parametrize("ticker, second_pnl, expected_matches, expected_rate, expected_status", [
    ("000660", -2, 2, 100, "PASS"),
    ("035420", -2, 1, 100 / 3, "FAIL"),
    ("000660", 3, 2, 100, "PASS"),
    ("000660", 4, 2, 100, "FAIL"),
])
def test_reconciliation_compares_entry_sessions_and_monthly_pnl(
    workspace, ticker, second_pnl, expected_matches, expected_rate, expected_status,
):
    replay = _replay(workspace, trades=[
        _replay_trade("005930", "2026-11-15T17:00:00-08:00", _at(MIDDLE, "14"), 10),
        _replay_trade(ticker, _at(MIDDLE, "10"), _at(END, "14"), second_pnl),
    ])
    report = _report(workspace, replay_paths=(replay,))
    gate = report["gates"]["0"]
    reconciliation = gate["actual"]["replays"][0]["reconciliation"]

    assert reconciliation["status"] == expected_status
    assert reconciliation["matched_trades"] == expected_matches
    assert reconciliation["match_rate_pct"] == pytest.approx(expected_rate)
    if expected_matches == 1:
        assert reconciliation["shadow_only"] == [{"ticker": "000660", "entry_session_date": MIDDLE, "count": 1}]
        assert reconciliation["replay_only"] == [{"ticker": "035420", "entry_session_date": MIDDLE, "count": 1}]
    else:
        assert reconciliation["shadow_only"] == reconciliation["replay_only"] == []
    expected_gap = (-2 - second_pnl) / 10
    assert reconciliation["period_pnl_difference_pct_points"] == pytest.approx(expected_gap)
    assert reconciliation["monthly_pnl_difference_pct_points"]["2026-11"] == pytest.approx(expected_gap)


@pytest.mark.parametrize("coverage, expected_status", [(80.0, "PASS"), (79.9, "FAIL"), (None, "UNKNOWN")])
def test_measurement_checks_minute_coverage_at_threshold(workspace, coverage, expected_status):
    gate = _report(workspace, replay_paths=(_replay(workspace, coverage=coverage),))["gates"]["0"]

    assert gate["actual"]["replays"][0]["minute"]["status"] == expected_status
    assert gate["criteria"]["min_minute_coverage_pct"] == 80.0
    reported = gate["actual"]["replays"][0]["minute"]["minute_coverage_pct"]
    assert reported == (pytest.approx(coverage) if coverage is not None else None)


@pytest.mark.parametrize("evidence_class, drop_coverage, expected_status, expected_reason", [
    # C3 labels a replay below 80% (or with no expected checks) MINUTE_PARTIAL_RESEARCH_ONLY.
    ("MINUTE_PARTIAL_RESEARCH_ONLY", False, "FAIL", "PARTIAL_MINUTE_REPLAY"),
    # A daily-bar replay has no minute_coverage block at all.
    ("DAILY_BAR_APPROXIMATION_RESEARCH_ONLY", True, "NOT_AVAILABLE", "MINUTE_REPLAY_NOT_AVAILABLE"),
])
def test_replay_evidence_class_decides_the_minute_check(
    workspace, evidence_class, drop_coverage, expected_status, expected_reason,
):
    path = _replay(workspace)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["evidence_class"] = evidence_class
    if drop_coverage:
        data.pop("minute_coverage")
    path.write_text(json.dumps(data), encoding="utf-8")

    minute = _report(workspace, replay_paths=(path,))["gates"]["0"]["actual"]["replays"][0]["minute"]

    assert (minute["status"], minute["reason"]) == (expected_status, expected_reason)
    assert minute["evidence_class"] == evidence_class


def test_policy_change_restarts_shadow_season_and_ignores_later_or_other_market_changes(workspace):
    _policy(workspace, NEXT_POLICY_HASH)
    reset_at = _at(MIDDLE, "08")
    _policy_history(workspace,
                    (_at(START, "08"), POLICY_HASH, "KR"),
                    (reset_at, NEXT_POLICY_HASH, "KR"),
                    (_at(END, "08"), NEXT_POLICY_HASH, "KR"),
                    (_at(END, "09"), "c" * 64, "US"),
                    (_at(END, "18"), "d" * 64, "KR"))

    gate = _report(workspace)["gates"]["2"]
    actual = gate["actual"]
    assert datetime.fromisoformat(actual["effective_season_started_at"]) == datetime.fromisoformat(reset_at)
    assert actual["sessions"] == 2
    assert actual["closed_trades"] == 1
    assert actual["promotion"]["measured"]["stop_exit_share_pct"] == 100.0
    assert actual["estimated_63_sessions_date"] == "2027-02-18"


def test_absent_signal_audit_blocks_gate_1_but_later_gates_still_report(workspace, complete_trade_evidence):
    report = _report(workspace, replay_paths=(complete_trade_evidence(workspace),))

    assert report["gates"]["0"]["status"] == "PASS"
    assert report["gates"]["1"]["status"] == "NOT_AVAILABLE"
    assert report["verdict"] == "BLOCKED_BY_GATE_1"
    assert report["gates"]["2"]["actual"]["sessions"] == 3
    assert report["gates"]["3"]["status"] == "NOT_AVAILABLE"
    assert report["gates"]["3"]["actual"]["receipt_status"] == "NOT_STARTED"
    assert report["gates"]["4"]["status"] == "NOT_AVAILABLE"
    assert "LIMITS_NOT_SET" in report["gates"]["4"]["reasons"]
    blockers = report["gates"]["2"]["actual"]["promotion"]["blockers"]
    assert "SIGNAL_AUDIT_NOT_AVAILABLE" in {blocker["code"] for blocker in blockers}


def test_readiness_opens_ledger_readonly_and_attempts_no_sqlite_mutations(workspace, monkeypatch):
    ledger = _ledger_path(workspace)
    original_files = {path.name: path.read_bytes() for path in ledger.parent.iterdir()}
    original_connect = sqlite3.connect
    opened = []
    mutations = []
    mutating_actions = {
        sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE,
        sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_CREATE_TEMP_INDEX,
        sqlite3.SQLITE_CREATE_TEMP_TABLE, sqlite3.SQLITE_CREATE_TEMP_TRIGGER, sqlite3.SQLITE_CREATE_TEMP_VIEW,
        sqlite3.SQLITE_CREATE_TRIGGER, sqlite3.SQLITE_CREATE_VIEW, sqlite3.SQLITE_CREATE_VTABLE,
        sqlite3.SQLITE_DROP_INDEX, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_DROP_TEMP_INDEX,
        sqlite3.SQLITE_DROP_TEMP_TABLE, sqlite3.SQLITE_DROP_TEMP_TRIGGER, sqlite3.SQLITE_DROP_TEMP_VIEW,
        sqlite3.SQLITE_DROP_TRIGGER, sqlite3.SQLITE_DROP_VIEW, sqlite3.SQLITE_DROP_VTABLE,
        sqlite3.SQLITE_ALTER_TABLE, sqlite3.SQLITE_REINDEX, sqlite3.SQLITE_ANALYZE, sqlite3.SQLITE_ATTACH,
    }

    def authorize(action, name, value, database, source):
        if action in mutating_actions:
            mutations.append((action, name))
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    def monitored_connect(database, *args, **kwargs):
        opened.append(str(database))
        assert kwargs.get("uri") is True
        assert str(database).partition("?")[0] == ledger.as_uri()
        assert "mode=ro" in str(database).partition("?")[2].split("&")
        db = original_connect(database, *args, **kwargs)
        db.set_authorizer(authorize)
        return db

    monkeypatch.setattr(sqlite3, "connect", monitored_connect)
    report = _report(workspace, replay_paths=(_replay(workspace),))

    assert opened
    assert mutations == []
    assert report["gates"]["2"]["actual"]["closed_trades"] == 2
    assert {path.name: path.read_bytes() for path in ledger.parent.iterdir()} == original_files


@pytest.mark.parametrize("suffix", ["-wal", "-journal"])
def test_ledger_with_a_pending_wal_or_journal_is_held_not_passed(workspace, suffix):
    # Immutable reads skip the WAL and any rollback journal, so a ledger with one next to it may be missing
    # committed or in-flight rows. The report must hold the judgment instead of computing from a partial copy.
    ledger = _ledger_path(workspace)
    sidecar = ledger.with_name(ledger.name + suffix)
    sidecar.write_bytes(b"pending bytes")
    original_files = {path.name: path.read_bytes() for path in ledger.parent.iterdir()}

    report = _report(workspace, replay_paths=(_replay(workspace),))

    assert report["gates"]["2"]["status"] == "UNKNOWN"
    assert "LEDGER_WRITE_PENDING" in report["gates"]["2"]["reasons"]
    assert report["gates"]["0"]["status"] == "UNKNOWN"
    assert "LEDGER_WRITE_PENDING" in report["gates"]["0"]["reasons"]
    assert report["verdict"] != "PASS"
    assert {path.name: path.read_bytes() for path in ledger.parent.iterdir()} == original_files


@pytest.mark.parametrize("suffix", ["-wal", "-journal"])
def test_an_empty_wal_or_journal_does_not_block_a_complete_ledger(workspace, suffix):
    ledger = _ledger_path(workspace)
    ledger.with_name(ledger.name + suffix).write_bytes(b"")

    report = _report(workspace, replay_paths=(_replay(workspace),))

    assert report["gates"]["2"]["actual"]["closed_trades"] == 2
    assert "LEDGER_WRITE_PENDING" not in report["gates"]["2"]["reasons"]


def test_falling_benchmark_cash_lane_fails_gate_2_for_exposure_adjusted_excess(workspace, complete_trade_evidence):
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        db.execute("DELETE FROM autotrader_equity_curve")
        _snapshot(db, START, 1000, exposure=0.05)
        _snapshot(db, MIDDLE, 990, exposure=0.05)
        _snapshot(db, END, 980, exposure=0.05)
    criteria = _json(workspace / "criteria.json", {
        "min_sessions": 3,
        "min_closed_trades": 2,
        "min_total_return_pct": -3.0,
        "require_exposure_adjusted_drawdown": False,
    })
    report = _report(workspace, criteria_path=criteria, replay_paths=(complete_trade_evidence(workspace, index_return=-20.0),),
                     signal_audit_path=_signal(workspace))

    gate = report["gates"]["2"]
    assert gate["status"] == "FAIL"
    assert report["verdict"] == "BLOCKED_BY_GATE_2"
    measured = gate["actual"]["promotion"]["measured"]
    assert measured["total_return_pct"] == pytest.approx(-2.0)
    assert measured["average_exposure_pct"] == pytest.approx(5.0)
    assert measured["excess_return_pct"] == pytest.approx(18.0)
    assert measured["exposure_adjusted_excess_pct"] == pytest.approx(-1.0)
    assert [row["code"] for row in gate["actual"]["promotion"]["blockers"]] == ["EXPOSURE_ADJUSTED_EXCESS_TOO_LOW"]


def test_weekend_ledger_rows_do_not_hide_the_previous_session_nav(workspace):
    # The shadow ledger writes a row on every tick, including weekends. The starting NAV is the preceding
    # exchange session's row (Friday), so a later Saturday row must not make it unverifiable.
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        db.execute("UPDATE autotrader_accounts SET started_at=? WHERE market='KR'", (_at("2026-11-02", "08"),))
        _snapshot(db, "2026-11-13", 1000, observed_at=_at("2026-11-13", "16"))
        _snapshot(db, "2026-11-14", 1003, observed_at=_at("2026-11-14", "05"))
    report = _report(workspace, replay_paths=(_replay(workspace),))

    forward = report["gates"]["2"]
    assert "SHADOW_STARTING_NAV_UNVERIFIED" not in forward["reasons"]
    assert forward["actual"]["sessions"] == 3
    assert forward["actual"]["promotion"]["measured"]["total_return_pct"] == pytest.approx(0.8)  # 1008 / 1000
    assert "RECONCILIATION_PNL_UNVERIFIED" not in report["gates"]["0"]["actual"]["replays"][0]["reconciliation"]["reasons"]


def test_missing_ledger_leaves_the_ledger_gates_not_available(workspace):
    # Point at an archive without a ledger instead of deleting the file: Windows keeps the fixture's handle open.
    report = build_readiness_report(
        market="KR", archive=workspace / "archive-without-ledger", runtime=workspace / "runtime", as_of=AS_OF,
        replay_paths=(_replay(workspace),),
    )

    assert report["gates"]["2"]["status"] == "NOT_AVAILABLE"
    assert "LEDGER_NOT_AVAILABLE" in report["gates"]["2"]["reasons"]
    assert report["gates"]["0"]["status"] != "PASS"
    assert report["gates"]["0"]["actual"]["replays"][0]["reconciliation"]["reasons"] == ["LEDGER_NOT_AVAILABLE"]
    assert report["verdict"] != "PASS"


@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_missing_or_corrupt_policy_file_leaves_gate_2_unverified(workspace, damage):
    policy = workspace / "runtime" / "autotrader" / "enabled.json"
    if damage == "missing":
        policy.unlink()
    else:
        policy.write_text("{not json", encoding="utf-8")
    report = _report(workspace, replay_paths=(_replay(workspace),))

    assert report["gates"]["2"]["status"] in {"NOT_AVAILABLE", "UNKNOWN"}
    assert "SEASON_START_UNVERIFIED" in report["gates"]["2"]["reasons"]
    assert report["verdict"] != "PASS"


def test_no_trades_on_either_side_leaves_the_match_rate_unconfirmed(workspace):
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        db.execute("DELETE FROM autotrader_trades WHERE market='KR' AND mode='shadow'")
    report = _report(workspace, replay_paths=(_replay(workspace, trades=[]),))

    reconciled = report["gates"]["0"]["actual"]["replays"][0]["reconciliation"]
    assert reconciled["match_rate_pct"] is None
    assert reconciled["status"] == "UNKNOWN"
    assert "TRADE_MATCH_EVIDENCE_INCOMPLETE" in reconciled["reasons"]
    assert report["gates"]["0"]["status"] != "PASS"


def test_corrupt_signal_audit_and_replay_files_are_not_evidence(workspace):
    signal = workspace / "signal_alpha.json"
    signal.write_text("{broken", encoding="utf-8")
    replay = workspace / "minute-replay.json"
    replay.write_text("[1, 2", encoding="utf-8")
    report = _report(workspace, replay_paths=(replay,), signal_audit_path=signal)

    assert report["gates"]["1"]["status"] in {"UNKNOWN", "NOT_AVAILABLE"}
    assert report["gates"]["0"]["status"] != "PASS"
    assert report["gates"]["2"]["status"] != "PASS"
    assert report["verdict"] != "PASS"


@pytest.mark.parametrize("replayed, expected_rate, expected_status", [(9, 90.0, "PASS"), (8, 80.0, "FAIL")])
def test_match_rate_threshold_is_exactly_ninety_percent(workspace, replayed, expected_rate, expected_status):
    tickers = [f"1000{index:02d}" for index in range(10)]
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        db.execute("DELETE FROM autotrader_trades WHERE market='KR' AND mode='shadow'")
        for ticker in tickers:
            _trade(db, ticker, _at(MIDDLE, "09"), _at(END, "15"), 0.5)
    replay = _replay(workspace, trades=[
        _replay_trade(ticker, _at(MIDDLE, "10"), _at(END, "14"), 0.5) for ticker in tickers[:replayed]
    ])
    report = _report(workspace, replay_paths=(replay,))

    reconciled = report["gates"]["0"]["actual"]["replays"][0]["reconciliation"]
    assert reconciled["match_rate_pct"] == pytest.approx(expected_rate)
    assert reconciled["status"] == expected_status


def test_us_report_uses_us_rows_only(workspace):
    report = build_readiness_report(
        market="US", archive=workspace / "archive", runtime=workspace / "runtime", as_of=AS_OF,
    )

    assert report["market"] == "US"
    assert report["gates"]["2"]["status"] != "PASS"
    assert report["verdict"] != "PASS"
    assert not {"005930", "000660"} & set(re.findall(r"\d{6}", json.dumps(report)))


def test_evidence_after_as_of_is_excluded_from_shadow_and_reconciliation(workspace):
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        # The first date is in range but the observation instant is after the cutoff.
        db.execute("UPDATE autotrader_equity_curve SET observed_at=?, nav=1030 WHERE market='KR' AND session_date=?",
                   (_at(END, "18"), END))
        _snapshot(db, "2026-11-19", 1050)
        _trade(db, "035420", _at(MIDDLE, "09"), _at(END, "18"), 30)
        _trade(db, "051910", _at(END, "09"), _at("2026-11-19", "15"), 30)
    replay = _replay(workspace, trades=[
        _replay_trade("005930", _at(START, "10"), _at(MIDDLE, "14"), 10),
        _replay_trade("000660", _at(MIDDLE, "10"), _at(END, "14"), -2),
        _replay_trade("066570", _at(MIDDLE, "10"), _at(END, "18"), 500),
    ])
    report = _report(workspace, replay_paths=(replay,),
                     signal_audit_path=_signal(workspace, as_of=_at(END, "18")))

    assert report["gates"]["1"]["status"] != "PASS"
    forward = report["gates"]["2"]["actual"]
    assert forward["sessions"] == 2
    assert forward["closed_trades"] == 2
    assert forward["promotion"]["measured"]["total_return_pct"] == pytest.approx(1.0)
    reconciled = report["gates"]["0"]["actual"]["replays"][0]["reconciliation"]
    assert reconciled["matched_trades"] == 2
    assert reconciled["shadow_only"] == reconciled["replay_only"] == []
    assert reconciled["period_pnl_difference_pct_points"] == 0.0


@pytest.mark.parametrize("bad_instant", ["", "2026-02-30T12:00:00+09:00", "2026-11-17T12:00:00"])
def test_unverifiable_sqlite_dates_do_not_supply_season_or_trade_evidence(workspace, bad_instant):
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        db.execute("UPDATE autotrader_equity_curve SET observed_at=? WHERE market='KR' AND session_date=?",
                   (bad_instant, MIDDLE))
        _trade(db, "035420", _at(MIDDLE, "09"), bad_instant, 1000)
        _trade(db, "051910", bad_instant, _at(END, "15"), 1000)
    report = _report(workspace, replay_paths=(_replay(workspace),))

    assert report["gates"]["2"]["actual"]["sessions"] == 2
    assert report["gates"]["2"]["actual"]["closed_trades"] == 2
    reconciled = report["gates"]["0"]["actual"]["replays"][0]["reconciliation"]
    assert reconciled["matched_trades"] == 2
    assert reconciled["shadow_only"] == []
    assert reconciled["shadow_invalid_trades"] == 2
    assert reconciled["period_pnl_difference_pct_points"] is None


@pytest.mark.parametrize("replay_end", [None, "2026-11-31", "2026-11-19"])
def test_unverifiable_or_future_replay_period_cannot_supply_gate_0_evidence(workspace, replay_end):
    replay = _replay(workspace, end=replay_end)
    report = _report(workspace, replay_paths=(replay,))

    assert report["gates"]["0"]["status"] == "UNKNOWN"
    assert report["verdict"] == "BLOCKED_BY_GATE_0"
    assert "reconciliation" not in report["gates"]["0"]["actual"]["replays"][0]


@pytest.mark.parametrize("vts_unknown, limits_after_cutoff, expected_verdict", [
    (False, False, "PASS"),
    (True, False, "BLOCKED_BY_GATE_3"),
    (False, True, "BLOCKED_BY_GATE_4"),
])
def test_vts_and_live_limits_are_reported_from_dated_evidence(
    workspace, vts_unknown, limits_after_cutoff, expected_verdict, complete_trade_evidence,
):
    def leg(side, hour, status="FILLED"):
        return {"side": side, "ticker": "005930", "quantity": 1, "filled_quantity": 1,
                "remaining_quantity": 0, "status": status, "source": "KIS_DEMO_BROKER_REPORT",
                "observed_at": _at(END, hour), "ingested_at": _at(END, hour)}

    checked_at = _at(END, "16")
    vts = {"status": "VERIFIED", "checked_at": checked_at, "strategy_performance": False,
           "legs": [leg("BUY", "10"), leg("SELL", "11")]}
    if vts_unknown:
        vts.update(status="ATTENTION", blocker="ORDER_UNKNOWN", legs=[leg("BUY", "10", "UNKNOWN")])
    _json(workspace / "archive" / "paper" / "kis-roundtrip-validation.json", {
        "mode": "KIS_DEMO_ROUNDTRIP", "campaign_id": "fixture-roundtrip", "real_orders_enabled": False,
        "checked_at": checked_at, "markets": {"KR": vts},
    })
    limits = _json(workspace / "limits.json", {
        "effective_at": _at(END, "18" if limits_after_cutoff else "16"),
        "satellite_cap_krw": 1000,
        "max_trade_risk_pct": "0.5",
        "max_daily_loss_pct": "2",
        "max_drawdown_pct": "-10",
        "max_daily_new_buys": 0,
        "allowed_markets": ["KR"],
        "max_symbol_weight_pct": "10",
    })
    criteria = _json(workspace / "criteria.json", {"min_sessions": 3, "min_closed_trades": 2,
                                                   "min_exposure_adjusted_excess_pct": 0.0})

    report = _report(workspace, criteria_path=criteria, replay_paths=(complete_trade_evidence(workspace),),
                     signal_audit_path=_signal(workspace), live_limits_path=limits)

    assert report["verdict"] == expected_verdict
    vts_gate, limits_gate = report["gates"]["3"], report["gates"]["4"]
    assert vts_gate["status"] == ("FAIL" if vts_unknown else "PASS")
    assert vts_gate["actual"]["roundtrips"] == (0 if vts_unknown else 1)
    assert vts_gate["actual"]["unresolved_unknown_count"] == int(vts_unknown)
    assert vts_gate["actual"]["reconciliation_status"] == ("UNKNOWN" if vts_unknown else "VERIFIED")
    assert limits_gate["status"] == ("UNKNOWN" if limits_after_cutoff else "PASS")
    assert limits_gate["actual"]["configured"] is (None if limits_after_cutoff else True)


def test_cli_writes_json_markdown_and_input_provenance(workspace, complete_trade_evidence):
    replay = complete_trade_evidence(workspace)
    signal = _signal(workspace, verdict="INCONCLUSIVE")
    criteria = _json(workspace / "criteria.json", {"min_closed_trades": 20})
    output = workspace / "output"

    argv = [
        "--market", "KR", "--archive", str(workspace / "archive"), "--runtime", str(workspace / "runtime"),
        "--as-of", AS_OF, "--output-dir", str(output), "--replay", str(replay),
        "--signal-audit", str(signal), "--criteria", str(criteria), "--min-reconciled-trades", "1",
    ]
    result = main(argv)

    assert result == 0
    report = json.loads((output / "readiness.json").read_text(encoding="utf-8"))
    markdown = (output / "readiness.ko.md").read_text(encoding="utf-8")
    assert re.fullmatch(r"[0-9a-f]{40}", report["code_revision"]["head"])
    assert isinstance(report["code_revision"]["dirty"], bool)
    hashes = {Path(path): digest for path, digest in report["input_hashes"].items()}
    for path in (replay, signal, criteria, _ledger_path(workspace),
                 workspace / "runtime" / "autotrader" / "enabled.json",
                 workspace / "runtime" / "autotrader" / "policy-history.json"):
        assert hashes[path] == sha256(path.read_bytes()).hexdigest()
    assert set(report["gates"]) == {"0", "1", "2", "3", "4"}
    for gate in report["gates"].values():
        assert {"status", "criteria", "actual", "evidence"} <= gate.keys()
    assert report["gates"]["2"]["criteria"]["min_closed_trades"] == 20
    assert report["gates"]["1"]["status"] == "UNKNOWN"
    assert report["gates"]["1"]["actual"]["verdict"] == "INCONCLUSIVE"
    assert report["verdict"] == "BLOCKED_BY_GATE_1"
    assert "관문" in markdown
    assert "BLOCKED_BY_GATE_1" in markdown

    published = {path.name: path.read_bytes() for path in output.iterdir()}
    with pytest.raises(SystemExit) as exit_info:
        main(argv)
    assert exit_info.value.code == 2
    assert {path.name: path.read_bytes() for path in output.iterdir()} == published


def test_reconciliation_needs_twenty_closes_by_default(workspace):
    report = build_readiness_report(
        market="KR", archive=workspace / "archive", runtime=workspace / "runtime", as_of=AS_OF,
        replay_paths=(_replay(workspace),),
    )
    gate = report["gates"]["0"]
    reconciliation = gate["actual"]["replays"][0]["reconciliation"]

    assert gate["criteria"]["min_reconciled_trades"] == 20
    assert reconciliation["match_rate_pct"] == 100
    assert reconciliation["reconciled_trades"] == 2
    assert gate["status"] == "UNKNOWN"
    assert "RECONCILIATION_SAMPLE_TOO_SMALL" in gate["reasons"]


def test_replay_of_another_policy_fails_measurement(workspace):
    path = _replay(workspace)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["experiment_manifest"]["policy_sha256"] = NEXT_POLICY_HASH
    path.write_text(json.dumps(data), encoding="utf-8")

    gate = _report(workspace, replay_paths=(path,))["gates"]["0"]

    assert gate["status"] == "FAIL"
    assert gate["actual"]["replays"][0]["provenance"]["status"] == "FAIL"
    assert "REPLAY_POLICY_MISMATCH" in gate["reasons"]


def _daily_panel(workspace, days):
    return _json(workspace / "archive" / "replay" / "daily-bars-kr.json", {
        "market": "KR", "price_basis": "unadjusted",
        "rows": [{"ticker": "069500", "date": day, "open": o, "high": max(o, c), "low": min(o, c), "close": c}
                 for day, o, c in days],
    })


def test_index_return_comes_from_the_local_daily_panel_without_a_replay(workspace):
    _daily_panel(workspace, [(START, 100.0, 99.0), (MIDDLE, 99.0, 98.0), (END, 98.0, 99.0)])

    gate = _report(workspace)["gates"]["2"]
    measured = gate["actual"]["promotion"]["measured"]

    assert gate["actual"]["benchmark_source"]["source"] == "DAILY_PANEL"
    assert gate["actual"]["benchmark_source"]["price_basis"] == "unadjusted"
    assert "BENCHMARK_UNAVAILABLE" not in gate["reasons"]
    assert measured["benchmark_return_pct"] == pytest.approx(-1.0)


@pytest.mark.parametrize("complete, mdd_status, drawdown", [(False, "UNKNOWN", None), (True, "PASS", -48.0)])
def test_gate_2_drawdown_uses_complete_benchmark_path(workspace, complete, mdd_status, drawdown):
    first, middle, last = days = [date.fromisoformat(day) for day in (START, MIDDLE, END)]
    bars = {first: Bar(100, 100, 100, 100), last: Bar(52, 98, 52, 98)}
    if complete:
        bars[middle] = Bar(100, 100, 52, 52)
    replay_path = _replay(workspace)
    raw = json.loads(replay_path.read_text(encoding="utf-8"))
    raw["benchmark"] = _benchmark_summary(lambda *_: bars, "KR", "069500", days)
    _json(replay_path, raw)

    gate = _report(workspace, replay_paths=(replay_path,))["gates"]["2"]
    actual = gate["actual"]
    assert actual["benchmark_mdd_status"] == mdd_status
    assert actual["promotion"]["measured"]["benchmark_return_pct"] == -2.0
    assert actual["promotion"]["measured"]["benchmark_max_drawdown_pct"] == drawdown
    if not complete:
        assert gate["status"] == "UNKNOWN"
        assert "BENCHMARK_MDD_UNVERIFIED" in gate["reasons"]


def test_daily_panel_missing_the_last_session_leaves_the_index_unknown(workspace):
    _daily_panel(workspace, [(START, 100.0, 99.0), (MIDDLE, 99.0, 98.0)])

    gate = _report(workspace)["gates"]["2"]

    assert gate["status"] == "UNKNOWN"
    assert {"BENCHMARK_PANEL_INCOMPLETE", "BENCHMARK_UNAVAILABLE"} <= set(gate["reasons"])


def _open_account_before_season(workspace, *, prior_trade=False):
    with closing(sqlite3.connect(_ledger_path(workspace))) as db, db:
        db.execute("UPDATE autotrader_accounts SET started_at=? WHERE market='KR'", ("2026-11-02T08:00:00+09:00",))
        if prior_trade:
            _trade(db, "068270", "2026-11-10T09:00:00+09:00", "2026-11-11T15:00:00+09:00", 5)


@pytest.mark.parametrize("prior_trade, expected_source", [
    (False, "INITIAL_CAPITAL_NO_PRIOR_ACTIVITY"),
    (True, None),
])
def test_starting_nav_uses_initial_capital_only_without_prior_activity(workspace, prior_trade, expected_source):
    _open_account_before_season(workspace, prior_trade=prior_trade)

    gate = _report(workspace, replay_paths=(_replay(workspace),))["gates"]["2"]

    assert gate["actual"]["starting_nav_source"] == expected_source
    assert ("SHADOW_STARTING_NAV_UNVERIFIED" in gate["reasons"]) is prior_trade


def test_unrecorded_policy_change_is_flagged_when_the_file_predates_as_of(workspace):
    import os
    from tradingagents.execution.policy_history import policy_sha256

    enabled = workspace / "runtime" / "autotrader" / "enabled.json"
    before_cutoff = datetime.fromisoformat(_at(END, "12")).timestamp()
    os.utime(enabled, (before_cutoff, before_cutoff))

    drifted = _report(workspace)["gates"]["2"]
    assert drifted["actual"]["policy_continuity"] == "UNKNOWN"
    assert "POLICY_CHANGE_UNRECORDED" in drifted["reasons"]

    _policy_history(workspace, (_at(START, "08"), policy_sha256(enabled), "KR"))
    os.utime(enabled, (before_cutoff, before_cutoff))
    recorded = _report(workspace)["gates"]["2"]
    assert recorded["actual"]["policy_continuity"] == "PASS"
    assert "POLICY_CHANGE_UNRECORDED" not in recorded["reasons"]


def test_model_change_resets_season_and_replay_still_checks_execution_hash(workspace):
    import os
    from tradingagents.execution.policy_history import policy_sha256, record_policy_change

    enabled = _policy(workspace)
    execution_hash = policy_sha256(enabled)
    history = _policy_history(workspace, (_at(START, "08"), execution_hash, "KR"))
    saved = datetime.fromisoformat(_at(START, "08")).timestamp()
    os.utime(enabled, (saved, saved))
    assert _report(workspace)["gates"]["2"]["actual"]["analysis_models"] is None

    def record(day, model):
        return record_policy_change(enabled, history, market="KR", analysis_models={"judge_model": model},
                                    effective_at=datetime.fromisoformat(_at(day, "08")))["entry"]

    change = record(MIDDLE, "judge-2")
    record("2026-11-19", "judge-3")
    replay = _replay(workspace, start=MIDDLE)
    data = json.loads(replay.read_text(encoding="utf-8"))
    data["experiment_manifest"]["policy_sha256"] = execution_hash
    _json(replay, data)

    gates = _report(workspace, replay_paths=(replay,))["gates"]
    actual = gates["2"]["actual"]
    assert datetime.fromisoformat(actual["effective_season_started_at"]) == datetime.fromisoformat(_at(MIDDLE, "08"))
    assert actual["policy_continuity"] == "PASS"
    assert actual["policy_hash"] == change["policy_hash"] != execution_hash
    assert actual["analysis_models"] == {"judge_model": "judge-2"}
    assert gates["0"]["actual"]["replays"][0]["provenance"]["status"] == "PASS"
