"""Private archive of the real-account fills the performance engine already fetched.

The account performance engine queries the broker's daily fill endpoints
(KIS ``inquire-daily-ccld`` / ``inquire-ccnl``) for its ledger. This module
persists exactly those in-process rows once per run, so the private trade
journal can read them later without touching the broker again. It never calls
an API, never reads credentials and never stores an account number, token or
cash/balance field: only a whitelist of per-fill fields is written.

The file lives in the run's private output directory (``portfolio-private``),
which the site builders never copy and the publisher refuses to push.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping

FILL_ARCHIVE_SCHEMA = "tradingagents.account-fills/v1"
FILL_ARCHIVE_FILENAME = "account_fills.json"
FILL_ENDPOINTS = {
    "domestic_order_fills": "KR",
    "overseas_order_fills": "US",
}
_QUANTITY_KEYS = {
    "domestic_order_fills": ("tot_ccld_qty", "ccld_qty"),
    "overseas_order_fills": ("ft_ccld_qty", "ccld_qty"),
}
_PRICE_KEYS = {
    "domestic_order_fills": ("avg_prvs", "ccld_unpr"),
    "overseas_order_fills": ("ft_ccld_unpr3", "ccld_unpr"),
}


class FillCapture:
    """Rows of the fill endpoints as fetched in-process, plus call outcomes."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, dict[str, Any]]] = []
        self.ok_calls = 0
        self.failed_calls = 0
        self.finished = False  # set once every planned fill query has returned

    def record(self, endpoint: str, rows: Iterable[Any] | None, *, failed: bool = False) -> None:
        if endpoint not in FILL_ENDPOINTS:
            return
        if failed:
            self.failed_calls += 1
            return
        self.ok_calls += 1
        for row in rows or ():
            if isinstance(row, dict):
                self.rows.append((endpoint, dict(row)))


def _text(row: Mapping[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return str(value).strip()
    return ""


def _positive(row: Mapping[str, Any], keys: tuple[str, ...]) -> float | None:
    for key in keys:
        value = row.get(key)
        if value in (None, "") or isinstance(value, bool):
            continue
        try:
            number = float(str(value).replace(",", ""))
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) and number > 0 else None
    return None


def _fill_date(row: Mapping[str, Any]) -> date | None:
    text = _text(row, ("ord_dt",))[:10]
    if len(text) == 8 and text.isdigit():
        text = f"{text[:4]}-{text[4:6]}-{text[6:8]}"
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def _side(row: Mapping[str, Any]) -> str | None:
    code = _text(row, ("sll_buy_dvsn_cd", "sll_buy_dvsn"))
    if code in {"02", "2"}:
        return "BUY"
    if code in {"01", "1"}:
        return "SELL"
    return None


def archive_fill_row(endpoint: str, row: Mapping[str, Any], *, observed_at: str) -> dict[str, Any] | None:
    """Whitelisted fill fields of one endpoint row, or ``None`` when it is not a usable fill."""

    market = FILL_ENDPOINTS.get(endpoint)
    day = _fill_date(row)
    side = _side(row)
    ticker = _text(row, ("pdno",)).upper()
    quantity = _positive(row, _QUANTITY_KEYS[endpoint]) if market else None
    price = _positive(row, _PRICE_KEYS[endpoint]) if market else None
    if market is None or day is None or side is None or not ticker or quantity is None or price is None:
        return None
    order_no = _text(row, ("odno",))
    currency = "KRW" if market == "KR" else (_text(row, ("tr_crcy_cd",)).upper() or "USD")
    return {
        "date": day.isoformat(),
        # The daily fill endpoints report the order time, not an execution time.
        "executed_at": None,
        "market": market,
        "ticker": ticker,
        "side": side,
        "quantity": quantity,
        "price": price,
        "currency": currency,
        "fill_id": f"{market}-{day.strftime('%Y%m%d')}-{order_no}" if order_no else None,
        "source_endpoint": endpoint,
        "observed_at": observed_at,
        "_order_time": _text(row, ("ord_tmd",)),
    }


def build_fill_archive(
    capture: FillCapture,
    *,
    market: str,
    as_of: str,
    end_date: date,
    query_start: date | None,
    query_end: date | None,
    observed_at: datetime,
) -> dict[str, Any]:
    observed = observed_at.isoformat()
    rejected: Counter[str] = Counter()
    seen: set[str] = set()
    fills: list[dict[str, Any]] = []
    for endpoint, row in capture.rows:
        item = archive_fill_row(endpoint, row, observed_at=observed)
        if item is None or item["market"] != market:
            rejected["malformed"] += 1
            continue
        if date.fromisoformat(item["date"]) > end_date:
            rejected["future"] += 1
            continue
        if item["fill_id"]:
            if item["fill_id"] in seen:
                rejected["duplicate"] += 1
                continue
            seen.add(item["fill_id"])
        fills.append(item)
    fills.sort(key=lambda item: (item["date"], item["_order_time"]))
    for item in fills:
        item.pop("_order_time")
    return {
        "schema": FILL_ARCHIVE_SCHEMA,
        "market": market,
        "as_of": as_of,
        "observed_at": observed,
        "query_start": query_start.isoformat() if query_start else None,
        "query_end": query_end.isoformat() if query_end else None,
        "complete": True,
        "fill_count": len(fills),
        "rejected": dict(sorted(rejected.items())),
        "fills": fills,
    }


def write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def write_fill_archive(
    private_dir: Path,
    capture: FillCapture | None,
    *,
    market: str,
    as_of: str,
    end_date: date,
    query_start: date | None,
    query_end: date | None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    """Persist the captured fills once; never raises. Returns a small diagnostic."""

    try:
        if capture is None or (capture.ok_calls == 0 and capture.failed_calls == 0):
            return {"status": "skipped", "reason": "fills_not_fetched"}
        if capture.failed_calls or not capture.finished:
            # A partial ledger would misstate positions and cost bases; keep the older archive instead.
            return {"status": "skipped", "reason": "fills_endpoint_failed"}
        payload = build_fill_archive(
            capture,
            market=market,
            as_of=as_of,
            end_date=end_date,
            query_start=query_start,
            query_end=query_end,
            observed_at=observed_at or datetime.now().astimezone(),
        )
        write_json_atomic(Path(private_dir) / FILL_ARCHIVE_FILENAME, payload)
        return {"status": "written", "fill_count": payload["fill_count"], "rejected": payload["rejected"]}
    except Exception as exc:  # the performance result must never depend on this archive
        return {"status": "failed", "error": type(exc).__name__}
