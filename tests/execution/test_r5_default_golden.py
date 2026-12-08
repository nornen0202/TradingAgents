"""Complete evidence snapshot taken before the lane options were implemented."""
from contextlib import closing
from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution import autotrader_replay as replay, prism_autotrader as prism
from tradingagents.execution.policy_history import policy_sha256


GOLDEN = Path(__file__).parents[1] / "fixtures" / "r5_default_golden.json"
ZONE = ZoneInfo("Asia/Seoul")
DAYS = [date(2026, 11, 2), date(2026, 11, 3), date(2026, 12, 2)]
SYMBOLS = ("111111", "222222", "333333", "444444", "555555")


def ledger(path):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        schema = list(map(dict, db.execute("SELECT * FROM sqlite_master ORDER BY name")))
        return {"schema": schema, "rows": {
            r["name"]: list(map(dict, db.execute(f'SELECT * FROM "{r["name"]}" ORDER BY rowid')))
            for r in schema if r["type"] == "table"
        }}


def scenario(tmp_path, monkeypatch):
    sessions = [(d, datetime.combine(d, time(9), ZONE), datetime.combine(d, time(15, 30), ZONE)) for d in DAYS]
    issued = sessions[0][1] - timedelta(hours=1)
    root = tmp_path / "archive"
    run = root / "runs" / "2026" / "20261102T000000_kr_full"
    atomic_write_json(run / "run.json", {"run_id": run.name, "status": "success", "settings": {"market": "KR"},
                                        "finished_at": issued.isoformat()})
    atomic_write_json(run / "portfolio-private" / "portfolio_candidates.json", {
        "batch_metrics": {"market_regime": "constructive"},
        "candidates": [{"canonical_ticker": t, "stance": "BULLISH", "suggested_action_now": "STARTER_NOW",
                        "confidence": 0.9, "thesis_strength": 0.9, "setup_quality": "COMPELLING",
                        "position_metrics": {"current_price": 10000, "currency": "KRW"}} for t in SYMBOLS],
    })
    daily = [(10000, 10000, 10000, 10000, 10600), (9300, 11500, 12600, 9950, 10600),
             (9300, 11500, 11000, 9900, 10600)]
    prices = {d: dict(zip(SYMBOLS, values)) for d, values in zip(DAYS, daily)}

    def bars(market, ticker, start, end):
        return {d: replay.Bar(*([row.get(ticker, 100)] * 4)) for d, row in prices.items() if start <= d <= end}

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return issued.astimezone(tz)

    monkeypatch.setattr(prism, "datetime", FrozenDatetime)
    monkeypatch.setattr(replay, "_code_revision", lambda: {"git_commit": "fixture", "dirty": False})
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_SHA", raising=False)
    monkeypatch.delenv("TRADINGAGENTS_SOURCE_STALE_SINCE", raising=False)
    now = issued
    trader = prism.PrismAutoTrader(root, tmp_path / "state", clock=lambda: now, bars_loader=bars,
                                   session_resolver=lambda **_: {"is_open": now != issued, "phase": "regular"},
                                   quote_loader=lambda m, t, at: prices[at.astimezone(ZONE).date()][t])
    ticks = [trader.tick_market("KR")]
    for _, now, _ in sessions:
        ticks.append(trader.tick_market("KR"))
    db = ledger(trader.db_path)
    assert len(ticks[0]["entries_queued"]) == 5 and len(ticks[1]["entries_executed"]) == 4
    assert any(r["status"] == "CANCELLED_PRICE_BAND" for r in db["rows"]["autotrader_pending_entries"])
    result = replay.replay_autotrader(root, "KR", DAYS[0], DAYS[-1], bars_loader=bars, sessions=sessions,
                                      work_dir=tmp_path / "replay")
    for trades in (result["trades"], db["rows"]["autotrader_trades"]):
        reasons = {r["ticker"]: r["exit_reason"] for r in trades}
        for ticker, reason in zip(SYMBOLS, ("손절가", "목표가", "트레일링", "시간청산")):
            assert reason in reasons[ticker]
    policy_file = tmp_path / "enabled.json"
    atomic_write_json(policy_file, {})
    return {"ledger": db, "ticks": ticks, "replay": result, "policy_sha256": policy_sha256(policy_file)}


def test_default_evidence_bytes(tmp_path, monkeypatch):
    output = json.dumps(scenario(tmp_path, monkeypatch), ensure_ascii=False, sort_keys=True,
                        separators=(",", ":")).encode()
    assert output == GOLDEN.read_bytes()
