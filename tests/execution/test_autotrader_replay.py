from __future__ import annotations

from datetime import date, datetime
import json
from zoneinfo import ZoneInfo

import pytest

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.autotrader_replay import Bar, replay_autotrader, write_replay_report
from tradingagents.execution.prism_autotrader import AutotraderPolicy

SEOUL = ZoneInfo("Asia/Seoul")
DAYS = [date(2026, 11, 23), date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 26)]
SESSIONS = [(d, datetime(d.year, d.month, d.day, 9, 0, tzinfo=SEOUL), datetime(d.year, d.month, d.day, 15, 30, tzinfo=SEOUL))
            for d in DAYS]


def _run(archive, finished, tickers):
    run = archive / "runs" / "2026" / f"{finished:%Y%m%dT%H%M%S}_kr_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                                         "finished_at": finished.isoformat()})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{
            "canonical_ticker": ticker, "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
            "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
            "position_metrics": {"current_price": price, "currency": "KRW"}, "data_health": {},
        } for ticker, price in tickers.items()],
    })


def _loader(table):
    def load(market, ticker, start, end):
        return {d: b for d, b in table.get(ticker, {}).items() if start <= d <= end}
    return load


@pytest.fixture
def archive(tmp_path):
    root = tmp_path / "archive"
    # Report published after the 11-20 close: entries fill at the next open.
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), {"111111": 10_000.0, "222222": 10_000.0})
    # A different market's run and a run outside the range are ignored.
    us = root / "runs" / "2026" / "20261122T000000_us_full"
    atomic_write_json(us / "run.json", {"run_id": us.name, "status": "success", "settings": {"market": "US"},
                                        "finished_at": "2026-11-22T00:00:00+00:00"})
    atomic_write_json(us / "portfolio-private" / "portfolio_candidates.json", {"candidates": []})
    return root


def test_replay_uses_live_rules_for_fills_stops_targets_and_costs(archive):
    winner = {DAYS[0]: Bar(10_050, 10_300, 10_000, 10_200), DAYS[1]: Bar(10_300, 12_000, 10_250, 11_900),
              DAYS[2]: Bar(11_900, 12_100, 11_800, 12_000), DAYS[3]: Bar(12_000, 12_100, 11_900, 12_000)}
    loser = {DAYS[0]: Bar(10_000, 10_100, 9_950, 10_000), DAYS[1]: Bar(9_900, 9_950, 8_800, 9_000),
             DAYS[2]: Bar(9_000, 9_100, 8_900, 9_000), DAYS[3]: Bar(9_000, 9_100, 8_900, 9_000)}
    bench = {d: Bar(100 + i, 101 + i, 99 + i, 100.5 + i) for i, d in enumerate(DAYS)}
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": winner, "222222": loser, "069500": bench}),
                                policy=AutotraderPolicy(default_stop_loss_pct=5.0, default_target_profit_pct=12.0))
    assert summary["source_runs"] == 1
    trades = {t["ticker"]: t for t in summary["trades"]}
    assert set(trades) == {"111111", "222222"}
    # Filled at the 11-23 open with slippage, not at the report price.
    assert trades["111111"]["buy_price"] == pytest.approx(10_050 * 1.0005)
    assert trades["111111"]["return_pct"] > 10
    # The stop is taken at the intraday low (pessimistic), with fees and KR tax.
    assert trades["222222"]["sell_price"] == pytest.approx(8_800 * 0.9995)
    assert trades["222222"]["return_pct"] < -10
    assert summary["costs_paid"] > 0
    assert summary["closed_trades"] == 2 and summary["win_rate_pct"] == 50.0
    assert summary["benchmark"]["ticker"] == "069500"
    assert summary["benchmark"]["total_return_pct"] == pytest.approx((103.5 / 100 - 1) * 100, abs=1e-3)
    assert len(summary["equity_curve"]) == 4 and summary["max_drawdown_pct"] <= 0


def test_gap_above_entry_band_cancels_instead_of_chasing(archive):
    gap = {d: Bar(10_500, 10_600, 10_400, 10_500) for d in DAYS}  # +5% gap > +3% band
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": gap, "222222": gap}))
    assert summary["closed_trades"] == 0 and summary["open_positions"] == []
    assert summary["pending_entry_outcomes"].get("CANCELLED_PRICE_BAND") == 2
    assert summary["total_return_pct"] == 0.0


def test_report_is_written_in_korean(tmp_path, archive):
    flat = {d: Bar(10_000, 10_050, 9_950, 10_000) for d in DAYS}
    summary = replay_autotrader(archive, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"111111": flat, "222222": flat}))
    paths = write_replay_report(summary, tmp_path / "out")
    text = paths["markdown"].read_text(encoding="utf-8")
    assert "자동매매 규칙 재현 백테스트" in text and "비교 지수 069500: 가격 없음" in text
    assert json.loads(paths["json"].read_text(encoding="utf-8"))["schema"] == "tradingagents.autotrader-replay/v1"
    assert len(summary["open_positions"]) == 2  # still held at the end, marked at the last close


def test_stopped_name_is_not_bought_back_at_the_same_mid_low(tmp_path):
    root = tmp_path / "archive"
    _run(root, datetime(2026, 11, 22, 18, 0, tzinfo=SEOUL), {"222222": 10_000.0})
    # A fresh analysis lands before the DAYS[1] mid check, while the first entry is stopped out there.
    _run(root, datetime(2026, 11, 24, 10, 30, tzinfo=SEOUL), {"222222": 8_800.0})
    loser = {DAYS[0]: Bar(10_000, 10_100, 9_950, 10_000), DAYS[1]: Bar(9_900, 9_950, 8_800, 9_000),
             DAYS[2]: Bar(9_000, 9_100, 8_900, 9_000), DAYS[3]: Bar(9_000, 9_100, 8_900, 9_000)}
    bench = {d: Bar(100, 101, 99, 100) for d in DAYS}
    summary = replay_autotrader(root, "KR", DAYS[0], DAYS[-1], sessions=SESSIONS,
                                bars_loader=_loader({"222222": loser, "069500": bench}),
                                policy=AutotraderPolicy(default_stop_loss_pct=5.0, default_target_profit_pct=12.0))
    assert [t["exit_reason"] for t in summary["trades"]] == ["손절가 도달 (9,500.00)"]
    # The new plan may fill later (at the close), but never at the mid-check low the name was stopped at.
    reentry = summary["open_positions"][0]
    assert not reentry["opened_at"].endswith("12:15:00+09:00")
    assert reentry["buy_price"] == pytest.approx(9_000 * 1.0005)
