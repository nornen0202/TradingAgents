"""Same-daily-bar stop/target ambiguity and exit-rule diagnostics for the C5 selected lane (independent, no repo import).

Stop = independent ATR(14)x2 stop (verified equal to the three stated stops); target known only when stated in an exit
reason. For each held session (entry session excluded/included flagged), flag bars whose low <= stop AND high >= target.
Also classifies the 10-session time exits against the operating rule (>=30 calendar days AND losing).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
import re
import sys
from zoneinfo import ZoneInfo

from _common import C5, DAILY_KR, D, load_json, write_csv

KST = ZoneInfo("Asia/Seoul")


def main() -> int:
    c5 = load_json(C5)
    ev = c5["evaluation"]
    lane = next(l for l in ev["lanes"] if l["key"] == ev["selected"])
    bars = defaultdict(dict)
    for r in load_json(DAILY_KR)["rows"]:
        bars[r["ticker"]][date.fromisoformat(r["date"])] = {k: D(r[k]) for k in ("open", "high", "low", "close")}
    cal = sorted(bars["069500"])
    last_day = date.fromisoformat(lane["equity_curve"][-1]["date"])
    out = []
    for kind, items in (("closed", lane["trades"]), ("open", lane["open_positions"])):
        for t in items:
            tk = t["ticker"][:6]
            opened = datetime.fromisoformat(t["opened_at"]).astimezone(KST).date()
            closed = datetime.fromisoformat(t["closed_at"]).astimezone(KST).date() if kind == "closed" else last_day
            idx = cal.index(opened)
            win = cal[idx - 15: idx]
            tb = bars[tk]
            atr = sum(max(tb[b]["high"] - tb[b]["low"], abs(tb[b]["high"] - tb[a]["close"]), abs(tb[b]["low"] - tb[a]["close"]))
                      for a, b in zip(win, win[1:])) / 14
            raw = D(t["entry_execution"]["raw_fill_price"])
            stop = raw - 2 * atr
            reason = t.get("exit_reason", "")
            m = re.search(r"\(([\d,\.]+)\)", reason)
            target = Decimal(m.group(1).replace(",", "")) if m and "목표" in reason else None
            amb = []
            for d in cal:
                if opened <= d <= closed and d in tb:
                    b = tb[d]
                    if b["low"] <= stop and target is not None and b["high"] >= target:
                        amb.append(d.isoformat())
            held_cal_days = (closed - opened).days
            pnl = D(t["net_pnl"]) if kind == "closed" else None
            time_exit = "시간청산" in reason
            out.append({
                "dataset": "historical_research_C5_eval", "status": kind, "ticker": t["ticker"], "opened": opened.isoformat(),
                "closed_or_end": closed.isoformat(), "exit_reason": reason, "net_pnl": str(pnl) if pnl is not None else None,
                "indep_atr2_stop": str(stop), "stated_target": str(target) if target is not None else None,
                "same_bar_stop_and_target_days": "|".join(amb) or None,
                "target_known": target is not None,
                "calendar_days_held": held_cal_days,
                "time_exit_10_sessions": time_exit,
                "operating_rule_would_time_exit (>=30 cal days and losing)": (held_cal_days >= 30 and pnl is not None and pnl < 0) if time_exit else None,
                "time_exit_on_profitable_position": (time_exit and pnl is not None and pnl > 0),
            })
    write_csv("c5_exit_rule_diagnostics.csv", out)
    for r in out:
        print(r["ticker"], r["status"], r["exit_reason"][:20], r["net_pnl"], r["same_bar_stop_and_target_days"],
              r["calendar_days_held"], r["time_exit_on_profitable_position"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
