"""Independent Decimal rebuild of the C5 selected lane (atr2.0/policy/10): fills, costs, cash, daily NAV, exposure,
PF/payoff/win-rate, ETF benchmark (as coded, tax-corrected, price-only, exposure-matched) and ATR risk.

Independence: does NOT import tradingagents. Inputs are the raw fills stored in the original C5 JSON
(entry_execution/exit_execution raw_fill_price, quantity), the policy cost parameters stored in the same JSON,
and the unadjusted daily panel daily-bars-kr.json. The cost formula is re-derived from the documented shadow
contract (buy: raw*(1+slip), cash debit eff*q*(1+fee); sell: raw*(1-slip), gross*(1-(fee+tax))).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
import json
import re
import sys
from zoneinfo import ZoneInfo

from _common import C5, DAILY_KR, D, load_json, sha256_file, write_csv, write_json

KST = ZoneInfo("Asia/Seoul")
TOL_KRW = Decimal("0.000001")
TOL_STORED4 = Decimal("0.00005") + TOL_KRW      # 0.5e-4 KRW (stored at 4 dp) + numeric tolerance
TOL_PCT = Decimal("0.00000001")
TOL_RATIO = Decimal("0.00000001")


def q4(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)


def main() -> int:
    raw = load_json(C5)
    ev = raw["evaluation"]
    policy = raw["parameters"]["policy"]
    fee, slip, tax = (D(policy[k]) / Decimal(10000) for k in ("fee_bps", "slippage_bps", "kr_sell_tax_bps"))
    capital = D(policy["kr_initial_capital"])
    lane = next(l for l in ev["lanes"] if l["key"] == ev["selected"])
    trades, opens, curve = lane["trades"], lane["open_positions"], lane["equity_curve"]

    daily = load_json(DAILY_KR)
    bars = defaultdict(dict)
    for row in daily["rows"]:
        bars[row["ticker"]][date.fromisoformat(row["date"])] = {k: D(row[k]) for k in ("open", "high", "low", "close")}
    calendar = sorted(bars["069500"])            # independent session calendar (ETF trades every KRX session)

    # ------------------------------------------------------------------ fills and per-trade costs
    events = []         # (fill_time, ticker, cash_delta, qty_delta)
    cost_rows = []
    for kind, rows in (("closed", trades), ("open", opens)):
        for t in rows:
            q = Decimal(int(t["quantity"]))
            raw_buy = D(t["entry_execution"]["raw_fill_price"])
            eff_buy = raw_buy * (1 + slip)
            buy_debit = eff_buy * q * (1 + fee)
            opened = datetime.fromisoformat(t["opened_at"])
            events.append((opened, t["ticker"], -buy_debit, q, "BUY"))
            day = opened.astimezone(KST).date()
            bar = bars[t["ticker"][:6]].get(day)
            phase = {"00:01": "open", "06:29": "close"}.get(opened.astimezone(timezone.utc).strftime("%H:%M"), "other")
            bar_price = bar[phase] if bar and phase in ("open", "close") else None
            row = {
                "dataset": "historical_research_C5_eval", "lane": ev["selected"], "status": kind, "ticker": t["ticker"],
                "quantity": int(q), "opened_at": t["opened_at"], "closed_at": t.get("closed_at"),
                "source_run_id": t["source_run_id"], "entry_price_evidence": t["entry_execution"]["price_evidence"],
                "entry_phase": phase, "raw_buy": str(raw_buy), "daily_bar_price_same_phase": str(bar_price) if bar_price is not None else None,
                "raw_buy_vs_daily_bar": ("MATCH" if bar_price == raw_buy else "MISMATCH") if bar_price is not None else "N/A",
                "orig_buy_price": t["buy_price"], "indep_buy_price_q4": str(q4(eff_buy)),
                "buy_price_diff": str(D(t["buy_price"]) - q4(eff_buy)),
                "indep_buy_cash_debit": str(buy_debit),
            }
            if kind == "closed":
                raw_sell = D(t["exit_execution"]["raw_fill_price"])
                eff_sell = raw_sell * (1 - slip)
                gross = eff_sell * q
                sell_cost = gross * (fee + tax)
                buy_p = D(t["buy_price"])                      # the ledger books P&L on the stored, rounded buy price
                buy_cost = buy_p * q * fee
                net_proceeds = gross - sell_cost
                net_pnl = net_proceeds - (buy_p * q + buy_cost)
                closed = datetime.fromisoformat(t["closed_at"])
                events.append((closed, t["ticker"], net_proceeds, -q, "SELL"))
                cday = closed.astimezone(KST).date()
                cbar = bars[t["ticker"][:6]].get(cday)
                row.update({
                    "exit_reason": t["exit_reason"], "exit_price_evidence": t["exit_execution"]["price_evidence"],
                    "raw_sell": str(raw_sell),
                    "exit_bar_low": str(cbar["low"]) if cbar else None, "exit_bar_high": str(cbar["high"]) if cbar else None,
                    "exit_bar_open": str(cbar["open"]) if cbar else None,
                    "orig_sell_price": t["sell_price"], "indep_sell_price_q4": str(q4(eff_sell)),
                    "sell_price_diff": str(D(t["sell_price"]) - q4(eff_sell)),
                    "orig_fee_and_tax": t["fee_and_tax"], "indep_fee_and_tax": str(buy_cost + sell_cost),
                    "fee_and_tax_diff": str(D(t["fee_and_tax"]) - (buy_cost + sell_cost)),
                    "orig_net_pnl": t["net_pnl"], "indep_net_pnl": str(net_pnl),
                    "net_pnl_diff": str(D(t["net_pnl"]) - net_pnl),
                    "cost_applications": "buy_slip=1,buy_fee=1,sell_slip=1,sell_fee=1,sell_tax=1",
                })
                ok = all(abs(Decimal(row[k])) <= TOL_STORED4 for k in ("buy_price_diff", "sell_price_diff", "fee_and_tax_diff", "net_pnl_diff"))
            else:
                ok = abs(Decimal(row["buy_price_diff"])) <= TOL_STORED4
                row["cost_applications"] = "buy_slip=1,buy_fee=1 (sale pending: terminal liquidation cost applied in NAV)"
            row["verdict"] = "PASS" if ok and row["raw_buy_vs_daily_bar"] != "MISMATCH" else "FAIL"
            cost_rows.append(row)

    # ------------------------------------------------------------------ cash and daily NAV
    events.sort(key=lambda e: e[0])
    nav_rows = []
    returns = []
    exposures = []
    prev = capital
    final = {}
    for index, point in enumerate(curve):
        day = date.fromisoformat(point["date"])
        close_utc = datetime(day.year, day.month, day.day, 15, 30, tzinfo=KST)
        cash = capital + sum((e[2] for e in events if e[0] <= close_utc), Decimal(0))
        holdings = defaultdict(Decimal)
        for e in events:
            if e[0] <= close_utc:
                holdings[e[1]] += e[3]
        holdings = {k: v for k, v in holdings.items() if v != 0}
        marks = point["mark_prices"]
        mark_issues = []
        if set(holdings) != set(marks):
            mark_issues.append(f"HOLDINGS_MISMATCH indep={sorted(holdings)} orig={sorted(marks)}")
        marked = Decimal(0)
        for ticker, qty in holdings.items():
            m = D(marks[ticker]) if ticker in marks else None
            dclose = bars[ticker[:6]].get(day, {}).get("close")
            if m is None:
                mark_issues.append(f"{ticker}:NO_MARK")
                continue
            if dclose is None:
                mark_issues.append(f"{ticker}:NO_DAILY_CLOSE")
            elif dclose != m:
                mark_issues.append(f"{ticker}:mark {m} != daily close {dclose} (minute close mark?)")
            marked += qty * m
        equity = cash + marked
        liquidated = cash + marked * (1 - slip) * (1 - (fee + tax))
        exposure = marked / equity if equity else None
        used = liquidated if index == len(curve) - 1 else equity
        ret = used / prev - 1
        prev = used
        returns.append(ret)
        exposures.append(exposure)
        diff_eq = D(point["equity"]) - equity
        diff_liq = D(point["liquidated_equity"]) - liquidated
        diff_exp = D(point["exposure"]) - exposure
        nav_rows.append({
            "dataset": "historical_research_C5_eval", "currency": "KRW", "session": point["date"],
            "valuation_time_kst": "15:30 close (C5 study_valuation, daily close or minute session-close mark)",
            "indep_cash": str(cash), "indep_positions_value": str(marked),
            "positions": json.dumps({k: int(v) for k, v in sorted(holdings.items())}),
            "orig_equity": point["equity"], "indep_equity": str(equity), "equity_diff": str(diff_eq),
            "orig_liquidated_equity": point["liquidated_equity"], "indep_liquidated_equity": str(liquidated),
            "liquidated_diff": str(diff_liq),
            "orig_exposure": point["exposure"], "indep_exposure": str(exposure), "exposure_diff": str(diff_exp),
            "orig_daily_net_return": lane["daily_net_returns"][index], "indep_daily_net_return": str(ret),
            "daily_return_diff": str(D(lane["daily_net_returns"][index]) - ret),
            "mark_notes": "; ".join(mark_issues),
            "verdict": "PASS" if (abs(diff_eq) <= TOL_KRW and abs(diff_liq) <= TOL_KRW and abs(diff_exp) <= TOL_RATIO
                                  and abs(D(lane["daily_net_returns"][index]) - ret) <= TOL_RATIO
                                  and not any("MISMATCH" in s or "NO_" in s for s in mark_issues)) else "FAIL",
        })
        final = {"cash": cash, "marked": marked, "equity": equity, "liquidated": liquidated, "holdings": holdings}

    # ------------------------------------------------------------------ summary metrics
    pnl_orig = [D(t["net_pnl"]) for t in trades]
    pnl_indep = [Decimal(r["indep_net_pnl"]) for r in cost_rows if r["status"] == "closed"]

    def pf_payoff_win(pnls):
        gains = [p for p in pnls if p > 0]
        losses = [-p for p in pnls if p < 0]
        pf = sum(gains) / sum(losses)
        payoff = (sum(gains) / len(gains)) / (sum(losses) / len(losses))
        return pf, payoff, Decimal(len(gains)) / Decimal(len(pnls)) * 100, sum(gains), sum(losses)

    pf_o, pay_o, win_o, g_o, l_o = pf_payoff_win(pnl_orig)
    pf_i, pay_i, win_i, g_i, l_i = pf_payoff_win(pnl_indep)
    net_ret = (final["liquidated"] / capital - 1) * 100
    mark_ret = (final["equity"] / capital - 1) * 100
    mean_exp = sum(exposures) / len(exposures)
    realized = sum(pnl_indep)
    open_unreal = final["liquidated"] - capital - realized
    open_cost_basis = sum(Decimal(r["indep_buy_cash_debit"]) for r in cost_rows if r["status"] == "open")
    terminal_sale_costs = final["marked"] - final["marked"] * (1 - slip) * (1 - (fee + tax))

    # ------------------------------------------------------------------ ETF benchmark
    bench = ev["benchmark"]
    etf = bars["069500"]
    days = [date.fromisoformat(p["date"]) for p in curve]
    missing_etf_days = [d.isoformat() for d in days if d not in etf]
    entry_raw = etf[days[0]]["open"]
    last_close = etf[days[-1]]["close"]
    unit = entry_raw * (1 + slip) * (1 + fee)
    qty = int(capital / unit)
    def etf_net(sell_tax: Decimal) -> Decimal:
        proceeds = qty * last_close * (1 - slip) * (1 - (fee + sell_tax))
        return (proceeds - qty * unit) / capital * 100
    etf_as_coded = etf_net(tax)
    etf_no_tax = etf_net(Decimal(0))
    etf_price_only = (last_close / entry_raw - 1) * 100
    # exposure-matched daily path: r_cmp(t) = e(t-1) * r_etf(t), cash 0%, no rebalancing cost (diagnostic only)
    growth = Decimal(1)
    path = []
    for i, d in enumerate(days):
        if i == 0:
            r_etf = etf[d]["close"] / etf[d]["open"] - 1
            e_prev = Decimal(0)
        else:
            r_etf = etf[d]["close"] / etf[days[i - 1]]["close"] - 1
            e_prev = exposures[i - 1]
        growth *= 1 + e_prev * r_etf
        path.append({"session": d.isoformat(), "etf_return": str(r_etf), "prior_exposure": str(e_prev), "cum": str(growth)})
    exposure_matched = (growth - 1) * 100

    def cmp(name, orig, indep, tol):
        diff = (D(orig) - indep) if orig is not None else None
        return {"metric": name, "orig": orig, "indep": str(indep),
                "diff": str(diff) if diff is not None else None,
                "verdict": ("PASS" if abs(diff) <= tol else "FAIL") if diff is not None else "N/A"}

    metrics = [
        cmp("net_return_pct (liquidated)", lane["net_return_pct"], net_ret, TOL_PCT),
        cmp("mean_exposure_pct", lane["mean_exposure_pct"], mean_exp * 100, TOL_PCT),
        cmp("exposure_adjusted_return_pct (R/mean_exposure)", lane["exposure_adjusted_return_pct"], net_ret / mean_exp, TOL_PCT),
        cmp("profit_factor (orig pnl)", lane["profit_factor"], pf_o, TOL_RATIO),
        cmp("profit_factor (indep pnl)", lane["profit_factor"], pf_i, TOL_RATIO),
        cmp("payoff_ratio (indep pnl)", lane["payoff_ratio"], pay_i, TOL_RATIO),
        cmp("win_rate_pct (indep pnl)", lane["win_rate_pct"], win_i, TOL_PCT),
        cmp("costs_paid", lane["costs_paid"], sum(Decimal(r["indep_fee_and_tax"]) for r in cost_rows if r["status"] == "closed")
            + sum(D(r["orig_buy_price"]) * r["quantity"] * fee for r in cost_rows if r["status"] == "open"), TOL_STORED4 * 25),
        cmp("benchmark net_return_pct (as coded, KR sell tax 20bp on ETF)", bench["net_return_pct"], etf_as_coded, TOL_PCT),
        cmp("excess_vs_benchmark_pct_points (as coded)", lane["excess_vs_benchmark_pct_points"], net_ret - etf_as_coded, TOL_PCT),
        {"metric": "benchmark quantity", "orig": bench["quantity"], "indep": qty, "diff": bench["quantity"] - qty,
         "verdict": "PASS" if bench["quantity"] == qty else "FAIL"},
        cmp("benchmark raw_entry_price (11-04 daily open)", bench["raw_entry_price"], entry_raw, Decimal(0)),
        cmp("benchmark last_close (12-02)", bench["last_close"], last_close, Decimal(0)),
    ]
    derived = {
        "entries": len(trades) + len(opens), "closed_trades": len(trades), "open_positions_end": len(opens),
        "terminal_virtual_liquidation_included_in_closed_15": False,
        "realized_net_pnl_sum_15_closed": str(realized),
        "open_positions_net_of_terminal_sale_costs_pnl": str(open_unreal),
        "terminal_sale_costs_on_open_positions": str(terminal_sale_costs),
        "open_positions_cash_cost_basis": str(open_cost_basis),
        "account_change_liquidated": str(final["liquidated"] - capital),
        "mark_to_market_return_pct_no_terminal_costs": str(mark_ret),
        "liquidated_return_pct": str(net_ret),
        "gross_profit": str(g_i), "gross_loss_abs": str(l_i),
        "etf_return_as_coded_pct": str(etf_as_coded),
        "etf_return_without_etf_sell_tax_pct": str(etf_no_tax),
        "etf_tax_effect_pct_points": str(etf_no_tax - etf_as_coded),
        "etf_price_only_return_pct (open->close, no costs, no distributions)": str(etf_price_only),
        "excess_vs_etf_as_coded_pp": str(net_ret - etf_as_coded),
        "excess_vs_etf_without_tax_pp": str(net_ret - etf_no_tax),
        "c5_exposure_adjusted_R_over_mean_exposure_pct": str(net_ret / mean_exp),
        "readiness_style_R_minus_meanexp_x_etf_as_coded_pp": str(net_ret - mean_exp * etf_as_coded),
        "readiness_style_R_minus_meanexp_x_etf_without_tax_pp": str(net_ret - mean_exp * etf_no_tax),
        "readiness_style_R_minus_meanexp_x_etf_price_only_pp": str(net_ret - mean_exp * etf_price_only),
        "exposure_matched_daily_etf_path_return_pct (e(t-1), cash 0%, no rebalance cost; diagnostic)": str(exposure_matched),
        "excess_vs_exposure_matched_path_pp (diagnostic, post-hoc exposure)": str(net_ret - exposure_matched),
        "etf_missing_sessions_in_daily_panel": missing_etf_days,
        "etf_distributions_in_window": "UNKNOWN (panel is unadjusted price only; no distribution cash-flow input in C5)",
    }

    # ------------------------------------------------------------------ ATR risk table
    risk_rows = []
    for r in cost_rows:
        ticker, day = r["ticker"][:6], datetime.fromisoformat(r["opened_at"]).astimezone(KST).date()
        idx = calendar.index(day)
        window = calendar[idx - 15: idx]
        tb = bars[ticker]
        atr = None
        if len(window) == 15 and all(d in tb for d in window):
            trs = [max(tb[b]["high"] - tb[b]["low"], abs(tb[b]["high"] - tb[a]["close"]), abs(tb[b]["low"] - tb[a]["close"]))
                   for a, b in zip(window, window[1:])]
            atr = sum(trs) / 14
        raw_buy = Decimal(r["raw_buy"])
        stop = raw_buy - 2 * atr if atr is not None else None
        reason = r.get("exit_reason") or ""
        m = re.search(r"\(([\d,\.]+)\)", reason)
        stated_stop = Decimal(m.group(1).replace(",", "")) if m and ("손절" in reason) else None
        q = r["quantity"]
        risk_rows.append({
            "ticker": r["ticker"], "opened_at": r["opened_at"], "quantity": q, "raw_buy": str(raw_buy),
            "indep_atr14": str(atr) if atr is not None else None, "indep_atr2_stop": str(stop) if stop is not None else None,
            "stated_stop_in_exit_reason": str(stated_stop) if stated_stop is not None else None,
            "stop_check": ("MATCH" if stated_stop is not None and stop is not None and abs(stated_stop - stop) <= Decimal("0.01")
                           else "MISMATCH" if stated_stop is not None else "N/A"),
            "stop_distance_pct": str((raw_buy - stop) / raw_buy * 100) if stop is not None else None,
            "risk_at_atr_stop_krw": str(q * (raw_buy - stop)) if stop is not None else None,
            "risk_if_7pct_absolute_cap_krw": str(q * raw_buy * Decimal("0.07")),
            "exceeds_7pct_cap": (stop is not None and (raw_buy - stop) / raw_buy > Decimal("0.07")),
            "gap_loss_beyond_stop_krw": str(q * (stated_stop - Decimal(r["raw_sell"]))) if stated_stop is not None else None,
        })

    write_csv("trade_cost_reconciliation.csv", cost_rows)
    write_csv("independent_cash_nav.csv", nav_rows)
    write_csv("c5_atr_risk.csv", risk_rows)
    write_json("c5_independent_metrics.json", {
        "inputs": {"c5_json": str(C5), "c5_sha256": sha256_file(C5), "daily_bars": str(DAILY_KR),
                   "daily_bars_sha256": sha256_file(DAILY_KR)},
        "contract": {"tol_krw_numeric": str(TOL_KRW), "tol_stored_4dp": str(TOL_STORED4), "tol_pct": str(TOL_PCT),
                     "tol_ratio": str(TOL_RATIO), "rounding": "ledger stores buy/sell price, fee_and_tax, net_pnl via round(x,4); compared at 0.5e-4 + 1e-6"},
        "metrics": metrics, "derived": derived, "exposure_matched_path": path,
        "nav_rows_pass": sum(r["verdict"] == "PASS" for r in nav_rows), "nav_rows": len(nav_rows),
        "cost_rows_pass": sum(r["verdict"] == "PASS" for r in cost_rows), "cost_rows": len(cost_rows),
        "atr_rows_exceeding_7pct": sum(bool(r["exceeds_7pct_cap"]) for r in risk_rows), "atr_rows": len(risk_rows),
    })
    print(json.dumps({"metrics": metrics, "derived": derived}, ensure_ascii=False, indent=1, default=str))
    print("nav pass", sum(r["verdict"] == "PASS" for r in nav_rows), "/", len(nav_rows),
          "cost pass", sum(r["verdict"] == "PASS" for r in cost_rows), "/", len(cost_rows))
    for r in nav_rows:
        if r["verdict"] != "PASS" or r["mark_notes"]:
            print("NAV", r["session"], r["equity_diff"], r["liquidated_diff"], r["mark_notes"])
    for r in cost_rows:
        if r["verdict"] != "PASS":
            print("COST", {k: r.get(k) for k in ("ticker", "opened_at", "raw_buy_vs_daily_bar", "buy_price_diff", "net_pnl_diff")})
    for r in risk_rows:
        print("RISK", r["ticker"], r["stop_distance_pct"], r["stop_check"], r["stated_stop_in_exit_reason"], r["indep_atr2_stop"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
