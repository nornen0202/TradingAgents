"""Offline tests for the private real-account fill archive (R8b).

No network: the broker client is a Mock and every archive is a tmp fixture.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from tests.portfolio.test_account_performance import _build_report
from tradingagents.portfolio.performance import engine as performance_engine
from tradingagents.portfolio.performance import fill_archive
from tradingagents.portfolio.performance.fill_archive import (
    FILL_ARCHIVE_FILENAME,
    FILL_ARCHIVE_SCHEMA,
    FillCapture,
    write_fill_archive,
)
from tradingagents.scheduled import mobile_site
from tradingagents.scheduled.config import SiteSettings
from tradingagents.scheduled.mobile_site import build_mobile_site
from tradingagents.scheduled.site import _is_public_portfolio_download, build_site
from tradingagents.scheduled.trade_journal import FILLS_UNAVAILABLE_KO, load_archived_fills

BENCHMARKS = {
    "KOSPI": [{"date": "2026-01-01", "close": 100}, {"date": "2026-04-01", "close": 110}],
    "KOSDAQ": [{"date": "2026-01-01", "close": 100}, {"date": "2026-04-01", "close": 100}],
}
US_BENCHMARKS = {
    "SPY": [{"date": "2026-01-01", "close": 100}, {"date": "2026-04-01", "close": 110}],
    "QQQ": [{"date": "2026-01-01", "close": 100}, {"date": "2026-04-01", "close": 100}],
}
ACCOUNT_NO = "12345678"  # the fixture profile's fake account number (see _build_report)
_FORBIDDEN_KEY = re.compile(r"cano|acnt|account|token|secret|cash|balance|dnca|amt|amount|_krw|evlu|brno", re.I)


def _domestic(ord_dt="20260302", odno="0000111", side="02", qty="10", price="71000", tmd="093001", **extra):
    return {
        "ord_dt": ord_dt, "odno": odno, "ord_gno_brno": "06010", "pdno": "005930", "prdt_name": "삼성전자",
        "sll_buy_dvsn_cd": side, "ord_qty": qty, "ord_unpr": price, "ord_tmd": tmd, "tot_ccld_qty": qty,
        "avg_prvs": price, "tot_ccld_amt": "710000", "CANO": ACCOUNT_NO,
        "dnca_tot_amt": "999999", **extra,
    }


def _kis_client(fills=None, *, fills_error=None):
    client = Mock()
    if fills_error is not None:
        client.fetch_domestic_order_fills.side_effect = fills_error
    else:
        client.fetch_domestic_order_fills.return_value = list(fills or [])
    client.fetch_domestic_period_profit.return_value = ([], {})
    client.fetch_domestic_period_trade_profit.return_value = ([], {})
    client.fetch_domestic_period_rights.return_value = []
    client.fetch_domestic_cashflow_ledger.return_value = []
    return client


def _run_engine(tmp_path, client, **kwargs):
    with patch("tradingagents.portfolio.kis.KisClient.from_api_keys", return_value=client):
        payload = _build_report(tmp_path, market_scope=kwargs.pop("market_scope", "kr"), broker="kis",
                                benchmarks=kwargs.pop("benchmarks", BENCHMARKS), **kwargs)
    private = next((tmp_path / "archive" / "runs" / "2026").glob("*-current")) / "portfolio-private"
    return payload, private


def _walk_keys(value, path="$"):
    if isinstance(value, dict):
        for key, item in value.items():
            yield f"{path}.{key}", str(key)
            yield from _walk_keys(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_keys(item, f"{path}[{index}]")


# ---------------------------------------------------------------------------
# engine side: write the in-process fills, nothing more
# ---------------------------------------------------------------------------


def test_engine_archives_the_fills_it_already_fetched_without_identifiers_or_cash(tmp_path):
    client = _kis_client([_domestic(), _domestic(ord_dt="20260305", odno="0000222", side="01", qty="4", price="75500", tmd="101500")])
    payload, private = _run_engine(tmp_path, client)
    archive = json.loads((private / FILL_ARCHIVE_FILENAME).read_text(encoding="utf-8"))
    assert archive["schema"] == FILL_ARCHIVE_SCHEMA and archive["market"] == "KR" and archive["complete"] is True
    assert archive["as_of"] == "2026-04-01T09:00:00+09:00" and archive["query_end"] == "2026-04-01"
    assert archive["fill_count"] == 2 and archive["rejected"] == {}
    first, second = archive["fills"]
    assert first == {
        "date": "2026-03-02", "executed_at": None, "market": "KR", "ticker": "005930", "side": "BUY",
        "quantity": 10.0, "price": 71000.0, "currency": "KRW", "fill_id": "KR-20260302-0000111",
        "source_endpoint": "domestic_order_fills", "observed_at": first["observed_at"],
    }
    assert second["side"] == "SELL" and second["quantity"] == 4.0 and second["price"] == 75500.0
    for path, key in _walk_keys(archive):
        assert not _FORBIDDEN_KEY.search(key), path
    text = (private / FILL_ARCHIVE_FILENAME).read_text(encoding="utf-8")
    assert ACCOUNT_NO not in text and "999999" not in text and "06010" not in text
    # the public performance payload carries no trace of the archive
    assert "fill_archive" not in payload and "account_fills" not in json.dumps(payload)
    private_report = json.loads((private / "account_performance_report.json").read_text(encoding="utf-8"))
    assert private_report["fill_archive"] == {"status": "written", "fill_count": 2, "rejected": {}}


def test_archiving_adds_no_broker_call(tmp_path, monkeypatch):
    with_archive = _kis_client([_domestic()])
    _run_engine(tmp_path / "a", with_archive)
    monkeypatch.setattr(performance_engine, "write_fill_archive", lambda *a, **k: {"status": "skipped"})
    without_archive = _kis_client([_domestic()])
    _run_engine(tmp_path / "b", without_archive)
    assert [call[0] for call in with_archive.method_calls] == [call[0] for call in without_archive.method_calls]
    assert with_archive.fetch_domestic_order_fills.call_count == 1


def test_overseas_fill_rows_use_the_fill_fields_and_currency(tmp_path):
    client = Mock()
    client.fetch_overseas_order_fills.return_value = [{
        "ord_dt": "20260303", "odno": "0030001", "pdno": "aapl", "sll_buy_dvsn_cd": "02", "ft_ord_qty": "5",
        "ft_ord_unpr3": "190", "ft_ccld_qty": "3", "ft_ccld_unpr3": "189.5", "ft_ccld_amt3": "568.5",
        "tr_crcy_cd": "USD", "ovrs_excg_cd": "NASD", "ord_tmd": "103000",
    }, {"ord_dt": "20260303", "odno": "0030002", "pdno": "MSFT", "sll_buy_dvsn_cd": "02", "ft_ord_qty": "2", "ft_ccld_qty": "0", "ft_ccld_unpr3": "0"}]
    client.fetch_overseas_period_transactions.return_value = []
    client.fetch_overseas_period_profit.return_value = ([], {})
    _, private = _run_engine(tmp_path, client, market_scope="us", benchmarks=US_BENCHMARKS)
    archive = json.loads((private / FILL_ARCHIVE_FILENAME).read_text(encoding="utf-8"))
    assert archive["market"] == "US" and archive["fill_count"] == 1 and archive["rejected"] == {"malformed": 1}
    row = archive["fills"][0]
    assert (row["ticker"], row["quantity"], row["price"], row["currency"], row["source_endpoint"]) == ("AAPL", 3.0, 189.5, "USD", "overseas_order_fills")


def test_empty_fill_response_is_archived_as_no_fills(tmp_path):
    _, private = _run_engine(tmp_path, _kis_client([]))
    archive = json.loads((private / FILL_ARCHIVE_FILENAME).read_text(encoding="utf-8"))
    assert archive["fills"] == [] and archive["fill_count"] == 0 and archive["complete"] is True


def test_malformed_future_and_duplicate_rows_are_dropped_and_counted(tmp_path):
    rows = [
        _domestic(),
        _domestic(),  # same order number on the same day (e.g. a repeated page)
        _domestic(odno="", tmd="100000"),
        _domestic(odno="", tmd="100000"),  # identical rows without an id both remain
        _domestic(ord_dt="20260402", odno="0000999"),  # after the run's as-of day
        _domestic(ord_dt="2026-13-40", odno="0000555"),
        _domestic(odno="0000666", side="99"),
        _domestic(odno="0000777", qty="0"),
        _domestic(odno="0000888", price="abc"),
    ]
    _, private = _run_engine(tmp_path, _kis_client(rows))
    archive = json.loads((private / FILL_ARCHIVE_FILENAME).read_text(encoding="utf-8"))
    assert archive["fill_count"] == 3
    assert archive["rejected"] == {"duplicate": 1, "future": 1, "malformed": 4}
    assert all(row["date"] <= "2026-04-01" for row in archive["fills"])


def test_failed_fill_endpoint_writes_no_partial_archive_and_keeps_the_result(tmp_path):
    payload, private = _run_engine(tmp_path, _kis_client(fills_error=RuntimeError(f"CANO={ACCOUNT_NO} boom")))
    assert not (private / FILL_ARCHIVE_FILENAME).exists()
    report = json.loads((private / "account_performance_report.json").read_text(encoding="utf-8"))
    assert report["fill_archive"] == {"status": "skipped", "reason": "fills_endpoint_failed"}
    assert payload["status"] in {"ok", "partial"}


def test_write_failure_never_fails_or_alters_the_performance_result(tmp_path, monkeypatch):
    baseline, _ = _run_engine(tmp_path / "a", _kis_client([_domestic()]))

    def broken(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(fill_archive, "write_json_atomic", broken)
    failed, private = _run_engine(tmp_path / "b", _kis_client([_domestic()]))
    assert not (private / FILL_ARCHIVE_FILENAME).exists()
    assert not list(private.glob(f".{FILL_ARCHIVE_FILENAME}.*"))
    report = json.loads((private / "account_performance_report.json").read_text(encoding="utf-8"))
    assert report["fill_archive"] == {"status": "failed", "error": "OSError"}
    for payload in (baseline, failed):
        payload.pop("generated_at")
    assert failed == baseline


def test_writer_is_atomic_and_cleans_its_temp_file_on_error(tmp_path, monkeypatch):
    capture = FillCapture()
    capture.record("domestic_order_fills", [_domestic()])
    capture.finished = True
    kwargs = dict(market="KR", as_of="2026-04-01T09:00:00+09:00", end_date=date(2026, 4, 1), query_start=None, query_end=None)
    assert write_fill_archive(tmp_path, capture, **kwargs)["status"] == "written"
    before = (tmp_path / FILL_ARCHIVE_FILENAME).read_bytes()
    monkeypatch.setattr(fill_archive.os, "replace", Mock(side_effect=OSError("locked")))
    assert write_fill_archive(tmp_path, capture, **kwargs) == {"status": "failed", "error": "OSError"}
    assert (tmp_path / FILL_ARCHIVE_FILENAME).read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == [FILL_ARCHIVE_FILENAME]
    unfinished = FillCapture()
    unfinished.record("domestic_order_fills", [_domestic()])
    assert write_fill_archive(tmp_path / "x", unfinished, **kwargs)["reason"] == "fills_endpoint_failed"
    assert write_fill_archive(tmp_path / "x", FillCapture(), **kwargs)["reason"] == "fills_not_fetched"
    assert not (tmp_path / "x").exists()


def test_non_kis_profile_writes_no_archive(tmp_path):
    _build_report(tmp_path, market_scope="kr", benchmarks=BENCHMARKS)
    private = next((tmp_path / "archive" / "runs" / "2026").glob("*-current")) / "portfolio-private"
    assert not (private / FILL_ARCHIVE_FILENAME).exists()


# ---------------------------------------------------------------------------
# reader: newest eligible archive, point in time
# ---------------------------------------------------------------------------

NOW = datetime(2026, 12, 9, 3, tzinfo=timezone.utc)  # KR 12:00 on 12-09, US 22:00 on 12-08


def _fill_row(day="2026-12-07", ticker="AAA", side="BUY", quantity=77, price=98765, **extra):
    return {"date": day, "executed_at": None, "market": "KR", "ticker": ticker, "side": side, "quantity": quantity,
            "price": price, "currency": "KRW", "fill_id": None, "source_endpoint": "domestic_order_fills",
            "observed_at": "2026-12-08T09:00:00+09:00", **extra}


def _write_archive(archive_dir: Path, run_id: str, *, market="KR", as_of="2026-12-08T09:00:00+09:00", fills=None,
                   publish=True, observed_at=None, complete=True, schema=FILL_ARCHIVE_SCHEMA, year="2026"):
    run_dir = archive_dir / "runs" / year / run_id
    private = run_dir / "portfolio-private"
    private.mkdir(parents=True)
    (private / FILL_ARCHIVE_FILENAME).write_text(json.dumps({
        "schema": schema, "market": market, "as_of": as_of, "observed_at": observed_at or as_of, "query_start": "2026-11-01",
        "complete": complete, "fills": [_fill_row(market=market)] if fills is None else fills,
    }), encoding="utf-8")
    manifest = {"run_id": run_id, "settings": {"market": market}, "portfolio": {}}
    if publish is not None:
        manifest["portfolio"]["account_performance"] = {"publish_to_site": publish}
    (run_dir / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run_dir


def test_reader_picks_the_newest_eligible_archive_per_market(tmp_path):
    archive = tmp_path / "archive"
    _write_archive(archive, "old", as_of="2026-12-01T09:00:00+09:00", fills=[_fill_row(ticker="OLD")])
    _write_archive(archive, "new", as_of="2026-12-08T09:00:00+09:00", fills=[_fill_row(ticker="NEW")])
    _write_archive(archive, "future", as_of="2026-12-10T09:00:00+09:00", fills=[_fill_row(ticker="FUTURE")])
    _write_archive(archive, "late-observed", as_of="2026-12-08T10:00:00+09:00",
                   observed_at="2026-12-10T00:00:00+09:00", fills=[_fill_row(ticker="LATE")])
    _write_archive(archive, "private", as_of="2026-12-08T11:00:00+09:00", publish=False, fills=[_fill_row(ticker="PRIV")])
    _write_archive(archive, "unset", as_of="2026-12-08T11:30:00+09:00", publish=None, fills=[_fill_row(ticker="UNSET")])
    _write_archive(archive, "partial", as_of="2026-12-08T12:00:00+09:00", complete=False, fills=[_fill_row(ticker="PART")])
    _write_archive(archive, "schema", as_of="2026-12-08T12:30:00+09:00", schema="other/v0", fills=[_fill_row(ticker="SCH")])
    _write_archive(archive, "us", market="US", as_of="2026-12-08T13:00:00+09:00", fills=[_fill_row(ticker="USX", market="US")])
    loaded = load_archived_fills(archive, "KR", now=NOW)
    assert loaded["status"] == "OK" and loaded["as_of"] == "2026-12-08T09:00:00+09:00"
    assert [row["ticker"] for row in loaded["fills"]] == ["NEW"]
    assert [row["ticker"] for row in load_archived_fills(archive, "US", now=NOW)["fills"]] == ["USX"]


def test_reader_drops_malformed_and_future_rows(tmp_path):
    archive = tmp_path / "archive"
    rows = [
        _fill_row("2026-12-07"),
        _fill_row("2026-12-08", executed_at="2026-12-08T10:00:00+09:00"),
        _fill_row("2026-12-09"),  # after the archive's own as-of day
        _fill_row("2026-12-08", executed_at="2026-12-09T05:00:00+00:00"),  # after now
        _fill_row("2026-12-08", executed_at="not-a-time"),
        _fill_row("12/07/2026"),
        _fill_row(quantity=0),
        _fill_row(price=-1),
        _fill_row(ticker=" "),
        _fill_row(market="US"),
        "not a row",
        None,
    ]
    _write_archive(archive, "r1", fills=rows)
    loaded = load_archived_fills(archive, "KR", now=NOW)
    assert [row["date"] for row in loaded["fills"]] == ["2026-12-07", "2026-12-08"]
    assert loaded["rejected"] == {"future": 2, "malformed": 8}
    assert set(loaded["fills"][0]) == {"date", "executed_at", "market", "ticker", "side", "quantity", "price", "fill_id"}


def test_reader_without_any_archive_or_with_broken_files_is_unavailable(tmp_path):
    assert load_archived_fills(tmp_path / "missing", "KR", now=NOW) == {
        "fills": None, "status": "UNAVAILABLE", "as_of": None, "coverage_start": None, "rejected": {}}
    archive = tmp_path / "archive"
    run_dir = _write_archive(archive, "broken")
    (run_dir / "portfolio-private" / FILL_ARCHIVE_FILENAME).write_text("{broken", encoding="utf-8")
    run_dir2 = _write_archive(archive, "badmanifest", as_of="2026-12-07T09:00:00+09:00")
    (run_dir2 / "run.json").write_text("{broken", encoding="utf-8")
    assert load_archived_fills(archive, "KR", now=NOW)["fills"] is None
    assert load_archived_fills(archive, "XX", now=NOW)["fills"] is None
    assert load_archived_fills(archive, "KR", now=datetime(2026, 12, 9))["fills"] is None


# ---------------------------------------------------------------------------
# site build: private strategy journal only, nothing published
# ---------------------------------------------------------------------------


def _fake_packet(market, **kwargs):
    from tests.scheduled.test_order_card import _fake_packet as order_card_packet

    return order_card_packet(market, **kwargs)


def _fake_sources(archive, payload, **kwargs):
    from tests.scheduled.test_order_card import _fake_sources as order_card_sources

    return order_card_sources(archive, payload, **kwargs)


def _build_mobile(tmp_path, monkeypatch, *, publish=True):
    from tests.scheduled.test_trade_journal import SERIES, performance

    monkeypatch.setattr(mobile_site, "build_surface_packet", _fake_packet)
    monkeypatch.setattr(mobile_site, "load_trade_plan_sources", _fake_sources)
    monkeypatch.setattr(mobile_site, "load_archived_performance",
                        lambda *args, **kwargs: {"publish_to_site": publish, "performance": performance(SERIES)})
    build_mobile_site(site_dir=tmp_path / "site", archive_dir=tmp_path / "archive", as_of=NOW)
    return tmp_path / "site" / "mobile"


def _real_looking_archive(tmp_path):
    archive = tmp_path / "archive"
    _write_archive(archive, "kr-run", fills=[
        _fill_row("2026-12-07", ticker="005930", quantity=7177, price=86421.5, fill_id="KR-20261207-0000111"),
        _fill_row("2026-12-08", ticker="005930", side="SELL", quantity=3313, price=91357.75, fill_id="KR-20261208-0000222"),
    ])
    _write_archive(archive, "us-run", market="US", fills=[
        _fill_row("2026-12-05", ticker="AAPL", market="US", quantity=1319, price=187.3719, currency="USD", fill_id="US-20261205-0030001"),
    ])
    return archive


def test_site_build_feeds_archived_fills_to_the_journal_without_any_amount(tmp_path, monkeypatch):
    _real_looking_archive(tmp_path)
    mobile = _build_mobile(tmp_path, monkeypatch)
    strategy = json.loads((mobile / "strategy.json").read_text(encoding="utf-8"))
    kr = strategy["markets"]["kr"]["trade_journal"]
    us = strategy["markets"]["us"]["trade_journal"]
    assert kr["fills_status"] == "확인" and kr["summary"]["fill_count"] == 2 and kr["fills_reason_ko"] is None
    assert [(line["date"], line["ticker"], line["side"]) for line in kr["journal"]] == [("2026-12-07", "005930", "BUY"), ("2026-12-08", "005930", "SELL")]
    assert kr["fills_archive"] == {"status": "OK", "as_of": "2026-12-08T09:00:00+09:00", "coverage_start": "2026-11-01"}
    assert us["summary"]["fill_count"] == 1 and us["journal"][0]["ticker"] == "AAPL"
    forbidden = re.compile(r"_krw|_usd|amount|value|cash|(?<!re)balance|notional|quantity|fill_id|account", re.I)
    for market in (kr, us):
        for path, key in _walk_keys(market):
            assert not forbidden.search(key) and key not in {"price", "currency"}, path
    for name in ("strategy.json", "public.json"):
        text = (mobile / name).read_text(encoding="utf-8")
        for secret in ("7177", "3313", "1319", "86421", "91357", "187.3719", "0000111", "0030001", "account_fills"):
            assert secret not in text, (name, secret)
    public_text = (mobile / "public.json").read_text(encoding="utf-8")
    assert "trade_journal" not in public_text and "005930" not in json.dumps(json.loads(public_text).get("markets", {}).get("kr", {}).get("trade_journal", ""))


@pytest.mark.parametrize("publish", [False, None])
def test_site_build_never_reads_fills_unless_publish_to_site_is_exactly_true(tmp_path, monkeypatch, publish):
    _real_looking_archive(tmp_path)
    calls = []
    monkeypatch.setattr(mobile_site, "load_archived_fills", lambda *a, **k: calls.append(a) or {"fills": [], "status": "OK"})
    mobile = _build_mobile(tmp_path, monkeypatch, publish=publish)
    assert calls == []
    strategy = json.loads((mobile / "strategy.json").read_text(encoding="utf-8"))
    for key in ("kr", "us"):
        block = strategy["markets"][key]["trade_journal"]
        assert block["journal"] == [] and block["fills_reason_ko"] == "미확인(비공개 설정)" and "fills_archive" not in block


def test_site_build_without_an_archive_keeps_fills_unavailable(tmp_path, monkeypatch):
    mobile = _build_mobile(tmp_path, monkeypatch)
    block = json.loads((mobile / "strategy.json").read_text(encoding="utf-8"))["markets"]["kr"]["trade_journal"]
    assert block["fills_status"] == "미확인" and block["fills_reason_ko"] == FILLS_UNAVAILABLE_KO
    assert block["fills_archive"] == {"status": "UNAVAILABLE", "as_of": None, "coverage_start": None}


def test_full_site_build_never_copies_the_fill_archive(tmp_path):
    archive = tmp_path / "archive"
    run_dir = archive / "runs" / "2026" / "20261208T090000_test"
    private = run_dir / "portfolio-private"
    private.mkdir(parents=True)
    (private / "status.json").write_text(json.dumps({"status": "success", "profile": "kr"}), encoding="utf-8")
    (private / FILL_ARCHIVE_FILENAME).write_text(json.dumps({
        "schema": FILL_ARCHIVE_SCHEMA, "market": "KR", "as_of": "2026-12-08T09:00:00+09:00",
        "observed_at": "2026-12-08T09:00:00+09:00", "complete": True,
        "fills": [_fill_row(ticker="SENTINELTKR", quantity=424242, price=313131, fill_id="KR-20261207-SENTINELID")],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "run_id": "20261208T090000_test", "label": "test", "status": "success",
        "started_at": "2026-12-08T09:00:00+09:00", "finished_at": "2026-12-08T09:05:00+09:00",
        "timezone": "Asia/Seoul", "settings": {"output_language": "Korean", "market": "KR"},
        "summary": {"total_tickers": 0, "successful_tickers": 0, "failed_tickers": 0},
        "warnings": [], "tickers": [],
        "portfolio": {"status": "success", "account_performance": {"enabled": True, "publish_to_site": True}},
    }), encoding="utf-8")
    site = tmp_path / "site"
    build_site(archive, site, SiteSettings())
    assert site.is_dir()
    for path in site.rglob("*"):
        assert path.name != FILL_ARCHIVE_FILENAME and "portfolio-private" not in path.parts, path
        if path.is_file():
            data = path.read_bytes()
            for secret in (b"424242", b"313131", b"SENTINELID", b"account_fills"):
                assert secret not in data, (path, secret)
    assert _is_public_portfolio_download(private / FILL_ARCHIVE_FILENAME) is False


def test_publisher_refuses_a_portfolio_private_path(tmp_path):
    from tradingagents.local_automation import push_site

    site = tmp_path / "site"
    (site / "portfolio-private").mkdir(parents=True)
    (site / "index.html").write_text("ok", encoding="utf-8")
    (site / "pages-snapshot.json").write_text("{}", encoding="utf-8")
    (site / "portfolio-private" / FILL_ARCHIVE_FILENAME).write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="private"):
        push_site(site, tmp_path / "state")
