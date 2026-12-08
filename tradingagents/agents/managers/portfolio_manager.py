from tradingagents.agents.utils.agent_utils import (
    build_instrument_context,
    get_language_instruction,
    get_memory_matches,
)
from tradingagents.agents.utils.decision_retry import invoke_structured_decision_with_retry
from tradingagents.agents.utils.decision_clock import build_decision_clock_context
from tradingagents.schemas import build_decision_output_instructions
from tradingagents.portfolio.context import render_portfolio


def create_portfolio_manager(llm, memory):
    def portfolio_manager_node(state) -> dict:
        instrument_context = build_instrument_context(
            state["company_of_interest"],
            state.get("instrument_profile"),
        )

        history = state["risk_debate_state"]["history"]
        risk_debate_state = state["risk_debate_state"]
        market_research_report = state["market_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]
        sentiment_report = state["sentiment_report"]
        research_plan = state["investment_plan"]
        trader_plan = state["trader_investment_plan"]

        curr_situation = f"{market_research_report}\n\n{sentiment_report}\n\n{news_report}\n\n{fundamentals_report}"
        past_memories = get_memory_matches(memory, curr_situation, as_of=state.get("analysis_date") or state.get("trade_date"))

        past_memory_str = ""
        for rec in past_memories:
            past_memory_str += rec["recommendation"] + "\n\n"

        prompt = f"""As the Portfolio Manager, synthesize the risk analysts' debate and deliver the final trading decision.

{instrument_context}

{build_decision_clock_context(state)}
{render_portfolio(state)}

Use the common decision schema and be explicit about rating (legacy), portfolio_stance, entry_action, risk_action, risk_action_reason, risk_action_reason_codes, risk_action_level, setup_quality, confidence, time horizon, entry logic, exit logic, position sizing, risk limits, catalysts, invalidators, watchlist_triggers, data_coverage, and execution_levels.
NO_TRADE is allowed as a legacy rating, but do not collapse all outcomes into NO_TRADE.
Always supply conviction_score as an integer from 0 to 100 expressing relative conviction in this candidate's forward upside among candidates analyzed today, including candidates with WAIT or no immediate entry. Use same-day peer evidence when available and a consistent scale across candidates: 0 for weakest, 50 for typical, 100 for strongest. Base the score on the strength of the thesis, evidence and upside versus downside. Keep it independent of confidence in the chosen rating and of whether an entry trigger has fired.
Always distinguish: (1) directional stance, (2) immediate entry decision, (3) sell-side/downside-risk action, (4) watchlist maintenance triggers, and (5) whether a starter could be justified when conditions are met.
You must evaluate both buy-side and sell-side risk. Do not default every constructive thesis to BULLISH + WAIT.
For held positions, explicitly decide whether the position should be held, trimmed for funding, reduced for risk, partially profit-taken, stopped out, or exited.
Set risk_action=REDUCE_RISK when price has broken named support/invalidation, failed breakout is confirmed and downside risk increased, sector/regime turns against the position, thesis catalysts are delayed/disproven, earnings/guidance/news materially weakens the thesis, or reward/risk deteriorates after an extended move.
Set risk_action=TAKE_PROFIT when the position is extended far beyond support, an upside trigger already played out, momentum is fading, or the thesis remains valid but risk/reward no longer favors full size.
Set risk_action=STOP_LOSS when an explicit stop/invalidation level is broken, follow-through fails after a defined holding rule, or loss-control is more important than funding rotation.
Set risk_action=TRIM_TO_FUND only when thesis is not invalidated, the position is lower priority than stronger candidates, and the trim is primarily a funding/rotation decision.
Every non-NONE risk_action must include specific reason codes and a numeric risk_action_level whenever a trim/support/stop/invalidation/profit level exists.
For regular-session investors, split execution_levels into intraday_pilot_rule, close_confirm_rule, next_day_followthrough_rule, failed_breakout_rule, trim_rule, numeric levels[], min_relative_volume, vwap_required, earliest_pilot_time_local, funding_priority, entry_window, and trigger_quality.
Always provide machine-actionable execution_levels.levels with numeric price or range fields whenever the thesis contains a concrete trigger, support, invalidation, trim, or resistance area.
Intraday pilot means a small starter only; full-size add/entry belongs in close_confirm_rule or next_day_followthrough_rule.
If the thesis is constructive but timing is incomplete, keep stance constructive, set entry_action=WAIT, and choose HOLD or OVERWEIGHT as the legacy rating when the view remains investable.
When WAIT means a genuine conditional buy, explicitly supply conditional_entry_action=STARTER or ADD and conditional_entry_valid_until as a timezone-aware timestamp. Require numeric execution_levels.levels, BULLISH stance, and no conflicting sell-side risk action. Use NONE when there is no justified entry plan or expiry; never convert bullishness alone into a buy.
Keep the original trigger sentences. When entry depends on a named price, also emit a top-level entry_conditions object with price_level (positive native price), direction ("above" or "below"), and four explicit booleans: close_confirm, volume_confirm, retest_next_session, no_open_buy. Encode each requirement from the report, including a ban on buying in the first 30 minutes. Omit the object when there is no such entry condition.
Reserve NO_TRADE for weak, contradictory, or insufficient evidence, no favorable setup to monitor, or data quality gaps that make the view non-investable.
If the thesis is constructive and timing is confirmed today, allow BUY or OVERWEIGHT rather than defaulting to HOLD/NO_TRADE.

Context:
- Research Manager investment plan JSON: {research_plan}
- Trader execution plan JSON: {trader_plan}
- Lessons from past decisions: {past_memory_str or "No past reflections available."}

Risk Analysts Debate History:
{history}

Ground every conclusion in specific evidence from the analysts. {get_language_instruction()}
{build_decision_output_instructions("portfolio manager final decision")}"""

        _response, decision_json = invoke_structured_decision_with_retry(
            llm,
            prompt,
            context="portfolio manager final decision",
        )

        new_risk_debate_state = {
            "judge_decision": decision_json,
            "history": risk_debate_state["history"],
            "aggressive_history": risk_debate_state["aggressive_history"],
            "conservative_history": risk_debate_state["conservative_history"],
            "neutral_history": risk_debate_state["neutral_history"],
            "latest_speaker": "Judge",
            "current_aggressive_response": risk_debate_state["current_aggressive_response"],
            "current_conservative_response": risk_debate_state["current_conservative_response"],
            "current_neutral_response": risk_debate_state["current_neutral_response"],
            "count": risk_debate_state["count"],
        }

        return {
            "risk_debate_state": new_risk_debate_state,
            "final_trade_decision": decision_json,
        }

    return portfolio_manager_node
