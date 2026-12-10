from __future__ import annotations

import html
import hashlib
import json
import re
from collections.abc import Iterable
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from tradingagents.report_reader import READER_CSS, READER_JS
from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.scheduled.account_first_screen import build_account_first_screens, load_account_rules_or_none
from tradingagents.scheduled.order_card import build_order_cards, load_order_card_settings_or_none
from tradingagents.scheduled.trade_journal import build_trade_journal, load_archived_fills, load_archived_performance
from tradingagents.scheduled.trade_plan import build_trade_plan
from tradingagents.portfolio.funded_rebalance import build_funded_rebalance
from tradingagents.portfolio.capital_policy import load_policy
from tradingagents.scheduled.trade_plan_sources import load_trade_plan_sources

from tradingagents.agents.utils.instrument_resolver import (
    InstrumentResolutionError,
    resolve_instrument,
)
from tradingagents.work.packet import build_surface_packet
from tradingagents.work.runtime import WorkRuntimeError, validate_work_report


MOBILE_SCHEMA = "tradingagents.mobile-dashboard/v1"
STRATEGY_SCHEMA = "tradingagents.mobile-strategy/v1"
MARKETS = ("kr", "us")
_QUOTE_FIELDS = (
    "last_price", "session_vwap", "vwap_distance_pct", "vwap_position_ko",
    "relative_volume", "trading_value", "price_change_pct", "spread_bps",
    "day_high", "day_low", "sync_summary_ko",
)

_PUBLIC_ROW_FIELDS = (
    "ticker",
    "display_name",
    "last_price",
    "market_data_asof",
    "session_vwap",
    "vwap_distance_pct",
    "vwap_position_ko",
    "relative_volume",
    "trading_value",
    "price_change_pct",
    "spread_bps",
    "day_high",
    "day_low",
    "sync_summary_ko",
    "data_status_ko",
    "reason_codes_ko",
    "quality",
)

_PRIVATE_ROW_FIELDS = (
    "reference_strategy",
    "candidate_research_omitted",
    "thesis",
    "execution",
    "portfolio_role",
    "ticker",
    "display_name",
    "is_held",
    "sector",
    "strategy_code",
    "strategy_ko",
    "last_price",
    "market_data_asof",
    "session_vwap",
    "vwap_distance_pct",
    "vwap_position_ko",
    "relative_volume",
    "trading_value",
    "price_change_pct",
    "spread_bps",
    "day_high",
    "day_low",
    "sync_summary_ko",
    "execution_condition_ko",
    "risk_condition_ko",
    "data_status_ko",
    "decision_state_ko",
    "execution_timing_ko",
    "display_priority",
    "table_priority",
    "portfolio_priority",
    "universe_role",
    "candidate_source",
    "is_watchlist",
    "is_scanner_candidate",
    "reason_codes_ko",
    "quality",
)

_PRIVATE_ACTION_FIELDS = (
    "reference_plan",
    "canonical_ticker",
    "confidence",
    "action_now",
    "delta_krw_now",
    "target_weight_now",
    "action_if_triggered",
    "trigger_conditions",
    "delta_krw_if_triggered",
    "target_weight_if_triggered",
    "strategy_state",
    "execution_feasibility_now",
    "portfolio_relative_action",
    "relative_action_reason",
    "relative_action_reason_codes",
    "risk_action",
    "risk_action_level",
    "risk_condition",
    "invalidation_condition",
    "sell_side_category",
    "sell_intent",
    "sell_size_plan",
    "planned_sell_quantity_now",
    "planned_sell_quantity_if_triggered",
    "quantity_policy",
    "position_metrics",
    "profit_taking_plan",
    "priority",
    "rationale",
    "reason_codes",
    "gate_reasons",
)

_FORBIDDEN_PUBLIC_KEYS = {
    "is_held",
    "private_portfolio_overlay",
    "actions",
    "action_now",
    "action_if_triggered",
    "delta_krw_now",
    "delta_krw_if_triggered",
    "target_weight_now",
    "target_weight_if_triggered",
    "position_metrics",
    "account_id",
    "account_no",
    "broker_account_id",
    "quantity",
    "market_value",
    "average_price",
    "avg_price",
}

_FORBIDDEN_STRATEGY_IDENTIFIER_KEYS = {
    "account_id",
    "account_name",
    "account_no",
    "account_number",
    "access_token",
    "api_key",
    "broker_account_id",
    "broker_account_no",
    "cano",
    "acnt_prdt_cd",
    "client_id",
    "credentials",
    "customer_id",
    "custtype",
    "odno",
    "order_id",
    "order_no",
    "order_number",
    "order_reference",
    "password",
    "refresh_token",
    "secret",
    "token",
    "user_id",
    "username",
}

_INVESTOR_ROW_STATES = {
    "IMMEDIATE": ("READY", "실시간 조건 확인"),
    "CONDITIONAL": ("CONDITIONAL", "조건 확인 필요"),
    "BLOCKED_STALE": ("RECHECK", "주문 전 재확인"),
    "BLOCKED_INCOMPLETE": ("UNAVAILABLE", "데이터 재확인"),
    "MISSING": ("UNAVAILABLE", "데이터 재확인"),
}
_MOBILE_MACHINE_STATUS_REPLACEMENTS = {
    "BLOCKED_STALE": "RECHECK_REQUIRED",
    "BLOCKED_INCOMPLETE": "UNAVAILABLE",
}
_STRATEGY_SENSITIVE_TEXT_PATTERNS = (
    re.compile(
        r"(?i)(?:\baccount\s*(?:number|no\.?|id)|계좌\s*(?:번호|ID)|\bCANO|\bACNT_PRDT_CD|"
        r"\bODNO|\border[_\s-]?(?:id|no|number|reference)|\bclient[_\s-]?id|"
        r"\bcustomer[_\s-]?id|\bbroker[_\s-]?account[_\s-]?id)"
        r"(?:\s*[:=#]\s*|\s+)(?=[A-Z0-9._-]{2,}(?:\b|$))(?=[A-Z0-9._-]*\d)[A-Z0-9._-]+"
    ),
    re.compile(
        r"(?i)\b(?:(?:(?:access|refresh|bot)[_\s-]?)?token|"
        r"api[_\s-]?key|app[_\s-]?(?:key|secret)|password|authorization)"
        r"(?:\s*[:=#]\s*|\s+)[A-Z0-9._-]{3,}"
    ),
    re.compile(
        r"(?i)(?<![A-Z0-9_/:])(?:[A-Z]:[\\/]+[^\r\n<>|\"']+|\\\\[^\\/\s]+[^\r\n<>|\"']+|"
        r"/(?:Users|home|var|tmp|opt|etc|mnt)/[^\s<>\"']+)"
    ),
)


def build_mobile_site(
    *,
    site_dir: Path,
    archive_dir: Path,
    public_base_url: str = "",
    refresh_research_prices: bool = False,
    as_of: datetime | None = None,
    previous_closes: dict[str, Any] | None = None,
    pinned_work_reports: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Build the public research hub and a plaintext, action-only strategy view.

    The strategy artifact deliberately contains the investment actions requested
    for the mobile report, while raw broker/account identifiers are removed.
    """

    site_root = Path(site_dir)
    mobile_root = site_root / "mobile"
    mobile_root.mkdir(parents=True, exist_ok=True)
    plan_clock = as_of or datetime.now().astimezone()
    generated_at = plan_clock.isoformat()

    public_payload = {
        "schema": MOBILE_SCHEMA,
        "generated_at": generated_at,
        "privacy": "PUBLIC_RESEARCH_ONLY_NO_PORTFOLIO_MEMBERSHIP_OR_ACTIONS",
        "markets": {},
    }
    strategy_payload = {
        "schema": STRATEGY_SCHEMA,
        "generated_at": generated_at,
        "privacy": "PLAINTEXT_ACTION_DATA_NO_RAW_ACCOUNT_IDENTIFIERS",
        "markets": {},
    }

    first_screen_inputs: dict[str, dict[str, Any]] = {}
    for market in MARKETS:
        public_packet = _read_public_work_packet(site_root, market)
        if not public_packet:
            public_packet = build_surface_packet(market, archive_dir=archive_dir, public=True, now=plan_clock)
        private_packet = build_surface_packet(market, archive_dir=archive_dir, public=False, now=plan_clock)
        public_payload["markets"][market] = _public_market_payload(public_packet, as_of=plan_clock)
        market_payload = _private_market_payload(private_packet, as_of=plan_clock)
        integrated_report = _load_latest_work_report(
            Path(archive_dir),
            market,
            current_packet=private_packet,
            pinned_report_sha256=(
                str((pinned_work_reports or {}).get(market) or "") if pinned_work_reports is not None else None
            ),
        )
        current_integrated_report: dict[str, Any] = {}
        if integrated_report:
            lineage = integrated_report.get("lineage") if isinstance(integrated_report.get("lineage"), dict) else {}
            if lineage.get("status") in {"CURRENT_PACKET", "CURRENT_ANALYSIS_LINEAGE"}:
                market_payload["integrated_report"] = integrated_report
                current_integrated_report = integrated_report
            else:
                # A valid content-addressed report can remain useful as an
                # analysis-time reference, but it must not rank or enrich the
                # current run's action cards without a proved source lineage.
                market_payload["reference_report"] = integrated_report
        _annotate_market_roles(
            market_payload,
            archive_dir=Path(archive_dir),
            integrated_report=current_integrated_report,
        )
        plan_sources = load_trade_plan_sources(Path(archive_dir), market_payload, analysis_as_of=plan_clock)
        market_payload["trade_plan"] = build_trade_plan(
            {**market_payload, "market": market.upper()},
            account_snapshot=plan_sources.get("account_snapshot"),
            account_source_reason=plan_sources.get("reason"),
            fx_krw_per_usd=plan_sources.get("fx_krw_per_usd"),
            fx_asof=plan_sources.get("fx_asof"),
            now=plan_clock,
            capital_policy=load_policy(now=plan_clock),
        )
        market_payload["trade_plan"]["source_status"] = plan_sources.get("status")
        market_payload["trade_plan"]["fx_status"] = plan_sources.get("fx_status")
        market_payload["funded_rebalance"] = build_funded_rebalance(
            {**market_payload, "market": market.upper()},
            plan_sources.get("account_snapshot"), market_payload["trade_plan"],
            now=plan_clock,
        )
        from tradingagents.scheduled.strategy_research import attach_research_plans

        attach_research_plans(archive_dir, market_payload, now=plan_clock, refresh_prices=refresh_research_prices,
                              previous_closes=(previous_closes or {}).get(market.upper()))
        _attach_order_cards(market_payload, plan_sources, market=market, now=plan_clock)
        _attach_trade_journal(market_payload, archive_dir=Path(archive_dir), market=market, now=plan_clock)
        first_screen_inputs[market.upper()] = {
            "payload": market_payload,
            "account_snapshot": plan_sources.get("account_snapshot"),
            "trade_plan": market_payload.get("trade_plan"),
            "funded_rebalance": market_payload.get("funded_rebalance"),
        }
        strategy_payload["markets"][market] = market_payload
    _attach_account_first_screens(strategy_payload["markets"], first_screen_inputs, now=plan_clock)

    public_payload = _normalize_mobile_machine_values(public_payload)
    strategy_payload = _normalize_mobile_machine_values(
        _strip_strategy_identifiers(strategy_payload)
    )
    assert_public_payload_safe(public_payload)
    assert_strategy_payload_safe(strategy_payload)
    assert_strategy_semantics(strategy_payload)
    _write_json(mobile_root / "public.json", public_payload)
    _write_json(mobile_root / "strategy.json", strategy_payload)
    _write_text(mobile_root / "index.html", _public_html(public_payload, public_base_url=public_base_url))
    _write_text(mobile_root / "mobile.css", _MOBILE_CSS)
    _write_text(mobile_root / "strategy.html", _private_html())
    # Keep the old URL as a public, plaintext compatibility alias for existing
    # Telegram messages and saved bookmarks.
    _write_text(mobile_root / "private.html", _private_html())
    _write_text(mobile_root / "private.js", _PRIVATE_JS)
    _write_text(site_root / "strategy.html", _private_html(desktop=True))
    _write_text(
        site_root / "robots.txt",
        "User-agent: *\nAllow: /\n",
    )
    _write_text(
        site_root / "llms.txt",
        _llms_text(public_base_url=public_base_url, generated_at=generated_at),
    )
    if str(public_base_url or "").strip():
        _write_text(site_root / "sitemap.xml", _sitemap_xml(public_base_url))
    # Delete artifacts produced by the retired encryption implementation even
    # when callers build into an existing directory without clearing it first.
    (mobile_root / "private.enc.json").unlink(missing_ok=True)
    (mobile_root / "private.json").unlink(missing_ok=True)

    status = {
        "schema": MOBILE_SCHEMA,
        "generated_at": generated_at,
        "public_url": _join_url(public_base_url, "mobile/"),
        "strategy_url": _join_url(public_base_url, "mobile/strategy.html"),
        "desktop_strategy_url": _join_url(public_base_url, "strategy.html"),
        "legacy_strategy_url": _join_url(public_base_url, "mobile/private.html"),
        "strategy_payload_url": _join_url(public_base_url, "mobile/strategy.json"),
        "private_dashboard": {
            "enabled": True,
            "storage": "PLAINTEXT_ACTION_DATA",
            "raw_account_identifiers_omitted": True,
        },
    }
    _write_json(mobile_root / "status.json", status)
    return status


def _attach_order_cards(
    market_payload: dict[str, Any], plan_sources: Mapping[str, Any], *, market: str, now: datetime,
) -> None:
    """Attach display-only order cards; they are information, never an order.

    No network or broker access happens here. ATR14 needs daily bars, and this
    build path has no verified local bar source, so no ``atr_loader`` is passed
    and the card shows ATR as 미확인. Earnings dates come only from the row's
    own research evidence.
    """

    from tradingagents.execution.lane_options import default_earnings_loader

    trade_plan = market_payload.get("trade_plan") if isinstance(market_payload.get("trade_plan"), dict) else {}
    try:
        result = build_order_cards(
            {**market_payload, "market": market.upper()},
            trade_plan,
            settings=load_order_card_settings_or_none(),
            account_snapshot=plan_sources.get("account_snapshot"),
            fx_krw_per_usd=trade_plan.get("fx_krw_per_usd"),
            atr_loader=None,
            earnings_loader=default_earnings_loader,
            now=now,
        )
    except Exception as exc:  # A display failure must not take the strategy page down.
        market_payload["order_card_summary"] = {
            "settings_status": "카드 계산 실패",
            "error": type(exc).__name__,
            "order_ready": False,
            "execution_authorized": False,
        }
        return
    for row in market_payload.get("rows") or []:
        card = result["cards"].get(str(row.get("ticker") or "")) if isinstance(row, dict) else None
        if card is not None:
            row["order_card"] = card
    market_payload["order_card_summary"] = result["summary"]


def _attach_account_first_screens(
    markets: dict[str, Any], inputs: dict[str, dict[str, Any]], *, now: datetime,
) -> None:
    """Attach the private "이번 주 할 일" block (information only, never an order).

    Private payload only: the public payload never receives account data. A
    display failure must not take the strategy page down.
    """

    try:
        settings = load_order_card_settings_or_none()
        blocks = build_account_first_screens(
            inputs,
            rules=load_account_rules_or_none(),
            satellite_capital_krw=(settings or {}).get("satellite_capital_krw"),
            now=now,
        )
    except Exception as exc:
        for payload in markets.values():
            payload["account_first_screen"] = {
                "title_ko": "이번 주 할 일",
                "settings_status": "계산 실패",
                "error": type(exc).__name__,
                "information_only": True,
                "order_ready": False,
                "execution_authorized": False,
                "cells": [],
            }
        return
    for market, block in blocks.items():
        markets[market.lower()]["account_first_screen"] = block


def _attach_trade_journal(market_payload: dict[str, Any], *, archive_dir: Path, market: str, now: datetime) -> None:
    """Attach the private journal and three-returns block (information only).

    No network or broker access. Fills come from the newest eligible private
    fill archive (``portfolio-private/account_fills.json``, written by the account
    performance engine from fills it already fetched); they are read only when the
    displayed run's publish_to_site switch is exactly true, and the journal never
    emits their quantities, prices or amounts. The archived performance series of
    the exact run is reused under the same switch (strategy.json is a published
    plaintext file); otherwise the journal shows 미확인(비공개 설정).
    """

    try:
        archived = load_archived_performance(archive_dir, market_payload, now=now)
        allowed = archived.get("publish_to_site") is True
        fill_source = load_archived_fills(archive_dir, market.upper(), now=now) if allowed else None
        block = build_trade_journal(
            market=market.upper(),
            now=now,
            fills=fill_source.get("fills") if fill_source else None,
            report_rows_for=None,
            performance=archived.get("performance"),
            publish_to_site=archived.get("publish_to_site"),
        )
        if fill_source is not None:
            block["fills_archive"] = {
                "status": fill_source.get("status"),
                "as_of": fill_source.get("as_of"),
                # Fills before this day were not queried by that run and are absent from the journal.
                "coverage_start": fill_source.get("coverage_start"),
            }
        market_payload["trade_journal"] = block
    except Exception as exc:
        market_payload["trade_journal"] = {
            "title_ko": "매매 일지와 세 수익률",
            "status": "UNAVAILABLE",
            "error": type(exc).__name__,
            "information_only": True,
            "order_ready": False,
            "execution_authorized": False,
            "journal": [],
        }


def sanitize_public_decision_bundle(
    bundle: dict[str, Any],
    *,
    max_candidates: int | None = None,
    allowed_tickers: Iterable[Any] | None = None,
) -> dict[str, Any]:
    """Return a fail-closed public recovery bundle.

    With an explicit public watchlist/scanner allow-list, those research rows are
    retained regardless of ownership while all membership fields are removed.
    Without that contract, held rows fail closed. Portfolio-derived strategies
    and execution conditions are always excluded.
    """

    if not isinstance(bundle, dict) or not bundle:
        return {}
    allowed = (
        {identity for value in allowed_tickers for identity in _ticker_identity_keys(value)}
        if allowed_tickers is not None
        else None
    )
    candidate_limit = None if max_candidates is None else max(0, int(max_candidates))
    rows: list[dict[str, Any]] = []
    for source in bundle.get("strategy_table") or []:
        if candidate_limit is not None and len(rows) >= candidate_limit:
            break
        if not isinstance(source, dict):
            continue
        identities = set(_ticker_identity_keys(source.get("ticker")))
        if allowed is None:
            if source.get("is_held") is True:
                continue
        elif not identities.intersection(allowed):
            continue
        row = {key: source.get(key) for key in _PUBLIC_ROW_FIELDS if source.get(key) is not None}
        row["display_name"] = _display_name_for(row.get("ticker"), row.get("display_name"))
        row["quality"] = _public_quality(source.get("quality"))
        rows.append(row)
    quality = bundle.get("quality") if isinstance(bundle.get("quality"), dict) else {}
    result = {
        key: bundle.get(key)
        for key in (
            "artifact_type",
            "version",
            "run_id",
            "market",
            "generated_at",
            "analysis_source_run_id",
            "execution_source_run_id",
            "checkpoint",
            "checkpoint_timezone",
        )
        if bundle.get(key) is not None
    }
    result.update(
        {
            "quality": {
                key: quality.get(key)
                for key in (
                    "report_mode",
                    "decision_ready",
                    "conditional_strategy_ready",
                    "quality_label_ko",
                    "fresh_row_ratio",
                    "conditional_row_ratio",
                )
                if quality.get(key) is not None
            }
            | {"portfolio_membership_omitted": True},
            "strategy_table": rows,
            "transmission_scope": {
                "public_recovery_only": True,
                "portfolio_membership_omitted": True,
                "portfolio_actions_omitted": True,
                "transmitted_research_candidate_count": len(rows),
            },
        }
    )
    assert_public_payload_safe(result)
    return result


def assert_public_payload_safe(value: Any, *, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = str(key).strip().lower()
            if normalized in _FORBIDDEN_PUBLIC_KEYS:
                raise ValueError(f"Forbidden private key in public mobile payload at {path}.{key}")
            assert_public_payload_safe(item, path=f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            assert_public_payload_safe(item, path=f"{path}[{index}]")


def assert_strategy_payload_safe(value: Any, *, path: str = "$") -> None:
    """Reject raw identifiers if a future payload field bypasses the allow-lists."""

    if isinstance(value, dict):
        for key, item in value.items():
            normalized = str(key).strip().lower()
            if normalized in _FORBIDDEN_STRATEGY_IDENTIFIER_KEYS:
                raise ValueError(f"Forbidden account identifier in mobile strategy payload at {path}.{key}")
            assert_strategy_payload_safe(item, path=f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            assert_strategy_payload_safe(item, path=f"{path}[{index}]")
    elif isinstance(value, str) and _find_sensitive_strategy_text(value):
        raise ValueError(f"Forbidden identifier value in mobile strategy payload at {path}")


def assert_strategy_semantics(payload: dict[str, Any]) -> None:
    """Deployment invariants independent of how the dashboard renders."""
    stances = {"BUY", "HOLD", "REDUCE", "SELL", "AVOID", "RESEARCH"}
    readiness = {"READY_NOW", "WAIT_FOR_TRIGGER", "NEEDS_LIVE_RECHECK", "MARKET_CLOSED", "DATA_OUTAGE", "RESEARCH_ONLY"}
    for market in (payload.get("markets") or {}).values():
        rows = market.get("rows") or []
        identities = [str(row.get("ticker") or "") for row in rows]
        if len(identities) != len(set(identities)):
            raise ValueError("Duplicate strategy ticker")
        for row in rows:
            thesis = row.get("thesis") or {}
            execution = row.get("execution") or {}
            if thesis.get("stance") is not None and thesis["stance"] not in stances:
                raise ValueError("Strategy thesis stance is not a canonical enum")
            if execution.get("readiness") is not None and execution["readiness"] not in readiness:
                raise ValueError("Strategy readiness is not a canonical enum")
            if row.get("is_held") is True and row.get("universe_role") not in (None, "HOLDING"):
                raise ValueError("Strategy membership contradicts producer holding")
        report = market.get("integrated_report") or {}
        if (report.get("lineage") or {}).get("current_action_cards_enriched") is False:
            raise ValueError("Unverified reference cannot be integrated into current strategy")
        for strategy in (report.get("structured_report") or {}).get("strategies", []):
            if (strategy.get("thesis") or {}).get("stance") not in stances:
                raise ValueError("Work thesis stance is not a canonical enum")


def _strip_strategy_identifiers(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _strip_strategy_identifiers(item)
            for key, item in value.items()
            if str(key).strip().lower() not in _FORBIDDEN_STRATEGY_IDENTIFIER_KEYS
        }
    if isinstance(value, list):
        return [_strip_strategy_identifiers(item) for item in value]
    if isinstance(value, str):
        return _redact_account_identifiers(value)
    return value


def _redact_account_identifiers(value: str) -> str:
    """Redact labelled identifiers, credentials and local user paths."""

    text = str(value or "")
    text = _STRATEGY_SENSITIVE_TEXT_PATTERNS[0].sub("[식별정보 제외]", text)
    text = _STRATEGY_SENSITIVE_TEXT_PATTERNS[1].sub("[비밀정보 제외]", text)
    return _STRATEGY_SENSITIVE_TEXT_PATTERNS[2].sub("[로컬 경로 제외]", text)


def _find_sensitive_strategy_text(value: str) -> str | None:
    for pattern in _STRATEGY_SENSITIVE_TEXT_PATTERNS:
        if pattern.search(str(value or "")):
            return pattern.pattern
    return None


def _normalize_mobile_machine_values(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: item if key in {"thesis", "execution", "integrated_report", "reference_report"}
                else _normalize_mobile_machine_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_normalize_mobile_machine_values(item) for item in value]
    if isinstance(value, str):
        text = value
        for machine_value, investor_value in _MOBILE_MACHINE_STATUS_REPLACEMENTS.items():
            text = re.sub(
                re.escape(machine_value),
                investor_value,
                text,
                flags=re.IGNORECASE,
            )
        return text
    return value


def _read_public_work_packet(site_root: Path, market: str) -> dict[str, Any]:
    path = site_root / "work" / "v1" / market / "latest.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _apply_quote_clock(row: dict[str, Any], as_of: datetime) -> None:
    raw = row.get("market_data_asof")
    clock = aware_datetime(raw)
    quality = row["quality"]
    if clock is not None and clock <= as_of:
        return
    if (raw is None and not any(row.get(key) is not None for key in _QUOTE_FIELDS)
            and not any(quality.get(key) for key in ("execution_ready", "data_ready", "action_ready", "conditional_strategy_ready"))):
        return
    status = "missing" if raw is None else "future" if clock is not None else "invalid"
    if isinstance(raw, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        try:
            date.fromisoformat(raw)
        except ValueError:
            pass
        else:
            status = "date_only"
    row["market_data_asof"] = None
    row["market_data_clock_status"] = status
    for field in _QUOTE_FIELDS:
        row.pop(field, None)
    quality.update(data_ready=False, execution_ready=False, action_ready=False,
                   conditional_strategy_ready=False, investor_state="UNAVAILABLE",
                   investor_label="시세 시각 재확인", current_execution_promotion="BLOCKED",
                   action_status="DATA_RECHECK_REQUIRED")
    row["data_status_ko"] = "시세 시각 재확인"


def _public_market_payload(packet: dict[str, Any], *, as_of: datetime | None = None) -> dict[str, Any]:
    body = packet.get("body") if isinstance(packet.get("body"), dict) else {}
    current = body.get("current") if isinstance(body.get("current"), dict) else {}
    bundle = current.get("bundle") if isinstance(current.get("bundle"), dict) else {}
    as_of = as_of or datetime.now(timezone.utc)
    rows = []
    for source in bundle.get("strategy_table") or []:
        if not isinstance(source, dict) or source.get("is_held") is True:
            continue
        row = {key: source.get(key) for key in _PUBLIC_ROW_FIELDS if source.get(key) is not None}
        row["display_name"] = _display_name_for(row.get("ticker"), row.get("display_name"))
        row["quality"] = _public_quality(source.get("quality"))
        _apply_quote_clock(row, as_of)
        rows.append(row)
    result = {
        "market": str(body.get("market") or packet.get("surface") or "").upper(),
        "event_id": packet.get("event_id"),
        "source_health": body.get("source_health") or "MISSING",
        "report_mode": body.get("report_mode") or "RESEARCH",
        "run_id": current.get("run_id"),
        "started_at": current.get("started_at"),
        "source": _safe_mapping(body.get("source"), ("run_id", "last_run_at", "status")),
        "guardrails": _safe_mapping(
            body.get("guardrails"),
            ("valid_until", "expired_at_build", "decision_ready", "conditional_strategy_ready", "report_mode"),
        ),
        "quality": _safe_mapping(
            bundle.get("quality"),
            (
                "report_mode",
                "decision_ready",
                "conditional_strategy_ready",
                "quality_label_ko",
                "fresh_row_ratio",
                "conditional_row_ratio",
            ),
        ),
        "rows": rows,
        "coverage": {
            "research_candidate_count": len(rows),
            "portfolio_membership_omitted": True,
            "portfolio_actions_omitted": True,
        },
    }
    assert_public_payload_safe(result)
    return result


def _private_market_payload(packet: dict[str, Any], *, as_of: datetime | None = None) -> dict[str, Any]:
    body = packet.get("body") if isinstance(packet.get("body"), dict) else {}
    current = body.get("current") if isinstance(body.get("current"), dict) else {}
    bundle = current.get("bundle") if isinstance(current.get("bundle"), dict) else {}
    as_of = as_of or datetime.now(timezone.utc)
    quality = bundle.get("quality") if isinstance(bundle.get("quality"), dict) else {}
    source_metadata = body.get("source") if isinstance(body.get("source"), dict) else {}
    universe_coverage = (
        current.get("universe_coverage")
        if isinstance(current.get("universe_coverage"), dict)
        else {}
    )
    safe_universe_coverage = _safe_mapping(
        universe_coverage,
        (
            "status",
            "complete",
            "source_run_id",
            "ticker_universe_mode",
            "account_snapshot_status",
            "expected_holding_count",
            "missing_holding_count",
            "expected_watchlist_count",
            "missing_watchlist_count",
            "expected_analysis_count",
            "missing_analysis_count",
            "analysis_total_count",
            "analysis_successful_count",
            "analysis_failed_count",
        ),
    )
    safe_quality = _safe_mapping(
        quality,
        (
            "decision_ready",
            "conditional_strategy_ready",
            "quality_label_ko",
            "fresh_row_ratio",
            "conditional_row_ratio",
            "total_rows",
        ),
    )
    overlay = current.get("private_portfolio_overlay") if isinstance(current.get("private_portfolio_overlay"), dict) else {}
    actions = []
    for action_source in overlay.get("actions") or []:
        if isinstance(action_source, dict):
            actions.append(
                _normalize_private_action_semantics(
                    {
                        key: action_source.get(key)
                        for key in _PRIVATE_ACTION_FIELDS
                        if action_source.get(key) is not None
                    }
                )
            )
    action_by_ticker: dict[str, dict[str, Any]] = {}
    for item in actions:
        for identity in _ticker_identity_keys(item.get("canonical_ticker")):
            action_by_ticker.setdefault(identity, item)
    rows = []
    for row_source in bundle.get("strategy_table") or []:
        if not isinstance(row_source, dict):
            continue
        row = {
            key: row_source.get(key)
            for key in _PRIVATE_ROW_FIELDS
            if row_source.get(key) is not None
        }
        row["display_name"] = _display_name_for(row.get("ticker"), row.get("display_name"))
        row["quality"] = _public_quality(row_source.get("quality"))
        _apply_quote_clock(row, as_of)
        action = next(
            (action_by_ticker[key] for key in _ticker_identity_keys(row.get("ticker")) if key in action_by_ticker),
            None,
        )
        if action:
            row["portfolio_action"] = action
            level = action.get("risk_action_level") or (row.get("thesis") or {}).get("risk_action_level")
            if isinstance(level, dict):
                from tradingagents.execution.risk_trigger import risk_condition_text
                from tradingagents.presentation import present_account_action
                risk_action = str(action.get("risk_action") or (row.get("thesis") or {}).get("risk_action") or "")
                condition = risk_condition_text(risk_action, level, present_account_action(risk_action))
                if condition:
                    row["risk_condition_ko"] = condition
        if row.get("strategy_code") in {"SELL", "REDUCE", "AVOID"}:
            # Existing archived bundles also need action-specific display repair.
            risk = row.get("risk_condition_ko") or "매도·축소 근거와 수량 재확인 필요"
            row["execution_condition_ko"] = f"위험 대응 조건: {risk} (매수 돌파·거래량 조건과 별도 판정)"
        rows.append(row)
    return {
        "market": str(body.get("market") or packet.get("surface") or "").upper(),
        "event_id": packet.get("event_id"),
        "source_health": body.get("source_health") or "MISSING",
        "report_mode": body.get("report_mode") or "RESEARCH",
        "run_id": current.get("run_id"),
        "started_at": current.get("started_at"),
        "manifest_status": source_metadata.get("status"),
        "freshness_receipt": current.get("freshness_receipt") or {},
        "latest_attempt": current.get("latest_attempt") or {},
        "latest_completed_analysis": current.get("latest_completed_analysis") or {},
        "decision_ready": quality.get("decision_ready"),
        "source": _safe_mapping(source_metadata, ("run_id", "last_run_at", "status")),
        "guardrails": _safe_mapping(
            body.get("guardrails"),
            ("valid_until", "expired_at_build", "decision_ready", "conditional_strategy_ready"),
        ),
        "quality": safe_quality,
        "universe_coverage": safe_universe_coverage,
        "provenance": {
            "surface_run_id": current.get("run_id"),
            "manifest_run_id": source_metadata.get("run_id"),
            "universe_source_run_id": safe_universe_coverage.get("source_run_id"),
            "decision_bundle_run_id": bundle.get("run_id"),
            "analysis_source_run_id": bundle.get("analysis_source_run_id"),
            "execution_source_run_id": bundle.get("execution_source_run_id"),
        },
        "portfolio_action_count": len(actions),
        "rows": rows,
        "coverage": safe_universe_coverage,
    }


def _normalize_private_action_semantics(action: dict[str, Any]) -> dict[str, Any]:
    """Repair legacy portfolio overlays that promoted a relative trim to now."""

    normalized = dict(action)
    position = normalized.get("position_metrics") or {}
    try:
        nonprofitable = float(position["unrealized_return_pct"]) <= 0
    except (KeyError, TypeError, ValueError):
        nonprofitable = False
    if nonprofitable:
        for field in ("risk_action", "sell_intent", "portfolio_relative_action", "action_now", "action_if_triggered"):
            value = str(normalized.get(field) or "")
            if value.startswith("TAKE_PROFIT"):
                normalized[field] = value.replace("TAKE_PROFIT", "REDUCE" if field.startswith("action_") else "REDUCE_RISK", 1)
        if (normalized.get("profit_taking_plan") or {}).get("enabled"):
            normalized["profit_taking_plan"] = {"enabled": False, "reason_codes": ["NONPROFIT_RISK_REDUCTION"]}
    action_now = str(normalized.get("action_now") or "").strip().upper()
    relative = str(
        normalized.get("portfolio_relative_action") or ""
    ).strip().upper()
    sell_intent = str(normalized.get("sell_intent") or "NONE").strip().upper()
    try:
        delta_now = int(normalized.get("delta_krw_now") or 0)
    except (TypeError, ValueError):
        delta_now = 0
    relative_sell_actions = {
        "TRIM_TO_FUND",
        "REDUCE_RISK",
        "TAKE_PROFIT",
        "STOP_LOSS",
        "EXIT",
    }
    if (
        action_now in relative_sell_actions
        and action_now == relative
        and delta_now >= 0
        and sell_intent in {"", "NONE"}
    ):
        position = (
            normalized.get("position_metrics")
            if isinstance(normalized.get("position_metrics"), dict)
            else {}
        )
        is_held = bool(
            _positive_number(position.get("market_value_krw"))
            or _positive_number(normalized.get("target_weight_now"))
        )
        normalized["action_now"] = "HOLD" if is_held else "WATCH"
    return normalized


def _positive_number(value: Any) -> bool:
    try:
        return float(value or 0) > 0
    except (TypeError, ValueError):
        return False


def _load_latest_work_report(
    archive_dir: Path,
    market: str,
    *,
    current_packet: dict[str, Any] | None = None,
    pinned_report_sha256: str | None = None,
) -> dict[str, Any]:
    """Load a validated, content-addressed Work report and classify its lineage.

    ``pinned_report_sha256`` (not None) restricts the read to that one immutable
    event, the same generation the Work pages were built from; an empty value
    means no report was bound for this market at publication start.

    A report is never allowed to influence current action cards merely because a
    file named ``latest.json`` exists.  The runtime report contract, immutable
    event bytes, ticker coverage, and current packet lineage are all checked
    before the caller decides whether it is current analysis or prior reference.
    Receipt hashes stay out of the mobile payload.
    """

    reports_root = Path(archive_dir) / "work-reports"
    normalized_market = str(market or "").strip().lower()
    if pinned_report_sha256 is not None:
        pinned = str(pinned_report_sha256).strip().lower()
        candidates = [reports_root / normalized_market / "events" / f"{pinned}.json"] if pinned else []
    else:
        candidates = [
            reports_root / normalized_market / "latest.json",
            reports_root / normalized_market.upper() / "latest.json",
            reports_root / f"latest-{normalized_market}.json",
            reports_root / f"latest_{normalized_market}.json",
        ]
    if pinned_report_sha256 is None and reports_root.exists():
        try:
            discovered = sorted(
                reports_root.rglob("latest.json"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
        except OSError:
            discovered = []
        candidates.extend(discovered)

    seen: set[Path] = set()
    for path in candidates:
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        surface = str(payload.get("surface") or payload.get("market") or path.parent.name).strip().lower()
        if surface and surface not in {normalized_market, normalized_market.upper().lower()}:
            continue
        try:
            validate_work_report(payload)
        except (WorkRuntimeError, TypeError, ValueError):
            continue
        if pinned_report_sha256 and str(payload.get("report_sha256") or "").lower() != str(pinned_report_sha256).lower():
            continue
        if not _work_report_has_immutable_backing(
            payload,
            latest_path=path,
            reports_root=reports_root,
            market=normalized_market,
        ):
            continue
        sanitized = _sanitize_work_report(payload, market=normalized_market)
        if sanitized:
            lineage = _work_report_lineage(payload, current_packet)
            sanitized["lineage"] = lineage
            if lineage.get("status") != "CURRENT_PACKET":
                sanitized = _analysis_only_work_report(sanitized)
            return sanitized
    return {}


def _work_report_has_immutable_backing(
    payload: dict[str, Any],
    *,
    latest_path: Path,
    reports_root: Path,
    market: str,
) -> bool:
    report_sha = str(payload.get("report_sha256") or "").strip().lower()
    if len(report_sha) != 64 or any(character not in "0123456789abcdef" for character in report_sha):
        return False
    try:
        latest_bytes = latest_path.read_bytes()
    except OSError:
        return False
    surface = str(payload.get("surface") or market).strip().lower()
    candidates = (
        latest_path.parent / "events" / f"{report_sha}.json",
        reports_root / surface / "events" / f"{report_sha}.json",
        reports_root / market / "events" / f"{report_sha}.json",
    )
    seen: set[Path] = set()
    for event_path in candidates:
        if event_path in seen:
            continue
        seen.add(event_path)
        try:
            if event_path.is_file() and event_path.read_bytes() == latest_bytes:
                return True
        except OSError:
            continue
    return False


def _work_report_lineage(
    report: dict[str, Any],
    current_packet: dict[str, Any] | None,
) -> dict[str, Any]:
    if not isinstance(current_packet, dict) or not current_packet:
        return {
            "status": "UNVERIFIED_REFERENCE",
            "current_action_cards_enriched": False,
            "reason": "current_packet_unavailable",
        }

    body = current_packet.get("body") if isinstance(current_packet.get("body"), dict) else {}
    current = body.get("current") if isinstance(body.get("current"), dict) else {}
    bundle = current.get("bundle") if isinstance(current.get("bundle"), dict) else {}
    universe = current.get("universe_coverage") if isinstance(current.get("universe_coverage"), dict) else {}
    structured = report.get("structured_report") if isinstance(report.get("structured_report"), dict) else {}
    coverage = structured.get("coverage_receipt") if isinstance(structured.get("coverage_receipt"), dict) else {}

    current_tickers = _strategy_ticker_identities(bundle.get("strategy_table"))
    report_tickers = _strategy_ticker_identities(structured.get("strategies"))
    ticker_coverage_matches = bool(current_tickers) and current_tickers == report_tickers
    exact_packet = (
        str(report.get("event_id") or "") == str(current_packet.get("event_id") or "")
        and str(report.get("source_sha256") or "") == str(current_packet.get("source_sha256") or "")
    )
    contract_matches = (
        bool(str(report.get("workflow_contract_sha256") or ""))
        and str(report.get("workflow_contract_sha256"))
        == str(current_packet.get("workflow_contract_sha256") or "")
    )

    report_source_run_id = str(coverage.get("source_run_id") or "").strip()
    current_lineage_ids = {
        str(value).strip()
        for value in (
            current.get("run_id"),
            bundle.get("run_id"),
            bundle.get("analysis_source_run_id"),
            universe.get("source_run_id"),
        )
        if str(value or "").strip()
    }
    analysis_lineage_matches = bool(
        report_source_run_id and report_source_run_id in current_lineage_ids
    )
    current_receipt = current.get("analysis_receipt") or {}
    report_receipt = (structured.get("source_summary") or {}).get("analysis_receipt") or {}
    # Contract v12 requires immutable full-analysis identity plus every decision
    # hash; overlay depth and an unchanged row count are not proof of identity.
    if current_receipt:
        analysis_lineage_matches = bool(
            current_receipt.get("analysis_run_id")
            and current_receipt.get("decisions")
            and report_receipt == current_receipt
        )

    if exact_packet and contract_matches and ticker_coverage_matches:
        status = "CURRENT_PACKET"
        reason = "event_source_and_ticker_coverage_match"
    elif contract_matches and analysis_lineage_matches and ticker_coverage_matches:
        status = "CURRENT_ANALYSIS_LINEAGE"
        reason = "analysis_source_run_and_ticker_coverage_match"
    else:
        status = "PAST_REFERENCE"
        if not contract_matches:
            reason = "workflow_contract_mismatch"
        elif not ticker_coverage_matches:
            reason = "ticker_coverage_mismatch"
        elif not analysis_lineage_matches:
            reason = "packet_source_lineage_mismatch"
        else:
            reason = "packet_binding_mismatch"
    return {
        "status": status,
        "current_action_cards_enriched": status in {"CURRENT_PACKET", "CURRENT_ANALYSIS_LINEAGE"},
        "reason": reason,
        "workflow_contract_matches": contract_matches,
        "ticker_coverage_matches": ticker_coverage_matches,
        "report_ticker_count": len(report_tickers),
        "current_ticker_count": len(current_tickers),
        "report_source_run_id": report_source_run_id or None,
        "current_analysis_source_run_id": bundle.get("analysis_source_run_id") or current.get("run_id"),
    }


def _analysis_only_work_report(report: dict[str, Any]) -> dict[str, Any]:
    """Keep the full analysis while preventing reuse of an older execution gate."""

    result = dict(report)
    structured = (
        dict(result.get("structured_report"))
        if isinstance(result.get("structured_report"), dict)
        else {}
    )
    strategies: list[dict[str, Any]] = []
    for item in structured.get("strategies") or []:
        if not isinstance(item, dict):
            continue
        strategy = dict(item)
        strategy.pop("execution", None)
        strategies.append(strategy)
    structured["strategies"] = strategies
    result["structured_report"] = structured
    # The report narrative and top actions are valuable analysis-time context.
    # Only per-ticker execution gates are removed; the UI labels the narrative
    # as reference material and keeps the current overlay authoritative.
    result["analysis_only"] = True
    return result


def _strategy_ticker_identities(rows: Any) -> set[str]:
    if not isinstance(rows, list):
        return set()
    identities: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        keys = _ticker_identity_keys(row.get("ticker"))
        if keys:
            # ``_ticker_identity_keys`` returns both broker and canonical aliases;
            # its last entry is the suffix-free identity used for equality.
            identities.add(keys[-1])
    return identities


def _sanitize_work_report(payload: dict[str, Any], *, market: str) -> dict[str, Any]:
    structured = payload.get("structured_report") if isinstance(payload.get("structured_report"), dict) else {}
    report_markdown = _sanitize_work_report_text(str(payload.get("report_markdown") or ""))
    allowed_structured = {
        key: structured.get(key)
        for key in (
            "title",
            "generated_at",
            "as_of",
            "source_health",
            "report_mode",
            "summary",
            "top_actions",
            "strategies",
            "coverage_receipt",
            "model_receipt",
            "source_summary",
            "next_checkpoint",
        )
        if structured.get(key) is not None
    }
    strategies = []
    for item in allowed_structured.get("strategies") or []:
        if not isinstance(item, dict):
            continue
        strategy = dict(item)
        strategy["display_name"] = _display_name_for(
            strategy.get("ticker"), strategy.get("display_name")
        )
        strategies.append(strategy)
    if strategies:
        allowed_structured["strategies"] = strategies
    if not report_markdown and not allowed_structured:
        return {}
    result = {
        "schema": "tradingagents.mobile-work-report/v1",
        "source_schema": payload.get("schema"),
        "market": market.upper(),
        "event_id": payload.get("event_id"),
        "report_id": payload.get("report_id"),
        "published_at": payload.get("published_at"),
        "report_markdown": report_markdown,
        "structured_report": allowed_structured,
    }
    return _sanitize_work_report_value(_strip_strategy_identifiers(result))


def _sanitize_work_report_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _sanitize_work_report_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_work_report_value(item) for item in value]
    if isinstance(value, str):
        # Structured strings include enums, URLs and receipt fields. Translate
        # prose only at explicit presentation boundaries, never recursively.
        return _redact_account_identifiers(value)
    return value


def _sanitize_work_report_text(value: str) -> str:
    text = str(value or "")
    empty_state_line = re.compile(
        r"(?im)^\s*(?:[-*]\s*)?(?:현재\s*조건부\s*실행\s*가능|현재\s*실행\s*가능|지금\s*실행\s*가능)"
        r"\s*[:：]\s*(?:없음|none|해당\s*없음|-+)\s*[.!。]?\s*$"
    )
    text = empty_state_line.sub("", text)
    replacements = {
        "BLOCKED_STALE": "주문 전 실시간 재확인",
        "BLOCKED_INCOMPLETE": "필수 데이터 재확인",
        "NEEDS_LIVE_RECHECK": "주문 전 실시간 재확인",
        "WAIT_FOR_TRIGGER": "조건 충족 대기",
        "READY_NOW": "현재 조건 확인됨",
        "MARKET_CLOSED": "개장 후 재확인",
        "DATA_OUTAGE": "데이터 복구 후 재확인",
        "RESEARCH_ONLY": "분석 참고 전용",
        "NO_ENTRY": "신규 진입 보류",
        "IMMEDIATE": "현재 조건 확인됨",
        "COMPLETE": "전체 분석 완료",
        "DEGRADED": "일부 데이터 재확인",
        "RESEARCH": "분석 참고",
        "AVOID": "매수 보류",
        "WATCH": "관찰",
        "HOLD": "보유",
    }
    for machine_value, investor_value in replacements.items():
        text = re.sub(
            rf"(?<![A-Z0-9_]){re.escape(machine_value)}(?![A-Z0-9_])",
            investor_value,
            text,
        )
    investor_terms = {
        "live recheck": "실시간 재확인",
        "confidence": "신뢰도",
        "execution": "실행 판단",
        "sizing": "비중 조절",
        "thesis": "투자 논지",
        "packet": "분석 자료",
        "RVOL": "상대거래량(RVOL)",
        "VWAP": "거래량가중평균가격(VWAP)",
    }
    for source, target in investor_terms.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(source)}(?![A-Za-z])", target, text, flags=re.IGNORECASE)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _annotate_market_roles(
    market_payload: dict[str, Any],
    *,
    archive_dir: Path,
    integrated_report: dict[str, Any],
) -> None:
    rows = market_payload.get("rows") if isinstance(market_payload.get("rows"), list) else []
    active_universe = _load_active_universe(archive_dir, str(market_payload.get("run_id") or ""))
    holding_ids = _identity_set(active_universe.get("expected_holding_tickers"))
    watchlist_ids = _identity_set(active_universe.get("expected_watchlist_tickers"))
    scanner_ids = _identity_set(active_universe.get("scanner_candidates"))
    counts = {"HOLDING": 0, "WATCHLIST": 0, "NEW_CANDIDATE": 0}
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            continue
        identities = set(_ticker_identity_keys(row.get("ticker")))
        explicit = _normalize_universe_role(row.get("universe_role") or row.get("portfolio_role") or row.get("candidate_source"))
        if row.get("is_held") is True or identities.intersection(holding_ids):
            role = "HOLDING"
        elif row.get("is_watchlist") is True or identities.intersection(watchlist_ids):
            role = "WATCHLIST"
        elif row.get("is_scanner_candidate") is True or identities.intersection(scanner_ids):
            role = "NEW_CANDIDATE"
        elif explicit:
            role = explicit
        else:
            role = "WATCHLIST"
        row["universe_role"] = role
        row.setdefault("display_priority", index)
        counts[role] = counts.get(role, 0) + 1
    market_payload["role_counts"] = counts


def _load_active_universe(archive_dir: Path, run_id: str) -> dict[str, Any]:
    if not run_id:
        return {}
    runs_root = Path(archive_dir) / "runs"
    candidates = [runs_root / run_id / "run.json"]
    if runs_root.is_dir():
        try:
            candidates.extend(path / run_id / "run.json" for path in runs_root.iterdir() if path.is_dir())
        except OSError:
            pass
    for path in candidates:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        active = payload.get("active_universe") if isinstance(payload, dict) else None
        if isinstance(active, dict):
            return active
    return {}


def _identity_set(values: Any) -> set[str]:
    result: set[str] = set()
    for value in values or []:
        ticker = value
        if isinstance(value, dict):
            ticker = value.get("ticker") or value.get("canonical_ticker") or value.get("symbol")
        result.update(_ticker_identity_keys(ticker))
    return result


def _normalize_universe_role(value: Any) -> str:
    text = str(value or "").strip().upper()
    if not text:
        return ""
    if "HOLD" in text or "OWN" in text or "보유" in text:
        return "HOLDING"
    if "SCANNER" in text or "NEW" in text or "DISCOVERY" in text or "신규" in text:
        return "NEW_CANDIDATE"
    if "WATCH" in text or "관심" in text:
        return "WATCHLIST"
    return ""


def _public_quality(value: Any) -> dict[str, Any]:
    source = value if isinstance(value, dict) else {}
    result = _safe_mapping(
        value,
        (
            "execution_ready",
            "data_ready",
            "action_ready",
            "action_status",
            "conditional_strategy_ready",
            "current_execution_promotion",
            "generated_in_current_run",
            "freshness_class",
            "execution_eligibility",
            "data_status",
            "provider_status",
            "provider_limitations",
            "provider_blockers",
            "row_valid_until",
            "expired_at_build",
        ),
    )
    machine_mode = str(source.get("row_mode") or "MISSING").strip().upper()
    investor_state, investor_label = _INVESTOR_ROW_STATES.get(
        machine_mode,
        ("RESEARCH", "분석 시점 참고"),
    )
    if machine_mode == "IMMEDIATE" and source.get("data_ready") is True:
        if source.get("action_status") == "NO_EXECUTION_ACTION":
            investor_state, investor_label = "RESEARCH", "자료 확인 · 매매 행동 없음"
        elif source.get("action_status") == "WAITING_TRIGGER":
            investor_state, investor_label = "CONDITIONAL", "조건 충족 대기"
    result["investor_state"] = investor_state
    result["investor_label"] = investor_label
    return result


def _safe_mapping(value: Any, keys: tuple[str, ...]) -> dict[str, Any]:
    source = value if isinstance(value, dict) else {}
    return {key: source.get(key) for key in keys if source.get(key) is not None}


def _ticker_identity_keys(value: Any) -> tuple[str, ...]:
    ticker = str(value or "").strip().upper()
    if not ticker:
        return ()
    keys = [ticker]
    for suffix in (".KS", ".KQ"):
        if ticker.endswith(suffix):
            keys.append(ticker[: -len(suffix)])
            break
    return tuple(dict.fromkeys(keys))


def _display_name_for(ticker: Any, candidate: Any) -> str:
    ticker_text = str(ticker or "").strip()
    candidate_text = str(candidate or "").strip()
    ticker_identities = {value.upper() for value in _ticker_identity_keys(ticker_text)}
    candidate_identity = re.sub(r"\.(?:KS|KQ)$", "", candidate_text.upper())
    candidate_is_ticker = not candidate_text or candidate_identity in ticker_identities
    if not candidate_is_ticker:
        return candidate_text
    try:
        resolved = resolve_instrument(ticker_text)
    except InstrumentResolutionError:
        return candidate_text or ticker_text
    resolved_name = str(resolved.display_name or "").strip()
    resolved_identity = re.sub(r"\.(?:KS|KQ)$", "", resolved_name.upper())
    return resolved_name if resolved_identity not in ticker_identities else (candidate_text or ticker_text)


def _public_html(payload: dict[str, Any], *, public_base_url: str) -> str:
    market_sections = []
    for market in MARKETS:
        item = payload["markets"].get(market) or {}
        rows = item.get("rows") or []
        cards = "".join(_public_card(row) for row in rows)
        if not cards:
            cards = "<p class='empty'>공개 가능한 신규 리서치 후보가 없습니다.</p>"
        market_sections.append(
            f"""
            <section class="market-panel" data-market="{market}" id="market-{market}">
              <div class="market-head">
                <div><p class="eyebrow">{market.upper()} MARKET</p><h2>{market.upper()} 리서치 후보</h2></div>
                <span class="health health-{_css_token(item.get('source_health'))}">{_escape(_source_health_label(item.get('source_health')))}</span>
              </div>
              <div class="source-meta">
                <span>Run {_escape(item.get('run_id') or '-')}</span>
                <span>{_escape(item.get('started_at') or '-')}</span>
                <span>{len(rows)}개 공개 후보</span>
              </div>
              <div class="cards">{cards}</div>
            </section>
            """
        )
    private_url = _join_url(public_base_url, "mobile/strategy.html") or "strategy.html"
    embedded = html.escape(json.dumps(payload, ensure_ascii=False), quote=False)
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#081a2b">
  <meta name="referrer" content="no-referrer">
  <title>TradingAgents 모바일 리서치</title>
  <link rel="stylesheet" href="mobile.css">
</head>
<body>
  <header class="topbar"><a href="../index.html">TradingAgents</a><span>공개 리서치</span></header>
  <main>
    <section class="hero-mobile">
      <p class="eyebrow">MOBILE INVESTMENT HUB</p>
      <h1>장중 리서치 한눈에 보기</h1>
      <p>공개 리서치 후보의 분석 시점 근거를 보여 줍니다. 주문 전에는 현재가와 진입·무효화 조건을 다시 확인하세요.</p>
      <div class="privacy-banner">공개 안전 모드 · 개인 계좌 정보 없음</div>
      <a class="private-link" href="{_escape(private_url)}">통합 투자 전략 열기</a>
      <a class="private-link" href="../guide/">투자 활용 마스터 가이드</a>
    </section>
    <nav class="market-tabs" aria-label="시장 선택">
      <button type="button" data-target="kr" aria-pressed="true">KR</button>
      <button type="button" data-target="us" aria-pressed="false">US</button>
    </nav>
    {''.join(market_sections)}
    <p class="footer-note">자동 주문 지시가 아닙니다. 오래되거나 불완전한 데이터는 실행에 사용하지 마세요.</p>
  </main>
  <script id="mobile-data" type="application/json">{embedded}</script>
  <script>
  (() => {{
    const tabs = [...document.querySelectorAll('[data-target]')];
    const panels = [...document.querySelectorAll('[data-market]')];
    function select(market) {{
      tabs.forEach((tab) => tab.setAttribute('aria-pressed', String(tab.dataset.target === market)));
      panels.forEach((panel) => panel.hidden = panel.dataset.market !== market);
    }}
    tabs.forEach((tab) => tab.addEventListener('click', () => select(tab.dataset.target)));
    const requestedMarket = new URLSearchParams(location.search).get('market');
    select(requestedMarket === 'us' ? 'us' : 'kr');
    function refreshExpiry() {{
      const now = Date.now();
      let nextDeadline = Number.POSITIVE_INFINITY;
      document.querySelectorAll('[data-valid-until]').forEach((card) => {{
        const deadline = Date.parse(card.dataset.validUntil || '');
        if (!Number.isFinite(deadline)) return;
        if (deadline <= now) {{
          card.dataset.rowMode = 'REFERENCE';
          const badge = card.querySelector('.row-mode');
          if (badge) badge.textContent = '주문 전 재확인';
          const warning = card.querySelector('.expiry-warning');
          if (warning) warning.hidden = false;
        }} else {{
          nextDeadline = Math.min(nextDeadline, deadline);
        }}
      }});
      if (Number.isFinite(nextDeadline)) setTimeout(refreshExpiry, Math.max(50, nextDeadline - now + 50));
    }}
    refreshExpiry();
  }})();
  </script>
</body>
</html>
"""


def _public_card(row: dict[str, Any]) -> str:
    quality = row.get("quality") if isinstance(row.get("quality"), dict) else {}
    mode = str(quality.get("investor_state") or "UNAVAILABLE")
    mode_label = str(quality.get("investor_label") or "데이터 재확인")
    valid_until = str(quality.get("row_valid_until") or "")
    return f"""
    <article class="action-card" data-row-mode="{_escape(mode)}" data-valid-until="{_escape(valid_until)}">
      <div class="card-title"><div><strong>{_escape(row.get('display_name') or row.get('ticker') or '-')}</strong><span class="ticker-code">{_escape(row.get('ticker') or '-')}</span></div><span class="row-mode mode-{_css_token(mode)}">{_escape(mode_label)}</span></div>
      <p class="expiry-warning" hidden>분석 시점 이후 데이터입니다. 주문 전 현재가와 조건을 다시 확인하세요.</p>
      <div class="price-line"><strong>{_fmt_price(row.get('last_price'))}</strong><span>{_escape(row.get('market_data_asof') or '-')}</span></div>
      <dl>
        <div><dt>VWAP</dt><dd>{_escape(row.get('vwap_position_ko') or '-')}</dd></div>
        <div><dt>상대 거래량</dt><dd>{_fmt_ratio(row.get('relative_volume'))}</dd></div>
        <div><dt>섹터·지수</dt><dd>{_escape(row.get('sync_summary_ko') or '-')}</dd></div>
        <div><dt>데이터</dt><dd>{_escape(row.get('data_status_ko') or quality.get('freshness_class') or '-')}</dd></div>
      </dl>
    </article>
    """


def _private_html(*, desktop: bool = False) -> str:
    asset_prefix = "mobile/" if desktop else ""
    report_prefix = "" if desktop else "../"
    public_href = "index.html" if desktop else "../index.html"
    body_class = "private-body desktop-body" if desktop else "private-body"
    device_label = "PC 투자 전략" if desktop else "모바일 투자 전략"
    script_version = hashlib.sha256(_PRIVATE_JS.encode("utf-8")).hexdigest()[:16]
    style_version = hashlib.sha256(_MOBILE_CSS.encode("utf-8")).hexdigest()[:16]
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#081a2b">
  <meta name="referrer" content="no-referrer">
  <meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'">
  <title>TradingAgents 통합 투자 전략</title>
  <link rel="stylesheet" href="{asset_prefix}mobile.css?v={style_version}">
</head>
<body class="{body_class}" data-strategy-url="{asset_prefix}strategy.json">
  <a class="skip-link" href="#strategy-content">투자 전략으로 바로가기</a>
  <header class="topbar"><a href="{public_href}">TradingAgents 홈</a><span>{device_label}</span></header>
  <main>
    <section class="hero-mobile">
      <p class="eyebrow">KR · US · YOUTUBE · PRISM · WORK</p>
      <h1>한눈에 보는 투자 전략</h1>
      <p>종목별 매수·매도 수량, 가격 범위와 실행 조건을 비교하세요.</p>
      <p class="privacy-note">계좌번호·고객 식별정보는 공개하지 않습니다.</p>
      <nav class="report-nav" aria-label="전체 분석 리포트">
        <a href="{report_prefix}youtube/">YouTube 분석</a>
        <a href="{report_prefix}prism-telegram/">PRISM 분석</a>
        <a href="{report_prefix}work/">Work 원문</a>
      </nav>
    </section>
    <div class="refresh-bar"><div id="private-status" class="privacy-banner" role="status" aria-live="polite">통합 전략 데이터를 불러오는 중입니다.</div><button id="strategy-refresh" type="button">새로고침</button></div>
    <noscript><p class="privacy-banner">전략 검색은 JavaScript가 필요합니다. <a href="{asset_prefix}strategy.json">전략 데이터 보기</a></p></noscript>
    <nav id="private-tabs" class="market-tabs" aria-label="시장 선택" hidden></nav>
    <div id="strategy-content" tabindex="-1"><div id="private-root" aria-busy="true"></div></div>
    <details class="pipeline-explainer">
      <summary><span class="eyebrow">HOW IT IS MADE</span><strong id="pipeline-title">이 전략이 만들어지는 과정</strong></summary>
      <ol>
        <li><strong>종목 분석</strong><span>KIS·시장 데이터로 보유/관심/신규 후보의 가격·거래량·수급·위험을 분석</span></li>
        <li><strong>외부 관점</strong><span>YouTube·PRISM의 주장, 종목, 주요 이슈를 일일 단위로 구조화</span></li>
        <li><strong>ChatGPT Work 종합</strong><span>KR/US별로 모든 근거를 다시 비교해 순위·매수/보유/축소 조건과 무효화 행동을 결정</span></li>
        <li><strong>안전한 공개</strong><span>계좌 식별정보를 제거한 동일 전략을 PC·모바일·JSON으로 게시</span></li>
      </ol>
      <p class="trusted-note"><strong>우선 신뢰 채널:</strong> @kpunch(박종훈의 지식한방)와 @sosumonkey(소수몽키) 영상은 사용자 검증 최우선 근거로 취급하되, 실제 주문 직전 시세·계좌·위험 확인은 별도로 유지합니다.</p>
    </details>
  </main>
  <script src="{asset_prefix}private.js?v={script_version}" defer></script>
</body>
</html>
"""


_MOBILE_CSS = READER_CSS + r"""
:root {
  color-scheme: dark;
  --bg: #06111d;
  --panel: #0c2033;
  --panel-2: #102b43;
  --text: #f6f8fb;
  --muted: #a9bacb;
  --line: rgba(255,255,255,.12);
  --accent: #59d6c7;
  --warn: #ffc45b;
  --danger: #ff7c83;
  --ok: #75dfa0;
}
* { box-sizing: border-box; }
html { background: var(--bg); }
body { min-width: 0; margin: 0; background: radial-gradient(circle at top right, #12395a 0, var(--bg) 34rem); color: var(--text); font: 16px/1.55 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans KR", sans-serif; }
a { color: inherit; }
.topbar { position: sticky; top: 0; z-index: 20; display: flex; justify-content: space-between; gap: 12px; min-height: 52px; padding: max(10px, env(safe-area-inset-top)) 16px 10px; border-bottom: 1px solid var(--line); background: rgba(6,17,29,.94); backdrop-filter: blur(14px); font-size: .88rem; color: var(--muted); }
.topbar a { color: var(--text); font-weight: 750; text-decoration: none; }
main { width: 100%; max-width: 760px; min-width: 0; margin: 0 auto; padding: 22px 14px calc(42px + env(safe-area-inset-bottom)); }
.hero-mobile { padding: 12px 2px 20px; }
.eyebrow { margin: 0 0 7px; color: var(--accent); font-size: .72rem; font-weight: 800; letter-spacing: .12em; }
h1, h2, p { overflow-wrap: anywhere; }
h1 { margin: 0; font-size: clamp(1.8rem, 8vw, 2.55rem); line-height: 1.08; letter-spacing: -.04em; }
h2 { margin: 0; font-size: 1.25rem; }
.hero-mobile > p:not(.eyebrow) { margin: 12px 0; color: var(--muted); }
.privacy-banner { min-width: 0; max-width: 100%; margin: 14px 0; padding: 11px 13px; border: 1px solid rgba(89,214,199,.35); border-radius: 12px; background: rgba(89,214,199,.09); color: #c9fff8; overflow-wrap: anywhere; font-size: .9rem; }
.privacy-banner.error { border-color: rgba(255,124,131,.45); background: rgba(255,124,131,.10); color: #ffd8da; }
.private-link { display: inline-flex; align-items: center; min-height: 44px; padding: 10px 15px; border-radius: 12px; background: var(--accent); color: #04201f; font-weight: 800; text-decoration: none; }
.report-nav { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.report-nav a { padding: 8px 11px; border: 1px solid var(--line); border-radius: 999px; color: #d9eef4; font-size: .78rem; font-weight: 760; text-decoration: none; }
.pipeline-explainer { margin: 0 0 20px; padding: 16px; border: 1px solid var(--line); border-radius: 17px; background: rgba(12,32,51,.78); }
.pipeline-explainer > summary { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 34px; padding: 0; color: var(--text); }
.pipeline-explainer > summary .eyebrow { margin: 0; }
.pipeline-explainer > summary strong { font-size: 1rem; }
.pipeline-explainer ol { display: grid; gap: 8px; margin: 13px 0 0; padding: 0; list-style: none; counter-reset: pipeline; }
.pipeline-explainer li { display: grid; grid-template-columns: 1.1rem minmax(0,1fr); gap: 4px 9px; counter-increment: pipeline; }
.pipeline-explainer li::before { grid-row: 1 / span 2; content: counter(pipeline); display: grid; width: 1.1rem; height: 1.1rem; place-items: center; margin-top: 3px; border-radius: 50%; background: var(--accent); color: #04201f; font-size: .68rem; font-weight: 900; }
.pipeline-explainer li span, .trusted-note { color: var(--muted); font-size: .82rem; }
.trusted-note { margin: 13px 0 0; padding-top: 11px; border-top: 1px solid var(--line); }
.market-tabs { position: sticky; top: calc(53px + max(0px, env(safe-area-inset-top) - 10px)); z-index: 15; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; min-width: 0; max-width: 100%; margin: 0 -2px 18px; padding: 9px 2px; background: rgba(6,17,29,.94); backdrop-filter: blur(14px); }
.market-tabs button { min-width: 0; min-height: 44px; border: 1px solid var(--line); border-radius: 12px; background: var(--panel); color: var(--muted); overflow-wrap: anywhere; font: inherit; font-weight: 800; }
.market-tabs button[aria-pressed="true"] { border-color: var(--accent); background: rgba(89,214,199,.14); color: var(--text); }
.market-panel, #private-root { min-width: 0; max-width: 100%; }
.market-head { display: flex; flex-direction: column; align-items: stretch; gap: 8px; margin: 8px 0; }
.market-head > div:first-child { min-width: 0; }
.market-head > div:last-child { display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-start; }
.health, .row-mode, .held-badge, .role-badge { display: inline-flex; align-items: center; flex: 0 0 auto; min-height: 28px; padding: 4px 8px; border-radius: 999px; background: var(--panel-2); color: var(--muted); font-size: .7rem; font-weight: 850; letter-spacing: .03em; }
.health-ok, .mode-immediate { color: var(--ok); }
.health-degraded, .mode-conditional { color: var(--warn); }
.health-missing, .health-unavailable { color: var(--danger); }
.health-neutral { color: var(--muted); }
.health-failed, .health-stale, .mode-missing, .mode-recheck { color: var(--danger); }
.source-meta { display: flex; flex-wrap: wrap; gap: 6px 12px; margin-bottom: 12px; color: var(--muted); font-size: .78rem; }
.source-meta span, .card-title strong, .card-title div > span, .price-line strong, .price-line span { min-width: 0; overflow-wrap: anywhere; }
.cards { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
.action-card { min-width: 0; padding: 15px; border: 1px solid var(--line); border-radius: 17px; background: linear-gradient(145deg, rgba(16,43,67,.96), rgba(10,29,47,.96)); box-shadow: 0 12px 28px rgba(0,0,0,.18); }
.action-card[data-readiness="RECHECK"], .action-card[data-readiness="RESEARCH"] { border-color: rgba(255,196,91,.28); }
.action-card[hidden] { display: none; }
.card-title { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
.card-title div { min-width: 0; }
.card-title strong { display: block; font-size: 1.2rem; }
.card-title .ticker-code { display: block; margin-top: 2px; color: var(--muted); font-size: .76rem; font-weight: 720; letter-spacing: .04em; }
.price-line { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 15px 0; }
.price-line strong { font-size: 1.5rem; letter-spacing: -.025em; }
.price-line span { color: var(--muted); font-size: .74rem; text-align: right; }
.expiry-warning { margin: 10px 0 0; padding: 8px 10px; border-radius: 9px; background: rgba(255,124,131,.13); color: #ffc1c5; font-size: .82rem; font-weight: 750; }
dl { display: grid; gap: 0; margin: 0; }
dl div { display: grid; grid-template-columns: minmax(86px, .65fr) minmax(0, 1.35fr); gap: 10px; padding: 9px 0; border-top: 1px solid var(--line); }
dt { color: var(--muted); font-size: .8rem; }
dd { margin: 0; text-align: right; overflow-wrap: anywhere; font-size: .88rem; }
.private-action { margin: 12px 0; padding: 12px; border-radius: 12px; background: rgba(89,214,199,.08); }
.private-action strong { display: block; margin-bottom: 4px; color: var(--accent); }
.private-action[data-direction="buy"] { border-left: 4px solid var(--ok); }
.private-action[data-direction="hold"] { border-left: 4px solid var(--accent); }
.private-action[data-direction="reduce"], .private-action[data-direction="sell"] { border-left: 4px solid var(--danger); }
.private-action[data-direction="avoid"], .private-action[data-direction="research"] { border-left: 4px solid var(--warn); }
.strategy-direction { display: block; font-size: 1.08rem; font-weight: 850; }
.execution-status { margin: -4px 0 12px; padding: 10px 12px; border: 1px solid var(--line); border-radius: 12px; background: rgba(255,255,255,.025); }
.execution-status > div { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.execution-status strong { color: var(--muted); font-size: .76rem; }
.execution-status .execution-action { display: block; margin-top: 8px; color: var(--text); font-weight: 800; line-height: 1.45; }
.execution-status .readiness-note { margin-top: 6px; }
.account-guidance { margin: 0 0 12px; padding: 11px 12px; border: 1px solid rgba(255,196,91,.30); border-radius: 12px; background: rgba(255,196,91,.07); color: #ffe1a4; font-size: .82rem; }
.account-guidance strong { display: block; margin-bottom: 3px; color: var(--warn); }
.account-guidance p { margin: 0; color: var(--muted); line-height: 1.55; }
.readiness-note { margin: 10px 0 0; color: var(--muted); font-size: .8rem; }
.condition-grid { display: grid; gap: 9px; margin: 12px 0; }
.condition-block { padding: 11px 12px; border: 1px solid var(--line); border-radius: 12px; background: rgba(255,255,255,.025); }
.condition-block strong { display: block; margin-bottom: 4px; color: var(--muted); font-size: .76rem; }
.condition-block p { margin: 0; font-size: .9rem; }
.condition-block.risk { border-color: rgba(255,124,131,.26); }
.oc-badges { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0; }
.oc-badge { display: inline-flex; align-items: center; min-height: 26px; padding: 3px 9px; border-radius: 999px; font-size: .72rem; font-weight: 800; overflow-wrap: anywhere; }
.oc-badge.oc-warn { border: 1px solid rgba(255,124,131,.5); background: rgba(255,124,131,.14); color: #ffb3b8; }
.oc-badge.oc-info { border: 1px solid var(--line); background: rgba(255,255,255,.04); color: var(--muted); }
.order-card { margin: 12px 0; padding: 12px; border: 1px solid rgba(89,214,199,.32); border-radius: 12px; background: rgba(89,214,199,.05); }
.order-card[data-status="HOLD_BACK"], .order-card[data-status="EXCLUDED"] { border-color: rgba(255,124,131,.34); background: rgba(255,124,131,.05); }
.oc-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.oc-status { padding: 3px 9px; border-radius: 999px; background: var(--panel-2); font-size: .72rem; font-weight: 850; }
.oc-today { margin: 8px 0; font-size: .9rem; }
.oc-grid { display: grid; gap: 6px; margin: 8px 0; }
.oc-grid div { min-width: 0; }
.oc-grid dt { color: var(--muted); font-size: .72rem; }
.oc-grid dd { margin: 0; overflow-wrap: anywhere; font-size: .86rem; }
.oc-note { margin: 6px 0; color: var(--muted); font-size: .8rem; overflow-wrap: anywhere; }
.oc-checklist ul { margin: 6px 0 0; padding-left: 0; list-style: none; }
.oc-check { margin: 5px 0; padding: 6px 8px; border-radius: 8px; background: rgba(255,255,255,.035); font-size: .8rem; overflow-wrap: anywhere; }
.oc-check.oc-met strong { color: var(--accent); }
.oc-check.oc-unmet strong { color: #ffb3b8; }
.oc-summary { margin: 12px 0; padding: 12px 14px; border: 1px solid var(--line); border-radius: 12px; background: var(--panel); font-size: .82rem; overflow-wrap: anywhere; }
.oc-summary p { margin: 4px 0; }
.oc-summary ul { margin: 4px 0 0; padding-left: 18px; color: var(--muted); }
.oc-summary-alert { border-color: #c2410c; }
.oc-disclaimer { margin: 8px 0 0; color: var(--muted); font-size: .72rem; }
.first-screen, .trade-journal { margin: 12px 0; padding: 12px 14px; border: 1px solid var(--line); border-radius: 12px; background: var(--panel); font-size: .84rem; overflow-wrap: anywhere; }
.first-screen h3, .trade-journal h3 { margin: 0 0 6px; font-size: 1rem; }
.first-screen p, .trade-journal p { margin: 4px 0; }
.fs-grid { display: grid; grid-template-columns: 1fr; gap: 8px; margin-top: 8px; }
.fs-cell { padding: 10px 12px; border: 1px solid var(--line); border-radius: 10px; }
.fs-cell h4 { margin: 0 0 4px; font-size: .86rem; }
.fs-cell ul { margin: 4px 0 0; padding-left: 18px; color: var(--muted); font-size: .76rem; }
.fs-status { display: inline-block; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--line); font-size: .76rem; }
.fs-needed .fs-status, .fs-over .fs-status, .fs-stopped .fs-status, .fs-exhausted .fs-status { border-color: #c2410c; }
.fs-note { color: var(--muted); font-size: .72rem; }
.tj-scroll { overflow-x: auto; margin-top: 8px; }
.tj-scroll table { width: 100%; border-collapse: collapse; font-size: .76rem; }
.tj-scroll th, .tj-scroll td { padding: 4px 6px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
@media (min-width: 720px) { .fs-grid { grid-template-columns: 1fr 1fr; } }
.oc-today-line { display: block; color: var(--accent); }
.signal-strip { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 7px; margin: 12px 0; }
.signal { min-width: 0; padding: 8px; border-radius: 10px; background: rgba(255,255,255,.045); }
.signal span, .signal strong { display: block; overflow-wrap: anywhere; }
.signal span { color: var(--muted); font-size: .68rem; }
.signal strong { margin-top: 2px; font-size: .82rem; }
.confidence-track { height: 5px; margin-top: 6px; overflow: hidden; border-radius: 99px; background: rgba(255,255,255,.1); }
.confidence-track i { display: block; height: 100%; border-radius: inherit; background: var(--accent); }
.role-badge { margin-left: 6px; color: var(--accent); }
.strategy-filters { display: flex; flex-wrap: wrap; gap: 7px; max-width: 100%; margin: 10px 0 14px; padding-bottom: 3px; }
.strategy-filters button { flex: 1 1 calc(33.333% - 7px); min-height: 40px; padding: 8px 10px; border: 1px solid var(--line); border-radius: 999px; background: var(--panel); color: var(--muted); font: inherit; font-size: .8rem; font-weight: 800; }
.strategy-filters button[aria-pressed="true"] { border-color: var(--accent); background: rgba(89,214,199,.14); color: var(--text); }
.integrated-report { margin: 14px 0 18px; padding: 16px; border: 1px solid rgba(89,214,199,.3); border-radius: 17px; background: linear-gradient(145deg, rgba(13,46,61,.98), rgba(10,29,47,.98)); }
.integrated-report h3 { margin: 0; font-size: 1.08rem; }
.integrated-report .summary { margin: 9px 0; color: #dbeaf3; }
.report-audit-grid { display: grid; gap: 7px; margin: 9px 0; }
.report-audit-grid p { display: flex; justify-content: space-between; gap: 12px; margin: 0; padding: 8px 10px; border-radius: 10px; background: rgba(255,255,255,.055); }
.report-audit-grid strong { color: #effcff; }
.report-audit-grid span { color: #bcd1dc; text-align: right; }
.work-top-actions { display: grid; gap: 8px; margin: 12px 0; }
.work-action { padding: 10px 11px; border-left: 3px solid var(--accent); border-radius: 8px; background: rgba(89,214,199,.07); }
.work-action strong { display: block; font-size: .86rem; }
.work-action span { color: var(--muted); font-size: .8rem; }
.source-chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }
.source-chip { padding: 5px 8px; border-radius: 999px; background: rgba(255,255,255,.07); color: var(--muted); font-size: .72rem; }
.evidence-list { display: grid; gap: 7px; margin: 10px 0 0; padding: 0; list-style: none; }
.evidence-list li { padding: 9px 10px; border-left: 3px solid var(--line); border-radius: 8px; background: rgba(255,255,255,.035); color: #dce8f0; font-size: .82rem; }
.evidence-list li.bullish { border-left-color: var(--ok); }
.evidence-list li.bearish { border-left-color: var(--danger); }
.evidence-list li.mixed { border-left-color: var(--warn); }
.evidence-list small { display: block; margin-top: 3px; color: var(--muted); }
.market-overview { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 6px; margin: 12px 0 16px; }
.overview-stat { padding: 11px; border: 1px solid var(--line); border-radius: 12px; background: rgba(255,255,255,.03); }
.overview-stat strong { display: block; font-size: 1.18rem; }
.overview-stat span { color: var(--muted); font-size: .78rem; line-height: 1.4; }
.overview-stat { color: var(--text); font: inherit; text-align: left; cursor: pointer; min-height: 72px; }
.overview-stat[aria-pressed="true"] { border-color: var(--accent); background: rgba(89,214,199,.16); box-shadow: inset 0 0 0 1px var(--accent); }
.overview-stat:hover { border-color: var(--accent); }
.overview-help { display: flex; justify-content: space-between; align-items: center; gap: 8px; color: var(--muted); font-size: .8rem; }
.clear-direction, .summary-detail, .back-to-overview { min-height: 44px; padding: 7px 8px; border: 0; background: transparent; color: var(--accent); font: inherit; cursor: pointer; }
.strategy-summary { margin: 12px 0 24px; scroll-margin-top: 130px; }
.strategy-summary h3 { margin: 0 0 6px; font-size: 1.05rem; }
.summary-scroll { max-height: 520px; max-height: min(65vh, 520px); overflow: auto; border: 1px solid var(--line); border-radius: 14px; background: var(--panel); }
.strategy-summary table { width: 100%; table-layout: fixed; border-collapse: separate; border-spacing: 0; font-size: .83rem; }
.strategy-summary th { position: sticky; top: 0; z-index: 2; background: var(--panel-2); text-align: left; padding: 12px 10px; }
.strategy-summary th:nth-child(1) { width: 18%; }
.strategy-summary th:nth-child(2) { width: 16%; }
.strategy-summary th:nth-child(3) { width: 12%; }
.strategy-summary th:nth-child(4) { width: 17%; }
.strategy-summary th:nth-child(5) { width: 17%; }
.strategy-summary th:nth-child(6) { width: 20%; }
.strategy-summary td { border-top: 1px solid var(--line); padding: 8px 10px; vertical-align: top; overflow-wrap: anywhere; }
.strategy-summary td { font-variant-numeric: tabular-nums; }
.strategy-summary tbody tr:nth-child(even) { background: rgba(255,255,255,.025); }
.strategy-summary .summary-detail { display: block; text-align: left; font-weight: 800; padding: 0; }
.strategy-summary small { display: block; color: var(--muted); font-size: .72rem; margin-top: 4px; }
.summary-direction { display: block; font-weight: 800; }
.summary-direction[data-direction="buy"] { color: var(--accent); }
.summary-direction[data-direction="sell"], .summary-direction[data-direction="reduce"] { color: #ffbaae; }
.summary-direction[data-direction="avoid"], .summary-direction[data-direction="research"] { color: #ffd080; }
.summary-price { display: block; font-weight: 700; padding-top: 8px; }
.plan-value { display: block; font-weight: 750; }
.plan-part + .plan-part { margin-top: 10px; padding-top: 8px; border-top: 1px dashed var(--line); }
.plan-phase { display: block; margin-bottom: 4px; font-size: .72rem; color: var(--accent); }
.plan-price > .plan-part:only-child > .plan-phase, .plan-amount > .plan-part:only-child > .plan-phase, .plan-check > .plan-part:only-child > .plan-phase { display: none; }
.plan-status { display: block; color: var(--warn); font-size: .76rem; }
.research-plan { margin: 12px 0; padding: 12px; border: 1px solid var(--line); border-radius: 10px; overflow-wrap: anywhere; }
.research-plan h4 { margin: 0 0 8px; }
.research-plan li { margin: 7px 0; }
.research-result { color: var(--accent); }
.plan-condition { display: block; margin-top: 6px; color: var(--text); font-size: .77rem; }
.plan-details { margin-top: 4px; }
.plan-details summary { padding: 5px 0; font-size: .74rem; color: var(--accent); }
.plan-details[open] { min-width: 0; }
.plan-overview { margin: 12px 0; padding: 12px; border: 1px solid var(--line); border-radius: 12px; font-size: .8rem; }
.plan-overview p { margin: 5px 0; overflow-wrap: anywhere; }
.funded-rebalance { margin: 16px 0 24px; padding: 16px; border: 1px solid var(--line); border-radius: 14px; background: var(--panel); overflow-wrap: anywhere; }
.funded-rebalance h3 { margin-top: 0; }
.funded-rebalance p { font-size: .85rem; line-height: 1.65; }
.funded-legs { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 12px; }
.funded-leg { padding: 12px; border: 1px solid var(--line); border-radius: 10px; min-width: 0; background: var(--panel-2); }
.funded-leg h4 { margin: 0 0 8px; font-size: .9rem; }
.plan-lot-review summary { min-height: 44px; display: flex; align-items: center; cursor: pointer; color: var(--accent); }
.plan-source-note { color: var(--muted); font-size: .76rem; }
.plan-method { margin: 10px 0; padding: 0 12px; border: 1px solid var(--line); border-radius: 10px; background: rgba(255,255,255,.025); }
.plan-method summary { font-size: .8rem; }
.plan-method p { margin: 0 0 12px; color: var(--muted); font-size: .78rem; }
@media (max-width: 959px) {
  .strategy-summary table, .strategy-summary tbody { display: block; }
  .strategy-summary thead { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); }
  .strategy-summary tbody tr { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); padding: 12px; border-bottom: 1px solid var(--line); gap: 12px 14px; }
  .strategy-summary td { display: block; min-width: 0; padding: 0; border: 0; text-align: left; }
  .strategy-summary td::before { content: attr(data-label); display: block; margin-bottom: 4px; color: var(--muted); font-size: .69rem; }
  .strategy-summary td.plan-symbol::before, .strategy-summary td.plan-action::before { content: none; }
  .strategy-summary td.plan-action { text-align: right; }
  .strategy-summary td.plan-amount, .strategy-summary td.plan-check { grid-column: 1 / -1; }
  .strategy-summary td.plan-amount .plan-part { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
  .strategy-summary .summary-price { padding-top: 0; }
  .summary-scroll { max-height: min(72vh, 720px); }
}
.back-to-overview { display: block; margin: -5px 0 5px auto; font-size: .8rem; }
.action-card { scroll-margin-top: 130px; }
.source-disclosure { margin: 8px 0 12px; }
.source-disclosure > summary { min-height: 44px; padding: 10px 0; cursor: pointer; color: var(--muted); font-size: .82rem; }
.source-disclosure .source-meta { margin-top: 8px; }
.snapshot-clock { color: var(--muted); font-size: .76rem; margin: 6px 0; }
.private-body .hero-mobile { padding: 4px 2px 10px; }
.private-body .hero-mobile .eyebrow { display: none; }
.private-body .hero-mobile h1 { font-size: clamp(1.45rem, 6vw, 2.4rem); line-height: 1.2; }
.private-body .hero-mobile > p { font-size: .85rem; margin: 8px 0; }
.private-body .hero-mobile .privacy-note { font-size: .72rem; }
.private-body .report-nav a { min-height: 44px; display: inline-flex; align-items: center; }
.private-body #private-status { flex: 1 1 0; min-width: 0; padding: 0; border: 0; background: transparent; font-size: .73rem; margin: 6px 0; }
.private-body .strategy-filters { flex-wrap: nowrap; gap: 4px; }
.private-body .strategy-filters button { flex: 1 1 0; min-width: 0; padding: 8px 4px; white-space: nowrap; font-size: .75rem; }
@media (min-width: 960px) { .strategy-summary table { font-size: .95rem; } .strategy-summary td { padding: 10px 16px; } }
.markdown-report { max-height: 32rem; margin: 4px 0 0; padding: 12px; overflow: auto; border: 1px solid var(--line); border-radius: 10px; background: rgba(0,0,0,.18); color: #dce8f0; white-space: pre-wrap; overflow-wrap: anywhere; font: .78rem/1.55 ui-monospace, SFMono-Regular, Consolas, monospace; }
.card-rationale { margin: 10px 0 0; padding-top: 10px; border-top: 1px solid var(--line); color: var(--muted); font-size: .82rem; }
.held-badge { margin-left: 6px; color: var(--accent); }
.empty, .footer-note { color: var(--muted); }
.footer-note { margin: 24px 2px 0; font-size: .78rem; }
details { margin-top: 10px; }
summary { min-height: 44px; padding: 11px 0; color: var(--muted); cursor: pointer; }
@media (min-width: 660px) {
  .market-overview { grid-template-columns: repeat(5,minmax(0,1fr)); }
  main { padding-left: 20px; padding-right: 20px; }
  .market-head { flex-direction: row; align-items: flex-start; justify-content: space-between; gap: 12px; }
  .market-head > div:first-child { flex: 1 1 auto; }
  .market-head > div:last-child { flex: 0 1 auto; justify-content: flex-end; }
  .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 1000px) {
  .desktop-body main { max-width: 1480px; padding-left: 28px; padding-right: 28px; }
  .desktop-body .hero-mobile { display: grid; grid-template-columns: 1.5fr 1fr; column-gap: 28px; }
  .desktop-body .hero-mobile .eyebrow, .desktop-body .hero-mobile h1 { grid-column: 1; }
  .desktop-body .hero-mobile > p { grid-column: 1; }
  .desktop-body .hero-mobile .privacy-banner, .desktop-body .hero-mobile .report-nav { grid-column: 2; }
  .desktop-body .pipeline-explainer ol { grid-template-columns: repeat(4,minmax(0,1fr)); }
  .desktop-body .cards { grid-template-columns: repeat(3,minmax(0,1fr)); }
  .desktop-body .integrated-report { padding: 22px; }
  .desktop-body .market-overview { grid-template-columns: repeat(6,minmax(0,1fr)); }
}

[hidden] { display: none !important; }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 4px; }
.skip-link { position: fixed; top: 8px; left: 8px; z-index: 100; padding: 12px; background: var(--panel); transform: translateY(-160%); }
.skip-link:focus { transform: translateY(0); }
#strategy-content { scroll-margin-top: 72px; }
.refresh-bar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.refresh-bar .privacy-banner { flex: 1 1 260px; }
.refresh-bar button, .reset-filters { min-height: 44px; border: 1px solid var(--line); border-radius: 10px; padding: 10px 14px; color: var(--text); background: var(--panel-2); font: inherit; cursor: pointer; }
button:disabled { opacity: .55; cursor: wait; }
.strategy-toolbar { display: grid; grid-template-columns: minmax(0,3fr) minmax(0,2fr); gap: 12px; }
.strategy-toolbar label { display: grid; gap: 6px; min-width: 0; color: var(--muted); font-size: .82rem; }
.strategy-toolbar input, .strategy-toolbar select { width: 100%; min-width: 0; min-height: 44px; padding: 10px; border: 1px solid var(--line); border-radius: 10px; background: var(--panel); color: var(--text); font: inherit; font-size: 1rem; }
.strategy-filters button { min-height: 44px; cursor: pointer; }
.result-count { color: var(--muted); font-size: .82rem; }
.filter-empty { padding: 24px 16px; border: 1px dashed var(--line); border-radius: 14px; text-align: center; }
meter.confidence-track { width: 100%; border: 0; }
meter::-webkit-meter-optimum-value { background: var(--accent); }
@media (max-width: 379px) { .strategy-toolbar { gap: 8px; } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior: auto !important; } }
""".strip()


_PRIVATE_JS = READER_JS + r"""
(() => {
  'use strict';
  const status = document.getElementById('private-status');
  const root = document.getElementById('private-root');
  const tabs = document.getElementById('private-tabs');
  const pipelineExplainer = document.querySelector('.pipeline-explainer');
  if (pipelineExplainer && matchMedia('(max-width: 659px)').matches) pipelineExplainer.open = false;
  const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (ch) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const numeric = (value) => (typeof value === 'number' || (typeof value === 'string' && value.trim() !== '')) && Number.isFinite(Number(value)) ? Number(value) : NaN;
  const fmt = (value) => Number.isFinite(numeric(value)) ? Number(value).toLocaleString(undefined, {maximumFractionDigits: 2}) : '-';
  const dateTime = (value) => {
    const parsed = new Date(value || '');
    if (!Number.isFinite(parsed.getTime())) return '-';
    return new Intl.DateTimeFormat('ko-KR', {year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', timeZoneName: 'short'}).format(parsed);
  };
  const actionLabels = {
    NONE: '추가 행동 없음', NO_ACTION: '분석 결론 유지', HOLD: '보유 유지', WATCH: '관심 종목으로 관찰',
    WATCH_TRIGGER: '조건 충족 여부 관찰', WATCH_RISK: '위험 조건 관찰', WAIT: '조건 확인 전 대기', AVOID: '신규 매수 회피',
    BULLISH: '긍정적 관점', NEUTRAL: '중립적 관점', BEARISH: '보수적 관점',
    STARTER: '초기 분할매수', STARTER_NOW: '초기 분할매수 검토',
    STARTER_IF_TRIGGERED: '조건 충족 시 신규 분할매수',
    ADD: '분할 추가매수', ADD_NOW: '분할 추가매수 검토', BUY: '매수 검토', BUY_NOW: '매수 검토',
    ADD_IF_TRIGGERED: '조건 충족 시 추가 매수',
    REDUCE: '비중 축소', REDUCE_NOW: '비중 축소 검토', TRIM_NOW: '일부 축소 검토',
    TRIM_TO_FUND: '현금이 꼭 필요할 때 자금 마련 후보',
    REDUCE_RISK: '리스크 축소', REDUCE_IF_TRIGGERED: '조건 충족 시 비중 축소',
    TAKE_PROFIT: '이익 실현', TAKE_PROFIT_NOW: '이익 실현 검토', TAKE_PROFIT_IF_TRIGGERED: '조건 충족 시 이익 실현',
    STOP_LOSS: '손절 검토', STOP_LOSS_NOW: '손절 검토', STOP_LOSS_IF_TRIGGERED: '조건 충족 시 손절',
    EXIT: '청산 검토', EXIT_NOW: '청산 검토', EXIT_IF_TRIGGERED: '조건 충족 시 청산', SELL: '매도 검토',
    FULL_EXIT: '전량 정리', PARTIAL_20: '20% 분할 매도', PARTIAL_35: '35% 분할 매도',
    CUSTOM: '세부 실행 계획 확인'
  };
  const internalCode = (value) => /^[A-Z][A-Z0-9_]*$/.test(String(value || '').trim());
  const actionLabel = (value) => {
    const text = String(value || '').trim();
    if (!text) return '';
    return actionLabels[text.toUpperCase()] || (internalCode(text) ? '세부 실행 계획 확인' : text);
  };
  const actionKind = (value) => {
    const text = String(value || '').trim().toUpperCase();
    if (/SELL|EXIT|STOP_LOSS|청산|손절|매도/.test(text)) return 'sell';
    if (/REDUCE|TRIM|TAKE_PROFIT|축소|익절|이익 실현/.test(text)) return 'reduce';
    if (/AVOID|NO_ENTRY|회피|보류/.test(text)) return 'avoid';
    if (/BUY|ADD|STARTER|매수|진입/.test(text)) return 'buy';
    if (/HOLD|WAIT|WATCH|보유|관찰|대기/.test(text)) return 'hold';
    return 'research';
  };
  const isDirectional = (value) => actionKind(value) !== 'research';
  const won = (value) => {
    if (!Number.isFinite(numeric(value))) return '-';
    return new Intl.NumberFormat('ko-KR', {style: 'currency', currency: 'KRW', maximumFractionDigits: 0, signDisplay: 'always'}).format(Number(value));
  };
  const percent = (value) => Number.isFinite(numeric(value)) ? new Intl.NumberFormat('ko-KR', {style: 'percent', maximumFractionDigits: 1}).format(Number(value)) : '-';
  const sizingText = (delta, target) => combineDistinct(
    Number.isFinite(numeric(delta)) && Number(delta) !== 0 ? `조정 금액 ${won(delta)}` : '',
    Number.isFinite(numeric(target)) && Number(target) >= 0 && Number(target) <= 1 ? `목표 비중 ${percent(target)}` : '',
  );
  const query = new URLSearchParams(location.search);
  const requestedMarket = query.get('market') === 'us' ? 'us' : 'kr';
  const requestedRun = query.get('run') || '';
  let expiryTimer;

  function investorText(value) {
    let text = String(value == null ? '' : value);
    const replacements = [
      [/\blive recheck\b/gi, '실시간 재확인'],
      [/\bpacket\b/gi, '분석 자료'],
      [/패킷/g, '분석 자료'],
      [/파일럿/g, '시험 진입'],
      [/\bthesis\b/gi, '투자 논지'],
      [/\bconfidence\b/gi, '신뢰도'],
      [/\bsizing\b/gi, '비중 조절'],
      [/\bexecution\b/gi, '실행 판단'],
      [/\blive\b/gi, '실시간'],
      [/\bgate\b/gi, '확인 절차'],
      [/\bcurrent\b/gi, '최신'],
    ];
    for (const [source, target] of replacements) text = text.replace(source, target);
    text = text
      .replace(/새 최신/g, '새로운 최신')
      .replace(/분석 자료이(?=\s)/g, '분석 자료가')
      .replace(/분석 자료과/g, '분석 자료와');
    return text;
  }
  function valueText(value) {
    if (value == null || value === '') return '';
    if (Array.isArray(value)) return value.map(valueText).filter(Boolean).join(' · ');
    if (typeof value === 'object') {
      for (const field of ['text', 'label', 'summary', 'condition', 'action', 'description', 'stance']) {
        if (value[field]) return valueText(value[field]);
      }
      return '';
    }
    return investorText(value);
  }
  function combineDistinct(...values) {
    const parts = values.map(valueText).map((value) => value.trim()).filter(Boolean);
    return [...new Set(parts)].join(' · ');
  }
  function conditionItems(value) {
    if (value == null || value === '') return [];
    if (Array.isArray(value)) return value.flatMap(conditionItems);
    if (typeof value === 'object') {
      for (const field of ['condition', 'text', 'label', 'summary', 'description']) {
        if (value[field]) return conditionItems(value[field]);
      }
      return [];
    }
    const text = investorText(value).trim();
    if (!text || /^(?:none|n\/a|custom|unknown|-+)$/i.test(text)) return [];
    return text.split(/\s+(?:\/|\||·)\s+|\n+/).map((item) => item.trim()).filter(Boolean);
  }
  function distinctConditions(...values) {
    const seen = new Set();
    const result = [];
    values.flatMap(conditionItems).forEach((item) => {
      const key = item.replace(/\s+/g, ' ').trim().toLocaleLowerCase();
      if (!seen.has(key)) { seen.add(key); result.push(item); }
    });
    return result;
  }
  function fullConditions(...values) { return distinctConditions(...values).join(' · '); }
  function humanPlan(value) {
    if (value == null || value === '') return '';
    if (typeof value === 'string') {
      const text = value.trim();
      if (!text || /^CUSTOM$/i.test(text)) return '';
      return internalCode(text) ? actionLabel(text) : investorText(text);
    }
    if (Array.isArray(value)) return combineDistinct(...value.map(humanPlan));
    if (typeof value === 'object') {
      for (const field of ['text', 'summary', 'plan', 'description', 'action', 'label']) {
        if (value[field]) return humanPlan(value[field]);
      }
      if (value.enabled === false) return '';
      const stages = [1, 2, 3].map((stage) => {
        const fraction = value[`stage_${stage}_fraction`];
        return Number.isFinite(Number(fraction)) ? `${stage}차 ${percent(fraction)}` : '';
      }).filter(Boolean);
      return stages.length ? `단계 실행 비중 ${stages.join(' · ')}` : '';
    }
    return '';
  }
  function tickerKeys(value) {
    const ticker = String(value || '').trim().toUpperCase();
    const result = ticker ? [ticker] : [];
    if (ticker.endsWith('.KS') || ticker.endsWith('.KQ')) result.push(ticker.slice(0, -3));
    return result;
  }
  const strategyIndexes = new WeakMap();
  function workStrategy(item, ticker) {
    if (((item.integrated_report || {}).lineage || {}).current_action_cards_enriched === false) return {};
    if (!strategyIndexes.has(item)) {
      const index = new Map();
      for (const field of ['integrated_report']) {
        const structured = ((item[field] || {}).structured_report || {});
        for (const strategy of structured.strategies || []) {
          for (const key of tickerKeys(strategy.ticker)) if (!index.has(key)) index.set(key, strategy);
        }
      }
      strategyIndexes.set(item, index);
    }
    const index = strategyIndexes.get(item);
    return tickerKeys(ticker).map((key) => index.get(key)).find(Boolean) || {};
  }
  function normalizeRole(value, held) {
    if (held) return 'HOLDING';
    const role = String(value || '').toUpperCase();
    if (role.includes('HOLD') || role.includes('OWN') || role.includes('보유')) return 'HOLDING';
    if (role.includes('NEW') || role.includes('SCANNER') || role.includes('DISCOVERY') || role.includes('신규')) return 'NEW_CANDIDATE';
    return 'WATCHLIST';
  }
  const roleLabel = (role) => ({HOLDING: '보유', WATCHLIST: '관심', NEW_CANDIDATE: '신규 후보'}[role] || '관심');

  function immediateContractComplete(market) {
    const coverage = (market || {}).universe_coverage || {};
    const provenance = (market || {}).provenance || {};
    const source = (market || {}).source || {};
    const quality = (market || {}).quality || {};
    const guardrails = (market || {}).guardrails || {};
    const expected = numeric(coverage.expected_analysis_count);
    const total = numeric(coverage.analysis_total_count);
    const successful = numeric(coverage.analysis_successful_count);
    const zeroCounts = [
      coverage.missing_holding_count,
      coverage.missing_watchlist_count,
      coverage.missing_analysis_count,
      coverage.analysis_failed_count,
    ].every((value) => Number.isInteger(numeric(value)) && numeric(value) === 0);
    const runId = String((market || {}).run_id || '');
    const universeMode = String(coverage.ticker_universe_mode || '').toLowerCase();
    const accountReady = !['config_plus_account', 'account_only'].includes(universeMode)
      || String(coverage.account_snapshot_status || '').toLowerCase() === 'loaded';
    const boundRunIds = [
      provenance.surface_run_id,
      provenance.manifest_run_id,
      provenance.universe_source_run_id,
      provenance.decision_bundle_run_id,
    ].map((value) => String(value || ''));
    return coverage.status === 'COMPLETE'
      && coverage.complete === true
      && Number.isInteger(expected) && expected > 0
      && Number.isInteger(total) && total === expected
      && Number.isInteger(successful) && successful === expected
      && zeroCounts
      && accountReady
      && String((market || {}).manifest_status || '').toLowerCase() === 'success'
      && String(source.status || '').toLowerCase() === 'success'
      && (market || {}).decision_ready === true
      && quality.decision_ready === true
      && guardrails.decision_ready === true
      && runId !== ''
      && boundRunIds.every((value) => value === runId);
  }
  function sourceTime(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(value)) return NaN;
    const day = new Date(value.slice(0, 10) + 'T00:00:00Z');
    return Number.isFinite(day.getTime()) && day.toISOString().startsWith(value.slice(0, 10)) ? Date.parse(value) : NaN;
  }
  function marketDataDeadline(item) {
    const receipt = item.freshness_receipt || {};
    const oldest = sourceTime(receipt.market_data_oldest_at);
    const latest = sourceTime(receipt.market_data_latest_at);
    const maxAge = receipt.execution_max_age_seconds;
    if (receipt.market_data_status !== 'FRESH' || !(oldest <= latest && latest <= Date.now())
        || !Number.isFinite(maxAge) || maxAge <= 0) return NaN;
    return Math.min(sourceTime((item.guardrails || {}).valid_until), oldest + Math.min(maxAge, 600) * 1000);
  }
  function analysisVerified(item) {
    const attempt = item.latest_attempt || {};
    const complete = item.latest_completed_analysis || {};
    const started = sourceTime(attempt.started_at);
    const finished = sourceTime(complete.finished_at);
    return Boolean(attempt.run_id && attempt.run_id === complete.run_id
      && complete.run_id === (item.freshness_receipt || {}).analysis_run_id
      && String(attempt.status).toUpperCase() === 'SUCCESS'
      && String(complete.status).toUpperCase() === 'SUCCESS'
      && started <= finished && finished <= Date.now());
  }
  function marketExecutionBlocked(item) {
    return !analysisVerified(item) || item.source_health !== 'OK'
      || (item.universe_coverage || {}).complete !== true
      || (item.guardrails || {}).expired_at_build === true || !(marketDataDeadline(item) > Date.now());
  }
  function planAccountDeadline(item) {
    const plan = item.trade_plan || {};
    const receipt = item.freshness_receipt || {};
    const account = sourceTime(plan.account_asof);
    return plan.account_fresh === true && receipt.account_snapshot_health === 'VALID'
      && account === sourceTime(receipt.account_as_of) && account <= Date.now()
      ? account + 86400000 : NaN;
  }
  function planBlocked(item) {
    return marketExecutionBlocked(item) || !(planAccountDeadline(item) > Date.now());
  }
  function baseLiveReadiness(row, market) {
    const quality = row.quality || {};
    if (marketExecutionBlocked(market)) {
      return {code: 'RECHECK', label: '장중 적용 보류', note: '최신 전체 분석과 시세가 확인되면 장중 조건을 다시 평가합니다.'};
    }
    const valid = sourceTime(quality.row_valid_until);
    if (quality.expired_at_build === true || !Number.isFinite(valid) || valid <= Date.now()) {
      return {code: 'RECHECK', label: '주문 전 실시간 확인', note: '이 종목의 실시간 조건을 다시 확인하세요.'};
    }
    const declared = String(quality.investor_state || 'UNAVAILABLE').toUpperCase();
    if (declared === 'READY' && (
      !immediateContractComplete(market)
      || quality.execution_ready !== true
      || quality.generated_in_current_run !== true
    )) return {code: 'RECHECK', label: '주문 전 실시간 확인', note: '분석 커버리지와 주문 조건을 한 번 더 확인하세요.'};
    if (declared === 'READY') return {code: 'READY', label: '실시간 조건 확인됨', note: '표시된 조건과 주문 수량을 최종 확인하세요.'};
    if (declared === 'CONDITIONAL') return {code: 'CONDITIONAL', label: '조건 확인 후 실행', note: '아래 진입·축소 조건이 실제로 충족됐는지 확인하세요.'};
    if (declared === 'RECHECK') return {code: 'RECHECK', label: '주문 전 실시간 확인', note: '분석 시점 이후 가격과 주문 조건을 다시 확인하세요.'};
    return {code: 'RESEARCH', label: '분석 시점 참고', note: '실시간 데이터 확인 후 전략을 적용하세요.'};
  }
  const workReadinessPolicy = {
    READY_NOW: {code: 'READY', label: '실시간 조건 확인됨', note: 'Work 분석은 현재 실행 가능으로 분류했습니다. 표시된 조건과 주문 수량을 최종 확인하세요.'},
    WAIT_FOR_TRIGGER: {code: 'CONDITIONAL', label: '조건 확인 후 실행', note: 'Work 분석의 진입·축소 조건이 실제로 충족되기 전에는 실행하지 마세요.'},
    NEEDS_LIVE_RECHECK: {code: 'RECHECK', label: '주문 전 실시간 확인', note: '분석 결론은 유지하되 현재가·거래량·호가를 다시 확인하세요.'},
    MARKET_CLOSED: {code: 'RECHECK', label: '개장 후 다시 확인', note: '시장 폐장 중 생성된 판단입니다. 개장 후 가격과 주문 가능 상태를 다시 확인하세요.'},
    DATA_OUTAGE: {code: 'RECHECK', label: '데이터 복구 후 확인', note: '필수 데이터가 중단됐습니다. 데이터 복구와 최신 시세를 확인하기 전에는 실행하지 마세요.'},
    RESEARCH_ONLY: {code: 'RESEARCH', label: '분석 참고 전용', note: '리서치 전용 판단이며 현재 주문 행동으로 사용하지 마세요.'},
  };
  const readinessSeverity = (code) => ({READY: 0, CONDITIONAL: 1, RECHECK: 2, RESEARCH: 3}[code] ?? 3);
  function liveReadiness(row, market, strategy) {
    const base = baseLiveReadiness(row, market);
    const workExecution = strategy.execution || {};
    const declared = String(workExecution.readiness || '').trim().toUpperCase();
    if (!declared) return base;
    const configured = workReadinessPolicy[declared];
    const workGate = configured
      ? {...configured}
      : {code: 'RECHECK', label: 'Work 상태 재확인', note: `알 수 없는 Work 준비 상태(${declared})입니다. 주문 전에 원본 분석을 다시 확인하세요.`};
    const explicitRechecks = valueText(workExecution.required_rechecks);
    if (explicitRechecks && workGate.code !== 'READY') workGate.note = explicitRechecks;
    return readinessSeverity(workGate.code) >= readinessSeverity(base.code) ? workGate : base;
  }
  function sourceChips(value) {
    const entries = Array.isArray(value)
      ? value
      : value && typeof value === 'object'
        ? Object.entries(value).map(([source, detail]) => ({source, detail}))
        : [];
    return entries.map((item) => {
      const source = valueText(item.source || item.name || item.label || item.channel || '출처');
      const detail = valueText(item.detail || item.summary || item.contribution || item.weight || item.confidence || '반영');
      return `<span class="source-chip">${esc(source)} · ${esc(detail)}</span>`;
    }).join('');
  }
  function companyName(row, strategy) {
    const ticker = String(row.ticker || strategy.ticker || '').trim();
    const identities = new Set(tickerKeys(ticker));
    for (const candidate of [row.display_name, strategy.display_name]) {
      const text = String(candidate || '').trim();
      if (text && !identities.has(text.toUpperCase())) return text;
    }
    return ticker || '종목명 확인 필요';
  }
  function evidenceItems(thesis, strategy) {
    const result = [];
    const add = (value, impact = 'mixed', meta = '') => {
      const text = valueText(value).trim();
      if (!text || result.some((item) => item.text === text)) return;
      result.push({text, impact: String(impact || 'mixed').toLowerCase(), meta});
    };
    for (const item of thesis.major_news_issues || []) {
      if (typeof item === 'string') add(item);
      else if (item && typeof item === 'object') add(
        combineDistinct(item.title, item.reason, item.investor_implication),
        item.impact,
        combineDistinct(item.source, item.occurred_at ? dateTime(item.occurred_at) : ''),
      );
    }
    for (const item of thesis.bullish_drivers || thesis.strength_drivers || []) add(item, 'bullish');
    for (const item of thesis.bearish_drivers || thesis.weakness_drivers || []) add(item, 'bearish');
    for (const item of strategy.source_contributions || []) {
      if (!item || typeof item !== 'object') continue;
      add(
        combineDistinct(item.reason, item.summary, item.contribution),
        item.direction || item.impact,
        combineDistinct(item.source, item.event_key),
      );
    }
    if (!result.length) for (const item of thesis.rationale || []) add(item, 'mixed');
    return result.slice(0, 8);
  }
  function evidenceList(thesis, strategy) {
    const items = evidenceItems(thesis, strategy);
    if (!items.length) return '';
    return `<div class="card-rationale"><strong>주요 뉴스·이슈와 강약 이유</strong><ul class="evidence-list">${items.map((item) => `<li class="${['bullish','bearish'].includes(item.impact) ? item.impact : 'mixed'}">${esc(item.text)}${item.meta ? `<small>${esc(item.meta)}</small>` : ''}</li>`).join('')}</ul></div>`;
  }
  function signalStrip(row, confidence) {
    const numericConfidence = numeric(confidence);
    const confidenceWidth = Number.isFinite(numericConfidence) ? Math.max(0, Math.min(100, numericConfidence * 100)) : 0;
    const change = numeric(row.price_change_pct);
    const changeText = Number.isFinite(change) ? `${change > 0 ? '+' : ''}${change.toFixed(2)}%` : '-';
    return `<div class="signal-strip" aria-label="핵심 신호 요약">
      <div class="signal"><span>분석 신뢰도</span><strong>${Number.isFinite(numericConfidence) ? percent(numericConfidence) : '-'}</strong><meter class="confidence-track" min="0" max="100" value="${confidenceWidth}" aria-label="분석 신뢰도">${confidenceWidth}%</meter></div>
      <div class="signal"><span>당일 등락</span><strong>${esc(changeText)}</strong></div>
      <div class="signal"><span>상대 거래량</span><strong>${fmt(row.relative_volume)}배</strong></div>
    </div>`;
  }
  function rowPriority(row, strategy) {
    const action = row.portfolio_action || {};
    const code = `${action.action_now || ''} ${action.action_if_triggered || ''} ${(strategy.execution || {}).action_now || ''} ${(strategy.thesis || {}).stance || ''}`.toUpperCase();
    let score = /EXIT|STOP|SELL|REDUCE|TRIM|TAKE_PROFIT/.test(code) ? 100 : /BUY|ADD|STARTER/.test(code) ? 80 : row.is_held ? 50 : 20;
    const rank = Number(strategy.rank ?? row.portfolio_priority ?? row.table_priority ?? row.display_priority);
    if (Number.isFinite(rank)) score += Math.max(0, 20 - rank);
    return score;
  }
  function analysisDirection(row, strategy) {
    const plan = row.research_plan;
    if (plan && plan.status === 'DATED_PLAN') {
      const thesis = plan.thesis || {};
      const entry = [thesis.conditional_entry_action, thesis.entry_action].some((value) => ['STARTER', 'ADD'].includes(value));
      return {text: plan.headline, kind: entry ? 'buy' : actionKind(thesis.stance)};
    }
    const thesis = strategy.thesis || row.thesis || {};
    const workExecution = strategy.execution || {};
    const action = row.portfolio_action || {};
    const workCandidates = [
      thesis.stance,
      workExecution.action_now,
    ];
    const workSelected = workCandidates.find(isDirectional);
    if (workSelected) {
      if (actionKind(workSelected) === 'buy' && (thesis.stance_basis || (row.thesis || {}).stance_basis) === 'CONDITIONAL_ENTRY') {
        return {text: row.is_held ? '조건 확인 후 추가매수 검토' : '조건 확인 후 분할매수 검토', kind: 'buy'};
      }
      return {text: actionLabel(workSelected), kind: actionKind(workSelected)};
    }
    const rowCandidates = [
      row.strategy_code,
      row.strategy_ko,
    ];
    const rowSelected = rowCandidates.find(isDirectional);
    const weakRowConclusion = /^(DATA_CHECK|RESEARCH|RESEARCH_ONLY|ANALYSIS_ONLY|CUSTOM)$/.test(String(row.strategy_code || '').trim().toUpperCase())
      || /분석 참고|데이터 확인|추가 분석/.test(String(row.strategy_ko || ''));
    const fallbackCandidates = [
      action.action_now,
      action.portfolio_relative_action,
    ];
    const conditional = [
      workExecution.action_if_triggered,
      action.action_if_triggered,
    ].find((value) => {
      const kind = actionKind(value);
      return isDirectional(value) && ['buy', 'reduce', 'sell', 'avoid'].includes(kind);
    });
    if ((!rowSelected || weakRowConclusion) && conditional) {
      const conditionalKind = actionKind(conditional);
      const conditionalText = {
        buy: row.is_held === true ? '조건 확인 후 추가매수 검토' : '조건 확인 후 분할매수 검토',
        reduce: '조건 확인 후 일부 축소 검토',
        sell: '조건 확인 후 매도·청산 검토',
        avoid: '신규 매수 보류',
      }[conditionalKind];
      return {text: conditionalText, kind: conditionalKind};
    }
    const selected = rowSelected || fallbackCandidates.find(isDirectional);
    const selectedKind = actionKind(selected);
    return {
      text: selected ? actionLabel(selected) : '추가 분석 후 방향 결정',
      kind: selectedKind,
    };
  }
  function currentExecutionAction(row, action) {
    const delta = Number(action.delta_krw_now);
    const code = String(action.action_now || '').trim().toUpperCase();
    if (Number.isFinite(delta) && delta < 0) {
      return combineDistinct(actionLabel(code || 'REDUCE'), won(delta));
    }
    if (Number.isFinite(delta) && delta > 0) {
      return combineDistinct(actionLabel(code || 'BUY'), won(delta));
    }
    if (row.is_held === true) return '현재 주문 없음 · 기존 보유 유지';
    return '현재 주문 없음';
  }
  function accountGuidance(row, action) {
    const relative = String(action.portfolio_relative_action || '').trim().toUpperCase();
    const reasonCodes = new Set((action.relative_action_reason_codes || []).map((value) => String(value || '').trim().toUpperCase()));
    if (relative === 'TRIM_TO_FUND') {
      if (reasonCodes.has('CONCENTRATION')) {
        return '계좌 내 비중이 높아 추가 매수는 제한합니다. 현재 매도 지시가 아니며, 현금이 꼭 필요한 경우에만 자금 마련 후보로 검토합니다.';
      }
      if (reasonCodes.has('OPPORTUNITY_COST')) {
        return '현재 매도 지시가 아닙니다. 더 우선순위가 높은 조건부 후보가 실제 발동하고 현금이 부족할 때만 축소 후보로 재검토합니다.';
      }
      if (reasonCodes.has('NO_COVERAGE')) {
        return '현재 매도 지시가 아닙니다. 최신 종목 분석이 확보되지 않은 상태이므로 추가 매수는 멈추고, 현금이 필요할 때만 보수적으로 축소를 재검토합니다.';
      }
      return '현재 매도 지시가 아닙니다. 다른 종목의 발동 조건과 계좌 현금을 함께 확인한 뒤에만 자금 마련 후보로 재검토합니다.';
    }
    if (['REDUCE_RISK', 'TAKE_PROFIT', 'STOP_LOSS', 'EXIT'].includes(relative)) {
      const delta = Number(action.delta_krw_now);
      if (!Number.isFinite(delta) || delta >= 0) {
        return combineDistinct(
          '현재 매도 지시가 아닙니다.',
          `${actionLabel(relative)} 조건이 실시간으로 확인될 때만 축소·매도를 재검토합니다.`,
          action.relative_action_reason,
        );
      }
      return combineDistinct(actionLabel(relative), action.relative_action_reason);
    }
    return '';
  }
  function strategyActivationAction(thesis, workExecution, action, hasWork) {
    const workTriggered = workExecution.action_if_triggered
      ? actionLabel(workExecution.action_if_triggered)
      : '';
    const sizing = humanPlan(thesis.position_sizing);
    if (hasWork && workTriggered) return combineDistinct(workTriggered, sizing);
    if (hasWork && sizing) {
      const stanceKind = actionKind(thesis.stance);
      const label = {
        buy: '조건 충족 시 신규·추가 매수 검토',
        hold: '관찰 조건 충족 시 투자 논지 재평가',
        reduce: '조건 충족 시 비중 축소',
        sell: '조건 충족 시 매도·청산',
        avoid: '신규 매수 보류 유지',
        research: /신규|시험|매수|진입|비중/.test(sizing)
          ? '조건 충족 시 신규·추가 매수 재검토'
          : '조건 확인 후 전략 방향 재분석',
      }[stanceKind];
      return combineDistinct(label, sizing);
    }
    return combineDistinct(
      action.action_if_triggered ? actionLabel(action.action_if_triggered) : '',
      sizingText(action.delta_krw_if_triggered, action.target_weight_if_triggered),
      humanPlan(action.sell_size_plan),
    ) || '조건 확인 후 전략 방향 재분석';
  }
  const researchStatus = {MET: '가격 조건 충족', NOT_MET: '가격 조건 미충족', BOUNDARY: '가격 경계값', EVIDENCE_NEEDED: '증빙 필요'};
  const researchStage = {intraday: '장중', close: '정규장 종가', next_day: '다음 거래일', two_bar: '연속 두 봉'};
  const zeroPlanReasons = {NO_TRADE_INTENT:'관망·추가 매매 없음', ZERO_ALLOCATION:'추가 배정 없음', CASH_BUFFER_SHORTFALL:'현금 보유 기준 부족', NO_BUYING_POWER:'주문가능금액 없음', ALLOCATION_BELOW_ONE_SHARE:'목표 수량 1주 미만', NO_SELLABLE_WHOLE_SHARE:'매도가능 정수 수량 없음', REMAINING_CASH_BELOW_ONE_SHARE:'잔여 예산 부족'};
  function researchPrice(value, currency) {
    return currency === 'USD' && Number.isFinite(numeric(value))
      ? '$' + Number(value).toLocaleString('ko-KR', {minimumFractionDigits: 2, maximumFractionDigits: 4})
      : planMoney(value, currency);
  }
  function researchLevel(level) {
    const format = (value) => level.currency === 'USD' ? researchPrice(value, level.currency) : fmt(value);
    const range = level.low != null && level.high != null ? `${format(level.low)}~${format(level.high)}` : format(level.price);
    return `${level.label || '원분석 가격선'} ${range}${level.currency && level.currency !== 'USD' ? ' ' + level.currency : ''}`;
  }
  function kisUsDaily(quote) {
    return quote?.kind === 'KIS_DAILY_CLOSE' || (quote?.kind === 'REGULAR_CLOSE' && quote.source === 'KIS' && quote.currency === 'USD');
  }
  function kisKrDaily(quote) {
    return quote?.kind === 'KIS_KR_DAILY_CLOSE'
      || (quote?.kind === 'REGULAR_CLOSE' && quote.source === 'KIS' && quote.currency === 'KRW');
  }
  function confirmedKrClose(quote) {
    return quote.kind === 'REGULAR_CLOSE' && quote.verification === 'MATCHED' && quote.official_close?.source === 'KRX_OPEN_API';
  }
  function researchQuote(quote) {
    if (!quote) return '';
    const received = (item) => `수신 ${dateTime(item.observed_at)}${item.provider_response_at ? ' · HTTP 응답 ' + dateTime(item.provider_response_at) : ''}`;
    if (kisKrDaily(quote)) {
      const price = (value) => researchPrice(value, quote.currency);
      const official = quote.official_close;
      const status = confirmedKrClose(quote) ? 'KRX 정규장 확정 종가'
        : quote.verification === 'CONFLICT' ? '종가 후보 불일치' : 'KRX 공식 종가 미확인';
      const requested = quote.requested_market === 'J' ? 'KRX 요청 J' : '저장 관측';
      const primary = `KIS 비수정 일봉 ${price(quote.price)} (${requested} · ${received(quote)})`;
      const independent = official ? ` · KRX ${official.board} 공표 종가 ${price(official.price)} (${received(official)})` : '';
      const previous = (quote.previous_observations || []).map((item) =>
        `${item.source === 'KRX_OPEN_API' ? '이전 KRX 공표' : '이전 KIS 관측'} ${price(item.price)} (${received(item)})`);
      const [low, high] = quote.price_range || [];
      const range = low < high ? ` · 가격 후보 범위 ${price(low)}~${price(high)}` : '';
      return `${quote.session} · ${status} · 정규장 달력 마감 ${dateTime(quote.event_at)} · ${primary}${independent}${previous.length ? ' · ' + previous.join(' · ') : ''}${range}`;
    }
    if (kisUsDaily(quote)) {
      const reread = quote.recheck;
      const received = (item) => `조회 ${dateTime(item.observed_at)}${item.provider_response_at ? ' · HTTP 응답 ' + dateTime(item.provider_response_at) : ''}`;
      const initial = `${quote.session} KIS ${quote.exchange || ''} 비수정 일봉 ${researchPrice(quote.price, quote.currency)} (${received(quote)})`;
      const comparison = reread ? ` · 재조회 ${researchPrice(reread.price, quote.currency)} (${received(reread)})${reread.price !== quote.price ? ' · 값 차이' : ' · 값 일치'}` : ' · 재조회 근거 없음';
      const earlier = (quote.previous_range || []).map((item) => `${researchPrice(item.price, quote.currency)} (${received(item)})`).join(', ');
      return `${initial}${comparison}${earlier ? ' · 이전 생성본 ' + earlier : ''} · 거래소 공식 종가 확인 필요`;
    }
    const label = {REGULAR_CLOSE: '정규장 확정 종가', REGULAR_QUOTE: '정규장 관측', DELAYED_REGULAR_QUOTE: '정규장 지연 관측', HISTORICAL_REGULAR_QUOTE: '이전 정규장 관측'}[quote.kind];
    const delay = quote.kind === 'DELAYED_REGULAR_QUOTE' ? ` · ${Math.floor(quote.age_seconds / 60)}분 지연` : '';
    return `${label || '관측 가격'} ${planMoney(quote.price, quote.currency)} · ${dateTime(quote.event_at)} · ${quote.source} ${quote.exchange || ''} · ${quote.currency} 비수정${delay}`;
  }
  function researchDetails(plan) {
    if (!plan) return '';
    const missing = (plan.missing || []).map((line) => `<li>${esc(line)}</li>`).join('');
    if (plan.status !== 'DATED_PLAN') return `<section class="research-plan"><h4>${esc(plan.headline)}</h4><ul>${missing}</ul></section>`;
    const thesis = plan.thesis;
    const lineage = plan.lineage || {};
    const origin = {FULL: '정규 신규 분석', REUSED_FULL: '정규 분석 재사용', DATED_ARCHIVE_REFERENCE: '날짜가 있는 아카이브 판단'}[lineage.status];
    const line = (label, value) => value ? `<p><strong>${esc(label)}</strong><br>${esc(value)}</p>` : '';
    const rules = (plan.ordered_rules || []).map((rule) => `<li><strong>${esc(rule.label)}</strong><br>${esc(rule.text)}</li>`).join('');
    const checks = (plan.price_checks || []).map((check) => {
      const level = check.level || {};
      const observation = check.observation;
      const researchOnly = kisUsDaily(observation) || (kisKrDaily(observation) && !confirmedKrClose(observation));
      return `<li><strong>${esc(researchLevel(level))}</strong>`
        + ` · ${esc(researchStage[level.confirmation] || '확인 방식 확인')}${check.group ? ' · 그룹 ' + esc(check.group) : ''}<br>`
        + `<span class="research-result">${researchOnly && check.status !== 'EVIDENCE_NEEDED' ? (kisUsDaily(observation) ? 'KIS 관측 기준 · ' : '종가 후보 기준 · ') : ''}${esc(researchStatus[check.status])}</span> ${esc(researchQuote(observation))}`
        + (check.intraday_reference ? `<br>${esc(researchQuote(check.intraday_reference.observation))} · 장중 가격만 대조 · ${esc(researchStatus[check.intraday_reference.status])}` : '')
        + (check.needed ? `<br>${esc(check.needed_session ? check.needed_session + ' · ' : '')}${esc(check.needed)}` : '')
        + (check.preceding_observation ? `<br>선행 가격 대조 · ${esc(researchQuote(check.preceding_observation))}` : '')
        + (check.preceding_price_session ? `<br>선행 가격 대조일 ${esc(check.preceding_price_session)} · ${check.preceding_close_source ? 'KIS 일봉 기준 · 거래소 공식 종가와 ' : ''}원문의 선행 조건 확인` : '')
        + (level.source_text ? `<br>${esc(level.source_text)}` : '') + (level.volume_rule ? `<br>거래량 조건 ${esc(level.volume_rule)}` : '') + '</li>';
    }).join('');
    const quote = researchQuote(plan.observation || plan.last_observation);
    const close = researchQuote(plan.completed_close);
    return `<section class="research-plan" aria-label="수일에서 수주 투자 계획"><h4>수일~수주 투자 계획</h4>
      <p class="research-lineage">${esc(origin)} · 원등급 ${esc(thesis.rating)} · 판단 ${esc(dateTime(thesis.analysis_asof))} · 가격 기준일 ${esc(thesis.price_reference_date || '-')}</p>
      ${line(plan.observation ? '보고서 비교 시세' : '마지막 관측', quote)}${close && close !== quote ? line('직전 완료 세션', close) : ''}
      ${line('신규 편입', plan.headline)}${line('보유자 위험관리', plan.holder_summary)}
      ${line('원분석 편입 근거', fullConditions(thesis.rationale))}${line('원분석 보유 판단 근거', thesis.risk_action_reason)}
      ${line('촉매와 관찰 항목', fullConditions(thesis.catalysts, thesis.observation_conditions))}
      ${line('감축·철회', fullConditions(thesis.invalidation_conditions, thesis.invalidation_action))}
      <p>편집상 검토일 ${esc(dateTime(plan.review_by))}${plan.review_due ? ' · 검토 기한 도래' : ''}${plan.source_valid_until ? ` · 원 신호 만료 ${esc(dateTime(plan.source_valid_until))}${plan.source_expired ? ' · 만료됨' : ''}${Number.isInteger(plan.remaining_trading_days) ? ' · 남은 정규장 종가 ' + esc(plan.remaining_trading_days) + '회' : ''}` : ''}</p>
      ${rules ? `<details><summary>원분석 확인 순서·조건</summary><ol>${rules}</ol></details>` : ''}
      ${checks ? `<details><summary>가격선별 관측 대조 · ${esc(plan.compared_price_count)}건 판정</summary><ol>${checks}</ol></details>` : ''}
      ${missing ? `<details><summary>추가로 확인할 자료</summary><ul>${missing}</ul></details>` : ''}
    </section>`;
  }
  function orderCardBadges(order) {
    const badges = (Array.isArray(order?.badges) ? order.badges : []).filter((badge) => badge && typeof badge === 'object' && !Array.isArray(badge));
    if (!badges.length) return '';
    return `<div class="oc-badges" role="list" aria-label="매수 금지·주의 배지">${badges.map((badge) => `<span class="oc-badge oc-${esc(badge.severity === 'warn' ? 'warn' : 'info')}" role="listitem" data-badge="${esc(badge.code)}">${esc(badge.label_ko)}</span>`).join('')}</div>`;
  }
  const orderBlockedText = '현재 주문 없음 · 장중 조건 재확인';
  function orderCardBlock(order, blocked) {
    if (!order || typeof order !== 'object') return '';
    // The page's own gate (or the build-time gate) wins: no status, quantity or limit example.
    const gate = blocked === true || order.execution_blocked === true;
    const currency = order.currency === 'USD' ? 'USD' : 'KRW';
    const sizing = order.sizing && typeof order.sizing === 'object' ? order.sizing : {};
    const money = (value) => planMoney(value, currency);
    const checklist = (Array.isArray(order.entry_checklist) ? order.entry_checklist : []).filter((item) => item && typeof item === 'object' && !Array.isArray(item));
    const reasons = (Array.isArray(order.reasons) ? order.reasons : []).filter((reason) => typeof reason === 'string' && reason.trim());
    const metCount = checklist.filter((item) => item.met === true).length;
    const mark = (met) => met === true ? '충족' : met === false ? '미충족' : '미확인';
    const items = checklist.map((item) => `<li class="oc-check oc-${item.met === true ? 'met' : item.met === false ? 'unmet' : 'unknown'}"><strong>${esc(mark(item.met))}</strong> ${esc(item.label)}<br><small>${esc(item.evidence)}</small></li>`).join('');
    const performance = order.past_performance || {};
    const stopRaise = order.stop_raise;
    const target = order.target;
    const rows = gate ? `
      <div><dt>권장 수량</dt><dd>표시 보류<br><small>${esc(orderBlockedText)} · 최신 분석·시세·계좌가 확인되면 다시 계산됩니다</small></dd></div>` : sizing.computed ? `
      <div><dt>권장 수량</dt><dd>${esc(sizing.quantity_label)}</dd></div>
      <div><dt>진입가(범위 상단)</dt><dd>${esc(money(sizing.entry))}</dd></div>
      <div><dt>손절가</dt><dd>${esc(money(sizing.stop))}<br><small>${esc(sizing.stop_source === 'ATR' ? 'ATR 기준' : '분석 지지·무효화선')} · 거리 ${esc(fmt(sizing.stop_distance_pct))}%</small></dd></div>
      <div><dt>위험 금액</dt><dd>${esc(money(sizing.risk_amount))}<br><small>위성 자본의 ${esc(fmt(sizing.risk_pct_of_capital))}% · 1주 ${esc(money(sizing.one_share_risk))} (갭 여유 ${esc(fmt(sizing.gap_buffer_pct))}% 반영)</small></dd></div>
      <div><dt>거래대금</dt><dd>${esc(money(sizing.notional))}<br><small>제한 요인 ${esc(sizing.binding_bound || '-')}</small></dd></div>` : `
      <div><dt>권장 수량</dt><dd>${esc(sizing.quantity_label || '산출 보류')}${sizing.reason ? `<br><small>${esc(sizing.reason)}</small>` : ''}</dd></div>`;
    return `<section class="order-card" data-status="${gate ? 'BLOCKED' : esc(order.status_code || '')}" aria-label="주문 카드 · 참고용">
      <div class="oc-head"><strong>주문 카드</strong><span class="oc-status oc-status-${gate ? 'blocked' : esc(String(order.status_code || '').toLowerCase())}">${esc(gate ? orderBlockedText : (order.status || '-'))}</span></div>
      <p class="oc-today"><strong>오늘 할 일</strong> ${esc(gate ? orderBlockedText : (order.today_action || '없음'))}</p>
      <dl class="oc-grid">${rows}
        <div><dt>ATR14</dt><dd>${esc(sizing.atr_status || '미확인')}${Number.isFinite(numeric(sizing.atr14)) ? ' · ' + esc(money(sizing.atr14)) : ''}</dd></div>
        ${gate ? '' : `<div><dt>신규 매수 예산</dt><dd>${esc(sizing.budget_basis || (sizing.cash_status === '확인' ? '계좌 기준 확인' : '미확인 · 현금 한도 미적용'))}${sizing.budget_capped ? '<br><small>앞선 후보가 예산을 먼저 사용해 수량 제한</small>' : ''}</dd></div>`}
      </dl>
      ${stopRaise && !gate ? `<p class="oc-note"><strong>손절 상향 검토</strong> 기존 ${esc(money(stopRaise.existing_stop))} → 새 ${esc(money(stopRaise.proposed_stop))}</p>` : ''}
      ${target ? `<p class="oc-note"><strong>목표</strong> ${target.status === '확인' ? esc(money(target.price)) + ' · 진입 대비 ' + esc(fmt(target.upside_pct)) + '%' : '목표가 미확인'}</p>` : ''}
      <details class="oc-checklist"><summary>진입 체크리스트 ${esc(metCount)}/${esc(checklist.length)} 충족</summary>${items ? `<ul>${items}</ul>` : '<p>구조화된 진입 조건이 없습니다.</p>'}</details>
      <p class="oc-note"><strong>이 유형 신호의 과거 성적</strong> ${esc(performance.status || '검증 전')} · 표본 ${esc(performance.samples ?? 0)}/${esc(performance.min_samples ?? '-')}</p>
      ${reasons.length ? `<p class="oc-note">${esc(fullConditions(reasons))}</p>` : ''}
      <p class="oc-disclaimer">참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다.</p>
    </section>`;
  }
  const orderUnavailableLabels = {
    RECENT_STOP_OUT_24H: '최근 손절 이력 미확인',
    EARNINGS_DATE: '실적 발표일 미확인',
    MARKET_REGIME: '시장 레짐 미확인',
    ATR14: 'ATR14 미확인',
    TRACK_RECORD: '이 유형 신호의 과거 성적 검증 전',
  };
  function orderCardSummary(summary, blocked) {
    if (!summary || typeof summary !== 'object') return '';
    const status = String(summary.settings_status || '');
    const notes = (Array.isArray(summary.notes) ? summary.notes : []).filter((note) => typeof note === 'string' && note.trim());
    const noteList = notes.length ? `<ul class="oc-summary-notes">${notes.map((note) => `<li>${esc(note)}</li>`).join('')}</ul>` : '';
    if (status === '카드 계산 실패') {
      return `<section class="oc-summary oc-summary-alert" role="status" aria-label="주문 카드 요약"><strong>카드 계산 실패</strong> · 이번 빌드에서는 주문 카드를 표시하지 않습니다. 전략 정보는 그대로 확인할 수 있습니다.${noteList}</section>`;
    }
    if (status === '설정 미확인') {
      return `<section class="oc-summary oc-summary-alert" role="status" aria-label="주문 카드 요약"><strong>설정 미확인</strong> · 주문 카드 설정을 확인할 수 없어 수량을 계산하지 않았습니다. 기본값을 추정하지 않습니다.${noteList}</section>`;
    }
    const count = (value) => Number.isFinite(numeric(value)) ? Number(value) : 0;
    const gateBlocked = blocked === true || Boolean(summary.execution_gate && summary.execution_gate.blocked === true);
    const unavailable = (Array.isArray(summary.unavailable_checks) ? summary.unavailable_checks : []).filter((code) => typeof code === 'string');
    const unavailableList = unavailable.length ? `<p><strong>확인하지 못한 항목</strong></p><ul class="oc-summary-unavailable">${unavailable.map((code) => `<li>${esc(orderUnavailableLabels[code] || code)}</li>`).join('')}</ul>` : '';
    const budget = Number.isFinite(numeric(summary.budget_krw))
      ? `신규 매수 예산 ${esc(planMoney(summary.budget_krw, 'KRW'))} · 주문 가능 후보 배분 ${esc(planMoney(summary.budget_allocated_krw || 0, 'KRW'))} · 잔여 ${esc(planMoney(summary.budget_remaining_krw || 0, 'KRW'))}`
      : '신규 매수 예산 미확인 · 현금 한도 미적용';
    const fx = summary.fx_status && summary.fx_status !== '확인' ? ` · ${esc(summary.fx_status)}` : '';
    if (gateBlocked) {
      return `<section class="oc-summary oc-summary-alert" role="status" aria-label="주문 카드 요약"><p><strong>${esc(orderBlockedText)}</strong> 후보 판정과 수량·예산 표시를 보류합니다. 최신 분석·시세·계좌가 확인되면 다시 계산됩니다.</p>${unavailableList}<p class="oc-disclaimer">주문 승인이 아니며 주문 가능 상태가 아닙니다.</p></section>`;
    }
    return `<section class="oc-summary" role="status" aria-label="주문 카드 요약"><p><strong>주문 카드 요약 · 참고용</strong> 주문 가능 후보 ${esc(count(summary.ready_count))} · 매수 보류 권고 ${esc(count(summary.held_back_count))} · 권장 제외 ${esc(count(summary.excluded_count))} · 대기 ${esc(count(summary.wait_count))}</p><p>${budget}${fx}</p>${unavailableList}${noteList}</section>`;
  }
  function card(row, market, topTickers, marketId) {
    const strategy = workStrategy(market, row.ticker);
    const hasWork = Object.keys(strategy).length > 0;
    const hasThesis = hasWork || Boolean(row.thesis);
    const thesis = strategy.thesis || row.thesis || {};
    const workExecution = strategy.execution || {};
    const readiness = liveReadiness(row, market, strategy);
    const action = row.portfolio_action || {};
    const role = normalizeRole(row.universe_role || row.portfolio_role, row.is_held === true);
    const baseConclusion = valueText(row.strategy_ko) || (action.action_now ? actionLabel(action.action_now) : '');
    const direction = analysisDirection(row, strategy);
    const hasDatedPlan = (row.research_plan || {}).status === 'DATED_PLAN';
    const orderCard = row.order_card && typeof row.order_card === 'object' ? row.order_card : null;
    const sizingBlocked = planBlocked(market) || readinessSeverity(readiness.code) >= readinessSeverity('RECHECK');
    const executionAction = sizingBlocked ? '현재 주문 없음 · 장중 조건 재확인' : currentExecutionAction(row, action);
    const guidance = accountGuidance(row, action);
    const workEntryConditions = fullConditions(thesis.entry_conditions);
    const riskDirected = ['SELL', 'REDUCE', 'AVOID'].includes(row.strategy_code);
    const baseEntryConditions = fullConditions(row.execution_condition_ko, riskDirected ? null : action.trigger_conditions);
    const entryCondition = (hasThesis ? workEntryConditions : baseEntryConditions) || '조건 정보 없음';
    const triggeredAction = sizingBlocked ? '최신 시세·계좌 확인 후 재산정' : strategyActivationAction(thesis, workExecution, action, hasThesis);
    const workInvalidation = fullConditions(thesis.invalidation_conditions);
    const baseInvalidation = fullConditions(row.risk_condition_ko, action.invalidation_condition, action.risk_condition);
    const invalidation = fullConditions(row.risk_condition_ko, hasThesis ? workInvalidation : baseInvalidation) || '무효화 조건 정보 없음';
    const baseRiskAction = combineDistinct(
      action.risk_action ? actionLabel(action.risk_action) : '',
      humanPlan(action.risk_action_level),
      humanPlan(action.profit_taking_plan),
    );
    const workRiskAction = humanPlan(thesis.invalidation_action || workExecution.risk_action);
    const riskAction = (hasThesis ? workRiskAction : baseRiskAction) || '무효화 시 행동 정보 없음';
    const confidence = hasThesis ? thesis.confidence : action.confidence;
    const confidenceText = Number.isFinite(numeric(confidence)) && Number(confidence) >= 0 && Number(confidence) <= 1 ? percent(confidence) : valueText(confidence);
    const displayName = companyName(row, strategy);
    const tickerIdentity = tickerKeys(row.ticker)[0];
    const fullWorkEntry = fullConditions(thesis.entry_conditions);
    const fullWorkInvalidation = fullConditions(thesis.invalidation_conditions);
    const fullBaseEntry = fullConditions(row.execution_condition_ko, riskDirected ? null : action.trigger_conditions);
    const fullBaseInvalidation = fullConditions(row.risk_condition_ko, action.invalidation_condition, action.risk_condition);
    const original = row.thesis || {};
    const axisLabels = {HOLD: '보유', WAIT: '관찰', NONE: '없음', BULLISH: '긍정', BEARISH: '부정', NEUTRAL: '중립', STARTER: '신규 분할 진입', ADD: '추가매수'};
    const axes = original.rating ? `<p class="readiness-note analysis-axes">원등급 ${esc(axisLabels[original.rating] || actionLabel(original.rating))} · 방향 관점 ${esc(axisLabels[original.portfolio_stance] || original.portfolio_stance || '-')} · 분석 당시 진입 ${esc(axisLabels[original.entry_action] || original.entry_action || '-')} · 조건부 계획 ${esc(axisLabels[original.conditional_entry_action] || original.conditional_entry_action || '-')} · 보유 위험 계획 ${esc(actionLabel(original.risk_action || 'NONE'))}<br>판단 기준 ${esc(original.decision_asof || '-')} · 일봉 가격 기준 ${esc(original.price_reference_date || '-')} · 조건부 계획 만료 ${esc(dateTime(original.conditional_entry_valid_until))}</p>` : '';
    const sourceCoverage = original.source_coverage || {};
    const sourceLabels = {get_disclosures: '공시', get_macro_indicators: '거시 지표', get_social_sentiment: '감성'};
    const coverageLabels = {OBSERVED: '수집 관측', UNAVAILABLE: '수집 불가', NOT_COLLECTED: '미수집', VERIFIED_ZERO: '조회 구간 0건 확인', UNMAPPED_INSTRUMENT: '종목 매핑·적용 대상 미확인', PARTIAL_WINDOW: '조회 기간 일부만 확인'};
    const sources = Object.entries(sourceCoverage).map(([key, value]) => `${sourceLabels[key] || key}: ${coverageLabels[value.status] || value.status}${value.missing_configuration ? ' (구성 누락)' : ''}${value.source_type === 'NEWS_DERIVED' ? ' (뉴스 기반 대체 자료)' : ''}`).join(' · ');
    const supportingDetail = `<details><summary>${hasWork ? '기본 분석·전체 조건 보기' : '전체 조건 보기'}</summary>
      ${hasWork ? `<p><strong>기본 분석 결론</strong><br>${esc(baseConclusion || '정보 없음')}</p>` : ''}
      ${fullWorkEntry ? `<p><strong>${hasWork ? 'Work' : '원분석'} 전체 진입·축소 조건</strong><br>${esc(fullWorkEntry)}</p>` : ''}
      ${fullConditions(original.observation_conditions) ? `<p><strong>원분석 관찰 목록 · 진입 신호와 구별</strong><br>${esc(fullConditions(original.observation_conditions))}</p>` : ''}
      ${fullWorkInvalidation ? `<p><strong>${hasWork ? 'Work' : '원분석'} 전체 무효화 조건</strong><br>${esc(fullWorkInvalidation)}</p>` : ''}
      ${fullBaseEntry ? `<p><strong>기본 분석 전체 조건</strong><br>${esc(fullBaseEntry)}</p>` : ''}
      ${fullBaseInvalidation ? `<p><strong>기본 분석 전체 무효화 조건</strong><br>${esc(fullBaseInvalidation)}</p>` : ''}
      ${action.rationale ? `<p><strong>기본 분석 근거</strong><br>${esc(valueText(action.rationale))}</p>` : ''}
    </details>`;
    return `<article class="action-card" id="strategy-${esc(marketId)}-${esc(encodeURIComponent(tickerIdentity))}" tabindex="-1" data-ticker="${esc(tickerIdentity)}" data-name="${esc(displayName)}" data-direction="${esc(direction.kind)}" data-search="${esc(`${displayName} ${row.ticker || ''} ${row.sector || ''}`.toLocaleLowerCase())}" data-change="${numeric(row.price_change_pct)}" data-readiness="${esc(readiness.code)}" data-group="${esc(role)}" data-top="${topTickers.has(tickerIdentity) ? 'true' : 'false'}">
      <button type="button" class="back-to-overview">↑ 전략 요약표로</button>
      <div class="card-title"><div><strong>${esc(displayName)} <span class="role-badge">${esc(roleLabel(role))}</span></strong><span class="ticker-code">${esc(row.ticker || '-')}</span></div><span class="row-mode mode-${esc(readiness.code.toLowerCase())}">${esc(readiness.label)}</span></div>
      ${row.candidate_research_omitted === true ? '<p class="readiness-note">원분석 누락 · 매수 후보 제외</p>' : ''}
      ${orderCardBadges(orderCard)}
      <div class="price-line"><strong>${fmt(row.last_price)}</strong><span>${hasDatedPlan ? '주문 상태의 입력 시세' : '입력 시세'} ${esc(dateTime(row.market_data_asof))}${sizingBlocked ? ' · 분석 참고' : ''}</span></div>
      <div class="private-action" data-direction="${esc(direction.kind)}"><strong>분석 시점 전략 방향</strong><span class="strategy-direction">${esc(direction.text)}</span></div>
      ${researchDetails(row.research_plan)}
      ${axes}
      <div class="execution-status"><div><strong>현재 실행 상태·행동</strong><span class="row-mode mode-${esc(readiness.code.toLowerCase())}">${esc(readiness.label)}</span></div><span class="execution-action">${esc(executionAction)}</span><p class="readiness-note">${esc(readiness.note)}</p></div>
      ${guidance ? `<div class="account-guidance"><strong>계좌 운용 참고 · 현재 매도 지시와 별개</strong><p>${esc(guidance)}</p></div>` : ''}
      ${orderCardBlock(orderCard, sizingBlocked)}
      ${signalStrip(row, confidence)}
      ${hasDatedPlan ? '' : `<div class="condition-grid">
        <div class="condition-block"><strong>전략 발동 조건</strong><p>${esc(entryCondition)}</p></div>
        <div class="condition-block"><strong>발동 조건 충족 시 행동</strong><p>${esc(triggeredAction)}</p></div>
        <div class="condition-block risk"><strong>위험 대응·무효화 조건</strong><p>${esc(invalidation)}</p></div>
        <div class="condition-block risk"><strong>위험 대응 조건 충족 시 행동</strong><p>${esc(riskAction)}</p></div>
      </div>`}
      <dl>
        <div><dt>VWAP</dt><dd>${esc(row.vwap_position_ko || '-')}</dd></div>
        <div><dt>상대 거래량</dt><dd>${fmt(row.relative_volume)}배</dd></div>
        <div><dt>분석 신뢰도</dt><dd>${esc(confidenceText || '-')}</dd></div>
      </dl>
      ${evidenceList(thesis, strategy)}
      ${(hasThesis ? thesis.rationale : action.rationale) ? `<p class="card-rationale"><strong>종합 판단 근거</strong><br>${esc(valueText(hasThesis ? thesis.rationale : action.rationale))}</p>` : ''}
      ${supportingDetail}
      <details><summary>금액·비중·출처 세부 보기</summary><dl>
        <div><dt>근거 수집 상태</dt><dd>${esc(sources || '미확인')}</dd></div>
        <div><dt>시세 공급자 제한</dt><dd>${esc(valueText((row.quality || {}).provider_limitations) || '제공 정보 없음')}</dd></div>
        ${sizingBlocked ? '' : `<div><dt>현재 증감</dt><dd>${esc(won(action.delta_krw_now))}</dd></div>
        <div><dt>조건부 증감</dt><dd>${esc(won(action.delta_krw_if_triggered))}</dd></div>
        <div><dt>목표 비중</dt><dd>${esc(percent(action.target_weight_now ?? action.target_weight_if_triggered))}</dd></div>`}
        <div><dt>이익 실현 계획</dt><dd>${esc(humanPlan(action.profit_taking_plan) || '-')}</dd></div>
      </dl><div class="source-chips">${sourceChips(strategy.source_contributions)}</div></details>
    </article>`;
  }
  function workTopAction(item) {
    if (typeof item === 'string') return `<div class="work-action"><strong>${esc(internalCode(item) ? actionLabel(item) : item)}</strong></div>`;
    const title = combineDistinct(item.ticker, item.display_name, item.title) || '핵심 액션';
    const detail = combineDistinct(
      item.action ? actionLabel(item.action) : '',
      item.action_now ? actionLabel(item.action_now) : '',
      item.action_if_triggered ? actionLabel(item.action_if_triggered) : '',
      item.summary,
      item.rationale,
      item.condition,
    );
    return `<div class="work-action"><strong>${esc(title)}</strong>${detail ? `<span>${esc(detail)}</span>` : ''}</div>`;
  }
  function marketOverview(rows, item) {
    const buckets = {BUY: 0, HOLD: 0, REDUCE: 0, SELL: 0, AVOID: 0, RESEARCH: 0};
    rows.forEach((row) => {
      const strategy = workStrategy(item, row.ticker);
      const kind = analysisDirection(row, strategy).kind.toUpperCase();
      buckets[Object.hasOwn(buckets, kind) ? kind : 'RESEARCH'] += 1;
    });
    const labels = {BUY: '매수·추가 검토', HOLD: '보유·관찰', REDUCE: '축소 검토', SELL: '매도·청산', AVOID: '신규 매수 보류', RESEARCH: '추가 조사'};
    return `<div class="overview-help"><span>분석 방향을 누르면 해당 종목만 표시합니다.</span><button type="button" class="clear-direction" data-direction-target="all">전체 방향</button></div><div class="market-overview" role="group" aria-label="전략 방향 필터">${Object.entries(buckets).map(([key, count]) => `<button type="button" class="overview-stat" data-direction="${key.toLowerCase()}" data-direction-target="${key.toLowerCase()}" aria-pressed="false" aria-label="${labels[key]} ${count}종목 보기"><strong>${count}</strong><span>${labels[key]}</span></button>`).join('')}</div>`;
  }
  function attemptStatus(item) {
    const attempt = item.latest_attempt || {};
    const labels = {SUCCESS: '완료', FAILED: '실패', FAILURE: '실패', INTERRUPTED: '연결 중단·심박 만료', RUNNING: '진행 중', PARTIAL_FAILURE: '일부 실패', UNVERIFIED: '확인 필요'};
    const complete = item.latest_completed_analysis || {};
    const status = String(attempt.status || 'UNVERIFIED').toUpperCase();
    return `<p class="analysis-attempt ${analysisVerified(item) ? 'readiness-note' : 'expiry-warning'}">최근 전체 분석 시도(사이트 생성 시점) · ${esc(labels[status] || '확인 필요')} · 시작 ${esc(dateTime(attempt.started_at))}<br>페이지가 참조하는 전체 분석 · ${esc(complete.run_id || '미확인')} · 완료 ${esc(dateTime(complete.finished_at))}</p>`;
  }
  function evidenceAudit(sourceSummary) {
    const receipt = ((sourceSummary || {}).external_evidence_receipt || {});
    const sources = receipt.sources || {};
    const rows = ['youtube', 'prism'].map((source) => {
      const payload = sources[source] || {};
      const coverage = payload.coverage || {};
      const transmitted = Number(coverage.transmitted_events ?? (payload.event_keys || []).length ?? 0);
      const windowEvents = Number(coverage.window_events ?? transmitted);
      const omitted = Number(coverage.omitted_events ?? Math.max(0, windowEvents - transmitted));
      const health = String(payload.source_health || 'MISSING').toUpperCase();
      return `<p><strong>${source === 'youtube' ? 'YouTube' : 'PRISM'} · ${esc(health)}</strong><span>전달 ${transmitted} / 검토창 ${windowEvents} · 미전달 ${omitted}</span></p>`;
    }).join('');
    if (!rows || !receipt.schema) return '';
    return `<details class="evidence-audit"><summary>외부 근거 포함·누락 영수증</summary><div class="report-audit-grid">${rows}</div><p class="readiness-note">관련 근거는 순위·신뢰도·위험 한도 안의 비중·조사 우선순위에 반영하되 주문 실행 gate는 우회하지 않습니다.</p></details>`;
  }
  function modelAudit(receipt) {
    if (!receipt || !receipt.schema) return '';
    const analysis = receipt.market_analysis || {};
    const work = receipt.work_synthesis || {};
    const observed = Object.keys(analysis.observed_models || {});
    const analysisModels = observed.length ? observed.join(', ') : Object.values(analysis.requested_models || {}).filter(Boolean).join(', ');
    const analysisStatus = analysis.verification_status === 'RUNTIME_USAGE_OBSERVED' ? '실행 사용량 관측' : '설정만 확인';
    const workStatus = work.verification_status === 'RUNTIME_VERIFIED' ? '런타임 검증' : '설정만 확인 · Chat/Pro 모드 미증명';
    return `<details class="model-audit"><summary>모델 실행 영수증</summary><div class="report-audit-grid">
      <p><strong>종목 분석 · ${esc(analysisStatus)}</strong><span>${esc(analysisModels || '-')} · 호출 ${Number(analysis.observed_calls || 0)}</span></p>
      <p><strong>Work 종합 · ${esc(workStatus)}</strong><span>${esc(work.requested_model || '-')} · reasoning ${esc(work.requested_reasoning_effort || '-')}</span></p>
    </div></details>`;
  }
  function integratedReport(item, field = 'integrated_report') {
    const report = item[field] || {};
    const isReference = field === 'reference_report';
    const analysisOnly = report.analysis_only === true;
    const structured = report.structured_report || {};
    if (!report.report_markdown && !Object.keys(structured).length) return '';
    const title = structured.title || `${item.market || ''} ChatGPT Work 통합 전략`;
    const summary = valueText(structured.summary);
    const topActions = Array.isArray(structured.top_actions) ? structured.top_actions : [];
    const contributions = sourceChips(structured.source_summary);
    return `<section class="integrated-report${isReference ? ' reference-report' : ''}">
      <p class="eyebrow">${isReference ? 'CHATGPT WORK · 분석 시점 참고 전략' : 'CHATGPT WORK · 통합 전략'}</p>
      <h3>${esc(title)}</h3>
      ${isReference ? '<p class="expiry-warning">이 Work 내용은 과거 분석 시점의 참고 보고서입니다. 현재 카드의 방향·순위·분류에는 적용하지 않습니다.</p>' : ''}
      ${isReference ? '' : '<p class="expiry-warning report-snapshot-warning" hidden>장중 적용 보류 중입니다. 이 보고서의 가격·수량은 분석 시점 참고값입니다.</p>'}
      ${analysisOnly ? '<p class="readiness-note">Work 종합 전략 전문과 투자 논지·순위·출처를 유지했습니다. 핵심 액션은 분석 시점 참고이며, 카드의 실행 행동과 준비 상태는 현재 장중 갱신 분석을 사용합니다.</p>' : ''}
      <div class="source-meta"><span>입력 시세 기준 ${esc(dateTime(structured.as_of))}</span><span>Work 게시 ${esc(dateTime(report.published_at || structured.generated_at))}</span></div>
      ${summary ? `<p class="summary">${esc(summary)}</p>` : ''}
      ${analysisOnly && topActions.length ? '<p class="readiness-note"><strong>분석 시점 핵심 액션 참고:</strong> 현재 주문 가능 여부가 아니라 Work 분석 당시 제안입니다.</p>' : ''}
      ${topActions.length ? `<div class="work-top-actions">${topActions.slice(0, 3).map(workTopAction).join('')}</div>` : ''}
      ${topActions.length > 3 ? `<details><summary>통합 핵심 액션 전체 보기</summary><div class="work-top-actions">${topActions.map(workTopAction).join('')}</div></details>` : ''}
      ${contributions ? `<details><summary>자료·출처 상세</summary><div class="source-chips">${contributions}</div></details>` : ''}
      ${evidenceAudit(structured.source_summary)}
      ${modelAudit(structured.model_receipt)}
      ${structured.next_checkpoint ? `<p class="readiness-note"><strong>다음 확인:</strong> ${esc(valueText(structured.next_checkpoint))}</p>` : ''}
      ${report.report_markdown ? `<details><summary>통합 리포트 전체 보기</summary><pre class="markdown-report" data-report-markdown>${esc(report.report_markdown)}</pre></details>` : ''}
    </section>`;
  }
  function marketHealth(item, rows) {
    const sourceHealth = String((item || {}).source_health || 'MISSING').toUpperCase();
    const sourceStatus = String(((item || {}).source || {}).status || (item || {}).manifest_status || '').toLowerCase();
    const coverage = (item || {}).universe_coverage || (item || {}).coverage || {};
    if (!rows.length) return {className: 'missing', label: '전략 행 없음', empty: '현재 확인 가능한 전략 행이 없습니다. 분석 커버리지가 복구된 뒤 다시 확인하세요.'};
    if (sourceHealth === 'MISSING' || sourceHealth === 'FAILED' || ['failed', 'error'].includes(sourceStatus)) {
      return {className: 'missing', label: '원천 분석 사용 불가', empty: '원천 분석을 사용할 수 없어 현재 전략을 실행 판단에 쓰지 마세요.'};
    }
    if (coverage.status !== 'COMPLETE' || coverage.complete !== true) {
      return {className: 'missing', label: '커버리지 불완전', empty: '필수 종목 분석이 불완전합니다. 누락 분석이 복구될 때까지 기다리세요.'};
    }
    if (planBlocked(item)) {
      return {className: 'degraded', label: '장중 적용 보류', empty: ''};
    }
    if (immediateContractComplete(item)) return {className: 'ok', label: '실행 데이터 확인됨', empty: ''};
    return {className: 'degraded', label: '전략 제공 · 주문 전 확인', empty: ''};
  }
const groups = ['TOP', 'HOLDING', 'WATCHLIST', 'NEW_CANDIDATE', 'ALL'];
  const directions = ['all', 'buy', 'hold', 'reduce', 'sell', 'avoid', 'research'];
  const directionLabels = {all: '전체 방향', buy: '매수·추가 검토', hold: '보유·관찰', reduce: '축소 검토', sell: '매도·청산', avoid: '신규 매수 보류', research: '추가 조사'};
  const sorts = ['priority', 'name', 'change'];
  let selectedMarket = requestedMarket;
  let currentPayload;
  let loading = false;
  const refreshButton = document.getElementById('strategy-refresh');
  const views = Object.fromEntries(['kr', 'us'].map((market) => [market, {
    group: market === requestedMarket && groups.includes(query.get('group')) ? query.get('group') : 'ALL',
    direction: market === requestedMarket && directions.includes(query.get('direction')) ? query.get('direction') : 'all',
    search: market === requestedMarket ? (query.get('q') || '').slice(0, 100) : '',
    sort: market === requestedMarket && sorts.includes(query.get('sort')) ? query.get('sort') : 'priority',
  }]));
  function syncUrl() {
    const url = new URL(location.href);
    const view = views[selectedMarket];
    url.searchParams.set('market', selectedMarket);
    for (const [key, value, fallback] of [['group', view.group, 'ALL'], ['direction', view.direction, 'all'], ['q', view.search, ''], ['sort', view.sort, 'priority']]) {
      if (value === fallback) url.searchParams.delete(key); else url.searchParams.set(key, value);
    }
    history.replaceState(null, '', url);
  }
  function tradePlans(item, ticker) {
    const keys = tickerKeys(ticker);
    const plans = ((item.trade_plan || {}).rows || []);
    if (!Array.isArray(plans)) return [];
    return plans.filter((plan) => plan && typeof plan === 'object' && tickerKeys(plan.ticker).some((key) => keys.includes(key)));
  }
  function planMoney(value, currency) {
    if (!Number.isFinite(numeric(value))) return '미확정';
    const number = Number(value).toLocaleString('ko-KR', {minimumFractionDigits: currency === 'USD' ? 2 : 0, maximumFractionDigits: currency === 'USD' ? 2 : 0});
    return currency === 'USD' ? '$' + number : number + '원';
  }
  function planPhase(plan) {
    if (plan.phase === 'OBSERVE') return '현재 주문 없음';
    return (plan.phase === 'CONDITIONAL' ? '조건 충족 시 ' : '검토 ') + (plan.action_label || actionLabel(plan.action) || '계획');
  }
  function planParts(plans, renderPart) {
    return plans.map((plan) => '<div class="plan-part"><span class="plan-phase">' + esc(planPhase(plan)) + '</span>' + renderPart(plan) + '</div>').join('');
  }
  function planPrice(plan) {
    if (plan.price_kind === 'NONE') return '해당 없음';
    const low = numeric(plan.price_low), high = numeric(plan.price_high);
    if (!Number.isFinite(low) || !Number.isFinite(high) || low <= 0 || high < low) return '범위 미확정';
    const band = planMoney(low, plan.currency) + (low === high ? '' : ' ~ ' + planMoney(high, plan.currency));
    const comparator = {'>=': ' 이상', '>': ' 초과', '<=': ' 이하', '<': ' 미만'}[plan.price_comparator] || '';
    return band + (plan.price_kind === 'TRIGGER' ? comparator : '');
  }
  function planOverview(plan) {
    if (!plan || !Array.isArray(plan.rows)) return '';
    const counts = plan.summary || {}, cash = plan.capital_context || {};
    const labels = {NO_TRADE_INTENT:'관망·추가 매매 없음', ZERO_ALLOCATION:'배정 없음', CASH_BUFFER_SHORTFALL:'현금 보유 기준 부족', NO_BUYING_POWER:'주문가능금액 없음', NO_SELLABLE_WHOLE_SHARE:'매도가능 정수 수량 없음', ALLOCATION_BELOW_ONE_SHARE:'목표 수량 1주 미만', REMAINING_CASH_BELOW_ONE_SHARE:'잔여 예산 1주 미만'};
    const reasons = Object.entries(counts.zero_reason_counts || {}).map(([key, count]) => (labels[key] || key) + ' ' + count + '종목').join(' · ');
    return '<div class="plan-overview"><p>수량 산정 ' + esc(counts.sized_count ?? 0) + '종목 · 0주 ' + esc(counts.zero_count ?? 0) + '종목 · 산출 보류 ' + esc(counts.unsized_count ?? 0) + '종목</p>'
      + (reasons ? '<p>' + esc(reasons) + '</p>' : '')
      + ('new_buy_budget_krw' in cash ? '<p>신규 매수 예산 ' + esc(planMoney(cash.new_buy_budget_krw, 'KRW')) + ' · 최소 보유 현금 ' + esc(planMoney(cash.min_cash_buffer_krw, 'KRW')) + ' · 주문가능금액 ' + esc(planMoney(cash.buying_power_krw, 'KRW')) + '</p>' : '')
      + ('available_cash_krw' in cash ? '<p>가용 현금 ' + esc(planMoney(cash.available_cash_krw, 'KRW')) + ' · 최소 현금 기준까지 부족 ' + esc(planMoney(cash.cash_buffer_shortfall_krw, 'KRW')) + '</p>' : '')
      + (plan.capital_policy ? '<p>균형 전략 · 현금 기준 순자산의 ' + esc(fmt(plan.capital_policy.cash_reserve_nav_ratio * 100)) + '% (최소 ' + esc(planMoney(plan.capital_policy.cash_reserve_floor_krw, 'KRW')) + ') · 순자산 ' + esc(planMoney(cash.account_value_krw, 'KRW')) + ' · 원분석 현금 기준 ' + esc(planMoney(cash.previous_cash_buffer_krw, 'KRW')) + '</p><p>위험 축소는 목표 감축량을 정수 단위로 올림합니다. 익절·자금 이동은 가까운 정수와 핵심 보유 기준을 적용합니다. 조건 확인 후 매도하고, 체결·정산 확인 후 매수 예산을 다시 계산합니다.</p><p>정책 적용 ' + esc(dateTime(plan.capital_policy.effective_at)) + ' · 자료 기준 계좌와 별도 · <a href="https://github.com/nornen0202/TradingAgents/blob/main/Docs/balanced_capital_policy_ko.md">현금·수량 검증 근거</a></p>' : '')
      + (plan.market === 'US' ? '<p>수량 환산 기준 USD/KRW ' + (Number.isFinite(numeric(plan.fx_krw_per_usd)) ? esc(fmt(plan.fx_krw_per_usd)) + ' · ' + esc(dateTime(plan.fx_asof)) : '확인 필요') + ' · 실제 환전 체결 호가와 구별</p>' : '') + '</div>';
  }
  function fsToken(value) { return String(value ?? '').toLowerCase().replace(/[^a-z0-9_-]/g, ''); }
  function firstScreenBlock(screen) {
    if (!screen || typeof screen !== 'object') return '';
    const cells = (Array.isArray(screen.cells) ? screen.cells : []).filter((cell) => cell && typeof cell === 'object');
    const notes = (Array.isArray(screen.notes_ko) ? screen.notes_ko : []).filter((note) => typeof note === 'string');
    const title = screen.title_ko || '이번 주 할 일';
    const settings = screen.settings_status && screen.settings_status !== '확인' ? `<p class="fs-note">${esc(screen.settings_status)} · 해당 칸은 수치를 표시하지 않습니다.</p>` : '';
    return `<section class="first-screen" aria-label="${esc(title)}"><h3>${esc(title)}</h3>
      <p class="fs-note">${esc(screen.disclaimer_ko || '참고용 정보이며 주문 승인이나 주문 가능 상태가 아닙니다.')}</p>${settings}
      <div class="fs-grid">${cells.map((cell) => {
        const details = (Array.isArray(cell.details_ko) ? cell.details_ko : []).filter((line) => typeof line === 'string');
        return `<article class="fs-cell fs-${esc(fsToken(cell.status))}"><h4>${esc(cell.title_ko || '-')}</h4>
          <p><strong class="fs-status">${esc(cell.status_ko || '미확인')}</strong></p><p>${esc(cell.summary_ko || '미확인')}</p>
          ${details.length ? `<ul>${details.map((line) => `<li>${esc(line)}</li>`).join('')}</ul>` : ''}</article>`;
      }).join('')}</div>${notes.map((note) => `<p class="fs-note">${esc(note)}</p>`).join('')}</section>`;
  }
  function journalPct(value) {
    const number = numeric(value);
    return Number.isFinite(number) ? (number * 100).toFixed(2) + '%' : '미확인';
  }
  function tradeJournalBlock(journal) {
    if (!journal || typeof journal !== 'object') return '';
    const returns = journal.returns && typeof journal.returns === 'object' ? journal.returns : {};
    const rows = (Array.isArray(returns.rows) ? returns.rows : []).filter((row) => row && typeof row === 'object');
    const lines = (Array.isArray(journal.journal) ? journal.journal : []).filter((line) => line && typeof line === 'object');
    const followedText = returns.followed_status === '확인' ? '' : esc(returns.followed_reason_ko || '산출 불가');
    const returnRows = rows.slice(-10).reverse().map((row) => `<tr><td>${esc(row.date)}</td><td>${esc(journalPct(row.actual_return))}</td><td>${row.followed_return == null ? '산출 불가' : esc(journalPct(row.followed_return))}</td><td>${esc(journalPct(row.benchmark_return))}</td><td>${esc(journalPct(row.gap_discretion))}</td><td>${esc(journalPct(row.gap_report))}</td></tr>`).join('');
    const returnTable = rows.length ? `<div class="tj-scroll" role="region" aria-label="세 수익률 비교 · 스크롤하여 전체 보기" tabindex="0"><table><thead><tr><th scope="col">날짜</th><th scope="col">① 실제 계좌</th><th scope="col">② 보고서 그대로</th><th scope="col">③ 지수 보유${returns.benchmark ? ' (' + esc(returns.benchmark) + ')' : ''}</th><th scope="col">①−② 내 재량</th><th scope="col">②−③ 보고서</th></tr></thead><tbody>${returnRows}</tbody></table></div><p class="fs-note">누적 수익률 · ${esc(returns.basis_ko || '미확인')}</p>${followedText ? `<p class="fs-note">② 산출 불가: ${followedText}</p>` : ''}` : `<p>${esc(returns.reason_ko || '수익률 시계열 미확인')}</p>`;
    const flag = (state) => state && typeof state === 'object' ? esc(state.text_ko || '미확인') : '미확인';
    const journalRows = lines.slice(-30).reverse().map((line) => {
      const report = line.report && typeof line.report === 'object' ? line.report : {};
      const adherence = line.adherence && typeof line.adherence === 'object' ? line.adherence : {};
      const price = (value) => Number.isFinite(numeric(value)) ? esc(fmt(value)) : '미확인';
      return `<tr><td>${esc(line.date)}</td><td>${esc(line.display_name || line.ticker)} (${esc(line.ticker)})</td><td>${esc(line.side === 'BUY' ? '매수' : line.side === 'SELL' ? '매도' : '미확인')}</td><td>${esc(report.action_ko || '미확인')} · ${esc(line.match_ko || '미확인')}<br><small>손절 ${price(report.stop_price)} · 목표 ${price(report.target_price)}</small></td><td>${flag(adherence.stop)}<br>${flag(adherence.profit_taking)}</td><td>${esc(line.rationale_ko || '미확인')}</td></tr>`;
    }).join('');
    const summary = journal.summary && typeof journal.summary === 'object' ? journal.summary : {};
    const journalTable = lines.length ? `<div class="tj-scroll" role="region" aria-label="매매 일지 · 스크롤하여 전체 보기" tabindex="0"><table><thead><tr><th scope="col">날짜</th><th scope="col">종목</th><th scope="col">구분</th><th scope="col">그날 보고서</th><th scope="col">계획 이행</th><th scope="col">보고서 근거</th></tr></thead><tbody>${journalRows}</tbody></table></div><p class="fs-note">체결 ${esc(summary.fill_count ?? 0)}건 · 손절 미준수 가능 ${esc(summary.stop_not_honoured ?? 0)}건 · 조기 익절 가능 ${esc(summary.early_profit_taking ?? 0)}건</p>` : `<p>${esc(journal.fills_reason_ko || (journal.fills_status === '체결 없음' ? '기간 내 체결 없음' : '체결 기록 미확인'))}</p>`;
    return `<section class="trade-journal" aria-label="${esc(journal.title_ko || '매매 일지와 세 수익률')}"><h3>${esc(journal.title_ko || '매매 일지와 세 수익률')}</h3>
      <p class="fs-note">${esc(journal.disclaimer_ko || '참고용 기록이며 주문 승인이나 주문 가능 상태가 아닙니다.')}</p>${returnTable}${journalTable}</section>`;
  }
  function fundedRebalance(item) {
    const plan = item.funded_rebalance;
    if (!plan || planBlocked(item)) return '';
    let body = '<p>' + esc(plan.reason || '동일 실행의 계좌와 가격을 확인합니다.') + '</p>';
    if (plan.cash_ledger) {
      const c = plan.cash_ledger;
      body += '<p class="readiness-note"><strong>현재 주문과 별도인 교체 검토안 · 매수 논지 재심사 필요</strong></p>'
        + '<p>기존 현금 ' + esc(planMoney(c.initial_cash_krw, 'KRW')) + ' → 매도·비용·세금 충당 후 ' + esc(planMoney(c.after_sales_cash_krw, 'KRW'))
        + ' → 매수 후 ' + esc(planMoney(c.after_buys_cash_krw, 'KRW')) + '</p>'
        + '<p>최소 현금 ' + esc(planMoney(c.reserve_krw, 'KRW')) + ' · 기준 초과 여유 ' + esc(planMoney(c.reserve_surplus_krw, 'KRW'))
        + ' · 총 ' + esc(c.order_count) + '건 · 회전율 ' + esc(fmt(c.turnover_ratio * 100)) + '%</p>'
        + '<p>매도 수수료·거래세 ' + esc(planMoney(c.sell_fees_and_levy_krw, 'KRW')) + ' · 양도세 충당금 ' + esc(planMoney(c.capital_tax_reserve_krw, 'KRW'))
        + ' · 매수 비용·체결 여유 포함 ' + esc(planMoney(c.buy_total_krw, 'KRW')) + ' · 환전 비용 0원(같은 통화 재사용)</p>'
        + (plan.market === 'US' ? '<p>양도세 충당금은 매도액 22%를 남기는 보수적 상한이며 예상 실제 세액이 아닙니다. 세무원가·공제 확인 후 재계산합니다.</p>' : '')
        + '<div class="funded-legs">'
        + [...(plan.sell_legs || []), ...(plan.buy_legs || [])].map((leg) => '<article class="funded-leg"><h4>'
          + esc(leg.side === 'SELL' ? '① 매도 재원' : '② 결제 확인 후 매수') + ' · ' + esc(leg.display_name) + ' (' + esc(leg.ticker) + ')</h4>'
          + '<p><strong>' + esc(leg.quantity) + '주' + (leg.full_exit ? ' · 전량' : '') + '</strong> · ' + esc(planMoney(leg.price_low, leg.currency)) + ' ~ ' + esc(planMoney(leg.price_high, leg.currency)) + '</p>'
          + '<p>' + esc(leg.side === 'SELL' ? '하단 지정가 체결 가정 · 비용·충당 후 확보 ' + planMoney(leg.net_funding_krw, 'KRW') : '상단 기준 비용 포함 필요 ' + planMoney(leg.cash_required_krw, 'KRW')) + '</p>'
          + '<p>' + esc(leg.reason || '지지 안정·투자 논지·비용 후 손익비 재확인') + '</p>'
          + (leg.conditions && leg.conditions.length ? '<details><summary>원분석 매수 조건·보류 사유</summary><p>' + esc(fullConditions(leg.conditions)) + '</p></details>' : '')
          + '</article>').join('') + '</div>';
    }
    return '<section class="funded-rebalance" id="funded-' + esc(String(plan.market).toLowerCase()) + '" aria-label="매도 후 매수 리밸런싱"><h3>매도 → 자금 확보 → 매수</h3>'
      + '<p>계좌 기준 ' + esc(dateTime(plan.account_asof)) + ' · 계산 ' + esc(dateTime(plan.calculated_at)) + '</p>'
      + body + '<details><summary>실행 순서·세금·검증 한계</summary><p>' + esc(fullConditions([...(plan.conditions || []), ...(plan.assumptions || [])])) + '</p>'
      + '<p><a href="https://github.com/nornen0202/TradingAgents/blob/main/Docs/funded_rebalance_ko.md">리밸런싱 비교 검증 보고서</a></p></details></section>';
  }
  function tradeSummaryRow(entry, item) {
    const ticker = entry.dataset.ticker;
    const direction = entry.querySelector('.strategy-direction').textContent;
    const readiness = entry.querySelector('.card-title .row-mode').textContent;
    const inputPrice = entry.querySelector('.price-line strong').textContent;
    const summaryRow = (item.rows || []).find((row) => tickerKeys(row.ticker)[0] === ticker);
    const research = summaryRow?.research_plan;
    const todayCard = summaryRow?.order_card;
    let plans = tradePlans(item, ticker);
    const hasPlan = plans.length > 0;
    if (!hasPlan) plans = [{phase: 'OBSERVE', action: 'WAIT', quantity: null, currency: panelCurrency(item), reasons: ['수량·가격 계획 자료를 다시 생성해야 합니다.'], conditions: []}];
    const sizingBlocked = planBlocked(item);
    const rowBlocked = sizingBlocked || ['RECHECK', 'RESEARCH'].includes(entry.dataset.readiness);
    const planRecheck = (plan) => hasPlan && (rowBlocked || (plan.phase !== 'OBSERVE' && (plan.status === 'RECHECK' || !(sourceTime(plan.valid_until) > Date.now()))));
    const withheld = '<strong class="plan-value">표시 보류</strong>';
    let quantities = planParts(plans, (plan) => {
      if (planRecheck(plan)) {
        const reason = research && zeroPlanReasons[plan.zero_reason_code];
        return withheld + (reason ? '<small>입력 계좌 기준 · ' + esc(reason) + '</small>' : '');
      }
      const qty = numeric(plan.quantity);
      const valid = Number.isInteger(qty) && qty >= 0;
      const lot = plan.minimum_lot_review;
      const revision = plan.quantity_revision;
      return '<strong class="plan-value">' + (valid ? esc(fmt(qty)) + '주' : '산출 보류') + '</strong><small>' + esc(valid && qty === 0 ? zeroPlanReasons[plan.zero_reason_code] || plan.status_label || '추가 거래 없음' : '입력 계좌 기준 검토 수량') + '</small>'
        + (revision && revision.revised_quantity > 0 ? '<small>원목표 ' + esc(Number(revision.target_shares).toFixed(3)) + '주 → ' + esc(fmt(revision.revised_quantity)) + '주 · 보유 ' + esc((revision.holding_fraction * 100).toFixed(1)) + '% 감축' + (revision.full_exit ? ' · 전량 매도' : '') + '</small><small>' + (revision.risk_reduction ? '위험 축소 최소 단위' : '익절·조정 정수 배분') + ' · 조건 확인 후 검토</small>' : '')
        + (lot ? '<details class="plan-lot-review"><summary>최소 단위 1주 비교</summary><small>보유량의 ' + esc((Number(lot.holding_fraction) * 100).toFixed(1)) + '% · 거래대금 ' + esc(planMoney(lot.gross_amount, lot.currency)) + '</small><small>배정액 초과 ' + esc(planMoney(lot.allocation_excess_krw, 'KRW')) + (lot.below_min_trade ? ' · 최소 거래금액 미달' : '') + '</small><small>별도 감축 결정 필요 · 주문 수량에 포함되지 않음</small></details>' : '');
    });
    const rotation = item.funded_rebalance || {};
    const rotationLeg = [...(rotation.sell_legs || []), ...(rotation.buy_legs || [])].find((leg) => tickerKeys(leg.ticker).some((key) => tickerKeys(ticker).includes(key)));
    if (rotationLeg && !sizingBlocked) quantities += '<small class="funded-quantity"><a href="#funded-' + esc(String(rotation.market).toLowerCase()) + '">별도 교체안 ' + esc(rotationLeg.side === 'SELL' ? '매도 ' : '매수 ') + esc(rotationLeg.quantity) + '주</a> · 위 계획과 합산 금지</small>';
    const observation = researchQuote(research?.observation || research?.last_observation);
    const prices = (observation ? '<small>투자 검토 · ' + esc(observation) + '</small>' : '') + planParts(plans, (plan) => planRecheck(plan) ? withheld : '<strong class="plan-value">' + esc(planPrice(plan)) + '</strong><small>' + esc(['TRIGGER', 'TRIGGER_RANGE', 'REFERENCE'].includes(plan.price_kind) ? '발동 기준 · 체결 범위 아님' : plan.price_kind === 'NONE' ? '추가 거래 계획 없음' : '분석의 가격 범위') + '</small>' + (plan.price_confirmation ? '<small>확인 방식: ' + esc(({close:'종가 확인', intraday:'장중 확인', two_bar:'2개 봉 확인'})[String(plan.price_confirmation).toLowerCase()] || plan.price_confirmation) + '</small>' : ''));
    const amounts = planParts(plans, (plan) => {
      if (planRecheck(plan)) return withheld;
      const amount = plan.estimated_net_cash ?? plan.estimated_gross_high;
      const fee = numeric(plan.estimated_fees);
      const costKnown = Number.isFinite(numeric(plan.estimated_net_cash));
      const label = !costKnown && Number.isFinite(numeric(amount)) ? '거래대금 · 비용 미확정' : plan.action === 'SELL' ? '상단 기준 예상 수령액' : plan.action === 'BUY' ? '상단 기준 예상 지출' : '추가 거래 금액';
      const funding = plan.one_share_funding;
      return '<strong class="plan-value">' + esc(planMoney(Number.isFinite(numeric(amount)) ? Math.abs(Number(amount)) : null, plan.currency)) + '</strong><small>' + esc(label) + (Number.isFinite(fee) ? ' · 수수료·거래세 ' + esc(planMoney(fee, plan.currency)) : '') + '</small>' + (funding && plan.quantity === 0 ? '<small>1주 필요자금 ' + esc(planMoney(funding.required_krw, 'KRW')) + '</small><small>매수 예산 부족 ' + esc(planMoney(funding.cash_shortfall_krw, 'KRW')) + ' · 배정 부족 ' + esc(planMoney(funding.allocation_shortfall_krw, 'KRW')) + '</small>' : '');
    });
    const checks = research?.price_checks || [];
    const thesis = research?.thesis || {};
    const wantsEntry = ['STARTER', 'ADD'].includes(thesis.conditional_entry_action);
    const focus = (wantsEntry ? checks.find((check) => check.level.level_type === 'BREAKOUT' && check.level.confirmation === 'close') :
      checks.find((check) => ['TRIM', 'STOP_LOSS', 'INVALIDATION'].includes(check.level.level_type) && check.observation))
      || checks.find((check) => check.observation) || checks[0];
    const conditions = (research && research.status === 'DATED_PLAN'
      ? `<small>${esc(research.holder_summary)}${focus ? '<br>' + esc(researchLevel(focus.level)) + ' · ' + esc(researchStatus[focus.status]) : ''}</small>` : '') + planParts(plans, (plan) => {
      const quantity = numeric(plan.quantity);
      const recheck = planRecheck(plan);
      const current = entry.dataset.readiness === 'READY' && plan.phase === 'NOW' && quantity > 0 && plan.status === 'CONDITIONAL' && !recheck;
      const state = current ? '검토 가능 · 주문 전 최종 확인' : plan.phase === 'OBSERVE' ? '현재 주문 없음' : recheck ? '현재 주문 없음 · 최신 자료 재확인' : !Number.isFinite(quantity) ? '현재 주문 없음 · 수량 산정 보류' : quantity === 0 ? '현재 주문 없음 · 수량·배정 재검토' : '조건 충족 전 주문 없음';
      const reasons = recheck ? '' : fullConditions(plan.reasons);
      const trigger = fullConditions(plan.condition, plan.trigger_conditions);
      const issue = !recheck && Array.isArray(plan.reasons) ? plan.reasons[0] : '';
      return '<span class="plan-status">' + esc(state) + '</span>' + (issue ? '<small>' + esc(issue) + '</small>' : '') + (trigger || reasons ? '<details class="plan-details" data-plan-id="' + esc(plan.id || ticker + ':' + plan.phase) + '"><summary>' + (recheck ? '분석 당시 발동 조건 참고' : '발동 조건·산출 근거 전체 보기') + '</summary>' + (trigger ? '<span class="plan-condition">' + esc(trigger) + '</span>' : '') + (reasons ? '<small>' + esc(reasons) + '</small>' : '') + (plan.valid_until ? '<small>기한 ' + esc(dateTime(plan.valid_until)) + '</small>' : '') + '</details>' : '');
    });
    return `<tr data-ticker="${esc(ticker)}"><td class="plan-symbol" data-label="종목"><button type="button" class="summary-detail" data-detail-target="${esc(entry.id)}" aria-label="${esc(entry.dataset.name)} 전략 조건·위험 상세 보기">${esc(entry.dataset.name)}</button><small>${esc(ticker)} · ${esc(roleLabel(entry.dataset.group))}</small><small>입력 시세 ${esc(inputPrice)}${panelCurrency(item) === 'USD' ? ' USD' : '원'}</small></td><td class="plan-action" data-label="전략"><span class="summary-direction" data-direction="${esc(entry.dataset.direction)}">${esc(direction)}</span><small>${esc(readiness)}</small>${todayCard ? `<small class="oc-today-line">${rowBlocked || todayCard.execution_blocked === true ? `오늘 할 일 · ${esc('현재 주문 없음 · 장중 조건 재확인')}` : `오늘 할 일 · ${esc(todayCard.today_action || '없음')} · ${esc(todayCard.status || '-')}`}</small>` : ''}</td><td class="plan-quantity" data-label="검토 수량">${quantities}</td><td class="plan-price" data-label="가격 범위·기준">${prices}</td><td class="plan-amount" data-label="예상 금액">${amounts}</td><td class="plan-check" data-label="발동 조건·현재 상태">${conditions}</td></tr>`;
  }
  function panelCurrency(item) { return String(item.market || '').toUpperCase() === 'US' ? 'USD' : 'KRW'; }
  function applyView(panel) {
    const view = views[panel.dataset.market];
    const entries = [...panel.querySelectorAll('.action-card')];
    const ordered = [...entries].sort((a, b) => {
      if (view.sort === 'name') return a.dataset.search.localeCompare(b.dataset.search, 'ko');
      if (view.sort === 'change') {
        const left = numeric(a.dataset.change), right = numeric(b.dataset.change);
        if (!Number.isFinite(left)) return Number.isFinite(right) ? 1 : 0;
        if (!Number.isFinite(right)) return -1;
        return right - left;
      }
      return Number(a.dataset.order) - Number(b.dataset.order);
    });
    const container = panel.querySelector('.cards');
    if (ordered.some((entry, index) => entry !== entries[index])) container.append(...ordered);
    const terms = view.search.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const entry of entries) {
      const inGroup = view.group === 'ALL' || (view.group === 'TOP' ? entry.dataset.top === 'true' : entry.dataset.group === view.group);
      entry.hidden = !inGroup || (view.direction !== 'all' && entry.dataset.direction !== view.direction) || !terms.every((term) => entry.dataset.search.includes(term));
      if (!entry.hidden) visible += 1;
    }
    panel.querySelectorAll('[data-group-target]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.groupTarget === view.group)));
    panel.querySelectorAll('[data-direction-target]').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.directionTarget === view.direction)));
    panel.querySelector('.result-count').textContent = entries.length + '개 중 ' + visible + '개 표시 · ' + directionLabels[view.direction];
    panel.querySelector('.strategy-summary h3').textContent = view.direction === 'all' && view.group === 'ALL' && !view.search ? '전체 전략 한눈에' : directionLabels[view.direction] + ' · ' + visible + '종목';
    panel.querySelector('.filter-empty').hidden = visible > 0 || entries.length === 0;
    const scroll = panel.querySelector('.summary-scroll');
    const scrollTop = scroll.scrollTop;
    const openPlans = new Set([...scroll.querySelectorAll('.plan-details[open]')].map((detail) => detail.dataset.planId));
    const focusedPlan = document.activeElement?.closest('.plan-details')?.dataset.planId;
    panel.querySelector('.strategy-summary tbody').innerHTML = ordered.filter((entry) => !entry.hidden).map((entry) => tradeSummaryRow(entry, currentPayload.markets[panel.dataset.market] || {})).join('');
    panel.querySelectorAll('.plan-details').forEach((detail) => {
      detail.open = openPlans.has(detail.dataset.planId);
      if (detail.dataset.planId === focusedPlan) detail.querySelector('summary').focus({preventScroll: true});
    });
    scroll.scrollTop = scrollTop;
    scroll.hidden = visible === 0;
  }
  function updateCards(panel, item) {
    const rows = Array.isArray(item.rows) ? item.rows : [];
    const ranked = [...rows].sort((a, b) => rowPriority(b, workStrategy(item, b.ticker)) - rowPriority(a, workStrategy(item, a.ticker)));
    const topTickers = new Set(ranked.slice(0, Math.min(3, ranked.length)).map((row) => tickerKeys(row.ticker)[0]));
    const opened = new Set();
    panel.querySelectorAll('.action-card').forEach((entry) => entry.querySelectorAll('details').forEach((detail, index) => {
      if (detail.open) opened.add(entry.dataset.ticker + ':' + index);
    }));
    const active = document.activeElement;
    const focusedDirection = active && active.dataset.directionTarget;
    const focusedDetail = active && active.dataset.detailTarget;
    const focusedCard = active && active.closest('.action-card');
    const focusedIndex = focusedCard ? [...focusedCard.querySelectorAll('summary, a, button')].indexOf(active) : -1;
    const focusedTicker = focusedCard && focusedCard.dataset.ticker;
    const health = marketHealth(item, rows);
    panel.querySelector('.market-health').className = 'health market-health health-' + health.className;
    panel.querySelector('.market-health').textContent = health.label;
    const sizingBlocked = planBlocked(item);
    panel.querySelector('.execution-warning').hidden = !sizingBlocked;
    const reportWarning = panel.querySelector('.report-snapshot-warning');
    if (reportWarning) reportWarning.hidden = !sizingBlocked;
    panel.querySelector('.plan-method').hidden = sizingBlocked;
    panel.querySelector('.overview-container').innerHTML = marketOverview(rows, item);
    panel.querySelector('.first-screen-container').innerHTML = firstScreenBlock(item.account_first_screen);
    panel.querySelector('.journal-container').innerHTML = tradeJournalBlock(item.trade_journal);
    panel.querySelector('.funded-container').innerHTML = fundedRebalance(item);
    panel.querySelector('.order-summary-container').innerHTML = orderCardSummary(item.order_card_summary, sizingBlocked);
    panel.querySelector('.plan-overview-container').innerHTML = sizingBlocked ? '' : planOverview(item.trade_plan);
    panel.querySelector('.cards').innerHTML = ranked.map((row) => card(row, item, topTickers, panel.dataset.market)).join('') || '<p class="empty">' + esc(health.empty || '현재 표시할 전략 데이터가 없습니다.') + '</p>';
    const counts = {TOP: topTickers.size, ALL: rows.length};
    panel.querySelectorAll('.action-card').forEach((entry, index) => {
      entry.dataset.order = String(index);
      counts[entry.dataset.group] = (counts[entry.dataset.group] || 0) + 1;
      entry.querySelectorAll('details').forEach((detail, detailIndex) => { detail.open = opened.has(entry.dataset.ticker + ':' + detailIndex); });
    });
    panel.querySelectorAll('[data-group-target]').forEach((button) => {
      button.textContent = button.dataset.label + ' ' + (counts[button.dataset.groupTarget] || 0);
    });
    applyView(panel);
    if (focusedDirection) [...panel.querySelectorAll('[data-direction-target]')].find((node) => node.dataset.directionTarget === focusedDirection)?.focus({preventScroll: true});
    if (focusedDetail) [...panel.querySelectorAll('[data-detail-target]')].find((node) => node.dataset.detailTarget === focusedDetail)?.focus({preventScroll: true});
    if (focusedTicker && focusedIndex >= 0) {
      const entry = [...panel.querySelectorAll('.action-card')].find((node) => node.dataset.ticker === focusedTicker);
      if (entry && !entry.hidden) entry.querySelectorAll('summary, a, button')[focusedIndex]?.focus({preventScroll: true});
    }
  }
  function mountMarket(panel) {
    if (panel.dataset.mounted) return;
    const market = panel.dataset.market;
    const item = currentPayload.markets[market] || {};
    const view = views[market];
    const sourceLabel = item.integrated_report
      ? item.integrated_report.analysis_only === true ? 'Work 분석 결합 · 현재 실행 우선' : '현재 Work 종합 완료'
      : item.reference_report ? '기본 전략 · 분석 시점 Work 참고' : '기본 전략';
    const receipt = item.freshness_receipt || {};
    panel.innerHTML = '<div class="market-head"><div><p class="eyebrow">' + market.toUpperCase() + ' STRATEGY</p><h2>' + market.toUpperCase() + ' 투자 액션</h2></div><div><span class="health health-neutral">' + sourceLabel + '</span><span class="health market-health"></span></div></div>'
      + '<div class="first-screen-container"></div>'
      + '<p class="snapshot-clock">입력 시세 기준 ' + esc(dateTime(receipt.market_data_oldest_at)) + ' · 입력 계좌 기준 ' + esc(dateTime(receipt.account_as_of)) + '</p>'
      + attemptStatus(item)
      + '<p class="expiry-warning execution-warning" role="status" hidden><strong>장중 적용 보류</strong> · 최신 전체 분석, 시세, 계좌가 확인될 때까지 매매 가격·수량·예상 금액 표시를 보류합니다. 아래 전략과 발동 조건은 분석 당시 참고 자료입니다.</p>'
      + '<details class="source-disclosure"><summary>분석 기준일·갱신 실행 상세</summary>'
      + '<div class="source-meta"><span>일봉 가격 기준일 ' + esc(receipt.analysis_trade_date_oldest || '미확인') + '</span><span>자료 갱신 실행 ' + esc(dateTime(item.started_at)) + '</span><span>실행 ID ' + esc(item.run_id || '-') + '</span></div></details><div class="overview-container"></div>'
      + '<div class="strategy-toolbar"><label for="search-' + market + '">종목 검색<input id="search-' + market + '" type="search" maxlength="100" placeholder="종목명 · 티커 · 업종" value="' + esc(view.search) + '" autocomplete="off" aria-controls="cards-' + market + '"></label>'
      + '<label for="sort-' + market + '">정렬<select id="sort-' + market + '"><option value="priority">우선순위</option><option value="name">종목명순</option><option value="change">등락률순 ↓</option></select></label></div>'
      + '<nav class="strategy-filters" aria-label="종목 유형">' + groups.map((group, index) => '<button type="button" data-group-target="' + group + '" data-label="' + ['핵심','보유','관심','신규','전체'][index] + '" aria-pressed="false"></button>').join('') + '</nav>'
      + '<p class="result-count" role="status" aria-live="polite" aria-atomic="true"></p>'
      + '<div class="funded-container"></div>'
      + '<div class="order-summary-container"></div>'
      + '<section class="strategy-summary" id="summary-' + market + '" tabindex="-1"><h3>전체 전략 한눈에</h3><p class="readiness-note">종목명을 누르면 상세 근거가 열립니다.</p><p class="plan-source-note">' + esc((item.trade_plan || {}).account_asof ? '수량 기준 계좌 ' + dateTime(item.trade_plan.account_asof) : '수량 기준 계좌 확인 불가') + ' · KR 원화 / US 달러</p><div class="plan-overview-container"></div><details class="plan-method"><summary>수량·비용 계산 기준</summary><p>' + esc(fullConditions((item.trade_plan || {}).assumptions) || '정수 수량과 수수료를 반영한 검토안입니다.') + '</p><p>조건부 계획은 현재 주문과 구분합니다. 여러 계획은 동시에 실행하는 주문 묶음이 아닙니다. 매도 예정 대금을 미리 매수 예산으로 쓰지 않으며, 종목별 상세 근거와 현재 상태를 함께 확인하세요.</p></details><div class="filter-empty" hidden><p>검색 조건에 맞는 종목이 없습니다.</p><button type="button" class="reset-filters">검색·필터 초기화</button></div><div class="summary-scroll" role="region" aria-label="종목별 매매 전략표 · 스크롤하여 전체 보기" tabindex="0"><table><thead><tr><th scope="col">종목</th><th scope="col">전략</th><th scope="col">검토 수량</th><th scope="col">가격 범위·기준</th><th scope="col">예상 금액</th><th scope="col">발동 조건·현재 상태</th></tr></thead><tbody></tbody></table></div></section>'
      + '<div class="cards" id="cards-' + market + '"></div><div class="journal-container"></div>' + integratedReport(item) + integratedReport(item, 'reference_report');
    const search = panel.querySelector('input');
    const sort = panel.querySelector('select');
    sort.value = view.sort;
    const update = () => { applyView(panel); syncUrl(); };
    panel.addEventListener('click', (event) => {
      const direction = event.target.closest('[data-direction-target]');
      if (direction) {
        view.direction = direction.dataset.directionTarget === view.direction ? 'all' : direction.dataset.directionTarget;
        view.group = 'ALL'; view.search = ''; search.value = ''; update();
        const summary = panel.querySelector('.strategy-summary');
        summary.scrollIntoView({block: 'start'}); summary.focus({preventScroll: true});
      }
      const detail = event.target.closest('[data-detail-target]');
      if (detail) {
        const card = document.getElementById(detail.dataset.detailTarget);
        if (card && !card.hidden) { card.scrollIntoView({block: 'start'}); card.focus({preventScroll: true}); }
      }
      if (event.target.closest('.back-to-overview')) {
        const summary = panel.querySelector('.strategy-summary');
        summary.scrollIntoView({block: 'start'}); summary.focus({preventScroll: true});
      }
    });
    search.addEventListener('input', () => {
      view.search = search.value;
      if (view.search.trim() && view.group === 'TOP') view.group = 'ALL';
      update();
    });
    sort.addEventListener('change', () => { view.sort = sort.value; update(); });
    panel.querySelectorAll('[data-group-target]').forEach((button) => button.addEventListener('click', () => { view.group = button.dataset.groupTarget; update(); }));
    panel.querySelector('.reset-filters').addEventListener('click', () => {
      view.group = 'ALL'; view.direction = 'all'; view.search = ''; view.sort = 'priority'; search.value = ''; sort.value = 'priority'; update(); search.focus();
    });
    if (view.search.trim() && view.group === 'TOP') view.group = 'ALL';
    panel.dataset.mounted = 'true';
    updateCards(panel, item);
    panel.querySelectorAll('.integrated-report').forEach(report => window.TradingAgentsReader?.enhance(report));
  }
  function selectMarket(market) {
    selectedMarket = market;
    tabs.querySelectorAll('button').forEach((button) => button.setAttribute('aria-pressed', String(button.dataset.target === market)));
    root.querySelectorAll('[data-market]').forEach((panel) => {
      panel.hidden = panel.dataset.market !== market;
      if (!panel.hidden) mountMarket(panel);
    });
    syncUrl();
  }
  function scheduleExpiry() {
    clearTimeout(expiryTimer);
    const now = Date.now();
    const deadlines = Object.values(currentPayload.markets).flatMap((item) => [
      marketDataDeadline(item),
      planAccountDeadline(item),
      ...(item.rows || []).map((row) => sourceTime((row.quality || {}).row_valid_until)),
      ...(Array.isArray(item.trade_plan?.rows) ? item.trade_plan.rows : []).map((plan) => sourceTime(plan?.valid_until)),
    ]).filter((deadline) => Number.isFinite(deadline) && deadline > now);
    if (deadlines.length) expiryTimer = setTimeout(refreshExpiry, Math.min(2147483647, Math.max(50, Math.min(...deadlines) - now + 50)));
  }
  function refreshExpiry() {
    if (!currentPayload) return;
    root.querySelectorAll('[data-mounted]').forEach((panel) => updateCards(panel, currentPayload.markets[panel.dataset.market] || {}));
    scheduleExpiry();
  }
  function render(payload) {
    if (requestedRun && String((payload.markets[requestedMarket] || {}).run_id || '') !== requestedRun) {
      throw new Error('Telegram 링크의 분석 실행 ID와 현재 투자 대시보드 실행 ID가 일치하지 않습니다. 최신 알림을 사용하세요.');
    }
    currentPayload = payload;
    tabs.hidden = false;
    tabs.innerHTML = ['kr', 'us'].map((market) => '<button type="button" data-target="' + market + '" aria-pressed="false">' + market.toUpperCase() + '</button>').join('');
    root.innerHTML = ['kr', 'us'].map((market) => '<section class="market-panel" data-market="' + market + '" hidden></section>').join('');
    tabs.querySelectorAll('button').forEach((button) => button.addEventListener('click', () => selectMarket(button.dataset.target)));
    selectMarket(selectedMarket);
    status.textContent = '페이지 생성 ' + dateTime(payload.generated_at) + ' · 게시 시각은 원분석·시세·계좌의 갱신 시각이 아닙니다.';
    scheduleExpiry();
  }
  async function start() {
    if (loading) return;
    loading = true;
    refreshButton.disabled = true;
    root.setAttribute('aria-busy', 'true');
    status.classList.remove('error');
    status.textContent = '최신 전략 데이터를 확인하고 있습니다.';
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch(document.body.dataset.strategyUrl || 'strategy.json', {cache: 'no-store', credentials: 'omit', signal: controller.signal});
      if (!response.ok) throw new Error('통합 투자 전략이 아직 게시되지 않았습니다.');
      const payload = await response.json();
      if (payload.schema !== 'tradingagents.mobile-strategy/v1' || !payload.markets || typeof payload.markets !== 'object' || Array.isArray(payload.markets)
          || Object.values(payload.markets).some((item) => !item || typeof item !== 'object' || Array.isArray(item)
            || (item.rows != null && (!Array.isArray(item.rows) || item.rows.some((row) => !row || typeof row !== 'object' || Array.isArray(row)))))) {
        throw new Error('통합 전략 데이터 형식이 올바르지 않습니다.');
      }
      const previousPayload = currentPayload;
      try {
        render(payload);
      } catch (error) {
        // Keep the last known snapshot if nested report data cannot render.
        if (previousPayload) render(previousPayload);
        else { currentPayload = undefined; tabs.hidden = true; root.replaceChildren(); }
        throw error;
      }
    } catch (error) {
      status.classList.add('error');
      status.textContent = (error.name === 'AbortError' ? '데이터 연결 시간이 초과되었습니다.' : error.message || '통합 투자 전략을 열 수 없습니다.')
        + (currentPayload ? ' 이전에 받은 데이터를 표시 중입니다.' : '') + ' 새로고침으로 다시 시도하세요.';
    } finally {
      clearTimeout(timeout);
      loading = false;
      refreshButton.disabled = false;
      root.setAttribute('aria-busy', 'false');
    }
  }
  refreshButton.addEventListener('click', start);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshExpiry(); });
  window.addEventListener('pageshow', refreshExpiry);
  start();
})();
""".strip()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    _write_text(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def _join_url(base: str, suffix: str) -> str:
    root = str(base or "").strip().rstrip("/")
    return f"{root}/{suffix.lstrip('/')}" if root else suffix


def _llms_text(*, public_base_url: str, generated_at: str) -> str:
    base = str(public_base_url or "").strip().rstrip("/")
    links = (
        ("국내 계좌·전략 일반 텍스트 (시각 재검증)", "ai/kr/latest.txt"),
        ("미국 계좌·전략 일반 텍스트 (시각 재검증)", "ai/us/latest.txt"),
        ("공개 계좌 원문", "account/public.json"),
        ("미국 입력 신선도 감사 (JavaScript 불필요)", "work/v1/us/status.html"),
        ("국내 입력 신선도 감사 (JavaScript 불필요)", "work/v1/kr/status.html"),
        ("PC 종합 투자 전략", "strategy.html"),
        ("모바일 종합 투자 전략", "mobile/strategy.html"),
        ("기계 판독용 KR/US 종합 전략 JSON", "mobile/strategy.json"),
        ("KR/US 공개 리서치 JSON", "mobile/public.json"),
        ("YouTube 검증 리포트와 JSON feed", "youtube/"),
        ("PRISM 리포트", "prism-telegram/"),
        ("ChatGPT Work 공개 원문", "work/"),
    )
    rendered = "\n".join(
        f"- {label}: {_join_url(base, path)}" for label, path in links
    )
    return (
        "# TradingAgents public investment research\n\n"
        "This site intentionally exposes account-identifier-free KR/US investment "
        "research for browsers, search engines, ChatGPT, and other AI agents.\n"
        f"Site build time: {generated_at}\n\n"
        "The HTML is a human-readable view of the same public JSON. `as_of` is the "
        "oldest input quote time in Work reports; the freshness receipt separately records the original research trade date, quote range and account snapshot. `generated_at`/`published_at` identify report publication. "
        "Strategy JSON trade plans and funded rebalances are point-in-time review estimates. Their prices and quantities do not authorize orders. "
        "Verify that the latest full analysis matches the completed analysis, and that the input quote, account and validity clocks are current.\n\n"
        f"{rendered}\n\n"
        "Mutable latest URLs may be cached. Resolve the public-context Git ref with a new request_id for every execution, then read manifest.json and market/latest.txt + latest.json at that immutable commit. Verify hashes and all original timestamps.\n"
        "https://api.github.com/repos/nornen0202/TradingAgents/git/ref/heads/public-context\n"
        "https://raw.githubusercontent.com/nornen0202/TradingAgents/public-context/kr/latest.txt\n"
        "https://raw.githubusercontent.com/nornen0202/TradingAgents/public-context/us/latest.txt\n"
    )


def _sitemap_xml(public_base_url: str) -> str:
    base = str(public_base_url or "").strip().rstrip("/")
    urls = (
        "",
        "strategy.html",
        "mobile/",
        "mobile/strategy.html",
        "youtube/",
        "prism-telegram/",
        "work/",
    )
    entries = "\n".join(
        f"  <url><loc>{html.escape(_join_url(base, suffix))}</loc></url>"
        for suffix in urls
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n"
        "</urlset>\n"
    )


def _escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def _css_token(value: Any) -> str:
    return "".join(character.lower() if character.isalnum() else "_" for character in str(value or "missing")).strip("_") or "missing"


def _source_health_label(value: Any) -> str:
    return {
        "OK": "데이터 수집 완료",
        "DEGRADED": "일부 데이터 재확인",
        "STALE": "주문 전 실시간 재확인",
        "FAILED": "데이터 확인 필요",
        "MISSING": "데이터 확인 필요",
    }.get(str(value or "MISSING").strip().upper(), "데이터 확인 필요")


def _fmt_price(value: Any) -> str:
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return "-"


def _fmt_ratio(value: Any) -> str:
    try:
        return f"{float(value):.2f}배"
    except (TypeError, ValueError):
        return "-"
