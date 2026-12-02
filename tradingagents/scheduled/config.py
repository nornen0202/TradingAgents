from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from datetime import datetime, time
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

from cli.utils import normalize_ticker_symbol

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11 fallback
    import tomli as tomllib


ALL_ANALYSTS = ("market", "social", "news", "fundamentals")
VALID_TRADE_DATE_MODES = {"latest_available", "today", "previous_business_day", "explicit"}
VALID_TICKER_UNIVERSE_MODES = {"config_only", "config_plus_account", "account_only"}
VALID_RUN_MODES = {"full", "overlay_only", "selective_rerun_only", "portfolio_only"}
VALID_ANALYSIS_MODES = {"full", "smoke"}
DEFAULT_EXECUTION_CHECKPOINTS_BY_MARKET: dict[str, tuple[str, ...]] = {
    # KST anchors cover morning, lunch, and afternoon refresh windows.
    "KR": ("09:35", "10:35", "11:35", "12:35", "13:35", "14:35", "15:20"),
    "US": ("10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "15:50"),
}


@dataclass(frozen=True)
class RunSettings:
    tickers: list[str]
    market: str = "AUTO"
    market_declared: bool = False
    ticker_universe_mode: str = "config_only"
    analysts: list[str] = field(default_factory=lambda: list(ALL_ANALYSTS))
    output_language: str = "Korean"
    trade_date_mode: str = "latest_available"
    explicit_trade_date: str | None = None
    timezone: str = "Asia/Seoul"
    max_debate_rounds: int = 2
    max_risk_discuss_rounds: int = 2
    latest_market_data_lookback_days: int = 14
    latest_market_data_wait_minutes: float = 0.0
    latest_market_data_retry_interval_seconds: float = 300.0
    daily_bar_policy: str = "strict"
    continue_on_ticker_error: bool = True
    report_polisher_enabled: bool = True
    ticker_name_overrides: dict[str, str] = field(default_factory=dict)
    run_mode: str = "full"
    max_runtime_minutes: float = 0.0
    min_remaining_minutes_for_next_ticker: float = 0.0
    parallel_ticker_execution: bool = False
    max_parallel_tickers: int = 1
    per_ticker_timeout_minutes: float = 0.0
    codex_circuit_breaker_enabled: bool = False
    max_consecutive_codex_failures: int = 3
    fatal_error_patterns: tuple[str, ...] = tuple()
    daily_active_ticker_limit: int = 0
    analysis_mode: str = "full"
    parallel_analysts: bool = False
    analyst_max_concurrency: int = 2


@dataclass(frozen=True)
class LLMSettings:
    provider: str = "codex"
    quick_think_provider: str | None = None
    deep_think_provider: str | None = None
    output_think_provider: str | None = None
    quick_think_backend_url: str | None = None
    deep_think_backend_url: str | None = None
    output_think_backend_url: str | None = None
    deep_model: str = "gpt-6.2-sol"
    quick_model: str = "gpt-6.2-sol"
    output_model: str = "gpt-6.2-sol"
    writer_model: str = "gpt-6.2-sol"
    judge_model: str = "gpt-6.2-sol"
    codex_reasoning_effort: str = "medium"
    codex_quick_reasoning_effort: str = "medium"
    codex_deep_reasoning_effort: str = "xhigh"
    codex_output_reasoning_effort: str = "medium"
    codex_writer_reasoning_effort: str = "medium"
    codex_judge_reasoning_effort: str = "xhigh"
    codex_execution_summary_reasoning_effort: str = "medium"
    codex_summary: str = "none"
    codex_personality: str = "none"
    codex_request_timeout: float = 600.0
    codex_max_retries: int = 1
    codex_cleanup_threads: bool = True
    codex_preflight_mode: str = "per_client"
    codex_fallback_on_app_server_error: bool = False
    codex_workspace_dir: str | None = str(Path.home() / ".codex" / "tradingagents-workspace")
    codex_binary: str | None = None


@dataclass(frozen=True)
class TranslationSettings:
    backend: str = "nllb_ct2"
    model: str = "nllb-200-distilled-600m"
    model_path: str | None = None
    tokenizer_path: str | None = None
    device: str = "auto"
    compute_type: str = "auto"
    max_chunk_chars: int = 1800
    allow_llm_fallback: bool = True
    allow_large_model: bool = False


@dataclass(frozen=True)
class StorageSettings:
    archive_dir: Path
    site_dir: Path
    daily_history_capture_db: Path | None = None

    def __post_init__(self):
        if self.daily_history_capture_db is None:
            return
        capture = self.daily_history_capture_db.resolve()
        if any(capture.is_relative_to(root.resolve()) for root in (self.archive_dir, self.site_dir)):
            raise ValueError("Daily history capture database must be outside the archive and publishing roots.")


@dataclass(frozen=True)
class SiteSettings:
    title: str = "TradingAgents Daily Reports"
    subtitle: str = "Automated multi-agent market analysis powered by Codex"
    max_runs_on_homepage: int = 30
    max_published_runs: int = 120
    public_base_url: str = ""
    publish_account_snapshot: bool = False
    publish_paper_performance: bool = False
    refresh_research_prices: bool = False


@dataclass(frozen=True)
class ExecutionSettings:
    execution_refresh_enabled: bool = False
    execution_refresh_checkpoints_kst: tuple[str, ...] = tuple()
    execution_refresh_checkpoints_local: tuple[str, ...] = tuple()
    execution_checkpoint_timezone: str = "Asia/Seoul"
    execution_session_gate_enabled: bool = True
    execution_session_calendar: str | None = None
    execution_max_data_age_seconds: int = 180
    execution_publish_badges: bool = True
    execution_selective_rerun_enabled: bool = True
    execution_llm_summary_model: str | None = None
    execution_publish_debug: bool = False
    # Internal minute refresh: reuse research, omit slow report enrichment.
    execution_lightweight_refresh: bool = False
    session_confirmation_receipts_dir: Path | None = None
    session_observation_db: Path | None = None


@dataclass(frozen=True)
class SummaryImageSettings:
    enabled: bool = True
    mode: str = "deterministic_svg"
    publish_to_site: bool = True
    redact_account_values: bool = False
    image_model: str = "gpt-image-2"
    image_size: str = "1024x1536"
    image_quality: str = "medium"
    request_timeout: float = 180.0


@dataclass(frozen=True)
class PortfolioSettings:
    enabled: bool = False
    profile_path: Path | None = None
    profile_name: str = "kr_kis_default"
    continue_on_error: bool = True
    semantic_judge_enabled: bool = False
    action_judge_enabled: bool = False
    action_judge_top_n: int = 5
    report_polisher_enabled: bool = True


@dataclass(frozen=True)
class PortfolioPerformanceSettings:
    enabled: bool = True
    publish_to_site: bool = True
    public_sanitization: str = "mask_identifiers"
    periods: tuple[str, ...] = ("1M", "3M", "6M", "YTD", "1Y", "ALL")
    profit_calendar_enabled: bool = True
    profit_calendar_weeks: int = 8
    profit_calendar_months: int = 6
    profit_calendar_rolling_periods: tuple[str, ...] = ("1W", "1M", "3M", "6M", "YTD", "1Y", "ALL")
    kr_benchmarks: tuple[str, ...] = ("KOSPI", "KOSDAQ")
    us_benchmarks: tuple[str, ...] = ("SPY", "QQQ")
    price_provider: str = "yfinance"
    price_history_path: Path | None = None
    lookback_days: int = 800
    fetch_kis_ledger: bool = True
    min_coverage_ratio: float = 0.8
    broker_return_baseline_path: Path | None = None
    broker_period_start: str = ""
    broker_period_end: str = ""
    prefer_broker_reported_performance: bool = True
    show_snapshot_performance_when_unreconciled: bool = False
    etf_alternative_enabled: bool = True
    cashflow_baseline_path: Path | None = None
    etf_price_history_path: Path | None = None
    etf_fx_history_path: Path | None = None
    etf_alternative_include_start_asset: bool = True
    etf_alternative_transaction_cost_bps: float = 0.0
    etf_alternative_symbols: dict[str, str] = field(default_factory=dict)
    etf_alternative_currencies: dict[str, str] = field(default_factory=dict)
    etf_alternative_labels: dict[str, str] = field(default_factory=dict)
    etf_alternative_portfolios: dict[str, dict[str, float]] = field(default_factory=dict)
    etf_alternative_blended_weights: dict[str, float] = field(default_factory=dict)
    etf_dca_require_dated_cashflows: bool = True
    etf_dca_cashflow_source: str = "auto"
    etf_dca_period_start: str = ""
    etf_dca_period_end: str = ""
    etf_dca_price_basis: str = "close"
    etf_dca_cashflow_trade_timing: str = "same_day_close"
    etf_dca_withdrawal_policy: str = "pro_rata_current_weights"
    etf_dca_min_initial_seed_krw: int = 10_000
    etf_dca_reinvest_dividends: bool = True
    etf_dca_generate_standalone_report: bool = True
    etf_dca_show_in_portfolio_report: bool = True
    etf_dca_core_satellite_policy_enabled: bool = True
    alpha_policy_mode: str = "report_only"
    alpha_policy_reduce_target_pct: float = 15.0
    alpha_policy_min_action_samples: int = 5


@dataclass(frozen=True)
class PrismTelegramSettings:
    enabled: bool = False
    mode: str = "public_preview"
    channel: str = "stock_ai_agent"
    public_preview_url: str | None = None
    lookback_minutes: int = 180
    max_messages: int = 50
    timeout_seconds: float = 8.0
    max_payload_bytes: int = 5_000_000
    download_pdfs: bool = False
    private_archive_dir: Path | None = None
    state_path: Path | None = None
    session_path: Path | None = None
    session_string: str | None = None
    api_id: str | None = None
    api_hash: str | None = None
    bot_token: str | None = None
    max_pdf_bytes: int = 20_000_000
    fallback_to_public_preview: bool = True


@dataclass(frozen=True)
class PrismDashboardSettings:
    enabled: bool = False
    mode: str = "advisory"
    local_dashboard_json_path: Path | None = None
    local_sqlite_db_path: Path | None = None
    dashboard_json_url: str | None = None
    dashboard_base_url: str = "https://analysis.stocksimulation.kr"
    timeout_seconds: float = 5.0
    max_payload_bytes: int = 5_000_000
    use_live_http: bool = False
    use_html_scraping: bool = False
    confidence_cap: float = 0.25
    max_signal_age_hours: float = 72.0
    market: str | None = None
    use_for_candidate_generation: bool = False
    use_for_performance_benchmark: bool = False
    use_for_ui_comparison: bool = True
    allow_cross_market_candidates: bool = False
    allowed_markets: tuple[str, ...] = tuple()
    telegram: PrismTelegramSettings = field(default_factory=PrismTelegramSettings)

    @property
    def dashboard_url(self) -> str | None:
        return self.dashboard_json_url

    @property
    def local_json_path(self) -> Path | None:
        return self.local_dashboard_json_path

    @property
    def sqlite_path(self) -> Path | None:
        return self.local_sqlite_db_path


@dataclass(frozen=True)
class ExternalDataSettings:
    prism: PrismDashboardSettings = field(default_factory=PrismDashboardSettings)

    @property
    def prism_dashboard(self) -> PrismDashboardSettings:
        return self.prism


@dataclass(frozen=True)
class ScannerSettings:
    enabled: bool = False
    market: str = "KR"
    max_candidates: int = 10
    max_new_tickers_per_run: int = 5
    include_prism_candidates: bool = True
    prism_candidate_market_filter: str = "same_market"
    local_ohlcv_path: Path | None = None
    min_traded_value_krw: int = 10_000_000_000
    min_market_cap_krw: int = 500_000_000_000
    max_daily_change_pct: float = 20.0
    min_volume_ratio_to_market_avg: float = 0.2
    exclude_halted_or_low_liquidity: bool = True
    condition: dict[str, Any] | None = None


@dataclass(frozen=True)
class PerformanceSettings:
    enabled: bool = False
    store_path: Path | None = None
    update_outcomes_on_run: bool = False
    price_provider: str = "none"
    price_history_path: Path | None = None
    benchmark_ticker: str | None = None
    outcome_horizons: tuple[int, ...] = (1, 3, 5, 10, 20, 60)
    price_lookback_days: int = 120


@dataclass(frozen=True)
class AlertSettings:
    enabled: bool = False
    markdown_output_path: Path | None = None
    telegram_enabled: bool = False


@dataclass(frozen=True)
class UniverseSettings:
    enabled: bool = False
    max_tickers: int = 30
    max_candidates: int = 160
    history_days: int = 30
    exploration_slots: int = 3
    max_new_nonholdings: int = 6
    max_per_sector: int = 8
    quote_max_age_days: int = 7
    min_daily_value_usd: float = 10_000_000
    min_daily_value_krw: float = 2_000_000_000


@dataclass(frozen=True)
class ScheduledAnalysisConfig:
    run: RunSettings
    llm: LLMSettings
    translation: TranslationSettings
    storage: StorageSettings
    site: SiteSettings
    portfolio: PortfolioSettings
    portfolio_performance: PortfolioPerformanceSettings
    execution: ExecutionSettings
    summary_image: SummaryImageSettings
    external_data: ExternalDataSettings
    scanner: ScannerSettings
    performance: PerformanceSettings
    alerts: AlertSettings
    config_path: Path
    universe: UniverseSettings = field(default_factory=UniverseSettings)


def load_scheduled_config(path: str | Path) -> ScheduledAnalysisConfig:
    config_path = Path(path).resolve()
    with config_path.open("rb") as handle:
        raw = tomllib.load(handle)

    run_raw = raw.get("run") or {}
    llm_raw = raw.get("llm") or {}
    translation_raw = raw.get("translation") or {}
    storage_raw = raw.get("storage") or {}
    site_raw = raw.get("site") or {}
    portfolio_raw = raw.get("portfolio") or {}
    portfolio_performance_raw = raw.get("portfolio_performance") or {}
    etf_dca_benchmarks_raw = raw.get("etf_dca_benchmarks") or {}
    execution_raw = raw.get("execution") or {}
    session_receipts = _optional_string(execution_raw.get("session_confirmation_receipts_dir"))
    observation_root = os.environ.get("TRADINGAGENTS_FORWARD_OBSERVATION_ROOT")
    session_observation_db = _optional_string(execution_raw.get("session_observation_db"))
    if session_observation_db is None and session_receipts is None:
        session_observation_db = _optional_string(os.environ.get("TRADINGAGENTS_SESSION_OBSERVATION_DB"))
    if observation_root and session_receipts is None:
        session_receipts = str(Path(observation_root) / "confirmations")
        if session_observation_db is None:
            session_observation_db = str(Path(observation_root) / "observations.sqlite")
    summary_image_raw = raw.get("summary_image") or {}
    external_raw = raw.get("external") or {}
    external_data_raw = raw.get("external_data") or {}
    scanner_raw = raw.get("scanner") or {}
    performance_raw = raw.get("performance") or {}
    alerts_raw = raw.get("alerts") or {}

    tickers = _normalize_tickers(run_raw.get("tickers") or [])
    if not tickers:
        raise ValueError("Scheduled analysis config must declare at least one ticker in [run].tickers.")

    analysts = _normalize_analysts(run_raw.get("analysts") or list(ALL_ANALYSTS))

    trade_date_mode = str(run_raw.get("trade_date_mode", "latest_available")).strip().lower()
    daily_bar_policy = str(run_raw.get("daily_bar_policy", "strict")).strip().lower()
    if daily_bar_policy not in {"strict", "available"}:
        raise ValueError("daily_bar_policy must be strict or available")
    explicit_trade_date = None
    if run_raw.get("trade_date"):
        trade_date_mode = "explicit"
        explicit_trade_date = _validate_trade_date(str(run_raw["trade_date"]))
    elif trade_date_mode == "explicit":
        explicit_trade_date = _validate_trade_date(str(run_raw.get("explicit_trade_date", "")).strip())

    if trade_date_mode not in VALID_TRADE_DATE_MODES:
        raise ValueError(
            f"Unsupported trade_date_mode '{trade_date_mode}'. "
            f"Expected one of: {', '.join(sorted(VALID_TRADE_DATE_MODES))}."
        )

    timezone_name = str(run_raw.get("timezone", "Asia/Seoul")).strip()
    ZoneInfo(timezone_name)
    market_declared = "market" in run_raw and bool(str(run_raw.get("market") or "").strip())
    declared_market = str(run_raw.get("market", "AUTO")).strip().upper() or "AUTO"
    market_code = _normalize_market_code(declared_market, timezone_name=timezone_name)
    default_checkpoints = _default_execution_checkpoints_kst(market_code)
    checkpoint_timezone = str(
        execution_raw.get(
            "checkpoint_timezone",
            "America/New_York" if market_code == "US" and execution_raw.get("checkpoints_local") else "Asia/Seoul",
        )
    ).strip() or "Asia/Seoul"
    ZoneInfo(checkpoint_timezone)

    base_dir = config_path.parent
    archive_dir = _resolve_path(storage_raw.get("archive_dir", ".tradingagents-scheduled/archive"), base_dir)
    site_dir = _resolve_path(storage_raw.get("site_dir", "site"), base_dir)
    daily_history_capture = (_optional_string(storage_raw.get("daily_history_capture_db"))
                             or _optional_string(os.environ.get("TRADINGAGENTS_RESEARCH_PRICE_CAPTURE_DB")))
    if observation_root and daily_history_capture is None:
        daily_history_capture = str(Path(observation_root) / "research-prices.sqlite")

    codex_model_override = _optional_string(os.getenv("TRADINGAGENTS_CODEX_MODEL"))
    shared_provider = str(llm_raw.get("provider", "codex")).strip().lower() or "codex"
    tier_providers = {
        tier: (_optional_string(llm_raw.get(f"{tier}_think_provider")) or shared_provider).lower()
        for tier in ("quick", "deep", "output")
    }

    def codex_override(role: str, provider: str) -> str | None:
        if provider != "codex":
            return None
        return _optional_string(os.getenv(f"TRADINGAGENTS_CODEX_{role.upper()}_MODEL")) or codex_model_override

    quick_model_override = codex_override("quick", tier_providers["quick"])
    deep_model_override = codex_override("deep", tier_providers["deep"])
    output_model_override = codex_override("output", tier_providers["output"])
    writer_model_override = codex_override("writer", shared_provider)
    judge_model_override = codex_override("judge", shared_provider)
    execution_model_override = (
        _optional_string(os.getenv("TRADINGAGENTS_EXECUTION_LLM_SUMMARY_MODEL"))
        or (codex_model_override if shared_provider == "codex" else None)
    )
    codex_workspace_override = _optional_string(os.getenv("TRADINGAGENTS_CODEX_WORKSPACE_DIR"))

    return ScheduledAnalysisConfig(
        run=RunSettings(
            tickers=tickers,
            market=market_code,
            market_declared=market_declared,
            ticker_universe_mode=_normalize_ticker_universe_mode(run_raw.get("ticker_universe_mode", "config_only")),
            analysts=analysts,
            output_language=str(run_raw.get("output_language", "Korean")).strip() or "Korean",
            trade_date_mode=trade_date_mode,
            daily_bar_policy=daily_bar_policy,
            explicit_trade_date=explicit_trade_date,
            timezone=timezone_name,
            max_debate_rounds=int(run_raw.get("max_debate_rounds", 2)),
            max_risk_discuss_rounds=int(run_raw.get("max_risk_discuss_rounds", 2)),
            latest_market_data_lookback_days=int(run_raw.get("latest_market_data_lookback_days", 14)),
            latest_market_data_wait_minutes=max(
                0.0,
                float(run_raw.get("latest_market_data_wait_minutes", 0.0) or 0.0),
            ),
            latest_market_data_retry_interval_seconds=max(
                1.0,
                float(run_raw.get("latest_market_data_retry_interval_seconds", 300.0) or 300.0),
            ),
            continue_on_ticker_error=bool(run_raw.get("continue_on_ticker_error", True)),
            report_polisher_enabled=bool(run_raw.get("report_polisher_enabled", True)),
            ticker_name_overrides=_normalize_ticker_name_overrides(raw.get("ticker_names") or {}),
            run_mode=_normalize_run_mode(run_raw.get("run_mode", "full")),
            max_runtime_minutes=max(0.0, float(run_raw.get("max_runtime_minutes", 0.0) or 0.0)),
            min_remaining_minutes_for_next_ticker=max(
                0.0,
                float(run_raw.get("min_remaining_minutes_for_next_ticker", 0.0) or 0.0),
            ),
            parallel_ticker_execution=bool(run_raw.get("parallel_ticker_execution", False)),
            max_parallel_tickers=max(1, int(run_raw.get("max_parallel_tickers", 1) or 1)),
            per_ticker_timeout_minutes=max(0.0, float(run_raw.get("per_ticker_timeout_minutes", 0.0) or 0.0)),
            codex_circuit_breaker_enabled=bool(run_raw.get("codex_circuit_breaker_enabled", False)),
            max_consecutive_codex_failures=max(
                1,
                int(run_raw.get("max_consecutive_codex_failures", 3) or 3),
            ),
            fatal_error_patterns=_normalize_string_tuple(run_raw.get("fatal_error_patterns") or ()),
            daily_active_ticker_limit=max(0, int(run_raw.get("daily_active_ticker_limit", 0) or 0)),
            analysis_mode=_normalize_analysis_mode(run_raw.get("analysis_mode", "full")),
            parallel_analysts=bool(run_raw.get("parallel_analysts", False)),
            analyst_max_concurrency=max(1, int(run_raw.get("analyst_max_concurrency", 2))),
        ),
        llm=LLMSettings(
            provider=shared_provider,
            quick_think_provider=_optional_string(llm_raw.get("quick_think_provider")),
            deep_think_provider=_optional_string(llm_raw.get("deep_think_provider")),
            output_think_provider=_optional_string(llm_raw.get("output_think_provider")),
            quick_think_backend_url=_optional_string(llm_raw.get("quick_think_backend_url")),
            deep_think_backend_url=_optional_string(llm_raw.get("deep_think_backend_url")),
            output_think_backend_url=_optional_string(llm_raw.get("output_think_backend_url")),
            deep_model=deep_model_override
            or str(llm_raw.get("deep_model", "gpt-6.2-sol")).strip()
            or "gpt-6.2-sol",
            quick_model=quick_model_override
            or str(llm_raw.get("quick_model", "gpt-6.2-sol")).strip()
            or "gpt-6.2-sol",
            output_model=output_model_override
            or str(llm_raw.get("output_model", "gpt-6.2-sol")).strip()
            or "gpt-6.2-sol",
            writer_model=writer_model_override
            or str(llm_raw.get("writer_model", "gpt-6.2-sol")).strip()
            or "gpt-6.2-sol",
            judge_model=judge_model_override
            or str(llm_raw.get("judge_model", "gpt-6.2-sol")).strip()
            or "gpt-6.2-sol",
            codex_reasoning_effort=str(llm_raw.get("codex_reasoning_effort", "medium")).strip() or "medium",
            codex_quick_reasoning_effort=str(
                llm_raw.get("codex_quick_reasoning_effort", "medium")
            ).strip()
            or "medium",
            codex_deep_reasoning_effort=str(
                llm_raw.get("codex_deep_reasoning_effort", "xhigh")
            ).strip()
            or "xhigh",
            codex_output_reasoning_effort=str(
                llm_raw.get("codex_output_reasoning_effort", "medium")
            ).strip()
            or "medium",
            codex_writer_reasoning_effort=str(
                llm_raw.get("codex_writer_reasoning_effort", "medium")
            ).strip()
            or "medium",
            codex_judge_reasoning_effort=str(
                llm_raw.get("codex_judge_reasoning_effort", "xhigh")
            ).strip()
            or "xhigh",
            codex_execution_summary_reasoning_effort=str(
                llm_raw.get("codex_execution_summary_reasoning_effort", "medium")
            ).strip()
            or "medium",
            codex_summary=str(llm_raw.get("codex_summary", "none")).strip() or "none",
            codex_personality=str(llm_raw.get("codex_personality", "none")).strip() or "none",
            codex_request_timeout=float(llm_raw.get("codex_request_timeout", 600.0)),
            codex_max_retries=int(llm_raw.get("codex_max_retries", 1)),
            codex_cleanup_threads=bool(llm_raw.get("codex_cleanup_threads", True)),
            codex_preflight_mode=str(llm_raw.get("codex_preflight_mode", "per_client")).strip().lower()
            or "per_client",
            codex_fallback_on_app_server_error=bool(
                llm_raw.get("codex_fallback_on_app_server_error", False)
            ),
            codex_workspace_dir=codex_workspace_override
            or _optional_string(llm_raw.get("codex_workspace_dir"))
            or str(Path.home() / ".codex" / "tradingagents-workspace"),
            codex_binary=_optional_string(llm_raw.get("codex_binary")),
        ),
        translation=TranslationSettings(
            backend=str(translation_raw.get("backend", "nllb_ct2")).strip().lower() or "nllb_ct2",
            model=str(translation_raw.get("model", "nllb-200-distilled-600m")).strip()
            or "nllb-200-distilled-600m",
            model_path=_optional_string(translation_raw.get("model_path")),
            tokenizer_path=_optional_string(translation_raw.get("tokenizer_path")),
            device=str(translation_raw.get("device", "auto")).strip() or "auto",
            compute_type=str(translation_raw.get("compute_type", "auto")).strip() or "auto",
            max_chunk_chars=max(400, int(translation_raw.get("max_chunk_chars", 1800))),
            allow_llm_fallback=bool(translation_raw.get("allow_llm_fallback", True)),
            allow_large_model=bool(translation_raw.get("allow_large_model", False)),
        ),
        storage=StorageSettings(
            archive_dir=archive_dir,
            site_dir=site_dir,
            daily_history_capture_db=_resolve_path(daily_history_capture, base_dir) if daily_history_capture else None,
        ),
        site=SiteSettings(
            title=str(site_raw.get("title", "TradingAgents Daily Reports")).strip() or "TradingAgents Daily Reports",
            subtitle=str(
                site_raw.get(
                    "subtitle",
                    "Automated multi-agent market analysis powered by Codex",
                )
            ).strip()
            or "Automated multi-agent market analysis powered by Codex",
            max_runs_on_homepage=int(site_raw.get("max_runs_on_homepage", 30)),
            max_published_runs=int(site_raw.get("max_published_runs", 120)),
            public_base_url=str(site_raw.get("public_base_url", "")).strip(),
            publish_account_snapshot=bool(site_raw.get("publish_account_snapshot", False)),
            publish_paper_performance=bool(site_raw.get("publish_paper_performance", False)),
            refresh_research_prices=bool(site_raw.get("refresh_research_prices", False)),
        ),
        portfolio=PortfolioSettings(
            enabled=bool(portfolio_raw.get("enabled", False)),
            profile_path=(
                _resolve_path(portfolio_raw.get("profile_path", "portfolio_profiles.toml"), base_dir)
                if portfolio_raw.get("enabled", False) or portfolio_raw.get("profile_path")
                else None
            ),
            profile_name=str(portfolio_raw.get("profile_name", "kr_kis_default")).strip() or "kr_kis_default",
            continue_on_error=bool(portfolio_raw.get("continue_on_error", True)),
            semantic_judge_enabled=bool(portfolio_raw.get("semantic_judge_enabled", False)),
            action_judge_enabled=bool(portfolio_raw.get("action_judge_enabled", False)),
            action_judge_top_n=max(1, int(portfolio_raw.get("action_judge_top_n", 5))),
            report_polisher_enabled=bool(portfolio_raw.get("report_polisher_enabled", True)),
        ),
        portfolio_performance=_load_portfolio_performance_settings(
            portfolio_performance_raw,
            etf_dca_raw=etf_dca_benchmarks_raw,
            base_dir=base_dir,
        ),
        execution=ExecutionSettings(
            execution_refresh_enabled=bool(execution_raw.get("enabled", False)),
            execution_refresh_checkpoints_kst=_normalize_execution_checkpoints(
                execution_raw.get("checkpoints_kst"),
                default_checkpoints=tuple() if execution_raw.get("checkpoints_local") else default_checkpoints,
            ),
            execution_refresh_checkpoints_local=_normalize_execution_checkpoints(
                execution_raw.get("checkpoints_local"),
                default_checkpoints=tuple(),
            ),
            execution_checkpoint_timezone=checkpoint_timezone,
            execution_session_gate_enabled=bool(execution_raw.get("session_gate_enabled", True)),
            execution_session_calendar=_optional_string(execution_raw.get("session_calendar")),
            execution_max_data_age_seconds=max(30, int(execution_raw.get("max_data_age_seconds", 180))),
            execution_publish_badges=bool(execution_raw.get("publish_badges", True)),
            execution_selective_rerun_enabled=bool(execution_raw.get("selective_rerun_enabled", True)),
            execution_llm_summary_model=(
                execution_model_override
                if execution_model_override is not None
                else _optional_string(execution_raw.get("llm_summary_model"))
            ),
            execution_publish_debug=bool(execution_raw.get("publish_debug", False)),
            session_confirmation_receipts_dir=_resolve_path(session_receipts, base_dir) if session_receipts else None,
            session_observation_db=_resolve_path(session_observation_db, base_dir) if session_observation_db else None,
        ),
        summary_image=SummaryImageSettings(
            enabled=bool(summary_image_raw.get("enabled", True)),
            mode=_normalize_summary_image_mode(summary_image_raw.get("mode", "deterministic_svg")),
            publish_to_site=bool(summary_image_raw.get("publish_to_site", True)),
            redact_account_values=bool(summary_image_raw.get("redact_account_values", False)),
            image_model=str(summary_image_raw.get("image_model", "gpt-image-2")).strip() or "gpt-image-2",
            image_size=str(summary_image_raw.get("image_size", "1024x1536")).strip() or "1024x1536",
            image_quality=str(summary_image_raw.get("image_quality", "medium")).strip() or "medium",
            request_timeout=float(summary_image_raw.get("request_timeout", 180.0)),
        ),
        external_data=_load_external_data_settings(
            external_raw=external_raw,
            external_data_raw=external_data_raw,
            base_dir=base_dir,
            default_market=market_code,
        ),
        scanner=_load_scanner_settings(scanner_raw, base_dir=base_dir, default_market=market_code),
        performance=_load_performance_settings(performance_raw, base_dir=base_dir),
        alerts=_load_alert_settings(alerts_raw, base_dir=base_dir),
        config_path=config_path,
        universe=_load_universe_settings(raw.get("universe") or {}),
    )


def _load_universe_settings(raw: dict) -> UniverseSettings:
    values = {name: raw.get(name, getattr(UniverseSettings(), name)) for name in UniverseSettings.__dataclass_fields__}
    for name in ("max_tickers", "max_candidates", "history_days", "exploration_slots", "max_new_nonholdings", "max_per_sector", "quote_max_age_days"):
        values[name] = int(values[name])
    for name in ("min_daily_value_usd", "min_daily_value_krw"):
        values[name] = float(values[name])
        if not 0 < values[name] < float("inf"):
            raise ValueError(f"universe.{name} must be positive and finite")
    if not 1 <= values["max_tickers"] <= 30:
        raise ValueError("universe.max_tickers must be between 1 and 30")
    if not values["max_tickers"] <= values["max_candidates"] <= 250:
        raise ValueError("universe.max_candidates must cover max_tickers and be <= 250")
    if not 1 <= values["history_days"] <= 90 or not 1 <= values["quote_max_age_days"] <= 7:
        raise ValueError("Invalid universe history/quote age bounds")
    if not 0 <= values["exploration_slots"] <= values["max_new_nonholdings"] <= 30 or not 1 <= values["max_per_sector"] <= 30:
        raise ValueError("Invalid universe exploration, turnover or sector limits")
    return UniverseSettings(**values)


def _infer_market_code(timezone_name: str) -> str:
    normalized = str(timezone_name or "").strip().lower()
    if normalized in {"asia/seoul", "asia/tokyo"}:
        return "KR"
    if normalized.startswith("america/"):
        return "US"
    return "KR"


def _normalize_market_code(value: str, *, timezone_name: str) -> str:
    market = str(value or "").strip().upper()
    if market in {"US", "KR"}:
        return market
    return _infer_market_code(timezone_name)


def _default_execution_checkpoints_kst(market_code: str) -> tuple[str, ...]:
    normalized = str(market_code or "").strip().upper()
    if normalized == "US":
        # US checkpoints are derived from New York regular session anchors:
        # hourly in-session checkpoints plus a near-close checkpoint, then
        # converted to KST with DST awareness for legacy checkpoints_kst configs.
        return _convert_market_times_to_kst(
            market_timezone="America/New_York",
            anchor_times=tuple(
                time(hour=hour) for hour in range(10, 16)
            )
            + (time(hour=15, minute=50),),
        )
    return DEFAULT_EXECUTION_CHECKPOINTS_BY_MARKET["KR"]


def _convert_market_times_to_kst(
    *,
    market_timezone: str,
    anchor_times: tuple[time, ...],
) -> tuple[str, ...]:
    market_tz = ZoneInfo(market_timezone)
    kst_tz = ZoneInfo("Asia/Seoul")
    market_now = datetime.now(market_tz)
    result: list[str] = []
    for anchor in anchor_times:
        market_dt = datetime.combine(market_now.date(), anchor, tzinfo=market_tz)
        result.append(market_dt.astimezone(kst_tz).strftime("%H:%M"))
    return tuple(result)


def with_overrides(
    config: ScheduledAnalysisConfig,
    *,
    archive_dir: str | Path | None = None,
    site_dir: str | Path | None = None,
    tickers: Iterable[str] | None = None,
    ticker_universe_mode: str | None = None,
    trade_date: str | None = None,
    run_mode: str | None = None,
    analysis_mode: str | None = None,
    max_parallel_tickers: int | None = None,
    per_ticker_timeout_minutes: float | None = None,
    daily_active_ticker_limit: int | None = None,
    execution_refresh_enabled: bool | None = None,
) -> ScheduledAnalysisConfig:
    run = config.run
    storage = config.storage
    execution = config.execution

    if tickers is not None:
        run = replace(run, tickers=_normalize_tickers(tickers))
    if ticker_universe_mode:
        run = replace(run, ticker_universe_mode=_normalize_ticker_universe_mode(ticker_universe_mode))
    if trade_date:
        run = replace(run, trade_date_mode="explicit", explicit_trade_date=_validate_trade_date(trade_date))
    if run_mode:
        run = replace(run, run_mode=_normalize_run_mode(run_mode))
    if analysis_mode:
        run = replace(run, analysis_mode=_normalize_analysis_mode(analysis_mode))
    if max_parallel_tickers is not None:
        run = replace(run, max_parallel_tickers=max(1, int(max_parallel_tickers or 1)))
    if per_ticker_timeout_minutes is not None:
        run = replace(run, per_ticker_timeout_minutes=max(0.0, float(per_ticker_timeout_minutes or 0.0)))
    if daily_active_ticker_limit is not None:
        run = replace(run, daily_active_ticker_limit=max(0, int(daily_active_ticker_limit or 0)))
    if execution_refresh_enabled is not None:
        execution = replace(execution, execution_refresh_enabled=bool(execution_refresh_enabled))
    if archive_dir:
        storage = replace(storage, archive_dir=Path(archive_dir).expanduser().resolve())
    if site_dir:
        storage = replace(storage, site_dir=Path(site_dir).expanduser().resolve())

    return replace(config, run=run, storage=storage, execution=execution)


def _normalize_tickers(values: Iterable[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    seen_identity: set[str] = set()
    for value in values:
        ticker = normalize_ticker_symbol(str(value))
        if not ticker or ticker in seen:
            continue
        identity_key = _ticker_identity_key(ticker)
        if identity_key in seen_identity:
            continue
        seen.add(ticker)
        seen_identity.add(identity_key)
        normalized.append(ticker)
    return normalized


def _ticker_identity_key(ticker: str) -> str:
    normalized = str(ticker or "").strip().upper()
    if len(normalized) == 6 and normalized.isdigit():
        return f"KR:{normalized}"
    if normalized.endswith(".KS") or normalized.endswith(".KQ"):
        base = normalized[:-3]
        if len(base) == 6 and base.isdigit():
            return f"KR:{base}"
    return normalized


def _normalize_execution_checkpoints(
    raw_value: object,
    *,
    default_checkpoints: tuple[str, ...],
) -> tuple[str, ...]:
    if raw_value is None:
        return default_checkpoints
    values = tuple(str(item).strip() for item in (raw_value or []) if str(item).strip())
    return values or default_checkpoints


def _normalize_ticker_universe_mode(value: object) -> str:
    mode = str(value or "config_only").strip().lower()
    if mode not in VALID_TICKER_UNIVERSE_MODES:
        raise ValueError(
            f"Unsupported ticker_universe_mode '{mode}'. "
            f"Expected one of: {', '.join(sorted(VALID_TICKER_UNIVERSE_MODES))}."
        )
    return mode


def _normalize_run_mode(value: object) -> str:
    mode = str(value or "full").strip().lower()
    if mode not in VALID_RUN_MODES:
        raise ValueError(
            f"Unsupported run_mode '{mode}'. "
            f"Expected one of: {', '.join(sorted(VALID_RUN_MODES))}."
        )
    return mode


def _normalize_analysis_mode(value: object) -> str:
    mode = str(value or "full").strip().lower()
    if mode not in VALID_ANALYSIS_MODES:
        raise ValueError(
            f"Unsupported analysis_mode '{mode}'. "
            f"Expected one of: {', '.join(sorted(VALID_ANALYSIS_MODES))}."
        )
    return mode


def _normalize_string_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        candidates = value.split(",")
    else:
        candidates = value or ()
    return tuple(str(item).strip() for item in candidates if str(item).strip())


def _normalize_summary_image_mode(value: object) -> str:
    mode = str(value or "deterministic_svg").strip().lower()
    aliases = {
        "svg": "deterministic_svg",
        "deterministic": "deterministic_svg",
        "openai": "openai_image",
        "ai": "openai_image",
    }
    mode = aliases.get(mode, mode)
    valid_modes = {"deterministic_svg", "openai_image", "both"}
    if mode not in valid_modes:
        raise ValueError(
            f"Unsupported summary_image.mode '{mode}'. "
            f"Expected one of: {', '.join(sorted(valid_modes))}."
        )
    return mode


def _load_external_data_settings(
    *,
    external_raw: dict[str, object],
    external_data_raw: dict[str, object],
    base_dir: Path,
    default_market: str,
) -> ExternalDataSettings:
    prism_raw = {}
    if isinstance(external_raw, dict):
        prism_raw = external_raw.get("prism") or {}
    if not prism_raw and isinstance(external_data_raw, dict):
        prism_raw = external_data_raw.get("prism") or external_data_raw.get("prism_dashboard") or {}
    if not isinstance(prism_raw, dict):
        prism_raw = {}
    telegram_raw = prism_raw.get("telegram") if isinstance(prism_raw.get("telegram"), dict) else {}
    enabled = _env_bool("PRISM_EXTERNAL_ENABLED", bool(prism_raw.get("enabled", False)))
    local_json = _env_optional_path("PRISM_DASHBOARD_JSON_PATH", _first_config_value(prism_raw, "local_dashboard_json_path", "local_json_path"), base_dir)
    sqlite_path = _env_optional_path("PRISM_SQLITE_DB_PATH", _first_config_value(prism_raw, "local_sqlite_db_path", "sqlite_path"), base_dir)
    dashboard_json_url = _env_string("PRISM_DASHBOARD_JSON_URL", _optional_string(_first_config_value(prism_raw, "dashboard_json_url", "dashboard_url")))
    dashboard_base_url = _env_string(
        "PRISM_DASHBOARD_BASE_URL",
        _optional_string(prism_raw.get("dashboard_base_url")) or "https://analysis.stocksimulation.kr",
    )
    return ExternalDataSettings(
        prism=PrismDashboardSettings(
            enabled=enabled,
            mode=str(prism_raw.get("mode", "advisory")).strip().lower() or "advisory",
            local_dashboard_json_path=local_json,
            local_sqlite_db_path=sqlite_path,
            dashboard_json_url=dashboard_json_url,
            dashboard_base_url=dashboard_base_url or "https://analysis.stocksimulation.kr",
            timeout_seconds=_env_float("PRISM_TIMEOUT_SECONDS", float(prism_raw.get("timeout_seconds", 5.0) or 5.0)),
            max_payload_bytes=_env_int("PRISM_MAX_PAYLOAD_BYTES", int(prism_raw.get("max_payload_bytes", 5_000_000) or 5_000_000)),
            use_live_http=_env_bool("PRISM_USE_LIVE_HTTP", bool(prism_raw.get("use_live_http", False))),
            use_html_scraping=_env_bool("PRISM_USE_HTML_SCRAPING", bool(prism_raw.get("use_html_scraping", False))),
            confidence_cap=float(prism_raw.get("confidence_cap", 0.25) or 0.25),
            max_signal_age_hours=max(1.0, float(prism_raw.get("max_signal_age_hours", 72.0) or 72.0)),
            market=_optional_string(prism_raw.get("market")) or default_market,
            use_for_candidate_generation=bool(prism_raw.get("use_for_candidate_generation", False)),
            use_for_performance_benchmark=bool(prism_raw.get("use_for_performance_benchmark", False)),
            use_for_ui_comparison=bool(prism_raw.get("use_for_ui_comparison", True)),
            allow_cross_market_candidates=bool(prism_raw.get("allow_cross_market_candidates", False)),
            allowed_markets=_normalize_market_sequence(prism_raw.get("allowed_markets")),
            telegram=_load_prism_telegram_settings(telegram_raw, base_dir=base_dir),
        )
    )


def _load_prism_telegram_settings(raw: dict[str, object], *, base_dir: Path) -> PrismTelegramSettings:
    raw = raw if isinstance(raw, dict) else {}
    return PrismTelegramSettings(
        enabled=_env_bool("PRISM_TELEGRAM_ENABLED", bool(raw.get("enabled", False))),
        mode=(
            _env_string("PRISM_TELEGRAM_MODE", _optional_string(raw.get("mode")))
            or "public_preview"
        ).strip().lower(),
        channel=_env_string("PRISM_TELEGRAM_CHANNEL", _optional_string(raw.get("channel"))) or "stock_ai_agent",
        public_preview_url=_env_string(
            "PRISM_TELEGRAM_PUBLIC_PREVIEW_URL",
            _optional_string(raw.get("public_preview_url")),
        ),
        lookback_minutes=max(
            0,
            _env_int("PRISM_TELEGRAM_LOOKBACK_MINUTES", int(raw.get("lookback_minutes", 180) or 180)),
        ),
        max_messages=max(
            1,
            _env_int("PRISM_TELEGRAM_MAX_MESSAGES", int(raw.get("max_messages", 50) or 50)),
        ),
        timeout_seconds=max(
            1.0,
            _env_float("PRISM_TELEGRAM_TIMEOUT_SECONDS", float(raw.get("timeout_seconds", 8.0) or 8.0)),
        ),
        max_payload_bytes=max(
            1024,
            _env_int("PRISM_TELEGRAM_MAX_PAYLOAD_BYTES", int(raw.get("max_payload_bytes", 5_000_000) or 5_000_000)),
        ),
        download_pdfs=_env_bool("PRISM_TELEGRAM_DOWNLOAD_PDFS", bool(raw.get("download_pdfs", False))),
        private_archive_dir=_env_optional_path("PRISM_TELEGRAM_PRIVATE_ARCHIVE_DIR", raw.get("private_archive_dir"), base_dir),
        state_path=_env_optional_path("PRISM_TELEGRAM_STATE_PATH", raw.get("state_path"), base_dir),
        session_path=_env_optional_path("TELEGRAM_SESSION_PATH", raw.get("session_path"), base_dir),
        session_string=_env_string("TELEGRAM_SESSION_STRING", _optional_string(raw.get("session_string"))),
        api_id=_env_string("TELEGRAM_API_ID", _optional_string(raw.get("api_id"))),
        api_hash=_env_string("TELEGRAM_API_HASH", _optional_string(raw.get("api_hash"))),
        bot_token=_env_string("TELEGRAM_BOT_TOKEN", _optional_string(raw.get("bot_token"))),
        max_pdf_bytes=max(
            1024,
            _env_int("PRISM_TELEGRAM_MAX_PDF_BYTES", int(raw.get("max_pdf_bytes", 20_000_000) or 20_000_000)),
        ),
        fallback_to_public_preview=_env_bool(
            "PRISM_TELEGRAM_FALLBACK_TO_PUBLIC_PREVIEW",
            bool(raw.get("fallback_to_public_preview", True)),
        ),
    )


def _load_scanner_settings(raw: dict[str, object], *, base_dir: Path, default_market: str) -> ScannerSettings:
    raw = raw if isinstance(raw, dict) else {}
    from tradingagents.scanner.conditions import validate_condition
    condition = validate_condition(raw["condition"]) if raw.get("condition") is not None else None
    return ScannerSettings(
        enabled=bool(raw.get("enabled", False)),
        market=str(raw.get("market", default_market)).strip().upper() or default_market,
        max_candidates=max(1, int(raw.get("max_candidates", 10) or 10)),
        max_new_tickers_per_run=max(0, int(raw.get("max_new_tickers_per_run", 5) or 5)),
        include_prism_candidates=bool(raw.get("include_prism_candidates", True)),
        prism_candidate_market_filter=_normalize_prism_candidate_market_filter(
            raw.get("prism_candidate_market_filter", "same_market")
        ),
        local_ohlcv_path=_resolve_optional_path(raw.get("local_ohlcv_path"), base_dir),
        min_traded_value_krw=int(raw.get("min_traded_value_krw", 10_000_000_000) or 10_000_000_000),
        min_market_cap_krw=int(raw.get("min_market_cap_krw", 500_000_000_000) or 500_000_000_000),
        max_daily_change_pct=float(raw.get("max_daily_change_pct", 20.0) or 20.0),
        min_volume_ratio_to_market_avg=float(raw.get("min_volume_ratio_to_market_avg", 0.2) or 0.2),
        exclude_halted_or_low_liquidity=bool(raw.get("exclude_halted_or_low_liquidity", True)),
        condition=condition,
    )


def _load_portfolio_performance_settings(
    raw: dict[str, object],
    *,
    base_dir: Path,
    etf_dca_raw: dict[str, object] | None = None,
) -> PortfolioPerformanceSettings:
    raw = raw if isinstance(raw, dict) else {}
    etf_dca_raw = etf_dca_raw if isinstance(etf_dca_raw, dict) else {}
    min_coverage_raw = raw.get("min_coverage_ratio") if "min_coverage_ratio" in raw else 0.8
    etf_symbols, etf_currencies, etf_labels = _load_etf_instrument_settings(raw, etf_dca_raw)
    etf_portfolios, etf_blended = _load_etf_portfolio_settings(raw, etf_dca_raw)
    manual_cashflow_path = (
        etf_dca_raw.get("manual_cashflow_csv_path")
        or etf_dca_raw.get("manual_cashflow_json_path")
        or raw.get("cashflow_baseline_path")
    )
    if not manual_cashflow_path:
        default_cashflow_path = base_dir / "account_cashflows.csv"
        if default_cashflow_path.exists():
            manual_cashflow_path = default_cashflow_path
    return PortfolioPerformanceSettings(
        enabled=bool(raw.get("enabled", True)),
        publish_to_site=bool(raw.get("publish_to_site", True)),
        public_sanitization=str(raw.get("public_sanitization", "mask_identifiers")).strip().lower()
        or "mask_identifiers",
        periods=_normalize_string_sequence(
            raw.get("periods"),
            default=("1M", "3M", "6M", "YTD", "1Y", "ALL"),
            uppercase=True,
        ),
        profit_calendar_enabled=bool(raw.get("profit_calendar_enabled", True)),
        profit_calendar_weeks=max(1, int(raw.get("profit_calendar_weeks", 8) or 8)),
        profit_calendar_months=max(1, int(raw.get("profit_calendar_months", 6) or 6)),
        profit_calendar_rolling_periods=_normalize_string_sequence(
            raw.get("profit_calendar_rolling_periods"),
            default=("1W", "1M", "3M", "6M", "YTD", "1Y", "ALL"),
            uppercase=True,
        ),
        kr_benchmarks=_normalize_string_sequence(
            raw.get("kr_benchmarks"),
            default=("KOSPI", "KOSDAQ"),
            uppercase=True,
        ),
        us_benchmarks=_normalize_string_sequence(
            raw.get("us_benchmarks"),
            default=("SPY", "QQQ"),
            uppercase=True,
        ),
        price_provider=str(raw.get("price_provider", "yfinance")).strip().lower() or "yfinance",
        price_history_path=_resolve_optional_path(raw.get("price_history_path"), base_dir),
        lookback_days=max(30, int(raw.get("lookback_days", 800) or 800)),
        fetch_kis_ledger=bool(raw.get("fetch_kis_ledger", True)),
        min_coverage_ratio=_clamp_ratio(min_coverage_raw, default=0.8),
        broker_return_baseline_path=_resolve_optional_path(raw.get("broker_return_baseline_path"), base_dir),
        broker_period_start=str(raw.get("broker_period_start", "") or "").strip(),
        broker_period_end=str(raw.get("broker_period_end", "") or "").strip(),
        prefer_broker_reported_performance=bool(raw.get("prefer_broker_reported_performance", True)),
        show_snapshot_performance_when_unreconciled=bool(raw.get("show_snapshot_performance_when_unreconciled", False)),
        etf_alternative_enabled=bool(
            raw.get("etf_alternative_enabled", etf_dca_raw.get("enabled", True))
        ),
        cashflow_baseline_path=_resolve_optional_path(manual_cashflow_path, base_dir),
        etf_price_history_path=_resolve_optional_path(
            raw.get("etf_price_history_path") or etf_dca_raw.get("price_history_path"),
            base_dir,
        ),
        etf_fx_history_path=_resolve_optional_path(
            raw.get("etf_fx_history_path") or etf_dca_raw.get("fx_history_path"),
            base_dir,
        ),
        etf_alternative_include_start_asset=bool(
            raw.get("etf_alternative_include_start_asset", etf_dca_raw.get("include_start_asset", True))
        ),
        etf_alternative_transaction_cost_bps=max(
            0.0,
            float(
                raw.get(
                    "etf_alternative_transaction_cost_bps",
                    etf_dca_raw.get("transaction_cost_bps", 0.0),
                )
                or 0.0
            ),
        ),
        etf_alternative_symbols=etf_symbols,
        etf_alternative_currencies=etf_currencies,
        etf_alternative_labels=etf_labels,
        etf_alternative_portfolios=etf_portfolios,
        etf_alternative_blended_weights=etf_blended,
        etf_dca_require_dated_cashflows=bool(etf_dca_raw.get("require_dated_cashflows", True)),
        etf_dca_cashflow_source=str(etf_dca_raw.get("cashflow_source", "auto") or "auto").strip().lower(),
        etf_dca_period_start=str(etf_dca_raw.get("period_start", "") or "").strip(),
        etf_dca_period_end=str(etf_dca_raw.get("period_end", "") or "").strip(),
        etf_dca_price_basis=str(etf_dca_raw.get("price_basis", "close") or "close").strip().lower(),
        etf_dca_cashflow_trade_timing=str(
            etf_dca_raw.get("cashflow_trade_timing", "same_day_close") or "same_day_close"
        ).strip().lower(),
        etf_dca_withdrawal_policy=str(
            etf_dca_raw.get("withdrawal_policy", "pro_rata_current_weights") or "pro_rata_current_weights"
        ).strip().lower(),
        etf_dca_min_initial_seed_krw=max(
            0,
            int(etf_dca_raw.get("min_initial_seed_krw", raw.get("etf_dca_min_initial_seed_krw", 10_000)) or 0),
        ),
        etf_dca_reinvest_dividends=bool(etf_dca_raw.get("reinvest_dividends", True)),
        etf_dca_generate_standalone_report=bool(etf_dca_raw.get("generate_standalone_report", True)),
        etf_dca_show_in_portfolio_report=bool(etf_dca_raw.get("show_in_portfolio_report", True)),
        etf_dca_core_satellite_policy_enabled=bool(etf_dca_raw.get("core_satellite_policy_enabled", True)),
        alpha_policy_mode=str(raw.get("alpha_policy_mode", etf_dca_raw.get("alpha_policy_mode", "report_only")) or "report_only").strip().lower(),
        alpha_policy_reduce_target_pct=max(
            0.0,
            float(raw.get("alpha_policy_reduce_target_pct", etf_dca_raw.get("alpha_policy_reduce_target_pct", 15.0)) or 15.0),
        ),
        alpha_policy_min_action_samples=max(
            1,
            int(raw.get("alpha_policy_min_action_samples", etf_dca_raw.get("alpha_policy_min_action_samples", 5)) or 5),
        ),
    )


def _load_etf_instrument_settings(
    raw: dict[str, object],
    etf_dca_raw: dict[str, object],
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    symbols = _normalize_string_mapping(raw.get("etf_alternative_symbols"))
    currencies = _normalize_string_mapping(raw.get("etf_alternative_currencies"))
    labels = _normalize_string_mapping(raw.get("etf_alternative_labels"))
    instruments = etf_dca_raw.get("instruments") if isinstance(etf_dca_raw, dict) else {}
    if isinstance(instruments, dict):
        for raw_key, value in instruments.items():
            if not isinstance(value, dict):
                continue
            key = _normalize_etf_key(raw_key)
            ticker = _optional_string(value.get("ticker"))
            currency = _optional_string(value.get("currency"))
            label = _optional_string(value.get("display_name"))
            if ticker:
                symbols[key] = ticker
            if currency:
                currencies[key] = currency.upper()
            if label:
                labels[key] = label
    return symbols, currencies, labels


def _load_etf_portfolio_settings(
    raw: dict[str, object],
    etf_dca_raw: dict[str, object],
) -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    portfolios = _normalize_nested_float_mapping(raw.get("etf_alternative_portfolios"))
    blended = _normalize_float_mapping(raw.get("etf_alternative_blended_weights"))
    raw_portfolios = etf_dca_raw.get("portfolios") if isinstance(etf_dca_raw, dict) else {}
    if isinstance(raw_portfolios, dict):
        for raw_key, value in raw_portfolios.items():
            if not isinstance(value, dict):
                continue
            portfolio_key = _normalize_etf_portfolio_key(raw_key)
            weights = value.get("weights") if isinstance(value.get("weights"), dict) else value
            parsed = {
                _normalize_etf_key(key): float(number)
                for key, raw_number in (weights or {}).items()
                if (number := _float_or_none(raw_number)) is not None
            }
            if parsed:
                if portfolio_key == "BLENDED":
                    blended = parsed
                else:
                    portfolios[portfolio_key] = parsed
    return portfolios, blended


def _normalize_string_mapping(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {_normalize_etf_key(key): str(item).strip() for key, item in value.items() if str(key).strip()}


def _normalize_float_mapping(value: object) -> dict[str, float]:
    if not isinstance(value, dict):
        return {}
    result: dict[str, float] = {}
    for key, item in value.items():
        number = _float_or_none(item)
        if number is not None:
            result[_normalize_etf_key(key)] = number
    return result


def _normalize_nested_float_mapping(value: object) -> dict[str, dict[str, float]]:
    if not isinstance(value, dict):
        return {}
    result: dict[str, dict[str, float]] = {}
    for key, item in value.items():
        parsed = _normalize_float_mapping(item)
        if parsed:
            result[_normalize_etf_portfolio_key(key)] = parsed
    return result


def _normalize_etf_key(value: object) -> str:
    key = str(value or "").strip().upper().replace("-", "_")
    aliases = {
        "KOSPI200": "KOSPI200",
        "KOSPI_200": "KOSPI200",
        "KOSDAQ150": "KOSDAQ150",
        "KOSDAQ_150": "KOSDAQ150",
        "SP500": "SP500",
        "S&P500": "SP500",
        "SP500_KRW": "SP500_KRW",
        "SP500_KR": "SP500_KRW",
        "NASDAQ100": "NASDAQ100",
        "NASDAQ_100": "NASDAQ100",
        "NASDAQ100_KRW": "NASDAQ100_KRW",
        "NASDAQ100_KR": "NASDAQ100_KRW",
    }
    return aliases.get(key, key)


def _normalize_etf_portfolio_key(value: object) -> str:
    key = str(value or "").strip().upper().replace("-", "_")
    if "BLENDED" in key:
        return "BLENDED"
    return _normalize_etf_key(key)


def _clamp_ratio(value: object, *, default: float) -> float:
    if value is None:
        return float(default)
    try:
        number = float(value)
    except (TypeError, ValueError):
        return float(default)
    return max(0.0, min(1.0, number))


def _load_performance_settings(raw: dict[str, object], *, base_dir: Path) -> PerformanceSettings:
    raw = raw if isinstance(raw, dict) else {}
    return PerformanceSettings(
        enabled=bool(raw.get("enabled", False)),
        store_path=_resolve_optional_path(raw.get("store_path"), base_dir),
        update_outcomes_on_run=bool(raw.get("update_outcomes_on_run", False)),
        price_provider=(
            _env_string("TRADINGAGENTS_PERFORMANCE_PRICE_PROVIDER", _optional_string(raw.get("price_provider")))
            or "none"
        ).strip().lower(),
        price_history_path=_env_optional_path(
            "TRADINGAGENTS_PERFORMANCE_PRICE_HISTORY_PATH",
            raw.get("price_history_path"),
            base_dir,
        ),
        benchmark_ticker=_env_string(
            "TRADINGAGENTS_PERFORMANCE_BENCHMARK_TICKER",
            _optional_string(raw.get("benchmark_ticker")),
        ),
        outcome_horizons=_normalize_int_sequence(raw.get("outcome_horizons"), default=(1, 3, 5, 10, 20, 60)),
        price_lookback_days=max(1, int(raw.get("price_lookback_days", 120) or 120)),
    )


def _normalize_string_sequence(
    raw_value: object,
    *,
    default: tuple[str, ...],
    uppercase: bool = False,
) -> tuple[str, ...]:
    if raw_value is None:
        return default
    result: list[str] = []
    for item in raw_value or []:
        text = str(item).strip()
        if not text:
            continue
        result.append(text.upper() if uppercase else text)
    return tuple(dict.fromkeys(result)) or default


def _load_alert_settings(raw: dict[str, object], *, base_dir: Path) -> AlertSettings:
    raw = raw if isinstance(raw, dict) else {}
    return AlertSettings(
        enabled=bool(raw.get("enabled", False)),
        markdown_output_path=_resolve_optional_path(raw.get("markdown_output_path"), base_dir),
        telegram_enabled=bool(raw.get("telegram_enabled", False)),
    )


def _normalize_analysts(values: Iterable[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        analyst = str(value).strip().lower()
        if analyst not in ALL_ANALYSTS:
            raise ValueError(
                f"Unsupported analyst '{analyst}'. Expected only: {', '.join(ALL_ANALYSTS)}."
            )
        if analyst in seen:
            continue
        seen.add(analyst)
        normalized.append(analyst)
    return normalized or list(ALL_ANALYSTS)


def _normalize_ticker_name_overrides(values: dict[str, object]) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for key, value in (values or {}).items():
        ticker = normalize_ticker_symbol(str(key))
        name = str(value).strip()
        if ticker and name:
            normalized[ticker] = name
    return normalized


def _resolve_path(value: str | os.PathLike[str], base_dir: Path) -> Path:
    expanded = os.path.expanduser(os.path.expandvars(str(value)))
    path = Path(expanded)
    if not path.is_absolute():
        path = (base_dir / path).resolve()
    return path


def _first_config_value(raw: dict[str, object], *keys: str) -> object | None:
    for key in keys:
        if key in raw and raw[key] not in (None, ""):
            return raw[key]
    return None


def _env_string(name: str, default: str | None) -> str | None:
    value = os.getenv(name)
    if value is None:
        return default
    text = value.strip()
    return text or None


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _env_optional_path(name: str, default: object, base_dir: Path) -> Path | None:
    value = os.getenv(name)
    if value is not None:
        default = value
    return _resolve_optional_path(default, base_dir)


def _resolve_optional_path(value: object, base_dir: Path) -> Path | None:
    text = _optional_string(value)
    if text is None:
        return None
    return _resolve_path(text, base_dir)


def _optional_string(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _float_or_none(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = value.replace(",", "").replace("%", "").strip()
        if not value:
            return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_int_sequence(value: object, *, default: tuple[int, ...]) -> tuple[int, ...]:
    if value is None:
        return default
    if isinstance(value, str):
        raw_values = [item.strip() for item in value.split(",")]
    else:
        try:
            raw_values = [str(item).strip() for item in value]  # type: ignore[operator]
        except TypeError:
            raw_values = [str(value).strip()]
    result: list[int] = []
    for item in raw_values:
        if not item:
            continue
        try:
            horizon = int(item)
        except ValueError:
            continue
        if horizon > 0 and horizon not in result:
            result.append(horizon)
    return tuple(result) or default


def _normalize_market_sequence(value: object) -> tuple[str, ...]:
    if value is None:
        return tuple()
    if isinstance(value, str):
        raw_values = [item.strip() for item in value.split(",")]
    else:
        try:
            raw_values = [str(item).strip() for item in value]  # type: ignore[operator]
        except TypeError:
            raw_values = [str(value).strip()]
    result: list[str] = []
    for item in raw_values:
        market = item.upper()
        if market in {"KR", "US"} and market not in result:
            result.append(market)
    return tuple(result)


def _normalize_prism_candidate_market_filter(value: object) -> str:
    mode = str(value or "same_market").strip().lower()
    if mode not in {"same_market", "all", "disabled"}:
        raise ValueError(
            "Unsupported scanner.prism_candidate_market_filter "
            f"'{mode}'. Expected one of: same_market, all, disabled."
        )
    return mode


def _validate_trade_date(value: str) -> str:
    text = value.strip()
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        raise ValueError(f"Invalid trade date '{value}'. Expected YYYY-MM-DD.")
    return text
