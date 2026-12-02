"""yfinance-based news, macro, and sentiment helpers."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
import yfinance as yf

from .news_models import (
    NewsItem,
    dedupe_news_items,
    filter_news_items_by_date,
    format_news_items_report,
    normalize_datetime,
)
from .stockstats_utils import yf_retry
from .integrity import utc_window
from .vendor_exceptions import VendorMalformedResponseError, VendorTransientError


_TICKER_NEWS_FETCH_COUNTS = (20, 50, 100)
_MAX_FILTERED_TICKER_ARTICLES = 25
_GLOBAL_QUERY_PRESETS = {
    "US": [
        "stock market economy",
        "Federal Reserve interest rates",
        "inflation economic outlook",
        "global markets trading",
    ],
    "KR": [
        "한국 증시",
        "한국은행 기준금리",
        "원달러 환율",
        "반도체 수출",
    ],
    "GLOBAL": [
        "stock market economy",
        "global markets trading",
        "economy monetary policy",
        "inflation growth outlook",
    ],
}


def _extract_article_fields(article: dict) -> dict:
    """Extract article data from yfinance news format."""
    if not isinstance(article, dict):
        article = {}
    content = article.get("content")
    if isinstance(content, dict):
        provider = content.get("provider")
        provider = provider if isinstance(provider, dict) else {}
        url_obj = content.get("canonicalUrl") or content.get("clickThroughUrl")
        url_obj = url_obj if isinstance(url_obj, dict) else {}
        return {
            "title": content.get("title") or "No title",
            "summary": content.get("summary") or "",
            "publisher": provider.get("displayName") or "Unknown",
            "link": url_obj.get("url") or "",
            "pub_date": normalize_datetime(content.get("pubDate")),
            "raw_symbols": content.get("relatedTickers") or [],
        }

    return {
        "title": article.get("title") or "No title",
        "summary": article.get("summary") or "",
        "publisher": article.get("publisher") or "Unknown",
        "link": article.get("link") or "",
        "pub_date": normalize_datetime(article.get("providerPublishTime")),
        "raw_symbols": article.get("relatedTickers") or [],
    }


def normalize_yfinance_article(article: dict, *, fallback_symbol: str | None = None, country: str | None = None) -> NewsItem:
    data = _extract_article_fields(article)
    raw_symbols = data["raw_symbols"]
    symbols = [symbol.strip().upper() for symbol in raw_symbols if isinstance(symbol, str) and symbol.strip()] if isinstance(raw_symbols, list) else []
    if fallback_symbol and fallback_symbol.upper() not in symbols:
        symbols.append(fallback_symbol.upper())
    return NewsItem(
        title=data["title"],
        source=data["publisher"],
        published_at=data["pub_date"],
        language=None,
        country=country,
        symbols=symbols,
        topic_tags=[],
        sentiment=None,
        relevance=None,
        reliability=None,
        url=data["link"],
        summary=data["summary"],
        raw_vendor="yfinance",
    )


def _search_ticker_news(ticker: str) -> list[dict]:
    """Search is a recent sample; only an explicit symbol tag proves relevance."""
    search = yf_retry(lambda: yf.Search(ticker, news_count=_TICKER_NEWS_FETCH_COUNTS[-1]))
    news = getattr(search, "news", None) or []
    if not isinstance(news, list):
        raise VendorMalformedResponseError("Yahoo search returned an invalid news list")
    tagged = []
    for article in news:
        symbols = _extract_article_fields(article)["raw_symbols"]
        if isinstance(symbols, list) and ticker in {
            symbol.strip().upper() for symbol in symbols if isinstance(symbol, str)
        }:
            tagged.append(article)
    if not tagged:
        raise VendorTransientError(
            f"Yahoo news unavailable for {ticker}: the quote feed is empty and search has no tagged articles; this does not establish an absence of news"
        )
    return tagged


def _collect_ticker_news(
    ticker: str,
    start_dt: datetime,
) -> tuple[list[NewsItem], datetime | None, datetime | None]:
    """Fetch increasingly larger ticker feeds until the requested window is covered."""
    collected: list[NewsItem] = []
    oldest_pub_date = None
    newest_pub_date = None

    for count in _TICKER_NEWS_FETCH_COUNTS:
        news = yf_retry(lambda batch_size=count: yf.Ticker(ticker).get_news(count=batch_size))
        if not news:
            if collected:
                break
            news = _search_ticker_news(ticker)
            from_search = True
        else:
            from_search = False
        if not isinstance(news, list):
            raise VendorMalformedResponseError("Yahoo returned an invalid ticker news list")

        batch = dedupe_news_items(
            [normalize_yfinance_article(article, fallback_symbol=ticker) for article in news]
        )

        for item in batch:
            collected.append(item)
            pub_date = item.published_at
            if pub_date:
                if newest_pub_date is None or pub_date > newest_pub_date:
                    newest_pub_date = pub_date
                if oldest_pub_date is None or pub_date < oldest_pub_date:
                    oldest_pub_date = pub_date

        if from_search or (oldest_pub_date and oldest_pub_date <= start_dt):
            break
        if len(news) < count:
            break

    collected = dedupe_news_items(collected)
    collected.sort(
        key=lambda article: article.published_at.timestamp() if article.published_at else float("-inf"),
        reverse=True,
    )
    return collected, oldest_pub_date, newest_pub_date


def _format_coverage_note(oldest_pub_date: datetime | None, newest_pub_date: datetime | None) -> str:
    if oldest_pub_date and newest_pub_date:
        return (
            "; the current yfinance ticker feed only covered "
            f"{oldest_pub_date.strftime('%Y-%m-%d')} to {newest_pub_date.strftime('%Y-%m-%d')} at query time"
        )
    if oldest_pub_date:
        return f"; the current yfinance ticker feed only reached back to {oldest_pub_date.strftime('%Y-%m-%d')}"
    if newest_pub_date:
        return f"; the current yfinance ticker feed only returned articles up to {newest_pub_date.strftime('%Y-%m-%d')}"
    return ""


def fetch_company_news_yfinance(
    ticker: str,
    start_date: str,
    end_date: str,
) -> tuple[list[NewsItem], datetime | None, datetime | None]:
    from tradingagents.agents.utils.instrument_resolver import resolve_instrument

    start_dt, end_dt = utc_window(start_date, end_date)
    profile = resolve_instrument(ticker)
    canonical = (profile.yahoo_symbol or profile.normalized_symbol).upper()
    articles, oldest_pub_date, newest_pub_date = _collect_ticker_news(canonical, start_dt)
    filtered = filter_news_items_by_date(articles, start_date=start_dt, end_date=end_dt)
    if not filtered:
        coverage = _format_coverage_note(oldest_pub_date, newest_pub_date)
        raise VendorTransientError(
            f"Yahoo news unavailable for {ticker} between {start_date} and {end_date}{coverage}; "
            "recent feed/search samples cannot establish an absence of news in this window"
        )
    return filtered[:_MAX_FILTERED_TICKER_ARTICLES], oldest_pub_date, newest_pub_date


def get_company_news_yfinance(
    ticker: str,
    start_date: str,
    end_date: str,
) -> str:
    try:
        filtered, oldest_pub_date, newest_pub_date = fetch_company_news_yfinance(ticker, start_date, end_date)
        if not filtered:
            coverage_note = _format_coverage_note(oldest_pub_date, newest_pub_date)
            return f"No news found for {ticker} between {start_date} and {end_date}{coverage_note}"
        return format_news_items_report(
            f"{ticker} Company News, from {start_date} to {end_date}",
            filtered,
            max_items=_MAX_FILTERED_TICKER_ARTICLES,
        ) + "\n\nCoverage: recent Yahoo feed/search sample; not an exhaustive news archive."
    except Exception as exc:
        return f"Error fetching news for {ticker}: {exc}"


def _get_query_preset(region: str | None) -> list[str]:
    if not region:
        return _GLOBAL_QUERY_PRESETS["GLOBAL"]
    return _GLOBAL_QUERY_PRESETS.get(region.upper(), _GLOBAL_QUERY_PRESETS["GLOBAL"])


_REGION_TIMEZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}


def _macro_window(curr_date: str, look_back_days: int, region: str | None) -> tuple[datetime, datetime, str]:
    """Calendar days of the region's own market, as aware instants: a KR "2026-12-01" is 00:00-24:00 KST."""
    zone_name = _REGION_TIMEZONES.get((region or "").upper(), "UTC")
    zone = ZoneInfo(zone_name)
    last_day = datetime.strptime(curr_date, "%Y-%m-%d")
    first_day = last_day - relativedelta(days=look_back_days)
    start = datetime(first_day.year, first_day.month, first_day.day, tzinfo=zone)
    end = datetime(last_day.year, last_day.month, last_day.day, tzinfo=zone) + timedelta(days=1)
    return start, end, zone_name


def fetch_macro_news_yfinance(
    curr_date: str,
    look_back_days: int = 7,
    limit: int = 10,
    region: str | None = None,
    language: str | None = None,
) -> list[NewsItem]:
    start_dt, end_dt, market_timezone = _macro_window(curr_date, look_back_days, region)
    country = (region or "GLOBAL").upper()

    all_news: list[NewsItem] = []
    for query in _get_query_preset(region):
        search = yf_retry(
            lambda q=query: yf.Search(
                query=q if not language else f"{q} {language}",
                news_count=limit,
                enable_fuzzy_query=True,
            )
        )
        search_news = getattr(search, "news", None) or []
        batch = [normalize_yfinance_article(article, country=country) for article in search_news]
        all_news.extend(batch)

    filtered = filter_news_items_by_date(
        dedupe_news_items(all_news), start_date=start_dt, end_date=end_dt, market_timezone=market_timezone,
    )

    filtered.sort(
        key=lambda article: article.published_at.timestamp() if article.published_at else float("-inf"),
        reverse=True,
    )
    return filtered[:limit]


def get_macro_news_yfinance(
    curr_date: str,
    look_back_days: int = 7,
    limit: int = 10,
    region: str | None = None,
    language: str | None = None,
) -> str:
    try:
        items = fetch_macro_news_yfinance(
            curr_date,
            look_back_days=look_back_days,
            limit=limit,
            region=region,
            language=language,
        )
        if not items:
            return f"No global news found for {curr_date}"
        start_date = (datetime.strptime(curr_date, "%Y-%m-%d") - relativedelta(days=look_back_days)).strftime("%Y-%m-%d")
        region_label = (region or "GLOBAL").upper()
        return format_news_items_report(
            f"{region_label} Macro News, from {start_date} to {curr_date}",
            items,
            max_items=limit,
        )
    except Exception as exc:
        return f"Error fetching global news: {exc}"


def get_social_sentiment_yfinance(
    symbol: str,
    start_date: str,
    end_date: str,
) -> str:
    articles, _, _ = fetch_company_news_yfinance(symbol, start_date, end_date)
    if not articles:
        return (
            f"Dedicated social provider unavailable; no news-derived sentiment was found for {symbol} "
            f"between {start_date} and {end_date}."
        )

    report_lines = [
        f"Dedicated social provider unavailable; using news-derived sentiment for {symbol} from {start_date} to {end_date}.",
        "Use this as public-narrative context rather than a literal social-media feed.",
        "",
    ]
    for item in articles[:10]:
        date_prefix = item.published_at.strftime("%Y-%m-%d") if item.published_at else "undated"
        summary = item.summary or "No summary available."
        report_lines.append(f"- {date_prefix}: {item.title} ({item.source})")
        report_lines.append(f"  Narrative: {summary}")
    return "\n".join(report_lines)


# Backward-compatible aliases
get_news_yfinance = get_company_news_yfinance
get_global_news_yfinance = get_macro_news_yfinance
