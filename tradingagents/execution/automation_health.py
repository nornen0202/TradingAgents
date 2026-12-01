"""Detect silent trading stalls and tell the owner.

The local lanes can stop without any error: a HALT file left behind, a
scheduled task that no longer starts, or a lane that keeps running but never
produces an order. Each of these happened for days without a message. This
module checks the observable outputs only (files, receipts and the simulator
ledger), never places orders, and sends one Telegram message per new problem
plus one when it clears.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
from typing import Any, Callable, Iterable
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json

HEALTH_SCHEMA = "tradingagents.automation-health/v1"
MARKETS = ("KR", "US")
MARKET_ZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}
# A five-minute lane that has not written for 15 minutes during a regular
# session has missed at least two ticks.
DEFAULT_STALE_AFTER = timedelta(minutes=15)
DEFAULT_REALERT_AFTER = timedelta(hours=6)
NO_ENTRY_LOOKBACK = timedelta(days=7)


@dataclass(frozen=True)
class Lane:
    name: str
    log_name: str
    enabled: Callable[[Path], bool]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _autotrader_enabled(state: Path) -> bool:
    return _read_json(state / "autotrader" / "enabled.json").get("enabled") is True


def _strategy_enabled(state: Path) -> bool:
    return _read_json(state / "kis-strategy" / "enabled.json").get("enabled") is True


def _paper_enabled(state: Path) -> bool:
    # The paper lane has no explicit switch; its log existing means it was installed.
    return (state / "paper.log").exists()


LANES: tuple[Lane, ...] = (
    Lane("autotrader", "autotrader.log", _autotrader_enabled),
    Lane("strategy-kis", "strategy-kis.log", _strategy_enabled),
    Lane("paper", "paper.log", _paper_enabled),
)

LANE_LABELS_KO = {"autotrader": "자동매매(autotrader)", "strategy-kis": "KIS 모의 주문(strategy-kis)",
                  "paper": "내부 모의 원장(paper)"}


def _instant(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else None


def _default_session(market: str, now: datetime) -> dict[str, Any]:
    from tradingagents.execution.paper_runtime import _runtime_session
    return _runtime_session(market=market.lower(), now_local=now.astimezone(ZoneInfo(MARKET_ZONES[market])))


def _regular_open(session: dict[str, Any]) -> bool:
    return bool(session.get("is_open")) and session.get("phase") == "regular"


def _issue(key: str, severity: str, message: str, **detail: Any) -> dict[str, Any]:
    return {"key": key, "severity": severity, "message": message, **detail}


def _recent_entry_count(db_path: Path, mode: str, since: datetime) -> int | None:
    if not db_path.is_file():
        return None
    try:
        with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
            row = db.execute(
                "SELECT COUNT(*) FROM autotrader_positions WHERE mode=? AND opened_at>=?",
                (mode, since.isoformat()),
            ).fetchone()
            closed = db.execute(
                "SELECT COUNT(*) FROM autotrader_trades WHERE mode=? AND opened_at>=?",
                (mode, since.isoformat()),
            ).fetchone()
    except sqlite3.Error:
        return None
    return int(row[0] or 0) + int(closed[0] or 0)



REFRESH_MAX_AGE_SECONDS = 120
REFRESH_WINDOW = timedelta(minutes=30)


def _stale_refresh_arrivals(state_dir: Path, market: str, now: datetime) -> dict[str, Any] | None:
    """Recent refresh attempts that landed with quotes already past the execution age limit."""
    path = Path(state_dir) / "execution-refresh" / f"{market.lower()}-history.jsonl"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[-10:]
    except OSError:
        return None
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        finished = _instant(row.get("finished_at")) if isinstance(row, dict) else None
        if finished is None or not timedelta(0) <= now - finished <= REFRESH_WINDOW:
            continue
        if row.get("status") in {"COMPLETED", "COMPLETED_PARTIAL"}:
            rows.append(row)
    if len(rows) < 3:
        return None
    ages = [row.get("market_data_age_at_finish_seconds") for row in rows]
    stale = sum(1 for age in ages if not isinstance(age, (int, float)) or age >= REFRESH_MAX_AGE_SECONDS)
    if stale * 2 < len(rows):
        return None
    elapsed = sorted(float(row.get("elapsed_seconds") or 0.0) for row in rows)
    return {"checked": len(rows), "stale": stale, "median_elapsed": elapsed[len(elapsed) // 2]}

def evaluate_health(
    archive_dir: Path,
    state_dir: Path,
    *,
    now: datetime | None = None,
    session_resolver: Callable[[str, datetime], dict[str, Any]] | None = None,
    stale_after: timedelta = DEFAULT_STALE_AFTER,
    lanes: Iterable[Lane] = LANES,
) -> dict[str, Any]:
    """Return the current problems without side effects."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Aware clock required")
    archive_dir, state_dir = Path(archive_dir), Path(state_dir)
    resolver = session_resolver or _default_session
    sessions: dict[str, dict[str, Any]] = {}
    for market in MARKETS:
        try:
            sessions[market] = resolver(market, now)
        except Exception as exc:  # calendar failures must not hide the other checks
            sessions[market] = {"is_open": False, "phase": "unknown", "error": type(exc).__name__}
    open_markets = [m for m in MARKETS if _regular_open(sessions[m])]
    issues: list[dict[str, Any]] = []

    lane_dir = state_dir / "autotrader"
    policy = _read_json(lane_dir / "enabled.json")
    halt = lane_dir / "HALT"
    if halt.exists():
        try:
            note = halt.read_text(encoding="utf-8-sig", errors="replace").strip().splitlines()[0][:200]
        except (OSError, IndexError):
            note = ""
        created = datetime.fromtimestamp(halt.stat().st_mtime, timezone.utc)
        issues.append(_issue(
            "AUTOTRADER_HALT", "critical",
            f"자동매매 HALT 파일이 {created.astimezone(ZoneInfo('Asia/Seoul')):%m-%d %H:%M} KST부터 있어 새 주문이 멈춰 있습니다.",
            note=note, since=created.isoformat(), path=str(halt),
        ))
    if policy.get("kill_switch") is True:
        issues.append(_issue("AUTOTRADER_KILL_SWITCH", "critical",
                             "자동매매 설정의 kill_switch가 켜져 있어 새 주문이 멈춰 있습니다."))

    if open_markets:
        for lane in lanes:
            if not lane.enabled(state_dir):
                continue
            log = state_dir / lane.log_name
            if not log.exists():
                issues.append(_issue(f"WORKER_MISSING:{lane.name}", "critical",
                                     f"{LANE_LABELS_KO.get(lane.name, lane.name)} 로그가 없습니다. 예약 작업을 확인하세요.",
                                     lane=lane.name))
                continue
            written = datetime.fromtimestamp(log.stat().st_mtime, timezone.utc)
            if now - written > stale_after:
                minutes = int((now - written).total_seconds() // 60)
                issues.append(_issue(
                    f"WORKER_STALE:{lane.name}", "critical",
                    f"{', '.join(open_markets)} 정규장 중인데 {LANE_LABELS_KO.get(lane.name, lane.name)}가 "
                    f"{minutes}분째 기록이 없습니다. 예약 작업이 멈췄을 수 있습니다.",
                    lane=lane.name, last_write=written.isoformat(),
                ))

        for market in open_markets:
            stale = _stale_refresh_arrivals(state_dir, market, now)
            if stale is not None:
                issues.append(_issue(
                    f"EXECUTION_DATA_STALE_ON_ARRIVAL:{market}", "warning",
                    f"{market} 시세 갱신이 느려 최근 {stale['checked']}회 중 {stale['stale']}회는 끝났을 때 이미 "
                    f"시세가 {REFRESH_MAX_AGE_SECONDS}초를 넘었습니다(중앙 {stale['median_elapsed']:.0f}초 소요). "
                    "전략 주문 신호가 만료됩니다.",
                    market=market, **stale))

        receipt = _read_json(archive_dir / "paper" / "autotrader-status.json")
        for market in open_markets:
            row = (receipt.get("markets") or {}).get(market) or {}
            checked = _instant(row.get("checked_at"))
            if policy.get("enabled") is True and (checked is None or now - checked > stale_after):
                issues.append(_issue(f"AUTOTRADER_RECEIPT_STALE:{market}", "warning",
                                     f"{market} 정규장 중 자동매매 점검 기록이 15분 넘게 갱신되지 않았습니다.",
                                     market=market, checked_at=row.get("checked_at")))
            misses = [str(m) for m in row.get("quote_misses") or []]
            if row.get("session_open") and misses:
                issues.append(_issue(f"AUTOTRADER_QUOTES_MISSING:{market}", "warning",
                                     f"{market} 정규장인데 시세를 못 받아 {len(misses)}종목을 매수·평가하지 못했습니다: "
                                     f"{', '.join(misses[:5])}{' 외' if len(misses) > 5 else ''}",
                                     market=market, tickers=misses))
            other = [b for b in row.get("blockers") or [] if b not in {"KILL_SWITCH_ACTIVE"}]
            if other:
                issues.append(_issue(f"AUTOTRADER_BLOCKED:{market}", "warning",
                                     f"{market} 자동매매 차단 사유: {', '.join(map(str, other))}",
                                     market=market, blockers=other))

    stale_since = os.getenv("TRADINGAGENTS_SOURCE_STALE_SINCE", "").strip()
    if stale_since:
        revision = os.getenv("TRADINGAGENTS_SOURCE_SHA", "").strip()[:8] or "알 수 없음"
        issues.append(_issue(
            "SOURCE_REVISION_STALE", "warning",
            f"최신 코드를 가져오지 못해 마지막으로 검증된 버전({revision})으로 점검·위험 관리를 계속합니다. "
            f"신규 매수는 이 상태에서 열지 않습니다(마지막 확인 {stale_since}).",
            source_revision=revision, stale_since=stale_since))

    mode = str(policy.get("mode") or "shadow")
    if policy.get("enabled") is True and not halt.exists() and policy.get("kill_switch") is not True:
        db_path = archive_dir / "paper" / "autotrader.sqlite"
        started = _instant(policy.get("season_started_at"))
        since = now - NO_ENTRY_LOOKBACK
        if started is None or started <= since:
            count = _recent_entry_count(db_path, mode, since)
            if count == 0:
                issues.append(_issue("NO_ENTRIES_7D", "warning",
                                     f"최근 7일 동안 자동매매({mode})의 신규 매수가 0건입니다. 후보 조건이 너무 엄격한지 확인하세요.",
                                     mode=mode))

    return {
        "schema": HEALTH_SCHEMA,
        "checked_at": now.isoformat(),
        "sessions": {m: {"is_open": _regular_open(s), "phase": s.get("phase")} for m, s in sessions.items()},
        "autotrader_mode": mode,
        "issues": issues,
        "status": "CRITICAL" if any(i["severity"] == "critical" for i in issues) else ("WARN" if issues else "OK"),
    }


def _format_message(new: list[dict[str, Any]], cleared: list[str]) -> str:
    lines = ["🩺 TradingAgents 자동화 점검"]
    for item in new:
        icon = "⛔" if item["severity"] == "critical" else "⚠️"
        lines.append(f"{icon} {item['message']}")
        if item.get("note"):
            lines.append(f"   메모: {item['note']}")
    for key in cleared:
        lines.append(f"✅ 해소됨: {key}")
    return "\n".join(lines)[:4000]


def default_sender() -> Callable[[str], bool] | None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.getenv("TELEGRAM_NOTIFICATION_CHAT_ID", "")
    if not token or not chat_id:
        return None
    from tradingagents.notifications.telegram import TelegramBotClient
    client = TelegramBotClient(bot_token=token, chat_id=chat_id)

    def send(text: str) -> bool:
        try:
            client.send_message(text)
            return True
        except Exception:
            return False

    return send


def run_health_check(
    archive_dir: Path,
    state_dir: Path,
    *,
    now: datetime | None = None,
    sender: Callable[[str], bool] | None = None,
    session_resolver: Callable[[str, datetime], dict[str, Any]] | None = None,
    realert_after: timedelta = DEFAULT_REALERT_AFTER,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Evaluate, persist and notify once per new or long-standing problem."""
    now = now or datetime.now(timezone.utc)
    state_dir = Path(state_dir)
    report = evaluate_health(archive_dir, state_dir, now=now, session_resolver=session_resolver)
    ledger_path = state_dir / "health" / "alerts.json"
    ledger = _read_json(ledger_path)
    active: dict[str, str] = dict(ledger.get("active") or {})
    current = {item["key"]: item for item in report["issues"]}
    due = []
    for key, item in current.items():
        last = _instant(active.get(key))
        if last is None or now - last >= realert_after:
            due.append(item)
    cleared = sorted(key for key in active if key not in current)
    report["notified"] = False
    if (due or cleared) and not dry_run:
        send = sender if sender is not None else default_sender()
        if send is not None and send(_format_message(due, cleared)):
            report["notified"] = True
            for item in due:
                active[item["key"]] = now.isoformat()
            for key in cleared:
                active.pop(key, None)
    elif not dry_run:
        for key in cleared:
            active.pop(key, None)
    report["pending_notifications"] = [i["key"] for i in due] if not report["notified"] else []
    if not dry_run:
        atomic_write_json(ledger_path, {"active": active, "updated_at": now.isoformat()})
        atomic_write_json(state_dir / "health" / "status.json", report)
    return report
