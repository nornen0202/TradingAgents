"""Exchange sessions with source-backed clock corrections for research callers."""
from __future__ import annotations

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from tradingagents.calendar_access import get_exchange_calendar
from tradingagents.scheduled.market_calendar import default_calendar_name, is_supplemental_market_holiday

RESEARCH_CALENDAR_VERSION = "krx-csat-2024-2026-v1"

# Exchange-local regular equity session clocks and their official KIND notices.
_KRX_SESSION_OVERRIDES = {
    date(2024, 11, 14): (time(10), time(16, 30),
                         "https://kind.krx.co.kr/external/2024/10/31/000086/20241031000185/99303.htm"),
    date(2025, 11, 13): (time(10), time(16, 30),
                         "https://kind.krx.co.kr/external/2025/10/30/000102/20251030000137/99303.htm"),
    date(2026, 11, 19): (time(10), time(16, 30),
                         "https://kind.krx.co.kr/external/2026/11/05/000141/20261105000216/99303.htm"),
}
_SEOUL = ZoneInfo("Asia/Seoul")


def research_sessions(market: str, start: date, end: date) -> list[tuple[date, datetime, datetime]]:
    """Return ascending (exchange-local date, UTC open, UTC close) tuples, inclusive."""
    if start > end:
        return []
    name = default_calendar_name(market)
    calendar = get_exchange_calendar(name)
    if start < calendar.first_session.date() or end > calendar.last_session.date():
        calendar = get_exchange_calendar(name, start=f"{start.year - 1}-12-01", end=f"{end.year + 1}-01-31")

    sessions = []
    for label in calendar.sessions_in_range(start.isoformat(), end.isoformat()):
        day = label.date()
        if is_supplemental_market_holiday(market=market, session_date=day):
            continue
        override = _KRX_SESSION_OVERRIDES.get(day) if name == "XKRX" else None
        if override is not None:
            opening, closing, _ = override
            sessions.append((day, datetime.combine(day, opening, _SEOUL).astimezone(timezone.utc),
                             datetime.combine(day, closing, _SEOUL).astimezone(timezone.utc)))
        else:
            sessions.append((day, calendar.session_open(label).to_pydatetime(),
                             calendar.session_close(label).to_pydatetime()))
    return sessions
