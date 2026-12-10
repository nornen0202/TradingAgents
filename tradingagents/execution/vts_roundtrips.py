"""Read-only VTS round-trip aggregation for the demo strategy ledgers.

Opens ``<state>/kis-strategy/{kr,us}-strategy.sqlite`` with SQLite ``mode=ro`` and pairs
filled BUY and SELL orders per ticker into one-share round trips (FIFO). It never writes to
a ledger, never calls a broker or the network, and prints only percentages, counts, tickers
and dates: no balances, NAV, cash or order amounts. Anything the ledger does not record is
reported as ``미확인`` instead of being inferred.

``python -m tradingagents.execution.vts_roundtrips --state-dir S [--out-dir D]``
"""
from __future__ import annotations

import argparse
from collections import Counter, deque
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import sqlite3
import statistics
import sys
from zoneinfo import ZoneInfo

SCHEMA = "tradingagents.vts-roundtrips/v1"
UNKNOWN = "미확인"
TARGET_ROUND_TRIPS = 20
MIN_COMPLETIONS_FOR_ETA = 3
MARKETS = ("KR", "US")
LEDGER_NAMES = {"KR": "kr-strategy.sqlite", "US": "us-strategy.sqlite"}
ZONES = {"KR": "Asia/Seoul", "US": "America/New_York"}
# A reference/signal price is only used when the ledger stores it under one of these names.
REFERENCE_KEYS = ("reference_price", "signal_price", "quote_mid", "mid_price")
_REFERENCE_CONTAINERS = ("admission_quote", "prism_candidate", "signal", "sizing_v2")
_COST_COMPONENTS = ("commission", "tax", "fx_cost", "other_cost")
_FORBIDDEN_OUTPUT_DIRS = {"archive", "site", "pages.git", "kis-strategy", "kis-validation", "autotrader"}


def _parse_time(value):
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value))
        except (TypeError, ValueError):
            return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value)


def _json(text, default=None):
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return default


def open_readonly(path):
    """Open a ledger read-only: ``mode=ro`` plus ``query_only``; never creates or migrates."""
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    return db


def _has_table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def classify_exit_reason(text):
    """Map free-text exit reasons (shadow ledger wording) to stop/target/runner/time/other."""
    value = str(text or "")
    if "손절" in value or "STOP_LOSS" in value:
        return "stop"
    if "목표가" in value or "TAKE_PROFIT" in value:
        return "target"
    if "주도주" in value or "트레일링" in value or "러너" in value:
        return "runner"
    if "시간청산" in value or "시간 청산" in value:
        return "time"
    return "other"


def _reference_price(evidence):
    if not isinstance(evidence, dict):
        return None
    containers = [evidence] + [evidence.get(key) for key in _REFERENCE_CONTAINERS]
    for container in containers:
        if isinstance(container, dict):
            for key in REFERENCE_KEYS:
                value = _number(container.get(key))
                if value is not None and value > 0:
                    return value
    return None


def _exit_reason(order_id, evidence):
    """Return (reason, source). Only what the ledger records; PRISM risk exits carry no category."""
    evidence = evidence if isinstance(evidence, dict) else {}
    source = ("prism_risk_exit" if order_id.startswith("strategy-prism-exit-")
              else "native_exit" if order_id.startswith(("strategy-native-", "strategy-v1:")) else UNKNOWN)
    for key in ("exit_reason", "reason"):
        if isinstance(evidence.get(key), str) and evidence[key]:
            return classify_exit_reason(evidence[key]), source
    decision = evidence.get("decision_now")
    if decision == "STOP_LOSS_NOW":
        return "stop", source
    if decision == "TAKE_PROFIT_NOW":
        return "target", source
    if source == "prism_risk_exit":
        return UNKNOWN, source
    if decision in {"EXIT_NOW", "REDUCE_NOW", "TRIM_NOW"}:
        return "other", source
    return UNKNOWN, source


def _settlement_costs(db):
    """Latest reviewed settlement revision per intent -> total cost in trading currency (internal only)."""
    if not _has_table(db, "strategy_settlements"):
        return {}
    revisions = {}
    for row in db.execute("SELECT revision_id,intent_id,previous_revision_id,ingested_at,document_json FROM strategy_settlements"):
        revisions.setdefault(row["intent_id"], []).append(row)
    totals = {}
    for intent, rows in revisions.items():
        parents = {row["previous_revision_id"] for row in rows}
        heads = [row for row in rows if row["revision_id"] not in parents]
        if len(heads) != 1:
            continue
        document = _json(heads[0]["document_json"], {})
        fills = document.get("fills") if isinstance(document, dict) else None
        if not isinstance(fills, list) or not fills:
            continue
        total, ok = 0.0, True
        for fill in fills:
            for key in _COST_COMPONENTS:
                value = _number((fill or {}).get(key))
                if value is None:
                    ok = False
                else:
                    total += value
        if ok:
            totals[intent] = total
    return totals


def _load_orders(db, market):
    """One dict per strategy attempt; amounts stay internal and never reach the report."""
    if not _has_table(db, "strategy_attempts"):
        return []
    has_requests = _has_table(db, "requests")
    has_obs = _has_table(db, "paper_observations")
    has_evidence = _has_table(db, "strategy_source_evidence")
    costs = _settlement_costs(db)
    orders = []
    for row in db.execute("SELECT id,ticker,run_id,prepared_at,terms,state FROM strategy_attempts ORDER BY prepared_at,id"):
        terms = _json(row["terms"], {})
        if not isinstance(terms, dict) or terms.get("side") not in {"BUY", "SELL"}:
            continue
        request = (db.execute("SELECT status FROM requests WHERE id=?", (row["id"],)).fetchone()
                   if has_requests else None)
        evidence_row = (db.execute("SELECT evidence FROM strategy_source_evidence WHERE id=?", (row["id"],)).fetchone()
                        if has_evidence else None)
        evidence = _json(evidence_row[0], {}) if evidence_row else {}
        observations = []
        if has_obs:
            for item in db.execute("SELECT observed_at,evidence FROM paper_observations WHERE id=?", (row["id"],)):
                payload, at = _json(item["evidence"], {}), _parse_time(item["observed_at"])
                qty = payload.get("filled_qty") if isinstance(payload, dict) else None
                if at is None or type(qty) is not int or qty < 0:
                    continue
                observations.append((at, qty, _number(payload.get("fill_notional")), str(payload.get("status") or "")))
        observations.sort(key=lambda o: (o[0], o[1]))
        # A cumulative report can only grow; keep strictly increasing quantities.
        increments, last_qty = [], 0
        for at, qty, notional, _ in observations:
            if qty > last_qty:
                increments.append((at, qty, notional))
                last_qty = qty
        last_status = observations[-1][3] if observations else ""
        final_notional = next((n for _, q, n in reversed(increments) if q == last_qty), None) if increments else None
        status = (last_status or (request["status"] if request else "") or row["state"] or UNKNOWN).upper()
        if status == "PREPARED":
            status = "UNKNOWN"
        filled = last_qty
        average = final_notional / filled if filled and final_notional is not None and final_notional > 0 else None
        limit = _number(terms.get("limit_price"))
        orders.append({
            "id": row["id"], "market": market, "ticker": row["ticker"], "side": terms["side"],
            "quantity": terms.get("quantity"), "limit": limit if limit and limit > 0 else None,
            "prepared_at": _parse_time(row["prepared_at"]), "status": status, "filled": filled,
            "average": average, "increments": increments, "evidence": evidence,
            "cost": costs.get(row["id"]),
        })
    return orders


def _unit_events(order):
    """One event per filled share: (observed_at, unit price|None). Partial fills become separate units."""
    events, prev_qty, prev_notional = [], 0, 0.0
    single = len(order["increments"]) == 1
    for at, qty, notional in order["increments"]:
        delta = qty - prev_qty
        price = None
        if notional is not None and delta > 0 and (prev_notional is not None):
            price = (notional - prev_notional) / delta
            if price <= 0:
                price = None
        if price is None and single and order["average"] is not None:
            price = order["average"]
        events.extend((at, price) for _ in range(delta))
        prev_qty, prev_notional = qty, notional
    return events


def _slippage_bps(order, price_field):
    """Positive = adverse: a BUY filled above, or a SELL filled below, the stored reference."""
    average = order["average"]
    reference = order["limit"] if price_field == "limit" else _reference_price(order["evidence"])
    if average is None or reference is None:
        return UNKNOWN
    sign = 1 if order["side"] == "BUY" else -1
    return round(sign * (average - reference) / reference * 1e4, 2)


def _local_date(moment, market):
    return moment.astimezone(ZoneInfo(ZONES[market])).date()


def pair_round_trips(orders):
    """FIFO one-share lots per ticker. Returns (round_trips, open_lots, orphan_sell_units)."""
    by_ticker = {}
    for order in orders:
        if order["filled"] <= 0:
            continue
        for at, price in _unit_events(order):
            cost = (order["cost"] / order["filled"]) if order["cost"] is not None else None
            by_ticker.setdefault((order["market"], order["ticker"]), []).append(
                (at, 0 if order["side"] == "BUY" else 1, order["prepared_at"], order["id"], price, cost, order))
    trips, open_lots, orphans = [], [], 0
    for (market, ticker), events in sorted(by_ticker.items()):
        events.sort(key=lambda e: (e[0], e[1], e[2] or datetime.min.replace(tzinfo=timezone.utc), e[3]))
        queue = deque()
        for at, side, _, _, price, cost, order in events:
            if side == 0:
                queue.append((at, price, cost, order))
                continue
            if not queue:
                orphans += 1
                continue
            entry_at, entry_price, entry_cost, entry_order = queue.popleft()
            trips.append(_trip(market, ticker, entry_at, entry_price, entry_cost, entry_order, at, price, cost, order))
        open_lots.extend({"market": market, "ticker": ticker, "entry_at": entry_at.isoformat()}
                         for entry_at, *_ in queue)
    trips.sort(key=lambda t: (t["exit_at"], t["market"], t["ticker"]))
    return trips, sorted(open_lots, key=lambda l: (l["entry_at"], l["market"], l["ticker"])), orphans


def _trip(market, ticker, entry_at, entry_price, entry_cost, entry_order, exit_at, exit_price, exit_cost, exit_order):
    gross = net = UNKNOWN
    if entry_price and exit_price:
        gross_value = (exit_price / entry_price - 1) * 100
        gross = round(gross_value, 4)
        if entry_cost is not None and exit_cost is not None:
            net = round(gross_value - (entry_cost + exit_cost) / entry_price * 100, 4)
    entry_slip, exit_slip = _slippage_bps(entry_order, "limit"), _slippage_bps(exit_order, "limit")
    entry_ref, exit_ref = _slippage_bps(entry_order, "reference"), _slippage_bps(exit_order, "reference")
    total_ref = (round(entry_ref + exit_ref, 2) if UNKNOWN not in (entry_ref, exit_ref) else UNKNOWN)
    total = round(entry_slip + exit_slip, 2) if UNKNOWN not in (entry_slip, exit_slip) else UNKNOWN
    reason, source = _exit_reason(exit_order["id"], exit_order["evidence"])
    return {
        "market": market, "ticker": ticker,
        "entry_at": entry_at.isoformat(), "exit_at": exit_at.isoformat(),
        "holding_days": (_local_date(exit_at, market) - _local_date(entry_at, market)).days,
        "holding_days_exact": round((exit_at - entry_at).total_seconds() / 86400, 3),
        "slippage_vs_limit_bps": {"entry": entry_slip, "exit": exit_slip, "total": total},
        "slippage_vs_reference_bps": {"entry": entry_ref, "exit": exit_ref, "total": total_ref},
        "gross_pnl_pct": gross, "net_pnl_pct": net,
        "exit_reason": reason, "exit_source": source,
        "entry_order": entry_order["id"], "exit_order": exit_order["id"],
    }


def _stats(values):
    values = [v for v in values if isinstance(v, (int, float))]
    if not values:
        return {"n": 0, "median": UNKNOWN, "mean": UNKNOWN}
    return {"n": len(values), "median": round(statistics.median(values), 4), "mean": round(statistics.fmean(values), 4)}


def _rate(values, predicate):
    known = [v for v in values if isinstance(v, (int, float))]
    return {"n": len(known), "hit_rate_pct": round(sum(predicate(v) for v in known) / len(known) * 100, 2)} if known else {
        "n": 0, "hit_rate_pct": UNKNOWN}


def _progress(trips, orders, as_of):
    completed = len(trips)
    progress = {"target": TARGET_ROUND_TRIPS, "completed": completed,
                "progress_pct": round(min(completed / TARGET_ROUND_TRIPS, 1) * 100, 1),
                "estimated_completion_date": UNKNOWN, "estimate_basis": UNKNOWN}
    if completed >= TARGET_ROUND_TRIPS:
        progress["estimated_completion_date"] = "달성"
        return progress
    starts = [o["prepared_at"] for o in orders if o["prepared_at"] is not None and o["filled"] > 0 and o["side"] == "BUY"]
    if completed < MIN_COMPLETIONS_FOR_ETA or not starts:
        progress["estimate_basis"] = f"완료 {MIN_COMPLETIONS_FOR_ETA}건 미만이라 {UNKNOWN}"
        return progress
    days = max((as_of - min(starts)).total_seconds() / 86400, 1.0)
    rate = completed / days
    remaining = TARGET_ROUND_TRIPS - completed
    estimate = as_of + timedelta(days=remaining / rate)
    progress["estimated_completion_date"] = estimate.date().isoformat()
    progress["estimate_basis"] = (f"관측 {days:.1f}일 동안 {completed}건 완료(일 {rate:.2f}건)를 그대로 연장한 단순 추정. "
                                  "초기 보유 기간 지연을 반영하지 않음")
    return progress


def _status_counts(orders):
    counts = Counter(order["status"] for order in orders)
    return dict(sorted(counts.items()))


def build_report(state_dir, *, as_of=None):
    """Aggregate both markets' strategy ledgers. ``as_of`` must be aware; default is now (UTC)."""
    as_of = _parse_time(as_of) if as_of is not None else datetime.now(timezone.utc)
    if as_of is None:
        raise ValueError("as_of must be an aware ISO-8601 timestamp")
    root = Path(state_dir) / "kis-strategy"
    all_orders, ledgers = [], {}
    for market in MARKETS:
        path = root / LEDGER_NAMES[market]
        if not path.is_file():
            ledgers[market] = {"status": "원장 없음", "attempts": 0}
            continue
        try:
            with _closing(open_readonly(path)) as db:
                orders = _load_orders(db, market)
        except sqlite3.Error as exc:
            ledgers[market] = {"status": f"읽기 실패({type(exc).__name__})", "attempts": 0}
            continue
        all_orders.extend(orders)
        ledgers[market] = {"status": "읽기 전용 열람", "attempts": len(orders),
                           "order_status_counts": _status_counts(orders)}
    trips, open_lots, orphans = pair_round_trips(all_orders)
    for lot in open_lots:
        entry = _parse_time(lot["entry_at"])
        lot["held_days"] = (_local_date(as_of, lot["market"]) - _local_date(entry, lot["market"])).days
    pnl_gross = [t["gross_pnl_pct"] for t in trips]
    pnl_net = [t["net_pnl_pct"] for t in trips]
    unfilled = Counter(o["status"] for o in all_orders if o["filled"] == 0)
    sides = Counter((o["side"], o["status"]) for o in all_orders)
    report = {
        "schema": SCHEMA, "as_of": as_of.isoformat(), "scope": "VTS strategy ledgers (read-only)",
        "ledgers": ledgers,
        "progress": _progress(trips, all_orders, as_of),
        "counts": {
            "completed_round_trips": len(trips), "open_lots": len(open_lots), "orphan_sell_units": orphans,
            "attempts": len(all_orders), "filled_orders": sum(o["filled"] > 0 for o in all_orders),
            "unfilled_status_distribution": dict(sorted(unfilled.items())),
            "side_status_distribution": {f"{side}/{status}": n for (side, status), n in sorted(sides.items())},
        },
        "aggregates": {
            "slippage_vs_limit_bps_total": _stats([t["slippage_vs_limit_bps"]["total"] for t in trips]),
            "slippage_vs_reference_bps_total": _stats([t["slippage_vs_reference_bps"]["total"] for t in trips]),
            "holding_days": _stats([t["holding_days"] for t in trips]),
            "gross_pnl_pct": _stats(pnl_gross), "net_pnl_pct": _stats(pnl_net),
            "hit_rate_gross": _rate(pnl_gross, lambda v: v > 0), "hit_rate_net": _rate(pnl_net, lambda v: v > 0),
            "exit_reason_counts": dict(sorted(Counter(t["exit_reason"] for t in trips).items())),
        },
        "round_trips": trips,
        "open_lots": open_lots,
        "unknowns": _unknowns(all_orders, trips),
    }
    return report


def _unknowns(orders, trips):
    notes = []
    if any(t["slippage_vs_reference_bps"]["total"] == UNKNOWN for t in trips) or not trips:
        notes.append("신호·기준가 대비 슬리피지: 원장에 기준가가 저장되지 않으면 " + UNKNOWN + "(지정가 대비만 계산)")
    if any(t["net_pnl_pct"] == UNKNOWN for t in trips) or not trips:
        notes.append("순손익: 검토된 정산(strategy_settlements)이 없는 주문은 " + UNKNOWN + "(총손익만 표시)")
    if any(t["exit_reason"] == UNKNOWN for t in trips) or not trips:
        notes.append("청산 사유: PRISM 위험 청산 등 세부 사유가 원장에 없으면 " + UNKNOWN)
    notes.append("체결 시각은 브로커 체결 시각이 아니라 원장이 체결 수량을 처음 관측한 시각(상한)")
    notes.append("BLOCKED/NOT_SENT 세부 사유는 원장에 없음(런타임 영수증 blockers 참조)")
    return notes


class _closing:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, *exc):
        self.db.close()
        return False


def _fmt(value, suffix=""):
    if isinstance(value, (int, float)):
        return f"{value:g}{suffix}"
    return str(value)


def render_markdown(report):
    p, c, a = report["progress"], report["counts"], report["aggregates"]
    lines = [f"# VTS 라운드트립 집계 ({report['as_of']})", ""]
    lines.append(f"- 진행: 완료 {c['completed_round_trips']}건 / 목표 {p['target']}건 ({p['progress_pct']}%), "
                 f"보유 중 로트 {c['open_lots']}건")
    lines.append(f"- 예상 완료일: {p['estimated_completion_date']} ({p['estimate_basis']})")
    lines.append(f"- 주문 시도 {c['attempts']}건, 체결 주문 {c['filled_orders']}건, 미체결 상태 분포 "
                 f"{c['unfilled_status_distribution'] or '없음'}")
    for market, ledger in report["ledgers"].items():
        lines.append(f"- {market} 원장: {ledger['status']}, 시도 {ledger['attempts']}건")
    lines += ["", "## 집계", ""]
    for label, key, suffix in (("슬리피지(지정가 대비, 왕복 합)", "slippage_vs_limit_bps_total", "bp"),
                               ("슬리피지(기준가 대비, 왕복 합)", "slippage_vs_reference_bps_total", "bp"),
                               ("보유일", "holding_days", "일"), ("총손익", "gross_pnl_pct", "%"),
                               ("순손익", "net_pnl_pct", "%")):
        s = a[key]
        lines.append(f"- {label}: n={s['n']}, 중앙값 {_fmt(s['median'], suffix)}, 평균 {_fmt(s['mean'], suffix)}")
    for label, key in (("승률(총손익)", "hit_rate_gross"), ("승률(순손익)", "hit_rate_net")):
        s = a[key]
        lines.append(f"- {label}: n={s['n']}, {_fmt(s['hit_rate_pct'], '%')}")
    lines.append(f"- 청산 사유: {a['exit_reason_counts'] or '없음'}")
    lines += ["", "## 라운드트립", ""]
    if report["round_trips"]:
        lines += ["| 시장 | 종목 | 진입 | 청산 | 보유일 | 슬리피지 합(지정가) | 총손익 | 순손익 | 청산 사유 |",
                  "|---|---|---|---|---:|---:|---:|---:|---|"]
        for t in report["round_trips"]:
            lines.append(f"| {t['market']} | {t['ticker']} | {t['entry_at'][:16]} | {t['exit_at'][:16]} | {t['holding_days']} | "
                         f"{_fmt(t['slippage_vs_limit_bps']['total'], 'bp')} | {_fmt(t['gross_pnl_pct'], '%')} | "
                         f"{_fmt(t['net_pnl_pct'], '%')} | {t['exit_reason']}({t['exit_source']}) |")
    else:
        lines.append("완료된 라운드트립이 아직 없습니다.")
    if report["open_lots"]:
        lines += ["", "## 보유 중 로트", ""]
        lines += [f"- {l['market']} {l['ticker']}: 진입 {l['entry_at'][:16]}, 보유 {l['held_days']}일" for l in report["open_lots"]]
    lines += ["", "## 미확인·주의", ""] + [f"- {note}" for note in report["unknowns"]]
    return "\n".join(lines) + "\n"


def _check_out_dir(out_dir, state_dir):
    resolved, state = Path(out_dir).resolve(), Path(state_dir).resolve()
    parts = {part.lower() for part in resolved.parts}
    if parts & _FORBIDDEN_OUTPUT_DIRS or resolved == state or state in resolved.parents:
        raise SystemExit("--out-dir must not be inside the archive, site or an operating state directory")
    return resolved


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only VTS round-trip report")
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--out-dir")
    parser.add_argument("--as-of", help="aware ISO-8601 time; default now (UTC)")
    args = parser.parse_args(argv)
    try:
        report = build_report(args.state_dir, as_of=args.as_of)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    markdown, document = render_markdown(report), json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out_dir:
        out = _check_out_dir(args.out_dir, args.state_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "vts_roundtrips.json").write_text(document, encoding="utf-8")
        (out / "vts_roundtrips.md").write_text(markdown, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(markdown)
        print(document)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
