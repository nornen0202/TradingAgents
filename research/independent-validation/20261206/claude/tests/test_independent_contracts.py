"""Review contracts for fork/main (6d69c49e4). SYNTHETIC inputs only.

Known defects are marked xfail(strict=True): once the implementation is fixed, the test XPASSes and strict mode
turns that into a failure, which forces this file to be updated (and the fix to be re-reviewed).
Run: python -m pytest research/independent-validation/20261206/claude/tests -q -p no:cacheprovider
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

import tradingagents.execution.autotrading_readiness as R  # noqa: E402
from tradingagents.decision_provenance import research_origin  # noqa: E402
from tradingagents.execution.autotrader_replay import Bar, _benchmark_summary, _net_sale_factor  # noqa: E402
from tradingagents.execution.prism_autotrader import AutotraderPolicy  # noqa: E402

KST = ZoneInfo("Asia/Seoul")


class Cal:
    def days(self, a, b):
        out, d = [], a
        while d <= b:
            if d.weekday() < 5:
                out.append(d)
            d += timedelta(days=1)
        return out

    def opening(self, d):
        return datetime(d.year, d.month, d.day, 9, tzinfo=KST)

    def closing(self, d):
        return datetime(d.year, d.month, d.day, 15, 30, tzinfo=KST)


CAL = Cal()
FIRST, LAST = date(2026, 11, 2), date(2026, 11, 27)
SESS = CAL.days(FIRST, LAST)
CUTOFF = datetime(2026, 12, 4, 23, 40, tzinfo=KST)


def _trades(n=20, pnl=1000.0, qty=10):
    rows = []
    for i in range(n):
        o = CAL.opening(SESS[i]) + timedelta(minutes=1)
        c = CAL.opening(SESS[min(len(SESS) - 1, i + 1)]) + timedelta(hours=3)
        rows.append({"ticker": f"{100000 + i:06d}.KS", "opened_at": o.isoformat(), "closed_at": c.isoformat(),
                     "net_pnl": pnl, "quantity": qty, "buy_price": 10000.0})
    return rows


def _gate0(*, shadow_hash="H", cls="MINUTE_REPLAY_RESEARCH_ONLY", cov=None, replay_trades=None):
    summary = {"experiment_manifest": {"code_revision": "c", "policy_sha256": "H"}, "evidence_class": cls,
               "minute_coverage": cov or {"expected_checks": 100, "covered_checks": 90, "ratio": 0.9},
               "trades": replay_trades or _trades(), "closed_trades": 20, "initial_capital": 1e7}
    rep = R.Replay(R.Artifact(Path("r.json"), R.PASS, {}), R.PASS, "", FIRST, LAST, summary, {})
    led = R.Ledger(Path("l.sqlite"), R.PASS, "", {"initial_capital": 1e7,
                   "started_at": (CAL.opening(FIRST) - timedelta(hours=1)).isoformat()}, tuple(_trades()), (), (), ())
    pts = [R.Equity(FIRST, CAL.opening(FIRST), 1e7, 0.0)]
    return R._measurement_gate([rep], led, pts, CUTOFF, KST, CAL, shadow_hash, 20)["status"]


def test_b1_same_hash_passes():
    assert _gate0(shadow_hash="H") == "PASS"


def test_b1_different_hash_fails():
    assert _gate0(shadow_hash="X") == "FAIL"


@pytest.mark.xfail(strict=True, reason="P1: missing shadow policy hash yields Gate 0 PASS (autotrading_readiness.py:589,1005)")
def test_b1_missing_hash_is_unknown():
    assert _gate0(shadow_hash=None) == "UNKNOWN"


@pytest.mark.parametrize("cov", [
    {"expected_checks": 0, "covered_checks": 0, "ratio": 0.9},
    {"expected_checks": 100, "covered_checks": 120, "ratio": 0.9},
    {"expected_checks": 100, "covered_checks": 79, "ratio": 0.81},
])
@pytest.mark.xfail(strict=True, reason="P1: _minute_check trusts ratio without covered/expected cross-check (autotrading_readiness.py:467-487)")
def test_b2_ratio_must_match_counts(cov):
    assert _gate0(cov=cov) != "PASS"


@pytest.mark.xfail(strict=True, reason="P2: unknown MINUTE_* label is promoted to minute evidence (autotrading_readiness.py:480)")
def test_b2_unknown_minute_label_not_promoted():
    assert _gate0(cls="MINUTE_SOMETHING_NEW") != "PASS"


def test_b2_boundary_80_passes_79_fails():
    assert _gate0(cov={"expected_checks": 100, "covered_checks": 80, "ratio": 0.80}) == "PASS"
    assert _gate0(cov={"expected_checks": 100, "covered_checks": 79, "ratio": 0.79}) == "FAIL"


def test_b2_zero_denominator_null_ratio_not_pass():
    assert _gate0(cov={"expected_checks": 0, "covered_checks": 0, "ratio": None}) == "UNKNOWN"


@pytest.mark.xfail(strict=True, reason="P1: reconciliation matches on (ticker, entry date) counts only (autotrading_readiness.py:490-524)")
def test_b3_quantity_mismatch_not_pass():
    assert _gate0(replay_trades=[dict(t, quantity=30) for t in _trades()]) != "PASS"


@pytest.mark.xfail(strict=True, reason="P1: +x/-x trade P&L errors cancel in monthly sums (autotrading_readiness.py:501-562)")
def test_b3_offsetting_pnl_errors_not_pass():
    rows = _trades()
    rows[0]["net_pnl"] += 400_000.0
    rows[1]["net_pnl"] -= 400_000.0
    assert _gate0(replay_trades=rows) != "PASS"


@pytest.mark.xfail(strict=True, reason="P1: KR ETF 069500 benchmark pays the 20bp stock sell tax (exit_design_study.py:212, autotrader_replay.py:927-929)")
def test_etf_benchmark_has_no_stock_sell_tax():
    assert abs(_net_sale_factor(AutotraderPolicy(), "KR") - 0.9995 * 0.9995) < 1e-12


@pytest.mark.xfail(strict=True, reason="P1: intermediate ETF gap keeps comparable=True and understates MDD (autotrader_replay.py:433-470, autotrading_readiness.py:670-674)")
def test_intermediate_etf_gap_not_mdd_evidence():
    days = [date(2026, 11, d) for d in (2, 3, 4, 5, 6)]
    bars = {days[0]: Bar(100, 101, 99, 100), days[1]: Bar(100, 100, 69, 70),
            days[3]: Bar(52, 95, 52, 94), days[4]: Bar(94, 99, 93, 98)}
    summary = _benchmark_summary(lambda *a: bars, "KR", "069500", days)
    rep = R.Replay(R.Artifact(Path("g.json"), R.PASS, {}), R.PASS, "", days[0], days[-1], {}, {"ticker": "069500", **summary})
    assert R._benchmark([rep], days[0], days[-1], "KR")[0] is None


@pytest.mark.xfail(strict=True, reason="P2: null receipt key classifies the row as overlay/reused (decision_provenance.py:10-15)")
@pytest.mark.parametrize("key", ["overlay_research_source", "research_reuse"])
def test_null_receipt_is_unverified(key):
    kind, _ = research_origin({"settings": {"run_mode": "full"}}, {"status": "success", key: None})
    assert kind not in ("overlay_only", "reused_full")


def test_independent_cost_formula_synthetic():
    """The Claude calculator's own contract on a hand-computed synthetic round trip (no repo code)."""
    q, raw_buy, raw_sell = Decimal(10), Decimal(10000), Decimal(11000)
    fee, slip, tax = Decimal("0.0005"), Decimal("0.0005"), Decimal("0.0020")
    eff_buy = raw_buy * (1 + slip)                      # 10005
    debit = eff_buy * q * (1 + fee)                    # 100100.025
    eff_sell = raw_sell * (1 - slip)                   # 10994.5
    proceeds = eff_sell * q * (1 - (fee + tax))        # 109670.1375
    assert debit == Decimal("100100.025000") and proceeds == Decimal("109670.137500")
    assert proceeds - debit == Decimal("9570.112500")
