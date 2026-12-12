"""Profile of the US overlay pre-quote phase (baseline lookup + bootstrap).

NOT read-only: besides its temp run dir it writes into ARCHIVE. The source manifest
lookup can update the discovery index, and the lightweight bootstrap publishes
missing blobs under ARCHIVE/research-snapshots. Run it against a disposable copy
of the archive, never the operational one.

usage: profile_overlay_bootstrap.py ROOT ARCHIVE_COPY [US|KR] --archive-is-disposable-copy
"""
import cProfile, pstats, io, sys, time, tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

if "--archive-is-disposable-copy" not in sys.argv:
    sys.exit(__doc__)
sys.argv.remove("--archive-is-disposable-copy")

ROOT = Path(sys.argv[1]); ARCHIVE = Path(sys.argv[2]); MARKET = sys.argv[3].upper() if len(sys.argv) > 3 else "US"
sys.path.insert(0, str(ROOT))
from tradingagents.scheduled.config import load_scheduled_config
from tradingagents.scheduled import runner

cfg = load_scheduled_config(ROOT / "config" / ("scheduled_analysis_korea.toml" if MARKET == "KR" else "scheduled_analysis.toml"))
cfg = replace(cfg, run=replace(cfg.run, run_mode="overlay_only"), storage=replace(cfg.storage, archive_dir=ARCHIVE),
    execution=replace(cfg.execution, execution_refresh_enabled=True, execution_lightweight_refresh=True,
                      execution_max_data_age_seconds=120, execution_llm_summary_model=None))
now = datetime.now(timezone.utc)

t = time.perf_counter()
ev = {}
base = runner._resolve_latest_full_overlay_baseline_manifest(ARCHIVE, market=MARKET, now=now, write_discovery_index=False,
        partial_required_tickers=() if MARKET == "KR" else None, discovery_evidence=ev)
print("baseline_lookup_s", round(time.perf_counter() - t, 2), base.get("run_id"), ev)

# find the real source manifest the bootstrap will use and its tickers
t = time.perf_counter()
src = runner._resolve_latest_overlay_source_manifest(ARCHIVE, tickers=None, market=MARKET, now=now)
print("source_manifest_resolve_s", round(time.perf_counter() - t, 2), src.get("run_id") if src else None)
tickers = [r["ticker"] for r in src["tickers"] if r.get("status") == "success"]
print("tickers", len(tickers))

run_dir = Path(tempfile.mkdtemp(prefix="ta-profile-"))
pr = cProfile.Profile()
t = time.perf_counter()
pr.enable()
try:
    runner._bootstrap_overlay_inputs_from_latest_run(config=cfg, run_dir=run_dir, tickers=tickers, now=now)
finally:
    pr.disable()
print("bootstrap_s", round(time.perf_counter() - t, 2))
for sort in ("cumulative", "tottime"):
    s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats(sort).print_stats(22)
    print("=== sort", sort); print(s.getvalue()[:6500])
print("run_dir", run_dir)
