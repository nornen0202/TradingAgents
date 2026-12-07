"""Replay original scheduled judgments through the CLI's two scorecards."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import re
from uuid import uuid4
from zoneinfo import ZoneInfo

import pandas as pd

from tradingagents.atomic_io import atomic_write_json
from tradingagents.backtest import _day, _digest, _published_data, _rating, _write_outputs
from tradingagents.dataflows.integrity import safe_symbol, session_date
from tradingagents.dataflows.market_policy import aware_datetime
from tradingagents.dataflows.vendor_exceptions import VendorInputError
from tradingagents.decision_provenance import research_origin
from tradingagents.eval.decision_scores import aggregate, evaluation_sessions, score_decision, yahoo_bars
from tradingagents.scheduled.strategy_research_sources import _decision, _read
from tradingagents.schemas.decision import is_conviction_score

MARKETS = {"KR": ("Asia/Seoul", "069500.KS"), "US": ("America/New_York", "SPY")}
_RUN = re.compile(r"\d{8}T\d{6}_[A-Za-z0-9_-]+")
_LEGACY_GRADES = {"REDUCE": "UNDERWEIGHT", "AVOID": "NO_TRADE", "RESEARCH": "REVIEW"}
_GRADES = {"BUY", "OVERWEIGHT", "HOLD", "UNDERWEIGHT", "SELL", "NO_TRADE", "REVIEW", *_LEGACY_GRADES}


def _run_ids(root, start, end):
    # Run IDs carry the start clock. Pad for midnight, deployments and runs
    # that wrap the requested first day. The actual row clock controls inclusion.
    first, last = start - timedelta(days=7), end + timedelta(days=2)
    for folder in [root, *(root / str(year) for year in range(first.year, last.year + 1))]:
        for path in sorted(folder.iterdir()) if folder.is_dir() else ():
            if _RUN.fullmatch(path.name) and first.strftime("%Y%m%d") <= path.name[:8] <= last.strftime("%Y%m%d"):
                yield path.name, path


def _judgment_ticker(row, market, *, strict=False):
    if strict and not isinstance(row.get("ticker"), str):
        raise VendorInputError("Ticker is missing or invalid.")
    ticker = safe_symbol(row["ticker"])
    return ticker.replace(".", "-") if strict and market == "US" else ticker


def _candidate_gap(gaps, reason, row, market):
    if gaps is None or row.get("status") == "skipped":
        return
    try:
        ticker = _judgment_ticker(row, market, strict=True)
    except (KeyError, VendorInputError):
        ticker = None
    if market == "KR" and ticker is not None and re.fullmatch(r"\d{6}", ticker):
        ticker = None
    gaps[reason, ticker] += 1


def _recorded_sectors(manifest, market):
    universe = manifest.get("active_universe")
    if not isinstance(universe, dict) or universe.get("market") != market:
        return None, {}
    recorded_at = aware_datetime(universe.get("asof"))
    candidates = universe.get("candidates")
    if recorded_at is None or not isinstance(candidates, list):
        return None, {}
    sectors = defaultdict(set)
    for candidate in candidates:
        if not isinstance(candidate, dict) or not (sector := _known_sector(candidate.get("sector"))):
            continue
        try:
            ticker = _judgment_ticker(candidate, market, strict=True)
        except (KeyError, VendorInputError):
            continue
        sectors[ticker].add(sector)
    return recorded_at, sectors


def _known_sector(value):
    sector = " ".join(value.casefold().split()) if isinstance(value, str) else ""
    return sector if sector not in {"", "unknown", "n/a", "none"} else None


def _judgments(archive, start, end, cutoff, *, full_market=None, candidate_evidence=None,
               eligible_rows=None, rank_metadata=False):
    """Extract verified judgments, with complete original-run cohorts for a full-market audit."""
    root = (archive / "runs").resolve()
    if not root.is_dir():
        raise ValueError("Archive has no runs directory.")
    inventory = Counter()
    sources = []
    judgments = {}
    claims = defaultdict(set)
    for run_id, path in _run_ids(root, start, end):
        if "overlay" in run_id.lower():
            inventory["오버레이 실행"] += 1
            continue
        if not path.resolve().is_relative_to(root):
            inventory["아카이브 경로 검증 실패 실행"] += 1
            continue
        manifest_path = path / "run.json"
        if full_market is not None and not manifest_path.resolve().is_relative_to(root):
            inventory["아카이브 경로 검증 실패 실행"] += 1
            continue
        manifest, raw = _read(manifest_path)
        if not manifest:
            inventory["완료 원장 없음"] += 1
            continue
        settings = manifest.get("settings")
        if settings is not None and not isinstance(settings, dict):
            inventory["시장 미확인 실행"] += 1
            continue
        mode, _ = research_origin(manifest, {})
        if mode == "overlay_only":
            inventory["오버레이 실행"] += 1
            continue
        settings = manifest.get("settings") or {}
        market = str(settings.get("market") or "").upper()
        if market not in MARKETS:
            inventory["시장 미확인 실행"] += 1
            continue
        if full_market is not None and market != full_market:
            continue
        started, ended = (aware_datetime(manifest.get(field)) for field in ("started_at", "finished_at"))
        if (manifest.get("run_id") != run_id or started is None or ended is None or not started <= ended <= cutoff
                or manifest.get("status") not in {"success", "partial_failure", "partial", "degraded"}):
            inventory["완료 시각·원장 미확인 실행"] += 1
            continue
        inventory["원분석·재시도 실행"] += 1
        sources.append({"run_id": run_id, "market": market, "manifest_sha256": hashlib.sha256(raw).hexdigest()})
        zone = ZoneInfo(MARKETS[market][0])
        recovery = manifest.get("research_recovery")
        finalization = isinstance(recovery, dict) and recovery.get("finalization_only") is True
        gaps = None
        ticker_rows = manifest.get("tickers", [])
        is_full = (settings.get("run_mode") or manifest.get("run_mode")) == "full"
        if candidate_evidence is not None and is_full and not finalization:
            evidence = candidate_evidence.setdefault(run_id, {
                "gaps": Counter(), "keys": set(), "overlaps_date_range": False,
            })
            evidence["overlaps_date_range"] |= started.astimezone(zone).date() <= end and ended.astimezone(zone).date() >= start
            if rank_metadata:
                evidence["rank_published_at"] = ended
                evidence["rank_sectors"] = defaultdict(set)
            gaps = evidence["gaps"]
            if not isinstance(manifest.get("tickers"), list):
                gaps["TICKER_ROSTER_UNVERIFIED", None] += 1
                ticker_rows = []
            summary = manifest.get("summary")
            if isinstance(summary, dict) and type(summary.get("total_tickers")) is int:
                declared = summary["total_tickers"]
                if declared != len(ticker_rows):
                    gaps["TICKER_ROW_COUNT_MISMATCH", None] += abs(declared - len(ticker_rows))
        if not isinstance(ticker_rows, list):
            inventory["판단 형식 결측"] += 1
            continue
        sector_at, sectors = _recorded_sectors(manifest, market) if rank_metadata else (None, {})
        for row_index, row in enumerate(ticker_rows):
            if not isinstance(row, dict):
                inventory["판단 형식 결측"] += 1
                _candidate_gap(gaps, "INVALID_TICKER_ROW", {}, market)
                continue
            kind, _ = research_origin(manifest, row)
            if kind == "overlay_only":
                inventory["오버레이 행"] += 1
                continue
            if kind == "reused_full" or finalization:
                inventory["재시도에서 복사·재발행된 행"] += 1
                continue
            finished = aware_datetime(row.get("finished_at"))
            if finished is None:
                inventory["원판단 완료 시각 결측"] += 1
                _candidate_gap(gaps, "COMPLETION_TIME_UNVERIFIED", row, market)
                continue
            day = finished.astimezone(zone).date()
            if finished > cutoff:
                _candidate_gap(gaps, "COMPLETION_TIME_UNVERIFIED", row, market)
                continue
            if full_market is None and not start <= day <= end:
                continue
            if row.get("status") != "success":
                inventory["판단 생성 실패 행"] += 1
                _candidate_gap(gaps, "ANALYSIS_UNVERIFIED", row, market)
                continue
            if full_market is not None and kind != "full":
                inventory["원분석 출처 미확인 행"] += 1
                continue
            decision = _decision(row)
            began = aware_datetime(row.get("started_at"))
            metrics = row.get("metrics") or {}
            quality_flags = row.get("quality_flags") or []
            try:
                reference = _day(row["trade_date"])
            except (KeyError, ValueError):
                reference = None
            if (not isinstance(decision, dict) or not isinstance(decision.get("rating"), str)
                    or decision["rating"] not in _GRADES
                    or reference is None or reference > day or began is None or not started <= began <= finished <= ended
                    or not isinstance(quality_flags, (list, tuple, str)) or "decision_unvalidated" in quality_flags
                    or not isinstance(metrics, dict) or metrics.get("llm_fallback_calls")):
                inventory["원판단·아티팩트 검증 실패 행"] += 1
                _candidate_gap(gaps, "JUDGMENT_UNVERIFIED", row, market)
                continue
            try:
                ticker = _judgment_ticker(row, market, strict=full_market is not None)
            except (KeyError, VendorInputError):
                inventory["티커 결측·형식 오류"] += 1
                _candidate_gap(gaps, "TICKER_UNVERIFIED", row, market)
                continue
            if market == "KR" and re.fullmatch(r"\d{6}", ticker):
                # A bare code has no historical KOSPI/KOSDAQ qualification.
                inventory["거래소 접미사 결측 행"] += 1
                _candidate_gap(gaps, "TICKER_UNVERIFIED", row, market)
                continue
            rating = decision["rating"]
            key = market, ticker, finished
            try:
                decision_digest = _digest(decision)
            except ValueError:
                if full_market is None:
                    raise
                inventory["원판단·아티팩트 검증 실패 행"] += 1
                _candidate_gap(gaps, "JUDGMENT_UNVERIFIED", row, market)
                continue
            judgment = {
                "market": market, "ticker": ticker, "source": run_id, "rating": _rating(_LEGACY_GRADES.get(rating, rating)),
                "original_rating": rating, "entry_action": decision.get("entry_action"),
                "conditional_entry_action": decision.get("conditional_entry_action"),
                "decision_date": day.isoformat(), "analysis_date": row.get("analysis_date"),
                "price_reference_date": reference.isoformat(), "executed_at": finished.isoformat(),
                "original_decision_sha256": decision_digest,
                "retry_new_judgment": bool(manifest.get("research_recovery")),
            }
            if full_market is not None:
                judgment.update(
                    dedup_key=[market, ticker, finished.astimezone(timezone.utc).isoformat()],
                    score=decision["score"] if decision.get("score") is not None else row.get("score"),
                    reported_action=decision.get("action", row.get("action")),
                    row_market_regime=decision.get("market_regime") or row.get("market_regime"),
                    run_market_regime=manifest.get("market_regime"),
                    batch_metrics=manifest.get("batch_metrics"),
                    ticker_phase_finished_at=manifest.get("ticker_phase_finished_at") or ended.isoformat(),
                )
            if rank_metadata:
                score = decision.get("conviction_score")
                judgment["conviction_score"] = score if is_conviction_score(score) else None
                if gaps is not None:
                    labels = evidence["rank_sectors"][ticker]
                    if sector_at is not None and sector_at <= began:
                        labels.update(sectors.get(ticker, ()))
                    row_sector_at = aware_datetime(row.get("sector_as_of"))
                    if row_sector_at is not None and row_sector_at <= finished:
                        if sector := _known_sector(row.get("sector")):
                            labels.add(sector)
            if gaps is not None:
                claims[key].add(run_id)
                evidence["keys"].add(tuple(judgment["dedup_key"]))
            if eligible_rows is not None:
                eligible_rows[(manifest_path.relative_to(root).as_posix(), row_index)] = judgment
            if key in judgments:
                if judgments[key] and judgment["original_decision_sha256"] == judgments[key]["original_decision_sha256"]:
                    inventory["동일 원판단 중복"] += 1
                    if full_market is not None and judgments[key]["retry_new_judgment"] and not judgment["retry_new_judgment"]:
                        judgments[key] = judgment
                else:
                    inventory["동일 완료 시각 판단 충돌"] += 1
                    judgments[key] = None
            else:
                judgments[key] = judgment
    for key, run_ids in claims.items():
        if judgments[key] is None:
            for run_id in run_ids:
                candidate_evidence[run_id]["gaps"]["CONFLICTING_JUDGMENTS", key[1]] += 1
    rows = [judgment for _, judgment in sorted(judgments.items()) if judgment is not None]
    inventory["채택 원판단"] = len(rows)
    inventory["재시도에서 새로 완료된 원판단"] = sum(row["retry_new_judgment"] for row in rows)
    return rows, dict(inventory), sources


def _price_panel(symbol, first, last, fetch):
    try:
        frame = fetch(symbol, first, last)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
        return {"error": type(exc).__name__}
    if not isinstance(frame, pd.DataFrame) or not {"Open", "Close"}.issubset(frame):
        return {"bars": []}
    rows = []
    for label, opening, close in zip(frame.index, frame["Open"], frame["Close"]):
        day = session_date(label)
        if pd.isna(day) or not first <= day.date().isoformat() <= last:
            continue
        prices = []
        for value in (opening, close):
            try:
                number = float(value)
                prices.append(number if math.isfinite(number) and number > 0 else None)
            except (TypeError, ValueError, OverflowError):
                prices.append(None)
        rows.append([day.date().isoformat(), *prices])
    return {"bars": rows}


def _groups(rows, start, end):
    groups = defaultdict(list)
    month = start.replace(day=1)
    while month <= end:
        for market in ("전체", *MARKETS):
            groups[market, month.isoformat()[:7], "전체"] = []
        month = (month + timedelta(days=32)).replace(day=1)
    for row in rows:
        for market in ("전체", row["market"]):
            for month in ("전체", row["decision_date"][:7]):
                for rating in ("전체", row["rating"]):
                    groups[market, month, rating].append(row)
    return [{"market": market, "month": month, "rating": rating,
             **{key: aggregate(values, key) for key in ("direction", "new_exposure")}}
            for (market, month, rating), values in sorted(groups.items())]


def run_archive_backtest(archive, start, end, output, *, holding, fee_bps, as_of=None,
                         run_id=None, price_snapshot=None, fetch=yahoo_bars):
    start, end = _day(start), _day(end)
    now = datetime.now(timezone.utc)
    cutoff = now if as_of is None else aware_datetime(as_of)
    if cutoff is None or cutoff > now or start > end or end > cutoff.astimezone(ZoneInfo("Asia/Seoul")).date():
        raise ValueError("Use ordered dates and a non-future timezone-aware settlement cutoff.")
    if not 1 <= holding <= 100 or not math.isfinite(fee_bps) or fee_bps < 0:
        raise ValueError("Use 1–100 sessions and a finite nonnegative per-side cost.")
    run_id = run_id or f'archive-{now:%Y%m%dT%H%M%S}-{uuid4().hex[:8]}'
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", run_id):
        raise ValueError("Invalid backtest run identifier.")
    rows, inventory, sources = _judgments(Path(archive), start, end, cutoff)
    identity = {"source": "Yahoo adjusted OHLC", "first": start.isoformat(), "cutoff": cutoff.isoformat(),
                "last_by_market": {market: (cutoff.astimezone(ZoneInfo(zone)).date() - timedelta(days=1)).isoformat()
                                   for market, (zone, _) in MARKETS.items()}}
    panels = {}
    frames = {}
    if price_snapshot:
        prior = json.loads(Path(price_snapshot).read_bytes())
        if prior["identity"] != identity or prior["panels_sha256"] != _digest(prior["panels"]):
            raise ValueError("Price snapshot dates, cutoff or digest differ.")
        panels = prior["panels"]

    def prices(symbol, first, last):
        if symbol not in frames:
            if symbol not in panels:
                if price_snapshot:
                    raise KeyError("Price symbol absent from replay snapshot")
                panels[symbol] = _price_panel(symbol, identity["first"], identity["last_by_market"][market], fetch)
            panel = panels[symbol]
            if "error" in panel:
                raise RuntimeError(f'Price fetch failed: {panel["error"]}')
            frames[symbol] = pd.DataFrame(panel["bars"], columns=["Date", "Open", "Close"]).set_index("Date").astype(float)
        return frames[symbol]

    for row in rows:
        market, day = row["market"], row["decision_date"]
        _, benchmark = MARKETS[market]
        published = aware_datetime(row["executed_at"])
        slots = evaluation_sessions(market, day, holding + 1, published_at=published)
        ticker = row["ticker"].replace(".", "-") if market == "US" else row["ticker"]
        row["benchmark"], row["price_symbol"] = benchmark, ticker
        row.update(score_decision(
            ticker=ticker, market=market, decision_date=day, rating=row["rating"], benchmark=benchmark, holding=holding,
            fee_bps=fee_bps, as_of=cutoff, provider=prices, sessions=lambda *_: slots,
            exposure_allowed=row["entry_action"] in {"STARTER", "ADD"},
        ))
    manifest = {"source": "scheduled_archive", "start": start.isoformat(), "end": end.isoformat(),
                "settlement_cutoff": cutoff.isoformat(), "holding": holding, "fee_bps": fee_bps,
                "archive_inventory": inventory, "exchange_calendar_version": version("exchange-calendars"),
                "price_panels_sha256": _digest(panels), "archive_manifests_sha256": _digest(sources)}
    data = _published_data(rows, manifest) | {"archive_groups": _groups(rows, start, end)}
    root = Path(output) / "backtest" / run_id
    root.mkdir(parents=True, exist_ok=False)
    atomic_write_json(root / "archive-inputs.json", sources)
    atomic_write_json(root / "price-inputs.json", {"identity": identity, "panels": panels, "panels_sha256": _digest(panels)})
    _write_outputs(root, data)
    return root / "evaluation.json", data
