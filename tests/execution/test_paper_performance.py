from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
import sqlite3

import pytest

from tradingagents.execution import paper_performance as pp
from tradingagents.execution.prism_autotrader import AutotraderPolicy, initialize_autotrader_db
from tradingagents.scheduled.config import SiteSettings
from tradingagents.scheduled.site import _build_paper_performance_page, _render_index_page

NOW = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)


def _position(conn, market, ticker, name, qty, buy, cur, opened, mode="shadow"):
    conn.execute(
        "INSERT INTO autotrader_positions (market,ticker,display_name,sector,mode,quantity,buy_price,current_price,"
        "peak_price,stop_loss,target_price,slot_fraction,runner_active,buy_score,regime,source_run_id,opened_at,updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (market, ticker, name, "", mode, qty, buy, cur, cur, buy * 0.95, buy * 1.1, 0.7, 0, 7.0, "mixed", "run", opened, opened))


def _trade(conn, market, ticker, name, qty, buy, sell, pnl, ret, opened, closed, mode="shadow"):
    conn.execute(
        "INSERT INTO autotrader_trades (intent_id,market,ticker,display_name,sector,mode,quantity,buy_price,sell_price,"
        "fee_and_tax,net_pnl,return_pct,slot_fraction,holding_days,exit_reason,source_run_id,opened_at,closed_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (f"i-{ticker}-{closed}", market, ticker, name, "", mode, qty, buy, sell, 100.0, pnl, ret, 0.7, 1, "목표가 달성", "run", opened, closed))


def _curve(conn, market, mode, day, observed, nav, cash, positions):
    conn.execute(
        "INSERT OR REPLACE INTO autotrader_equity_curve VALUES (?,?,?,?,?,?,?,?,?)",
        (market, mode, day, observed, nav, cash, positions, 0.0, 1))


@pytest.fixture
def archive(tmp_path):
    root = tmp_path / "archive"
    db = root / "paper" / "autotrader.sqlite"
    initialize_autotrader_db(db, AutotraderPolicy())
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE autotrader_accounts SET cash=? WHERE market='KR'", (7_400_000.0,))
        conn.execute("UPDATE autotrader_accounts SET cash=? WHERE market='US'", (9_000.0,))
        _position(conn, "KR", "005930.KS", "삼성전자", 10, 70_000.0, 72_000.0, "2026-12-01T01:00:00+00:00")
        _trade(conn, "KR", "000660.KS", "SK하이닉스", 2, 200_000.0, 210_000.0, 19_000.0, 5.0,
               "2026-11-30T08:00:00+00:00", "2026-12-01T05:00:00+00:00")
        _trade(conn, "KR", "035420.KS", "NAVER", 1, 200_000.0, 190_000.0, -10_100.0, -5.0,
               "2026-11-30T08:00:00+00:00", "2026-12-01T06:00:00+00:00")
        _position(conn, "US", "NVDA", "NVIDIA", 5, 190.0, 200.0, "2026-12-01T15:00:00+00:00")
        _curve(conn, "KR", "kis_vts", "2026-11-25", "2026-11-25T14:00:00+00:00", 10_000_000.0, 10_000_000.0, 0.0)
        _curve(conn, "KR", "shadow", "2026-11-30", "2026-11-30T14:56:00+00:00", 10_000_000.0, 10_000_000.0, 0.0)
        _curve(conn, "KR", "shadow", "2026-12-01", "2026-12-01T14:56:00+00:00", 10_000_000.0 + 8_900.0, 7_400_000.0, 2_608_900.0)
        _curve(conn, "US", "shadow", "2026-12-01", "2026-12-02T03:00:00+00:00", 9_990.0, 9_000.0, 990.0)
        conn.commit()
    return root


def _loader(calls=None):
    def load(symbol, start, end):
        if calls is not None:
            calls.append(symbol)
        base = {"^KS11": 4000.0, "^GSPC": 7000.0, "^IXIC": 24000.0, "KRW=X": 1500.0}[symbol]
        rows, day, step = [], start, 0
        while day <= end:
            if day.weekday() < 5:
                step += 1
                rows.append((day.isoformat(), base * (1 + 0.001 * step)))
            day += timedelta(days=1)
        return rows
    return load


def test_accounts_summarise_the_ledger_per_market_and_skip_idle_modes(archive):
    payload = pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader(), use_cache=False)
    ids = [a["id"] for a in payload["accounts"]]
    assert ids == ["paper-all", "paper-kr-shadow", "paper-us-shadow"]  # kis_vts never traded: not shown
    kr = next(a for a in payload["accounts"] if a["id"] == "paper-kr-shadow")
    assert kr["kind"] == "paper" and kr["currency"] == "KRW"
    s = kr["summary"]
    assert s["positions_value"] == 720_000 and s["cash"] == 7_400_000 and s["nav"] == 8_120_000
    assert s["pnl"] == s["nav"] - s["initial_capital"]
    assert s["realized_pnl"] == pytest.approx(8_900.0)
    assert s["unrealized_pnl"] == pytest.approx(20_000.0)
    assert s["pnl"] == pytest.approx(s["realized_pnl"] + s["unrealized_pnl"] + s["other_pnl"])
    assert kr["stats"]["closed_trades"] == 2 and kr["stats"]["win_rate_pct"] == 50.0
    assert kr["stats"]["profit_factor"] == pytest.approx(1.88, abs=0.01)
    assert kr["holdings"][0]["weight_pct"] == pytest.approx(720_000 / 8_120_000 * 100, abs=0.01)
    sides = [f["side"] for f in kr["fills"]]
    assert sides.count("BUY") == 3 and sides.count("SELL") == 2  # 1 open + 2 closed round trips
    assert kr["fills"][0]["t"] >= kr["fills"][-1]["t"]


def test_curve_starts_at_initial_capital_and_drawdown_is_never_positive(archive):
    payload = pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader(), use_cache=False)
    us = next(a for a in payload["accounts"] if a["id"] == "paper-us-shadow")
    assert us["curve"][0]["nav"] == us["summary"]["initial_capital"]
    assert us["curve"][0]["t"] < us["curve"][1]["t"]
    assert all(point["dd_pct"] <= 0 for point in us["drawdown"])
    assert us["summary"]["max_drawdown_pct"] == min(p["dd_pct"] for p in us["drawdown"])


def test_benchmarks_are_rebased_to_the_close_before_the_account_started(archive):
    payload = pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader(), use_cache=False)
    kr = next(a for a in payload["accounts"] if a["id"] == "paper-kr-shadow")
    by_id = {c["id"]: c for c in kr["comparison"]}
    assert set(by_id) == {"KOSPI", "SPX", "NASDAQ"}
    # KR account started 11-30 23:56 KST, after the KRX close: base is that day's close.
    assert by_id["KOSPI"]["base_date"] == "2026-11-30"
    assert all(point["date"] > "2026-11-30" for point in by_id["KOSPI"]["series"])
    assert by_id["KOSPI"]["excess_pct"] == pytest.approx(kr["summary"]["return_pct"] - by_id["KOSPI"]["return_pct"], abs=0.002)
    us = next(a for a in payload["accounts"] if a["id"] == "paper-us-shadow")
    # US account started 11-30 during the NYSE session: base is the previous close.
    assert next(c for c in us["comparison"] if c["id"] == "SPX")["base_date"] < us["started_at"][:10]


def test_missing_benchmark_data_only_hides_the_comparison(archive):
    def broken(symbol, start, end):
        raise RuntimeError("provider down")

    payload = pp.build_performance_payload(archive, now=NOW, benchmark_loader=broken, use_cache=False)
    assert all(a["comparison"] == [] for a in payload["accounts"])
    assert {a["id"] for a in payload["accounts"]} == {"paper-kr-shadow", "paper-us-shadow"}  # no FX -> no roll-up


def test_failed_refresh_reuses_the_last_cached_series_and_marks_it_stale(archive):
    pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader())  # warms benchmark-cache.json

    def broken(symbol, start, end):
        raise RuntimeError("provider down")

    later = NOW + timedelta(hours=7)  # cache expired -> refresh attempted -> fails -> stale cache
    payload = pp.build_performance_payload(archive, now=later, benchmark_loader=broken)
    kr = next(a for a in payload["accounts"] if a["id"] == "paper-kr-shadow")
    assert kr["comparison"] and all(c["stale"] for c in kr["comparison"])


def test_roll_up_converts_us_money_at_one_fx_rate(archive):
    payload = pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader(), use_cache=False)
    total = payload["accounts"][0]
    kr = payload["accounts"][1]["summary"]
    us = payload["accounts"][2]["summary"]
    fx = total["fx"]["krw_per_usd"]
    assert fx > 1000
    assert total["summary"]["nav"] == round(kr["nav"] + us["nav"] * fx)
    assert total["summary"]["initial_capital"] == round(kr["initial_capital"] + us["initial_capital"] * fx)
    assert total["stats"]["closed_trades"] == 2


def test_real_account_rows_become_a_live_account_in_the_same_shape(archive):
    with sqlite3.connect(archive / "paper" / "autotrader.sqlite") as conn:
        _position(conn, "KR", "005930.KS", "삼성전자", 1, 70_000.0, 71_000.0, "2026-12-02T01:00:00+00:00", mode="kis_live")
        _curve(conn, "KR", "kis_live", "2026-12-02", "2026-12-02T02:00:00+00:00", 10_001_000.0, 9_930_000.0, 71_000.0)
        conn.commit()
    payload = pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader(), use_cache=False)
    live = next(a for a in payload["accounts"] if a["kind"] == "live")
    paper = next(a for a in payload["accounts"] if a["id"] == "paper-kr-shadow")
    assert live["id"] == "live-kr-kis-live" and live["execution"] == "broker_live"
    assert live["summary"].keys() == paper["summary"].keys()
    assert live["holdings"] and live["curve"] and live["comparison"]
    assert next(a for a in payload["accounts"] if a["id"] == "paper-all")["members"] == ["paper-kr-shadow", "paper-us-shadow"]


def test_public_payload_refuses_identifiers_and_credentials():
    for key in ("account_no", "CANO", "broker_order_no", "intent_id", "app_key", "access_token"):
        with pytest.raises(ValueError):
            pp.assert_public_safe({"accounts": [{"holdings": [{key: "x"}]}]})
    pp.assert_public_safe({"accounts": [{"summary": {"nav": 1}}]})


def test_built_payload_has_no_private_fields_or_order_numbers(archive):
    with sqlite3.connect(archive / "paper" / "autotrader.sqlite") as conn:
        conn.execute("INSERT INTO autotrader_order_intents VALUES ('secret-intent','KR','005930.KS','BUY','shadow',1,1,'SHADOW-KR-99','SUBMITTED','r',?,?)",
                     ("2026-12-02T01:00:00+00:00",) * 2)
        conn.commit()
    text = json.dumps(pp.build_performance_payload(archive, now=NOW, benchmark_loader=_loader(), use_cache=False))
    assert "secret-intent" not in text and "SHADOW-KR" not in text


def test_page_embeds_the_payload_safely_and_is_self_contained(archive, tmp_path):
    with sqlite3.connect(archive / "paper" / "autotrader.sqlite") as conn:
        conn.execute("UPDATE autotrader_positions SET display_name='</script><b>x' WHERE ticker='NVDA'")
        conn.commit()
    site = tmp_path / "site"
    index = pp.build_public_paper_performance(archive, site, now=NOW, benchmark_loader=_loader(), use_cache=False)
    html = index.read_text(encoding="utf-8")
    assert html.count("</script>") == 2  # data block + app script; the injected one is escaped
    assert "src=" not in html and "href=\"http" not in html and "@import" not in html
    document = json.loads((site / "paper" / "performance.json").read_text(encoding="utf-8"))
    assert document["schema"] == pp.SCHEMA
    assert document["accounts"][0]["id"] == "paper-all"


def test_site_builder_is_opt_in_and_never_raises(archive, tmp_path, monkeypatch):
    site = tmp_path / "site"
    assert _build_paper_performance_page(archive, site, SiteSettings()) is False
    assert not (site / "paper").exists()
    assert _build_paper_performance_page(tmp_path / "empty", site, SiteSettings(publish_paper_performance=True)) is False

    def boom(*args, **kwargs):
        raise RuntimeError("x")

    monkeypatch.setattr(pp, "build_public_paper_performance", boom)
    assert _build_paper_performance_page(archive, site, SiteSettings(publish_paper_performance=True)) is False
    assert not (site / "paper").exists()


def test_index_links_the_page_only_when_it_was_built():
    assert "paper/index.html" in _render_index_page([], SiteSettings(), paper_performance_page=True)
    assert "paper/index.html" not in _render_index_page([], SiteSettings())
