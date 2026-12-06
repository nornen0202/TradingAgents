"""Synthetic adversarial fixtures against fork/main code (subject under test). All inputs are SYNTHETIC and
are never pooled with historical samples. Each case records purpose, review-expected state, observed state.

Covers: B1 (shadow policy hash missing, unit + build_readiness_report integration), B2 (minute denominator /
label / arithmetic), B3 (coarse-key reconciliation and monthly offset), ETF tax and intermediate ETF gaps,
provenance null receipts, rating normalisation / dedup in the C1 judgment extractor, HOLD+conditional semantics.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
import json
import math
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

from _common import OUT_DIR, WORKTREE, write_json

import tradingagents.execution.autotrading_readiness as R
from tradingagents.execution.autotrader_replay import Bar, _benchmark_summary, _net_sale_factor
from tradingagents.execution.prism_autotrader import AutotraderPolicy
from tradingagents.decision_provenance import research_origin
from tradingagents.eval.archive_backtest import _judgments
from tradingagents.eval import signal_alpha_audit as SA

assert Path(R.__file__).resolve().is_relative_to(WORKTREE), R.__file__

KST = ZoneInfo("Asia/Seoul")
CASES: list[dict] = []


def case(group, name, purpose, expected, observed, evidence=None, *, defect_if_mismatch=True):
    ok = observed == expected if not callable(expected) else expected(observed)
    CASES.append({
        "synthetic": True, "dataset": "synthetic_fixture", "group": group, "case": name, "purpose": purpose,
        "review_expected": expected if not callable(expected) else getattr(expected, "__doc__", "predicate"),
        "observed": observed, "matches_review_expectation": bool(ok),
        "classification": "OK" if ok else ("DEFECT" if defect_if_mismatch else "NOTE"),
        "evidence": evidence,
    })


class FakeCalendar:
    """Weekday calendar 09:00-15:30 KST (synthetic; holidays ignored on purpose)."""
    market = "KR"

    class exchange:  # noqa: N801 - duck-typed exchange_calendars object
        last_session = datetime(2027, 12, 30)

    def days(self, first, last):
        out, d = [], first
        while d <= last:
            if d.weekday() < 5:
                out.append(d)
            d += timedelta(days=1)
        return out

    def opening(self, day):
        return datetime(day.year, day.month, day.day, 9, 0, tzinfo=KST)

    def closing(self, day):
        return datetime(day.year, day.month, day.day, 15, 30, tzinfo=KST)


CAL = FakeCalendar()
FIRST, LAST = date(2026, 11, 2), date(2026, 11, 27)
CUTOFF = datetime(2026, 12, 4, 23, 40, tzinfo=KST)
SESS = CAL.days(FIRST, LAST)


def trades(n=20, *, pnl=1000.0, qty=10, shift_close_days=0, price=10000.0, reason="TARGET"):
    rows = []
    for i in range(n):
        o = CAL.opening(SESS[i % len(SESS)]) + timedelta(minutes=1)
        c = CAL.opening(SESS[min(len(SESS) - 1, i % len(SESS) + 1 + shift_close_days)]) + timedelta(hours=3)
        rows.append({"ticker": f"{100000 + i:06d}.KS", "opened_at": o.isoformat(), "closed_at": c.isoformat(),
                     "net_pnl": pnl, "quantity": qty, "buy_price": price, "exit_reason": reason})
    return rows


def replay(summary_overrides=None, *, trade_rows=None, policy_hash="POLICYHASH", minute=None):
    rows = trade_rows if trade_rows is not None else trades()
    summary = {"experiment_manifest": {"code_revision": "deadbeef", "policy_sha256": policy_hash},
               "evidence_class": "MINUTE_REPLAY_RESEARCH_ONLY",
               "minute_coverage": minute if minute is not None else {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9},
               "trades": rows, "closed_trades": len(rows), "initial_capital": 10_000_000.0}
    summary.update(summary_overrides or {})
    return R.Replay(R.Artifact(Path("synthetic-replay.json"), R.PASS, {}), R.PASS, "", FIRST, LAST, summary, {})


def ledger(trade_rows=None):
    rows = trade_rows if trade_rows is not None else trades()
    return R.Ledger(Path("synthetic.sqlite"), R.PASS, "", {"initial_capital": 10_000_000.0,
                    "started_at": (CAL.opening(FIRST) - timedelta(hours=1)).isoformat()}, tuple(rows), (), (), ())


def points():
    return [R.Equity(FIRST, CAL.opening(FIRST), 10_000_000.0, 0.0)]


def gate0(rep, led=None, shadow_hash="POLICYHASH"):
    out = R._measurement_gate([rep], led or ledger(), points(), CUTOFF, KST, CAL, shadow_hash, 20)
    return out["status"], out["reasons"]


# ---------------------------------------------------------------- B1 unit
for label, shadow, expected in (("missing", None, "UNKNOWN"), ("same", "POLICYHASH", "PASS"), ("different", "OTHER", "FAIL")):
    status, reasons = gate0(replay(), shadow_hash=shadow)
    case("B1", f"shadow_policy_hash_{label}", "minute 90%, 20 identical closes, monthly diff 0; vary only shadow policy hash",
         expected, status, {"reasons": reasons})


# ---------------------------------------------------------------- B1 integration through build_readiness_report
def build_env(root: Path, *, history_hash: str | None):
    (root / "archive" / "paper").mkdir(parents=True)
    (root / "runtime" / "autotrader").mkdir(parents=True)
    db = sqlite3.connect(root / "archive" / "paper" / "autotrader.sqlite")
    db.executescript("""
        CREATE TABLE autotrader_accounts (market TEXT, initial_capital REAL, started_at TEXT, cash REAL);
        CREATE TABLE autotrader_trades (id INTEGER PRIMARY KEY, market TEXT, mode TEXT, ticker TEXT, quantity INT,
            buy_price REAL, net_pnl REAL, exit_reason TEXT, opened_at TEXT, closed_at TEXT);
        CREATE TABLE autotrader_equity_curve (market TEXT, mode TEXT, session_date TEXT, observed_at TEXT, nav REAL, positions_value REAL);
        CREATE TABLE autotrader_positions (market TEXT, mode TEXT, ticker TEXT, opened_at TEXT);
    """)
    started = CAL.opening(FIRST) - timedelta(hours=1)
    db.execute("INSERT INTO autotrader_accounts VALUES ('KR', 10000000.0, ?, 10000000.0)", (started.isoformat(),))
    for t in trades():
        db.execute("INSERT INTO autotrader_trades (market, mode, ticker, quantity, buy_price, net_pnl, exit_reason, opened_at, closed_at)"
                   " VALUES ('KR','shadow',?,?,?,?,?,?,?)", (t["ticker"], t["quantity"], t["buy_price"], t["net_pnl"],
                                                            t["exit_reason"], t["opened_at"], t["closed_at"]))
    for d in SESS:
        db.execute("INSERT INTO autotrader_equity_curve VALUES ('KR','shadow',?,?,?,0.0)",
                   (d.isoformat(), CAL.closing(d).isoformat(), 10_000_000.0))
    db.commit()
    db.close()
    (root / "runtime" / "autotrader" / "enabled.json").write_text(json.dumps(
        {"season_started_at": started.isoformat()}), encoding="utf-8")
    if history_hash is not None:
        (root / "runtime" / "autotrader" / "policy-history.json").write_text(json.dumps({"changes": [
            {"effective_at": (started - timedelta(days=1)).isoformat(), "market": "KR", "policy_hash": history_hash}]}),
            encoding="utf-8")
    rep = {"schema": R.REPLAY_SCHEMA, "market": "KR", "period": {"start": FIRST.isoformat(), "end": LAST.isoformat()},
           "experiment_manifest": {"code_revision": "deadbeef", "policy_sha256": "POLICYHASH"},
           "evidence_class": "MINUTE_REPLAY_RESEARCH_ONLY",
           "minute_coverage": {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9},
           "trades": trades(), "closed_trades": 20, "initial_capital": 10_000_000.0}
    (root / "replay.json").write_text(json.dumps(rep), encoding="utf-8")
    return root / "replay.json"


R_get_cal = R.get_exchange_calendar
try:
    R.get_exchange_calendar = lambda name: None          # replaced below by FakeCalendar wrapper
    orig_calendar_cls = R.Calendar
    R.Calendar = lambda market, exchange: CAL             # synthetic weekday calendar, deterministic
    synthetic_root = OUT_DIR / "synthetic_readiness_env"
    if synthetic_root.exists() and os.environ.get("CLAUDE_AUDIT_ALLOW_REWRITE") == "1":
        shutil.rmtree(synthetic_root)              # only our own synthetic fixture folder
    synthetic_root.mkdir(parents=True, exist_ok=False)
    for label, history_hash, expected in (("no_policy_history", None, "UNKNOWN"),
                                          ("history_same_hash", "POLICYHASH", "PASS"),
                                          ("history_other_hash", "OTHERHASH", "FAIL")):
        root = synthetic_root / label
        replay_path = build_env(root, history_hash=history_hash)
        report = R.build_readiness_report(market="KR", archive=root / "archive", runtime=root / "runtime",
                                          as_of=CUTOFF.isoformat(), replay_paths=[replay_path])
        g0 = report["gates"]["0"]
        g2 = report["gates"]["2"]
        case("B1", f"integration_{label}", "build_readiness_report passes None when policy continuity is not PASS",
             expected, g0["status"], {"gate0_reasons": g0["reasons"], "gate2_status": g2["status"],
                                      "gate2_policy_continuity": g2["actual"].get("policy_continuity"),
                                      "verdict": report["verdict"]})
finally:
    R.get_exchange_calendar = R_get_cal
    R.Calendar = orig_calendar_cls


# ---------------------------------------------------------------- B2 minute denominator / labels
def minute(cls, cov):
    s = replay({"evidence_class": cls, "minute_coverage": cov}).summary
    return R._minute_check(s)["status"]


B2 = [
    ("expected0_covered0_ratio_null", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 0, "covered_checks": 0, "ratio": None}, "UNKNOWN"),
    ("expected0_ratio_0.9", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 0, "covered_checks": 0, "ratio": 0.9}, "UNKNOWN"),
    ("covered_gt_expected", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 120, "ratio": 0.9}, "UNKNOWN"),
    ("ratio_negative", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 90, "ratio": -0.1}, "UNKNOWN"),
    ("ratio_nan", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 90, "ratio": float("nan")}, "UNKNOWN"),
    ("ratio_inf", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 90, "ratio": float("inf")}, "UNKNOWN"),
    ("ratio_string", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 90, "ratio": "0.9"}, "UNKNOWN"),
    ("79_of_100_consistent", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 79, "ratio": 0.79}, "FAIL"),
    ("80_of_100_consistent", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 80, "ratio": 0.80}, "PASS"),
    ("81_of_100_consistent", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 81, "ratio": 0.81}, "PASS"),
    ("79_of_100_ratio_claims_0.81", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 79, "ratio": 0.81}, "UNKNOWN"),
    ("81_of_100_ratio_claims_0.79", "MINUTE_REPLAY_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 81, "ratio": 0.79},
     lambda s: s in ("UNKNOWN", "FAIL")),
    ("partial_label", "MINUTE_PARTIAL_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9}, "FAIL"),
    ("daily_label", "DAILY_BAR_APPROXIMATION_RESEARCH_ONLY", {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9}, "NOT_AVAILABLE"),
    ("unknown_minute_prefixed_label", "MINUTE_SOMETHING_NEW", {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9}, "UNKNOWN"),
    ("missing_label", None, {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9}, "NOT_AVAILABLE"),
    ("no_ticker_queried_ticker_sessions0", "MINUTE_REPLAY_RESEARCH_ONLY",
     {"ticker_sessions": 0, "daily_fallback_ticker_sessions": 0, "expected_checks": 0, "covered_checks": 0, "ratio": None}, "UNKNOWN"),
]
for name, cls, cov, expected in B2:
    obs = minute(cls, cov)
    if callable(expected):
        expected.__doc__ = "UNKNOWN or FAIL"
    case("B2", name, "minute coverage gate must cross-check covered/expected and not promote labels", expected, obs,
         {"evidence_class": cls, "minute_coverage": {k: (str(v) if isinstance(v, float) and not math.isfinite(v) else v) for k, v in cov.items()}})

# Entry/exit windows only missing: overall 90% but every trade carries daily-fallback evidence
rows = [dict(t, price_evidence="DAILY_FALLBACK",
             entry_execution={"price_evidence": "DAILY_FALLBACK"}, exit_execution={"price_evidence": "DAILY_FALLBACK"}) for t in trades()]
status, reasons = gate0(replay(trade_rows=rows), led=ledger(trades()))
case("B2", "aggregate_90pct_but_all_trade_fills_daily_fallback",
     "mean coverage 90% must not hide trade-level missing minute evidence at entry/exit", "UNKNOWN", status, {"reasons": reasons})


# ---------------------------------------------------------------- B3 reconciliation (coarse key vs fields)
base = trades()
variants = {
    "quantity_changed": [dict(t, quantity=t["quantity"] * 3) for t in base],
    "close_date_changed_same_month": trades(shift_close_days=3),
    "price_and_reason_changed": [dict(t, buy_price=t["buy_price"] * 1.07, exit_reason="STOP") for t in base],
    "entry_time_changed_same_day": [dict(t, opened_at=(datetime.fromisoformat(t["opened_at"]) + timedelta(hours=2)).isoformat()) for t in base],
}
offset = [dict(t) for t in base]
offset[0]["net_pnl"] += 400_000.0
offset[1]["net_pnl"] -= 400_000.0
variants["pnl_plus_minus_offset_same_month(+-4%NAV)"] = offset
field_table = []
for name, rows in variants.items():
    status, reasons = gate0(replay(trade_rows=rows), led=ledger(base))
    diffs = sum(1 for a, b in zip(base, rows) if any(a[k] != b[k] for k in ("quantity", "opened_at", "closed_at", "buy_price", "exit_reason", "net_pnl")))
    field_table.append({"variant": name, "coarse_key_match_rate_pct": 100.0, "trades_with_field_mismatch": diffs, "gate0": status})
    case("B3", name, "same ticker/entry-date keys and same monthly P&L, but trade fields differ", "FAIL", status,
         {"reasons": reasons, "trades_with_field_mismatch": diffs, "max_abs_trade_pnl_error": max(abs(a["net_pnl"] - b["net_pnl"]) for a, b in zip(base, rows))})


# ---------------------------------------------------------------- ETF cost and intermediate gaps
policy = AutotraderPolicy()
factor = _net_sale_factor(policy, "KR")
case("ETF", "kr_etf_sell_tax_applied", "C5 _benchmark uses _net_sale_factor(policy,'KR') for 069500 (ETF sell tax exempt per provided official sources)",
     "(1-slip)*(1-fee) = 0.99900025 (no securities transaction tax for domestic equity ETF)", round(factor, 10),
     {"observed_factor": factor, "factor_without_tax": (1 - 0.0005) * (1 - 0.0005),
      "source": "exit_design_study.py:212 -> autotrader_replay.py:927-929"})

days = [date(2026, 11, d) for d in (2, 3, 4, 5, 6)]
full = {days[0]: Bar(100, 101, 99, 100), days[1]: Bar(100, 100, 69, 70), days[2]: Bar(70, 72, 50, 52),
        days[3]: Bar(52, 95, 52, 94), days[4]: Bar(94, 99, 93, 98)}
gap = {k: v for k, v in full.items() if k != days[2]}
s_full = _benchmark_summary(lambda m, t, a, b: full, "KR", "069500", days)
s_gap = _benchmark_summary(lambda m, t, a, b: gap, "KR", "069500", days)
case("ETF", "intermediate_etf_price_missing_benchmark_summary",
     "middle crash day removed, endpoints kept: return computable but MDD/paired path incomplete",
     "comparable_for_MDD=False", f"comparable={s_gap['comparable']}, mdd={s_gap['max_drawdown_pct']} (full path mdd={s_full['max_drawdown_pct']})",
     {"full": {k: s_full[k] for k in ("total_return_pct", "max_drawdown_pct", "comparable", "coverage")},
      "gap": {k: s_gap[k] for k in ("total_return_pct", "max_drawdown_pct", "comparable", "coverage")}})
rep_gap = R.Replay(R.Artifact(Path("gap.json"), R.PASS, {}), R.PASS, "", days[0], days[-1], {},
                   {"ticker": "069500", **{k: s_gap[k] for k in ("total_return_pct", "max_drawdown_pct", "comparable", "coverage")}})
total, dd, _ = R._benchmark([rep_gap], days[0], days[-1], "KR")
case("ETF", "intermediate_etf_gap_accepted_by_gate2_benchmark",
     "readiness _benchmark must not accept an ETF path with a missing middle session as MDD evidence",
     "None (rejected)", None if total is None else f"accepted total={total}, mdd={dd}",
     {"note": "coverage check only compares first_priced/last_priced/missing_endpoint, not priced_sessions==requested_sessions"})


# ---------------------------------------------------------------- provenance null receipts
for key in ("overlay_research_source", "research_reuse"):
    kind, clock = research_origin({"settings": {"run_mode": "full"}}, {"status": "success", key: None, "started_at": "x"})
    case("PROVENANCE", f"null_{key}", "a null receipt must be PROVENANCE_UNVERIFIED, not silently overlay/reused",
         "PROVENANCE_UNVERIFIED", kind, {"returned_clock": clock}, defect_if_mismatch=True)


# ---------------------------------------------------------------- rating normalisation / dedup via _judgments (synthetic archive)
def run_json(run_id, start, rows, *, recovery=None):
    m = {"run_id": run_id, "status": "success", "started_at": start.isoformat(),
         "finished_at": (start + timedelta(hours=2)).isoformat(),
         "settings": {"market": "KR", "run_mode": "full"}, "tickers": rows, "summary": {"total_tickers": len(rows)}}
    if recovery:
        m["research_recovery"] = recovery
    return m


def row(ticker, start, decision, **extra):
    r = {"ticker": ticker, "status": "success", "trade_date": "2026-11-09",
         "started_at": (start + timedelta(minutes=5)).isoformat(), "finished_at": (start + timedelta(minutes=30)).isoformat(),
         "decision": decision, "metrics": {}, "quality_flags": []}
    r.update(extra)
    return r


with tempfile.TemporaryDirectory(dir=OUT_DIR) as tmp:
    arch = Path(tmp)
    s1 = datetime(2026, 11, 10, 4, 47, tzinfo=KST)
    ratings = {"000010.KS": "BUY", "000020.KS": "OVERWEIGHT", "000030.KS": "매수", "000040.KS": "Buy",
               "000050.KS": "REDUCE", "000060.KS": "", "000070.KS": None, "000080.KS": "STRONG_BUY",
               "000090.KS": "HOLD"}
    rows1 = [row(t, s1, {"rating": r, "entry_action": "WAIT", "conditional_entry_action": "STARTER"}) for t, r in ratings.items()]
    rows1.append(row("000100.KS", s1, None))
    rows1.append(row("000110.KS", s1, {"rating": "BUY"}, metrics={"llm_fallback_calls": 1}))
    rows1.append(row("000120.KS", s1, {"rating": "BUY"}, quality_flags=["decision_unvalidated"]))
    rid1 = "20261110T044700_local-scheduler-kr-full"
    (arch / "runs" / "2026" / rid1).mkdir(parents=True)
    (arch / "runs" / "2026" / rid1 / "run.json").write_text(json.dumps(run_json(rid1, s1, rows1)), encoding="utf-8")
    # retry run republishing the identical BUY judgment for 000010 with identical finished_at (same original judgment)
    s2 = s1 + timedelta(hours=3)
    dup = row("000010.KS", s1, {"rating": "BUY", "entry_action": "WAIT", "conditional_entry_action": "STARTER"})
    conflict = row("000020.KS", s1, {"rating": "HOLD"})     # same key, different decision -> conflict
    rid2 = "20261110T074700_manual-kr-failed-recovery"
    m2 = run_json(rid2, s2, [dup, conflict], recovery={"finalization_only": False})
    m2["started_at"] = s1.isoformat()
    (arch / "runs" / "2026" / rid2).mkdir(parents=True)
    (arch / "runs" / "2026" / rid2 / "run.json").write_text(json.dumps(m2), encoding="utf-8")
    evidence = {}
    rows_out, inventory, _ = _judgments(arch, date(2026, 11, 1), date(2026, 11, 30),
                                        datetime(2026, 12, 1, tzinfo=timezone.utc), full_market="KR", candidate_evidence=evidence)
    got = {r["ticker"]: r["rating"] for r in rows_out}
    for t, r in ratings.items():
        exp = {"BUY": "BUY", "OVERWEIGHT": None, "매수": "BUY or explicit JUDGMENT_UNVERIFIED (never HOLD)",
               "Buy": "BUY or explicit JUDGMENT_UNVERIFIED (never HOLD)", "REDUCE": "UNDERWEIGHT", "HOLD": "HOLD"}.get(r, "excluded (JUDGMENT_UNVERIFIED)")
        obs = got.get(t, "excluded")
        if t == "000020.KS":
            exp = "excluded (CONFLICTING_JUDGMENTS)"
        ok = (obs == exp) or (obs == "excluded" and "excluded" in exp) or (obs == "excluded" and "UNVERIFIED" in exp)
        CASES.append({"synthetic": True, "dataset": "synthetic_fixture", "group": "RATING", "case": f"rating_{r!r}",
                      "purpose": "normalisation must not turn missing/unknown/alias grades into HOLD or invent aliases",
                      "review_expected": exp, "observed": obs, "matches_review_expectation": ok and obs != "HOLD" or r == "HOLD",
                      "classification": "OK" if (ok and obs != "HOLD") or r == "HOLD" else "DEFECT", "evidence": None})
    case("RATING", "inventory_counts", "unverified/fallback rows are counted, duplicate and conflict separated",
         lambda inv: inv.get("동일 원판단 중복") == 1 and inv.get("동일 완료 시각 판단 충돌") == 1 and inv.get("원판단·아티팩트 검증 실패 행", 0) >= 6,
         inventory, {"gaps": {k: {f"{a}|{b}": c for (a, b), c in v["gaps"].items()} for k, v in evidence.items()}})
    CASES[-1]["review_expected"] = "dup=1, conflict=1, unverified>=6 (no HOLD fallback)"
    hold_count = sum(1 for r in rows_out if r["rating"] == "HOLD")
    case("RATING", "no_fallback_hold", "only the one explicit HOLD row may be HOLD", 1, hold_count)

# HOLD + WAIT + STARTER semantics (C1 metadata path)
meta = {"score": None, "reported_action": None, "entry_action": "WAIT", "conditional_entry_action": "STARTER",
        "row_market_regime": None, "run_market_regime": None, "batch_metrics": None, "ticker_phase_finished_at": None,
        "executed_at": "2026-11-10T05:00:00+09:00", "rating": "HOLD"}
SA._signal_metadata(meta, datetime(2026, 11, 10, 9, tzinfo=KST), datetime(2026, 12, 1, tzinfo=timezone.utc))
case("SEMANTICS", "hold_wait_starter", "conditional STARTER is kept as action metadata but not selected by C1 (BUY/OVERWEIGHT only)",
     {"action": "STARTER_IF_TRIGGERED", "selected_by_C1": False},
     {"action": meta["action"], "selected_by_C1": meta["rating"] in SA.SELECTED}, defect_if_mismatch=False)

out = write_json("adversarial_cases.json", {"synthetic": True, "code_under_test": "fork/main 6d69c49e4",
                                            "cases": CASES, "b3_field_vs_coarse_table": field_table})
for c in CASES:
    print(f"{c['classification']:6} {c['group']:10} {c['case']:55} expected={c['review_expected']!s:40.40} observed={c['observed']!s:.80}")
print(out)
