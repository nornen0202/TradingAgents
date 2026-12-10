"""Deterministic trade journal and three-returns comparison for the private page (M4).

Privacy: the strategy file is published as plaintext on a public site, so a
journal line never carries the real fill quantity, fill price or any amount
(they are used internally to judge plan adherence only). A line holds the date,
ticker, side, the report's own action and planned stop/target, the match
category and the adherence flags; returns are fractions (percentages).

Information for a person, never an order authorization: ``order_ready`` and
``execution_authorized`` are always False. The builder is pure. Fills, that
day's report rows and the archived performance series arrive through injected
inputs (``None`` means the source is unavailable and is shown as "미확인").
Nothing is guessed, no free text from the user is accepted (this build has no
input path), no broker or ledger is touched and no execution module is imported.

Returns shown side by side (cumulative, as published by the account
performance engine's own series, never re-implemented here):

1. actual account return  - the engine's ``chart_data.series[].account_return``
2. return had the report been followed - only when a caller injects it; the
   archived data of this build path cannot reproduce it faithfully, so it is
   "산출 불가(사유)" otherwise
3. the same capital in the index benchmark - the engine's benchmark series

"내 재량이 더한 값" = (1) - (2); "보고서가 더한 값" = (2) - (3). Either is
"미확인" while (2) is unavailable.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from datetime import date, datetime, timedelta
import json
from math import isfinite
from pathlib import Path
import re
from typing import Any
from zoneinfo import ZoneInfo

SCHEMA = "tradingagents.trade-journal/v1"
UNKNOWN = "미확인"
DISCLAIMER_KO = "참고용 기록이며 주문 승인이나 주문 가능 상태가 아닙니다. 일지는 보관된 체결과 그날 보고서를 대조한 결과일 뿐 투자 조언이 아닙니다."
FILLS_UNAVAILABLE_KO = "검증된 비공개 체결(fill) 보관본이 없어 일지를 만들지 않았습니다. 체결은 계좌 성과 엔진이 실행 중 이미 조회한 내역만 비공개로 보관되며, 보관본이 없거나 조회가 일부 실패한 실행은 사용하지 않습니다."
FOLLOWED_UNAVAILABLE_KO = "보고서 권고를 그대로 따랐을 때의 일별 가격 경로와 체결 가정이 보관된 자료에 없어 산출 불가"
WITHHELD_PUBLISH_KO = "미확인(비공개 설정)"
WITHHELD_RECONCILIATION_KO = "미확인(대사 미검증)"
_RECONCILED = {"OK", "WARNING"}
MAX_DAILY_ROWS = 60
MAX_JOURNAL_ROWS = 200
MAX_RATIONALE = 140

_ZONES = {"KR": ZoneInfo("Asia/Seoul"), "US": ZoneInfo("America/New_York")}
_BUY_CODES = {"BUY_NOW", "BUY_ON_CONFIRMATION"}
_SELL_CODES = {"SELL", "REDUCE"}
_NEUTRAL_CODES = {"HOLD", "WAIT_CLOSE", "WAIT", "DATA_CHECK"}
# SUPPORT is an entry/support zone, not a stop: only these levels count as a planned stop.
_STOP_TYPES = {"INVALIDATION", "STOP_LOSS"}
PLAN_LOOKBACK_DAYS = 7
_ACTION_KO = {
    "BUY_NOW": "매수", "BUY_ON_CONFIRMATION": "확인 후 매수", "SELL": "매도", "REDUCE": "비중 축소", "HOLD": "보유",
    "WAIT_CLOSE": "종가 확인 대기", "WAIT": "대기", "AVOID": "회피", "DATA_CHECK": "자료 재확인",
}
MATCH_LABELS = {
    "FOLLOWED": "권고대로",
    "OPPOSITE": "권고와 반대",
    "NEUTRAL": "관망·대기 권고",
    "NOT_IN_REPORT": "보고서에 없음",
    "REPORT_UNAVAILABLE": UNKNOWN,
}
_SIDES = {"BUY": "BUY", "B": "BUY", "매수": "BUY", "SELL": "SELL", "S": "SELL", "매도": "SELL"}
_MAX_JSON_BYTES = 8 * 1024 * 1024
_RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,159}")


# ---------------------------------------------------------------------------
# helpers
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


def _day(value: Any) -> date | None:
    text = str(value or "").strip()
    try:
        return date.fromisoformat(text[:10]) if len(text) >= 10 and (len(text) == 10 or text[10] in "T ") else None
    except ValueError:
        return None


def _instant(value: Any) -> datetime | None:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return result if result.tzinfo is not None else None


def _round(value: float | None, digits: int = 6) -> float | None:
    return None if value is None else round(value, digits)


def _local_today(market: str, now: datetime) -> date:
    return now.astimezone(_ZONES.get(market, ZoneInfo("Asia/Seoul"))).date()


# ---------------------------------------------------------------------------
# report row facts
# ---------------------------------------------------------------------------


def _levels(thesis: Mapping[str, Any]) -> list[dict[str, Any]]:
    levels = _mapping(thesis.get("execution_levels")).get("levels")
    return [level for level in levels if isinstance(level, dict)] if isinstance(levels, list) else []


def _level_type(level: Mapping[str, Any]) -> str:
    return str(level.get("level_type") or "").strip().upper().replace(" ", "_")


def planned_levels(row: Mapping[str, Any], currency: str, reference: float | None = None) -> dict[str, float | None]:
    """Planned stop and first target of a report row.

    Stop = highest structured STOP_LOSS/INVALIDATION price; with ``reference``
    (the entry price) only stops strictly below it count. Target = lowest
    structured profit target; with ``reference`` only targets above it count.
    """

    thesis = _mapping(row.get("thesis"))
    action = _mapping(row.get("portfolio_action"))
    stops: list[float] = []
    targets: list[float] = []
    risk_levels = [lv for lv in (action.get("risk_action_level"), thesis.get("risk_action_level")) if isinstance(lv, dict)]
    for level in _levels(thesis) + risk_levels:
        if str(level.get("currency") or currency).upper() != currency:
            continue
        kind = _level_type(level)
        price = _pos(level.get("price")) or _pos(level.get("low")) or _pos(level.get("high"))
        if price is None:
            continue
        if kind in _STOP_TYPES:
            stops.append(price)
        elif kind == "TAKE_PROFIT":
            targets.append(price)
    for plan in (action.get("profit_taking_plan"), thesis.get("profit_taking_plan")):
        if isinstance(plan, dict) and plan.get("enabled") is True:
            targets.extend(p for p in (_pos(plan.get("stage_1_price")), _pos(plan.get("stage_2_price"))) if p is not None)
    if reference is not None:
        stops = [price for price in stops if price < reference]
        targets = [price for price in targets if price > reference]
    return {"stop": max(stops) if stops else None, "target": min(targets) if targets else None}


def _rationale(row: Mapping[str, Any]) -> str:
    """The report's own one-line rationale for the ticker; never user text."""

    value = _mapping(row.get("thesis")).get("rationale")
    if isinstance(value, list):
        value = next((item for item in value if isinstance(item, str) and item.strip()), None)
    if not isinstance(value, str) or not value.strip():
        return UNKNOWN
    line = re.split(r"(?<=[.!?。])\s|\n", value.strip(), maxsplit=1)[0].strip()
    return line if len(line) <= MAX_RATIONALE else line[: MAX_RATIONALE - 1] + "…"


def _report_direction(row: Mapping[str, Any]) -> tuple[str, str | None]:
    """(direction, strategy_code): BUY / SELL / AVOID / NEUTRAL / UNKNOWN."""

    code = str(row.get("strategy_code") or "").strip().upper()
    if code in _BUY_CODES:
        return "BUY", code
    if code in _SELL_CODES:
        return "SELL", code
    if code == "AVOID":
        return "AVOID", code
    if code in _NEUTRAL_CODES:
        return "NEUTRAL", code
    return "UNKNOWN", code or None


# ---------------------------------------------------------------------------
# fills
# ---------------------------------------------------------------------------


def normalize_fills(fills: Iterable[Any], *, market: str, now: datetime) -> dict[str, Any]:
    """Validate injected fills; malformed rows and fills after ``now`` never count."""

    accepted: list[dict[str, Any]] = []
    rejected = Counter()
    seen_ids: set[str] = set()
    for index, raw in enumerate(fills):
        row = _mapping(raw)
        side = _SIDES.get(str(row.get("side") or "").strip().upper()) or _SIDES.get(str(row.get("side") or "").strip())
        day = _day(row.get("date") or row.get("executed_at"))
        ticker = str(row.get("ticker") or "").strip()
        quantity, price = _pos(row.get("quantity")), _pos(row.get("price"))
        row_market = str(row.get("market") or market).upper()
        if not row or side is None or day is None or not ticker or quantity is None or price is None or row_market != market:
            rejected["malformed"] += 1
            continue
        executed = _instant(row.get("executed_at")) if row.get("executed_at") else None
        if day > _local_today(market, now) or (executed is not None and executed > now):
            rejected["future"] += 1
            continue
        fill_id = str(row.get("fill_id") or "").strip()
        if fill_id:
            if fill_id in seen_ids:
                rejected["duplicate"] += 1
                continue
            seen_ids.add(fill_id)
        accepted.append({"date": day, "ticker": ticker, "side": side, "quantity": quantity, "price": price, "executed_at": executed, "index": index})
    # Within a day: by execution time when present (untimed fills first), then input order, so a sell
    # is never priced against a later buy of the same day.
    accepted.sort(key=lambda f: (f["date"], f["executed_at"].timestamp() if f["executed_at"] else float("-inf"), f["index"]))
    for item in accepted:
        item.pop("executed_at"), item.pop("index")
    return {"fills": accepted, "rejected": dict(rejected)}


def _match(fill: Mapping[str, Any], row: Mapping[str, Any] | None, rows_known: bool) -> tuple[str, str | None]:
    if not rows_known:
        return "REPORT_UNAVAILABLE", None
    if row is None:
        return "NOT_IN_REPORT", None
    direction, code = _report_direction(row)
    side = fill["side"]
    if direction == "UNKNOWN":
        return "REPORT_UNAVAILABLE", code
    if direction == "NEUTRAL":
        return "NEUTRAL", code
    if (side == "BUY" and direction == "BUY") or (side == "SELL" and direction in {"SELL", "AVOID"}):
        return "FOLLOWED", code
    return "OPPOSITE", code


def _buy_adherence(fill: Mapping[str, Any], levels: Mapping[str, float | None], plan: Mapping[str, Any] | None, held: bool) -> dict[str, Any]:
    price = fill["price"]
    prior_stop = _mapping(plan).get("stop") if held else None
    if prior_stop is not None and price <= prior_stop:
        stop_state = {"status": "NOT_HONOURED", "text_ko": "계획 손절가 이하에서 추가 매수 (손절 미준수 가능)"}
    elif levels.get("stop") is not None:
        stop_state = {"status": "OK", "text_ko": "계획 손절가 위에서 매수"}
    else:
        stop_state = {"status": "UNKNOWN", "text_ko": f"계획 손절가 {UNKNOWN}"}
    return {"stop": stop_state, "profit_taking": {"status": "NOT_APPLICABLE", "text_ko": "매도 체결이 아님"}}


def _sell_adherence(fill: Mapping[str, Any], plan: Mapping[str, Any] | None, cost: float | None, direction: str | None) -> dict[str, Any]:
    """Judge a sell against the plan in force when the position was bought, never a later revision."""

    price = fill["price"]
    stop, target = _mapping(plan).get("stop"), _mapping(plan).get("target")
    if plan is None or stop is None:
        stop_state = {"status": "UNKNOWN", "text_ko": f"매수 시점 계획 손절가 {UNKNOWN}"}
    elif price < stop:
        stop_state = {"status": "NOT_HONOURED", "text_ko": "계획 손절가보다 낮은 가격에 청산 (손절 지연 또는 갭 하락 가능)"}
    else:
        stop_state = {"status": "OK", "text_ko": "계획 손절가 이탈 없이 청산"}
    if plan is None or target is None or cost is None:
        why = f"매수 시점 계획 목표가 {UNKNOWN}" if plan is None or target is None else f"취득가 {UNKNOWN}"
        profit_state = {"status": "UNKNOWN", "text_ko": why}
    elif price > cost and price < target and direction not in {"SELL", "AVOID"}:
        profit_state = {"status": "EARLY", "text_ko": "목표가 도달 전 이익 실현 (조기 익절 가능)"}
    else:
        profit_state = {"status": "NOT_EARLY", "text_ko": "조기 익절 아님"}
    return {"stop": stop_state, "profit_taking": profit_state}


# ---------------------------------------------------------------------------
# returns
# ---------------------------------------------------------------------------


def _day_change(previous: float | None, current: float | None) -> float | None:
    if previous is None or current is None or previous <= -1:
        return None
    return (1 + current) / (1 + previous) - 1


def build_three_returns(
    performance: Mapping[str, Any] | None,
    *,
    market: str,
    now: datetime,
    followed_returns: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Per-day comparison from the engine's archived chart series (reused, not recomputed).

    The series is account data: it is only used when its reconciliation status is
    verified (OK/WARNING), mirroring the site's rule of hiding unreconciled performance.
    """

    withheld = None
    if performance is not None and str(_mapping(_mapping(performance).get("reconciliation")).get("reconciliation_status") or "").upper() not in _RECONCILED:
        withheld = WITHHELD_RECONCILIATION_KO
    if withheld:
        performance = None
    chart = _mapping(_mapping(performance).get("chart_data"))
    series = [item for item in chart.get("series") or [] if isinstance(item, dict)]
    benchmarks = [str(name) for name in chart.get("benchmarks") or [] if isinstance(name, str)]
    today = _local_today(market, now)
    days = []
    for item in series:
        day = _day(item.get("date"))
        if day is not None and day <= today:
            days.append((day, item))
    days.sort(key=lambda pair: pair[0])
    result: dict[str, Any] = {
        "basis_ko": str(chart.get("title") or UNKNOWN),
        "benchmark": None,
        "followed_status": "산출 불가",
        "followed_reason_ko": FOLLOWED_UNAVAILABLE_KO,
        "rows": [],
        "status": "UNAVAILABLE" if not days else "OK",
    }
    if not days:
        result["reason_ko"] = withheld or "보관된 계좌 성과 수익률 시계열이 없거나 해석할 수 없습니다."
        if withheld:
            result["status"] = "WITHHELD"
        return result
    benchmark = next((name for name in benchmarks if any(_num(item.get(name)) is not None for _, item in days)), None)
    result["benchmark"] = benchmark
    injected = _mapping(followed_returns)
    if injected:
        result.update(followed_status="확인", followed_reason_ko=None)
    previous_actual = previous_bench = previous_followed = None
    rows = []
    for day, item in days:
        actual = _num(item.get("account_return"))
        bench = _num(item.get(benchmark)) if benchmark else None
        followed = _num(injected.get(day.isoformat())) if injected else None
        gap_discretion = actual - followed if actual is not None and followed is not None else None
        gap_report = followed - bench if followed is not None and bench is not None else None
        rows.append({
            "date": day.isoformat(),
            "actual_return": _round(actual),
            "followed_return": _round(followed),
            "benchmark_return": _round(bench),
            "actual_day_return": _round(_day_change(previous_actual, actual)),
            "benchmark_day_return": _round(_day_change(previous_bench, bench)),
            "followed_day_return": _round(_day_change(previous_followed, followed)),
            "gap_discretion": _round(gap_discretion),
            "gap_report": _round(gap_report),
            "excess_vs_benchmark": _round(actual - bench if actual is not None and bench is not None else None),
        })
        previous_actual, previous_bench, previous_followed = actual, bench, followed
    result["rows"] = rows[-MAX_DAILY_ROWS:]
    return result


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------


def build_trade_journal(
    *,
    market: str,
    now: datetime,
    fills: Iterable[Any] | None,
    report_rows_for: Callable[[str, date], list[Any] | None] | None = None,
    performance: Mapping[str, Any] | None = None,
    followed_returns: Mapping[str, Any] | None = None,
    publish_to_site: bool | None = None,
) -> dict[str, Any]:
    """Return the private journal block for one market.

    ``publish_to_site`` mirrors the run manifest's account-performance publish
    switch. The strategy file is a published plaintext file, so unless it is
    exactly ``True`` neither the account return series nor any fill is used and
    everything is shown as 미확인(비공개 설정).

    ``fills`` are the real archived account fills (dicts with date, ticker, side,
    quantity, price); ``None`` means no archive is available. ``report_rows_for``
    maps (market, day) to that day's report rows (``None`` when unknown).
    """

    market = str(market).upper()
    if market not in _ZONES:
        raise ValueError("market must be KR or US")
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    currency = "USD" if market == "US" else "KRW"
    allowed = publish_to_site is True
    returns = build_three_returns(performance if allowed else None, market=market, now=now, followed_returns=followed_returns if allowed else None)
    if not allowed:
        returns["reason_ko"] = WITHHELD_PUBLISH_KO
        returns["status"] = "WITHHELD"
    block: dict[str, Any] = {
        "schema": SCHEMA,
        "title_ko": "매매 일지와 세 수익률",
        "market": market,
        "information_only": True,
        "order_ready": False,
        "execution_authorized": False,
        "disclaimer_ko": DISCLAIMER_KO,
        "calculated_at": now.isoformat(),
        "returns": returns,
        "fills_status": UNKNOWN,
        "fills_reason_ko": None,
        "journal": [],
        "journal_truncated": False,
        "summary": {"fill_count": 0, "matches": {}, "stop_not_honoured": 0, "early_profit_taking": 0, "rejected": {}},
    }
    if not allowed:
        block["fills_reason_ko"] = WITHHELD_PUBLISH_KO
        block["status"] = "UNAVAILABLE"
        return block
    if fills is None:
        block["fills_reason_ko"] = FILLS_UNAVAILABLE_KO
        block["status"] = "PARTIAL" if returns["status"] == "OK" else "UNAVAILABLE"
        return block
    normalized = normalize_fills(fills, market=market, now=now)
    block["summary"]["rejected"] = normalized["rejected"]
    block["fills_status"] = "확인" if normalized["fills"] else "체결 없음"
    cache: dict[date, dict[str, Any] | None] = {}

    def rows_for(day: date) -> dict[str, Any] | None:
        if day not in cache:
            try:
                rows = report_rows_for(market, day) if report_rows_for else None
            except Exception:
                rows = None
            cache[day] = ({_identity(r.get("ticker")): r for r in rows if isinstance(r, dict)} if isinstance(rows, list) else None)
        return cache[day]

    def plan_row_for(day: date, identity: str) -> dict[str, Any] | None:
        """The report row in force on ``day``: that day's, else the latest earlier one (bounded look-back)."""

        for back in range(PLAN_LOOKBACK_DAYS + 1):
            mapping = rows_for(day - timedelta(days=back))
            if mapping is not None and identity in mapping:
                return mapping[identity]
        return None

    lines = []
    positions: dict[str, dict[str, Any]] = {}  # identity -> quantity, cost, plan in force since the buy
    matches = Counter()
    for fill in normalized["fills"]:
        identity = _identity(fill["ticker"])
        report_rows = rows_for(fill["date"])
        row = report_rows.get(identity) if report_rows is not None else None
        code, strategy_code = _match(fill, row, report_rows is not None)
        direction = _report_direction(row)[0] if row else None
        position = positions.get(identity)
        held = position is not None and position["quantity"] > 0
        if fill["side"] == "BUY":
            plan_row = plan_row_for(fill["date"], identity)
            levels = planned_levels(plan_row, currency, reference=fill["price"]) if plan_row else {"stop": None, "target": None}
            adherence = _buy_adherence(fill, levels, position["plan"] if held else None, held)
            prior = position if held else {"quantity": 0.0, "cost": 0.0, "plan": None}
            has_plan = levels["stop"] is not None or levels["target"] is not None
            positions[identity] = {
                "quantity": prior["quantity"] + fill["quantity"],
                "cost": prior["cost"] + fill["quantity"] * fill["price"],
                "plan": dict(levels) if has_plan else prior["plan"],
            }
            shown, basis = levels, "매수일 보고서"
        else:
            plan = position["plan"] if held else None
            cost = position["cost"] / position["quantity"] if held else None
            adherence = _sell_adherence(fill, plan, cost, direction)
            shown, basis = (plan or {"stop": None, "target": None}), "매수 시점 보고서"
            if held:
                keep = max(0.0, position["quantity"] - fill["quantity"])
                if keep > 0:
                    positions[identity] = {"quantity": keep, "cost": position["cost"] * keep / position["quantity"], "plan": position["plan"]}
                else:
                    del positions[identity]
        matches[code] += 1
        lines.append({
            "date": fill["date"].isoformat(),
            "ticker": fill["ticker"],
            "display_name": str(_mapping(row).get("display_name") or fill["ticker"]),
            "side": fill["side"],
            "report": {
                "status": "확인" if report_rows is not None else UNKNOWN,
                "action_code": strategy_code,
                "action_ko": _ACTION_KO.get(strategy_code or "", UNKNOWN) if row else UNKNOWN,
                "stop_price": shown["stop"],
                "target_price": shown["target"],
                "plan_basis_ko": basis,
            },
            "match": code,
            "match_ko": MATCH_LABELS[code],
            "adherence": adherence,
            "rationale_ko": _rationale(row) if row else UNKNOWN,
        })
    block["summary"].update(
        fill_count=len(lines),
        matches=dict(matches),
        stop_not_honoured=sum(1 for line in lines if line["adherence"]["stop"]["status"] == "NOT_HONOURED"),
        early_profit_taking=sum(1 for line in lines if line["adherence"]["profit_taking"]["status"] == "EARLY"),
    )
    block["journal"] = lines[-MAX_JOURNAL_ROWS:]
    block["journal_truncated"] = len(lines) > MAX_JOURNAL_ROWS
    block["status"] = "OK" if returns["status"] == "OK" else "PARTIAL"
    return block


# ---------------------------------------------------------------------------
# archived-artifact reader (local files only)
# ---------------------------------------------------------------------------


def load_archived_performance(archive_dir: Path | str, market_payload: Mapping[str, Any], *, now: datetime) -> dict[str, Any]:
    """Read the exact run's archived ``account_performance_public.json`` (no network).

    Returns ``{"publish_to_site": bool | None, "performance": dict | None}``. The
    series is loaded only when the run manifest records
    ``portfolio.account_performance.publish_to_site`` as exactly ``True`` (the
    same switch the site honours); otherwise it is never read. The path comes
    from the manifest, must stay inside the run directory and must not have been
    generated after ``now``. Any problem yields ``performance: None``.
    """

    result: dict[str, Any] = {"publish_to_site": None, "performance": None}
    try:
        run_id = market_payload.get("run_id")
        if not isinstance(run_id, str) or not _RUN_ID.fullmatch(run_id):
            return result
        runs_root = (Path(archive_dir) / "runs").resolve()
        paths = list(runs_root.glob(f"*/{run_id}/run.json"))
        direct = runs_root / run_id / "run.json"
        if direct.is_file():
            paths.append(direct)
        if len(paths) != 1:
            return result
        manifest_path = paths[0].resolve()
        run_dir = manifest_path.parent
        if not manifest_path.is_relative_to(runs_root) or manifest_path.stat().st_size > 16 * 1024 * 1024:
            return result
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        portfolio = _mapping(_mapping(manifest).get("portfolio"))
        flag = _mapping(portfolio.get("account_performance")).get("publish_to_site")
        result["publish_to_site"] = flag if isinstance(flag, bool) else None
        if flag is not True or manifest.get("run_id") != run_id:
            return result
        artifact = _mapping(portfolio.get("artifacts")).get("account_performance_public_json")
        if not isinstance(artifact, str) or not artifact.strip():
            return result
        target = (Path(artifact) if Path(artifact).is_absolute() else run_dir / artifact).resolve()
        if not target.is_relative_to(run_dir) or target.name != "account_performance_public.json" or not target.is_file() or target.stat().st_size > _MAX_JSON_BYTES:
            return result
        payload = json.loads(target.read_text(encoding="utf-8"))
        generated = _instant(_mapping(payload).get("generated_at"))
        if isinstance(payload, dict) and generated is not None and generated <= now:
            result["performance"] = payload
        return result
    except (OSError, ValueError):
        return result


FILL_ARCHIVE_SCHEMA = "tradingagents.account-fills/v1"
FILL_ARCHIVE_FILENAME = "account_fills.json"
_FILL_ROW_KEYS = ("date", "executed_at", "market", "ticker", "side", "quantity", "price", "fill_id")


def _fill_archive_manifest_allows(run_dir: Path, market: str) -> bool:
    """The archive's own run must carry publish_to_site exactly True and the same market."""

    manifest_path = run_dir / "run.json"
    if not manifest_path.is_file() or manifest_path.stat().st_size > 16 * 1024 * 1024:
        return False
    manifest = _mapping(json.loads(manifest_path.read_text(encoding="utf-8")))
    if manifest.get("run_id") not in (None, run_dir.name):
        return False
    portfolio = _mapping(manifest.get("portfolio"))
    if _mapping(portfolio.get("account_performance")).get("publish_to_site") is not True:
        return False
    manifest_market = _mapping(manifest.get("settings")).get("market") or manifest.get("market")
    return manifest_market is None or str(manifest_market).upper() == market


def load_archived_fills(archive_dir: Path | str, market: str, *, now: datetime) -> dict[str, Any]:
    """Newest eligible private fill archive of ``market`` (local files only, no network).

    Eligible: inside ``<archive>/runs``, schema and market match, written as a
    complete capture, ``as_of`` and ``observed_at`` not after ``now``, and the
    archive's own run manifest records ``publish_to_site`` exactly ``True``.
    Rows are point-in-time filtered: malformed rows, rows dated after the local
    exchange day of ``now`` or after the archive's own as-of day, and rows with
    ``executed_at`` after ``now`` are dropped. Quantities and prices are returned
    only for the journal's internal adherence checks; the journal never emits them.
    """

    market = str(market).upper()
    result: dict[str, Any] = {"fills": None, "status": "UNAVAILABLE", "as_of": None, "coverage_start": None, "rejected": {}}
    if market not in _ZONES or now.tzinfo is None:
        return result
    try:
        runs_root = (Path(archive_dir) / "runs").resolve()
        if not runs_root.is_dir():
            return result
        paths = list(runs_root.glob(f"*/*/portfolio-private/{FILL_ARCHIVE_FILENAME}"))
        paths += list(runs_root.glob(f"*/portfolio-private/{FILL_ARCHIVE_FILENAME}"))
    except OSError:
        return result
    candidates = []
    for path in paths:
        try:
            if path.is_symlink() or path.parent.is_symlink():
                continue
            resolved = path.resolve()
            if not resolved.is_relative_to(runs_root) or not resolved.is_file() or resolved.stat().st_size > _MAX_JSON_BYTES:
                continue
            payload = json.loads(resolved.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or payload.get("schema") != FILL_ARCHIVE_SCHEMA:
                continue
            if str(payload.get("market") or "").upper() != market or payload.get("complete") is not True:
                continue
            as_of, observed = _instant(payload.get("as_of")), _instant(payload.get("observed_at"))
            if as_of is None or observed is None or as_of > now or observed > now or not isinstance(payload.get("fills"), list):
                continue
            candidates.append((as_of, observed, resolved, payload))
        except (OSError, ValueError, TypeError):
            continue
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    for as_of, _observed, resolved, payload in candidates:
        try:
            if not _fill_archive_manifest_allows(resolved.parent.parent, market):
                continue
        except (OSError, ValueError, TypeError):
            continue
        last_day = min(_local_today(market, now), as_of.astimezone(_ZONES[market]).date())
        rejected = Counter()
        fills = []
        for raw in payload["fills"]:
            row = _mapping(raw)
            day = _day(row.get("date"))
            executed = _instant(row.get("executed_at")) if row.get("executed_at") else None
            if (
                not row or day is None or str(row.get("market") or "").upper() != market
                or (row.get("executed_at") and executed is None)
                or _pos(row.get("quantity")) is None or _pos(row.get("price")) is None
                or not str(row.get("ticker") or "").strip()
            ):
                rejected["malformed"] += 1
                continue
            if day > last_day or (executed is not None and executed > now):
                rejected["future"] += 1
                continue
            fills.append({key: row.get(key) for key in _FILL_ROW_KEYS})
        start = _day(payload.get("query_start"))
        result.update(fills=fills, status="OK", as_of=as_of.isoformat(),
                      coverage_start=start.isoformat() if start else None, rejected=dict(rejected))
        return result
    return result
