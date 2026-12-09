"""Deterministic "이번 주 할 일" block for the private account view (M1).

Everything here is information for a person. It never authorizes, approves or
transmits an order: ``order_ready`` and ``execution_authorized`` are always
False. The module performs no network, broker or ledger I/O (it only reads the
strict rules file when asked) and imports no execution module. Anything that
cannot be derived from the supplied account snapshot and report rows is shown
as "미확인"; nothing is guessed or defaulted.

Privacy: the strategy file is published as plaintext on a public site, so the
block carries ratios, percentages, counts and statuses only. It never emits an
absolute account amount (market values, used/remaining, pending notional, cash);
the only currency figure is the configured satellite limit itself.

Inputs are the structures the private payload build already holds: the
identifier-free account snapshot (positions with quantities), the report rows
(last price, sector, display name), the trade plan's FX/cash context and the
existing ``funded_rebalance`` result.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
import json
from math import isfinite
from pathlib import Path
import re
from typing import Any

SCHEMA = "tradingagents.account-first-screen/v1"
RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "account_rules.json"

UNKNOWN = "미확인"
DIRECT_CHECK = "직접 확인"
DISCLAIMER_KO = "참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다. 주문은 직접 판단·확인 후 직접 합니다."
RULES_UNKNOWN_KO = "설정 미확인"

_RULE_KEYS = ("core_target_pct", "satellite_target_pct", "rebalance_drift_pct", "status")
_REGIMES = {"UPTREND": "UPTREND", "UNDER_PRESSURE": "UNDER_PRESSURE", "CORRECTION": "CORRECTION"}
_SNAPSHOT_MAX_AGE = timedelta(hours=24)
_FX_MAX_AGE = timedelta(hours=24)
_CORE_TYPES = {"ETF", "INDEX", "INDEX_FUND", "INDEX_ETF"}
_SATELLITE_TYPES = {"STOCK", "EQUITY", "COMMON_STOCK", "COMMON"}
_TYPE_KEYS = ("instrument_type", "asset_type", "security_type", "quote_type")
# Korean ETF issuer brand prefixes; a display name starting with one is an ETF.
_ETF_BRANDS = (
    "KODEX", "TIGER", "KBSTAR", "ARIRANG", "HANARO", "KOSEF", "ACE ", "SOL ", "RISE ", "PLUS ", "TIMEFOLIO", "WOORI",
)
_ETF_WORD = re.compile(r"(?i)\bETF\b")
# ETN, leveraged, inverse and futures products are not plain index holdings: never core, never guessed.
_COMPLEX_PRODUCT = re.compile(r"(?i)레버리지|인버스|선물|\bETN\b|(?<![A-Z0-9])[23]X(?![A-Z0-9])|LEVERAGED|INVERSE|ULTRA")
# Sector labels that mean "no sector known": never evidence of a single stock.
_PLACEHOLDER_SECTORS = {"", "UNKNOWN", "UNDEFINED", "NONE", "NULL", "N/A", "NA", "-", "--", "미확인", "확인되지 않음", "확인 불가", "없음", "해당 없음"}


class AccountRulesError(ValueError):
    """The account rules file is missing or violates its strict schema."""


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def validate_account_rules(raw: Any) -> dict[str, Any]:
    """Return a validated copy of the rules or raise AccountRulesError (nothing is defaulted)."""

    if not isinstance(raw, Mapping):
        raise AccountRulesError("rules must be a JSON object")
    keys = set(raw)
    if keys != set(_RULE_KEYS):
        missing = sorted(set(_RULE_KEYS) - keys)
        unknown = sorted(str(key) for key in keys - set(_RULE_KEYS))
        raise AccountRulesError(f"rules keys mismatch: missing={missing} unknown={unknown}")
    checks = {
        "core_target_pct": lambda v: _is_number(v) and 0 < v <= 100,
        "satellite_target_pct": lambda v: _is_number(v) and 0 <= v < 100,
        "rebalance_drift_pct": lambda v: _is_number(v) and 0 < v <= 50,
        "status": lambda v: isinstance(v, str) and bool(v.strip()),
    }
    for key in _RULE_KEYS:
        if not checks[key](raw[key]):
            raise AccountRulesError(f"invalid account rule: {key}")
    if abs(raw["core_target_pct"] + raw["satellite_target_pct"] - 100) > 1e-9:
        raise AccountRulesError("core_target_pct + satellite_target_pct must equal 100")
    return {key: raw[key] for key in _RULE_KEYS}


def load_account_rules(path: Path | str | None = None) -> dict[str, Any]:
    target = Path(path) if path is not None else RULES_PATH
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AccountRulesError(f"account rules unreadable: {type(exc).__name__}") from exc
    return validate_account_rules(raw)


def load_account_rules_or_none(path: Path | str | None = None) -> dict[str, Any] | None:
    """Site-build helper: an unusable file yields None, shown as 설정 미확인."""

    try:
        return load_account_rules(path)
    except AccountRulesError:
        return None


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if isfinite(result) else None


def _pos(value: Any) -> float | None:
    number = _num(value)
    return number if number is not None and number > 0 else None


def _identity(value: Any) -> str:
    return str(value or "").strip().upper().removesuffix(".KS").removesuffix(".KQ")


def _timestamp(value: Any) -> datetime | None:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return result if result.tzinfo is not None else None


def _krw(value: float | None) -> int | None:
    return None if value is None else int(round(value))


def _krw_text(value: Any) -> str:
    number = _num(value)
    return UNKNOWN if number is None else f"{number:,.0f}원"


def _cell(code: str, title: str, status: str, status_ko: str, summary: str, details: list[str], metrics: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": code,
        "title_ko": title,
        "status": status,
        "status_ko": status_ko,
        "summary_ko": summary,
        "details_ko": details,
        "metrics": metrics,
    }


def market_regime(payload: Mapping[str, Any]) -> str | None:
    """Known regime state of a market payload, or None (same keys as the order card)."""

    for key in ("market_regime", "regime", "exposure_state"):
        value = payload.get(key)
        if isinstance(value, Mapping):
            value = value.get("state") or value.get("name")
        if isinstance(value, str):
            normalized = value.strip().upper().replace(" ", "_").replace("-", "_")
            if normalized in _REGIMES:
                return _REGIMES[normalized]
    return None


def is_complex_product(row: Mapping[str, Any] | None) -> bool:
    """ETN, leveraged, inverse or futures-linked product (never treated as core)."""

    if not isinstance(row, Mapping):
        return False
    texts = [str(row.get(key) or "") for key in ("display_name", "sector", *_TYPE_KEYS)]
    return any(_COMPLEX_PRODUCT.search(text) for text in texts)


def classify_instrument(row: Mapping[str, Any] | None, market: str | None = None) -> str | None:
    """CORE (ETF/index), SATELLITE (single stock) or None when the row cannot tell.

    ETF evidence: an explicit instrument type, a sector label starting with ETF,
    an ETF word in the name, or (KR rows only) a known Korean ETF brand prefix.
    Single-stock evidence: an explicit stock type, or a real sector label (not a
    placeholder such as UNKNOWN/미확인) without any ETF evidence. ETN, leveraged,
    inverse and futures products, and rows with neither kind of evidence, are
    unclassified, never guessed.
    """

    if not isinstance(row, Mapping) or is_complex_product(row):
        return None
    for key in _TYPE_KEYS:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            kind = value.strip().upper().replace(" ", "_").replace("-", "_")
            if kind in _CORE_TYPES:
                return "CORE"
            if kind in _SATELLITE_TYPES:
                return "SATELLITE"
    sector = str(row.get("sector") or "").strip()
    name = str(row.get("display_name") or "").strip()
    brand = str(market or "").upper() == "KR" and name.upper().startswith(_ETF_BRANDS)
    if sector.upper().startswith("ETF") or _ETF_WORD.search(name) or brand:
        return "CORE"
    if sector.upper() not in _PLACEHOLDER_SECTORS:
        return "SATELLITE"
    return None


# ---------------------------------------------------------------------------
# positions
# ---------------------------------------------------------------------------


def _fx_rate(trade_plan: Mapping[str, Any], now: datetime) -> float | None:
    rate = _pos(trade_plan.get("fx_krw_per_usd"))
    asof = _timestamp(trade_plan.get("fx_asof"))
    if rate is None or asof is None or asof > now or now - asof > _FX_MAX_AGE:
        return None
    return rate


def _valid_snapshot(snapshot: Any, now: datetime) -> dict[str, Any] | None:
    if not isinstance(snapshot, Mapping):
        return None
    asof = _timestamp(snapshot.get("as_of"))
    if asof is None or asof > now or not isinstance(snapshot.get("positions"), list):
        return None
    return dict(snapshot)


def _price_krw(row: Mapping[str, Any] | None, fx: float | None, now: datetime) -> tuple[float | None, str | None]:
    """KRW price of a report row (None plus a reason when it cannot be trusted)."""

    if row is None:
        return None, "보고서 행 없음"
    price = _pos(row.get("last_price"))
    priced_at = _timestamp(row.get("market_data_asof"))
    if price is None or priced_at is None or priced_at > now:
        return None, "시세·시각 미확인"
    if fx is None:
        return None, "환율 미확인"
    return price * fx, None


def _collect_positions(inputs: Mapping[str, Mapping[str, Any]], now: datetime) -> dict[str, Any]:
    """Valued, classified holdings and open buy orders across the markets, de-duplicated by identity."""

    positions: dict[str, dict[str, Any]] = {}
    pending: dict[tuple[str, str, str], dict[str, Any]] = {}
    missing_markets: list[str] = []
    for market in sorted(inputs):
        item = _mapping(inputs[market])
        snapshot = _valid_snapshot(item.get("account_snapshot"), now)
        if snapshot is None:
            missing_markets.append(market)
            continue
        rows = {_identity(r.get("ticker")): r for r in _mapping(item.get("payload")).get("rows") or [] if isinstance(r, dict)}
        fx = _fx_rate(_mapping(item.get("trade_plan")), now) if market == "US" else 1.0
        for raw in snapshot["positions"]:
            position = _mapping(raw)
            identity = _identity(position.get("canonical_ticker"))
            quantity = _num(position.get("quantity"))
            if not identity or quantity is None or quantity < 0:
                positions[f"?{len(positions)}"] = {"identity": identity or UNKNOWN, "market": market, "class": None, "value_krw": None, "reason": "보유 수량 미확인"}
                continue
            if quantity == 0:
                continue
            if identity in positions:
                if positions[identity].get("quantity") != quantity:
                    positions[identity].update({"class": None, "value_krw": None, "reason": "시장 간 보유 수량 불일치"})
                continue
            row = rows.get(identity)
            record: dict[str, Any] = {"identity": identity, "market": market, "quantity": quantity, "class": classify_instrument(row, market), "value_krw": None, "reason": None}
            price, why = _price_krw(row, fx, now)
            if row is not None and record["class"] is None:
                record["reason"] = "레버리지·인버스·ETN·선물 상품은 코어로 보지 않음" if is_complex_product(row) else "ETF·개별 종목 구분 불가"
            elif why:
                record["reason"] = why
            else:
                record["value_krw"] = quantity * price
            positions[identity] = record
        for raw in snapshot.get("pending_orders") or []:
            order = _mapping(raw)
            side = str(order.get("side") or "").lower()
            identity = _identity(order.get("canonical_ticker"))
            remaining = _num(order.get("remaining_qty"))
            if side != "buy" or not identity:
                continue
            record = {"identity": identity, "market": market, "class": None, "value_krw": None, "reason": None}
            row = rows.get(identity)
            record["class"] = classify_instrument(row, market)
            price, why = _price_krw(row, fx, now)
            if remaining is None or remaining < 0:
                record["reason"] = "미체결 수량 미확인"
            elif remaining == 0:
                continue
            elif record["class"] is None:
                record["reason"] = "분류 불가"
            elif record["class"] == "CORE":
                record["value_krw"] = 0.0
            elif why:
                record["reason"] = why
            else:
                record["value_krw"] = remaining * price
            pending.setdefault((market, identity, "buy"), record)
    return {"positions": positions, "pending": list(pending.values()), "missing_markets": missing_markets}


# ---------------------------------------------------------------------------
# cells
# ---------------------------------------------------------------------------


def _rebalance_cell(book: Mapping[str, Any], rules: Mapping[str, Any] | None, funded: Mapping[str, Any], plan: Mapping[str, Any]) -> dict[str, Any]:
    title = "리밸런싱 필요 여부"
    if rules is None:
        return _cell("REBALANCE", title, "UNKNOWN", UNKNOWN, f"{RULES_UNKNOWN_KO} · 계좌 규칙 파일을 읽을 수 없어 수치를 표시하지 않습니다.", [], {})
    positions = list(book["positions"].values())
    unknown = [p for p in positions if p["value_krw"] is None]
    if book["missing_markets"] or unknown or not positions:
        reasons = []
        if book["missing_markets"]:
            reasons.append("계좌 스냅샷 없음: " + ", ".join(book["missing_markets"]))
        if not positions and not book["missing_markets"]:
            reasons.append("보유 종목 없음")
        reasons += [f"{p['identity']} {p['reason']}" for p in unknown]
        return _cell("REBALANCE", title, "UNKNOWN", UNKNOWN, "미확인 · 코어·위성 비중을 계산할 수 없습니다.", reasons, {"unknown_count": len(unknown)})
    core = sum(p["value_krw"] for p in positions if p["class"] == "CORE")
    satellite = sum(p["value_krw"] for p in positions if p["class"] == "SATELLITE")
    total = core + satellite
    if total <= 0:
        return _cell("REBALANCE", title, "UNKNOWN", UNKNOWN, "미확인 · 평가 금액이 없습니다.", [], {})
    core_pct = core / total * 100
    drift = core_pct - rules["core_target_pct"]
    needed = abs(drift) > rules["rebalance_drift_pct"]
    details = [
        f"코어(ETF·지수) {core_pct:.1f}% · 위성(개별 종목) {100 - core_pct:.1f}% · 비율은 현금을 뺀 보유 평가액 기준 (금액은 표시하지 않음)",
        f"목표 코어 {rules['core_target_pct']:g}% · 위성 {rules['satellite_target_pct']:g}% · 허용 오차 ±{rules['rebalance_drift_pct']:g}%p ({rules['status']})",
    ]
    status_ko = "필요" if needed else "불필요"
    if needed:
        details.append("코어 비중이 목표보다 " + ("높습니다 (위성 비중 부족)" if drift > 0 else "낮습니다 (위성 비중 초과)"))
    legs = len(funded.get("sell_legs") or []) + len(funded.get("buy_legs") or []) if isinstance(funded, Mapping) else 0
    if funded.get("status") == "CONDITIONAL_FUNDED" and legs:
        details.append(f"기존 교체 검토안 {legs}건이 있습니다 (현재 주문과 별도, 매수 논지 재심사 필요)")
    elif funded.get("status") == "UNAVAILABLE":
        details.append("교체 검토안: " + (str(funded.get("reason")) if funded.get("reason") else UNKNOWN))
    shortfall = _num(_mapping(plan.get("capital_context")).get("cash_buffer_shortfall_krw"))
    cash_status = None if shortfall is None else ("SHORTFALL" if shortfall > 0 else "MET")
    details.append("현금 보유 기준(균형 전략): " + {"SHORTFALL": "부족", "MET": "충족", None: UNKNOWN}[cash_status])
    metrics = {
        "core_pct": round(core_pct, 2),
        "satellite_pct": round(100 - core_pct, 2),
        "core_target_pct": rules["core_target_pct"],
        "drift_pct_points": round(drift, 2),
        "rebalance_drift_pct": rules["rebalance_drift_pct"],
        "funded_rebalance_status": funded.get("status") if isinstance(funded, Mapping) else None,
        "reserve_status": cash_status,
    }
    return _cell("REBALANCE", title, "NEEDED" if needed else "NOT_NEEDED", status_ko,
                 f"리밸런싱 {status_ko} · 코어 {core_pct:.1f}% / 위성 {100 - core_pct:.1f}%", details, metrics)


def _pct_text(value: float) -> str:
    return f"{value:.1f}%"


def _satellite_limit_cell(book: Mapping[str, Any], capital: float | None) -> dict[str, Any]:
    title = "위성 한도 사용률"
    if capital is None or capital <= 0:
        return _cell("SATELLITE_LIMIT", title, "UNKNOWN", UNKNOWN, f"{RULES_UNKNOWN_KO} · 위성 자본 설정을 읽을 수 없어 수치를 표시하지 않습니다.", [], {})
    positions = list(book["positions"].values())
    known_used = sum(p["value_krw"] for p in positions if p["class"] == "SATELLITE" and p["value_krw"] is not None)
    unknown = [p for p in positions if p["value_krw"] is None]
    limit_text = _krw_text(capital)
    metrics: dict[str, Any] = {"satellite_capital_krw": _krw(capital)}
    if book["missing_markets"] or unknown:
        reasons = []
        if book["missing_markets"]:
            reasons.append("계좌 스냅샷 없음: " + ", ".join(book["missing_markets"]))
        reasons += [f"{p['identity']} {p['reason']}" for p in unknown]
        reasons.append(f"확인된 위성 사용분은 한도의 {_pct_text(known_used / capital * 100)} (미확인 항목 제외, 참고용)")
        metrics["known_used_pct_of_limit"] = round(known_used / capital * 100, 2)
        return _cell("SATELLITE_LIMIT", title, "UNKNOWN", UNKNOWN, "미확인 · 위성 사용 비율을 확정할 수 없어 잔여 한도를 계산하지 않습니다.", reasons, metrics)
    used_pct = known_used / capital * 100
    remaining_pct = max(0.0, 100 - used_pct)
    over_pct = max(0.0, used_pct - 100)
    orders = list(book["pending"])
    unvalued = [o for o in orders if o["value_krw"] is None]
    pending_satellite = sum(o["value_krw"] for o in orders if o["value_krw"] is not None and o["class"] == "SATELLITE")
    metrics["pending_buy_order_count"] = len(orders)
    metrics["pending_unpriced_count"] = len(unvalued)
    pending_text = ""
    if unvalued:
        pending_text = f" · 미체결 주문 미반영({len(unvalued)}건 평가 불가)"
    elif orders and pending_satellite > 0:
        pending_pct = pending_satellite / capital * 100
        after_pct = max(0.0, 100 - used_pct - pending_pct)
        metrics.update(pending_pct_of_limit=round(pending_pct, 2), remaining_after_pending_pct=round(after_pct, 2))
        pending_text = f" · 미체결 매수 반영 시 잔여 {_pct_text(after_pct)} (미체결 {_pct_text(pending_pct)})"
    if over_pct > 0:
        status, status_ko = "OVER", "한도 초과"
        summary = f"위성 한도 초과 {_pct_text(over_pct)}p · 사용 {_pct_text(used_pct)} (한도 {limit_text} 대비)" + pending_text
    elif remaining_pct == 0:
        status, status_ko = "EXHAUSTED", "한도 소진"
        summary = f"위성 한도 소진 · 사용 {_pct_text(used_pct)} (한도 {limit_text} 대비)" + pending_text
    else:
        status, status_ko = "UNDER", "여유 있음"
        summary = f"위성 잔여 {_pct_text(remaining_pct)} · 사용 {_pct_text(used_pct)} (한도 {limit_text} 대비)" + pending_text
    metrics.update(used_pct_of_limit=round(used_pct, 2), remaining_pct=round(remaining_pct, 2), over_limit=over_pct > 0, over_pct_of_limit=round(over_pct, 2))
    return _cell("SATELLITE_LIMIT", title, status, status_ko, summary,
                 ["사용률 = 보유 개별 종목 평가액(보고서 행 시세 × 보유 수량) ÷ 위성 한도. ETF·지수는 제외하며 금액은 표시하지 않음", "잔여 = 100% − 사용률 (0% 미만이면 0, 초과분은 별도 표시)", "체결 전 미체결 매수 주문은 사용률에 넣지 않고 별도로 표시합니다"], metrics)


def _regime_cell(regime: str | None, market: str) -> dict[str, Any]:
    title = "신규 위성 매수 상태"
    note = "개별 종목(위성) 신규 매수에만 적용되는 규칙이며 코어 ETF 매매 시점 판단이 아닙니다."
    if regime == "CORRECTION":
        return _cell("SATELLITE_BUY_GATE", title, "STOPPED", "중단", "시장 레짐 조정(correction) · 신규 위성 매수를 멈추는 구간입니다.", [note], {"market": market, "regime": regime})
    if regime == "UNDER_PRESSURE":
        return _cell("SATELLITE_BUY_GATE", title, "CAUTION", "주의", "시장 레짐 압박(under_pressure) · 신규 위성 매수는 보수적으로 봅니다.", [note], {"market": market, "regime": regime})
    if regime == "UPTREND":
        return _cell("SATELLITE_BUY_GATE", title, "ALLOWED", "제한 없음", "시장 레짐 상승(uptrend) · 레짐 기준으로는 신규 위성 매수 제한이 없습니다.", [note, "한도 잔여와 개별 종목 경고는 별도로 확인합니다."], {"market": market, "regime": regime})
    return _cell("SATELLITE_BUY_GATE", title, "UNKNOWN", UNKNOWN, "미확인 · 이 빌드의 시장 페이로드에 알려진 레짐 값이 없습니다.", [note], {"market": market, "regime": None})


def _tax_cell() -> dict[str, Any]:
    return _cell("TAX_ACCOUNT_LIMIT", "절세 계좌 한도 사용률", "MANUAL", DIRECT_CHECK, "직접 확인 · 이 화면에는 자료원이 없어 수치를 표시하지 않습니다.",
                 ["ISA·연금저축·IRP 한도와 세율은 개인 상황에 따라 다르므로 직접 확인합니다."], {})


def build_account_first_screens(
    inputs: Mapping[str, Mapping[str, Any]],
    *,
    rules: Mapping[str, Any] | None,
    satellite_capital_krw: Any,
    now: datetime,
) -> dict[str, dict[str, Any]]:
    """Return one first-screen block per market in ``inputs``.

    ``inputs[market]`` carries ``payload`` (private market payload with rows),
    ``account_snapshot`` (identifier-free snapshot or None), ``trade_plan`` and
    ``funded_rebalance``. Holdings are pooled across markets (de-duplicated by
    ticker) because the satellite limit is an account-level amount.
    """

    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    capital = _pos(satellite_capital_krw)
    book = _collect_positions(inputs, now)
    blocks: dict[str, dict[str, Any]] = {}
    for market in sorted(inputs):
        item = _mapping(inputs[market])
        payload, plan = _mapping(item.get("payload")), _mapping(item.get("trade_plan"))
        snapshot = _valid_snapshot(item.get("account_snapshot"), now)
        notes = []
        if snapshot is not None and now - _timestamp(snapshot["as_of"]) > _SNAPSHOT_MAX_AGE:
            notes.append("계좌 기준 시각이 24시간을 넘었습니다. 최신 잔고와 다를 수 있습니다.")
        if len(inputs) > 1:
            notes.append("위성 사용액은 " + "·".join(sorted(inputs)) + " 계좌 스냅샷의 보유 종목을 합산합니다 (같은 종목은 한 번만 계산).")
        blocks[market] = {
            "schema": SCHEMA,
            "title_ko": "이번 주 할 일",
            "market": market,
            "information_only": True,
            "order_ready": False,
            "execution_authorized": False,
            "disclaimer_ko": DISCLAIMER_KO,
            "settings_status": "확인" if rules is not None and capital is not None else RULES_UNKNOWN_KO,
            "rules": dict(rules) if rules is not None else None,
            "account_asof": snapshot.get("as_of") if snapshot else None,
            "calculated_at": now.isoformat(),
            "notes_ko": notes,
            "cells": [
                _rebalance_cell(book, rules, _mapping(item.get("funded_rebalance")), plan),
                _satellite_limit_cell(book, capital),
                _regime_cell(market_regime(payload), market),
                _tax_cell(),
            ],
        }
    return blocks
