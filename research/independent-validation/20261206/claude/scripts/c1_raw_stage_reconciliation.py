"""Independent row-level funnel for C1 (KR, US): every ticker row inside the runs C1 accepted is attributed to exactly
one first-blocking stage (mutually exclusive) plus multi-label flags, then reconciled with the C1 inventory and records.

Independent re-implementation (no tradingagents import). Archive is read-only. Also answers: did EXCLUDED raw rows carry
BUY/OVERWEIGHT? how many rows hit the null-provenance-key path? how many raw HOLD vs fallback HOLD?
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
import hashlib
import json
import re
import sys
from zoneinfo import ZoneInfo

from _common import ARCHIVE, C1, load_json, write_csv, write_json

ZONES = {"KR": ZoneInfo("Asia/Seoul"), "US": ZoneInfo("America/New_York")}
GRADES = {"BUY", "OVERWEIGHT", "HOLD", "UNDERWEIGHT", "SELL", "NO_TRADE", "REVIEW", "REDUCE", "AVOID", "RESEARCH"}
LEGACY = {"REDUCE": "UNDERWEIGHT", "AVOID": "NO_TRADE", "RESEARCH": "REVIEW"}


def aware(v):
    try:
        out = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return out if out.utcoffset() is not None else None
    except (TypeError, ValueError):
        return None


def decision_of(row):
    d = row.get("decision")
    if isinstance(d, dict):
        return d
    if isinstance(d, str):
        try:
            return json.loads(d)
        except ValueError:
            return {}
    return {}


def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, default=str, allow_nan=False).encode()).hexdigest()


def origin(manifest, row):
    mode = (manifest.get("settings") or {}).get("run_mode") or manifest.get("run_mode")
    if mode == "overlay_only" or "overlay_research_source" in row:
        return "overlay_only", row.get("overlay_research_source") is None and "overlay_research_source" in row
    if "research_reuse" in row:
        return "reused_full", row.get("research_reuse") is None
    if mode == "full" and row.get("status") == "success":
        return "full", False
    return None, False


def ticker_ok(row, market):
    t = row.get("ticker")
    if not isinstance(t, str) or not t.strip():
        return None
    t = t.strip().upper()
    if market == "US":
        t = t.replace(".", "-")
    if market == "KR" and re.fullmatch(r"\d{6}", t):
        return "BARE"
    return t


def run_market(market):
    data = load_json(C1[market])
    p = data["parameters"]
    start, end, cutoff = date.fromisoformat(p["start"]), date.fromisoformat(p["end"]), aware(p["as_of"])
    zone = ZONES[market]
    out_rows = []
    judgments = {}
    first_block = Counter()
    for src in data["archive_inputs"]:
        run_id = src["run_id"]
        path = next(iter((ARCHIVE / "runs").glob(f"*/{run_id}/run.json")), None)
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == src["manifest_sha256"], run_id
        m = json.loads(raw)
        started, ended = aware(m.get("started_at")), aware(m.get("finished_at"))
        final_only = (m.get("research_recovery") or {}).get("finalization_only") is True
        retry = bool(m.get("research_recovery"))
        for idx, row in enumerate(m.get("tickers", []) if isinstance(m.get("tickers"), list) else []):
            rec = {"market": market, "source_run_id": run_id, "row_index": idx, "dataset": "historical_C1_archive"}
            labels = []
            if not isinstance(row, dict):
                rec.update(first_block="INVALID_ROW_FORMAT")
                first_block[rec["first_block"]] += 1
                out_rows.append(rec)
                continue
            d = decision_of(row)
            raw_rating = d.get("rating") if isinstance(d, dict) else None
            rec.update(ticker=row.get("ticker"), raw_rating=raw_rating, entry_action=d.get("entry_action"),
                       conditional_entry_action=d.get("conditional_entry_action"), risk_action=d.get("risk_action"),
                       score=d.get("score", row.get("score")), row_status=row.get("status"),
                       row_finished_at=row.get("finished_at"))
            kind, null_receipt = origin(m, row)
            if null_receipt:
                labels.append("NULL_PROVENANCE_RECEIPT")
            if row.get("metrics", {}) and isinstance(row.get("metrics"), dict) and row["metrics"].get("llm_fallback_calls"):
                labels.append("LLM_FALLBACK_CALLS")
            flags = row.get("quality_flags") or []
            if isinstance(flags, (list, str)) and "decision_unvalidated" in flags:
                labels.append("DECISION_UNVALIDATED_FLAG")
            finished = aware(row.get("finished_at"))
            began = aware(row.get("started_at"))
            try:
                reference = date.fromisoformat(row["trade_date"])
            except (KeyError, TypeError, ValueError):
                reference = None
            day = finished.astimezone(zone).date() if finished else None
            t = ticker_ok(row, market)
            if kind == "overlay_only":
                fb = "OVERLAY_ROW"
            elif kind == "reused_full" or final_only:
                fb = "REUSED_OR_FINALIZATION_COPY"
            elif finished is None:
                fb = "COMPLETION_TIME_MISSING"
            elif finished > cutoff:
                fb = "COMPLETED_AFTER_CUTOFF (not counted in C1 inventory)"
            elif row.get("status") != "success":
                fb = "ANALYSIS_FAILED_ROW"
            elif kind != "full":
                fb = "ORIGIN_NOT_FULL"
            elif (not isinstance(d, dict) or not isinstance(raw_rating, str) or raw_rating not in GRADES
                  or reference is None or reference > day or began is None or not started <= began <= finished <= ended
                  or not isinstance(flags, (list, tuple, str)) or "decision_unvalidated" in flags
                  or not isinstance(row.get("metrics") or {}, dict) or (row.get("metrics") or {}).get("llm_fallback_calls")):
                fb = "JUDGMENT_UNVERIFIED"
            elif t is None:
                fb = "TICKER_INVALID"
            elif t == "BARE":
                fb = "KR_SUFFIX_MISSING"
            else:
                fb = None
            if fb is None:
                key = (market, t, finished.astimezone(timezone.utc).isoformat())
                dg = digest(d)
                rec.update(dedup_key=json.dumps(list(key)), canonical_rating=LEGACY.get(raw_rating, raw_rating),
                           decision_date=day.isoformat(), decision_sha256=dg)
                if key in judgments:
                    prev = judgments[key]
                    if prev is not None and prev["sha"] == dg:
                        fb = "DUPLICATE_SAME_ORIGINAL_JUDGMENT"
                        if prev["retry"] and not retry:
                            prev["rec"]["first_block"] = "DUPLICATE_SAME_ORIGINAL_JUDGMENT"
                            prev["rec"]["final_attribution"] = "DEDUP_REMOVED (replaced by non-retry copy)"
                            judgments[key] = {"sha": dg, "retry": retry, "rec": rec}
                            fb = None
                    else:
                        fb = "CONFLICTING_JUDGMENT_SAME_KEY"
                        if prev is not None:
                            prev["rec"]["first_block"] = "CONFLICTING_JUDGMENT_SAME_KEY"
                            prev["rec"]["final_attribution"] = "EXCLUDED_CONFLICT"
                        judgments[key] = None
                else:
                    judgments[key] = {"sha": dg, "retry": retry, "rec": rec}
            rec["first_block"] = fb or "ADOPTED"
            rec["labels"] = "|".join(labels)
            if fb is None:
                rec["final_attribution"] = ("IN_REQUEST_RANGE" if start.isoformat() <= rec["decision_date"] <= end.isoformat()
                                            else "ADOPTED_OUTSIDE_REQUEST_RANGE")
            else:
                rec.setdefault("final_attribution", "EXCLUDED:" + fb)
            out_rows.append(rec)
    # recount after dedup replacement
    first_block = Counter(r["first_block"] for r in out_rows)
    adopted = [r for r in out_rows if r["first_block"] == "ADOPTED"]
    in_range = [r for r in adopted if r["final_attribution"] == "IN_REQUEST_RANGE"]
    records = data["records"]
    rec_keys = {json.dumps(r["dedup_key"]) for r in records}
    my_keys = {r["dedup_key"] for r in in_range}
    raw_buy_excluded = Counter((r["first_block"], r["raw_rating"]) for r in out_rows
                               if r["first_block"] != "ADOPTED" and r.get("raw_rating") in ("BUY", "OVERWEIGHT"))
    rating_mismatch = sum(1 for r in records if r["rating"] != LEGACY.get(r["original_rating"], r["original_rating"]))
    cross = Counter((r["rating"], r["entry_action"], r["conditional_entry_action"]) for r in records)
    cand = {h: Counter(r["returns"][h]["candidate_status"] for r in records) for h in ("5", "20")}
    ret = {h: Counter(r["returns"][h]["status"] for r in records) for h in ("5", "20")}
    inv = data["archive_inventory"]
    for r in out_rows:
        r.setdefault("final_attribution", "EXCLUDED:" + r["first_block"])
    summary = {
        "market": market, "rows_examined_in_accepted_runs": len(out_rows), "first_block_counts": dict(first_block),
        "identity_check": f"{len(out_rows)} = " + " + ".join(f"{k}:{v}" for k, v in sorted(first_block.items())),
        "identity_holds": sum(first_block.values()) == len(out_rows),
        "adopted_unique": len(adopted), "c1_inventory_adopted": inv.get("채택 원판단"),
        "adopted_in_request_range": len(in_range), "c1_records": len(records),
        "record_key_set_equal": my_keys == rec_keys,
        "inventory_vs_independent": {
            "판단 생성 실패 행": (inv.get("판단 생성 실패 행"), first_block.get("ANALYSIS_FAILED_ROW", 0)),
            "재시도에서 복사·재발행된 행": (inv.get("재시도에서 복사·재발행된 행"), first_block.get("REUSED_OR_FINALIZATION_COPY", 0)),
            "원분석 출처 미확인 행": (inv.get("원분석 출처 미확인 행"), first_block.get("ORIGIN_NOT_FULL", 0)),
            "원판단·아티팩트 검증 실패 행": (inv.get("원판단·아티팩트 검증 실패 행"), first_block.get("JUDGMENT_UNVERIFIED", 0)),
            "오버레이 행": (inv.get("오버레이 행"), first_block.get("OVERLAY_ROW", 0)),
            "동일 원판단 중복": (inv.get("동일 원판단 중복", 0), first_block.get("DUPLICATE_SAME_ORIGINAL_JUDGMENT", 0)),
            "동일 완료 시각 판단 충돌": (inv.get("동일 완료 시각 판단 충돌", 0), first_block.get("CONFLICTING_JUDGMENT_SAME_KEY", 0)),
            "채택 원판단": (inv.get("채택 원판단"), len(adopted)),
        },
        "completed_after_cutoff_rows_not_in_inventory": first_block.get("COMPLETED_AFTER_CUTOFF (not counted in C1 inventory)", 0),
        "excluded_rows_with_raw_BUY_or_OVERWEIGHT": {f"{a}|{b}": c for (a, b), c in raw_buy_excluded.items()},
        "null_provenance_receipt_rows": sum("NULL_PROVENANCE_RECEIPT" in r["labels"] for r in out_rows if isinstance(r.get("labels"), str)),
        "null_provenance_rows_with_raw_BUY_OW": sum(1 for r in out_rows if "NULL_PROVENANCE_RECEIPT" in (r.get("labels") or "") and r.get("raw_rating") in ("BUY", "OVERWEIGHT")),
        "records_rating_vs_original_mismatch": rating_mismatch,
        "records_explicit_HOLD": sum(r["original_rating"] == "HOLD" for r in records),
        "records_fallback_HOLD (rating HOLD but original not HOLD)": sum(r["rating"] == "HOLD" and r["original_rating"] != "HOLD" for r in records),
        "records_score_present": sum(isinstance(r.get("score"), (int, float)) and not isinstance(r.get("score"), bool) for r in records),
        "records_selected_BUY_OW": sum(r["rating"] in ("BUY", "OVERWEIGHT") for r in records),
        "rating_entry_conditional_crosstab": {"|".join(map(str, k)): v for k, v in cross.items()},
        "candidate_status_by_horizon": {h: dict(v) for h, v in cand.items()},
        "return_status_by_horizon": {h: dict(v) for h, v in ret.items()},
        "first_record_decision_date": min(r["decision_date"] for r in records),
        "last_record_decision_date": max(r["decision_date"] for r in records),
        "excluded_rows_raw_rating_distribution": dict(Counter(r.get("raw_rating") for r in out_rows if r["first_block"] != "ADOPTED")),
    }
    return out_rows, summary


def main() -> int:
    rows, summaries = [], []
    for market in ("KR", "US"):
        r, s = run_market(market)
        rows += r
        summaries.append(s)
    fields = ["dataset", "market", "source_run_id", "row_index", "ticker", "raw_rating", "canonical_rating", "entry_action",
              "conditional_entry_action", "risk_action", "score", "row_status", "row_finished_at", "decision_date",
              "dedup_key", "decision_sha256", "first_block", "labels", "final_attribution"]
    write_csv("raw_stage_reconciliation.csv", rows, fields)
    write_json("c1_stage_summary.json", summaries)
    print(json.dumps(summaries, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
