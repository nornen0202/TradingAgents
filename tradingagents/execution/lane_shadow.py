"""Explicit R6 multi-lane shadow runner. Run with python -m tradingagents.execution.lane_shadow."""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_json, interprocess_file_lock
from tradingagents.charting.bars import instant
from tradingagents.research_calendar import research_sessions

from .lane_prereg import CAPITAL, DEFAULT_PREREG, KIS_SECTOR_LANES, LANES, MARKETS, read_preregistration
from .lane_shadow_controls import advance_mirror, advance_null, l1_entries
from .lane_shadow_storage import (
    LanePaths, MarketSnapshot, ledger, mark_positions, nav_rows, read_json, sector_name, store_nav,
)
from .lane_shadow_verdict import calculate_verdict
from .policy_history import analysis_model_ids, execution_policy_hash
from .prism_autotrader import AutotraderPolicy, MARKET_ZONES, PrismAutoTrader, policy_payload

_HISTORY_SCHEMA = "tradingagents.lane-policy-history/v1"


def _sector_candidates(payload, snapshot):
    candidates = payload.get("candidates")
    enriched = []
    for candidate in candidates if isinstance(candidates, list) else ():
        ticker = candidate.get("canonical_ticker") if isinstance(candidate, dict) else None
        name = snapshot.sector(snapshot.market, ticker) if isinstance(ticker, str) else None
        enriched.append({**candidate, "sector": name} if name else candidate)
    return enriched


class LaneTrader(PrismAutoTrader):
    def __init__(self, archive, directory, policy, snapshot, inputs):
        if policy.mode != "shadow" or policy.telegram_enabled:
            raise ValueError("R6 accepts only silent shadow policies")
        directory = Path(directory)
        if directory.resolve().is_relative_to(Path(archive).resolve()):
            raise ValueError("LaneTrader requires a directory outside the archive")
        self.snapshot = snapshot
        self.inputs = inputs
        super().__init__(
            archive, directory, policy=policy, ledger_path=directory / "autotrader.sqlite",
            clock=lambda: snapshot.now, session_resolver=self._session,
            quote_loader=snapshot.quote, bars_loader=snapshot.bars, instrument_loader=snapshot.instrument,
            fill_price_evidence=lambda _now, at: {"source": "r6_shared_quote", "observed_at": at.isoformat()},
        )

    def _session(self, *, market, now_local):
        return {"is_open": self.snapshot.open <= now_local < self.snapshot.close, "phase": "regular"}

    def _market_inputs(self, market, now):
        return self.inputs

    def tick_all(self):
        raise ValueError("LaneTrader supports only a single market tick")

    def _daily_bars(self, market, ticker, as_of, **kwargs):
        # R5 uses the same prior-session history for rules, ATR and trailing.
        # Highest close for a long-held position is accumulated in its ledger.
        if market != self.snapshot.market or as_of != self.snapshot.day:
            raise ValueError("Daily bar request differs from the lane session")
        return self.snapshot.prior_bars(ticker)

    def _execute_fill(self, market, side, ticker, quantity, price, now):
        return {"accepted": True, "fill_price": price}

    def _queue_notification(self, *args):
        pass

    def _store_equity_point(self, conn, values):
        # R6 records only the separately verified session-close mark.
        pass

    def close_nav(self, *, intraday_ok):
        market, day = self.snapshot.market, self.snapshot.day
        zone = ZoneInfo(MARKET_ZONES[market])
        with ledger(self.db_path, write=True) as conn:
            cash, = conn.execute("SELECT cash FROM autotrader_accounts WHERE market=?", (market,)).fetchone()
            positions = conn.execute("SELECT ticker, quantity FROM autotrader_positions WHERE market=? AND mode='shadow'",
                                     (market,)).fetchall()
            stamps = conn.execute("SELECT closed_at FROM autotrader_trades WHERE market=? AND mode='shadow'",
                                  (market,))
            count = sum(instant(stamp).astimezone(zone).date() == day for stamp, in stamps)
            if not intraday_ok:
                store_nav(conn, day, None, "NO_INTRADAY_PASS", count)
                return {"nav_complete": False, "reason": "NO_INTRADAY_PASS"}
            nav, missing = mark_positions(cash, positions, self.snapshot.closing_price)
            store_nav(conn, day, nav, "MISSING_CLOSE" if missing else None, count, missing)
        return {"nav_complete": nav is not None, "missing_close": missing}


class LaneShadow:
    def __init__(self, archive, state, *, lanes_dir=None, prereg=DEFAULT_PREREG, sessions=research_sessions,
                 quotes=None, bars=None, instruments=None, sectors=None, clock=None):
        self.paths = LanePaths(Path(archive), Path(state), Path(lanes_dir) if lanes_dir is not None else None)
        self.prereg_path = Path(prereg)
        self.sessions = sessions
        self.sources = {"quotes": quotes, "bars": bars, "instruments": instruments, "sectors": sectors}
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.frozen_path = self.paths.root / "frozen-l0.json"
        self.window_path = self.paths.root / "window.json"

    def _now(self):
        now = instant(self.clock())
        if now is None:
            raise ValueError("An aware clock is required")
        return now

    def _lock(self):
        self.paths.check()
        return interprocess_file_lock(self.paths.root / "r6.lock", timeout=10)

    def _operating_policy(self):
        path = self.paths.operating / "enabled.json"
        raw = path.read_bytes()
        values = json.loads(raw)
        if not isinstance(values, dict):
            raise ValueError(f"Expected operating shadow policy at {path}")
        policy = AutotraderPolicy(**{key: value for key, value in values.items()
                                     if key in AutotraderPolicy.__dataclass_fields__})
        return policy, hashlib.sha256(raw).hexdigest()

    def init(self):
        with self._lock():
            frozen = read_json(self.frozen_path)
            if frozen is not None:
                self._frozen_policy()
                return {"status": "ALREADY_INITIALIZED", "operating_policy_hash": frozen["policy_hash"]}
            prereg = read_preregistration(self.prereg_path)
            operating, source_hash = self._operating_policy()
            control = prereg.policies(operating)["L0"]
            frozen = {"policy": policy_payload(operating), "policy_hash": execution_policy_hash(operating),
                      "source_sha256": source_hash,
                      "l0": {"policy": policy_payload(control), "policy_hash": execution_policy_hash(control)}}
            atomic_write_json(self.frozen_path, frozen)
            return {"status": "INITIALIZED", "operating_policy_hash": frozen["policy_hash"]}

    def _frozen_policy(self):
        frozen = read_json(self.frozen_path)
        if frozen is None:
            raise ValueError("Run init before starting R6")
        policy = AutotraderPolicy(**frozen["policy"])
        if execution_policy_hash(policy) != frozen["policy_hash"]:
            raise ValueError("Frozen L0 policy hash mismatch")
        if execution_policy_hash(AutotraderPolicy(**frozen["l0"]["policy"])) != frozen["l0"]["policy_hash"]:
            raise ValueError("Frozen R6 control hash mismatch")
        return policy

    def _drift(self, frozen):
        expected = execution_policy_hash(frozen)
        try:
            policy, source_hash = self._operating_policy()
            current = execution_policy_hash(policy)
        except (OSError, ValueError, TypeError) as exc:
            return {"status": "OPERATING_POLICY_UNREADABLE", "error": type(exc).__name__, "frozen": expected}
        unchanged = source_hash == read_json(self.frozen_path)["source_sha256"]
        return {"status": "UNCHANGED" if unchanged else "OPERATING_POLICY_DRIFT",
                "frozen": expected, "current": current}

    def _metadata(self, market):
        return self.paths.root / "L1" / market / "lane-run.json"

    def _window(self):
        pointer = read_json(self.window_path, {})
        if not pointer:
            return pointer, {}
        history = self._history(self.paths.history(Path(pointer["history"])))
        entry = next((row for row in reversed(history["changes"]) if row["effective_at"] == pointer["effective_at"]), None)
        if entry is None:
            raise ValueError("Recorded R6 window is absent from policy-history")
        return pointer, entry

    def _void(self, pointer, reason):
        if pointer and not pointer.get("void_reason"):
            pointer.update(void_reason=reason, voided_at=self._now().isoformat())
            atomic_write_json(self.window_path, pointer)

    @staticmethod
    def _history(path):
        payload = read_json(path, {"schema": _HISTORY_SCHEMA, "changes": []})
        if (not isinstance(payload, dict) or payload.get("schema") != _HISTORY_SCHEMA
                or not isinstance(payload.get("changes"), list)):
            raise ValueError(f"Expected dedicated R6 policy-history at {path}")
        return payload

    def _day(self, market, now):
        return now.astimezone(ZoneInfo(MARKET_ZONES[market])).date()

    def _market_inputs(self, market, now, policies, directory):
        # The reader has no enabled ledger. Report selection, lineage, and regime are read once.
        longest = max(policy.session_entry_ttl_hours for policy in policies.values())
        reader = PrismAutoTrader(self.paths.archive, directory, ledger_path=directory / "autotrader.sqlite",
                                 policy=replace(policies["L1"], enabled=False, session_entry_ttl_hours=longest))
        return reader._market_inputs(market, now)

    @staticmethod
    def _models(manifest):
        settings = manifest.get("settings", {}) if manifest else {}
        fields = ("output_model", "provider", "quick_think_provider", "deep_think_provider", "output_think_provider")
        models = analysis_model_ids(settings)
        return models | {key: settings[key].strip() for key in fields
                         if isinstance(settings.get(key), str) and settings[key].strip()}

    def _run_market(self, market, now, prereg, frozen, pointer, window):
        day = self._day(market, now)
        sessions = self.sessions(market, day, day)
        if not sessions or now < sessions[0][1]:
            return {"status": "NO_OPENED_SESSION"}
        session = sessions[0]
        completed = now >= session[2]
        metadata = self._metadata(market)
        previous = read_json(metadata, {})
        if previous and instant(previous["checked_at"]) > now:
            raise ValueError("Cannot rewind an R6 market")
        definitions = prereg.definitions(frozen, market)
        policies = prereg.policies(frozen)
        inputs = self._market_inputs(market, now, policies, metadata.parent)
        manifest, candidates_payload, *context = inputs
        models = self._models(manifest) if manifest is not None else previous.get("analysis_models", {})
        if window:
            expected = window["analysis_models"].get(market) or previous.get("analysis_models")
            if expected and manifest is not None and models != expected:
                self._void(pointer, f"ANALYSIS_MODELS_CHANGED:{market}")
            if market in window["epochs"] and definitions != previous.get("definitions"):
                self._void(pointer, f"LANE_DEFINITION_CHANGED:{market}")

        generation = pointer.get("voided_at") or previous.get("generation")
        changed = definitions != previous.get("definitions") or generation != previous.get("generation")
        epoch = previous.get("epoch", 0) + int(changed)
        state = {"status": "RUNNING", "market": market, "checked_at": now.isoformat(), "session": str(day),
                 "epoch": epoch, "generation": generation, "definitions": definitions, "analysis_models": models,
                 "live_since": None if changed else previous.get("live_since"),
                 "source_run_id": (manifest or {}).get("run_id"), "lanes": {}}
        atomic_write_json(metadata, state)
        snapshot = MarketSnapshot(metadata.parent, market, session, now, sessions=self.sessions, clock=self.clock,
                                  token_cache_path=self.paths.root / "kis-quote-token.json", **self.sources)
        candidates = _sector_candidates(candidates_payload, snapshot)
        enriched_inputs = (manifest, candidates_payload | {"candidates": candidates}, *context)
        state["candidates_without_sector"] = sum(
            sector_name(candidate.get("sector")) is None for candidate in candidates if isinstance(candidate, dict)
        )
        etf = prereg.index_etfs[market]
        if not completed and snapshot.capture_mirror_quote(etf) is None:
            state.update(status="MIRROR_QUOTE_UNAVAILABLE", index_etf=etf, data_errors=snapshot.errors)
            atomic_write_json(metadata, state)
            return state

        entries = []
        base = None
        upstream_ok = False
        for name in LANES:
            directory = self.paths.lane(name, market, epoch)
            path = directory / "autotrader.sqlite"
            try:
                intraday_ok = completed and snapshot.has_intraday_pass(epoch, name)
                definition = directory / "policy.json"
                if read_json(definition) != definitions[name]:
                    atomic_write_json(definition, definitions[name])
                if name == "L4":
                    receipt = advance_mirror(path, snapshot, policies[name], etf, entries,
                                             completed=completed, upstream_ok=upstream_ok, intraday_ok=intraday_ok)
                elif name == "L5":
                    if base is None:
                        raise ValueError("L1 trader unavailable")
                    primary = nav_rows(base.db_path).get(day, {}).get("nav")
                    receipt = advance_null(path, snapshot, base, prereg.seeds, entries, candidates,
                                           completed=completed, upstream_ok=upstream_ok, intraday_ok=intraday_ok,
                                           treatment_nav=primary)
                else:
                    lane_inputs = enriched_inputs if name in KIS_SECTOR_LANES else inputs
                    trader = LaneTrader(self.paths.archive, directory, policies[name], snapshot, lane_inputs)
                    if name == "L1":
                        base = trader
                    if not trader._check_mode_safety(market)[0]:
                        raise ValueError("Lane disabled or halted")
                    outcome = trader.tick_market(market)
                    fields = ("entries_queued", "entries_executed", "exits_executed", "entry_skips", "blockers", "quote_misses")
                    receipt = {key: outcome[key] for key in fields}
                    if completed:
                        receipt.update(trader.close_nav(intraday_ok=intraday_ok))
                    else:
                        snapshot.record_intraday_pass(epoch, name)
                    if name == "L1":
                        upstream_ok = True
                status = "DEPENDENCY_FAILED" if name in {"L4", "L5"} and not upstream_ok else "OK"
                state["lanes"][name] = {"status": status} | receipt
            except Exception as exc:
                state["lanes"][name] = {"status": "FAILED", "error": type(exc).__name__, "reason": str(exc)}
                if completed:
                    try:
                        with ledger(path, write=True) as conn:
                            store_nav(conn, day, None, "LANE_FAILURE", 0)
                    except (OSError, sqlite3.Error):
                        pass
            if name == "L1" and path.is_file():
                try:
                    with ledger(path) as conn:
                        entries = l1_entries(conn, market)
                except (OSError, sqlite3.Error):
                    upstream_ok = False
            atomic_write_json(metadata, state)
        ok = all(row["status"] == "OK" for row in state["lanes"].values())
        if ok and not completed and state["live_since"] is None:
            state["live_since"] = now.isoformat()
        state.update(status="OK" if ok else "PARTIAL_FAILURE", data_errors=snapshot.errors)
        atomic_write_json(metadata, state)
        return state

    def run(self, markets=MARKETS):
        with self._lock():
            now = self._now()
            frozen = self._frozen_policy()
            pointer, window = self._window()
            raw = self.prereg_path.read_bytes()
            if window and hashlib.sha256(raw).hexdigest() != window["preregistration_sha256"]:
                self._void(pointer, "PREREGISTRATION_CHANGED")
            prereg = read_preregistration(raw=raw)
            result = {}
            for market in markets:
                if market not in MARKETS:
                    raise ValueError(f"Unsupported market: {market}")
                try:
                    result[market] = self._run_market(market, now, prereg, frozen, pointer, window)
                except Exception as exc:
                    failure = {"status": "FAILED", "checked_at": now.isoformat(), "market": market,
                               "error": type(exc).__name__, "reason": str(exc)}
                    result[market] = failure
                    try:
                        atomic_write_json(self._metadata(market).with_name("last-market-error.json"), failure)
                    except OSError:
                        pass
            return {"markets": result, "operating_policy": self._drift(frozen),
                    "window": self._verdict(now, prereg, pointer, window)}

    def record(self, history):
        with self._lock():
            now = self._now()
            frozen = self._frozen_policy()
            prereg = read_preregistration(self.prereg_path)
            path = self.paths.history(Path(history))
            payload = self._history(path)
            pointer, prior = self._window()
            market = prereg.hypothesis["market"]
            state = {m: read_json(self._metadata(m), {}) for m in MARKETS}
            primary = state[market]
            if not primary.get("live_since") or not any(key.endswith("_model") for key in primary["analysis_models"]):
                raise ValueError(f"Run the {market} lanes successfully with a report containing model identifiers before recording")
            active = {m: row for m, row in state.items() if row.get("live_since")}
            if any(row["definitions"] != prereg.definitions(frozen, m) for m, row in active.items()):
                raise ValueError("Run each active market with the current definitions before recording")
            if prior and prereg.digest != prior["preregistration_sha256"] and not pointer.get("void_reason"):
                raise ValueError("Run the lanes with the changed preregistration before recording")
            if pointer.get("void_reason") and any(row.get("generation") != pointer["voided_at"] for row in active.values()):
                raise ValueError("Run each active market after the window was voided before recording")
            models = {m: row["analysis_models"] for m, row in active.items()}
            epochs = {m: row["epoch"] for m, row in active.items()}
            latest = payload["changes"][-1] if payload["changes"] else {}
            if (not pointer and latest.get("preregistration_sha256") == prereg.digest and latest.get("market") == market
                    and latest.get("hypothesis_id") == prereg.hypothesis["id"]
                    and all(models.get(m) == value for m, value in latest["analysis_models"].items())
                    and all(epochs.get(m) == value for m, value in latest["epochs"].items())):
                atomic_write_json(self.window_path, {"history": str(path), "effective_at": latest["effective_at"]})
                return {"status": "RECOVERED", "entry": latest}
            if (prior and not pointer.get("void_reason") and prior["preregistration_sha256"] == prereg.digest
                    and all(models.get(m) == value for m, value in prior["analysis_models"].items())
                    and all(epochs.get(m) == value for m, value in prior["epochs"].items())):
                if pointer["history"] != str(path):
                    raise ValueError("The current window is already recorded in another policy-history file")
                return {"status": "UNCHANGED", "entry": prior}
            day = self._day(market, now)
            upcoming = self.sessions(market, day + timedelta(days=1), day + timedelta(days=31))
            if not upcoming:
                raise ValueError("No next trading session in the exchange calendar")
            entry = {"effective_at": now.isoformat(), "preregistration_sha256": prereg.digest, "hypothesis_id": prereg.hypothesis["id"],
                     "start_session": upcoming[0][0].isoformat(), "market": market,
                     "analysis_models": models, "epochs": epochs}
            identity = ("preregistration_sha256", "start_session", "market", "analysis_models", "epochs")
            if all(latest.get(key) == entry[key] for key in identity):
                entry = latest
            else:
                payload["changes"].append(entry)
                atomic_write_json(path, payload)
            atomic_write_json(self.window_path, {"history": str(path), "effective_at": entry["effective_at"]})
            return {"status": "RECORDED", "entry": entry}

    def _verdict(self, now, prereg, pointer, entry):
        market = prereg.hypothesis["market"]
        day = self._day(market, now)
        if not entry:
            return calculate_verdict(prereg, [], {}, {}, (None, None)) | {"reason": "WINDOW_NOT_RECORDED"}
        reason = pointer.get("void_reason")
        if prereg.digest != entry["preregistration_sha256"]:
            reason = reason or "PREREGISTRATION_CHANGED"
        if reason:
            return {"id": prereg.hypothesis["id"], "market": market, "status": "INCONCLUSIVE",
                    "reason": reason, "window_void": True}
        start = date.fromisoformat(entry["start_session"])
        calendar = self.sessions(market, start - timedelta(days=31), day)
        days = [session for session, _, close in calendar if session >= start and close <= now]
        before = max((session for session, _, _ in calendar if session < start), default=None)
        lanes = [prereg.hypothesis[key] for key in ("treatment_lane", "baseline_lane")]
        paths = [self.paths.lane(lane, market, entry["epochs"][market]) / "autotrader.sqlite" for lane in lanes]
        rows, starting = [], []
        for lane, path in zip(lanes, paths, strict=True):
            try:
                values = nav_rows(path)
            except (OSError, sqlite3.Error):
                values = {}
            rows.append(values)
            try:
                starting.append(self._opening_nav(lane, market, path, values, before, start))
            except (OSError, sqlite3.Error):
                starting.append(None)
        return calculate_verdict(prereg, days, *rows, starting) | {"start_session": str(start)}

    def _opening_nav(self, lane, market, path, rows, before, start):
        if before in rows:
            return rows[before]["nav"]
        if not path.is_file():
            return None
        zone = ZoneInfo(MARKET_ZONES[market])
        with ledger(path) as conn:
            if lane == "L4":
                opened = conn.execute("SELECT opened_at FROM mirror_lots")
            else:
                opened = conn.execute("SELECT opened_at FROM autotrader_trades WHERE market=? UNION ALL "
                                      "SELECT opened_at FROM autotrader_positions WHERE market=?", (market, market))
            if any(instant(stamp).astimezone(zone).date() < start for stamp, in opened):
                return None
        metadata = read_json(self._metadata(market), {})
        policy = read_json(path.parent / "policy.json", metadata.get("definitions", {}).get(lane, {})).get("policy", {})
        return policy.get(CAPITAL[market])

    def verdict(self):
        pointer, entry = self._window()
        raw = self.prereg_path.read_bytes()
        if entry and hashlib.sha256(raw).hexdigest() != entry["preregistration_sha256"]:
            return {"id": entry["hypothesis_id"], "market": entry["market"], "status": "INCONCLUSIVE",
                    "reason": pointer.get("void_reason") or "PREREGISTRATION_CHANGED", "window_void": True}
        prereg = read_preregistration(raw=raw)
        return self._verdict(self._now(), prereg, pointer, entry)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--state-dir", type=Path, required=True, help="State root containing autotrader/enabled.json")
    parser.add_argument("--lanes-dir", type=Path)
    parser.add_argument("--prereg", type=Path, default=DEFAULT_PREREG)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init")
    run = commands.add_parser("run")
    run.add_argument("--market", choices=(*MARKETS, "ALL"), default="ALL")
    record = commands.add_parser("record-preregistration")
    record.add_argument("--history", type=Path, required=True)
    commands.add_parser("verdict")
    page = commands.add_parser("performance")
    page.add_argument("--site-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        shadows = LaneShadow(args.archive_dir, args.state_dir, lanes_dir=args.lanes_dir, prereg=args.prereg)
        if args.command == "init":
            result = shadows.init()
        elif args.command == "run":
            result = shadows.run(MARKETS if args.market == "ALL" else (args.market,))
        elif args.command == "record-preregistration":
            result = shadows.record(args.history)
        elif args.command == "verdict":
            result = shadows.verdict()
        else:
            from .lane_shadow_page import publish_performance
            result = {"page": str(publish_performance(shadows, args.site_dir))}
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    if args.command == "run" and any(row["status"] not in {"OK", "NO_OPENED_SESSION"} for row in result["markets"].values()):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
