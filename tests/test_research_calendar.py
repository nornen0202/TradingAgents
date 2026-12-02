from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest

from tradingagents.calendar_access import get_exchange_calendar
from tradingagents.dataflows import minute_store
from tradingagents.eval.decision_scores import evaluation_sessions, exchange_sessions
from tradingagents.research_calendar import research_sessions


SEOUL = ZoneInfo("Asia/Seoul")
NEW_YORK = ZoneInfo("America/New_York")
EXAM_DAYS = (date(2024, 11, 14), date(2025, 11, 13), date(2026, 11, 19))


@pytest.mark.parametrize("day", EXAM_DAYS)
def test_research_calendar_applies_absolute_notice_clocks_without_mutating_upstream(day):
    calendar = get_exchange_calendar("XKRX")
    original = (calendar.session_open(day), calendar.session_close(day))
    assert research_sessions("KR", day, day) == [
        (day, datetime.combine(day, time(1), timezone.utc), datetime.combine(day, time(7, 30), timezone.utc))
    ]
    assert (calendar.session_open(day), calendar.session_close(day)) == original


@pytest.mark.parametrize("day", EXAM_DAYS)
@pytest.mark.parametrize("published, next_day", [
    (time(8, 45), False), (time(9, 30), False), (time(9, 59, 59), False),
    (time(10), True), (time(16, 30), True),
])
def test_c1_enters_only_at_first_open_strictly_after_completion(day, published, next_day):
    stamp = datetime.combine(day, published, SEOUL)
    entry, opening, closing = evaluation_sessions("KR", day.isoformat(), 1, published_at=stamp)[0]
    expected_day = day + timedelta(days=1) if next_day else day
    assert entry == expected_day.isoformat()
    assert opening.astimezone(SEOUL) == datetime.combine(expected_day, time(9 if next_day else 10), SEOUL)
    assert closing.astimezone(SEOUL) == datetime.combine(expected_day, time(15 if next_day else 16, 30), SEOUL)
    assert opening > stamp


@pytest.mark.parametrize("day", EXAM_DAYS)
def test_c2_waits_for_one_minute_after_the_special_close(day):
    closing = datetime.combine(day, time(16, 30), SEOUL)
    assert minute_store._sessions("KR", day, day, closing + timedelta(seconds=59)) == {}
    assert minute_store._sessions("KR", day, day, closing + timedelta(minutes=1)) == {
        day: (datetime.combine(day, time(10), SEOUL), closing)
    }


def test_c2_uses_special_close_in_provider_cursor_and_filters_bar_boundaries(tmp_path, monkeypatch, capsys):
    day = EXAM_DAYS[-1]
    now = datetime.combine(day, time(16, 33), SEOUL).astimezone(timezone.utc)
    monkeypatch.setattr(minute_store, "_now", lambda: now)
    monkeypatch.setenv("TRADINGAGENTS_ARCHIVE_DIR", str(tmp_path / "archive"))
    root = tmp_path / "output"
    client = Mock(spec=minute_store.KisClient)
    factory = Mock(return_value=client)
    monkeypatch.setattr(minute_store.KisClient, "from_api_keys", factory)
    clocks = ("093000", "095959", "100000", "153000", "162900", "163000", "163001", "163100")
    client.domestic_time_dailychartprice.return_value = ({"output2": [
        {"stck_bsop_date": day.strftime("%Y%m%d"), "stck_cntg_hour": clock, "stck_oprc": "100",
         "stck_hgpr": "101", "stck_lwpr": "99", "stck_prpr": "100", "cntg_vol": "1000"}
        for clock in clocks
    ]}, {})

    assert minute_store.main(["collect", "--market", "KR", "--date", day.isoformat(),
                              "--tickers", "005930", "--root", str(root)]) == 0
    factory.assert_called_once()
    client.domestic_time_dailychartprice.assert_called_once_with("005930", day=day, input_hour="163000")
    note_path = Path(json.loads(capsys.readouterr().out)["note"])
    note = json.loads(note_path.read_text(encoding="utf-8"))
    assert note["fetches"][0]["rejected"] == {"outside_regular_session": 4}
    output = root / note["fetches"][0]["outputs"][0]["path"]
    parameters = json.loads(Path(f"{output}.note.json").read_text(encoding="utf-8"))["parameters"]
    assert parameters["session_open"] == "2026-11-19T10:00:00+09:00"
    assert parameters["session_close"] == "2026-11-19T16:30:00+09:00"
    bars = minute_store.load_minute_bars(root, "KR", "005930", day)
    assert [bar.timestamp.strftime("%H%M%S") for bar in bars] == ["100000", "153000", "162900", "163000"]


def test_ordinary_kr_hours_and_supplemental_closure_are_preserved():
    day = date(2026, 11, 20)
    opening = datetime.combine(day, time(9), SEOUL)
    closing = datetime.combine(day, time(15, 30), SEOUL)
    c1 = list(exchange_sessions("KR", day, day))
    assert c1 == [(day.isoformat(), opening, closing)]
    assert minute_store._sessions("KR", day, day, closing + timedelta(minutes=1)) == {day: (opening, closing)}
    holiday = date(2026, 7, 17)
    assert research_sessions("KR", holiday, holiday) == []


@pytest.mark.parametrize("published, entry", [
    ("2024-03-08T16:01:00-05:00", "2024-03-11"),
    ("2024-03-11T09:29:59-04:00", "2024-03-11"),
    ("2024-03-11T13:30:00+00:00", "2024-03-12"),
])
def test_c1_us_open_and_dst_boundary_are_preserved(published, entry):
    stamp = datetime.fromisoformat(published)
    session = evaluation_sessions("US", stamp.astimezone(NEW_YORK).date().isoformat(), 1, published_at=stamp)[0]
    assert session == (entry, datetime.fromisoformat(f"{entry}T13:30:00+00:00"),
                       datetime.fromisoformat(f"{entry}T20:00:00+00:00"))


def test_c2_us_exchange_early_close_remains_13_et():
    day = date(2026, 11, 27)
    opening, closing = (datetime.combine(day, clock, NEW_YORK) for clock in (time(9, 30), time(13)))
    assert minute_store._sessions("US", day, day, closing + timedelta(minutes=1)) == {day: (opening, closing)}
