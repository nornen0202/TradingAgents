"""Write independent_manifest.json and source_claims.csv (run last, after all other scripts)."""
from __future__ import annotations

from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
import json
import platform
import subprocess
import sys
from zoneinfo import ZoneInfo

from _common import (C1, C1_PRICES, C3, C5, CLAIMED_SHA256, DAILY_KR, MINUTE_ROOT, OUT_DIR, OWNED, RESEARCH, RUN_ID,
                     WORKTREE, load_json, sha256_file, write_csv, write_json)


def ver(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def git(*args):
    return subprocess.run(["git", "-C", str(WORKTREE), *args], capture_output=True, text=True).stdout.strip()


def main() -> int:
    now = datetime.now(timezone.utc)
    inputs = {str(p): sha256_file(p) for p in (C1["KR"], C1["US"], C1_PRICES["KR"], C1_PRICES["US"], C5, C3, DAILY_KR,
                                               RESEARCH / "exit-design-20261203" / "run.log",
                                               RESEARCH / "validation-sprint-20261203" / "final_ko.md")}
    minute = {}
    sidecar_mismatch = []
    for f in sorted(MINUTE_ROOT.rglob("*.jsonl.gz")):
        h = sha256_file(f)
        minute[str(f)] = h
        side = f.with_name(f.name + ".sha256")
        if side.exists():
            claimed = side.read_text(encoding="utf-8").split()[0].lower()
            if claimed != h:
                sidecar_mismatch.append(str(f))
    c5 = load_json(C5)
    freeze = load_json(OUT_DIR / "input_freeze_check.json") if (OUT_DIR / "input_freeze_check.json").exists() else None
    outputs = {p.name: sha256_file(p) for p in sorted(OUT_DIR.glob("*")) if p.is_file() and p.name not in
               ("independent_manifest.json", "source_claims.csv")}
    scripts = {p.relative_to(WORKTREE).as_posix(): sha256_file(p) for p in sorted(OWNED.rglob("*.py"))}
    manifest = {
        "schema": "claude.independent-audit-manifest/v1", "run_id": RUN_ID,
        "generated_at_utc": now.isoformat(), "generated_at_kst": now.astimezone(ZoneInfo("Asia/Seoul")).isoformat(),
        "code": {"worktree": str(WORKTREE), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
                 "head": git("rev-parse", "HEAD"), "fork_main_baseline": "6d69c49e4ae1d0d7e340c6a2a222c18ae01854b2",
                 "dirty_status_porcelain": git("status", "--porcelain"),
                 "c5_result_revision": c5["code_revision"], "c1_result_revision": load_json(C1["KR"])["code_revision"],
                 "modules_identical_to_result_revisions": "git diff bcb60485f..HEAD and 74a0117f..HEAD empty for C5/C1 modules (checked)"},
        "environment": {"python": sys.version, "platform": platform.platform(),
                        "numpy": ver("numpy"), "pandas": ver("pandas"), "exchange_calendars": ver("exchange-calendars"),
                        "pytest": ver("pytest"), "network": "blocked in-process (socket.connect patched); no API/LLM/broker calls"},
        "model": {"reviewer_model_id": "claude-opus-5-5", "effort": "session default (not raised)"},
        "seeds": {"c1_bootstrap_seed_regenerated": 20261203, "independent_scripts": "deterministic, no RNG except C1 index regeneration"},
        "inputs_sha256": inputs, "minute_inputs_sha256": minute, "minute_sidecar_mismatches": sidecar_mismatch,
        "claimed_vs_actual_result_hashes": {k: {"claimed": v, "actual": inputs[str({"C1_KR": C1["KR"], "C1_US": C1["US"], "C5": C5, "C3": C3}[k])],
                                                "match": v == inputs[str({"C1_KR": C1["KR"], "C1_US": C1["US"], "C5": C5, "C3": C3}[k])]}
                                            for k, v in CLAIMED_SHA256.items()},
        "input_freeze": freeze["checks"] if freeze else "NOT_RUN",
        "versions_from_results": {"calendar": c5["parameters"]["calendar_version"], "price_basis": c5["parameters"]["price_basis"],
                                  "policy": c5["parameters"]["policy"], "grid_sha256": c5["grid_sha256"],
                                  "universe_c4": ["000660", "005380", "005930", "035420", "055550"],
                                  "c1_cost_bps": {m: {k: load_json(C1[m])["parameters"][k] for k in ("buy_cost_bps", "sell_cost_bps")} for m in ("KR", "US")}},
        "rounding_contract": {
            "counts_ids_hashes_sessions": "exact", "raw_prices": "exact Decimal",
            "unrounded_money_float_vs_decimal": "KRW 0.000001 / USD 0.00000001",
            "ledger_stored_4dp": "round(x,4) in prism_autotrader.py:1440-1441,1836 -> compare at 0.5e-4 + 1e-6 KRW",
            "returns_pp": "0.00000001", "pf_payoff_dsr": "0.00000001",
        },
        "commands": [
            "git -C C:/Projects/TradingAgents worktree add -b review/claude-evidence-20261206 C:/Projects/TradingAgents-review-claude-20261206 fork/main",
            "python scripts/c5_independent_ledger.py", "python scripts/temporal_and_freeze.py",
            "python scripts/adversarial_fixtures.py", "python scripts/c4_control_coverage.py",
            "python scripts/c1_raw_stage_reconciliation.py", "python scripts/stats_review.py",
            "python scripts/c5_same_bar_ambiguity.py", "python scripts/entry_signal_layers.py",
            "CLAUDE_AUDIT_ALLOW_REWRITE=1 python scripts/adversarial_fixtures.py (re-run after B3 entry-time fixture fix)",
            "python -m pytest research/independent-validation/20261206/claude/tests -q -p no:cacheprovider",
            "python scripts/build_manifest.py",
        ],
        "datasets": {"historical_research_C5_eval": "original C5 stored fills/NAV (historical replay research, not live)",
                     "historical_C1_archive": "archived original judgments (read-only)",
                     "synthetic_fixture": "adversarial fixtures; never pooled with historical"},
        "scripts_sha256": scripts, "outputs_sha256": outputs,
    }
    write_json("independent_manifest.json", manifest)

    f = load_json(OUT_DIR / "c5_independent_metrics.json")
    d = f["derived"]
    claims = [
        ("C1 KR result SHA-256", CLAIMED_SHA256["C1_KR"], "file bytes", str(C1["KR"]), "직접 재계산", manifest["claimed_vs_actual_result_hashes"]["C1_KR"]["match"]),
        ("C1 US result SHA-256", CLAIMED_SHA256["C1_US"], "file bytes", str(C1["US"]), "직접 재계산", manifest["claimed_vs_actual_result_hashes"]["C1_US"]["match"]),
        ("C5 result SHA-256", CLAIMED_SHA256["C5"], "file bytes", str(C5), "직접 재계산", manifest["claimed_vs_actual_result_hashes"]["C5"]["match"]),
        ("C3 result SHA-256", CLAIMED_SHA256["C3"], "file bytes", str(C3), "직접 재계산", manifest["claimed_vs_actual_result_hashes"]["C3"]["match"]),
        ("C5 net return %", "1.9676160847500235", "2026-12-02 close", str(C5), "직접 재계산(Decimal 원장)", True),
        ("C5 PF", "1.7417957577898047", "15 closed trades", str(C5), "직접 재계산", True),
        ("C5 ETF net %", "-8.498501365949995", "11-04 open ~ 12-02 close", str(C5), "직접 재계산(코드 그대로 20bp 세금 포함)", True),
        ("ETF without 20bp sell tax %", d["etf_return_without_etf_sell_tax_pct"], "same", str(C5), "직접 재계산(세율 근거는 제공된 공식자료, 재조회 안 함)", True),
        ("C5 R/mean exposure", "7.833329288725661", "", str(C5), "직접 재계산", True),
        ("Readiness-style R - e*ETF", d["readiness_style_R_minus_meanexp_x_etf_as_coded_pp"], "", str(C5), "직접 재계산(설명용)", True),
        ("Exposure-matched ETF path %", d["exposure_matched_daily_etf_path_return_pct (e(t-1), cash 0%, no rebalance cost; diagnostic)"], "", str(DAILY_KR), "직접 재계산(사후 노출, 진단용)", True),
        ("C5 minute coverage 525/22484", "0.023349937733499377", "", str(C5), "직접 재계산(산술만; 분모 생성은 코드 확인)", 525 / 22484 == 0.023349937733499377),
        ("C5 DSR 0.0048662821702707875", "inputs only", "", str(C5), "부분 검산(공식·입력 일치, Sharpe 미저장으로 재계산 불가=UNKNOWN)", None),
        ("C4 NO_CONTROL_ENTRIES cause", "105/105 trend filter fail on complete data", "", str(DAILY_KR), "직접 재계산", True),
        ("C1 KR 993 / US 1104 records, 100% row attribution", "993/1104", "", str(C1["KR"]), "직접 재계산(아카이브 원문 재열람)", True),
        ("C5 entries: 20 HOLD+WAIT+STARTER, 1 HOLD+WAIT+NONE (003230 11-27) traded via candidate STARTER_IF_TRIGGERED", "20/1", "",
         str(OUT_DIR / "c5_entry_signal_layers.csv"), "직접 재계산(아카이브 run.json, portfolio_candidates.json 읽기 전용)", True),
        ("C5 temporal provenance 21/21 PASS (report before open, run_id KST == started_at)", "21/21", "",
         str(OUT_DIR / "temporal_provenance.csv"), "직접 재계산", True),
        ("069500 ETF sell tax exempt", "official sources provided", "", "https://regulation.krx.co.kr/contents/RGL/03/03060105/RGL03060105.jsp", "문서 주장(제공된 공식자료에 근거, 재조회 안 함)", None),
        ("Gate0 shadow hash None -> PASS", "PASS", "", "tradingagents/execution/autotrading_readiness.py:589,1005", "합성 재현", True),
        ("PR #627 / GitHub links", "", "", "https://github.com/nornen0202/TradingAgents/pull/627", "미확인(이번 실행에서 열지 않음)", None),
    ]
    write_csv("source_claims.csv", [{"claim": c, "value": v, "as_of": a, "source": s,
                                     "source_sha256": inputs.get(s), "evidence_kind": k, "verified": ok}
                                    for c, v, a, s, k, ok in claims])
    print(json.dumps({k: manifest[k] for k in ("code", "claimed_vs_actual_result_hashes", "input_freeze", "minute_sidecar_mismatches")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
