"""Export PRISM-compatible live trading dashboard JSON and interactive HTML."""
from __future__ import annotations

from datetime import datetime
import html
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from tradingagents.atomic_io import atomic_write_bytes, atomic_write_json
from .prism_autotrader import (
    AutotraderPolicy,
    compute_performance_metrics,
    evaluate_live_promotion_gate,
    initialize_autotrader_db,
)


def _overlay_vts_state(payload: dict[str, Any], state_dir: Path | None, market: str) -> dict[str, Any]:
    if state_dir is None or payload.get("mode") != "kis_vts":
        return payload
    from contextlib import closing
    import json
    import sqlite3

    market_lower = market.lower()
    cand_path = Path(state_dir) / "autotrader" / f"{market_lower}-vts-candidates.json"
    if not cand_path.is_file():
        cand_path = Path(state_dir) / f"{market_lower}-vts-candidates.json"
    if cand_path.is_file():
        try:
            receipt = json.loads(cand_path.read_text(encoding="utf-8-sig"))
            entries = receipt.get("entries") or {}
            queued = []
            for ticker, row in sorted(entries.items(), key=lambda kv: -float((kv[1] or {}).get("score") or 0.0)):
                ref = float(row.get("reference_price") or 0.0)
                queued.append({
                    "ticker": ticker,
                    "display_name": ticker,
                    "buy_score": float(row.get("score") or 0.0),
                    "reference_price": ref,
                    "max_entry_price": round(ref * 1.03, 4) if ref > 0 else 0.0,
                    "stop_loss": float(row.get("stop_loss") or 0.0),
                    "target_price": float(row.get("target_price") or 0.0),
                })
            payload["pending_entries"] = queued
        except (OSError, ValueError, TypeError):
            pass

    journal_path = Path(state_dir) / "kis-strategy" / f"{market_lower}-strategy.sqlite"
    if journal_path.is_file():
        try:
            from datetime import timezone
            from .demo_runtime import summary as vts_summary
            with closing(sqlite3.connect(journal_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
                db.row_factory = sqlite3.Row
                state = vts_summary(db, datetime.now(timezone.utc), market.upper(), order_limit=50)
            owned = {t: q for t, q in (state.get("owned") or {}).items() if q > 0}
            if owned and not payload["holdings"]:
                payload["holdings"] = [
                    {
                        "ticker": t,
                        "display_name": t,
                        "quantity": int(q),
                        "buy_price": 0.0,
                        "current_price": 0.0,
                        "target_price": 0.0,
                        "stop_loss": 0.0,
                        "runner_active": 0,
                    }
                    for t, q in sorted(owned.items())
                ]
                payload["account_summary"]["open_slots"] = len(owned)
        except Exception:
            pass
    return payload


BLOCKER_LABELS_KO = {
    "KILL_SWITCH_ACTIVE": "정지 스위치(HALT 파일 또는 kill_switch)가 켜져 있어 새 주문을 내지 않습니다",
    "AUTOTRADER_DISABLED": "자동매매가 비활성화되어 있습니다",
    "LIVE_PROMOTION_GATE_BLOCKED": "실전 승격 조건을 아직 충족하지 않았습니다",
    "VTS_CANDIDATE_SOURCE_UNVERIFIED": "후보를 만들 최신 분석 결과를 확인하지 못했습니다",
    "DAILY_LOSS_CIRCUIT_BREAKER": "일일 손실 한도에 도달해 신규 매수를 멈췄습니다",
    "UNRESOLVED_UNKNOWN_ORDER": "결과를 모르는 주문이 있어 신규 매수를 멈췄습니다",
}


def _runtime_status(db_path: Path, market: str) -> dict[str, Any]:
    """Latest tick receipt for one market so the page shows why nothing is trading."""
    import json

    path = Path(db_path).parent / "autotrader-status.json"
    try:
        receipt = json.loads(path.read_text(encoding="utf-8-sig"))
        row = (receipt.get("markets") or {}).get(market.upper()) or {}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"checked_at": None, "session_open": None, "blockers": [], "halted": False,
                "entries_queued": [], "known": False}
    blockers = [str(b) for b in (row.get("blockers") or [])]
    return {
        "checked_at": row.get("checked_at"),
        "session_open": row.get("session_open"),
        "blockers": blockers,
        "blocker_labels": [BLOCKER_LABELS_KO.get(b.split(":", 1)[0], b) for b in blockers],
        "halted": any(b in {"KILL_SWITCH_ACTIVE", "AUTOTRADER_DISABLED"} for b in blockers),
        "entries_queued": list(row.get("entries_queued") or []),
        "known": True,
    }


def build_market_dashboard_payload(
    db_path: Path,
    market: str,
    policy: AutotraderPolicy,
    *,
    state_dir: Path | None = None,
) -> dict[str, Any]:
    initialize_autotrader_db(db_path, policy)
    metrics = compute_performance_metrics(db_path, market, policy.mode)
    promotion = evaluate_live_promotion_gate(db_path, market, min_vts_trades=policy.min_vts_trades_for_live)
    payload = {
        "schema": "tradingagents.autotrader-dashboard/v1",
        "updated_at": datetime.now(ZoneInfo("Asia/Seoul")).isoformat(),
        "market": market.upper(),
        "mode": policy.mode,
        "account_summary": {
            "currency": metrics["currency"],
            "initial_capital": metrics["initial_capital"],
            "total_assets": metrics["nav"],
            "cash": metrics["cash"],
            "cash_ratio_pct": metrics["cash_ratio_pct"],
            "positions_value": metrics["positions_value"],
            "season_return_pct": metrics["season_return_pct"],
            "slot_realized_return_pct": metrics["slot_realized_return_pct"],
            "max_drawdown_pct": metrics["max_drawdown_pct"],
            "open_slots": metrics["open_slots"],
            "max_slots": policy.max_slots,
        },
        "performance": {
            "closed_trades": metrics["closed_trades"],
            "win_count": metrics["win_count"],
            "loss_count": metrics["loss_count"],
            "win_rate_pct": metrics["win_rate_pct"],
            "avg_win_pct": metrics["avg_win_pct"],
            "avg_loss_pct": metrics["avg_loss_pct"],
            "payoff_ratio": metrics["payoff_ratio"],
        },
        "promotion_gate": promotion,
        "holdings": metrics["positions"],
        "pending_entries": metrics["pending_entries"],
        "trading_history": metrics["recent_trades"],
        "equity_curve": metrics["equity_curve"],
        "runtime_status": _runtime_status(db_path, market),
    }
    return _overlay_vts_state(payload, state_dir, market)


def render_autotrader_dashboard_html(kr: dict[str, Any], us: dict[str, Any]) -> str:
    def _fmt_money(val: float, market: str) -> str:
        return f"{val:,.0f}원" if market == "KR" else f"${val:,.2f}"

    def _fmt_price(val: Any, market: str) -> str:
        # A queued entry without a verified price yet must not read as "0원".
        try:
            number = float(val)
        except (TypeError, ValueError):
            number = 0.0
        return _fmt_money(number, market) if number > 0 else "<span class='muted'>개장 후 확인</span>"

    def _status_banner(data: dict[str, Any]) -> str:
        status = data.get("runtime_status") or {}
        checked = html.escape(str(status.get("checked_at") or "기록 없음")[:19].replace("T", " "))
        if status.get("halted"):
            reasons = "".join(f"<li>{html.escape(str(x))}</li>" for x in status.get("blocker_labels") or [])
            return (f"<div class='banner halt'><strong>⛔ 매매 정지 상태</strong> · 마지막 점검 {checked} UTC"
                    f"<ul>{reasons}</ul></div>")
        if status.get("blockers"):
            reasons = "".join(f"<li>{html.escape(str(x))}</li>" for x in status.get("blocker_labels") or [])
            return (f"<div class='banner warn'><strong>⚠️ 일부 제한</strong> · 마지막 점검 {checked} UTC"
                    f"<ul>{reasons}</ul></div>")
        if not status.get("known"):
            return "<div class='banner warn'><strong>⚠️ 실행 기록을 찾지 못했습니다</strong></div>"
        session = "정규장 진행 중" if status.get("session_open") else "장 마감 · 다음 정규장 대기"
        return f"<div class='banner ok'><strong>✅ 정상 가동</strong> · {session} · 마지막 점검 {checked} UTC</div>"

    def _equity_svg(data: dict[str, Any]) -> str:
        points = [(str(p.get("session_date")), float(p.get("return_pct") or 0.0)) for p in data.get("equity_curve") or []]
        if len(points) < 2:
            return "<p class='muted'>수익률 곡선은 거래일이 2일 이상 쌓이면 표시됩니다.</p>"
        values = [v for _, v in points]
        low, high = min(values + [0.0]), max(values + [0.0])
        span = (high - low) or 1.0
        width, height = 600, 120
        step = width / (len(points) - 1)
        coords = " ".join(f"{i * step:.1f},{height - (v - low) / span * height:.1f}" for i, v in enumerate(values))
        zero_y = height - (0.0 - low) / span * height
        last = values[-1]
        cls = "pos" if last >= 0 else "neg"
        return (f"<svg viewBox='0 0 {width} {height}' class='curve' role='img' aria-label='시즌 수익률 곡선'>"
                f"<line x1='0' y1='{zero_y:.1f}' x2='{width}' y2='{zero_y:.1f}' class='zero'/>"
                f"<polyline points='{coords}' class='line {cls}'/></svg>"
                f"<div class='muted'>{html.escape(points[0][0])} ~ {html.escape(points[-1][0])} · 현재 {last:+.2f}%</div>")

    def _market_card(data: dict[str, Any], title: str) -> str:
        m = data["market"]
        acct = data["account_summary"]
        perf = data["performance"]
        promo = data["promotion_gate"]
        ret_cls = "pos" if acct["season_return_pct"] >= 0 else "neg"
        rows = []
        for h in data["holdings"]:
            ret = (float(h["current_price"]) - float(h["buy_price"])) / max(float(h["buy_price"]), 1e-9) * 100.0
            cls = "pos" if ret >= 0 else "neg"
            rows.append(
                f"<tr><td><strong>{html.escape(str(h.get('display_name') or h['ticker']))}</strong> "
                f"<span class='muted'>({html.escape(str(h['ticker']))})</span></td>"
                f"<td>{int(h['quantity'])}</td>"
                f"<td>{_fmt_money(float(h['buy_price']), m)}</td>"
                f"<td>{_fmt_money(float(h['current_price']), m)}</td>"
                f"<td class='{cls}'>{ret:+.2f}%</td>"
                f"<td>{_fmt_money(float(h['target_price']), m)}</td>"
                f"<td>{_fmt_money(float(h['stop_loss']), m)}</td>"
                f"<td>{'🚀 주도주' if int(h.get('runner_active') or 0) else '일반'}</td></tr>"
            )
        holdings_html = "".join(rows) or "<tr><td colspan='8' class='muted'>현재 보유 슬롯 없음 (대기 큐 감시 중)</td></tr>"

        queued_rows = []
        for q in data["pending_entries"][:10]:
            queued_rows.append(
                f"<tr><td>{html.escape(str(q.get('display_name') or q['ticker']))} ({html.escape(str(q['ticker']))})</td>"
                f"<td>{float(q['buy_score']):.1f}</td>"
                f"<td>{_fmt_price(q.get('reference_price'), m)}</td>"
                f"<td>{_fmt_price(q.get('max_entry_price'), m)}</td>"
                f"<td>{_fmt_price(q.get('stop_loss'), m)}</td>"
                f"<td>{_fmt_price(q.get('target_price'), m)}</td></tr>"
            )
        queued_html = "".join(queued_rows) or "<tr><td colspan='6' class='muted'>예약 대기 주문 없음</td></tr>"

        hist_rows = []
        for t in data["trading_history"][:15]:
            cls = "pos" if float(t["return_pct"]) >= 0 else "neg"
            hist_rows.append(
                f"<tr><td>{html.escape(str(t.get('display_name') or t['ticker']))} ({html.escape(str(t['ticker']))})</td>"
                f"<td>{_fmt_money(float(t['buy_price']), m)}</td>"
                f"<td>{_fmt_money(float(t['sell_price']), m)}</td>"
                f"<td class='{cls}'>{float(t['return_pct']):+.2f}%</td>"
                f"<td>{int(t['holding_days'])}일</td>"
                f"<td>{html.escape(str(t['exit_reason']))}</td></tr>"
            )
        hist_html = "".join(hist_rows) or "<tr><td colspan='6' class='muted'>청산 완료 거래 대기 중</td></tr>"

        promo_text = "✅ 실전 승격 가능" if promo["eligible"] else f"🧪 검증 중 ({promo['closed_burn_in_trades']}/{promo['required_trades']}건)"
        return f"""
        <section class="market-panel">
          <h2>{html.escape(title)} <span class="badge">{html.escape(data['mode'].upper())}</span> <span class="badge">{html.escape(promo_text)}</span></h2>
          {_status_banner(data)}
          <div class="kpi-grid">
            <div class="kpi"><div class="label">총 평가자산</div><div class="val">{_fmt_money(acct['total_assets'], m)}</div></div>
            <div class="kpi"><div class="label">시즌 수익률</div><div class="val {ret_cls}">{acct['season_return_pct']:+.2f}%</div></div>
            <div class="kpi"><div class="label">10슬롯 실현수익률</div><div class="val">{acct['slot_realized_return_pct']:+.2f}%</div></div>
            <div class="kpi"><div class="label">최대 낙폭 (MDD)</div><div class="val neg">{acct['max_drawdown_pct']:.2f}%</div></div>
            <div class="kpi"><div class="label">승률 ({perf['closed_trades']}건)</div><div class="val">{perf['win_rate_pct']:.1f}%</div></div>
            <div class="kpi"><div class="label">평균수익 / 평균손실 / 손익비</div><div class="val">{perf['avg_win_pct']:+.1f}% / {perf['avg_loss_pct']:+.1f}% / {perf['payoff_ratio']:.2f}</div></div>
            <div class="kpi"><div class="label">슬롯 가동 / 현금비중</div><div class="val">{acct['open_slots']}/{acct['max_slots']} · {acct['cash_ratio_pct']:.1f}%</div></div>
          </div>
          <h3>시즌 수익률 곡선</h3>
          {_equity_svg(data)}
          <h3>보유 포지션 (10슬롯 관리)</h3>
          <div class='table-wrap'><table><thead><tr><th>종목</th><th>수량</th><th>매수가</th><th>현재가</th><th>수익률</th><th>목표가</th><th>손절가</th><th>상태</th></tr></thead>
          <tbody>{holdings_html}</tbody></table></div>
          <h3>차기 정규장 대기 큐 (장외 분석 시그널 자동 이관)</h3>
          <div class='table-wrap'><table><thead><tr><th>종목</th><th>점수</th><th>기준가</th><th>상한 지정가(+3%)</th><th>손절가</th><th>목표가</th></tr></thead>
          <tbody>{queued_html}</tbody></table></div>
          <h3>최근 청산 거래 내역</h3>
          <div class='table-wrap'><table><thead><tr><th>종목</th><th>매수가</th><th>매도가</th><th>수익률</th><th>보유일</th><th>매도 사유</th></tr></thead>
          <tbody>{hist_html}</tbody></table></div>
        </section>
        """

    updated = html.escape(kr["updated_at"][:19].replace("T", " "))
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TradingAgents 자동매매 실시간 대시보드</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Pretendard', 'Segoe UI', sans-serif; background:#0b1020; color:#e6edf3; margin:0; padding:24px; }}
  header {{ max-width:1280px; margin:0 auto 24px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; }}
  h1 {{ margin:0; font-size:1.6rem; }}
  .market-panel {{ max-width:1280px; margin:0 auto 28px; background:#131a2e; border:1px solid #26314f; border-radius:14px; padding:20px; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:12px; margin:14px 0 20px; }}
  .kpi {{ background:#0f1526; border:1px solid #222d49; border-radius:10px; padding:12px; }}
  .kpi .label {{ font-size:0.78rem; color:#8b9bb4; margin-bottom:6px; }}
  .kpi .val {{ font-size:1.15rem; font-weight:700; }}
  .pos {{ color:#3fb950; }} .neg {{ color:#f85149; }} .muted {{ color:#8b9bb4; }}
  .badge {{ font-size:0.78rem; background:#1f2a48; border:1px solid #384c7c; padding:3px 9px; border-radius:999px; margin-left:6px; vertical-align:middle; }}
  table {{ width:100%; border-collapse:collapse; margin-bottom:18px; font-size:0.88rem; }}
  th, td {{ text-align:left; padding:9px 10px; border-bottom:1px solid #1e2842; }}
  th {{ color:#9fb0cc; font-weight:600; background:#0f1526; }}
  .banner {{ border-radius:10px; padding:10px 14px; margin:12px 0; border:1px solid; }}
  .banner ul {{ margin:6px 0 0 18px; padding:0; }}
  .banner.ok {{ background:#0f2a1a; border-color:#2e7d4a; }}
  .banner.warn {{ background:#2a230f; border-color:#8a6d1f; }}
  .banner.halt {{ background:#2a1010; border-color:#a33; }}
  .curve {{ width:100%; max-width:600px; height:120px; display:block; }}
  .curve .zero {{ stroke:#384c7c; stroke-dasharray:4 4; }}
  .curve .line {{ fill:none; stroke-width:2; }}
  .curve .line.pos {{ stroke:#3fb950; }} .curve .line.neg {{ stroke:#f85149; }}
  .table-wrap {{ overflow-x:auto; }}
  @media (max-width: 640px) {{ body {{ padding:12px; }} .market-panel {{ padding:12px; }} th, td {{ padding:6px; font-size:0.8rem; }} }}
</style>
</head>
<body>
<header>
  <div>
    <h1>📊 TradingAgents 모의·자동매매 실시간 대시보드</h1>
    <div class="muted">PRISM 10슬롯 추세추종 · 무LLM 장중 하드스탑/주도주 트레일링 · VTS→실전 승격 게이트</div>
  </div>
  <div class="muted">최종 갱신: {updated} KST</div>
</header>
{_market_card(kr, "🇰🇷 한국 주식 자동매매 (KRX)")}
{_market_card(us, "🇺🇸 미국 주식 자동매매 (NYSE/NASDAQ)")}
</body>
</html>
"""


def publish_autotrader_dashboard(
    archive_dir: Path,
    *,
    site_dir: Path | None = None,
    policy: AutotraderPolicy | None = None,
    state_dir: Path | None = None,
) -> dict[str, Path]:
    archive_dir = Path(archive_dir)
    policy = policy or AutotraderPolicy()
    db_path = archive_dir / "paper" / "autotrader.sqlite"
    kr = build_market_dashboard_payload(db_path, "KR", policy, state_dir=state_dir)
    us = build_market_dashboard_payload(db_path, "US", policy, state_dir=state_dir)
    html_doc = render_autotrader_dashboard_html(kr, us)

    out_dir = archive_dir / "paper" / "dashboard"
    out_dir.mkdir(parents=True, exist_ok=True)
    kr_json = out_dir / "dashboard_data.json"
    us_json = out_dir / "us_dashboard_data.json"
    index_html = out_dir / "index.html"
    atomic_write_json(kr_json, kr)
    atomic_write_json(us_json, us)
    atomic_write_bytes(index_html, html_doc.encode("utf-8"))

    paths = {"kr_json": kr_json, "us_json": us_json, "html": index_html}
    if site_dir is not None:
        from .public_autotrader_dashboard import build_public_autotrader_dashboard

        paths["site_html"] = build_public_autotrader_dashboard(archive_dir, site_dir, mode=policy.mode)
    return paths
