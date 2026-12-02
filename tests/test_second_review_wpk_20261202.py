"""Second external review (Gemini, 2026-12-01), P2-01/P2-02: an unimplemented macro source must not look like
a success, macro news windows follow the market's own calendar day, and the Codex child gets no inherited secrets."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from tradingagents.dataflows import ecos, yfinance_news as news
from tradingagents.dataflows.vendor_exceptions import VendorConfigurationError
from tradingagents.llm_clients.codex_app_server import _codex_subprocess_env


def _article(title, published):
    return {"content": {"title": title, "pubDate": published, "relatedTickers": []}}


def _titles(monkeypatch, region, items, curr_date="2026-12-01"):
    batches = iter([items, [], [], []])
    monkeypatch.setattr(news.yf, "Search", lambda **_: SimpleNamespace(news=next(batches)))
    return [i.title for i in news.fetch_macro_news_yfinance(curr_date, look_back_days=2, limit=10, region=region)]


def test_korean_macro_window_is_the_korean_calendar_day(monkeypatch):
    items = [
        _article("seoul-evening", "2026-12-01T14:30:00Z"),   # 23:30 KST on the 1st: inside
        _article("seoul-next-day", "2026-12-01T15:30:00Z"),  # 00:30 KST on the 2nd: after the analysis day
        _article("seoul-early", "2026-11-29T15:30:00Z"),     # 00:30 KST on 11-30: inside (window starts 11-29 KST)
        _article("before-window", "2026-11-28T14:00:00Z"),   # 23:00 KST on 11-28: before the window
    ]
    assert sorted(_titles(monkeypatch, "KR", items)) == ["seoul-early", "seoul-evening"]


def test_us_and_global_windows_keep_their_own_boundaries(monkeypatch):
    items = [_article("us-late", "2026-12-02T04:30:00Z"),      # 23:30 EST on the 1st
             _article("us-next-day", "2026-12-02T05:30:00Z")]  # 00:30 EST on the 2nd
    assert _titles(monkeypatch, "US", items) == ["us-late"]
    items = [_article("utc-late", "2026-12-01T23:30:00Z"), _article("utc-next", "2026-12-02T00:30:00Z")]
    assert _titles(monkeypatch, None, items) == ["utc-late"]


def test_ecos_stub_is_unavailable_not_a_success(monkeypatch):
    monkeypatch.setattr(ecos, "get_api_key", lambda name: "key")
    monkeypatch.setattr(ecos, "get_config", lambda: {"ecos_series": [{"code": "x"}]})
    with pytest.raises(VendorConfigurationError):
        ecos.get_macro_news_ecos("2026-12-01")
    monkeypatch.setattr(ecos, "get_api_key", lambda name: "")
    with pytest.raises(VendorConfigurationError):
        ecos.get_macro_news_ecos("2026-12-01")


def test_codex_child_environment_is_an_allowlist():
    parent = {
        "PATH": "/bin", "USERPROFILE": "C:\\Users\\x", "SystemRoot": "C:\\Windows", "HTTPS_PROXY": "http://p",
        "CODEX_HOME": "/h", "OPENAI_API_KEY": "sk-1", "LC_ALL": "C",
        "KIS_APP_SECRET": "s", "TELEGRAM_BOT_TOKEN": "t", "GH_TOKEN": "g", "ANTHROPIC_API_KEY": "a",
        "FRED_API_KEY": "f", "TRADINGAGENTS_CODEX_EXTRA_ENV": "MY_PROXY_TOKEN, other", "MY_PROXY_TOKEN": "keep",
    }
    child = _codex_subprocess_env(parent)
    assert {"PATH", "USERPROFILE", "SystemRoot", "HTTPS_PROXY", "CODEX_HOME", "OPENAI_API_KEY", "LC_ALL",
            "MY_PROXY_TOKEN"} <= set(child)
    assert not {"KIS_APP_SECRET", "TELEGRAM_BOT_TOKEN", "GH_TOKEN", "ANTHROPIC_API_KEY", "FRED_API_KEY"} & set(child)
