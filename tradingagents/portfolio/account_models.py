from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Any


def _serialize(value: Any) -> Any:
    if is_dataclass(value):
        return {key: _serialize(item) for key, item in asdict(value).items()}
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, dict):
        return {str(key): _serialize(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_serialize(item) for item in value]
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    return value


@dataclass(frozen=True)
class InstrumentIdentity:
    broker_symbol: str
    canonical_ticker: str
    yahoo_symbol: str
    krx_code: str | None
    dart_corp_code: str | None
    display_name: str
    exchange: str
    country: str
    currency: str

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


@dataclass(frozen=True)
class PendingOrder:
    broker_order_id: str
    broker_symbol: str
    canonical_ticker: str | None
    side: str
    qty: float
    remaining_qty: float
    status: str

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


@dataclass(frozen=True)
class Position:
    broker_symbol: str
    canonical_ticker: str
    display_name: str
    sector: str | None
    quantity: float
    available_qty: float
    avg_cost_krw: int
    market_price_krw: int
    market_value_krw: int
    unrealized_pnl_krw: int

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


@dataclass(frozen=True)
class AccountConstraints:
    min_cash_buffer_krw: int = 0
    min_trade_krw: int = 100_000
    max_single_name_weight: float = 0.35
    max_sector_weight: float = 0.50
    max_daily_turnover_ratio: float = 0.30
    max_order_count_per_day: int = 5
    respect_existing_weights_softly: bool = True

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


@dataclass(frozen=True)
class AccountSnapshot:
    snapshot_id: str
    as_of: str
    broker: str
    account_id: str
    currency: str
    settled_cash_krw: int
    available_cash_krw: int
    buying_power_krw: int
    total_equity_krw: int | None = None
    snapshot_health: str = "VALID"
    cash_diagnostics: dict[str, Any] = field(default_factory=dict)
    pending_orders: tuple[PendingOrder, ...] = tuple()
    positions: tuple[Position, ...] = tuple()
    constraints: AccountConstraints = field(default_factory=AccountConstraints)
    warnings: tuple[str, ...] = tuple()

    @property
    def account_value_krw(self) -> int:
        if self.total_equity_krw is not None:
            return int(self.total_equity_krw)
        return int(max(self.available_cash_krw, 0) + sum(position.market_value_krw for position in self.positions))

    def find_position(self, canonical_ticker: str) -> Position | None:
        for position in self.positions:
            if position.canonical_ticker == canonical_ticker:
                return position
        return None

    def to_dict(self) -> dict[str, Any]:
        payload = _serialize(self)
        payload["account_value_krw"] = self.account_value_krw
        return payload


@dataclass(frozen=True)
class PortfolioProfile:
    name: str
    enabled: bool
    broker: str
    broker_environment: str
    read_only: bool
    account_no: str | None
    product_code: str | None
    manual_snapshot_path: Path | None
    csv_positions_path: Path | None
    private_output_dirname: str
    watch_tickers: tuple[str, ...]
    trigger_budget_krw: int
    constraints: AccountConstraints
    continue_on_error: bool = True
    market_scope: str = "kr"
    allow_intraday_pilot: bool = False
    intraday_pilot_max_krw: int = 600_000
    intraday_pilot_min_time_kst: str = "10:30"
    intraday_pilot_require_vwap: bool = True
    intraday_pilot_require_adjusted_rvol: bool = True
    intraday_pilot_forbid_failed_breakout: bool = True
    min_profit_take_return_pct: float = 8.0
    profit_take_ready_score: float = 0.65
    profit_take_stage1_fraction: float = 0.20
    profit_take_stage2_fraction: float = 0.30
    profit_take_trailing_fraction: float = 0.25
    profit_take_keep_core_fraction: float = 0.45
    opportunity_capture_enabled: bool = False
    opportunity_capture_sleeve_nav_pct: float = 7.5
    opportunity_capture_per_pilot_nav_pct: float = 1.0
    opportunity_capture_max_loss_nav_pct: float = 0.3
    max_pilot_stop_distance_pct: float = 12.0
    soft_prism_conflict_allows_pilot: bool = True
    capital_policy_enabled: bool = False

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


@dataclass(frozen=True)
class PortfolioCandidate:
    snapshot_id: str
    instrument: InstrumentIdentity
    is_held: bool
    market_value_krw: int
    quantity: float
    available_qty: float
    sector: str | None
    structured_decision: dict[str, Any] | None
    data_coverage: dict[str, Any]
    quality_flags: tuple[str, ...]
    vendor_health: dict[str, Any]
    suggested_action_now: str
    suggested_action_if_triggered: str
    trigger_conditions: tuple[str, ...]
    confidence: float
    stance: str
    entry_action: str
    setup_quality: str
    rationale: str
    strategy_state: str = "hold_or_watch"
    execution_feasibility_now: str = "not_actionable_now"
    portfolio_relative_action: str = "WATCH"
    relative_action_reason: str = ""
    relative_action_reason_codes: tuple[str, ...] = tuple()
    risk_action: str = "NONE"
    risk_action_reason_codes: tuple[str, ...] = tuple()
    risk_action_level: dict[str, Any] | None = None
    sell_side_category: str = "none"
    sell_intent: str = "NONE"
    sell_trigger_status: str = "NONE"
    sell_size_plan: str = "NONE"
    thesis_after_sell: str = "UNKNOWN"
    position_metrics: dict[str, Any] = field(default_factory=dict)
    profit_taking_plan: dict[str, Any] = field(default_factory=dict)
    budget_blocked_actionable: bool = False
    stale_but_triggerable: bool = False
    funding_source_score: float = 0.0
    capital_reallocation_rank: int | None = None
    trigger_profile: dict[str, Any] = field(default_factory=dict)
    decision_source: str = "RULE_ONLY"
    thesis_strength: float = 0.0
    timing_readiness: float = 0.0
    reason_codes: tuple[str, ...] = tuple()
    review_required: bool = False
    score_now: float = 0.0
    score_triggered: float = 0.0
    gate_reasons: tuple[str, ...] = tuple()
    external_signals: tuple[Any, ...] = tuple()
    prism_agreement: str = "no_prism_signal"
    external_signal_score_delta: float = 0.0
    external_signal_notes: tuple[str, ...] = tuple()
    buy_matrix: dict[str, Any] | None = None
    data_health: dict[str, Any] = field(default_factory=dict)
    entry_conditions: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = _serialize(self)
        if self.entry_conditions is None:
            del payload["entry_conditions"]
        payload["broker_symbol"] = self.instrument.broker_symbol
        payload["canonical_ticker"] = self.instrument.canonical_ticker
        payload["display_name"] = self.instrument.display_name
        return payload


@dataclass(frozen=True)
class PortfolioAction:
    canonical_ticker: str
    display_name: str
    priority: int
    confidence: float
    action_now: str
    delta_krw_now: int
    target_weight_now: float
    action_if_triggered: str
    delta_krw_if_triggered: int
    target_weight_if_triggered: float
    trigger_conditions: tuple[str, ...]
    rationale: str
    data_health: dict[str, Any]
    strategy_state: str = "hold_or_watch"
    execution_feasibility_now: str = "not_actionable_now"
    portfolio_relative_action: str = "WATCH"
    relative_action_reason: str = ""
    relative_action_reason_codes: tuple[str, ...] = tuple()
    risk_action: str = "NONE"
    risk_action_reason_codes: tuple[str, ...] = tuple()
    risk_action_level: dict[str, Any] | None = None
    sell_side_category: str = "none"
    sell_intent: str = "NONE"
    sell_trigger_status: str = "NONE"
    sell_size_plan: str = "NONE"
    thesis_after_sell: str = "UNKNOWN"
    position_metrics: dict[str, Any] = field(default_factory=dict)
    profit_taking_plan: dict[str, Any] = field(default_factory=dict)
    budget_blocked_actionable: bool = False
    stale_but_triggerable: bool = False
    funding_source_score: float = 0.0
    capital_reallocation_rank: int | None = None
    decision_source: str = "RULE_ONLY"
    timing_readiness: float = 0.0
    reason_codes: tuple[str, ...] = tuple()
    review_required: bool = False
    trigger_type: str | None = None
    gate_reasons: tuple[str, ...] = tuple()
    sector: str | None = None
    external_signals: tuple[Any, ...] = tuple()
    prism_agreement: str = "no_prism_signal"
    external_signal_score_delta: float = 0.0
    external_signal_notes: tuple[str, ...] = tuple()
    buy_matrix: dict[str, Any] | None = None

    planned_sell_quantity_now: int | None = None
    planned_sell_quantity_if_triggered: int | None = None
    quantity_policy: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)


@dataclass(frozen=True)
class PortfolioRecommendation:
    snapshot_id: str
    report_date: str
    account_value_krw: int
    recommended_cash_after_now_krw: int
    recommended_cash_after_triggered_krw: int
    market_regime: str
    actions: tuple[PortfolioAction, ...]
    portfolio_risks: tuple[str, ...]
    data_health_summary: dict[str, Any]
    candidate_counts: dict[str, int] = field(default_factory=dict)
    funding_plan: dict[str, Any] = field(default_factory=dict)
    scenario_plan: dict[str, Any] = field(default_factory=dict)
    recommended_buying_power_after_now_krw: int | None = None
    recommended_buying_power_after_triggered_krw: int | None = None
    recommended_settled_cash_after_now_krw: int | None = None
    recommended_settled_cash_after_triggered_krw: int | None = None
    action_lift_audit: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return _serialize(self)
