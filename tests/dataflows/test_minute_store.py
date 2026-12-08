from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
from unittest.mock import Mock

import pytest
import requests

from tradingagents.dataflows import minute_store as store
from tradingagents.portfolio import kis


DAY = "2026-11-30"
NOW = datetime(2026, 12, 1, 2, tzinfo=timezone.utc)


def kr(clock, day="20261130", price="100"):
    return {"stck_bsop_date": day, "stck_cntg_hour": clock, "stck_oprc": price, "stck_hgpr": price,
            "stck_lwpr": price, "stck_prpr": price, "cntg_vol": "500"}


def us(day, clock, price="100.5"):
    return {"xymd": day, "xhms": clock, "open": price, "high": price, "low": price, "last": price, "evol": "5"}


@pytest.fixture
def cli(monkeypatch, tmp_path, capsys):
    def forbid_network(*args, **kwargs):
        pytest.fail("Unexpected network request in minute-store fixture")

    monkeypatch.setattr(requests.sessions.Session, "request", forbid_network)
    now = [NOW]
    monkeypatch.setattr(store, "_now", lambda: now[0])
    monkeypatch.setenv("TRADINGAGENTS_ARCHIVE_DIR", str(tmp_path / "archive"))
    client = Mock(spec=kis.KisClient)
    factory = Mock(return_value=client)
    monkeypatch.setattr(kis.KisClient, "from_api_keys", factory)
    root = tmp_path / "output"

    def invoke(*flags, command="collect", market="KR", day=DAY):
        code = store.main([command, "--market", market, "--date", day, "--root", str(root), *flags])
        summary = json.loads(capsys.readouterr().out)
        return code, json.loads(Path(summary["note"]).read_text(encoding="utf-8"))

    return root, now, client, factory, invoke


def test_domestic_pages_validate_session_date_clocks_and_duplicates(cli):
    root, _, client, factory, invoke = cli
    client.domestic_time_dailychartprice.side_effect = [
        ({"output2": [kr("130100"), kr("153000"), kr("153100"), kr("120000", "20261127"),
                      kr("120000", "20261202"), kr(None), kr("130900", "20261131")]}, {"tr_cont": "M"}),
        ({"output2": [kr("090000"), kr("085900"), kr("130000"), kr("130100"),
                      kr("120000"), kr("120000", price="101"), kr("110000", price="nan")]}, {}),
    ]
    code, note = invoke("--tickers", "005930.KS", "005930")
    assert code == 0
    factory.assert_called_once_with(environment="real", min_request_interval_seconds=1.05)
    assert [call.kwargs for call in client.domestic_time_dailychartprice.call_args_list] == [
        {"day": date(2026, 11, 30), "input_hour": "153000"}, {"day": date(2026, 11, 30), "input_hour": "130000"},
    ]
    bars = store.load_minute_bars(root, "KR", "005930.KS", date(2026, 11, 30))
    assert [bar.timestamp.isoformat() for bar in bars] == [
        f"{DAY}T{time}+09:00" for time in ("09:00:00", "13:00:00", "13:01:00", "15:30:00")
    ]
    assert bars[0].source == "kis:FHKST03010230"
    assert (bars[0].open, bars[0].close, bars[0].volume, bars[0].fetched_at) == (100, 100, 500, NOW)
    assert note["fetches"][0]["rejected"] == {
        "outside_regular_session": 2, "outside_requested_dates": 1, "future_or_unfinished": 1,
        "missing_or_invalid_time": 2, "duplicate_timestamp": 1, "conflicting_timestamp": 2, "invalid_ohlcv": 1,
    }
    path = root / "KR" / DAY / "005930.jsonl.gz"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == Path(f"{path}.sha256").read_text().strip()
    assert len(gzip.decompress(path.read_bytes()).splitlines()) == 4
    saved = json.loads(Path(f"{path}.note.json").read_text(encoding="utf-8"))
    assert len(saved["input_sha256"]["page_rows"]) == len(saved["input_sha256"]["universe"]) == 64
    assert saved["parameters"]["session_close"].endswith("15:30:00+09:00")
    assert saved["code_revision"] == note["code_revision"]
    assert {"head", "dirty"} <= saved["code_revision"].keys()


def test_us_backfill_uses_local_keyb_and_early_close(cli):
    root, _, client, _, invoke = cli
    client.overseas_time_itemchartprice.side_effect = [
        ({"output2": []}, {}),
        ({"output2": [us("20261130", "160000"), us("20261130", "093000"), us("20261130", "160100"),
                      us("20261202", "090000")]}, {"tr_cont": "F"}),
        ({"output2": [us("20261127", "130000"), us("20261127", "093000"), us("20261127", "130100"),
                      us("20261130", "093000"), {"tymd": "20261127", "xhms": "120000"}]}, {}),
    ]
    code, note = invoke("--tickers", "BRK/B", "--days", "4", command="backfill", market="US")
    assert code == 0
    calls = client.overseas_time_itemchartprice.call_args_list
    assert all(call.args == ("BRK/B",) and call.kwargs["nmin"] == "1" for call in calls)
    assert [call.kwargs["exchange"] for call in calls] == ["NAS", "NYS", "NYS"]
    assert calls[1].kwargs.get("keyb", "") == ""
    assert calls[2].kwargs == {"exchange": "NYS", "nmin": "1", "nrec": "120", "include_previous": "1",
                               "next_flag": "1", "keyb": "20261130092900"}
    assert note["fetches"][0]["dates"] == [DAY, "2026-11-27"]
    assert note["fetches"][0]["rejected"] == {"outside_regular_session": 2, "future_or_unfinished": 1,
                                               "missing_or_invalid_time": 1, "duplicate_timestamp": 1}
    prior = store.load_minute_bars(root, "US", "brk.b", "2026-11-27")
    assert [bar.timestamp.isoformat() for bar in prior] == [
        "2026-11-27T09:30:00-05:00", "2026-11-27T13:00:00-05:00",
    ]
    assert all(bar.source == "kis:HHDFS76950200:NYS" for bar in prior)
    assert len(store.load_minute_bars(root, "US", "BRK-B", DAY)) == 2


@pytest.mark.parametrize("alias", ["BRK-A", "BRK.A", "BRK/A", "BRK A"])
def test_us_class_a_share_is_requested_with_the_kis_slash_symbol(cli, alias):
    root, _, client, _, invoke = cli
    client.overseas_time_itemchartprice.side_effect = lambda symbol, **_: (
        {"output2": [us("20261130", "160000"), us("20261130", "093000")] if symbol == "BRK/A" else []}, {})
    code, note = invoke("--tickers", alias, market="US")
    assert code == 0
    assert {call.args for call in client.overseas_time_itemchartprice.call_args_list} == {("BRK/A",)}
    assert note["fetches"][0]["ticker"] == "BRK-A"
    assert len(store.load_minute_bars(root, "US", "BRK-A", DAY)) == 2


def test_failed_page_does_not_publish_partial_file(cli):
    root, _, client, _, invoke = cli
    client.overseas_time_itemchartprice.return_value = ({"output2": [us("20261130", "140000")]}, {})
    code, note = invoke("--tickers", "SPY", market="US")
    assert code == 1
    assert note["fetches"][0]["stop"] == "cursor_stalled"
    assert note["fetches"][0]["rejected"] == {"duplicate_timestamp": 1}
    assert store.load_minute_bars(root, "US", "SPY", DAY) == []


def test_kr_alphanumeric_ticker_uses_same_path_and_api_code(cli):
    root, _, client, _, invoke = cli
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000")]}, {})
    code, note = invoke("--tickers", "A00104K.KS", "00104k")
    assert code == 0
    assert note["universe"][DAY]["tickers"] == ["00104K"]
    client.domestic_time_dailychartprice.assert_called_once_with("00104K", day=date.fromisoformat(DAY), input_hour="153000")
    assert (root / "KR" / DAY / "00104K.jsonl.gz").is_file()
    assert store.load_minute_bars(root, "KR", "00104K.KS", DAY)[0].open == 100


@pytest.mark.parametrize("market,ticker", [("KR", "005930"), ("US", "SPY")])
def test_empty_success_leaves_date_available_for_retry(cli, market, ticker):
    root, _, client, _, invoke = cli
    client.domestic_time_dailychartprice.return_value = ({}, {})
    client.overseas_time_itemchartprice.return_value = ({"output2": []}, {})
    code, note = invoke("--tickers", ticker, market=market)
    assert code == 0
    assert note["fetches"][0]["outputs"] == [{"day": DAY, "bars": 0, "status": "empty"}]
    assert not (root / market / DAY).exists()


@pytest.mark.parametrize("market,day,reason", [
    ("KR", "2026-12-01", "closed_or_unfinished"),
    ("US", "2026-11-26", "closed_or_unfinished"),
    ("US", "2026-10-01", "outside_retention"),
    ("KR", "2025-11-30", "outside_retention"),
])
def test_closed_unfinished_or_out_of_retention_skips_auth(cli, market, day, reason):
    _, _, _, factory, invoke = cli
    code, note = invoke("--tickers", "005930" if market == "KR" else "SPY", market=market, day=day)
    assert code == 0
    assert note["no_sessions"] == reason
    factory.assert_not_called()


def test_future_date_and_path_ticker_fail_before_auth(cli):
    _, _, _, factory, invoke = cli
    with pytest.raises(SystemExit, match="2"):
        invoke("--tickers", "SPY", market="US", day="2026-12-01")
    with pytest.raises(SystemExit, match="2"):
        invoke("--tickers", "../outside", market="US")
    factory.assert_not_called()


def test_rerun_preserves_original_and_writes_one_conflict(cli):
    root, now, client, _, invoke = cli
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000")]}, {})
    assert invoke("--tickers", "005930")[0] == 0
    path = root / "KR" / DAY / "005930.jsonl.gz"
    initial = path.read_bytes(), Path(f"{path}.sha256").read_bytes(), Path(f"{path}.note.json").read_bytes()
    now[0] += timedelta(minutes=1)
    _, note = invoke("--tickers", "005930")
    assert note["fetches"][0]["outputs"][0]["status"] == "unchanged"
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000", price="101")]}, {})
    _, note = invoke("--tickers", "005930")
    conflict = root / note["fetches"][0]["outputs"][0]["path"]
    assert note["fetches"][0]["outputs"][0]["status"] == "conflict"
    now[0] += timedelta(minutes=1)
    assert invoke("--tickers", "005930")[0] == 0
    assert list(path.parent.glob("*.conflict.*.jsonl.gz")) == [conflict]
    assert json.loads(gzip.decompress(store._native_path(conflict).read_bytes()))["close"] == 101
    assert initial == (path.read_bytes(), Path(f"{path}.sha256").read_bytes(), Path(f"{path}.note.json").read_bytes())
    assert store.load_minute_bars(root, "KR", "005930", DAY)[0].fetched_at == NOW


@pytest.mark.parametrize("corrupt", ["digest_missing", "gzip_changed", "invalid_json"])
def test_load_requires_checksum_and_valid_rows(cli, corrupt):
    root, _, client, _, invoke = cli
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000")]}, {})
    assert invoke("--tickers", "005930")[0] == 0
    path = root / "KR" / DAY / "005930.jsonl.gz"
    checksum = Path(f"{path}.sha256")
    if corrupt == "digest_missing":
        checksum.unlink()
    elif corrupt == "gzip_changed":
        path.write_bytes(b"altered bytes")
    else:
        content = gzip.compress(b'{"timestamp":"2026-12-01T09:00:00+09:00"}\n')
        path.write_bytes(content)
        checksum.write_text(hashlib.sha256(content).hexdigest())
    with pytest.raises(store.MinuteStoreIntegrityError, match="Cannot verify"):
        store.load_minute_bars(root, "KR", "005930", DAY)


def test_interrupted_publication_can_be_retried(cli, monkeypatch):
    root, _, client, _, invoke = cli
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000")]}, {})
    write = store.atomic_write_bytes

    def interrupt(path, content):
        if path.suffix == ".gz":
            raise OSError("fixture interrupted before gzip publication")
        write(path, content)

    with monkeypatch.context() as patch:
        patch.setattr(store, "atomic_write_bytes", interrupt)
        assert invoke("--tickers", "005930")[0] == 1
    assert store.load_minute_bars(root, "KR", "005930", DAY) == []
    assert invoke("--tickers", "005930")[0] == 0
    assert len(store.load_minute_bars(root, "KR", "005930", DAY)) == 1


def test_concurrent_writers_keep_single_canonical_file(tmp_path):
    day = date.fromisoformat(DAY)
    stamp = datetime.fromisoformat(f"{DAY}T09:00:00+09:00")

    def publish(price):
        bars = [store.MinuteBar(stamp, price, price, price, price, 5, "fixture", NOW)]
        return store._publish(tmp_path.resolve(), "KR", "005930", day, bars, {})["status"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(publish, [100, 101])) == ["conflict", "written"]
    assert len(store.load_minute_bars(tmp_path, "KR", "005930", day)) == 1


def _archive_run(root, run_id, market, finished_at, ticker):
    run = root / "runs" / "2026" / run_id
    candidates = run / "portfolio-private" / "portfolio_candidates.json"
    candidates.parent.mkdir(parents=True)
    manifest = {"finished_at": finished_at, "settings": {"market": market}, "status": "success"}
    (run / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    candidates.write_text(json.dumps({"candidates": [{"canonical_ticker": ticker}, {}]}), encoding="utf-8")
    return candidates


def test_default_universe_uses_archive_candidates_shadow_and_benchmark(cli, tmp_path):
    root, _, client, _, invoke = cli
    archive = tmp_path / "archive"
    candidates = _archive_run(archive, "20261130T000000_day", "KR", "2026-11-30T15:00:00+09:00", "005930.KS")
    _archive_run(archive, "20261129T120000_prior", "KR", "2026-11-29T23:10:00+09:00", "000660.KS")
    _archive_run(archive, "20261201T000000_later", "KR", "2026-12-01T09:10:00+09:00", "035420.KS")
    _archive_run(archive, "20261129T090000_naive", "KR", "2026-11-29T12:10:00", "035720.KS")
    _archive_run(archive, "20261128T090000_other", "US", "2026-11-28T14:00:00+09:00", "111111")
    ledger = archive / "paper" / "autotrader.sqlite"
    ledger.parent.mkdir()
    with closing(sqlite3.connect(ledger)) as db:
        db.executescript("""
            CREATE TABLE autotrader_positions (ticker, market, mode, quantity, opened_at);
            CREATE TABLE autotrader_trades (ticker, market, mode, quantity, opened_at, closed_at);
            INSERT INTO autotrader_positions VALUES
                ('005380.KS','KR','shadow',3,'2026-11-28T09:00:00+09:00'),
                ('000270.KS','KR','shadow',3,'2026-12-01T09:00:00+09:00'),
                ('012450.KS','KR','kis_live',3,'2026-11-28T09:00:00+09:00');
            INSERT INTO autotrader_trades VALUES
                ('373220.KS','KR','shadow',3,'2026-11-27T09:00:00+09:00','2026-11-30T12:01:00+09:00'),
                ('247540.KQ','KR','shadow',3,'2026-11-27T09:00:00+09:00','2026-11-29T10:00:00+09:00');
        """)
    before = ledger.read_bytes()
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000")]}, {})
    code, note = invoke()
    assert code == 0
    assert note["universe"][DAY]["tickers"] == ["000660", "005380", "005930", "069500", "373220"]
    assert note["universe"][DAY]["invalid_tickers"] == 2
    assert len(note["universe"][DAY]["shadow_input_sha256"]) == 64
    hashes = {entry["run_id"]: entry["candidates_sha256"] for entry in note["universe"][DAY]["candidate_inputs"]}
    assert hashes["20261130T000000_day"] == hashlib.sha256(candidates.read_bytes()).hexdigest()
    assert ledger.read_bytes() == before and list(ledger.parent.iterdir()) == [ledger]
    assert len(list((root / "KR" / DAY).glob("*.jsonl.gz"))) == 5
    _, note = invoke("--from-archive", str(archive), "--lookback-days", "1")
    assert note["universe"][DAY]["tickers"] == ["005380", "005930", "069500", "373220"]


def _collection_history(state):
    receipt = json.loads((state / "health" / "minute-collection.json").read_text(encoding="utf-8"))
    assert receipt["schema"] == "tradingagents.minute-collection/v1"
    return receipt["markets"]


def test_scheduled_collection_adds_only_eligible_shadow_queue_entries(cli, tmp_path):
    _, _, client, _, invoke = cli
    archive, state = tmp_path / "archive", tmp_path / "state"
    _archive_run(archive, "20261126_boundary", "US", "2026-11-26T12:00:00-05:00", "NVDA")
    _archive_run(archive, "20261125_too_old", "US", "2026-11-25T12:00:00-05:00", "IBM")
    _archive_run(archive, "20261130_future", "US", "2026-11-30T22:00:00-05:00", "F")
    ledger = archive / "paper" / "autotrader.sqlite"
    ledger.parent.mkdir()
    created, updated, expires = "2026-11-30T16:30:00-05:00", "2026-11-30T16:31:00-05:00", "2026-12-01T16:30:00-05:00"
    with closing(sqlite3.connect(ledger)) as db, db:
        db.executescript("""
            CREATE TABLE autotrader_positions (ticker, market, mode, quantity, opened_at);
            CREATE TABLE autotrader_trades (ticker, market, mode, quantity, opened_at, closed_at);
            CREATE TABLE autotrader_pending_entries (ticker, market, mode, status, created_at, updated_at, expires_at);
            INSERT INTO autotrader_positions VALUES ('MSFT','US','shadow',3,'2026-11-30T11:00:00-05:00');
        """)
        db.executemany("INSERT INTO autotrader_pending_entries VALUES (?, ?, ?, ?, ?, ?, ?)", [
            ("AAPL", "US", "shadow", "QUEUED", created, updated, expires),
            ("aapl", "US", "shadow", "QUEUED", created, updated, expires),
            ("MSFT", "US", "shadow", "QUEUED", created, updated, expires),
            ("META", "US", "shadow", "QUEUED", "2026-11-30T22:00:00-05:00",
             "2026-11-30T22:00:00-05:00", expires),
            ("AMZN", "US", "shadow", "QUEUED", created, "2026-11-30T22:00:00-05:00", expires),
            ("TSLA", "US", "shadow", "QUEUED", created, updated, updated),
            ("GOOG", "US", "shadow", "EXECUTED", created, updated, expires),
            ("JPM", "US", "shadow", "QUEUED", created, None, expires),
            ("NKE", "US", "shadow", "QUEUED", created, updated, "invalid"),
            ("ORCL", "US", "kis_live", "QUEUED", created, updated, expires),
            ("005930", "KR", "shadow", "QUEUED", created, updated, expires),
        ])
    before = ledger.read_bytes()
    client.overseas_time_itemchartprice.return_value = ({"output2": [us("20261130", "093000")]}, {})
    _, default_note = invoke("--from-archive", str(archive), market="US")
    assert default_note["universe"][DAY]["tickers"] == ["MSFT", "NVDA", "SPY"]

    code, note = invoke("--from-archive", str(archive), "--state-dir", str(state), market="US")
    assert code == 0
    assert note["universe"][DAY]["tickers"] == ["AAPL", "MSFT", "NVDA", "SPY"]
    assert len(note["universe"][DAY]["shadow_pending_sha256"]) == 64
    assert _collection_history(state)["US"][DAY] == {
        "status": "success", "started_at": NOW.isoformat(), "finished_at": NOW.isoformat(),
        "ticker_count": 4, "bar_count": 4, "failed_tickers": [],
    }
    assert ledger.read_bytes() == before and list(ledger.parent.iterdir()) == [ledger]


def test_scheduled_summary_counts_failures_and_replaces_same_day(cli, tmp_path):
    _, _, client, _, invoke = cli
    archive, state = tmp_path / "archive", tmp_path / "state"
    _archive_run(archive, "20261130_us", "US", "2026-11-30T12:00:00-05:00", "AAPL")
    _archive_run(archive, "20261130_kr_a", "KR", "2026-11-30T12:00:00+09:00", "005930")
    _archive_run(archive, "20261130_kr_b", "KR", "2026-11-30T12:00:00+09:00", "000660")
    flags = ("--from-archive", str(archive), "--state-dir", str(state))
    client.overseas_time_itemchartprice.return_value = ({"output2": [us("20261130", "093000")]}, {})
    assert invoke(*flags, market="US")[0] == 0
    client.domestic_time_dailychartprice.side_effect = [
        kis.KisApiError("fixture request failure"), ({}, {}), ({"output2": [kr("090000"), kr("090100")]}, {}),
    ]
    assert invoke(*flags)[0] == 1
    row = _collection_history(state)["KR"][DAY]
    assert (row["status"], row["ticker_count"], row["bar_count"], row["failed_tickers"]) == (
        "failed", 3, 2, ["000660", "005930"],
    )

    client.domestic_time_dailychartprice.side_effect = None
    client.domestic_time_dailychartprice.return_value = ({"output2": [kr("090000"), kr("090100")]}, {})
    assert invoke(*flags)[0] == 0
    assert invoke(*flags, market="US", day="2026-11-26")[0] == 0  # Thanksgiving
    markets = _collection_history(state)
    assert set(markets["KR"]) == set(markets["US"]) == {DAY}
    assert markets["KR"][DAY]["status"] == "success"
    assert markets["KR"][DAY]["bar_count"] == 6  # includes the unchanged benchmark
    assert markets["US"][DAY]["status"] == "success"


def test_scheduled_summary_records_startup_failure_without_error_text(cli, tmp_path):
    _, _, _, factory, invoke = cli
    archive, state = tmp_path / "archive", tmp_path / "state"
    archive.mkdir()
    factory.side_effect = ValueError("fixture sensitive error text")
    with pytest.raises(SystemExit, match="2"):
        invoke("--from-archive", str(archive), "--state-dir", str(state))
    row = _collection_history(state)["KR"][DAY]
    assert row == {"status": "failed", "started_at": NOW.isoformat(), "finished_at": NOW.isoformat(),
                   "ticker_count": 1, "bar_count": 0, "failed_tickers": ["069500"], "error_type": "ValueError"}


def test_kis_history_gets_reuse_token_and_pace_retries(monkeypatch):
    elapsed, starts = [100.0], []
    monkeypatch.setattr(kis, "monotonic", lambda: elapsed[0])
    monkeypatch.setattr(kis, "sleep", lambda delay: elapsed.__setitem__(0, elapsed[0] + delay))
    monkeypatch.setenv("KIS_API_MAX_RETRIES", "3")
    session = Mock(spec=requests.Session)
    session.post.return_value.json.return_value = {"access_token": "fixture", "expires_in": 3600}
    session.post.return_value.status_code = 200

    def reply(**request):
        starts.append(elapsed[0])
        response = Mock(status_code=429 if len(starts) == 1 else 200, headers={})
        response.json.return_value = {"rt_cd": "0", "output2": []}
        assert request["method"] == "GET"
        assert request["url"].endswith("/quotations/inquire-time-dailychartprice")
        assert request["headers"]["tr_id"] == "FHKST03010230"
        assert request["headers"]["authorization"] == "Bearer fixture"
        assert request["params"] == {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": "005930",
                                     "FID_INPUT_DATE_1": "20261130", "FID_INPUT_HOUR_1": "153000",
                                     "FID_PW_DATA_INCU_YN": "Y", "FID_FAKE_TICK_INCU_YN": ""}
        return response

    session.request.side_effect = reply
    client = kis.KisClient(app_key="test", app_secret="test", session=session, token_file_cache_enabled=False,
                           min_request_interval_seconds=1.05)
    for _ in range(2):
        client.domestic_time_dailychartprice("005930", day=date.fromisoformat(DAY), input_hour="153000")
    session.post.assert_called_once()
    assert starts == pytest.approx([101.05, 102.10, 103.15])
