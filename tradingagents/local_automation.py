"""Run production and publication in independent local lanes without Actions.

The launcher supplies an immutable checkout and persistent archive/state paths.
Core production requires no workflow dispatch, Actions artifacts, or hosted gates.
An idle production tick may recover the independent advisory collectors.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
import re
import shutil
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, time as wall_time, timedelta, timezone
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json, interprocess_file_lock

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "nornen0202/TradingAgents"
PUBLIC_BASE = "https://nornen0202.github.io/TradingAgents"
# Include producer slots ten minutes before web Scheduled reports (13:00 KR,
# 23:30 US). The independent five-minute publication lane must also finish;
# consumers still verify real quote/account clocks and never trust these slots.
KR_WORK_OVERLAY_CHECKPOINTS = (wall_time(10, 30), wall_time(12, 50), wall_time(13, 10),
                               wall_time(13, 30), wall_time(14, 30))
US_WORK_OVERLAY_CHECKPOINTS = (wall_time(0, 0), wall_time(1, 0), wall_time(3, 0),
                               wall_time(22, 40), wall_time(23, 20), wall_time(23, 40))


class LocalStorageHeadroomError(RuntimeError):
    """Insufficient local output reserve; this is not a login failure."""


def require_storage_headroom(*paths):
    # The hosted Windows lane already reserves 4 GiB. Apply the same output
    # reserve locally, including a separately configured scratch volume.
    for path in paths:
        candidate = Path(path).resolve()
        while not candidate.exists():
            if candidate.parent == candidate:
                raise LocalStorageHeadroomError(f"Local analysis storage volume is unavailable: {candidate}")
            candidate = candidate.parent
        free = shutil.disk_usage(candidate).free
        if free < 4 * 1024**3:
            raise LocalStorageHeadroomError(
                f"Local analysis needs at least 4 GiB of free output storage: "
                f"path={candidate}, free_bytes={free}, required_bytes={4 * 1024**3}. "
                "Relocate both the archive and automation state; moving only the LLM workspace is insufficient."
            )


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / ".github" / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def prepare_environment():
    from tradingagents.dataflows.api_keys import get_api_key

    for name in ("KIS_APP_KEY", "KIS_APP_SECRET", "KIS_ACCOUNT_NO", "KIS_PRODUCT_CODE"):
        value = get_api_key(name)
        if value:
            os.environ.setdefault(name, value)
    os.environ["TRADINGAGENTS_KIS_MARKET_CALENDAR_ENABLED"] = "1"
    os.environ.setdefault("TRADINGAGENTS_KIS_RESEARCH_FALLBACK_ENABLED", "1")
    if get_api_key("ALPACA_API_KEY_ID") and get_api_key("ALPACA_SECRET_KEY"):
        os.environ.setdefault("TRADINGAGENTS_ALPACA_RESEARCH_FALLBACK_ENABLED", "1")
    os.environ["TRADINGAGENTS_RECOVERY_SOURCE"] = "local_scheduler"
    os.environ["TRADINGAGENTS_CODEX_ALLOW_MODEL_FALLBACK"] = "0"
    os.environ["TRADINGAGENTS_CODEX_PREFLIGHT_ALLOW_MODEL_FALLBACK"] = "0"


def github_active_writers():
    """Drain already admitted Actions writers before changing backend ownership.

    Read failures fail closed. This is a transition interlock, not a dispatch
    dependency: once authority is local and the old writers have drained, the
    scheduler never needs the Actions API again.
    """
    result = subprocess.run(["gh", "api", f"repos/{REPOSITORY}/actions/runs?per_page=100"],
                            capture_output=True, text=True, check=True, timeout=30)
    allow = {"daily-codex-analysis.yml", "intraday-overlay-refresh.yml", "work-report-pages-refresh.yml",
             "daily-youtube-reports.yml", "daily-prism-telegram-reports.yml", "account-portfolio-report-verify.yml"}
    payload = json.loads(result.stdout)
    # Do not infer absence from a truncated first page.
    if len(payload["workflow_runs"]) == 100:
        result = subprocess.run(["gh", "api", "--paginate", f"repos/{REPOSITORY}/actions/runs?per_page=100&status=in_progress"],
                                capture_output=True, text=True, check=True, timeout=60)
        decoder, text, runs = json.JSONDecoder(), result.stdout.strip(), []
        while text:
            page, end = decoder.raw_decode(text)
            runs.extend(page["workflow_runs"])
            text = text[end:].lstrip()
        # Waiting/queued writers also need draining. Check each live status.
        for status in ("queued", "waiting", "pending", "requested"):
            result = subprocess.run(["gh", "api", "--paginate", f"repos/{REPOSITORY}/actions/runs?per_page=100&status={status}"],
                                    capture_output=True, text=True, check=True, timeout=60)
            text = result.stdout.strip()
            while text:
                page, end = decoder.raw_decode(text)
                runs.extend(page["workflow_runs"])
                text = text[end:].lstrip()
    else:
        runs = payload["workflow_runs"]
    active = []
    for run in runs:
        if (run.get("status") == "completed" or run.get("head_branch") != "main"
                or (run.get("head_repository") or {}).get("full_name") != REPOSITORY
                or run.get("path", "").split("@")[0].split("/")[-1] not in allow):
            continue
        # A never-admitted run can retain stale 'queued' API metadata after
        # GitHub's queue window. It owns no producer or deployment job. Never
        # apply this exemption to an in-progress run or a run with any jobs.
        created = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
        if run.get("status") == "queued" and created.tzinfo and datetime.now(timezone.utc) - created > timedelta(hours=24):
            jobs = json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/actions/runs/{run['id']}/jobs?per_page=1"],
                                                     text=True, timeout=30))
            if jobs.get("total_count") == 0 and jobs.get("jobs") == []:
                print(json.dumps({"status": "EXPIRED_UNSTARTED_QUEUE", "run_id": run["id"]}))
                continue
        active.append(int(run["id"]))
    return active


def drain_actions(state, *, dry_run=False):
    marker = state / "actions-drained.json"
    if marker.exists():
        return []
    if not dry_run:
        backend = subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/actions/variables/TRADINGAGENTS_AUTOMATION_BACKEND",
                                           "--jq", ".value"], text=True, timeout=30).strip()
        if backend != "local":
            raise ValueError("Set repository automation authority to local before draining Actions")
    active = github_active_writers()
    if not active and not dry_run:
        atomic_write_json(marker, {"drained_at": datetime.now(timezone.utc).isoformat()})
    return active


def local_target_window_start(target, *, now):
    """Do not finish the early US cloud slot before its first execution checkpoint."""
    start = target.window_start_kst
    if target.workflow_file != "intraday-overlay-refresh.yml" or target.inputs.get("profile") != "us":
        return start
    from tradingagents.scheduled.config import load_scheduled_config
    from tradingagents.scheduled.runner import _effective_execution_checkpoints, _execution_checkpoint_timezone

    config = load_scheduled_config(ROOT / "config" / "scheduled_analysis.toml")
    checkpoints = _effective_execution_checkpoints(config)
    if not config.execution.execution_refresh_enabled or not checkpoints:
        return start
    checkpoint_zone = ZoneInfo(_execution_checkpoint_timezone(config))
    clocks = []
    for value in checkpoints:
        try:
            clocks.append(datetime.strptime(value, "%H:%M").time())
        except (TypeError, ValueError):
            continue
    if not clocks:
        return start
    # Legacy KST clocks are session-ordered, e.g. 23:00, 00:00 during DST.
    # Anchor all clocks to the New York session even after KST midnight.
    market_zone = ZoneInfo("America/New_York")
    session_start = datetime.combine(now.astimezone(market_zone).date(), datetime.min.time(), tzinfo=market_zone)
    session_date = session_start.astimezone(checkpoint_zone).date()
    candidates = []
    for clock in clocks:
        checkpoint = datetime.combine(session_date, clock, tzinfo=checkpoint_zone)
        if checkpoint < session_start:
            checkpoint += timedelta(days=1)
        candidates.append(checkpoint)
    first_checkpoint = min(candidates) if config.execution.execution_refresh_checkpoints_local else candidates[0]
    return max(start, first_checkpoint.astimezone(start.tzinfo))


def _scheduler_manifest_view(manifest):
    """Keep exactly the fields consumed by the two scheduler selectors below.

    This is a per-tick view of a freshly parsed original, not a cached source or
    approval. Recovery still reopens and validates the original manifest and its
    artifacts. Preserve malformed types for the existing selectors to reject.
    """
    def fields(value, names):
        return {key: value[key] for key in names if key in value} if isinstance(value, dict) else value

    if not isinstance(manifest, dict):
        return manifest
    view = fields(manifest, ("run_id", "label", "started_at", "finished_at", "status", "overlay_source_run_id"))
    for name, keys in (
        ("settings", ("market", "market_scope", "run_mode", "analysis_mode")),
        ("summary", ("total_tickers", "successful_tickers", "failed_tickers", "configured_ticker_count")),
        ("active_universe", ("coverage", "missing_holding_tickers")),
        ("execution", ("execution_asof", "refresh_checkpoint", "overlay_phase")),
        ("overlay_universe", ("status", "baseline_run_id", "missing_candidate_tickers")),
    ):
        if name in manifest:
            view[name] = fields(manifest[name], keys)
    active = view.get("active_universe")
    if isinstance(active, dict):
        coverage = active.get("coverage")
        if isinstance(coverage, dict) and coverage:
            # Nonempty coverage without 'complete' must remain incomplete.
            active["coverage"] = {"complete": coverage.get("complete")}
    execution = view.get("execution")
    if isinstance(execution, dict) and "overlay_phase" in execution:
        execution["overlay_phase"] = fields(execution["overlay_phase"], ("selected_checkpoints",))
    if "tickers" in manifest:
        rows = manifest["tickers"]
        view["tickers"] = [fields(row, ("ticker", "status", "artifacts", "candidate_research_omitted",
                                      "intraday_snapshot_attempt")) for row in rows] if isinstance(rows, list) else rows
        if isinstance(view["tickers"], list):
            for row in view["tickers"]:
                if isinstance(row, dict) and "artifacts" in row:
                    row["artifacts"] = fields(row["artifacts"], ("analysis_json",))
                if isinstance(row, dict) and "intraday_snapshot_attempt" in row:
                    row["intraday_snapshot_attempt"] = fields(row["intraday_snapshot_attempt"], ("success", "checkpoint"))
    return view


def completed_target(manifest, target, *, window_start=None, now=None, archive=None):
    """Gate on research completed by an aware cutoff, independently of delivery.

    Scheduled callers supply their original tick clock. Direct callers default
    to the actual current UTC instant, never an unbounded future cutoff.
    """
    from tradingagents.scheduled.runner import (
        _manifest_is_complete_overlay_baseline, _manifest_production_priority, _verified_completed_partial_overlay,
    )

    now = datetime.now(timezone.utc) if now is None else now
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Aware scheduler completion clock required")
    if archive is not None and _manifest_production_priority(manifest) == 0:
        run_id = str(manifest.get("run_id") or "")
        if not re.fullmatch(r"\d{8}T\d{6}_[A-Za-z0-9_-]+", run_id):
            return False
        try:
            canonical = read_json(archive / "runs" / run_id[:4] / run_id / "run.json", {})
            if manifest != canonical and manifest != _scheduler_manifest_view(canonical):
                return False
            manifest = canonical
        except (OSError, ValueError):
            return False
    settings = manifest.get("settings") or {}
    mode = "full" if target.workflow_file == "daily-codex-analysis.yml" else "overlay_only"
    if str(settings.get("market", "")).lower() != target.inputs["profile"] or settings.get("run_mode", "full") != mode:
        return False
    if mode == "full" and settings.get("analysis_mode", "full") != "full":
        return False
    try:
        started = datetime.fromisoformat(manifest["started_at"].replace("Z", "+00:00"))
        finished = datetime.fromisoformat(manifest["finished_at"].replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError):
        return False
    if started.tzinfo is None or finished.tzinfo is None or not started <= finished <= now:
        return False
    boundary = window_start or target.window_start_kst
    if mode == "full":
        if started < boundary:
            return False
        return _manifest_is_complete_overlay_baseline(
            manifest, market=target.inputs["profile"], requested_tickers=None, required_holding_tickers=None,
            archive_dir=archive, now=now,
        )
    execution = manifest.get("execution")
    if isinstance(execution, dict):
        phase = execution.get("overlay_phase") or {}
        if not isinstance(phase, dict):
            return False
        selected = phase.get("selected_checkpoints") or []
        if not isinstance(selected, list) or not selected or execution.get("refresh_checkpoint") not in selected:
            return False
        try:
            observed = datetime.fromisoformat(execution["execution_asof"].replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError, AttributeError):
            return False
        if observed.tzinfo is None or not started <= observed <= finished or observed < boundary:
            return False
    elif started < boundary:
        return False  # Older manifests have no execution observation receipt.
    return _verified_completed_partial_overlay(manifest) or (
        manifest.get("status") == "success" and int((manifest.get("summary") or {}).get("failed_tickers", 0)) == 0
    )


def partial_target_source(manifests, target, *, window_start, now):
    """Select a terminal local partial cohort; the runner validates reuse strictly."""
    if target.workflow_file != "daily-codex-analysis.yml":
        return None
    profile = target.inputs["profile"]
    for manifest in manifests:  # Canonical iterator is newest first.
        settings = manifest.get("settings") or {}
        summary = manifest.get("summary") or {}
        if (manifest.get("label") != f"local-scheduler-{profile}-full"
                or str(settings.get("market", "")).lower() != profile
                or settings.get("run_mode") != "full" or settings.get("analysis_mode", "full") != "full"
                or manifest.get("status") not in {"partial_failure", "failed"}
                or not summary.get("successful_tickers") or not summary.get("failed_tickers")):
            continue
        try:
            started = datetime.fromisoformat(manifest["started_at"].replace("Z", "+00:00"))
            finished = datetime.fromisoformat(manifest["finished_at"].replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if started.tzinfo and finished.tzinfo and window_start <= started <= finished <= now:
            source = manifest.get("run_id")
            if not isinstance(source, str) or not source:
                raise ValueError("Partial local research has no recovery source run ID")
            return source
    return None


def full_research_session_hold(profile, state, *, now):
    """Do not occupy the sole producer with research during the other market's session.

    The existing lock and attempt key remain intact. In particular, a KR pre-open
    full run must not starve the last US execution refreshes while it runs for
    hours. Use the same verified session resolver as the consumers, not a fixed
    KST cutoff (DST, holidays and early closes differ).
    """
    from tradingagents.execution.refresh_runtime import execution_refresh_enabled
    from tradingagents.execution.paper_runtime import _runtime_session

    if not execution_refresh_enabled(state):
        return None
    other_market = {"kr": "us", "us": "kr"}.get(str(profile).lower())
    if other_market is None:
        return "AWAITING_OTHER_MARKET_CALENDAR"
    try:
        session = _runtime_session(market=other_market, now_local=now)
    except Exception:
        return "AWAITING_OTHER_MARKET_CALENDAR"
    if not isinstance(session, dict):
        return "AWAITING_OTHER_MARKET_CALENDAR"
    if session.get("is_open") is True and session.get("phase") == "regular":
        return "DEFERRED_FOR_OTHER_MARKET_SESSION"
    if session.get("is_open") is False and session.get("phase") == "closed":
        return None
    return "AWAITING_OTHER_MARKET_CALENDAR"


def run_due(archive, state, *, now=None, dry_run=False, research_only=False, catch_up_market=None):
    from tradingagents.scheduled.automation_calendar import automated_market_session_status
    from tradingagents.scheduled.runner import _iter_run_manifests_desc
    from tradingagents.execution.research_runtime import research_lane_enabled
    from tradingagents.execution.refresh_runtime import execution_lane_enabled, execution_refresh_enabled

    now = datetime.now(ZoneInfo("Asia/Seoul")) if now is None else now
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Aware local automation clock required")
    # The watchdog's wall clocks and session keys are explicitly Korean-local.
    # Independent research supplies UTC; normalize the instant at this boundary
    # before selecting targets or touching their existing attempt receipts.
    now = now.astimezone(ZoneInfo("Asia/Seoul"))
    watchdog = script("scheduled_actions_watchdog")
    # Refresh before Work, leaving time for the minute launcher tick and
    # collection without extending input validity. The first US cloud slot
    # retains its separate New York execution-checkpoint alignment below.
    targets = watchdog.due_targets(
        now, market_status_resolver=automated_market_session_status,
        kr_overlay_checkpoints=KR_WORK_OVERLAY_CHECKPOINTS,
        us_overlay_checkpoints=US_WORK_OVERLAY_CHECKPOINTS,
    )
    if catch_up_market is not None:
        if not research_only or catch_up_market not in {"kr", "us"}:
            raise ValueError("Daily catch-up requires the independent research lane")
        # Explicit operator recovery of this day's missed window. Only target
        # selection uses its original clock; workers, data and receipts use now.
        # Never roll a missed slot into a different day or reset its budget.
        cutoff = wall_time(10, 15) if catch_up_market == "kr" else wall_time(8, 0, 1)
        if not cutoff <= now.time().replace(tzinfo=None) < wall_time(17, 45):
            raise ValueError("Daily catch-up is outside the original session recovery window")
        anchor = now.replace(hour=4 if catch_up_market == "kr" else 8,
                             minute=45 if catch_up_market == "kr" else 0, second=0, microsecond=0)
        targets = [target for target in watchdog.due_targets(anchor, market_status_resolver=automated_market_session_status)
                   if target.workflow_file == "daily-codex-analysis.yml" and target.inputs.get("profile") == catch_up_market]
        if len(targets) != 1:
            raise ValueError("No original daily target exists for catch-up")
    # An overdue US retry must not get the sole research lane ahead of today's
    # KR first attempt. Keep original window keys, counts and calendar guards.
    targets.sort(key=lambda target: target.window_start_kst, reverse=True)
    manifests = None
    decisions = []
    for target in targets:
        if target.workflow_file not in {"daily-codex-analysis.yml", "intraday-overlay-refresh.yml"}:
            continue
        full_target = target.workflow_file == "daily-codex-analysis.yml"
        if research_only and not full_target:
            continue
        if full_target and not research_only and research_lane_enabled(state):
            decisions.append({"target": target.name, "status": "DELEGATED_TO_RESEARCH_LANE"})
            continue
        window_start = local_target_window_start(target, now=now)
        if now < window_start:
            decisions.append({"target": target.name, "status": "AWAITING_EXECUTION_CHECKPOINT"})
            continue
        if manifests is None:
            manifests = [m for m, _ in _iter_run_manifests_desc(
                archive, project=_scheduler_manifest_view, read_workers=4)]
        if any(completed_target(m, target, window_start=window_start, now=now, archive=archive) for m in manifests):
            decisions.append({"target": target.name, "status": "RESEARCH_COMPLETE"})
            continue
        # Budget is per market/session, including Friday US work after KST midnight.
        key = hashlib.sha256(f"{target.name}:{target.window_start_kst.isoformat()}".encode()).hexdigest()
        receipt_path = state / "attempts" / f"{key}.json"
        receipt = read_json(receipt_path, {})
        attempts = int(receipt.get("attempts", 0))
        manual_receipt = read_json(state / "finalization-recovery" / f"{key}.json", {})
        manual_attempts = manual_receipt.get("attempts", 0)
        if isinstance(manual_attempts, bool) or not isinstance(manual_attempts, int) or manual_attempts < 0:
            raise ValueError("Invalid finalization recovery attempt budget")
        integrity_attempts = read_json(state / "research-integrity-recovery" / f"{key}.json", {}).get("attempts", 0)
        if isinstance(integrity_attempts, bool) or not isinstance(integrity_attempts, int) or integrity_attempts < 0:
            raise ValueError("Invalid research integrity recovery attempt budget")
        manual_attempts += integrity_attempts
        last = receipt.get("started_at")
        last_started = datetime.fromisoformat(last) if last else None
        # Preserve the original slot key and cumulative budget. A legacy successful
        # pre-checkpoint snapshot alone must not delay the first real refresh.
        early_success = (window_start > target.window_start_kst and last_started
                         and last_started < window_start and receipt.get("exit_code") == 0)
        cooling_down = last_started and now - last_started < timedelta(minutes=60) and not early_success
        if attempts + manual_attempts >= target.max_failed_attempts or cooling_down:
            decisions.append({"target": target.name, "status": "RETRY_BUDGET_OR_COOLDOWN"})
            continue
        if target.workflow_file == "daily-codex-analysis.yml":
            newer = [other for other in targets if other.workflow_file == "daily-codex-analysis.yml"
                     and other.window_start_kst > target.window_start_kst
                     and other.inputs.get("profile") != target.inputs.get("profile")]
            if any(not any(completed_target(m, other, now=now, archive=archive) for m in manifests)
                   for other in newer):
                decisions.append({"target": target.name, "status": "DEFERRED_FOR_NEXT_MARKET_RESEARCH"})
                continue
            hold = full_research_session_hold(target.inputs["profile"], state, now=now)
            if hold:
                decisions.append({"target": target.name, "status": hold})
                continue
        else:
            # Like minute refreshes, scheduled overlays need completed research
            # before admission. An absent/stale baseline is a dependency wait,
            # not a failed worker attempt. Keep the executor's universe, holding
            # and artifact checks authoritative; never pin this observed source.
            try:
                from tradingagents.scheduled.runner import _resolve_latest_full_overlay_baseline_manifest
                baseline = _resolve_latest_full_overlay_baseline_manifest(
                    archive, market=target.inputs["profile"].upper(), now=now,
                    write_discovery_index=False, partial_required_tickers=())
            except Exception as exc:
                decisions.append({"target": target.name, "status": "OVERLAY_BASELINE_UNVERIFIED",
                                  "error_type": type(exc).__name__})
                continue
            if baseline is None:
                decisions.append({"target": target.name, "status": "WAITING_RESEARCH_BASELINE"})
                continue
        decisions.append({"target": target.name, "status": "DUE"})
        if dry_run:
            continue
        profile = target.inputs["profile"]
        config = ROOT / "config" / ("scheduled_analysis_korea.toml" if profile == "kr" else "scheduled_analysis.toml")
        # An infrastructure admission failure has not started any model work.
        # Keep the existing research budget intact so a repaired volume can be
        # used in this same window. Historical failed attempts are never reset.
        from tradingagents.scheduled.config import load_scheduled_config
        admission_error = None
        try:
            workspace = load_scheduled_config(config).llm.codex_workspace_dir
            require_storage_headroom(archive, state, workspace)
        except LocalStorageHeadroomError:
            from tradingagents.notifications.local import queue_failure
            queue_failure(state, stage="preflight", source_key=key,
                          error_type="LocalStorageHeadroomError", finished_at=now.isoformat())
            decisions[-1]["status"] = "STORAGE_BLOCKED"
            return decisions
        except Exception as exc:
            # Configuration/IO errors retain the original terminal receipt and
            # notification path; only known storage shortages defer admission.
            admission_error = exc
        recovery_note = ({"recovery": "MISSED_WINDOW_CATCHUP", "original_window_start": target.window_start_kst.isoformat()}
                         if catch_up_market else {})
        mode = "full" if full_target else "overlay_only"
        args = [sys.executable, "-u", "-m", "tradingagents.scheduled", "--config", str(config),
                "--archive-dir", str(archive), "--run-mode", mode, "--skip-site-build", "--strict",
                "--label", f"local-scheduler-{profile}-{mode}"]
        if mode == "full":
            args.append("--disable-execution-refresh")
        elif execution_refresh_enabled(state):
            args.append("--lightweight-execution-refresh")
        stage = "preflight" if mode == "full" else "analysis"
        exit_code, error_type = 1, "WorkerInterrupted"
        producer = ExitStack()
        attempt_started = False
        try:
            if not full_target and execution_lane_enabled(state):
                try:
                    producer.enter_context(interprocess_file_lock(state / "execution-refresh.lock", timeout=0))
                except TimeoutError:
                    decisions[-1]["status"] = "EXECUTION_PRODUCER_BUSY"
                    return decisions
            atomic_write_json(receipt_path, {"target": target.name, "attempts": attempts + 1,
                                            "started_at": now.isoformat(), "status": "STARTED", **recovery_note})
            attempt_started = True
            if admission_error is not None:
                raise admission_error
            require_storage_headroom(archive, state, workspace)
            capture_path = None
            if mode == "full":
                capture_path = (read_json(state / "runtime-settings.json", {}) or {}).get("daily_history_capture_db")
                if capture_path is not None:
                    if not isinstance(capture_path, str) or not Path(capture_path).is_absolute():
                        raise ValueError("Local daily_history_capture_db must be an absolute private path")
                source = partial_target_source(manifests, target, window_start=window_start, now=now)
                if source:
                    # Never fall back to full research if source compatibility
                    # or artifact validation rejects this failed-only recovery.
                    args.extend(["--resume-from-run", source])
                preflight(config)
            stage = "analysis"
            child_options = {"env": {**os.environ, "TRADINGAGENTS_RESEARCH_PRICE_CAPTURE_DB": capture_path}} if capture_path else {}
            result = subprocess.run(args, cwd=ROOT, check=False, timeout=12 * 3600, **child_options)
            exit_code, error_type = result.returncode, "WorkerExitError"
        except Exception as exc:
            exit_code, error_type = 1, type(exc).__name__
            raise
        finally:
            producer.close()
            if attempt_started:
                finished = datetime.now(timezone.utc).isoformat()
                atomic_write_json(receipt_path, {"target": target.name, "attempts": attempts + 1, "started_at": now.isoformat(),
                                               "finished_at": finished, "exit_code": exit_code,
                                               "stage": stage, "error_type": error_type if exit_code else None, **recovery_note})
                if exit_code:
                    from tradingagents.notifications.local import queue_failure
                    queue_failure(state, stage=stage, source_key=key, error_type=error_type, finished_at=finished)
        # Re-evaluate calendars and archives on the next tick, after a long run.
        return decisions
    if research_only:
        return decisions
    if not any(item["status"] == "DUE" for item in decisions):
        if any(item["status"] in {"WAITING_RESEARCH_BASELINE", "OVERLAY_BASELINE_UNVERIFIED"}
               for item in decisions):
            # The minute fallback uses this same selector and clock. It cannot
            # repair this dependency; avoid rescanning the archive in this tick.
            return decisions
        from tradingagents.execution.refresh_runtime import refresh_due
        refreshes = [] if execution_lane_enabled(state) else refresh_due(archive, state, now=now, dry_run=dry_run)
        decisions.extend(refreshes)
        if refreshes:
            return decisions
        if any(item["status"] in {"DEFERRED_FOR_OTHER_MARKET_SESSION", "AWAITING_OTHER_MARKET_CALENDAR",
                                 "DEFERRED_FOR_NEXT_MARKET_RESEARCH"}
               for item in decisions):
            return decisions  # Do not replace deferred research with another long collector.
        from tradingagents.local_advisory_recovery import recover_due
        decisions.extend(recover_due(archive, state, watchdog=watchdog, targets=targets, now=now, dry_run=dry_run))
    return decisions


def preflight(config_path):
    from tradingagents.scheduled.config import load_scheduled_config
    from tradingagents.llm_clients.codex_preflight import run_codex_preflight

    config = load_scheduled_config(config_path)
    for model in set(getattr(config.llm, f"{role}_model") for role in ("deep", "quick", "output", "writer", "judge")):
        result = run_codex_preflight(model=model, codex_binary=config.llm.codex_binary, request_timeout=60,
                                    workspace_dir=config.llm.codex_workspace_dir, cleanup_threads=True, fallback_models=())
        if result.fallback_used or result.resolved_model != model:
            raise ValueError("Local preflight did not select the configured exact model")
    os.environ["TRADINGAGENTS_CODEX_PREFLIGHT_OK"] = "1"


_FINGERPRINT_INDEX = "archive-fingerprint-index.json"
# A file rewritten within the same clock tick keeps its size and mtime. Only
# trust a cached digest once the file has been quiet for longer than that.
_FINGERPRINT_QUIET_NS = 2_000_000_000


def _fingerprint_index_path(state=None):
    root = state or os.getenv("TRADINGAGENTS_SCHEDULED_CONSUMER_STATE_ROOT")
    return Path(root) / _FINGERPRINT_INDEX if root else None


def _file_digest(path, index, seen, *, now_ns):
    """SHA-256 of one outbox file, re-reading it only when its stat changed."""
    key = str(path)
    info = path.stat()
    cached = index.get(key)
    if (isinstance(cached, list) and len(cached) == 3 and cached[0] == info.st_size
            and cached[1] == info.st_mtime_ns and isinstance(cached[2], str)):
        seen[key] = cached
        return cached[2]
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    if now_ns - info.st_mtime_ns > _FINGERPRINT_QUIET_NS:
        seen[key] = [info.st_size, info.st_mtime_ns, value]
    return value


def archive_fingerprint(archive, state=None):
    """Content fingerprint of the durable outbox.

    Per-file digests are cached by (size, mtime) under the local state
    directory, so an unchanged archive costs directory listings and stats
    instead of re-reading every historical manifest from a slow disk.
    """
    from tradingagents.scheduled.strategy_research_prices import price_epoch

    index_path = _fingerprint_index_path(state)
    try:
        index = read_json(index_path, {}) if index_path is not None else {}
    except (OSError, ValueError):
        index = {}
    index = index if isinstance(index, dict) else {}
    seen: dict = {}
    now_ns = time.time_ns()
    digest = hashlib.sha256()
    digest.update(json.dumps(price_epoch(datetime.now(timezone.utc))).encode())
    # Finished manifests and final Work publications are the durable outbox.
    # Incomplete ticker output never makes an unchanged report look delivered.
    roots = {"research": archive,
             "youtube": Path(os.getenv("TRADINGAGENTS_YOUTUBE_ARCHIVE_DIR") or archive / "youtube-archive"),
             "prism": Path(os.getenv("TRADINGAGENTS_PRISM_TELEGRAM_ARCHIVE_DIR") or archive / "prism-telegram-archive")}
    manifest_names = {"research": "run.json", "youtube": "youtube_run.json", "prism": "prism_telegram_run.json"}
    for label, root in roots.items():
        paths = list((root / "runs").glob(f"*/*/{manifest_names[label]}"))
        if label == "research":
            paths += list((root / "runs").glob("*/*/operator-production-admission.json"))
            paths += list((root / "runs").glob("*/*/operator-integrity-budget.json"))
            paths += list((root / "work-reports").glob("*/latest.json"))
            paths += list((root / "work-reports").glob("*/historical-events/*.json"))
        overlay_hours = {}
        for path in sorted(paths):
            # Minute execution overlays land every one to three minutes in a
            # session. Hashing each one restarted the multi-hour site build all
            # day and re-read thousands of manifests from the archive disk.
            # They still reach the site, at most one rebuild per market-hour.
            match = _FRESHNESS_OVERLAY_RUN.match(path.parent.name) if label == "research" else None
            if match:
                overlay_hours[match.group(2)] = max(overlay_hours.get(match.group(2), ""), match.group(1))
                continue
            digest.update(f"{label}:{path.relative_to(root).as_posix()}".encode())
            digest.update(_file_digest(path, index, seen, now_ns=now_ns).encode())
        for market, hour in sorted(overlay_hours.items()):
            digest.update(f"{label}:freshness-overlay:{market}:{hour}".encode())
    if index_path is not None and seen != index:
        try:
            atomic_write_json(index_path, seen)
        except OSError:
            pass  # The cache is an optimization; the fingerprint is already computed.
    return digest.hexdigest()


_FRESHNESS_OVERLAY_RUN = re.compile(r"^(\d{8}T\d{2})\d{4}_local-freshness-(kr|us)-overlay$")


def git_run(args, *, input=None, env=None):
    result = subprocess.run(["git", *args], input=input, env=env, capture_output=True, text=True, check=False, timeout=180)
    if result.returncode:
        raise RuntimeError("Publication Git operation failed: " + result.stderr.strip()[:300])
    return result.stdout.strip()


def push_site(site, state):
    """Publish only generated public output, with a non-forcing branch advance."""
    if not (site / "index.html").is_file() or not (site / "pages-snapshot.json").is_file():
        raise ValueError("Site is incomplete")
    for path in site.rglob("*"):
        if path.is_symlink() or any(part in {".git", "portfolio-private", ".env", "api_keys.json"} for part in path.relative_to(site).parts):
            raise ValueError("Unexpected private or linked publication input")
        if path.suffix.lower() in {".sqlite", ".db", ".session", ".pem"}:
            raise ValueError("Unexpected private publication file")
    (site / ".nojekyll").write_bytes(b"")
    bare = state / "pages.git"
    if not bare.exists():
        git_run(["init", "--bare", str(bare)])
        git_run([f"--git-dir={bare}", "remote", "add", "fork", f"https://github.com/{REPOSITORY}.git"])
    prefix = [f"--git-dir={bare}"]
    remote = git_run([*prefix, "ls-remote", "fork", "refs/heads/gh-pages"])
    head = remote.split()[0] if remote else None
    if head:
        git_run([*prefix, "fetch", "fork", "refs/heads/gh-pages"])
        # Guard against rollback at the branch itself, even if the CDN is behind.
        live = json.loads(git_run([*prefix, "show", f"{head}:pages-snapshot.json"]))
        candidate = read_json(site / "pages-snapshot.json")
        if not script("pages_snapshot").should_deploy(candidate, live)[0]:
            raise ValueError("Publication superseded at the Pages branch")
    env = {**os.environ, "GIT_INDEX_FILE": str(state / "pages.index"),
           "GIT_AUTHOR_NAME": "TradingAgents local automation", "GIT_AUTHOR_EMAIL": "automation@users.noreply.github.com",
           "GIT_COMMITTER_NAME": "TradingAgents local automation", "GIT_COMMITTER_EMAIL": "automation@users.noreply.github.com"}
    git_run([*prefix, "read-tree", "--empty"], env=env)
    # Generated artifacts are verified byte-for-byte against Pages. Windows
    # autocrlf must not rewrite their bytes when staging the publication tree.
    git_run(["-c", "core.autocrlf=false", "-C", str(site), *prefix, f"--work-tree={site}", "add", "--all", "."], env=env)
    tree = git_run([*prefix, "write-tree"], env=env)
    def read_staged_blob(path):
        return subprocess.check_output(["git", *prefix, "cat-file", "blob", f"{tree}:{path}"], timeout=30)

    dashboard_paths = git_run([*prefix, "ls-tree", "-r", "--name-only", tree, "--", "autotrader"]).splitlines()
    from tradingagents.execution.public_autotrader_dashboard import verify_public_autotrader_files

    autotrader_artifacts = verify_public_autotrader_files(dashboard_paths, read_staged_blob)
    staged_snapshot = json.loads(read_staged_blob("pages-snapshot.json"))
    if autotrader_artifacts or "autotrader_artifacts" in staged_snapshot:
        if autotrader_artifacts:
            staged_snapshot["autotrader_artifacts"] = autotrader_artifacts
        else:
            staged_snapshot.pop("autotrader_artifacts")
        atomic_write_json(site / "pages-snapshot.json", staged_snapshot)
        git_run(["-c", "core.autocrlf=false", "-C", str(site), *prefix, f"--work-tree={site}",
                 "add", "--", "pages-snapshot.json"], env=env)
        tree = git_run([*prefix, "write-tree"], env=env)
        if json.loads(read_staged_blob("pages-snapshot.json")) != staged_snapshot:
            raise ValueError("Staged Pages snapshot changed during autotrader binding")
    commit = git_run([*prefix, "commit-tree", tree, *(["-p", head] if head else [])], input="Local public report snapshot\n", env=env)
    git_run([*prefix, "push", "fork", f"{commit}:refs/heads/gh-pages"])
    return commit


def verify_live(site):
    snapshot = script("pages_snapshot").fetch_live_snapshot(PUBLIC_BASE)
    if not isinstance(snapshot, dict) or snapshot != read_json(site / "pages-snapshot.json"):
        return False
    # Check exact report and strategy bytes; a successful push is not delivery.
    relatives = ["mobile/strategy.json", "reports/history.json", "reports/index.html"]
    for surface in ("kr", "us", "youtube", "prism"):
        report_root = f"work/v1/{surface}/report"
        relatives.extend(f"{report_root}/{name}" for name in ("latest.json", "history.json", "index.html"))
        latest = read_json(site / report_root / "latest.json", {})
        if latest.get("report_sha256"):
            event = f"{report_root}/events/{latest['report_sha256']}.json"
            if not (site / event).is_file():
                return False
            relatives.append(event)
    for relative in relatives:
        path = site / relative
        if path.is_file():
            from urllib.request import Request, urlopen
            from uuid import uuid4
            request = Request(f"{PUBLIC_BASE}/{relative}?verify={uuid4().hex}", headers={"Cache-Control": "no-cache"})
            with urlopen(request, timeout=30) as response:
                if response.read(path.stat().st_size + 1) != path.read_bytes():
                    return False
    artifacts = snapshot.get("autotrader_artifacts")
    if artifacts is not None:
        from urllib.request import Request, urlopen
        from uuid import uuid4

        from tradingagents.execution.public_autotrader_dashboard import verify_public_autotrader_files

        def read_public_artifact(path):
            size = artifacts[path]["size"]
            if type(size) is not int or not 0 < size <= 1_000_000:
                raise ValueError("Invalid autotrader artifact size")
            request = Request(f"{PUBLIC_BASE}/{path}?verify={uuid4().hex}", headers={"Cache-Control": "no-cache"})
            with urlopen(request, timeout=30) as response:
                return response.read(size + 1)

        try:
            if not isinstance(artifacts, dict) or not artifacts:
                return False
            return verify_public_autotrader_files(list(artifacts), read_public_artifact) == artifacts
        except (ValueError, TypeError, KeyError):
            return False
    return True


def wait_for_live_publication(site):
    # Pages deploys after the push. A single immediate check can stay pending
    # forever when each following tick first rebuilds a newer producer snapshot.
    # Keep the publication lock and exact-byte checks; never rebuild or dispatch
    # again within this bounded propagation window. Errors use the normal path.
    for attempt in range(7):
        if verify_live(site):
            return True
        if attempt < 6:
            time.sleep(15)
    return False


def ensure_branch_pages(state):
    settings = json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/pages"], text=True, timeout=30))
    if settings.get("build_type") == "legacy" and settings.get("source") == {"branch": "gh-pages", "path": "/"}:
        return
    backup = state / "previous-pages.json"
    if not backup.exists():
        atomic_write_json(backup, settings)
    payload = {"build_type": "legacy", "source": {"branch": "gh-pages", "path": "/"}}
    subprocess.run(["gh", "api", "--method", "PUT", f"repos/{REPOSITORY}/pages", "--input", "-"],
                   input=json.dumps(payload), text=True, check=True, timeout=30)
    settings = json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/pages"], text=True, timeout=30))
    if settings.get("build_type") != "legacy" or settings.get("source") != payload["source"]:
        raise ValueError("Independent Pages publishing source was not applied")



def _work_report_bindings(archive, *surfaces):
    bindings = []
    for market in surfaces or ("kr", "us", "youtube", "prism"):
        report = read_json(Path(archive) / "work-reports" / market / "latest.json")
        if report:
            bindings.append({"surface": market, "event_id": report["event_id"], "report_sha256": report["report_sha256"]})
    return bindings


def _verify_superseded_work_report(archive, *, surface, event_id, report_sha256):
    """A report replaced during the build must still be an intact, content-addressed event."""
    from tradingagents.work.runtime import validate_work_report

    path = Path(archive) / "work-reports" / surface / "events" / f"{str(report_sha256).lower()}.json"
    report = read_json(path)
    if not isinstance(report, dict):
        raise ValueError("Superseded Work report event is missing")
    validate_work_report(report)
    if (report.get("surface") != surface or report.get("event_id") != event_id
            or str(report.get("report_sha256") or "").lower() != str(report_sha256).lower()):
        raise ValueError("Superseded Work report event does not match the build binding")

def publish(archive, state, runtime_dir, *, rebuild=False, publication_locked=False, reports_only=False):
    from tradingagents.notifications.local import reconcile_safely

    reconcile_safely(archive, state, publication_locked=publication_locked)
    fingerprint = archive_fingerprint(archive)
    receipt_path = state / "publication.json"
    receipt = read_json(receipt_path, {})
    site = state / "site"
    bindings = _work_report_bindings(archive)
    missing_advisory = any(
        binding["surface"] in {"youtube", "prism"}
        and not (site / "work" / "v1" / binding["surface"] / "report" / "latest.json").is_file()
        for binding in bindings
    )
    # Finish the exact pushed generation before replacing it with newer inputs.
    # A slow Pages deployment can outlast the bounded propagation wait. The
    # committed snapshot also guards against a partially overwritten local build.
    resume_pending = False
    if receipt.get("status") == "PAGES_PENDING" and receipt.get("commit") and not rebuild:
        relatives = ("pages-snapshot.json", "mobile/strategy.json",
                     "work/v1/kr/report/latest.json", "work/v1/us/report/latest.json")
        if all((site / relative).is_file() for relative in relatives):
            resume_pending = all(json.loads(git_run([
                f"--git-dir={state / 'pages.git'}", "show", f"{receipt['commit']}:{relative}"]))
                == read_json(site / relative) for relative in relatives)
    if receipt.get("fingerprint") == fingerprint and receipt.get("status") == "DELIVERY_VERIFIED" and not rebuild and not reports_only and not missing_advisory:
        complete_handoffs(site, runtime_dir, receipt)
        return receipt
    if not resume_pending and (receipt.get("fingerprint") != fingerprint or not receipt.get("commit")
                               or receipt.get("status") in {"BUILDING", "BUILD_FAILED"} or rebuild or reports_only or missing_advisory):
        from tradingagents.scheduled.config import load_scheduled_config
        from tradingagents.scheduled.site import build_site

        config = load_scheduled_config(ROOT / "config" / "scheduled_analysis.toml")
        # The public branch keeps the last verified generation during a build,
        # but the local site is mutable. Never leave its previous verified stamp
        # attached to a partial tree after a worker exits or the host restarts.
        atomic_write_json(receipt_path, {**receipt, "status": "BUILDING",
                                        "build_started_at": datetime.now(timezone.utc).isoformat()})
        # Bind the Work reports the build reads now. A report published while a
        # long build runs must not fail verification of the site built from the
        # previous one; the changed outbox fingerprint rebuilds it next run.
        try:
            pinned_reports = {item["surface"]: item["report_sha256"] for item in bindings}
            if reports_only:
                refresh_report_history(archive, state, receipt, pinned_reports=pinned_reports)
            else:
                # Every Work and mobile page reads the generation bound above, never
                # a later ``latest.json``.
                build_site(archive, site, config.site,
                           pinned_work_reports=pinned_reports)
                from tradingagents.execution.prism_autotrader import load_autotrader_policy
                from tradingagents.execution.public_autotrader_dashboard import build_public_autotrader_dashboard

                try:
                    dashboard_mode = load_autotrader_policy(state / "autotrader").mode
                except (OSError, TypeError, ValueError):
                    dashboard_mode = None
                build_public_autotrader_dashboard(archive, site, mode=dashboard_mode)
            # Preserve exact Work hashes and existing reference-only lineage rules.
            verifier = script("verify_work_pages_handoff")
            for binding in bindings:
                if _work_report_bindings(archive, binding["surface"]) == [binding]:
                    verifier.verify_latest_report(archive, **binding)
                else:
                    _verify_superseded_work_report(archive, **binding)
                verifier.verify_built_site(site, **binding)
            revision = git_run(["-C", str(ROOT), "rev-parse", "HEAD"]) if (ROOT / ".git").exists() else os.environ["TRADINGAGENTS_SOURCE_SHA"]
            script("pages_snapshot").create_snapshot(site, repository=REPOSITORY, workflow="Local Automation",
                                                    run_id=time.time_ns() // 1_000_000, run_attempt=1, commit_sha=revision,
                                                    require_strategy_payload=True)
            live = script("pages_snapshot").fetch_live_snapshot(PUBLIC_BASE)
            if not script("pages_snapshot").should_deploy(read_json(site / "pages-snapshot.json"), live)[0]:
                raise ValueError("Publication would roll back the live site")
            commit = push_site(site, state)
        except BaseException as exc:
            # Leave a receipt the health check can read; the next run still rebuilds from BUILD_FAILED.
            if isinstance(exc, Exception):
                atomic_write_json(receipt_path, {**receipt, "status": "BUILD_FAILED",
                                                "failed_at": datetime.now(timezone.utc).isoformat(),
                                                "error": f"{type(exc).__name__}: {exc}"[:500]})
            raise
        # A history-only publication must not acknowledge newer research inputs
        # that were not rebuilt. The normal publisher will still observe them.
        receipt = {"status": "PAGES_PENDING", "fingerprint": receipt["fingerprint"] if reports_only else fingerprint,
                   "commit": commit, "pushed_at": datetime.now(timezone.utc).isoformat()}
        atomic_write_json(receipt_path, receipt)
    ensure_branch_pages(state)
    # The public AI mirror is also independent of Actions/Pages edge availability.
    mirror = script("publish_ai_context")
    if not receipt.get("mirror_verified"):
        previous_token = os.environ.get("GH_TOKEN")
        os.environ["GH_TOKEN"] = previous_token or subprocess.check_output(["gh", "auth", "token"], text=True).strip()
        try:
            files = {name: (site / "ai" / name).read_bytes() for name in mirror.FILES | {"manifest.json"}}
            mirror.publish((json.loads(files["manifest.json"]), files))
        finally:
            if previous_token is None:
                os.environ.pop("GH_TOKEN", None)
            else:
                os.environ["GH_TOKEN"] = previous_token
        receipt["mirror_verified"] = True
        atomic_write_json(receipt_path, receipt)
    if wait_for_live_publication(site):
        receipt.update(status="DELIVERY_VERIFIED", verified_at=datetime.now(timezone.utc).isoformat(), public_url=PUBLIC_BASE)
        atomic_write_json(receipt_path, receipt)
        complete_handoffs(site, runtime_dir, receipt)
        reconcile_safely(archive, state, publication_locked=publication_locked)
    return receipt


def refresh_report_history(archive, state, receipt, *, pinned_reports=None):
    """Extend an exactly committed site under the existing publication lock."""
    if receipt.get("status") != "DELIVERY_VERIFIED" or not receipt.get("commit"):
        raise ValueError("History publication requires a verified base publication")
    site = state / "site"
    prefix = [f"--git-dir={state / 'pages.git'}", f"--work-tree={site}"]
    env = {**os.environ, "GIT_INDEX_FILE": str(state / "pages.index")}
    git_run(["-c", "core.autocrlf=false", *prefix, "diff", "--exit-code", "--no-ext-diff", receipt["commit"], "--"], env=env)
    if git_run([*prefix, "ls-files", "--others", "--exclude-standard"], env=env).strip():
        raise ValueError("History publication base has uncommitted files")
    # Market reports are bound to the committed execution/strategy generation.
    # Advisory reports have independent canonical publication and validation;
    # their arrival must not prevent delivery of the requested report history.
    for surface in ("kr", "us"):
        original = archive / "work-reports" / surface / "latest.json"
        current = site / "work" / "v1" / surface / "report" / "latest.json"
        if original.exists() != current.exists() or (original.exists() and original.read_bytes() != current.read_bytes()):
            raise ValueError("History publication cannot advance a changed latest report")
    from tradingagents.work.site import _publish_latest_report
    for surface in ("kr", "us", "youtube", "prism"):
        _publish_latest_report(root=site / "work" / "v1", archive_dir=archive,
                               surface=surface, url_prefix=f"{PUBLIC_BASE}/work/v1", pinned_work_reports=pinned_reports)
    from tradingagents.scheduled.config import load_scheduled_config
    from tradingagents.scheduled.site import publish_daily_report_history
    publish_daily_report_history(archive, site, load_scheduled_config(ROOT / "config" / "scheduled_analysis.toml").site)


def complete_handoffs(site, runtime_dir, publication):
    for path in (runtime_dir / "handoffs").glob("*/*.json"):
        receipt = read_json(path)
        if receipt.get("status") != "LOCAL_PUBLISH_PENDING":
            continue
        report = read_json(site / "work" / "v1" / receipt["surface"] / "report" / "latest.json", {})
        if report.get("event_id") == receipt.get("event_id") and report.get("report_sha256") == receipt.get("report_sha256"):
            receipt.update(status="DELIVERY_VERIFIED", external_delivery_verified=True,
                           verified_at=publication["verified_at"], publication_commit=publication["commit"])
            atomic_write_json(path, receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run-due", "publish", "paper", "autotrader", "review", "validate-kis", "strategy-kis", "research-kis", "refresh-kis", "health"))
    parser.add_argument("--archive-dir", type=Path)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--runtime-dir", type=Path)
    parser.add_argument("--isolated-replay", type=Path, help="Use a new or initialized offline KIS replay workspace.")
    parser.add_argument("--replay-action", help="Select the isolated replay action.")
    parser.add_argument("--fixture-input", type=Path, help="Offline replay payload for this action.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--catch-up-market", choices=("kr", "us"),
                        help="Explicit same-day missed research recovery; retain the original slot budget and actual clocks.")
    parser.add_argument("--reports-only", action="store_true",
                        help="Publish validated report history from an unchanged verified site.")
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--review-port", type=int, default=8766)
    args = parser.parse_args()
    if args.isolated_replay is not None:
        if (args.command != "strategy-kis" or not args.replay_action or any(
                (args.archive_dir, args.state_dir, args.runtime_dir, args.dry_run, args.catch_up_market,
                 args.reports_only, args.rebuild))):
            parser.error("Isolated replay requires strategy-kis and --replay-action, with no operational arguments.")
        from tradingagents.execution import isolated_replay
        from tradingagents.execution.kis_demo import DemoError
        try:
            result = isolated_replay.command(args.isolated_replay, args.replay_action, args.fixture_input)
        except TimeoutError:
            result = {"status": "REPLAY_ALREADY_RUNNING", "network_requests_sent": 0, "real_orders_enabled": False}
        except (DemoError, OSError, ValueError, TypeError, KeyError):
            parser.error("Invalid isolated replay workspace, action, or fixture evidence.")
        print(json.dumps(result, ensure_ascii=True))
        return 0
    if args.replay_action or args.fixture_input or not all((args.archive_dir, args.state_dir, args.runtime_dir)):
        parser.error("Provide --archive-dir, --state-dir, and --runtime-dir for an operational command.")
    if args.catch_up_market and args.command != "research-kis":
        parser.error("--catch-up-market requires research-kis")
    if not 1024 <= args.review_port <= 65535:
        parser.error("--review-port must be between 1024 and 65535")
    args.archive_dir = args.archive_dir.resolve()
    args.state_dir = args.state_dir.resolve()
    args.runtime_dir = args.runtime_dir.resolve()
    args.state_dir.mkdir(parents=True, exist_ok=True)
    prepare_environment()
    if args.command in {"run-due", "research-kis", "refresh-kis"} and not args.dry_run:
        observation_root = args.state_dir / "forward-observation"
        if (observation_root / "policy.json").is_file():
            os.environ["TRADINGAGENTS_FORWARD_OBSERVATION_ROOT"] = str(observation_root)
    if args.command in {"run-due", "refresh-kis"} and not args.dry_run:
        observation_source = read_json(args.state_dir / "forward-observation-source.json", {})
        if isinstance(observation_source, dict) and isinstance(database := observation_source.get("database"), str):
            if Path(database).is_absolute():
                os.environ.setdefault("TRADINGAGENTS_SESSION_OBSERVATION_DB", database)
    if args.command in {"run-due", "publish"} and not args.dry_run:
        os.environ["TRADINGAGENTS_LOCAL_PAPER_STATE_DIR"] = str(args.state_dir)
    # Independent lanes never acquire the minute producer lock. Research writes
    # new analyses; existing consumers retain their own broker/state ownership.
    if args.command == "refresh-kis":
        from tradingagents.execution.refresh_runtime import execution_lane_enabled, refresh_due
        try:
            with interprocess_file_lock(args.state_dir / "execution-refresh.lock", timeout=0):
                result = (refresh_due(args.archive_dir, args.state_dir, now=datetime.now(timezone.utc), dry_run=args.dry_run)
                          if execution_lane_enabled(args.state_dir) else [{"status": "REFRESH_LANE_DISABLED"}])
        except TimeoutError:
            result = [{"status": "EXECUTION_PRODUCER_BUSY"}]
        print(json.dumps(result, ensure_ascii=True))
        return 0
    if args.command == "research-kis":
        from tradingagents.execution.research_runtime import research_due
        try:
            with interprocess_file_lock(args.state_dir / "research-kis.lock", timeout=0):
                result = research_due(args.archive_dir, args.state_dir, dry_run=args.dry_run, catch_up_market=args.catch_up_market)
        except TimeoutError:
            result = [{"status": "RESEARCH_ALREADY_RUNNING", "broker_orders_sent": 0}]
        print(json.dumps(result, ensure_ascii=True))
        return 0
    if args.command == "strategy-kis":
        if args.dry_run:
            print(json.dumps({"status": "DRY_RUN", "mode": "KIS_DEMO_STRATEGY", "real_orders_enabled": False}))
            return 0
        from tradingagents.execution.demo_runtime import tick
        try:
            receipt = tick(args.archive_dir, args.state_dir / "kis-strategy", args.state_dir / "kis-validation")
            from tradingagents.notifications.strategy import queue_receipt
            try:
                queue_receipt(args.state_dir, receipt)
            except (OSError, TypeError, ValueError):
                print(json.dumps({"notification_status": "OUTBOX_UNVERIFIED", "mode": "KIS_DEMO_STRATEGY"}))
            # Detailed orders/performance belong only in the local read-only UI.
            result = {"mode": receipt["mode"], "checked_at": receipt["checked_at"], "real_orders_enabled": False,
                      "markets": {key: {field: row.get(field) for field in ("status", "blockers", "order_counts", "checked_at")}
                                  for key, row in receipt["markets"].items()}}
        except TimeoutError:
            result = {"status": "DEMO_WORKER_ALREADY_RUNNING", "real_orders_enabled": False}
        print(json.dumps(result, ensure_ascii=True))
        return 0
    if args.command == "validate-kis":
        if args.dry_run:
            print(json.dumps({"status": "DRY_RUN", "mode": "KIS_DEMO", "live_orders_enabled": False}))
            return 0
        validation_state = args.state_dir / "kis-validation"
        try:
            config = json.loads((validation_state / "enabled.json").read_text(encoding="utf-8-sig"))
            enabled = (isinstance(config, dict) and config.get("mode") == "KIS_DEMO_SESSION_VALIDATION"
                       and config.get("enabled") is True and config.get("real_orders_enabled") is False)
        except (OSError, ValueError):
            enabled = False
        if not enabled:
            print(json.dumps({"status": "DISABLED", "mode": "KIS_DEMO", "live_orders_enabled": False}))
            return 0
        from tradingagents.execution.demo_validation import run_campaign
        try:
            result = run_campaign(args.archive_dir, validation_state, run=True)
            from tradingagents.execution.demo_roundtrip import run_roundtrip
            result["roundtrip_validation"] = run_roundtrip(args.archive_dir, validation_state)
        except TimeoutError:
            result = {"status": "VALIDATION_ALREADY_RUNNING", "mode": "KIS_DEMO", "live_orders_enabled": False}
        print(json.dumps(result, ensure_ascii=True))
        return 0
    if args.command == "paper":
        if args.dry_run:
            print(json.dumps({"status": "DRY_RUN", "mode": "LOCAL_PAPER_ONLY", "broker_orders_sent": 0}))
            return 0
        from tradingagents.execution.paper_runtime import tick
        try:
            result = tick(args.archive_dir, args.state_dir / "paper", follow_up_pending=True)
        except TimeoutError:
            result = {"status": "PAPER_ALREADY_RUNNING", "broker_orders_sent": 0}
        print(json.dumps(result, ensure_ascii=True))
        return 0
    if args.command == "health":
        from tradingagents.execution.automation_health import run_health_check

        result = run_health_check(args.archive_dir, args.state_dir, dry_run=args.dry_run)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    if args.command == "autotrader":
        from tradingagents.execution.autotrader_dashboard import publish_autotrader_dashboard
        from tradingagents.execution.prism_autotrader import load_autotrader_policy, run_autotrader_tick

        policy = load_autotrader_policy(args.state_dir / "autotrader")
        if args.dry_run:
            print(json.dumps({
                "status": "DRY_RUN",
                "mode": policy.mode,
                "enabled": policy.enabled,
                "live_orders_confirmed": policy.live_orders_confirmed,
            }))
            return 0
        from tradingagents.execution.prism_autotrader import _stale_source_since
        if _stale_source_since() and policy.mode != "shadow":
            # Broker-facing lanes never run from a revision that could not be
            # re-verified. Health reports the stale revision; the shadow ledger
            # keeps managing its risk exits but opens no new entries.
            print(json.dumps({"status": "SOURCE_REVISION_STALE_NOT_RUN", "mode": policy.mode,
                              "stale_since": _stale_source_since()}))
            return 0
        try:
            result = run_autotrader_tick(args.archive_dir, args.state_dir / "autotrader")
            # Publish in every enabled mode: a halted lane must show why it is
            # halted instead of leaving a stale "100% cash" page behind.
            if policy.enabled is True:
                publish_autotrader_dashboard(args.archive_dir, policy=policy, state_dir=args.state_dir)
        except TimeoutError:
            result = {"status": "AUTOTRADER_ALREADY_RUNNING", "mode": policy.mode}
        print(json.dumps(result, ensure_ascii=False))
        return 0
    if args.command == "review":
        if args.dry_run:
            print(json.dumps({"status": "DRY_RUN", "read_only": True, "broker_orders_sent": 0}))
            return 0
        from tradingagents.charting.server import serve
        serve(archive_dir=args.archive_dir, port=args.review_port,
              db_paths=[args.archive_dir / "performance.sqlite"],
              market_journals={"KR": args.archive_dir / "paper/kr.sqlite", "US": args.archive_dir / "paper/us.sqlite"},
              experiment_registry=args.archive_dir / "experiments.sqlite", paper_status_path=args.archive_dir / "paper/status.json",
              strategy_ledger_dir=args.state_dir / "kis-strategy")
        return 0
    lane_acquired = False
    try:
        # A short pre-report collection owns this same writer lock. Wait for
        # its handoff instead of dropping a whole minute of execution refresh.
        # The producer evaluates current calendars/clocks only after acquisition.
        lock_timeout = 0
        if args.command == "run-due" and not args.dry_run:
            from tradingagents.execution.refresh_runtime import execution_refresh_enabled
            if execution_refresh_enabled(args.state_dir):
                lock_timeout = 60
        with interprocess_file_lock(args.state_dir / f"{args.command}.lock", timeout=lock_timeout):
            lane_acquired = True
            active = drain_actions(args.state_dir, dry_run=args.dry_run)
            if active:
                print(json.dumps({"status": "DRAINING_ACTIONS_WRITERS", "run_ids": active}))
                return 0
            if args.command == "run-due":
                try:
                    if not args.dry_run:
                        from tradingagents.execution.session_observations import scheduled_capture
                        observation_results = scheduled_capture(args.state_dir)
                    else:
                        observation_results = []
                    result = run_due(args.archive_dir, args.state_dir, dry_run=args.dry_run)
                    if observation_results:
                        result += observation_results
                finally:
                    if not args.dry_run:
                        from tradingagents.notifications.local import reconcile_safely
                        # Publication owns completion discovery, including
                        # unchanged verified generations. Do not make the
                        # minute producer scan all historical research/API
                        # records while live observations expire in 120s.
                        # Existing events and independent failures still drain.
                        reconcile_safely(args.archive_dir, args.state_dir, discover_completions=False)
            elif args.dry_run:
                result = {"fingerprint": archive_fingerprint(args.archive_dir), "status": "DRY_RUN"}
            else:
                try:
                    result = publish(args.archive_dir, args.state_dir, args.runtime_dir,
                                     rebuild=args.rebuild, publication_locked=True,
                                     **({"reports_only": True} if args.reports_only else {}))
                except Exception as exc:
                    from tradingagents.notifications.local import queue_failure, reconcile_safely
                    # Daily identity and incident cooldown prevent a five-minute
                    # publisher retry from flooding the user's phone.
                    day = datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
                    queue_failure(args.state_dir, stage="publish", source_key=day,
                                  error_type=type(exc).__name__, finished_at=datetime.now(timezone.utc).isoformat())
                    reconcile_safely(args.archive_dir, args.state_dir, publication_locked=True)
                    raise
            print(json.dumps(result, ensure_ascii=False))
    except TimeoutError:
        if lane_acquired:
            raise
        print(json.dumps({"status": "LANE_ALREADY_RUNNING"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
