from __future__ import annotations

import json
import math
import os
import re
from contextlib import ExitStack
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from time import monotonic, sleep
from typing import Any

import requests

from tradingagents.atomic_io import atomic_write_json, interprocess_file_lock
from tradingagents.dataflows.api_keys import get_api_key

from .account_models import AccountSnapshot, InstrumentIdentity, PendingOrder, PortfolioProfile, Position


REAL_BASE_URL = "https://openapi.koreainvestment.com:9443"
DEMO_BASE_URL = "https://openapivts.koreainvestment.com:29443"
_TRANSIENT_HTTP_STATUS_CODES = {429, 500, 502, 503, 504}
_SECURITY_INFO_READ = ("/uapi/overseas-price/v1/quotations/search-info", "CTPF1702R")
_SECURITY_INFO_MARKETS = {"NAS": "512", "NYS": "513", "AMS": "529"}
_DOMESTIC_MINUTE_HISTORY = ("/uapi/domestic-stock/v1/quotations/inquire-time-dailychartprice", "FHKST03010230")
_INDEX_MINUTES = {
    "KR": ("/uapi/domestic-stock/v1/quotations/inquire-time-indexchartprice", "FHKUP03500200", {
        "FID_COND_MRKT_DIV_CODE": "U", "FID_ETC_CLS_CODE": "1", "FID_INPUT_ISCD": "0001",
        "FID_INPUT_HOUR_1": "60", "FID_PW_DATA_INCU_YN": "N",
    }),
    "US": ("/uapi/overseas-price/v1/quotations/inquire-time-indexchartprice", "FHKST03030200", {
        "FID_COND_MRKT_DIV_CODE": "N", "FID_INPUT_ISCD": "SPX", "FID_HOUR_CLS_CODE": "0",
        "FID_PW_DATA_INCU_YN": "N",
    }),
}


def resolve_identity(broker_symbol: str, display_name: str | None = None) -> InstrumentIdentity:
    # Symbol resolution loads the agents package; token-only calendar gates do
    # not need it. Keep the account reader's existing resolver seam unchanged.
    from .instrument_identity import resolve_identity as resolve

    return resolve(broker_symbol, display_name)

# Exact GET path/TR pairs used by the quote, account and performance readers.
# New broker APIs require an explicit review here; this client cannot send orders.
_MARKET_READS = frozenset({
    ("/uapi/domestic-stock/v1/quotations/inquire-price", "FHKST01010100"),
    ("/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice", "FHKST03010200"),
    _DOMESTIC_MINUTE_HISTORY,
    ("/uapi/domestic-stock/v1/quotations/inquire-time-itemconclusion", "FHPST01060000"),
    ("/uapi/domestic-stock/v1/quotations/inquire-asking-price-exp-ccn", "FHKST01010200"),
    ("/uapi/domestic-stock/v1/quotations/investor-trend-estimate", "HHPTJ04160200"),
    ("/uapi/domestic-stock/v1/quotations/program-trade-by-stock", "FHPPG04650101"),
    ("/uapi/domestic-stock/v1/quotations/comp-program-trade-today", "FHPPG04600101"),
    ("/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice", "FHKST03010100"),
    ("/uapi/domestic-stock/v1/quotations/inquire-index-daily-price", "FHPUP02120000"),
    ("/uapi/overseas-price/v1/quotations/price", "HHDFS00000300"),
    ("/uapi/overseas-price/v1/quotations/price-detail", "HHDFS76200200"),
    ("/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice", "HHDFS76950200"),
    ("/uapi/overseas-price/v1/quotations/inquire-asking-price", "HHDFS76200100"),
    ("/uapi/overseas-price/v1/quotations/inquire-ccnl", "HHDFS76200300"),
    ("/uapi/overseas-price/v1/quotations/dailyprice", "HHDFS76240000"),
    ("/uapi/overseas-stock/v1/ranking/volume-power", "HHDFS76280000"),
    ("/uapi/overseas-stock/v1/ranking/trade-vol", "HHDFS76310010"),
    ("/uapi/overseas-stock/v1/quotations/countries-holiday", "CTOS5011R"),
}) | frozenset((path, tr) for path, tr, _ in _INDEX_MINUTES.values())
_ACCOUNT_READS = {
    "real": frozenset({
        ("/uapi/domestic-stock/v1/trading/inquire-balance", "TTTC8434R"),
        ("/uapi/domestic-stock/v1/trading/inquire-daily-ccld", "TTTC0081R"),
        ("/uapi/domestic-stock/v1/trading/inquire-daily-ccld", "CTSC9215R"),
        ("/uapi/domestic-stock/v1/trading/inquire-period-profit", "TTTC8708R"),
        ("/uapi/domestic-stock/v1/trading/inquire-period-trade-profit", "TTTC8715R"),
        ("/uapi/domestic-stock/v1/trading/period-rights", "CTRGA011R"),
        ("/uapi/overseas-stock/v1/trading/inquire-present-balance", "CTRP6504R"),
        ("/uapi/overseas-stock/v1/trading/inquire-nccs", "TTTS3018R"),
        ("/uapi/overseas-stock/v1/trading/inquire-ccnl", "TTTS3035R"),
        ("/uapi/overseas-stock/v1/trading/inquire-period-trans", "CTOS4001R"),
        ("/uapi/overseas-stock/v1/trading/inquire-period-profit", "TTTS3039R"),
    }),
    "demo": frozenset({
        ("/uapi/domestic-stock/v1/trading/inquire-balance", "VTTC8434R"),
        ("/uapi/domestic-stock/v1/trading/inquire-daily-ccld", "VTTC0081R"),
        ("/uapi/domestic-stock/v1/trading/inquire-daily-ccld", "VTSC9215R"),
        ("/uapi/overseas-stock/v1/trading/inquire-present-balance", "VTRP6504R"),
        ("/uapi/overseas-stock/v1/trading/inquire-ccnl", "VTTS3035R"),
    }),
}


class PortfolioConfigurationError(ValueError):
    """Raised when account portfolio configuration is incomplete."""


class KisApiError(RuntimeError):
    """Raised when KIS returns an API error."""


def _kis_base_url(environment: str) -> str:
    if environment not in {"real", "demo"}:
        raise PortfolioConfigurationError("KIS environment must be exactly 'real' or 'demo'.")
    return DEMO_BASE_URL if environment == "demo" else REAL_BASE_URL


class KisClient:
    def __init__(
        self,
        *,
        app_key: str,
        app_secret: str,
        environment: str = "real",
        session: requests.Session | None = None,
        timeout_seconds: float = 15.0,
        token_ttl_seconds_default: int | None = None,
        token_refresh_skew_seconds: int | None = None,
        token_file_cache_enabled: bool | None = None,
        token_cache_path: str | Path | None = None,
        min_request_interval_seconds: float = 0.0,
    ) -> None:
        self.app_key = app_key
        self.app_secret = app_secret
        self.base_url = _kis_base_url(environment)
        self.environment = environment
        self.session = session or requests.Session()
        self.timeout_seconds = timeout_seconds
        if not math.isfinite(min_request_interval_seconds) or min_request_interval_seconds < 0:
            raise ValueError("KIS minimum request interval must be finite and non-negative.")
        self._min_request_interval_seconds = min_request_interval_seconds
        self._request_lock = RLock()
        self._next_request_at = 0.0
        self._access_token: str | None = None
        self._invalidated_access_token: str | None = None
        self._token_thread_lock = RLock()
        self._token_expires_at: datetime | None = None
        self._token_ttl_seconds_default = max(
            60,
            int(token_ttl_seconds_default or os.getenv("KIS_TOKEN_TTL_SECONDS_DEFAULT", "86400")),
        )
        self._token_refresh_skew_seconds = max(
            0,
            int(token_refresh_skew_seconds or os.getenv("KIS_TOKEN_REFRESH_SKEW_SECONDS", "1200")),
        )
        self._token_file_cache_enabled = (
            _read_bool_env("KIS_TOKEN_FILE_CACHE_ENABLED", default=True)
            if token_file_cache_enabled is None
            else bool(token_file_cache_enabled)
        )
        self._token_cache_path = (
            Path(token_cache_path).expanduser()
            if token_cache_path
            else _default_token_cache_path(environment=self.environment, app_key=self.app_key)
        )

    @classmethod
    def from_api_keys(
        cls, *, environment: str = "real", min_request_interval_seconds: float = 0.0,
        token_cache_path: str | Path | None = None,
    ) -> "KisClient":
        _kis_base_url(environment)
        prefix = "KIS_DEMO" if environment == "demo" else "KIS"
        app_key = get_api_key(f"{prefix}_APP_KEY")
        app_secret = get_api_key(f"{prefix}_APP_SECRET")
        if not app_key or not app_secret:
            raise PortfolioConfigurationError(
                f"KIS app credentials are missing. Configure {prefix}_APP_KEY/{prefix}_APP_SECRET."
            )
        timeout_seconds = float(os.getenv("KIS_HTTP_TIMEOUT_SECONDS", "15") or 15)
        return cls(
            app_key=app_key,
            app_secret=app_secret,
            environment=environment,
            timeout_seconds=max(1.0, timeout_seconds),
            min_request_interval_seconds=min_request_interval_seconds,
            **({"token_cache_path": token_cache_path} if token_cache_path is not None else {}),
        )

    def issue_access_token(self, *, force: bool = False) -> str:
        base_url = self._validated_base_url()
        with self._token_thread_lock:
            if not self._token_file_cache_enabled:
                return self._request_access_token(base_url)
            previous = self._invalidated_access_token or self._access_token
            if force and previous is None:
                previous = self._load_cached_token()
            with ExitStack() as stack:
                # Lock only the refresh transaction, never the account/quote reads.
                try:
                    stack.enter_context(interprocess_file_lock(
                        self._token_cache_path.with_suffix(self._token_cache_path.suffix + ".lock"),
                        timeout=max(30.0, self.timeout_seconds + 5.0),
                    ))
                except OSError as exc:
                    raise KisApiError("KIS token refresh coordination failed; no unlocked retry is allowed.") from exc
                cached = self._load_cached_token()
                # A peer may already have replaced the rejected/expired token.
                if (
                    cached and cached != self._invalidated_access_token
                    and (not force or (previous is not None and cached != previous))
                ):
                    self._invalidated_access_token = None
                    return cached
                # Loading a rejected disk token must not resurrect it if HTTP fails.
                if force:
                    self._invalidated_access_token = previous
                self._access_token = None
                self._token_expires_at = None
                return self._request_access_token(base_url)

    def _request_access_token(self, base_url: str) -> str:
        self._wait_for_request_slot()
        response = self.session.post(
            f"{base_url}/oauth2/tokenP",
            headers={"content-type": "application/json"},
            data=json.dumps(
                {
                    "grant_type": "client_credentials",
                    "appkey": self.app_key,
                    "appsecret": self.app_secret,
                }
            ),
            timeout=self.timeout_seconds,
            allow_redirects=False,
        )
        response.raise_for_status()
        if 300 <= response.status_code < 400:
            raise KisApiError("KIS authentication redirect rejected.")
        payload = response.json()
        if not isinstance(payload, dict):
            raise KisApiError("KIS token response is invalid.")
        token = str(payload.get("access_token") or "").strip()
        if not token:
            raise KisApiError("KIS token response did not include access_token.")
        expires_in = _parse_positive_int(payload.get("expires_in"), default=self._token_ttl_seconds_default)
        now = datetime.now(timezone.utc)
        self._access_token = token
        self._token_expires_at = now + timedelta(seconds=expires_in)
        try:
            self._save_cached_token()
        except Exception:
            self._access_token = None
            self._token_expires_at = None
            raise
        self._invalidated_access_token = None
        return token

    def ensure_access_token(self) -> str:
        with self._token_thread_lock:
            if not self._invalidated_access_token and self._is_token_usable():
                return self._access_token or self.issue_access_token(force=True)

            return self.issue_access_token(force=bool(self._invalidated_access_token))

    def invalidate_access_token(self) -> None:
        with self._token_thread_lock:
            self._invalidated_access_token = self._access_token or self._invalidated_access_token
            self._access_token = None
            self._token_expires_at = None

    def _validated_base_url(self) -> str:
        expected = _kis_base_url(self.environment)
        if self.base_url != expected:
            raise PortfolioConfigurationError("KIS host does not match the selected environment.")
        return expected

    def request_json(
        self,
        *,
        method: str,
        path: str,
        tr_id: str,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        tr_cont: str = "",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        base_url = self._validated_base_url()
        security_info = (path, tr_id) == _SECURITY_INFO_READ
        if security_info and (
            self.environment != "real"
            or not isinstance(params, dict)
            or set(params) != {"PRDT_TYPE_CD", "PDNO"}
            or params.get("PRDT_TYPE_CD") not in _SECURITY_INFO_MARKETS.values()
            or not isinstance(params.get("PDNO"), str)
            or re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,19}", params["PDNO"]) is None
            or tr_cont != ""
        ):
            raise PortfolioConfigurationError("Invalid real read-only security metadata request.")
        if (
            method.upper() != "GET"
            or body is not None
            or not (security_info or (path, tr_id) in _MARKET_READS | _ACCOUNT_READS[self.environment])
        ):
            raise PortfolioConfigurationError("KisClient permits only allowlisted read-only requests.")
        url = f"{base_url}{path}"
        max_attempts = _kis_request_max_attempts()
        auth_refreshed = False
        last_error: Exception | None = None
        for attempt in range(max_attempts):
            headers = {
                "content-type": "application/json",
                "authorization": f"Bearer {self.ensure_access_token()}",
                "appkey": self.app_key,
                "appsecret": self.app_secret,
                "tr_id": tr_id,
                "custtype": "P",
                "tr_cont": tr_cont,
            }
            try:
                self._wait_for_request_slot()
                response = self.session.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    params=params,
                    json=body,
                    timeout=self.timeout_seconds,
                    allow_redirects=False,
                )
            except requests.RequestException as exc:
                last_error = exc
                if attempt < max_attempts - 1:
                    _sleep_before_kis_retry(attempt)
                    continue
                raise

            # KIS also reports an expired token as HTTP 500 / EGW00123.
            # Recognize only that explicit broker code before generic HTTP
            # retries; other server/permission failures must not refresh auth.
            expired_token = False
            if response.status_code == 500:
                try:
                    error_payload = response.json()
                except ValueError:
                    error_payload = None
                expired_token = (
                    isinstance(error_payload, dict)
                    and str(error_payload.get("rt_cd", "0")) not in {"0", ""}
                    and error_payload.get("msg_cd") == "EGW00123"
                )
            if (response.status_code == 401 or expired_token) and not auth_refreshed:
                auth_refreshed = True
                self.invalidate_access_token()
                self.issue_access_token(force=True)
                continue
            if response.status_code in _TRANSIENT_HTTP_STATUS_CODES and attempt < max_attempts - 1:
                _sleep_before_kis_retry(attempt, response=response)
                continue

            try:
                response.raise_for_status()
            except requests.HTTPError as exc:
                last_error = exc
                raise
            if 300 <= response.status_code < 400:
                raise KisApiError("KIS API redirect rejected.")
            payload = response.json()
            rt_cd = str(payload.get("rt_cd", "0"))
            if rt_cd not in {"0", ""}:
                if not auth_refreshed and _looks_like_auth_error(payload):
                    auth_refreshed = True
                    self.invalidate_access_token()
                    self.issue_access_token(force=True)
                    continue
                if _looks_like_transient_kis_error(payload) and attempt < max_attempts - 1:
                    _sleep_before_kis_retry(attempt, response=response)
                    continue
                raise KisApiError(
                    f"KIS API error for {path}: {payload.get('msg_cd')} {payload.get('msg1')}"
                )
            return payload, response.headers

        raise KisApiError(f"KIS API retry exhausted for path: {path}: {last_error}")

    def _wait_for_request_slot(self) -> None:
        if self._min_request_interval_seconds == 0:
            return
        with self._request_lock:
            delay = self._next_request_at - monotonic()
            if delay > 0:
                sleep(delay)
            self._next_request_at = monotonic() + self._min_request_interval_seconds

    def domestic_price(self, code: str, *, market_division: str = "J") -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/inquire-price",
            tr_id="FHKST01010100",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_INPUT_ISCD": str(code).zfill(6),
            },
        )
        return payload

    def domestic_time_itemchartprice(
        self,
        code: str,
        *,
        input_hour: str,
        market_division: str = "J",
        include_past_data: str = "Y",
    ) -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice",
            tr_id="FHKST03010200",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_INPUT_ISCD": str(code).zfill(6),
                "FID_INPUT_HOUR_1": input_hour,
                "FID_PW_DATA_INCU_YN": include_past_data,
                "FID_ETC_CLS_CODE": "",
            },
        )
        return payload

    def domestic_time_dailychartprice(
        self, code: str, *, day: date, input_hour: str,
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        """Fetch one raw KRX history page at or before the given local date and time.

        Each page uses its own date/time cursor. Callers must verify the business
        date and timestamp of each output2 row before using it as market data.
        """
        path, tr_id = _DOMESTIC_MINUTE_HISTORY
        return self.request_json(
            method="GET", path=path, tr_id=tr_id,
            params={
                "FID_COND_MRKT_DIV_CODE": "J",
                "FID_INPUT_ISCD": str(code).zfill(6),
                "FID_INPUT_DATE_1": _date_param(day),
                "FID_INPUT_HOUR_1": input_hour,
                "FID_PW_DATA_INCU_YN": "Y",
                "FID_FAKE_TICK_INCU_YN": "",
            },
        )

    def domestic_time_itemconclusion(
        self,
        code: str,
        *,
        input_hour: str,
        market_division: str = "J",
    ) -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/inquire-time-itemconclusion",
            tr_id="FHPST01060000",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_INPUT_ISCD": str(code).zfill(6),
                "FID_INPUT_HOUR_1": input_hour,
            },
        )
        return payload

    def regular_index_minutes(self, market: str) -> dict[str, Any]:
        """Read the fixed regular-session KOSPI or S&P 500 benchmark."""
        if self.environment != "real" or market not in _INDEX_MINUTES:
            raise PortfolioConfigurationError("KIS index charts require the production market data service.")
        path, transaction, params = _INDEX_MINUTES[market]
        payload, _headers = self.request_json(method="GET", path=path, tr_id=transaction, params=dict(params))
        return payload

    def domestic_asking_price(self, code: str, *, market_division: str = "J") -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/inquire-asking-price-exp-ccn",
            tr_id="FHKST01010200",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_INPUT_ISCD": str(code).zfill(6),
            },
        )
        return payload

    def domestic_investor_trend_estimate(self, code: str) -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/investor-trend-estimate",
            tr_id="HHPTJ04160200",
            params={"MKSC_SHRN_ISCD": str(code).zfill(6)},
        )
        return payload

    def domestic_program_trade_by_stock(self, code: str, *, market_division: str = "J") -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/program-trade-by-stock",
            tr_id="FHPPG04650101",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_INPUT_ISCD": str(code).zfill(6),
            },
        )
        return payload

    def domestic_comp_program_trade_today(
        self,
        *,
        market_class: str,
        input_hour: str = "",
        market_division: str = "J",
    ) -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/comp-program-trade-today",
            tr_id="FHPPG04600101",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_MRKT_CLS_CODE": market_class,
                "FID_SCTN_CLS_CODE": "",
                "FID_INPUT_ISCD": "",
                "FID_COND_MRKT_DIV_CODE1": "",
                "FID_INPUT_HOUR_1": input_hour,
            },
        )
        return payload

    def domestic_daily_itemchartprice(
        self,
        code: str,
        *,
        start_date: date | datetime | str | None = None,
        end_date: date | datetime | str,
        market_division: str = "J",
        period_division: str = "D",
        adjusted_price: str = "1",
    ) -> dict[str, Any]:
        payload, _headers = self.domestic_daily_itemchartprice_with_headers(
            code, start_date=start_date, end_date=end_date, market_division=market_division,
            period_division=period_division, adjusted_price=adjusted_price,
        )
        return payload

    def domestic_daily_itemchartprice_with_headers(
        self,
        code: str,
        *,
        start_date: date | datetime | str | None = None,
        end_date: date | datetime | str,
        market_division: str = "J",
        period_division: str = "D",
        adjusted_price: str = "1",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        return self.request_json(
            method="GET",
            path="/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice",
            tr_id="FHKST03010100",
            params={
                "FID_COND_MRKT_DIV_CODE": market_division,
                "FID_INPUT_ISCD": str(code).zfill(6),
                "FID_INPUT_DATE_1": _date_param(start_date or end_date),
                "FID_INPUT_DATE_2": _date_param(end_date),
                "FID_PERIOD_DIV_CODE": period_division,
                "FID_ORG_ADJ_PRC": adjusted_price,
            },
        )
    def overseas_product_info_raw(self, symbol: str, *, exchange: str) -> dict[str, Any]:
        """Current public metadata; never historical identity or listing authorization."""
        if exchange not in _SECURITY_INFO_MARKETS:
            raise PortfolioConfigurationError("Unsupported security metadata exchange.")
        payload, _headers = self.request_json(
            method="GET", path=_SECURITY_INFO_READ[0], tr_id=_SECURITY_INFO_READ[1],
            params={"PRDT_TYPE_CD": _SECURITY_INFO_MARKETS[exchange], "PDNO": symbol},
        )
        return payload

    def overseas_price(self, symbol: str, *, exchange: str, auth: str = "") -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/overseas-price/v1/quotations/price",
            tr_id="HHDFS00000300",
            params={"AUTH": auth, "EXCD": exchange, "SYMB": str(symbol).upper()},
        )
        return payload

    def overseas_price_detail(self, symbol: str, *, exchange: str, auth: str = "") -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/overseas-price/v1/quotations/price-detail",
            tr_id="HHDFS76200200",
            params={"AUTH": auth, "EXCD": exchange, "SYMB": str(symbol).upper()},
        )
        return payload

    def overseas_time_itemchartprice(
        self,
        symbol: str,
        *,
        exchange: str,
        nmin: str = "5",
        include_previous: str = "1",
        next_flag: str = "",
        nrec: str = "120",
        keyb: str = "",
        auth: str = "",
        tr_cont: str = "",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        return self.request_json(
            method="GET",
            path="/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice",
            tr_id="HHDFS76950200",
            tr_cont=tr_cont,
            params={
                "AUTH": auth,
                "EXCD": exchange,
                "SYMB": str(symbol).upper(),
                "NMIN": nmin,
                "PINC": include_previous,
                "NEXT": next_flag,
                "NREC": nrec,
                "FILL": "",
                "KEYB": keyb,
            },
        )

    def overseas_asking_price(self, symbol: str, *, exchange: str, auth: str = "") -> dict[str, Any]:
        payload, _headers = self.request_json(
            method="GET",
            path="/uapi/overseas-price/v1/quotations/inquire-asking-price",
            tr_id="HHDFS76200100",
            params={"AUTH": auth, "EXCD": exchange, "SYMB": str(symbol).upper()},
        )
        return payload

    def overseas_quot_inquire_ccnl(
        self,
        symbol: str,
        *,
        exchange: str,
        today: str = "1",
        keyb: str = "",
        auth: str = "",
        tr_cont: str = "",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        return self.request_json(
            method="GET",
            path="/uapi/overseas-price/v1/quotations/inquire-ccnl",
            tr_id="HHDFS76200300",
            tr_cont=tr_cont,
            params={
                "EXCD": exchange,
                "TDAY": today,
                "SYMB": str(symbol).upper(),
                "AUTH": auth,
                "KEYB": keyb,
            },
        )

    def overseas_volume_power(
        self,
        *,
        exchange: str,
        nday: str = "0",
        volume_range: str = "0",
        keyb: str = "",
        auth: str = "",
        tr_cont: str = "",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        from tradingagents.dataflows.intraday.ranking_batch import read_market_ranking

        return read_market_ranking(
            self,
            method="GET",
            path="/uapi/overseas-stock/v1/ranking/volume-power",
            tr_id="HHDFS76280000",
            tr_cont=tr_cont,
            params={
                "EXCD": exchange,
                "NDAY": nday,
                "VOL_RANG": volume_range,
                "AUTH": auth,
                "KEYB": keyb,
            },
        )

    def overseas_trade_volume(
        self,
        *,
        exchange: str,
        nday: str = "0",
        volume_range: str = "0",
        keyb: str = "",
        auth: str = "",
        tr_cont: str = "",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        return self.request_json(
            method="GET",
            path="/uapi/overseas-stock/v1/ranking/trade-vol",
            tr_id="HHDFS76310010",
            tr_cont=tr_cont,
            params={
                "EXCD": exchange,
                "NDAY": nday,
                "VOL_RANG": volume_range,
                "KEYB": keyb,
                "AUTH": auth,
                "PRC1": "",
                "PRC2": "",
            },
        )

    def overseas_countries_holiday(
        self,
        *,
        trade_date: str,
        nk: str = "",
        fk: str = "",
        tr_cont: str = "",
    ) -> tuple[dict[str, Any], requests.structures.CaseInsensitiveDict[str]]:
        return self.request_json(
            method="GET",
            path="/uapi/overseas-stock/v1/quotations/countries-holiday",
            tr_id="CTOS5011R",
            tr_cont=tr_cont,
            params={
                "TRAD_DT": trade_date,
                "CTX_AREA_NK": nk,
                "CTX_AREA_FK": fk,
            },
        )

    def _is_token_usable(self) -> bool:
        if not self._access_token or not self._token_expires_at:
            return False
        refresh_at = self._token_expires_at - timedelta(seconds=self._token_refresh_skew_seconds)
        return datetime.now(timezone.utc) < refresh_at

    def _load_cached_token(self) -> str | None:
        if not self._token_file_cache_enabled or not self._token_cache_path.exists():
            return None
        try:
            payload = json.loads(self._token_cache_path.read_text(encoding="utf-8"))
            token = str(payload.get("access_token") or "").strip()
            expires_at_raw = str(payload.get("expires_at") or "").strip()
            if not token or not expires_at_raw:
                return None
            expires_at = datetime.fromisoformat(expires_at_raw)
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            self._access_token = token
            self._token_expires_at = expires_at.astimezone(timezone.utc)
            if not self._is_token_usable():
                return None
            return token
        except Exception:
            return None

    def _save_cached_token(self) -> None:
        if (
            not self._token_file_cache_enabled
            or not self._access_token
            or self._token_expires_at is None
        ):
            return
        payload = {
            "access_token": self._access_token,
            "expires_at": self._token_expires_at.astimezone(timezone.utc).isoformat(),
            "issued_at": datetime.now(timezone.utc).isoformat(),
            "source": "api",
        }
        try:
            atomic_write_json(self._token_cache_path, payload, mode=0o600)
        except (OSError, TypeError, ValueError) as exc:
            raise KisApiError("KIS token cache could not be persisted safely.") from exc

    def fetch_balance(self, *, account_no: str, product_code: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        tr_id = "VTTC8434R" if self.environment == "demo" else "TTTC8434R"
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "01",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        positions: list[dict[str, Any]] = []
        summary: dict[str, Any] = {}
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/domestic-stock/v1/trading/inquire-balance",
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            positions.extend(payload.get("output1") or [])
            output2 = payload.get("output2") or []
            if isinstance(output2, list) and output2:
                summary = output2[0]
            elif isinstance(output2, dict):
                summary = output2
            tr_cont_header = str(headers.get("tr_cont") or "")
            next_fk = str(payload.get("ctx_area_fk100") or "")
            next_nk = str(payload.get("ctx_area_nk100") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK100"] = next_fk
            params["CTX_AREA_NK100"] = next_nk
            tr_cont = "N"

        return positions, summary

    def fetch_overseas_present_balance(
        self,
        *,
        account_no: str,
        product_code: str,
        won_currency: bool = True,
        country_code: str = "840",
        market_code: str = "00",
        inquiry_type: str = "00",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        tr_id = "VTRP6504R" if self.environment == "demo" else "CTRP6504R"
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "WCRC_FRCR_DVSN_CD": "01" if won_currency else "02",
            "NATN_CD": country_code,
            "TR_MKET_CD": market_code,
            "INQR_DVSN_CD": inquiry_type,
        }
        positions: list[dict[str, Any]] = []
        summary: dict[str, Any] = {}
        usd_reference_rates: set[float] = set()
        invalid_usd_reference = False
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/overseas-stock/v1/trading/inquire-present-balance",
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            positions.extend(_coerce_records(payload.get("output1")))
            # Keep the documented USD reference rate; never infer FX from
            # stock prices, which this endpoint already normalizes to KRW.
            for currency_row in _coerce_records(payload.get("output2")):
                if str(currency_row.get("crcy_cd") or "").strip().upper() != "USD":
                    continue
                rate = _first_float(currency_row, ("frst_bltn_exrt",))
                if rate is None or not math.isfinite(rate) or rate <= 0:
                    invalid_usd_reference = True
                else:
                    usd_reference_rates.add(rate)
            summary_records = _coerce_records(payload.get("output3")) or _coerce_records(payload.get("output2"))
            if summary_records:
                summary = summary_records[0]
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            tr_cont = "N"

        if not invalid_usd_reference and len(usd_reference_rates) == 1:
            summary = dict(summary)
            summary["fx_quote"] = {
                "base_currency": "USD",
                "quote_currency": "KRW",
                "rate": next(iter(usd_reference_rates)),
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "source": "kis.inquire_present_balance.output2.frst_bltn_exrt",
                "kind": "BROKER_REFERENCE_RATE",
            }
        return positions, summary

    def fetch_overseas_pending_orders(
        self,
        *,
        account_no: str,
        product_code: str,
        exchange_code: str = "NASD",
    ) -> list[dict[str, Any]]:
        tr_id = "TTTS3018R"
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "OVRS_EXCG_CD": exchange_code,
            "SORT_SQN": "DS",
            "CTX_AREA_FK200": "",
            "CTX_AREA_NK200": "",
        }
        orders: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/overseas-stock/v1/trading/inquire-nccs",
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            orders.extend(_coerce_records(payload.get("output")))
            tr_cont_header = str(headers.get("tr_cont") or "")
            next_fk = str(payload.get("ctx_area_fk200") or "")
            next_nk = str(payload.get("ctx_area_nk200") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK200"] = next_fk
            params["CTX_AREA_NK200"] = next_nk
            tr_cont = "N"

        return orders

    def fetch_pending_orders(
        self,
        *,
        account_no: str,
        product_code: str,
        query_date: datetime | None = None,
    ) -> list[dict[str, Any]]:
        current = (query_date or datetime.now()).strftime("%Y%m%d")
        tr_id = "VTTC0081R" if self.environment == "demo" else "TTTC0081R"
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "INQR_STRT_DT": current,
            "INQR_END_DT": current,
            "SLL_BUY_DVSN_CD": "00",
            "PDNO": "",
            "CCLD_DVSN": "02",
            "INQR_DVSN": "00",
            "INQR_DVSN_3": "00",
            "ORD_GNO_BRNO": "",
            "ODNO": "",
            "INQR_DVSN_1": "",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
            "EXCG_ID_DVSN_CD": "KRX",
        }
        orders: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/domestic-stock/v1/trading/inquire-daily-ccld",
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            orders.extend(payload.get("output1") or [])
            tr_cont_header = str(headers.get("tr_cont") or "")
            next_fk = str(payload.get("ctx_area_fk100") or "")
            next_nk = str(payload.get("ctx_area_nk100") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK100"] = next_fk
            params["CTX_AREA_NK100"] = next_nk
            tr_cont = "N"

        return orders

    def fetch_domestic_order_fills(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        symbol: str = "",
        side_code: str = "00",
    ) -> list[dict[str, Any]]:
        start_text = _date_param(start_date)
        end_text = _date_param(end_date)
        cutoff = datetime.now().date() - timedelta(days=90)
        pd_dv = "before" if _date_from_param(start_text) < cutoff else "inner"
        if self.environment == "demo":
            tr_id = "VTSC9215R" if pd_dv == "before" else "VTTC0081R"
        else:
            tr_id = "CTSC9215R" if pd_dv == "before" else "TTTC0081R"
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "INQR_STRT_DT": start_text,
            "INQR_END_DT": end_text,
            "SLL_BUY_DVSN_CD": side_code,
            "PDNO": symbol,
            "CCLD_DVSN": "01",
            "INQR_DVSN": "01",
            "INQR_DVSN_3": "00",
            "ORD_GNO_BRNO": "",
            "ODNO": "",
            "INQR_DVSN_1": "",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
            "EXCG_ID_DVSN_CD": "KRX",
        }
        rows: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/domestic-stock/v1/trading/inquire-daily-ccld",
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output1")))
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK100"] = str(payload.get("ctx_area_fk100") or "")
            params["CTX_AREA_NK100"] = str(payload.get("ctx_area_nk100") or "")
            tr_cont = "N"

        return rows

    def fetch_domestic_period_profit(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        symbol: str = "",
        sort_code: str = "02",
        inquiry_code: str = "00",
        balance_code: str = "00",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "INQR_STRT_DT": _date_param(start_date),
            "INQR_END_DT": _date_param(end_date),
            "SORT_DVSN": sort_code,
            "INQR_DVSN": inquiry_code,
            "CBLC_DVSN": balance_code,
            "PDNO": symbol,
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        return self._fetch_domestic_period_profit_page(
            path="/uapi/domestic-stock/v1/trading/inquire-period-profit",
            tr_id="TTTC8708R",
            params=params,
        )

    def fetch_domestic_period_trade_profit(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        symbol: str = "",
        sort_code: str = "02",
        balance_code: str = "00",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "SORT_DVSN": sort_code,
            "INQR_STRT_DT": _date_param(start_date),
            "INQR_END_DT": _date_param(end_date),
            "CBLC_DVSN": balance_code,
            "PDNO": symbol,
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        return self._fetch_domestic_period_profit_page(
            path="/uapi/domestic-stock/v1/trading/inquire-period-trade-profit",
            tr_id="TTTC8715R",
            params=params,
        )

    def fetch_domestic_period_rights(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        inquiry_code: str = "03",
        right_type_code: str = "",
        symbol: str = "",
        product_type_code: str = "",
    ) -> list[dict[str, Any]]:
        params = {
            "INQR_DVSN": inquiry_code,
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "INQR_STRT_DT": _date_param(start_date),
            "INQR_END_DT": _date_param(end_date),
            "CUST_RNCNO25": "",
            "HMID": "",
            "RGHT_TYPE_CD": right_type_code,
            "PDNO": symbol,
            "PRDT_TYPE_CD": product_type_code,
            "CTX_AREA_NK100": "",
            "CTX_AREA_FK100": "",
        }
        rows: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/domestic-stock/v1/trading/period-rights",
                tr_id="CTRGA011R",
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output")))
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK100"] = str(payload.get("ctx_area_fk100") or "")
            params["CTX_AREA_NK100"] = str(payload.get("ctx_area_nk100") or "")
            tr_cont = "N"

        return rows

    def fetch_domestic_cashflow_ledger(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
    ) -> list[dict[str, Any]]:
        """Return dated cashflow ledger rows when a supported KIS endpoint is wired.

        The public KIS period-profit APIs used by this project expose aggregate
        deposit/withdrawal fields, but they are not a dated deposit ledger. Until
        a stable endpoint is configured and tested, callers must treat this as
        unavailable and must not synthesize dated deposits from aggregate totals.
        """

        _ = (account_no, product_code, start_date, end_date)
        return []

    def _fetch_domestic_period_profit_page(
        self,
        *,
        path: str,
        tr_id: str,
        params: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        summary: dict[str, Any] = {}
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path=path,
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output1")))
            summary_records = _coerce_records(payload.get("output2"))
            if summary_records:
                summary = summary_records[0]
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK100"] = str(payload.get("ctx_area_fk100") or "")
            params["CTX_AREA_NK100"] = str(payload.get("ctx_area_nk100") or "")
            tr_cont = "N"

        return rows, summary

    def fetch_overseas_order_fills(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        symbol: str = "%",
        exchange_code: str = "%",
        side_code: str = "00",
        fill_code: str = "01",
        sort_sequence: str = "DS",
    ) -> list[dict[str, Any]]:
        tr_id = "VTTS3035R" if self.environment == "demo" else "TTTS3035R"
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "PDNO": "" if self.environment == "demo" else symbol,
            "ORD_STRT_DT": _date_param(start_date),
            "ORD_END_DT": _date_param(end_date),
            "SLL_BUY_DVSN": "00" if self.environment == "demo" else side_code,
            "CCLD_NCCS_DVSN": "00" if self.environment == "demo" else fill_code,
            "OVRS_EXCG_CD": "" if self.environment == "demo" else exchange_code,
            "SORT_SQN": sort_sequence,
            "ORD_DT": "",
            "ORD_GNO_BRNO": "",
            "ODNO": "",
            "CTX_AREA_NK200": "",
            "CTX_AREA_FK200": "",
        }
        rows: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/overseas-stock/v1/trading/inquire-ccnl",
                tr_id=tr_id,
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output")))
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_NK200"] = str(payload.get("ctx_area_nk200") or "")
            params["CTX_AREA_FK200"] = str(payload.get("ctx_area_fk200") or "")
            tr_cont = "N"

        return rows

    def fetch_overseas_period_transactions(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        exchange_code: str = "NAS",
        symbol: str = "",
        side_code: str = "00",
        loan_code: str = "",
    ) -> list[dict[str, Any]]:
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "ERLM_STRT_DT": _date_param(start_date),
            "ERLM_END_DT": _date_param(end_date),
            "OVRS_EXCG_CD": exchange_code,
            "PDNO": symbol,
            "SLL_BUY_DVSN_CD": side_code,
            "LOAN_DVSN_CD": loan_code,
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        rows: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/overseas-stock/v1/trading/inquire-period-trans",
                tr_id="CTOS4001R",
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output1")))
            rows.extend(_coerce_records(payload.get("output2")))
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK100"] = str(payload.get("ctx_area_fk100") or "")
            params["CTX_AREA_NK100"] = str(payload.get("ctx_area_nk100") or "")
            tr_cont = "N"

        return rows

    def fetch_overseas_period_profit(
        self,
        *,
        account_no: str,
        product_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        exchange_code: str = "NASD",
        country_code: str = "",
        currency_code: str = "USD",
        symbol: str = "",
        won_currency_code: str = "02",
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        params = {
            "CANO": account_no,
            "ACNT_PRDT_CD": product_code,
            "OVRS_EXCG_CD": exchange_code,
            "NATN_CD": country_code,
            "CRCY_CD": currency_code,
            "PDNO": symbol,
            "INQR_STRT_DT": _date_param(start_date),
            "INQR_END_DT": _date_param(end_date),
            "WCRC_FRCR_DVSN_CD": won_currency_code,
            "CTX_AREA_FK200": "",
            "CTX_AREA_NK200": "",
        }
        rows: list[dict[str, Any]] = []
        summary: dict[str, Any] = {}
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/overseas-stock/v1/trading/inquire-period-profit",
                tr_id="TTTS3039R",
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output1")))
            summary_records = _coerce_records(payload.get("output2"))
            if summary_records:
                summary = summary_records[0]
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            params["CTX_AREA_FK200"] = str(payload.get("ctx_area_fk200") or "")
            params["CTX_AREA_NK200"] = str(payload.get("ctx_area_nk200") or "")
            tr_cont = "N"

        return rows, summary

    def fetch_domestic_index_price_history(
        self,
        *,
        index_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
    ) -> list[dict[str, Any]]:
        params = {
            "FID_PERIOD_DIV_CODE": "D",
            "FID_COND_MRKT_DIV_CODE": "U",
            "FID_INPUT_ISCD": index_code,
            "FID_INPUT_DATE_1": _date_param(end_date),
        }
        rows: list[dict[str, Any]] = []
        tr_cont = ""

        while True:
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/domestic-stock/v1/quotations/inquire-index-daily-price",
                tr_id="FHPUP02120000",
                params=params,
                tr_cont=tr_cont,
            )
            rows.extend(_coerce_records(payload.get("output1")))
            rows.extend(_coerce_records(payload.get("output2")))
            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            tr_cont = "N"

        return _filter_rows_by_date(rows, start_date=start_date, end_date=end_date)

    def fetch_overseas_daily_price_history(
        self,
        *,
        symbol: str,
        exchange_code: str,
        start_date: date | datetime | str,
        end_date: date | datetime | str,
        max_pages: int = 3,
        max_elapsed_seconds: float = 45.0,
    ) -> list[dict[str, Any]]:
        params = {
            "AUTH": "",
            "EXCD": exchange_code,
            "SYMB": symbol,
            "GUBN": "0",
            "BYMD": _date_param(end_date),
            "MODP": "1",
        }
        rows: list[dict[str, Any]] = []
        tr_cont = ""
        started_at = monotonic()
        seen_page_fingerprints: set[str] = set()
        page_limit = max(1, int(max_pages or 1))
        elapsed_limit = max(1.0, float(max_elapsed_seconds or 1.0))

        for _page_index in range(page_limit):
            if monotonic() - started_at >= elapsed_limit:
                break
            payload, headers = self.request_json(
                method="GET",
                path="/uapi/overseas-price/v1/quotations/dailyprice",
                tr_id="HHDFS76240000",
                params=dict(params),
                tr_cont=tr_cont,
            )
            page_rows = [
                *_coerce_records(payload.get("output1")),
                *_coerce_records(payload.get("output2")),
            ]
            if not page_rows:
                break
            page_fingerprint = _records_fingerprint(page_rows)
            if page_fingerprint in seen_page_fingerprints:
                break
            seen_page_fingerprints.add(page_fingerprint)
            rows.extend(page_rows)

            page_dates = [candidate for candidate in (_row_date_candidate(row) for row in page_rows) if candidate]
            if page_dates:
                oldest_date = min(page_dates)
                if oldest_date <= _date_from_param(_date_param(start_date)):
                    break
                next_cursor = oldest_date - timedelta(days=1)
                current_cursor = _date_from_param(str(params.get("BYMD") or ""))
                if next_cursor >= current_cursor:
                    break
                params["BYMD"] = _date_param(next_cursor)

            tr_cont_header = str(headers.get("tr_cont") or "")
            if tr_cont_header not in {"M", "F"}:
                break
            tr_cont = "N"

        return _filter_rows_by_date(_dedupe_records(rows), start_date=start_date, end_date=end_date)


def validate_kis_credentials(
    *,
    require_account: bool = False,
    account_no: str | None = None,
    product_code: str | None = None,
) -> dict[str, Any]:
    client = KisClient.from_api_keys()
    token = client.issue_access_token()
    result = {
        "environment": client.environment,
        "token_issued": bool(token),
    }
    if require_account:
        acct = account_no or get_api_key("KIS_ACCOUNT_NO")
        prod = product_code or get_api_key("KIS_PRODUCT_CODE") or "01"
        if not acct:
            raise PortfolioConfigurationError("KIS account number is required for account snapshot validation.")
        positions, summary = client.fetch_balance(account_no=acct, product_code=prod)
        result["positions_count"] = len(positions)
        result["summary_fields"] = sorted(summary.keys())
    return result


def load_account_snapshot_from_kis(profile: PortfolioProfile) -> AccountSnapshot:
    if not profile.account_no:
        raise PortfolioConfigurationError(
            "Portfolio profile is missing account_no. Add it to config/portfolio_profiles.toml "
            "or provide KIS_ACCOUNT_NO / KIS_Developers_ACCOUNT_NO."
        )
    if not profile.product_code:
        raise PortfolioConfigurationError("Portfolio profile is missing product_code.")

    client = KisClient.from_api_keys(environment=profile.broker_environment)
    now = datetime.now().astimezone()
    warnings: list[str] = []
    pending_orders_verified = True
    market_scope = str(getattr(profile, "market_scope", "kr") or "kr").strip().lower()
    if market_scope in {"us", "overseas"}:
        positions_payload, summary_payload = client.fetch_overseas_present_balance(
            account_no=profile.account_no,
            product_code=profile.product_code,
        )
        try:
            pending_payload = client.fetch_overseas_pending_orders(
                account_no=profile.account_no,
                product_code=profile.product_code,
            )
        except Exception as exc:
            pending_payload = []
            pending_orders_verified = False
            warnings.append(
                "KIS overseas pending-order lookup failed; continuing with balance-only account snapshot. "
                f"reason={_summarize_optional_kis_error(exc)}"
            )
        positions = _build_overseas_positions(positions_payload, warnings=warnings)
    else:
        positions_payload, summary_payload = client.fetch_balance(
            account_no=profile.account_no,
            product_code=profile.product_code,
        )
        try:
            pending_payload = client.fetch_pending_orders(
                account_no=profile.account_no,
                product_code=profile.product_code,
                query_date=now,
            )
        except Exception as exc:
            pending_payload = []
            pending_orders_verified = False
            warnings.append(
                "KIS pending-order lookup failed; continuing with balance-only account snapshot. "
                f"reason={_summarize_optional_kis_error(exc)}"
            )
        positions = _build_domestic_positions(positions_payload, warnings=warnings)

    pending_orders: list[PendingOrder] = []
    for item in pending_payload:
        broker_symbol = str(item.get("pdno") or item.get("ovrs_pdno") or "").strip()
        identity_ticker = None
        if broker_symbol:
            try:
                identity_ticker = resolve_identity(
                    broker_symbol,
                    str(item.get("prdt_name") or item.get("ovrs_item_name") or "").strip() or None,
                ).canonical_ticker
            except Exception:
                identity_ticker = None
        side_code = str(item.get("sll_buy_dvsn_cd") or item.get("sll_buy_dvsn") or "").strip()
        side_name = str(item.get("sll_buy_dvsn_name") or "").strip().lower()
        pending_orders.append(
            PendingOrder(
                broker_order_id=str(item.get("odno") or ""),
                broker_symbol=broker_symbol,
                canonical_ticker=identity_ticker,
                side="buy" if side_code == "02" or "buy" in side_name else "sell",
                qty=_first_float(item, ("ord_qty", "ft_ord_qty", "tot_ccld_qty")) or 0.0,
                remaining_qty=_first_float(item, ("nccs_qty", "rmn_qty")) or 0.0,
                status=str(item.get("ord_stat_name") or item.get("ccld_dvsn_name") or "open"),
            )
        )

    positions_market_value = sum(position.market_value_krw for position in positions)
    cash_snapshot = _extract_cash_snapshot(
        summary_payload=summary_payload,
        positions_market_value=positions_market_value,
        profile=profile,
    )
    warnings.extend(cash_snapshot["warnings"])
    # A failed reconciliation is not evidence of zero outstanding orders.
    # Preserve balances for reporting, but fail the existing account gates.
    cash_snapshot["cash_diagnostics"]["pending_orders_status"] = (
        "VERIFIED" if pending_orders_verified else "UNVERIFIED")
    if not pending_orders_verified:
        cash_snapshot["cash_diagnostics"]["balance_snapshot_health"] = cash_snapshot["snapshot_health"]
        cash_snapshot["snapshot_health"] = "INVALID_SNAPSHOT"

    return AccountSnapshot(
        snapshot_id=f"{now.strftime('%Y%m%dT%H%M%S')}_kis_{profile.account_no}-{profile.product_code}",
        as_of=now.isoformat(),
        broker="kis",
        account_id=f"{profile.account_no}-{profile.product_code}",
        currency="KRW",
        settled_cash_krw=int(cash_snapshot["settled_cash_krw"]),
        available_cash_krw=int(cash_snapshot["available_cash_krw"]),
        buying_power_krw=int(cash_snapshot["buying_power_krw"]),
        total_equity_krw=int(cash_snapshot["total_equity_krw"]),
        snapshot_health=str(cash_snapshot["snapshot_health"]),
        cash_diagnostics=dict(cash_snapshot["cash_diagnostics"]),
        pending_orders=tuple(pending_orders),
        positions=tuple(positions),
        constraints=profile.constraints,
        warnings=tuple(warnings),
    )


def _build_domestic_positions(
    positions_payload: list[dict[str, Any]],
    *,
    warnings: list[str],
) -> list[Position]:
    positions: list[Position] = []
    for item in positions_payload:
        broker_symbol = str(item.get("pdno") or "").strip()
        holding_qty = _first_float(item, ("hldg_qty",)) or 0.0
        if not broker_symbol:
            continue
        try:
            identity = resolve_identity(broker_symbol, str(item.get("prdt_name") or "").strip() or None)
        except Exception:
            warnings.append(f"Could not resolve broker symbol '{broker_symbol}'.")
            continue
        positions.append(
            Position(
                broker_symbol=broker_symbol,
                canonical_ticker=identity.canonical_ticker,
                display_name=identity.display_name,
                sector=None,
                quantity=holding_qty,
                available_qty=_sellable_quantity(item, ("ord_psbl_qty",), holding_qty, warnings),
                avg_cost_krw=int(_first_float(item, ("pchs_avg_pric",)) or 0),
                market_price_krw=int(_first_float(item, ("prpr",)) or 0),
                market_value_krw=int(_first_float(item, ("evlu_amt",)) or 0),
                unrealized_pnl_krw=int(_first_float(item, ("evlu_pfls_amt",)) or 0),
            )
        )
    return positions


def _build_overseas_positions(
    positions_payload: list[dict[str, Any]],
    *,
    warnings: list[str],
) -> list[Position]:
    positions: list[Position] = []
    for item in positions_payload:
        broker_symbol = str(item.get("pdno") or item.get("ovrs_pdno") or item.get("std_pdno") or "").strip()
        display_name = str(item.get("ovrs_item_name") or item.get("prdt_name") or "").strip() or None
        holding_qty = _first_float(item, ("cblc_qty13", "ovrs_cblc_qty", "hldg_qty")) or 0.0
        if not broker_symbol:
            continue
        try:
            identity = resolve_identity(broker_symbol, display_name)
        except Exception:
            warnings.append(f"Could not resolve overseas broker symbol '{broker_symbol}'.")
            continue

        # ``fetch_overseas_present_balance`` requests WCRC_FRCR_DVSN_CD=01,
        # so these unit-price fields are already won-denominated. Multiplying
        # them by ``bass_exrt`` again inflated US prices by roughly 1,400x.
        avg_cost = _first_float(item, ("avg_unpr3", "pchs_avg_pric"))
        market_price = _first_float(item, ("ovrs_now_pric1", "now_pric2", "prpr"))
        market_value = _first_int(
            item,
            (
                "frcr_evlu_amt2",
                "ovrs_stck_evlu_amt",
                "evlu_amt_smtl",
                "evlu_amt_smtl_amt",
            ),
        )
        if market_value is None and market_price is not None:
            market_value = int(round(market_price * holding_qty))

        positions.append(
            Position(
                broker_symbol=broker_symbol,
                canonical_ticker=identity.canonical_ticker,
                display_name=display_name or identity.display_name,
                sector=None,
                quantity=holding_qty,
                available_qty=_sellable_quantity(item, ("ord_psbl_qty1", "ord_psbl_qty"), holding_qty, warnings),
                avg_cost_krw=int(avg_cost or 0),
                market_price_krw=int(market_price or 0),
                market_value_krw=int(market_value or 0),
                unrealized_pnl_krw=int(
                    _first_float(item, ("evlu_pfls_amt2", "frcr_evlu_pfls_amt", "evlu_pfls_amt")) or 0
                ),
            )
        )
    return positions


def _sellable_quantity(
    item: dict[str, Any], keys: tuple[str, ...], holding_qty: float, warnings: list[str]
) -> float:
    value = _first_float(item, keys)
    if value is None or not math.isfinite(value) or value < 0 or value > holding_qty:
        warnings.append("KIS sellable quantity was missing or invalid; available quantity set to zero pending broker recheck.")
        return 0.0
    return value


def _coerce_records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        return [value] if value else []
    return []


def _records_fingerprint(rows: list[dict[str, Any]]) -> str:
    return json.dumps(rows, sort_keys=True, ensure_ascii=False, default=str)


def _dedupe_records(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        fingerprint = json.dumps(row, sort_keys=True, ensure_ascii=False, default=str)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        deduped.append(row)
    return deduped


def _date_param(value: date | datetime | str) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y%m%d")
    if isinstance(value, date):
        return value.strftime("%Y%m%d")
    text = str(value or "").strip()
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        return text[:10].replace("-", "")
    return re.sub(r"\D", "", text)[:8]


def _date_from_param(value: str) -> date:
    text = _date_param(value)
    if len(text) != 8:
        return datetime.now().date()
    return date(int(text[:4]), int(text[4:6]), int(text[6:8]))


def _filter_rows_by_date(
    rows: list[dict[str, Any]],
    *,
    start_date: date | datetime | str,
    end_date: date | datetime | str,
) -> list[dict[str, Any]]:
    start = _date_from_param(_date_param(start_date))
    end = _date_from_param(_date_param(end_date))
    filtered: list[dict[str, Any]] = []
    for row in rows:
        row_date = _row_date_candidate(row)
        if row_date is None or start <= row_date <= end:
            filtered.append(row)
    return filtered


def _row_date_candidate(row: dict[str, Any]) -> date | None:
    for key in ("stck_bsop_date", "xymd", "bsop_date", "trd_dd", "date", "ord_dt", "trad_dt", "erlm_dt"):
        text = _date_param(row.get(key, ""))
        if len(text) == 8:
            return date(int(text[:4]), int(text[4:6]), int(text[6:8]))
    return None


def _first_float(payload: dict[str, Any], keys: tuple[str, ...]) -> float | None:
    for key in keys:
        value = payload.get(key)
        if value in (None, ""):
            continue
        try:
            if isinstance(value, str):
                value = value.replace(",", "")
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


def _first_int(payload: dict[str, Any], keys: tuple[str, ...]) -> int | None:
    value = _first_float(payload, keys)
    if value is None:
        return None
    return int(round(value))


def _parse_positive_int(value: object, *, default: int) -> int:
    try:
        parsed = int(value)
        return parsed if parsed > 0 else default
    except (TypeError, ValueError):
        return default


def _read_bool_env(name: str, *, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def _default_token_cache_path(*, environment: str, app_key: str) -> Path:
    key_prefix = (app_key or "unknown").strip()[:8] or "unknown"
    return Path.home() / ".cache" / "tradingagents" / f"kis_token_{environment}_{key_prefix}.json"


def _looks_like_auth_error(payload: dict[str, Any]) -> bool:
    message = f"{payload.get('msg_cd', '')} {payload.get('msg1', '')}".lower()
    auth_markers = ("auth", "token", "access", "expired", "만료", "토큰", "인증")
    return any(marker in message for marker in auth_markers)


def _looks_like_transient_kis_error(payload: dict[str, Any]) -> bool:
    message = f"{payload.get('msg_cd', '')} {payload.get('msg1', '')}".lower()
    transient_markers = (
        "temporar",
        "timeout",
        "timed out",
        "too many",
        "rate",
        "server",
        "busy",
        "internal",
        "일시",
        "잠시",
        "서버",
        "초과",
        "혼잡",
    )
    return any(marker in message for marker in transient_markers)


def _kis_request_max_attempts() -> int:
    raw = os.getenv("KIS_API_MAX_RETRIES", "3").strip()
    try:
        return max(1, int(raw))
    except ValueError:
        return 3


def _sleep_before_kis_retry(
    attempt: int,
    *,
    response: requests.Response | None = None,
) -> None:
    retry_after = None
    if response is not None:
        retry_after_header = str(response.headers.get("Retry-After") or "").strip()
        if retry_after_header.isdigit():
            retry_after = float(retry_after_header)
    delay = retry_after if retry_after is not None else min(0.5 * (2 ** max(0, attempt)), 2.0)
    sleep(max(0.0, delay))


def _summarize_optional_kis_error(exc: Exception) -> str:
    if isinstance(exc, requests.HTTPError):
        response = exc.response
        if response is not None:
            status = str(getattr(response, "status_code", "") or "").strip()
            reason = str(getattr(response, "reason", "") or "").strip()
            return " ".join(part for part in (status, reason) if part) or "HTTPError"
    text = str(exc).strip() or exc.__class__.__name__
    text = re.sub(r"(CANO=)[^&\s]+", r"\1***", text)
    text = re.sub(r"(ACNT_PRDT_CD=)[^&\s]+", r"\1***", text)
    return text[:240]


def _extract_cash_snapshot(
    *,
    summary_payload: dict[str, Any],
    positions_market_value: int,
    profile: PortfolioProfile,
) -> dict[str, Any]:
    cash_fields = _parse_numeric_fields(
        summary_payload,
        {
            "dnca_tot_amt",
            "dncl_amt",
            "ord_psbl_amt",
            "ord_psbl_cash",
            "buy_psbl_amt",
            "buy_psbl_cash",
            "buy_mgn_amt",
            "tot_dncl_amt",
            "tot_evlu_amt",
            "nass_amt",
            "tot_asst_amt",
            "wdrw_psbl_tot_amt",
            "frcr_use_psbl_amt",
            "evlu_amt_smtl_amt",
            "frcr_evlu_tota",
            "pchs_amt_smtl_amt",
        },
    )
    settled_cash = _first_numeric(
        summary_payload, ("dnca_tot_amt", "dncl_amt", "tot_dncl_amt", "ord_psbl_cash", "ord_psbl_amt")
    )
    if settled_cash is None:
        settled_cash = 0
    available_cash = _first_numeric(
        summary_payload,
        (
            "ord_psbl_cash",
            "ord_psbl_amt",
            "buy_psbl_cash",
            "buy_psbl_amt",
            "wdrw_psbl_tot_amt",
            "frcr_use_psbl_amt",
            "dnca_tot_amt",
            "dncl_amt",
            "tot_dncl_amt",
        ),
    )
    if available_cash is None:
        available_cash = settled_cash
    buying_power = _first_numeric(
        summary_payload,
        (
            "buy_psbl_amt",
            "buy_psbl_cash",
            "ord_psbl_amt",
            "ord_psbl_cash",
            "frcr_use_psbl_amt",
            "wdrw_psbl_tot_amt",
            "buy_mgn_amt",
            "dnca_tot_amt",
        ),
    )
    if buying_power is None:
        buying_power = available_cash
    equity_selection = _select_total_equity_candidate(summary_payload, profile=profile)
    reported_equity = equity_selection.get("value")
    selected_equity_field = str(equity_selection.get("field") or "") or None
    # Buying power can include credit or unsettled proceeds; it is not net assets.
    # A reported zero (or lower equity due to liabilities) is authoritative too.
    total_equity = (
        int(reported_equity)
        if reported_equity is not None
        else int(positions_market_value + max(settled_cash, 0))
    )

    snapshot_health = "VALID"
    warnings: list[str] = []
    if not summary_payload:
        snapshot_health = "INVALID_SNAPSHOT"
        warnings.append("KIS balance summary payload was empty.")
    elif not cash_fields and positions_market_value == 0:
        snapshot_health = "INVALID_SNAPSHOT"
        warnings.append("Could not parse numeric cash or equity fields from KIS balance summary.")
    elif positions_market_value == 0 and max(available_cash, buying_power, settled_cash) < profile.constraints.min_trade_krw:
        snapshot_health = "WATCHLIST_ONLY"
        warnings.append(
            "Account snapshot has no positions and insufficient cash for the configured minimum trade; portfolio output is watchlist-only."
        )
    elif max(available_cash, buying_power) < profile.constraints.min_trade_krw:
        snapshot_health = "CAPITAL_CONSTRAINED"
        warnings.append("Account snapshot has insufficient deployable cash for the configured minimum trade.")

    if reported_equity is None:
        warnings.append("KIS summary did not expose a trusted total-equity field; account value fell back to cash plus positions.")

    return {
        "settled_cash_krw": int(settled_cash),
        "available_cash_krw": int(available_cash),
        "buying_power_krw": int(buying_power),
        "total_equity_krw": int(total_equity),
        "snapshot_health": snapshot_health,
        "warnings": warnings,
        "cash_diagnostics": {
            **({"fx_quote": {key: summary_payload["fx_quote"].get(key) for key in (
                "base_currency", "quote_currency", "rate", "observed_at", "source", "kind"
            )}} if isinstance(summary_payload.get("fx_quote"), dict) else {}),
            "summary_fields_present": sorted(summary_payload.keys()),
            "parsed_numeric_fields": cash_fields,
            "positions_market_value_krw": int(positions_market_value),
            "selected_fields": {
                "settled_cash": _selected_field(
                    summary_payload,
                    ("dnca_tot_amt", "dncl_amt", "tot_dncl_amt", "ord_psbl_cash", "ord_psbl_amt"),
                ),
                "available_cash": _selected_field(
                    summary_payload,
                    (
                        "ord_psbl_cash",
                        "ord_psbl_amt",
                        "buy_psbl_cash",
                        "buy_psbl_amt",
                        "wdrw_psbl_tot_amt",
                        "frcr_use_psbl_amt",
                        "dnca_tot_amt",
                        "dncl_amt",
                        "tot_dncl_amt",
                    ),
                ),
                "buying_power": _selected_field(
                    summary_payload,
                    (
                        "buy_psbl_amt",
                        "buy_psbl_cash",
                        "ord_psbl_amt",
                        "ord_psbl_cash",
                        "frcr_use_psbl_amt",
                        "wdrw_psbl_tot_amt",
                        "buy_mgn_amt",
                        "dnca_tot_amt",
                    ),
                ),
                "total_equity": _selected_field(
                    summary_payload,
                    (selected_equity_field,) if selected_equity_field else tuple(),
                ),
                "total_equity_candidates": equity_selection.get("candidates") or {},
            },
        },
    }


def _parse_numeric_fields(payload: dict[str, Any], allowed_keys: set[str]) -> dict[str, int]:
    parsed: dict[str, int] = {}
    for key, value in payload.items():
        if key not in allowed_keys:
            continue
        numeric = _maybe_int(value)
        if numeric is None:
            continue
        parsed[key] = numeric
    return parsed


def _select_total_equity_candidate(payload: dict[str, Any], *, profile: PortfolioProfile) -> dict[str, Any]:
    market_scope = str(getattr(profile, "market_scope", "kr") or "kr").strip().lower()
    # Stock valuation and foreign-currency valuation are components, not total
    # account equity. In particular, do not relabel a foreign amount as KRW NAV.
    if market_scope in {"us", "overseas"}:
        priority = ("tot_asst_amt", "nass_amt", "tot_evlu_amt")
    else:
        priority = ("nass_amt", "tot_asst_amt", "tot_evlu_amt")
    candidates = {
        key: numeric
        for key in priority
        if (numeric := _maybe_int(payload.get(key))) is not None
    }
    for key in priority:
        if key in candidates:
            return {"field": key, "value": candidates[key], "candidates": candidates}
    return {"field": None, "value": None, "candidates": candidates}


def _selected_field(payload: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        if _maybe_int(payload.get(key)) is not None:
            return key
    return None


def _first_numeric(payload: dict[str, Any], keys: tuple[str, ...]) -> int | None:
    for key in keys:
        numeric = _maybe_int(payload.get(key))
        if numeric is not None:
            return numeric
    return None


def _maybe_int(value: object) -> int | None:
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return None
