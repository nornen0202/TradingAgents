"""Detect silent trading stalls and tell the owner.

The local lanes can stop without any error: a HALT file left behind, a
scheduled task that no longer starts, or a lane that keeps running but never
produces an order. Each of these happened for days without a message. This
module reads local evidence (files, receipts, the simulator ledger and task
registration), never places orders, and sends one Telegram message per new problem
plus one when it clears.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from typing import Any, Callable, Iterable
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json, interprocess_file_lock

HEALTH_SCHEMA = "tradingagents.automation-health/v1"
MARKETS = ("KR", "US")
MARKET_ZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}
# A five-minute lane that has not written for 15 minutes during a regular
# session has missed at least two ticks.
DEFAULT_STALE_AFTER = timedelta(minutes=15)
DEFAULT_REALERT_AFTER = timedelta(hours=6)
PUBLICATION_REALERT_AFTER = timedelta(hours=24)
NO_ENTRY_LOOKBACK = timedelta(days=7)
# The publisher writes BUILDING before a build that normally takes minutes, and PAGES_PENDING until the
# public site shows the pushed commit. Neither state should outlast these.
BUILD_STUCK_AFTER = timedelta(hours=2)
BUILD_FAILED_AFTER = timedelta(minutes=30)
PAGES_PENDING_STUCK_AFTER = timedelta(hours=3)
INTENT_STUCK_AFTER = timedelta(minutes=10)
DISK_WARN_FREE_BYTES = 8 * 1024**3
DISK_CRITICAL_FREE_BYTES = 4 * 1024**3  # below this a local analysis refuses to start at all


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


def _refresh_enabled(state: Path) -> bool:
    settings = _read_json(state / "execution-refresh-enabled.json")
    return settings.get("enabled") is True and settings.get("real_orders_enabled") is False


LANES: tuple[Lane, ...] = (
    Lane("autotrader", "autotrader.log", _autotrader_enabled),
    Lane("strategy-kis", "strategy-kis.log", _strategy_enabled),
    Lane("paper", "paper.log", _paper_enabled),
    Lane("refresh-kis", "refresh-kis.log", _refresh_enabled),
)

LANE_LABELS_KO = {"autotrader": "자동매매(autotrader)", "strategy-kis": "KIS 모의 주문(strategy-kis)",
                  "paper": "내부 모의 원장(paper)", "refresh-kis": "KIS 시세 갱신(refresh-kis)"}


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


SCHEDULED_TASK_FOLDER = r"\TradingAgents"
SCHEDULED_TASK_NAMES = (
    "LocalAutomation-health",
    "LocalAutomation-minute-collection-kr",
    "LocalAutomation-minute-collection-us",
    "LocalAutomation-backup-ledgers",
)


def _scheduled_task_health(now: datetime) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if os.name != "nt":
        return {}, []

    names = ", ".join(f"'{name}'" for name in SCHEDULED_TASK_NAMES)
    script = rf"""
$ErrorActionPreference = 'Stop'
$scheduler = New-Object -ComObject 'Schedule.Service'
$scheduler.Connect()
try {{
    $folder = $scheduler.GetFolder('{SCHEDULED_TASK_FOLDER}')
}} catch {{
    if ($_.Exception.GetBaseException().HResult -notin @(-2147024894, -2147024893)) {{ throw }}
    '{{}}'
    exit 0
}}
$rows = @{{}}
foreach ($task in $folder.GetTasks(1)) {{
    if ($task.Name -notin @({names})) {{ continue }}
    $lastRun = $task.LastRunTime
    $lastRunAt = if ($lastRun.Year -ge 2000) {{ $lastRun.ToUniversalTime().ToString('o') }}
    $rows[$task.Name.ToLowerInvariant()] = @{{
        enabled = $task.Enabled
        last_run_at = $lastRunAt
        last_task_result = $task.LastTaskResult
    }}
}}
$rows | ConvertTo-Json -Compress
"""
    powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        completed = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", script],
            check=True, capture_output=True, timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        rows = json.loads(completed.stdout)
        if not isinstance(rows, dict) or any(not isinstance(row, dict) for row in rows.values()):
            raise ValueError("Invalid task scheduler response")
    except (OSError, ValueError, subprocess.SubprocessError):
        rows = None

    tasks = {}
    issues = []
    if rows is None:
        issues.append(_issue("SCHEDULED_TASK_QUERY_FAILED", "warning", "Windows 예약 작업 등록 상태를 조회하지 못했습니다."))
    for name in SCHEDULED_TASK_NAMES:
        row = (rows or {}).get(name.lower())
        registered = None if rows is None else row is not None
        row = row or {}
        last_run = _instant(row.get("last_run_at"))
        if last_run is not None and last_run > now:
            last_run = None
        result = row.get("last_task_result")
        tasks[name] = {
            "registered": registered,
            "enabled": row.get("enabled"),
            "last_run_at": last_run.isoformat() if last_run is not None else None,
            "last_task_result": result if last_run is not None and type(result) is int else None,
        }
        if registered is False:
            issues.append(_issue(f"SCHEDULED_TASK_MISSING:{name}", "warning",
                                 f"Windows 예약 작업 {SCHEDULED_TASK_FOLDER}\\{name}이 등록되지 않았습니다.",
                                 task_name=name))
    return tasks, issues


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



def _stuck_intents(db_path: Path, now: datetime) -> list[dict[str, Any]]:
    """Order intents left in ``SUBMITTING``: the process died between recording the attempt and the answer."""
    if not db_path.is_file():
        return []
    try:
        with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
            rows = db.execute(
                "SELECT intent_id, market, ticker, side, mode, updated_at FROM autotrader_order_intents "
                "WHERE status='SUBMITTING'").fetchall()
    except sqlite3.Error:
        return []
    stuck = []
    for intent_id, market, ticker, side, mode, updated_at in rows:
        updated = _instant(updated_at)
        if updated is not None and now - updated >= INTENT_STUCK_AFTER:
            stuck.append({"intent_id": intent_id, "market": market, "ticker": ticker, "side": side, "mode": mode,
                          "since": updated.isoformat()})
    return stuck


def _publication_issues(state_dir: Path, now: datetime) -> list[dict[str, Any]]:
    """A publisher that stopped halfway leaves its receipt in a working state; say so once it is overdue."""
    receipt = _read_json(state_dir / "publication.json")
    status = receipt.get("status")
    issues = []
    if status == "BUILDING":
        started = _instant(receipt.get("build_started_at"))
        if started is not None and now - started > BUILD_STUCK_AFTER:
            issues.append(_issue("PUBLISH_BUILD_STUCK", "warning",
                                 f"사이트 빌드가 {int((now - started).total_seconds() // 3600)}시간 넘게 BUILDING 상태입니다. "
                                 "게시 작업이 중단됐을 수 있습니다.", since=started.isoformat()))
    elif status == "BUILD_FAILED":
        failed = _instant(receipt.get("failed_at"))
        if failed is not None and now - failed > BUILD_FAILED_AFTER:
            issues.append(_issue("PUBLISH_BUILD_FAILED", "warning",
                                 f"사이트 빌드가 실패한 채 {int((now - failed).total_seconds() // 60)}분째 복구되지 않았습니다.",
                                 since=failed.isoformat(), error=str(receipt.get("error") or "")[:200]))
    elif status == "PAGES_PENDING":
        pushed = _instant(receipt.get("pushed_at"))
        if pushed is not None and now - pushed > PAGES_PENDING_STUCK_AFTER:
            issues.append(_issue("PUBLISH_PAGES_PENDING_STUCK", "warning",
                                 "푸시한 사이트가 공개 주소에 반영되지 않은 채 3시간이 지났습니다.",
                                 since=pushed.isoformat(), commit=str(receipt.get("commit") or "")[:12]))
    return issues


def _minute_collection_issues(state_dir: Path, now: datetime) -> list[dict[str, Any]]:
    receipt = _read_json(state_dir / "health" / "minute-collection.json")
    markets = receipt.get("markets")
    if receipt.get("schema") != "tradingagents.minute-collection/v1" or not isinstance(markets, dict):
        return []

    from tradingagents.research_calendar import research_sessions

    issues = []
    for market in MARKETS:
        history = markets.get(market)
        if not isinstance(history, dict):
            continue
        attempts = {}
        today = now.astimezone(ZoneInfo(MARKET_ZONES[market])).date()
        for raw_day, row in history.items():
            try:
                day = date.fromisoformat(raw_day)
            except ValueError:
                continue
            if raw_day != day.isoformat() or day > today or not isinstance(row, dict):
                continue
            started, finished = _instant(row.get("started_at")), _instant(row.get("finished_at"))
            if (started is not None and finished is not None and started <= finished <= now
                    and row.get("status") in ("success", "failed")):
                attempts[day] = (started, row["status"])
        if len(attempts) < 2:
            continue
        # Only real adjacent exchange sessions can form a streak. A missing
        # receipt on an intervening session breaks it, while holidays do not.
        latest = max(attempts)
        first = date.fromordinal(max(1, latest.toordinal() - 14))
        try:
            sessions = research_sessions(market, first, latest)
        except Exception:  # keep the other checks available on calendar failure
            continue
        reported = [day for day, _, close in sessions
                    if day in attempts and close + timedelta(minutes=1) <= attempts[day][0]]
        if len(reported) < 2 or any(attempts[day][1] != "failed" for day in reported[-2:]):
            continue
        prior_day, latest_day = reported[-2:]
        if [day for day, _, _ in sessions if prior_day <= day <= latest_day] != [prior_day, latest_day]:
            continue
        issues.append(_issue(
            f"MINUTE_COLLECTION_FAILED:{market}", "warning",
            f"{market} 정규장 1분봉 수집이 {prior_day}·{latest_day} 2거래일 연속 실패했습니다.",
            market=market, session_dates=[prior_day.isoformat(), latest_day.isoformat()],
        ))
    return issues


REFRESH_MAX_AGE_SECONDS = 120
REFRESH_WINDOW = timedelta(minutes=30)


def _recent_refreshes(state_dir: Path, market: str, now: datetime) -> list[dict[str, Any]]:
    """Refresh attempts among the last ten that produced a source within the window."""
    path = Path(state_dir) / "execution-refresh" / f"{market.lower()}-history.jsonl"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[-10:]
    except OSError:
        return []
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
    return rows


def _median_elapsed(rows: list[dict[str, Any]]) -> float:
    return sorted(float(row.get("elapsed_seconds") or 0.0) for row in rows)[len(rows) // 2]


def _stale_refresh_arrivals(state_dir: Path, market: str, now: datetime) -> dict[str, Any] | None:
    """Recent complete refreshes that landed with quotes already past the execution age limit.

    Partial refreshes record no quote age, so they cannot show that a refresh was slow.
    """
    rows = [row for row in _recent_refreshes(state_dir, market, now) if row.get("status") == "COMPLETED"]
    if len(rows) < 3:
        return None
    ages = [row.get("market_data_age_at_finish_seconds") for row in rows]
    stale = sum(1 for age in ages if not isinstance(age, (int, float)) or age >= REFRESH_MAX_AGE_SECONDS)
    if stale * 2 < len(rows):
        return None
    return {"checked": len(rows), "stale": stale, "median_elapsed": _median_elapsed(rows)}


def _partial_refresh_arrivals(state_dir: Path, market: str, now: datetime) -> dict[str, Any] | None:
    """Recent refreshes that omitted unresearched candidates, which the order lanes do not consume."""
    rows = _recent_refreshes(state_dir, market, now)
    partial = sum(1 for row in rows if row.get("status") == "COMPLETED_PARTIAL")
    if len(rows) < 3 or partial * 2 < len(rows):
        return None
    return {"checked": len(rows), "partial": partial, "median_elapsed": _median_elapsed(rows)}


def evaluate_health(
    archive_dir: Path,
    state_dir: Path,
    *,
    now: datetime | None = None,
    session_resolver: Callable[[str, datetime], dict[str, Any]] | None = None,
    stale_after: timedelta = DEFAULT_STALE_AFTER,
    lanes: Iterable[Lane] = LANES,
    disk_free: Callable[[Path], int] | None = None,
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
            partial = _partial_refresh_arrivals(state_dir, market, now)
            if partial is not None:
                issues.append(_issue(
                    f"EXECUTION_SOURCE_PARTIAL:{market}", "warning",
                    f"{market} 시세 갱신 최근 {partial['checked']}회 중 {partial['partial']}회가 일부 후보의 분석 자료가 없어 "
                    f"부분 성공입니다(중앙 {partial['median_elapsed']:.0f}초 소요). 전략 주문 레인은 부분 성공 원본을 "
                    "쓰지 않아 새 신호를 받지 못합니다. shadow 자동매매는 계속 사용합니다.",
                    market=market, **partial))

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

    issues.extend(_publication_issues(state_dir, now))
    issues.extend(_minute_collection_issues(state_dir, now))

    db_for_intents = archive_dir / "paper" / "autotrader.sqlite"
    stuck = _stuck_intents(db_for_intents, now)
    if stuck:
        names = ", ".join(f"{row['market']}:{row['ticker']}" for row in stuck[:5])
        issues.append(_issue(
            "ORDER_INTENT_STUCK_SUBMITTING", "critical" if any(r["mode"] != "shadow" for r in stuck) else "warning",
            f"주문 의도 {len(stuck)}건이 {int(INTENT_STUCK_AFTER.total_seconds() // 60)}분 넘게 SUBMITTING에 머물러 있습니다: {names}. "
            "해당 종목의 청산·진입이 막혀 있을 수 있습니다.", intents=stuck))

    measure = disk_free or (lambda path: shutil.disk_usage(path).free)
    for label, path in (("상태 폴더", state_dir), ("아카이브", archive_dir)):
        try:
            existing = path
            while not existing.exists() and existing.parent != existing:
                existing = existing.parent
            free = int(measure(existing))
        except OSError:
            continue
        if free < DISK_WARN_FREE_BYTES:
            gib = free / 1024**3
            issues.append(_issue(
                f"DISK_LOW:{label}", "critical" if free < DISK_CRITICAL_FREE_BYTES else "warning",
                f"{label} 디스크 여유가 {gib:.1f}GiB뿐입니다. 4GiB 아래에서는 로컬 분석이 시작되지 않습니다.",
                path=str(path), free_bytes=free))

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
    lines = ["🩺 TradingAgents · 운영장애 점검"]
    for item in new:
        icon = "⛔" if item["severity"] == "critical" else "⚠️"
        lines.append(f"{icon} {item['message']}")
        if item.get("note"):
            lines.append(f"   메모: {item['note']}")
        if item.get("incident_id"):
            lines.extend([
                f"   장애 ID: {item['incident_id']}",
                f"   첫 발생: {item['first_seen_at']} / 마지막 확인: {item['last_seen_at']}",
                "   다음 조치: 게시 작업의 활성 상태와 빌드 로그 확인. 의도적 중지 여부 확인 후 재개.",
                "   복구 조건: 새 빌드 완료와 공개 배포 검증. 이 알림은 작업을 재개하지 않습니다.",
            ])
    for key in cleared:
        lines.append(f"✅ 해소됨: {key}")
    return "\n".join(lines)[:4000]


def _deliver_health(state_dir: Path, pending: dict[str, Any]) -> dict[str, Any]:
    from tradingagents.notifications.telegram import AtomicNotificationLedger, TelegramBotClient

    client = TelegramBotClient.from_env(source="automation_health")
    client.ensure_private_chat()
    recipient = hashlib.sha256(client.chat_id.encode()).hexdigest()[:16]
    event_key = f"health:{pending['delivery_id']}:{recipient}"
    return AtomicNotificationLedger(state_dir / "health" / "telegram-ledger.json").deliver(
        event_key=event_key, chunks=[pending["text"]], buttons=None,
        sender=lambda text, buttons: client.send_message(text, conservative=True, delivery_id=event_key),
        receipt_metadata={"workflow_name": "Automation Health", **client.receipt_metadata},
        prevent_ambiguous_retries=True,
    )


def run_health_check(
    archive_dir: Path,
    state_dir: Path,
    *,
    now: datetime | None = None,
    sender: Callable[[str], bool] | None = None,
    session_resolver: Callable[[str, datetime], dict[str, Any]] | None = None,
    realert_after: timedelta = DEFAULT_REALERT_AFTER,
    dry_run: bool = False,
    check_scheduled_tasks: bool = False,
) -> dict[str, Any]:
    if dry_run:
        return _run_health_check(archive_dir, state_dir, now=now, sender=sender,
                                 session_resolver=session_resolver, realert_after=realert_after, dry_run=True,
                                 check_scheduled_tasks=check_scheduled_tasks)
    with interprocess_file_lock(Path(state_dir) / "health" / "check.lock"):
        return _run_health_check(archive_dir, state_dir, now=now, sender=sender,
                                 session_resolver=session_resolver, realert_after=realert_after,
                                 check_scheduled_tasks=check_scheduled_tasks)


def _run_health_check(
    archive_dir: Path, state_dir: Path, *, now=None, sender=None,
    session_resolver=None, realert_after=DEFAULT_REALERT_AFTER, dry_run=False, check_scheduled_tasks=False,
) -> dict[str, Any]:
    """Evaluate, persist and notify once per new or long-standing problem."""
    now = now or datetime.now(timezone.utc)
    state_dir = Path(state_dir)
    report = evaluate_health(archive_dir, state_dir, now=now, session_resolver=session_resolver)
    scheduled_tasks = {}
    if check_scheduled_tasks:
        scheduled_tasks, task_issues = _scheduled_task_health(now)
        if scheduled_tasks:
            report["scheduled_tasks"] = scheduled_tasks
        report["issues"].extend(task_issues)
        if task_issues and report["status"] == "OK":
            report["status"] = "WARN"
    ledger_path = state_dir / "health" / "alerts.json"
    ledger = _read_json(ledger_path)
    if ledger_path.exists() and not isinstance(ledger.get("active"), dict):
        from tradingagents.notifications.telegram import NotificationError
        raise NotificationError("Health alert ledger is unreadable; refusing a possible duplicate.")
    active: dict[str, str] = dict(ledger.get("active") or {})
    incidents = dict(ledger.get("incidents") or {})
    uncertain = dict(ledger.get("uncertain") or {})
    current = {item["key"]: item for item in report["issues"]}
    due = []
    for key, item in current.items():
        last = _instant(active.get(key))
        interval = realert_after
        changed = False
        if key.startswith("PUBLISH_"):
            identity = hashlib.sha256(json.dumps(
                {k: item.get(k) for k in ("key", "severity", "since", "commit", "error")},
                sort_keys=True).encode()).hexdigest()[:16]
            prior = incidents.get(key) or {}
            changed = bool(prior) and prior.get("incident_id") != identity
            incident = {"incident_id": identity,
                        "first_seen_at": prior.get("first_seen_at", item.get("since") or now.isoformat())
                        if not changed else item.get("since") or now.isoformat(),
                        "last_seen_at": now.isoformat()}
            incidents[key] = incident
            item.update(incident)
            interval = max(realert_after, PUBLICATION_REALERT_AFTER)
        uncertain_identity = item.get("incident_id") or item["severity"]
        if key in uncertain and uncertain[key].get("identity") == uncertain_identity:
            continue
        if changed or last is None or now - last >= interval:
            due.append(item)
    publication_verified = _read_json(state_dir / "publication.json").get("status") == "DELIVERY_VERIFIED"
    unresolved_publication = sorted(key for key in active if key.startswith("PUBLISH_")
                                   and key not in current and not publication_verified
                                   and not any(k.startswith("PUBLISH_") for k in current))
    # A failed or skipped query cannot confirm that a missing task was registered.
    unresolved_tasks = {f"SCHEDULED_TASK_MISSING:{name}" for name in SCHEDULED_TASK_NAMES
                        if scheduled_tasks.get(name, {}).get("registered") is not True}
    if not scheduled_tasks:
        unresolved_tasks.add("SCHEDULED_TASK_QUERY_FAILED")
    cleared = sorted(key for key in active
                     if key not in current and key not in unresolved_publication and key not in unresolved_tasks)
    report["publication_recovery_pending"] = unresolved_publication
    if unresolved_publication and report["status"] == "OK":
        report["status"] = "WARN"
    report["notified"] = False
    pending = ledger.get("pending")
    # Keep the exact attempt across process restarts: a lost Telegram receipt
    # must never turn into a new message merely because the clock advanced.
    if pending or due or cleared:
        if not pending:
            text = _format_message(due, cleared)
            identity = json.dumps([now.isoformat(), text], ensure_ascii=False)
            pending = {"delivery_id": hashlib.sha256(identity.encode()).hexdigest(),
                       "text": text, "due_keys": [item["key"] for item in due], "cleared_keys": cleared,
                       "identities": {item["key"]: item.get("incident_id") or item["severity"] for item in due}}
    if pending and not dry_run:
        atomic_write_json(ledger_path, {"active": active, "incidents": incidents, "pending": pending, "uncertain": uncertain,
                                       "updated_at": now.isoformat()})
        try:
            retry_at = _instant(pending.get("retry_not_before"))
            if retry_at is not None and now < retry_at:
                delivery = {"status": "RETRY_DEFERRED", "retry_not_before": retry_at.isoformat()}
            else:
                delivery = ({"status": "SENT" if sender(pending["text"]) else "NOT_SENT"}
                            if sender is not None else _deliver_health(state_dir, pending))
        except Exception as exc:
            delivery = {"status": "NOT_SENT", "error_type": type(exc).__name__}
            # Only accept the typed, sanitized transport delay, never arbitrary
            # error strings or authentication URLs in the persisted receipt.
            from tradingagents.notifications.telegram import NotificationError
            if isinstance(exc, NotificationError):
                delivery["error_code"] = exc.code
                if exc.retry_after is not None:
                    pending["retry_not_before"] = (now + timedelta(seconds=exc.retry_after)).isoformat()
                    delivery["retry_not_before"] = pending["retry_not_before"]
        report["delivery"] = delivery
        if delivery.get("status") in {"SENT", "NOOP"}:
            report["notified"] = True
            for key in pending["due_keys"]:
                active[key] = now.isoformat()
            for key in pending["cleared_keys"]:
                active.pop(key, None)
                incidents.pop(key, None)
                uncertain.pop(key, None)
            pending = None
        elif delivery.get("status") == "DELIVERY_UNKNOWN":
            for key in pending["due_keys"]:
                active[key] = now.isoformat()
                uncertain[key] = {"identity": pending.get("identities", {}).get(key),
                                  "delivery_id": pending["delivery_id"], "observed_at": now.isoformat()}
            # A recovery receipt can be uncertain too. Do not replay it or block
            # unrelated critical incidents; retain its ID for operator review.
            for key in pending["cleared_keys"]:
                active.pop(key, None)
                incidents.pop(key, None)
                uncertain[key] = {"identity": "recovery", "delivery_id": pending["delivery_id"],
                                  "observed_at": now.isoformat()}
            pending = None
    report["publication_incidents"] = incidents
    report["uncertain_deliveries"] = uncertain
    report["pending_notifications"] = [i["key"] for i in due] if not report["notified"] else []
    if not dry_run:
        atomic_write_json(ledger_path, {"active": active, "incidents": incidents, "pending": pending, "uncertain": uncertain,
                                       "updated_at": now.isoformat()})
        atomic_write_json(state_dir / "health" / "status.json", report)
    return report
