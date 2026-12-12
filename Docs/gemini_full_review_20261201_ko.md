# TradingAgents 전체 심층 검수 보고서 (2026-12-01, 기준 커밋 `ab75ae697`)

- **검토 기준**: `fork/main` (`ab75ae697`, PR #580~#590 반영본, 로컬 `HEAD` `1d9b2ad9b` 대비 22커밋 선행)
- **검토 방식**: 읽기 전용 정적 코드·아키텍처·Git 이력 전수 대조 (코드·테스트·API·예약 작업 무실행, 외장 디스크·비밀 파일 미접근)

---

## 1. 총평

1. **실계좌 투자 가능 여부: 절대 불가(NO-GO).** 현재 실계좌 주문 경로(`kis_live`)는 코드 상수 수준에서 차단되어 있어(`prism_autotrader.py:899`, `kis_paper.py:1`, `demo_runtime.py:869`) 우발적 실계좌 발주 위험은 막혀 있으나, 모의·자동매매 엔진과 승격 관문 자체에 치명적 결함이 남아 있어 실전 자금을 투입하면 손실이 구조화된다.
2. **최대 위험 ① (실행·리스크 제어 결함)**: `strategy-kis`는 일일 주문 시도 3회 제한과 호가 스프레드 1% 제한을 **손절·위험 축소 매도(`SELL`)에도 동일하게 적용**해 급락장에서 손절 주문을 스스로 차단하며(`demo_runtime.py:166, 664-670`), `PrismAutoTrader`는 시세 누락 시 어제 가격으로 가상 청산하거나(`prism_autotrader.py:1078-1105`) 1~3분 주기 `overlay_only` 갱신을 신규 분석으로 오인해 동일 종목을 반복 재매수한다(`prism_autotrader.py:833-867`).
3. **최대 위험 ② (백테스트·실계좌 승격 관문 왜곡)**: 두 한국 재현 백테스트(`-8.3%` 대 `-12.30%`) 모두 당일 시가 진입 직후 당일 저가(`bar.low`)로 손절을 먼저 치고 고가(`bar.high`) 익절은 무시하는 시계열 역전, 비수정주가(`ADJ_PRC="1"`) 사용, `overlay_only` 중복 재진입 결함이 있어 **어느 쪽 수치도 신뢰할 수 없으며**, 승격 관문(`satellite_promotion.py:26-35`)은 절대수익 하한이 없어 하락장에서 현금 70%를 쥐고 `-8%` 손실을 내도 지수 대비 초과수익으로 오판해 실계좌 승격을 통과시킬 수 있다.
4. **최대 위험 ③ (운영·I/O 과부하와 복잡도 폭발)**: 미국 장중 시세는 나스닥 거래정지 RSS 캐시 시각 강제 하향(`microstructure.py:532`), 자정 날짜 역전(`us_kis_evidence.py:45`), 종목당 8~12회 무캐시 호출과 무거운 `overlay_only` 파이프라인 결합 때문에 120초 신선도를 구조적으로 지킬 수 없고, 게시(`publish`)는 외장 USB `G:`의 `run.json` 3,100여 건을 한 번 빌드에 5회 반복 스캔하며 `#590` 수정 이후에도 39분 빌드 중 보고서 교체 시 검증 실패 경쟁 조건(`local_automation.py:816-836`)이 남아 있다.
5. **핵심 처방**: 5개로 갈라진 모의·자동매매 계층을 **단일 시세 데몬 + 단일 KIS 대사형 실행 엔진**으로 합치고, 아래 P0 6건과 P1 6건을 해결한 뒤 최소 63거래일의 전진(walk-forward) 모의 검증을 다시 쌓기 전까지 실계좌 전환을 동결해야 한다.

---

## 2. 우선순위 표

| ID | 우선순위 | 영역 | 문제 한 줄 | 영향 | 작업 크기 | 확신도 |
|---|---|---|---|---|---|---|
| **P0-01** | P0 | 실행·리스크 (`strategy-kis`) | 신규 매수용 일일 시도 한도(3회)·1% 스프레드 제한·단일 보유종목 시세 검증 실패가 손절·위험 축소 `SELL`까지 차단함 | 급락·변동성 확대 시 보유 포지션 손절 불능 (`AGENTS.md` 정면 위반) | M | 확인 |
| **P0-02** | P0 | 실행·원장 (`PrismAutoTrader`) | 청산 루프에서 장중 시세 조회 실패(`live is None`) 시 `continue` 없이 묵은 가격(`current_price`)으로 리스크·시간 청산을 체결 처리함 | 거래정지·분봉 지연 종목의 가상 손익(PnL) 및 승격 지표 오염 | S | 확인 |
| **P0-03** | P0 | 실행·신호 (`PrismAutoTrader`) | `_latest_market_run`이 1~3분 주기 `overlay_only` 실행을 신규 분석으로 인식해 `intent_id`·만료시각·TTL을 매분 리셋하고 익절 직후 재매수함 | 동일 논지 반복 뇌동매매, 18시간 신선도 제한(최대 96시간까지) 우회 | M | 확인 |
| **P0-04** | P0 | 실행·시세 (`PrismAutoTrader` US) | 미국 shadow 시세(`_load_us_last_price`)가 시각·세션·호가·거래정지 검증 없는 단순 현재가(`overseas_price.last`)로 즉시 체결 처리함 | 미국 거래정지·장전·저유동성 종목이 전일 종가 등 허위 가격에 체결됨 | M | 확인 |
| **P0-05** | P0 | 승격 관문 (`satellite_promotion`) | 실계좌 전환 기준에 절대수익(`>0`)·현금비중 보정 벤치마크·손익비(`PF>1`) 조건이 없고 기본 표본이 최근 50건(`recent_trades`)으로 잘림 | 하락장에서 현금 비중 덕에 덜 잃은 손실 전략(`-8%`, 승률 17%)이 실계좌로 승격될 위험 | S | 확인 |
| **P0-06** | P0 | 백테스트 (`autotrader_replay` 외) | 당일 `Open` 진입 후 당일 `Low` 손절 선반영·`High` 익절 누락, 비수정주가 사용, `overlay_only` 재진입, `rules_only` 실험 오염 등 6중 결함 | 한국 재현 `-8.3%`와 `-12.30%` 모두 왜곡되어 전략 기대값 판정 불가 | L | 확인 |
| **P1-01** | P1 | 진입 로직 (`PrismAutoTrader`) | 조건부 진입(`WAIT`+`*_IF_TRIGGERED`)을 실시간 시세가 아닌 보고서 기준가(`ref_price`)로 사전 기각해 눌림목·돌파 대기열 적재가 불발됨 | 핵심 조건부 매수 전략이 사문화되고 복합 계획에서 돌파 하한 검증이 누락됨 | M | 확인 |
| **P1-02** | P1 | 장애 복구·한도 (`PrismAutoTrader`) | `SUBMITTING` 선커밋 후 외부 HTTP·텔레그램 전송을 한 트랜잭션에 묶고, 일일 손실 한도를 문자열 날짜 접두사(`substr`)로 비교함 | 비정상 종료 시 당일 손절 영구 중단(`SUBMITTING` 고아)·허위 체결 알림·미국장 손실 한도 무력화 | M | 확인 |
| **P1-03** | P1 | 브로커 연동 (`PrismAutoTrader`) | `kis_vts` 실행 분기가 주문 접수(`accepted=True`)를 즉시 100% 체결로 기록하며 브로커 체결 대사(reconciliation)·미체결 관리가 없음 | 현재 `shadow` 외 반환 가드로 막혀 있으나 `kis_vts` 활성화 즉시 원장 불일치 발생 | L | 확인 |
| **P1-04** | P1 | 시세 갱신 지연 (`intraday`·`runner`) | 미국 시세가 Halt RSS 캐시 시각 하향 고정·KST 자정 날짜 역전·종목당 8~12회 무캐시 호출·무거운 `overlay_only` 결합으로 3~36분 지연됨 | 미국 장중 점검 355회 중 238회 120초 만료로 `strategy-kis` 정상 주문 불가 | L | 확인 |
| **P1-05** | P1 | 게시·I/O (`local_automation`·`site`) | 단일 빌드당 `run.json` 3,100건 5회 재읽기·계좌 스냅샷 전수 스캔·비원자적 `rmtree(site_dir)` 및 `#590`의 39분 빌드 중 TOCTOU 검증 실패 | USB `G:` 디스크 100% 포화, 39분 빌드 병목, 빌드 중 보고서 갱신 시 여전히 검증 실패 | L | 확인 |
| **P1-06** | P1 | 운영·관제 (`automation_health`·`tools`) | 예약 작업 외부 비활성화·`publish`/`refresh-kis` 정지·`SUBMITTING` 고아·디스크 여유 공간 부족이 경보 사각지대이며 다중 주체가 상태를 덮어씀 | 작업이 꺼져도 `healthy=True`로 오판하고 GitHub Pages 설정·예약 작업이 주체 간 충돌함 | M | 확인 |
| **P2-01** | P2 | 시점 무결성 (`dataflows/`) | `ecos.py` 미구현 스텁의 정상 응답 위장, `fred.py` 로컬 `curr_date` 필터 누락, `yfinance_news.py` 거시 뉴스 KST 시간대 미적용 | 한국 거시 뉴스 폴백 차단 및 과거 백테스트·회고 시 최대 9시간~공시 지연분 미래 정보 혼입 가능 | S | 확인 |
| **P2-02** | P2 | 보안 (`codex_app_server`·외부 입력) | `codex app-server`에 전체 `os.environ`(KIS·텔레그램 비밀키 포함)을 복사 전달하고 외부 비신뢰 텍스트 주입 방어를 프롬프트 지시문에만 의존함 | 악성 뉴스·자막·텔레그램 문구 주입 시 읽기 전용 샌드박스 내 로컬 파일·환경변수 노출 위험 및 세션 폴더 누적 | M | 확인 |
| **P2-03** | P2 | 공개 노출 (`account_site`·`mobile_site`) | 공개 Pages(`robots.txt: Allow: /`)에 보유수량·평단가·현금뿐 아니라 체결 전 목표 지정가·예정 주문수량(`mobile/strategy.json`)을 평문 게시함 | 검색엔진·크롤러에 실시간 자산 규모와 미체결 주문 계획 노출 | S | 확인 |
| **P2-04** | P2 | 구조·유지보수 (`execution/`·`scheduled/`) | 5개 모의·자동매매 계층 중복과 초거대 파일(`runner.py` 7,096줄, `site.py` 5,681줄 등)로 PRISM-INSIGHT 대비 수정·디버깅 비용이 기하급수적임 | 한 곳을 고치면 다른 레인이 깨지는 회귀 반복, 테스트(모킹 위주)와 실제 런타임 괴리 | L | 확인 |
| **P2-05** | P2 | LLM 부가가치 (`agents/`·`graph/`) | 종목당 12회 이상 고비용 추론(`gpt-6.2-sol`, `xhigh`)을 직렬 호출하나 동일 유니버스·동일 청산 조건의 순수 규칙 대비 우위 검증이 없음 | 일일 수 시간의 분석 지연·토큰 비용 대비 낮은 실전 체결률과 14~17% 승률 | M | 확인 |
| **P2-06** | P2 | 투자자 가치·UX (`mobile_site`·보고서) | 한 카드에 4겹의 판단 축과 내부 영수증 용어가 뒤섞이고 장중에는 대부분 `적용 보류`로 표시되어 초보자가 행동 지침을 얻기 어려움 | "무엇을·언제·얼마에·몇 주·손절/목표가·왜"라는 핵심 질문 전달력 저하 | M | 확인 |
| **P3-01** | P3 | 레거시 원장 (`paper.py`·`paper_runtime.py`) | 내부 모의원장 초기 현금을 실계좌 예수금에서 복사하면서 하한선(`cash_floor=2,500,000원`)과 주문 상한(`NAV 1%`)을 고정해 소액 계좌 매수 영구 불가 | 레거시 `paper` 레인이 무체결 상태로 공회전하며 운영 혼선 초래 | S | 확인 |

---

## 3. 상세 항목

### P0-01. `strategy-kis`가 신규 매수용 게이트로 손절·위험 축소 매도(`SELL`)까지 차단함 (`확인`)
- **근거**:
  - `tradingagents/execution/demo_runtime.py:664-671`
    ```python
    attempts_today = conn.execute(
        "SELECT COUNT(*) FROM strategy_attempts WHERE market = ? AND attempted_at LIKE ?",
        (config.market, f"{session_day(config.market, current).isoformat()}%"),
    ).fetchall()[0][0]
    if attempts_today >= 3:
        issues.append("DAILY_ORDER_LIMIT")
    ...
    if not pending and not issues:
        for candidate in plan["candidates"]:
    ```
  - `tradingagents/execution/demo_runtime.py:164-166, 593-605, 694`
    ```python
    if ask <= 0 or bid <= 0 or ask < bid or (ask - bid) / mid > max_spread_ratio:
        raise ValueError("WIDENED_OR_INVALID_SPREAD")
    ```
  - `tradingagents/execution/kis_paper.py:279-280`
    ```python
    if len(state["daily_orders"]) >= limits.max_daily_orders:
        return OrderResult("skipped", action.ticker, action.side, 0, reason="daily_order_limit")
    ```
- **실패 시나리오**:
  1. 오전에 신규 매수(`BUY`) 후보 3건이 시세 지연·스프레드 등으로 `BLOCKED` 또는 `NOT_SENT` 기록만 남겨도 `strategy_attempts` 행 수가 3건이 되어 `DAILY_ORDER_LIMIT`가 켜지고, 오후에 보유 종목이 손절선(`STOP_LOSS_NOW`/`EXIT_NOW`)을 이탈해도 루프 진입 전(`L670`)에 차단되어 손절 매도가 나가지 않는다. (더욱이 `L679-682`의 `DAILY_NEW_ENTRY_LIMIT`도 미체결 취소·차단된 `BUY` 1건만으로 당일 모든 신규 진입을 막는다.)
  2. 급락장에서 변동성 확대로 매수-매도 호가 스프레드가 `1.0%`(`max_spread_ratio=0.01`)를 넘기면 `require_dated_top_of_book`(`L694`)가 `WIDENED_OR_INVALID_SPREAD` 예외를 던져 손절 매도를 거부한다.
  3. 보유 종목 중 아무 1종목(`held = next(...)`, `L593`)의 호가가 비정상일 경우 `STRATEGY_ACCOUNT_POSITION_UNVERIFIED`(`L604`)가 발생해 **정상 호가를 가진 다른 모든 보유 종목의 손절 매도까지** 한꺼번에 정지된다. 이는 `AGENTS.md`의 *"위험 축소 매도를 신규 매수와 구분합니다"* 규칙을 정면으로 위반한다.
- **수정 방법**:
  1. `demo_runtime.py`에서 후보 루프를 `SELL`(위험 축소: `STOP_LOSS_NOW`, `EXIT_NOW`, `REDUCE_NOW`, `TAKE_PROFIT_NOW`)과 `BUY`(신규/추가 진입)로 분리하고, `DAILY_ORDER_LIMIT`·`DAILY_NEW_ENTRY_LIMIT`은 **실제 브로커에 전송된(`ACKNOWLEDGED`/`FILLED`) 신규 `BUY` 주문**에만 적용한다.
  2. 위험 축소 `SELL`에는 `max_spread_ratio`를 별도 완화된 보호 상한(예: `0.05` + 지정가 하한 슬리피지 캡)으로 분리하고, 보유 종목 시세 검증은 `next(...)` 단일 종목 게이트 대신 개별 종목 단위로 격리한다.
  3. `kis_paper.py:279` 및 `kis_paper_us.py` 동일 위치에서도 `action.side != "SELL"`일 때만 `max_daily_orders`를 적용한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_demo_runtime.py -k "protective_sell_bypasses_buy_attempt_limit or protective_sell_wide_spread_or_other_halted_holding"`

---

### P0-02. `PrismAutoTrader` 청산 루프가 시세 누락(`live is None`) 시 묵은 가격으로 가상 매도를 체결함 (`확인`)
- **근거**:
  - `tradingagents/execution/prism_autotrader.py:1077-1105, 1135`
    ```python
    live = self.quote_loader(market, ticker) if is_open else None
    if is_open and live is None:
        receipt["quote_misses"].append({"phase": "exit", "ticker": ticker})
        ...
    curr = float(live) if (live is not None and live > 0) else float(pos["current_price"])
    ...
    reason = risk_exit_reason(..., current_price=curr, ...)
    ```
- **실패 시나리오**:
  - 매수 루프(`L1357-1359`)는 `if live is None: continue`로 건너뛰지만, 청산 루프(`L1078`)는 `continue`가 빠져 있다. 장 초반 첫 1분봉 완성 전이거나 VI·거래정지·API 일시 오류로 `quote_loader`가 `None`을 반환할 때, 같은 시각 보고서에서 `risk_veto`(`EXIT`/`STOP_LOSS`)가 켜졌거나 `losing_time_stop_days` 보유일수 조건이 충족되면 **실제 시장가(예: 하한가 갭하락) 대신 전일 종가·진입가(`pos["current_price"]`)로 즉시 가상 매도가 체결(`L1135`)**되어 손실이 축소 기록되고 원장 현금이 허위로 복구된다.
- **수정 방법**:
  - `is_open` 상태에서 `live is None or live <= 0`이면 `quote_misses`만 기록하고 즉시 `continue`하여 체결 가능한 실시간 시세가 확인될 때까지 청산 체결을 보류한다(연속 N회 시세 누락 시 경보 발송).
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_autotrader_runtime_wiring.py -k "test_exit_guard_skips_fill_when_live_quote_missing"`

---

### P0-03. `PrismAutoTrader`가 1~3분 주기 `overlay_only` 갱신을 신규 분석으로 오인해 동일 종목을 반복 재매수하고 TTL을 무력화함 (`확인`)
- **근거**:
  - `tradingagents/execution/prism_autotrader.py:833-867, 994-1010, 1280-1297`
    ```python
    for run_json in runs_root.glob("*/*/run.json"):
        ...
        cand_path = run_json.parent / "portfolio-private" / "portfolio_candidates.json"
        if not cand_path.exists():
            continue
        ts = str(manifest.get("finished_at") or manifest.get("started_at") or "")
    ```
    ```python
    row = conn.execute(
        """SELECT closed_at FROM autotrader_trades
           WHERE market=? AND mode=? AND ticker=? AND net_pnl < 0
           ORDER BY id DESC LIMIT 1""", ...
    ```
  - 비교 대조: `tradingagents/execution/prism_candidate_runtime.py:290` 및 `tradingagents/eval/archive_backtest.py:55`는 `run_mode == "overlay_only"`를 명시적으로 제외함.
- **실패 시나리오**:
  1. 장중 1~3분마다 실행되는 `overlay_only`는 새 `run_id` 폴더에 `portfolio_candidates.json`과 새 `finished_at`을 기록한다(`runner.py:925`). `PrismAutoTrader._latest_market_run`이 `run_mode`와 `overlay_source_run_id`를 구분하지 않으므로 매 1~3분마다 `source_run_id`가 바뀐다.
  2. `intent_id = sha256(BUY|...|source_run_id|ticker)`(`L1280`)가 매분 새로 발급되고 대기 주문 만료시각(`expires = now + 18h`, `L1294`)도 매분 연장된다.
  3. 12/1부터 `loss_reentry_cooldown_hours: 24`를 켰더라도 `_recent_loss_exit`(`L1000`)는 `net_pnl < 0`인 거래만 막는다. 따라서 **목표가 도달로 소폭 익절(`net_pnl >= 0`)한 종목은 1분 뒤 다음 `overlay_only` 실행에서 아침의 해묵은 매수 논지로 더 비싼 가격에 즉시 재매수**된다.
  4. 일일 본분석(`full`)이 연속 실패하더라도 `overlay_only`는 최대 96시간(`_OVERLAY_BASELINE_MAX_AGE`, `runner.py:118`) 전의 본분석을 복사해 `finished_at`을 현재 시각으로 찍으므로, `session_entry_ttl_hours=18`(`L959`) 신선도 차단이 완전히 우회된다.
- **수정 방법**:
  1. `_latest_market_run`(`prism_autotrader.py:833`)과 `autotrader_replay._copy_runs`(`autotrader_replay.py:81`)에서 `overlay_source_run_id`(원본 `full` 분석 ID)와 원본 `full` 분석의 `finished_at`을 추적해 `session_entry_ttl_hours`와 `intent_id`를 **원본 `full` 분석(`analysis_run_id`) 기준**으로 고정한다.
  2. 동일 `(analysis_run_id, ticker)`로는 손익 부호(`net_pnl`)와 무관하게 1회만 진입하도록 원장 제약을 두고, 손실 쿨다운과 익절 후 재진입 정책을 분리한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_autotrader_runtime_wiring.py -k "test_overlay_runs_preserve_baseline_intent_id_and_ttl"`

---

### P0-04. 미국 shadow 시세(`_load_us_last_price`)가 시각·호가·거래정지 검증 없는 단순 현재가로 체결됨 (`확인`)
- **근거**:
  - `tradingagents/execution/prism_autotrader.py:682-702`
    ```python
    def _load_us_last_price(ticker: str, *, client: Any | None = None) -> float | None:
        ...
        for exch in exchanges:
            try:
                quote = active.overseas_price(ticker, exchange=exch)
            except Exception:
                continue
            if quote.last > 0:
                return float(quote.last)
    ```
- **실패 시나리오**:
  - 한국 shadow 시세는 `#585`(`83b43c23f`)에서 날짜가 찍힌 분봉과 호가 시각을 요구하도록(`ReadOnlyPaperQuotes`) 고쳤으나, 미국 `_load_us_last_price`는 여전히 KIS `HHDFS00000300`(`overseas_price`)의 `last` 값만 읽는다. 이 API는 나스닥 LULD 거래정지 종목이나 장 초반 미체결 종목에도 전일 종가(`last > 0`)를 그대로 내려주며, 호가 스프레드나 체결 시각 검증이 없어 허위 가격에 가상 매수·손절이 체결된다. 또한 `client=None` 기본 호출 시 종목마다 `KisClient`를 새로 생성해 토큰·소켓 오버헤드를 유발한다.
- **수정 방법**:
  - `kis_paper_us.py`가 이미 구현해 둔 날짜·분봉·호가 검증 경로(최근 완성 분봉 시각 확인 + 최우선 매수/매도 호가 스프레드 검증 + 나스닥 거래정지 배제)를 `ReadOnlyUsPaperQuotes` 어댑터로 추출해 `default_quote_loader`의 `US` 분기에 연결하고, 세션 단위 `KisClient` 인스턴스를 재사용한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_autotrader_runtime_wiring.py -k "test_us_shadow_quote_rejects_stale_or_halted_overseas_last"`

---

### P0-05. 실계좌 승격 관문(`satellite_promotion.py`)이 하락장 현금 방어 손실 전략을 통과시킬 수 있음 (`확인`)
- **근거**:
  - `tradingagents/execution/satellite_promotion.py:26-35, 100, 127-150`
    ```python
    class PromotionCriteria:
        min_trading_sessions: int = 63
        min_closed_trades: int = 30
        require_positive_excess_return: bool = True
        require_mdd_not_worse_than_benchmark: bool = True
    ```
    ```python
    trades = trade_rows if trade_rows is not None else list(metrics.get("recent_trades") or [])
    ```
- **실패 시나리오**:
  1. `PrismAutoTrader`는 슬롯당 자산의 `3.5%~8.5%`(`micro_split`)만 투입하므로 평균 현금 비중이 60~75%에 달한다. 지수가 `-25%` 하락한 약세장에서 전략이 승률 17%, 손익비 0.93으로 **원금의 `-8%`를 잃어도** 100% 주식 보유인 지수 대비 초과수익(`+17%p`)과 더 얕은 MDD를 기록해 63거래일·30거래만 채우면 실계좌 승격 적격(`eligible=True`) 판정을 받는다.
  2. `lane_record_from_metrics`(`L100`)는 `trade_rows`를 별도로 넘기지 않으면 `prism_autotrader.py:602`에서 최근 50건으로 잘린 `metrics["recent_trades"]`를 그대로 사용해 누적 거래 수가 50건을 넘어가면 초기 거래와 체결 감사를 누락한다.
- **수정 방법**:
  1. `PromotionCriteria`에 ① **절대 순수익 양수(`total_return_pct > 0`)**, ② **비용 차감 후 `profit_factor >= 1.15` (순기대값 양수)**, ③ **전략의 일평균 실제 투자 비중($\bar{w}$)을 반영한 현금 혼합 벤치마크($\bar{w}\cdot R_{\text{index}} + (1-\bar{w})\cdot R_{\text{cash}}$) 대비 초과수익 양수** 조건을 필수 게이트로 추가한다.
  2. `lane_record_from_metrics`가 잘린 `recent_trades` 대신 원장 전체 거래 집계(`closed_trades` 카운트 및 전수 감사 쿼리)를 읽도록 수정한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_rules_lanes.py -k "test_promotion_rejects_negative_absolute_return_or_cash_diluted_alpha"`

---

### P0-06. `autotrader_replay.py` 및 `lane_comparison.py`의 6중 백테스트 타당성 결함 (`확인`)
- **근거**:
  - `tradingagents/execution/autotrader_replay.py:81-125, 181-214, 247-250, 288, 300, 363`
    ```python
    # Open+1m pass: expire stale queue, queue from latest morning run, fill buys/sells at open.
    ...
    # Worst-price pass: intrabar stop-loss check against session low.
    ...
    params = {..., "FID_ORG_ADJ_PRC": "1"}  # US: "MODP": "0"
    ```
  - `tradingagents/execution/lane_comparison.py:72-122` 및 `prism_autotrader.py:987, 1223, 1371`
- **실패 시나리오**:
  1. **당일 시계열 역전 및 비대칭 체결(`L181-203`)**: `open+1m`에 `bar.open`으로 신규 매수한 포지션을 곧바로 같은 날의 `mid`(`bar.low`)에 대입해 손절을 먼저 실행하면서, 당일 `bar.high`에서의 목표가(`target_price`) 도달은 전혀 검사하지 않는다(`target_price`는 시가/종가에서만 검사). 진입 시각 이전에 찍힌 장초반 저가나 익절 도달 후의 저가에도 무조건 손절 처리되어 승률이 구조적으로 붕괴한다.
  2. **비수정주가(`FID_ORG_ADJ_PRC="1"`, `MODP="0"`) 사용(`L288, 300`)**: 액면분할·무상증자·배당락(KODEX 200 분배금락 포함)이 보정되지 않은 일봉으로 220일 이동평균·모멘텀(`rules_only`)과 지수 수익률을 계산해 신호와 벤치마크가 모두 왜곡된다.
  3. **`overlay_only` 전수 복사(`L81-105`)**: 하루 수십 건의 `overlay_only`를 모두 복사해 `mid`에서 손절된 종목을 같은 날 `close`에 새 `intent_id`로 재매수한다.
  4. **MDD 초기 자본 기준점 누락 및 기말 미실현 비용 누락(`L109-125, 210-213, 247`)**: 첫날 장 마감 평가액부터 고점을 잡아 첫날 시가 대비 손실을 MDD에서 빠뜨리고, 기말 보유분 평가 시 매도 수수료·슬리피지·한국 증권거래세(20bp)를 차감하지 않는다.
  5. **진입 방식 비교(`lane_comparison.py`) 실험 오염**: `rules_only` 레인도 전체 시장이 아니라 LLM·스캐너가 이미 추려낸 `portfolio_candidates.json` 후보군 위에서만 돌고(`prism_autotrader.py:1223`), 체결 직전에는 LLM이 산출한 `market_regime` 기반 `rr_floor` 재검사(`L987, 1371`)를 받으며, 목표가는 고정 `+14%`인 반면 `llm_gate`는 가장 가까운 저항선(`min(resistance_candidates)`)을 써서 순수 진입 신호 효과를 분리할 수 없다.
  6. **정책 경로 오인 폴백(`L363`, `prism_autotrader.py:1521`)**: `--state-dir .../autotrader` 전달 시 `.../autotrader/autotrader/enabled.json`을 찾다 실패해 조용히 코드 기본값(`loss_reentry_cooldown_hours=0.0`)으로 폴백한다.
- **수정 방법**:
  1. `overlay_only`를 제외하고 원본 `full` 분석 시점 이후에 완성된 분봉(최소 5분봉, 부재 시 익일 시가 진입 + 진입 익일부터 OHLC 검사 및 동일 봉 내 손절·목표가 동시 터치 시 보수적 규칙 명시)으로 리플레이 엔진을 재작성한다.
  2. 수정주가(`FID_ORG_ADJ_PRC="0"`, `MODP="1"`)와 현금 비중 보정 벤치마크, 초기 자본(`initial_capital`) 포함 자산곡선, 기말 청산 비용 차감을 적용한다.
  3. `rules_only` 비교 시 LLM 후보군·레짐 필터를 완전히 배제한 동일 유니버스(예: KOSPI200/고정 워치리스트 전체)와 동일 손절·목표가 규칙을 적용해 순수 LLM 알파만 측정한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_autotrader_replay.py -k "test_replay_no_same_bar_pre_entry_low_stop and test_replay_adjusted_prices_and_initial_nav_mdd"`

---

### P1-01. 조건부 진입(`WAIT` + `*_IF_TRIGGERED`) 사전 기각 데드락 및 돌파 하한 미검증 (`확인`)
- **근거**:
  - `tradingagents/execution/prism_autotrader.py:255-266, 304-308, 1239, 1295-1296, 1360`
    ```python
    ref_price = float(dh.get("price_reference") or 0)
    ok, reason, plan_meta = evaluate_prism_buy_gate(cand, current_price=ref_price, ...)
    ```
    ```python
    if trigger is not None:
        trigger_ok = current_price <= trigger[2] if trigger[0] == "PULLBACK" else current_price >= trigger[1]
        if not trigger_ok:
            return False, "entry_trigger_not_met", meta
    ```
- **실패 시나리오**:
  - 애널리스트가 전일 종가(`ref_price = 52,000원`) 종목에 대해 *"49,000~50,000원 눌림목 진입(`WAIT` + `STARTER_IF_TRIGGERED`)"* 계획을 세우면, `tick_market`은 실시간 시세가 아니라 정적 보고서 기준가 `52,000원`을 `current_price`로 넘긴다. `52,000 <= 50,000`이 거짓이므로 대기열에 넣기도 전에 `entry_trigger_not_met`으로 영구 기각되며, `L1295`의 `if trigger[0] == "PULLBACK": max_entry = min(...)` 코드는 기준가가 이미 눌림목 안에 있었던 경우에만 실행되는 반쪽짜리 코드가 된다. 반대로 돌파(`BREAKOUT`) 계획은 체결 시점(`L1360`)에 `live <= max_entry_price`만 검사하고 `live >= breakout_price` 하한을 검사하지 않으며, `_conditional_entry_ceiling`(`L263-266`)은 `PULLBACK`과 `BREAKOUT`이 함께 있으면 `BREAKOUT`을 버린다.
- **수정 방법**:
  - 대기열 적재 단계(`evaluate_prism_buy_gate`)에서는 조건부 계획의 가격선 존재·유효기간·손익비만 검증해 `min_entry_price`와 `max_entry_price`(또는 다중 트리거 구간)를 `autotrader_pending_entries`에 함께 저장하고, 실제 가격 도달 여부(`min_entry_price <= live <= max_entry_price`)는 **체결 단계(`L1360`)에서 실시간 `live` 시세로만 판정**한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_autotrader_runtime_wiring.py -k "test_pullback_and_breakout_queue_from_above_or_below_ref_price_and_fill_only_in_band"`

---

### P1-02. `PrismAutoTrader` 트랜잭션 경계 결함(`SUBMITTING` 고아·미커밋 알림) 및 미국 일일 손실 한도 시간대 버그 (`확인`)
- **근거**:
  - `tradingagents/execution/prism_autotrader.py:816, 875-877, 1109-1120, 1188-1195, 1203, 1477`
    ```python
    conn.execute("INSERT INTO autotrader_order_intents ... VALUES (..., 'SUBMITTING', ...)")
    conn.commit()  # L1118: COMMIT 후 L1064의 트랜잭션 종료, 이후 암묵적 트랜잭션에서 HTTP/텔레그램 수행
    ```
    ```python
    today_prefix = local_now.date().isoformat()
    row = conn.execute(
        "SELECT COALESCE(SUM(net_pnl), 0.0) FROM autotrader_trades WHERE market=? AND mode=? AND substr(closed_at, 1, 10)=?",
        (market, self.policy.mode, today_prefix),
    ).fetchone()
    ```
- **실패 시나리오**:
  1. `L1118`(매도) 또는 `L1398`(매수)에서 `conn.commit()`으로 `SUBMITTING` 상태를 확정하면 `L1064`의 `BEGIN IMMEDIATE` 잠금이 풀리고, 이후 포지션·현금 변경은 `L1477`까지 미커밋 상태로 남은 채 다른 종목의 시세 HTTP 호출(`quote_loader`)과 텔레그램 동기 전송(`_queue_notification` → `telegram_sender`, `L876`)을 수행한다. 작업 스케줄러의 10분 실행 시간 제한(`ExecutionTimeLimit`)이나 네트워크 타임아웃으로 프로세스가 중간에 종료되면 **텔레그램으로는 체결 완료 알림이 이미 발송됐는데 DB 포지션은 롤백**되고, 매도 의도는 `SUBMITTING` 상태로 남아 당일 내내 `L1110` 중복 방지 쿼리에 걸려 **손절 재시도가 영구 차단**된다(`L1203` 경보는 `UNKNOWN`만 감시하고 `SUBMITTING`은 감시하지 않음).
  2. `closed_at`은 `now.isoformat()`(기본 UTC 또는 호출자 시계 오프셋)로 저장되는데 일일 손실 서킷브레이커(`L1191`)는 미국 시장 기준 날짜(`America/New_York`) 문자열 `substr(closed_at, 1, 10)`과 단순 비교한다. KST(`+09:00`) 시계가 주입되거나 자정 경계가 겹치면 미국 정규장 시간(`23:30~06:00 KST` = 익일 KST 날짜 vs 당일 NY 날짜) 체결분의 날짜 문자열이 어긋나 당일 손실 한도(`daily_loss_limit_pct`)가 작동하지 않는다(`L1003` 주석에서도 오프셋 혼재를 경고하고 있음).
- **수정 방법**:
  1. 개별 체결마다 짧은 독립 트랜잭션으로 원장·의도 상태를 먼저 커밋한 뒤, 트랜잭션 **밖에서** 미전송 알림 큐(`autotrader_notifications`)를 플러시한다.
  2. 시작 시 `SUBMITTING` 상태가 일정 시간(예: `shadow`는 즉시, 브로커 모드는 대사 조회 후) 경과한 고아 레코드를 복구·경보 대상에 포함하고, `autotrader_trades`에 시장 현지 세션 날짜 컬럼(`session_date`)을 명시 저장해 일일 손실 한도를 집계한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_autotrader_runtime_wiring.py -k "test_crash_after_submitting_recovers_and_daily_loss_uses_market_session_date"`

---

### P1-03. `PrismAutoTrader` 비-shadow(`kis_vts`) 실행 경로의 접수=전량체결 가정 (`확인`)
- **근거**:
  - `tradingagents/execution/prism_autotrader.py:1022, 1121-1168, 1401-1440`
    ```python
    if not safe or self.policy.mode != "shadow":
        return receipt
    ...
    if not exec_res.get("accepted"): ...
    self._close_position(conn, pos=pos, exit_price=curr, ...)  # 브로커 체결 확인 없이 즉시 청산 기록
    ```
- **실패 시나리오**:
  - 현재는 `L1022` 가드가 `kis_vts` 모드를 매매 루프 진입 전에 반환시켜 사고를 막고 있다. 만약 이 가드만 풀면 지정가 주문이 브로커에 접수(`accepted=True`)되기만 해도 미체결·부분체결·취소 여부와 무관하게 원장에 100% 체결로 기록되어 브로커 잔고와 내부 원장이 즉시 갈라진다.
- **수정 방법**:
  - `PrismAutoTrader`에 독자적인 KIS 주문/대사 로직을 중복 구현하지 말고, 이미 `ACKNOWLEDGED`와 브로커 체결 대사(`KIS_DEMO_BROKER_REPORT`)가 구현된 `demo_runtime.py`/`kis_demo*.py`의 주문 상태 기계를 공통 브로커 실행 계층으로 추출해 재사용한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_broker_reconciliation.py -k "test_acknowledged_unfilled_order_does_not_open_or_close_position"`

---

### P1-04. 미국 장중 시세 갱신 지연(3~36분, 355회 중 238회 120초 만료)의 4중 구조적 원인 (`확인`)
- **근거**:
  - ① **Halt RSS 캐시 시각 하향 고정**: `tradingagents/dataflows/intraday/us_halts.py:121`, `microstructure.py:531-532`
    ```python
    if halt_status.get("published_at"):
        asof = min(asof, halt_status["published_at"])
    ```
  - ② **KST 자정 경계 날짜 역전**: `tradingagents/dataflows/intraday/us_kis_evidence.py:45`
    ```python
    trade_kst = datetime.combine(book_at.date(), time(...), tzinfo=KST)
    ```
  - ③ **무캐시 다중 호출·외부 폴백 연쇄**: `microstructure.py:296-424, 588-599` (매분 거래소 `NAS->NYS->AMS` 재탐색, 90일 일봉 재조회, 120초 체결 공백 시 Alpaca/Massive/yfinance 3개월 다운로드 연쇄)
  - ④ **주문 시세 갱신과 무거운 `overlay_only`·USB `G:` I/O 결합**: `scheduled/runner.py:371-1047, 5886-5947`, `portfolio/pipeline.py:76-228`
- **실패 시나리오**:
  1. KIS에서 방금 0.5초 전의 신선한 미국 호가·체결을 받아와도, 60초 주기로 갱신·캐시되는 나스닥 Halt RSS의 `pubDate`가 70초 전이면 `min(asof, published_at)`(`microstructure.py:532`)이 시세 시각 자체를 **태생부터 70초 묵은 시각**으로 깎아버린다. 남은 유효시간은 50초뿐이다.
  2. 한국 시각 자정 직후(`00:00:01~00:02:00 KST`, 미국 정규장 한복판) 호가 시각(`book_at`)이 `D+1`일 때 5초 전 체결(`23:59:56 KST`)에 `D+1` 날짜를 붙여 **미래 시각(`+24시간`)**을 만들고 `_fresh` 검증이 실패해 `tape_at=None` → 느린 외부 API 폴백 폭풍을 일으킨다.
  3. 그 뒤 `runner.py`가 30개 종목 디렉터리 복사, KIS 계좌 2회 조회, 포트폴리오 파이프라인·SVG/마크다운 생성 등 약 270여 개 파일을 느린 외장 USB `G:`에 다 쓸 때까지 `run.json`이 완성되지 않으므로 3~36분이 소요되어 `strategy-kis` 도착 시 이미 120초 TTL이 만료된다.
- **수정 방법 (120초 신선도 준수 아키텍처)**:
  1. **주문용 초경량 시세 트랙 분리(최우선)**: `refresh-kis`는 `execute_scheduled_run(overlay_only)`를 호출하지 않고, 로컬 SSD(`C:` 또는 `%LOCALAPPDATA%`)의 단일 원자적 파일/SQLite(`live_quotes_{market}.json`)에 **보유 종목 + 활성 후보 종목(최대 10~15개)의 KIS 호가·1분봉만 5~10초 내 우선 저장**한다. 보고서용 `overlay_only`는 15~30분 주기로 분리한다.
  2. **시각 분리**: `halt_status["published_at"]`은 `halt_feed_asof` 필드로 분리해 검증하고 `quote_asof`를 깎지 않는다. `us_kis_evidence.py:45`는 `trade_kst > book_at + 60s`일 때 `timedelta(days=1)`을 차감해 자정 역전을 고친다.
  3. **캐시 및 레이트리밋 제어**: 종목별 상장 거래소(`NAS`/`NYS`/`AMS`)와 전일 기준 `avg20_daily_volume`은 세션당 1회만 조회해 메모리에 캐시하고, KIS 초당 호출 제한기(Token Bucket)를 공유해 `EGW00201` 재시도 지연을 없앤다.
  - ⚠️ **신선도 기준 완화(예: 120초 → 300~600초) 방안의 위험**: 시세 지연 원인을 둔 채 TTL만 늘리면 미국 장 초반 급등락·뉴스 발표 구간에서 5~10분 전 호가로 지정가 주문을 내어 매수는 고점 추격 체결(역선택), 손절 매도는 이미 하회한 허공 지정가로 미체결 방치되는 직접적 금전 손실이 발생하므로 **절대 비권장**한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/dataflows/test_us_intraday_freshness.py -k "test_kst_midnight_rollover_and_halt_clock_decoupling"`

---

### P1-05. 게시(`publish`) 파이프라인의 5중 중복 전체 스캔, 비원자적 `rmtree`, `#590` 빌드 중 경쟁 조건 미해결 (`확인`)
- **근거**:
  - **5회 전체 스캔 + 전수 스냅샷 읽기**: `scheduled/site.py:49, 254` (1회차 `run.json` 전수 읽기 + 약 50만 회 SHA256 중복제거 해싱), `scheduled/account_site.py:132-136` (전 실행 폴더 `account_snapshot.json` 4스레드 랜덤 읽기), `work/site.py:49` → `work/packet.py:1259-1280` (`kr`·`us` 각 `run.json` 전수 읽기, 2·3회차), `scheduled/mobile_site.py:246` → `work/packet.py:1259` (`kr`·`us` 비공개 패킷용 `run.json` 전수 읽기, 4·5회차), `scheduled/strategy_research.py:486` (`refresh_research_prices=true`로 빌드 도중 실시간 KIS 일봉 API 호출)
  - **비원자적 삭제**: `scheduled/site.py:61-62` (`if site_dir.exists(): shutil.rmtree(site_dir)`)
  - **`#590` TOCTOU 경쟁 조건**: `local_automation.py:816, 820, 830-836` 대 `work/site.py:129`, `mobile_site.py:249`
    ```python
    bindings = _work_report_bindings(archive)  # L816: 빌드 시작(T=0분) 시점의 latest.json 해시 고정
    build_site(archive, site, config.site)     # L820: T=37~38분에 work/site.py:129가 디스크의 새 latest.json을 읽음!
    ...
    verifier.verify_built_site(site, **binding) # L836: 새 보고서가 담긴 site와 T=0분 binding 비교 -> 불일치 실패!
    ```
- **실패 시나리오**:
  1. 분석 실행이 3,100건 쌓인 USB 외장 디스크(`G:`)에서 `build_site` 1회 실행 시 `3,100 × 5회 = 약 15,500회`의 `run.json` 전체 읽기와 `3,100회`의 `account_snapshot.json` 읽기가 발생해 최소 2.9GB 이상을 읽으며 39분이 걸린다. `archive_fingerprint`(`local_automation.py:586-618`) 또한 `#589` 이후에도 5분마다 수천 개 디렉터리를 `glob`하고 비-freshness 매니페스트 원문을 매번 다시 읽는다.
  2. `#590`은 빌드 **직후** 보고서가 바뀌는 1초짜리 창만 막았을 뿐, 정작 **39분 동안 도는 `build_site` 내부(`work/site.py:129`, `mobile_site.py:249`)에 `bindings` 스냅샷을 전달하지 않았다.** 따라서 T=0분에 `bindings`를 캡처한 뒤 T=20분에 Work 보고서가 갱신되면 T=37분에 `build_work_site`는 **새 보고서**로 사이트를 만들고 T=39분에 `verify_built_site`는 **옛 `binding`**과 대조해 여전히 `ValueError("Built site Work report event does not match the handoff")`로 실패한다. 심지어 T=37분(`build_work_site`)과 T=38분(`build_mobile_site`) 사이에 보고서가 바뀌면 두 페이지가 서로 다른 보고서를 싣는다.
  3. `site.py:62`가 기존 `site_dir`을 먼저 통째로 지우므로 39분 빌드 도중 중단·실패하면 로컬 `site` 트리가 반파 상태가 된다.
- **수정 방법**:
  1. **SQLite/JSONL 증분 매니페스트 색인 도입**: 실행 완료 시점에 `(run_id, market, run_mode, started_at, finished_at, status, decision_ready, valid_account_snapshot)` 요약 행만 로컬 색인에 append하고, `archive_fingerprint`·`build_site`·`account_site`·`work/packet`은 모두 메모리 내 단일 스냅샷 색인 1회 로드를 공유한다. 과거 완료 실행 HTML(`runs/<run_id>/`)은 이미 존재하면 재생성하지 않는다(증분 빌드).
  2. **`#590` 완결 수정**: `bindings`(콘텐츠 주소 기반 `events/<report_sha256>.json` 경로)를 `build_site` → `build_work_site` 및 `build_mobile_site`에 인자로 주입하여 빌드 시작부터 검증 끝까지 `latest.json` 대신 **동일한 불변 해시 파일**만 읽게 고정하고, `"youtube"`·`"prism"` 표면도 바인딩에 포함한다.
  3. **원자적 스테이징 및 빌드 내 네트워크 분리**: `site_dir.staging-<uuid>`에 빌드·검증을 완료한 뒤 디렉터리 교체하고, `build_site` 내부의 실시간 KIS API 호출(`refresh_research_prices`)은 사전 수집 단계로 분리한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/test_local_automation.py -k "test_publish_succeeds_when_work_report_rotates_mid_build_site"`

---

### P1-06. 다중 주체 상태 변경 충돌 및 `automation_health` 경보의 심각한 사각지대 (`확인`)
- **근거**:
  - `tradingagents/execution/automation_health.py:210-303` (`autotrader` 영수증·DB `UNKNOWN`·3개 `.err.log`만 검사)
  - `tradingagents/local_automation.py:742-755` (`ensure_branch_pages`가 매 게시마다 GitHub Pages 설정을 `PUT`으로 강제 변경) 대 `.github/workflows/work-report-pages-refresh.yml:217` (`actions/configure-pages`)
  - `tools/install_kis_execution_refresh_task.ps1:23`, `tools/install_paper_research_task.ps1:26`, `config/chatgpt_work_tasks.json:21-57`
- **실패 시나리오**:
  1. **무음 정지(Silent Death) 사각지대**: 외부 자동화(Codex 등)나 스크립트가 Windows 예약 작업(`LocalAutomation-strategy-kis`, `LocalAutomation-refresh-kis`, `LocalAutomation-publish`, 또는 장외 시간의 `LocalAutomation-autotrader`)을 `Disabled`로 바꾸면 에러 로그(`.err.log`)에 새 줄이 전혀 찍히지 않는다. `automation_health.py`는 작업 스케줄러 등록/활성 상태를 조회하지 않고 `strategy-kis`·`refresh-kis`·`publish`의 최근 실행 시각 영수증도 확인하지 않아, **핵심 작업이 며칠째 꺼져 있어도 아무 경보 없이 `healthy=True`를 반환**한다.
  2. **누락된 장애 감시**: `automation_health.py:283`은 `("autotrader", "run-due", "strategy-kis")` 로그만 보고 `publish.err.log`, `refresh-kis.err.log`, `publication.json`의 장기 `BUILDING`/`BUILD_FAILED` 고착, `autotrader_order_intents`의 `SUBMITTING` 고착(`L262`는 `UNKNOWN`만 조회), 디스크 여유 공간 임계치(4GiB) 근접을 감시하지 않는다.
  3. **다중 주체 상태 충돌**: 로컬 PC의 Windows 예약 작업(최대 9개), Codex 로컬 자동화(4개), GitHub Actions self-hosted runner 워크플로가 같은 아카이브·런타임 마커·GitHub Pages 소스 설정(`legacy` 브랜치 방식 vs Actions `workflow` 방식)을 건드린다. 누가 언제 마커나 예약 작업을 바꿨는지 기록하는 단일 감사 원장이 없다.
- **수정 방법**:
  1. **단일 제어 주체 원칙(Single Writer)**: 예약 작업 활성/비활성 및 런타임 마커 변경은 오직 소유자가 수동 실행하는 단일 관리 스크립트(`tools/ctl.ps1`)만 수행하도록 제한하고, Codex 프롬프트·자동화에서는 예약 작업/설정 변경을 명시적으로 금지하며 모든 상태 변경에 `(actor, pid, reason, timestamp)` 감사 로그를 남긴다. GitHub Pages 배포 경로도 로컬 `gh-pages` 단일 경로로 일원화하고 중복 Actions Pages 워크플로를 비활성화한다.
  2. **`automation_health.py` 확장**: ① 필수 Windows 예약 작업의 `State != Disabled` 및 `LastTaskResult` 확인, ② 장중 `strategy-kis`·`refresh-kis` heartbeat 신선도 확인, ③ `publication.json` `BUILDING` 60분 초과 및 `BUILD_FAILED` 감시, ④ DB `SUBMITTING` 5분 초과 감시, ⑤ `C:`/`G:`/`H:` 여유 공간 임계치 경보를 추가한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/execution/test_automation_health.py -k "test_alerts_on_disabled_task_stale_refresh_stuck_submitting_and_failed_publish"`

---

### P2-01. 시점 무결성(`AGENTS.md` 규칙)의 거시·뉴스 3개 우회 지점 (`확인`)
- **근거**:
  - 전반적으로 `memory.py:130-169`(BM25 점수 계산 전 `settled_date <= as_of_date` 사전 필터링), `y_finance.py:263`(과거 기준일 최신 스냅샷 차단), `opendart.py:165`(`rcept_dt` 로컬 검증), `create_llm_client` 팩토리 일원화(이미지 생성 전용 `summary_image/openai_image.py:42` 제외 전 노드 준수)는 우수하게 구현되어 있다. 다만 아래 3곳에 빈틈이 있다.
  1. `tradingagents/dataflows/ecos.py:28-40` 및 `interface.py:324-327, 568`: `ecos.py`는 `curr_date` 인자 없이 잘못된 URL을 호출한 뒤 `"ECOS macro series response retrieved (raw endpoint integration minimal)."` 고정 문자열을 반환하는 미완성 스텁인데, 이 문자열이 `_SEMANTIC_EMPTY_MARKERS`에 없어 정상 수집 성공으로 처리되면서 후순위 실제 한국 거시 뉴스 폴백까지 가로막는다.
  2. `tradingagents/dataflows/fred.py:214-230` 및 `interface.py:343-388`: `get_macro_indicators`는 `date_index` 검증이 면제(`interface.py:526`)되어 있고, FRED 서버의 `observation_end` 파라미터만 믿고 반환 직전 로컬 `obs["date"] <= curr_date` 검증 및 발표일(vintage `realtime_start`) 구분을 하지 않는다.
  3. `tradingagents/dataflows/yfinance_news.py:231-251`: 종목 뉴스(`L184`)와 달리 거시 뉴스(`fetch_macro_news_yfinance`)는 `market_timezone` 없이 순수 UTC 날짜(`YYYY-MM-DD`)로만 상한을 잘라, 한국 기준일 조회 시 익일 `00:00~08:59 KST`의 미래 기사가 최대 9시간 혼입될 수 있다.
- **수정 방법**:
  - `ecos.py` 스텁은 실제 통계표 코드·발표시점 검증 구현 전까지 라우팅에서 제거(또는 명시적 예외 발생으로 폴백 허용)하고, `fred.py`에 `realtime_start <= curr_date` 및 로컬 날짜 상한 필터를 추가하며, `fetch_macro_news_yfinance`에 `market_timezone` 인자를 전달한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/dataflows/test_macro_point_in_time.py -k "test_fred_local_cutoff_and_ecos_fallback_and_kr_macro_news_tz"`

---

### P2-02. `codex app-server` 환경변수 비밀 노출, 외부 텍스트 프롬프트 주입 방어 한계 및 세션 파일 누적 (`확인`)
- **근거**:
  - `tradingagents/llm_clients/codex_app_server.py:63-69, 133-146, 202-240, 287-303, 331-339`
    ```python
    proc_env = os.environ.copy()
    proc_env["CODEX_HOME"] = str(codex_home)
    ```
  - `tradingagents/dataflows/api_keys.py:96-97, 222-225` (`Docs/list_api_keys.md` 레거시 마크다운 키 로더 잔존)
- **실패 시나리오**:
  1. `codex app-server`는 `sandbox: "read-only"`(`L337`)로 실행되나, 부모 프로세스의 `os.environ` 전체(KIS 실계좌 앱키/시크릿/계좌번호, 텔레그램 세션 문자열, OpenAI/Alpaca 키 등)를 그대로 상속받고(`L143`), 사용자 `~/.codex/config.toml`을 복사(`L52, 216`)한다. 내장 읽기 도구 호출 차단은 시스템 프롬프트 문구(`L64-65`)와 stderr 문자열 감시(`L590`)에 의존하므로, YouTube 자막·외부 뉴스·텔레그램 채널 텍스트에 정교한 간접 프롬프트 주입(Indirect Prompt Injection)이 포함될 경우 모델이 로컬 설정 파일이나 환경변수를 요약문에 녹여낼 이론적 경로가 열려 있다.
  2. `_prune_isolated_codex_logs`(`L294`)가 `logs_*.sqlite*`만 지우고 `sqlite-session-<uuid>` 디렉터리와 기타 세션 파일을 지우지 않아 장기 운영 시 수만 개의 빈/잔여 세션 폴더가 누적된다.
- **수정 방법**:
  - `proc_env`를 최소 허용 목록(`PATH`, `SYSTEMROOT`, `TEMP`, `USERPROFILE`, `CODEX_HOME`, `CODEX_SQLITE_HOME` 등)으로 화이트리스트 구성하여 증권사·텔레그램 비밀키를 LLM 서브프로세스 메모리에서 원천 격리하고, 복사된 `config.toml`에서 MCP/웹 도구를 강제 비활성화하며, `close()` 시 `sqlite-session-<uuid>` 디렉터리 전체를 정리한다. `api_keys.py`의 `Docs/list_api_keys.md` 폴백도 제거한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/llm_clients/test_codex_app_server.py -k "test_codex_subprocess_env_strips_broker_secrets_and_cleans_session_dir"`

---

### P2-03. 공개 GitHub Pages의 프라이버시 경계 이중성 (`account/public.json` 및 `mobile/strategy.json`) (`확인`)
- **근거**:
  - `config/scheduled_analysis.toml:81-82` (`public_base_url = "https://nornen0202.github.io/TradingAgents"`, `publish_account_snapshot = true`)
  - `tradingagents/scheduled/account_site.py:80-98, 105` (`robots.txt: Allow: /`, 보유 종목·수량·매입가·평가액·예수금·총자산 전체 공개)
  - `tradingagents/scheduled/mobile_site.py:235-239, 271-286, 301, 310-313` (`mobile/strategy.json`에 `is_held`, `position_metrics`, `trade_plan`의 예정 주문 수량·지정가 구간·`funded_rebalance` 매도/매수 다리까지 평문 게시)
- **실패 시나리오**:
  - 계좌번호·주문번호 등 직접 식별자는 철저히 마스킹되어 있으나(`verify_public_account_site.py`, `assert_strategy_payload_safe`), `work/v1`과 `mobile/public.json`에서는 수백 줄의 코드로 보유 여부를 숨기면서 정작 같은 공개 사이트의 `account/public.json`과 `mobile/strategy.json`(`index,follow` 및 `sitemap.xml`·`llms.txt` 등록)에는 **실시간 보유 수량·현금 잔고·미체결 예정 지정가와 목표 수량**을 그대로 공개한다. 소유자의 의도된 설정(`account_site.py:348`)이라 하더라도 검색엔진 색인과 체결 전 주문 계획 공개는 개인정보·선행매매 측면에서 불필요한 노출이다.
- **수정 방법**:
  - 최소한 `robots.txt`에서 `/account/`, `/mobile/strategy*`, `/strategy.html`을 `Disallow`(및 `<meta name="robots" content="noindex,nofollow">`)로 전환하고, 공개 Pages에는 금액 대신 **비중(%)**만 게시하며 실제 원화 잔고·주문 수량이 담긴 전략 뷰는 로컬 전용 서버(`127.0.0.1:8766`)나 접근 제어가 있는 비공개 채널(텔레그램 개인 봇/Cloudflare Access 등)로 분리할 것을 권고한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - `pytest tests/scheduled/test_mobile_site_privacy.py -k "test_strategy_and_account_pages_emit_noindex"`

---

### P2-04. 5중 모의·자동매매 레인 난립 및 초거대 단일 파일 구조 — PRISM-INSIGHT 대비 핵심 차이 (`확인`)
- **근거**:
  - **초거대 파일 크기(`ab75ae697` 기준)**: `scheduled/runner.py`(330KB, 7,096줄), `scheduled/site.py`(249KB, 5,681줄), `scheduled/mobile_site.py`(178KB, 2,948줄), `portfolio/performance/engine.py`(158KB), `work/runtime.py`(101KB), `work/packet.py`(97KB, 2,286줄), `execution/prism_autotrader.py`(80KB, 1,543줄), `portfolio/kis.py`(76KB, 1,982줄).
  - **5개의 분리된 실행·모의 계층**: ① `paper.py`/`paper_runtime.py`(초기 로컬 원장), ② `demo_runtime.py`/`kis_strategy_v2.py`/`kis_paper*.py`(`strategy-kis` KIS 모의계좌), ③ `prism_autotrader.py`(`autotrader` shadow/kis_vts SQLite 원장), ④ `archive_paper.py`/`backtest.py`(아카이브 리플레이), ⑤ `research_runtime.py`/`ResearchReplay.cs`(C# LEAN 교차검증).
- **PRISM-INSIGHT(`dragon1086/prism-insight`)와의 객관적 비교**:
  - **확인된 사실(`확인`)**: 공개된 `dragon1086/prism-insight` 저장소·문서 기준, PRISM-INSIGHT는 `분석 에이전트 → Buy/Sell Specialist 점수·시나리오 → 단일 SQLite(stock_tracking_db.sqlite) → KIS API 주문 실행 → 텔레그램 알림`으로 이어지는 **단선형(Linear) 파이프라인**을 사용한다. 반면 `TradingAgents`는 분석 결과물이 `run.json` → `portfolio_candidates.json` → `decision_bundle_v2.json` → `work-public packet` → `ChatGPT Work 보고서` → `GitHub Pages 정적 사이트 + 5개 실행 레인`으로 뻗어나가며, **상태 저장소만 파일 아카이브·JSON 포인터·여러 SQLite DB·Git 브랜치로 쪼개져 있다.**
  - **구조적 원인 분석(`확인` + `추정`)**: PRISM-INSIGHT가 KIS 자동매매까지 단순하게 도달한 이유는 KIS API가 달라서가 아니라 **엄격한 시점/계보 감사 영수증과 공개 정적 사이트 게시 계층을 주문 루프와 섞지 않았기 때문**이다(PRISM-INSIGHT 내부의 부분체결·예외 처리 성숙도는 외부 문서만으로 단정할 수 없으므로 `추정`으로 구분). 반면 `TradingAgents`는 시세 조회·분석·포트폴리오 배분·공개 사이트 검증이 강결합되어 한 단계만 지연돼도 뒤쪽 실행 게이트(`120초 신선도`, `COMPLETE 커버리지`)가 연쇄 차단(Fail-Closed)되도록 설계되어 있다.
- **수정 방법**:
  - 6장("버리거나 합칠 것")의 통합안에 따라 실행 레인을 단일화하고, `runner.py`와 `site.py`를 수집·정규화·렌더링 모듈로 1,000줄 이하 단위로 분해한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - 통합 후 단일 실행 엔진에 대한 결정론적 상태 전이 테스트 스위트(`queued -> submitting -> acknowledged -> partial_fill -> filled -> closed`) 구성.

---

### P2-05. LLM 멀티 에이전트의 비용·지연 대비 실전 부가가치 미검증 (`확인`)
- **근거**:
  - `config/scheduled_analysis.toml:10-11, 40-59` (`gpt-6.2-sol`, `deep`/`judge` `xhigh` 추론 강도, 종목당 타임아웃 60분, 30종목), `tradingagents/graph/trading_graph.py`, `portfolio/semantic_judge.py`, `portfolio/action_judge.py`, `config/chatgpt_work_tasks.json`
- **실패 시나리오**:
  - 종목 1개를 분석할 때 4명의 애널리스트(Market/Social/News/Fundamentals) + Bull/Bear 토론 + Research Manager + Trader + 3명의 Risk 토론자 + Portfolio Manager + Report Polisher + 포트폴리오 단계의 Semantic/Action Judge + 별도의 ChatGPT Work 재종합까지 **12~15회의 중대형 LLM 호출**이 직렬로 일어난다. 그러나 최종 매매 단계에서는 가격 범위 충돌·시세 만료·보수적 `WAIT` 기본값 등으로 대부분 걸러지고, 체결된 거래의 재현 승률도 14~17%에 머물렀다. 현재 `lane_comparison.py`는 후보군과 손절/목표가 방식이 통제되지 않아 LLM이 실제로 비용 이상의 알파를 내는지 증명하지 못한다.
- **수정 방법 ("LLM이 규칙보다 낫다"를 검증할 통제 실험 설계)**:
  1. **동일 유니버스·동일 청산 통제 실험(Ablation)**: 최소 100거래일(상승·횡보·하락 국면 포함) 고정 유니버스(예: KOSPI200 유동성 상위 50종목)에서 시점 무결성이 보장된 일봉·분봉 기준으로 **청산 규칙(예: 20일 ATR 기반 손절·추적익절)과 포지션 사이징을 100% 동일하게 고정**한 채 진입만 비교한다:
     - **대조군 A**: 무작위 진입(동일 빈도) / 지수 적립식 보유
     - **대조군 B**: 순수 정량 규칙(`rules_only`: 추세·거래량·모멘텀)
     - **실험군 C**: 정량 규칙 후보 + **단일 패스 LLM 거부권(`rules_llm_veto`, 공시·악재·실적 리스크 필터링 전용)**
     - **실험군 D**: 현재 전체 12단계 멀티 에이전트(`llm_gate`)
  2. C가 D와 유사하거나 더 나은 위험조정수익(비용·세금 차감 후 Sharpe, MDD 대비 수익)을 내면, 일일 30종목 전체에 12단계 토론을 돌리는 대신 **정량 스캐너 상위 5종목에만 경량화된(애널리스트 병렬 요약 → 단일 심판) LLM을 호출**해 분석 시간과 비용을 80% 이상 절감한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - 수정된 리플레이 엔진에서 부트스트랩 신뢰구간(거래 단위 리샘플링 1,000회)으로 `실험군 C/D 수익률 - 대조군 B 수익률`의 95% 하한이 0을 넘는지 검정.

---

### P2-06. 초보 투자자 관점의 보고서·모바일 UX 정보 과부하 (`확인`)
- **근거**:
  - `tradingagents/scheduled/mobile_site.py:2250-2619`, `tradingagents/work/site.py:464-670`, `tradingagents/investor.py:106-152`
- **실패 시나리오**:
  - 초보 투자자가 전략 페이지(`mobile/strategy.html` / `strategy.html`)를 열면 한 종목 카드 안에 ① `분석 시점 전략 방향`, ② `수일~수주 투자 계획(원등급·계보·가격선 대조)`, ③ `원등급·방향 관점·분석 당시 진입·조건부 계획·보유 위험 계획` 5축 요약(`L2320`), ④ `현재 실행 상태·행동`, ⑤ `Work 통합 전략`, ⑥ `별도 교체안(매도→자금확보→매수)`까지 **서로 시점과 기준이 다른 4~6겹의 판단이 동시에 노출**된다.
  - 게다가 장중 시세가 120초만 지나도 수량·가격 칸이 일제히 **`표시 보류` / `장중 적용 보류` / `현재 주문 없음 · 최신 자료 재확인`**으로 덮여버려(`L2292-2299, 2573-2593`), 정작 투자자가 알고 싶은 7가지 핵심 질문 중 *"얼마에, 몇 주를, 어디서 손절·익절할지"*가 화면에서 사라진다. 반면 `investor.py:134-151`에 잘 만들어진 초보자용 손익비·손익분기 승률 요약표는 메인 모바일 전략 카드의 최상단 요약과 분리되어 있다.
- **수정 방법**:
  1. 종목 카드 상단을 초보자용 **7문 1답 고정 요약표**로 단순화한다: ① **행동 결론**(지금 매수 / 가격 도달 시 매수 / 보유 유지 / 손절·축소 / 관망), ② **언제·얼마에**(정확한 지정가 범위와 종가/장중 확인 기준), ③ **얼마나**(예산·1주당 허용 손실 기준 예시 수량 — 시세 만료 시에도 '참고 시나리오 수량'으로 회색 병기), ④ **언제 파나**(손절가 `-X%` 및 1차 목표가 `+Y%`, 비용 후 손익비 `Z배`), ⑤ **왜 사나/파나**(핵심 근거 3줄), ⑥ **무엇이 깨지면 취소하나**(무효화 조건 1줄), ⑦ **얼마나 믿을지**(데이터 최신성 배지 + 과거 유사 신호 적중률/표본 수).
  2. `원분석 계보`, `외부 근거 영수증`, `모델 실행 영수증`, `중복 조건 전문`은 모두 하단 `<details><summary>전문가용 감사 정보</summary>` 한 곳으로 접어 숨긴다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - 모바일 뷰포트(375×812) 렌더링 스냅샷 테스트에서 첫 스크롤 화면(Above the fold) 안에 7대 필수 항목이 `표시 보류` 가림 없이 노출되는지 검증(`tests/scheduled/test_mobile_investor_ux.py`).

---

### P3-01. 레거시 내부 모의원장(`paper.py`·`paper_runtime.py`)의 현금 하한·주문 상한 자기모순 (`확인`)
- **근거**:
  - `tradingagents/execution/paper.py:21-26, 540-544` (`cash_floor = 2_500_000`, `max_order_nav = 0.01`, `one_share_nav_ceiling = 0.0`)
  - `tradingagents/execution/paper_runtime.py:74-81, 178` (실계좌 `available_cash_krw`로 초기 현금 시드)
- **실패 시나리오**:
  - 실계좌 가용 현금이 250만 원 미만이면 초기 시드 현금이 곧바로 `cash_floor(250만 원)` 아래가 되어 모든 신규 매수가 `cash_floor_or_concentration`으로 영구 거절되고, 현금이 300만 원이어도 1회 주문 상한이 순자산의 1%(3만 원)이고 1주 예외(`one_share_nav_ceiling=0.0`)가 꺼져 있어 주당 3만 원 이상인 대부분의 우량주를 1주도 살 수 없다.
- **수정 방법**:
  - 이 레거시 `paper` 레인은 `PrismAutoTrader(shadow)` 및 `strategy-kis`와 완전히 중복되므로 설정 수선 대신 **폐기(6장 참조)**한다.
- **수정 후 검증 방법 (제안 — 실행 금지)**:
  - 레거시 `paper` 예약 작업 제거 후 단일 모의 원장 통합 테스트로 대체.

---

## 4. 이전 주장 검증

프롬프트 3장에 제시된 이전 작업의 주장들을 `ab75ae697` 코드와 Git 이력으로 직접 대조한 결과는 다음과 같다.

| 번호 | 이전 작업의 주장 | 판정 | 코드 및 커밋 근거 (`ab75ae697` 기준) |
|---|---|---|---|
| 1-a | 11월 말까지 체결 부재 원인 ①: `HALT` 파일 존재 | **확인됨** | `prism_autotrader.py:898, 922-925`, `automation_health.py:171-182`에서 `state_dir/HALT` 존재 시 `halted` 상태로 즉시 매매를 중단함 (`#580` `eef521144` 재가동 문서와 일치). |
| 1-b | 원인 ②: `kis_vts` 모드가 매매 루프 전에 반환 | **확인됨** | `prism_autotrader.py:1022` (`if not safe or self.policy.mode != "shadow": return receipt`)가 청산·매수 루프(`L1064` 이하) 직전에 즉시 반환함. |
| 1-c | 원인 ③: 미국 shadow 시세를 국내 함수로 조회 | **확인됨** | 커밋 `84fbb849c`(`#580`) 이전에는 US 시세를 국내 로더로 조회해 실패했으며, 현재 `prism_autotrader.py:675-680` 및 `tests/execution/test_autotrader_runtime_wiring.py:3, 271`에서 분기 수정 이력이 확인됨 (단, 교체된 `_load_us_last_price`에도 **P0-04** 한계가 남음). |
| 1-d | 원인 ④: 알림이 DB에만 쌓이고 전송기 미연결 | **확인됨** | `prism_autotrader.py:875, 1540-1541` (`telegram_sender=default_telegram_sender` 연결, `#580` `84fbb849c`에서 수리됨). |
| 1-e | 원인 ⑤: 내부 모의 원장의 초기 현금이 현금 하한보다 작음 | **확인됨** | `paper.py:22` `PaperLimits.cash_floor = 2_500_000`원 대 `paper_runtime.py:74-81`의 실계좌 예수금 시드 구조로 인해 예수금 `< 250만 원` 시 `paper.py:544`가 모든 매수를 차단함 (**P3-01**). |
| 2 | `PrismAutoTrader`는 주문 접수를 전량 체결로 기록할 우려가 있어 `kis_vts`를 껐고, 별도 `strategy-kis`는 KIS 모의계좌 발주 가능 | **확인됨** | `prism_autotrader.py:1135, 1417`은 `exec_res.get("accepted")`만으로 즉시 100% 체결 처리함(**P1-03**). 반면 `strategy-kis`(`demo_runtime.py:345-393`, `kis_demo.py:645`, `kis_paper.py:68-84`)는 `ACKNOWLEDGED`와 브로커 체결조회(`KIS_DEMO_BROKER_REPORT`) 누적 체결수량을 엄격히 구분함. (단, 현재 로컬 PC의 실제 `HALT` 해제 여부와 `loss_reentry_cooldown_hours: 24` 적용 여부는 런타임 파일 접근 금지 제약에 따라 **확인 불가 — 7장 검증 항목 참조**). |
| 3 | PR `#580~#588`의 각 기능 반영 여부 | **확인됨 (단, 중대 결함 잔존)** | `#580` shadow 재가동(`84fbb849c`), `#581` 재현·경보(`eef521144`), `#582` 3레인 비교·관문(`915b36559`), `#583` 최소 손절폭 2%·체결 시 손익비 재검사(`9ea22a0c2`), `#585` 한국 분봉 시세 체결(`83b43c23f`), `#586` 대기 주문 만료·중복 정리(`036353605`), `#587` 목표가 `min` 선택 및 조건부 진입 수정(`d30c71063`), `#588` 시세 갱신 계측(`71157c918`) 모두 커밋으로 반영되었으나 **P0-03, P0-05, P0-06, P1-01** 결함이 남아 있음. |
| 4 | `strategy-kis` 미국 신호 120초 만료 및 `#588`이 계측만 추가했다는 주장 | **확인됨** | `demo_runtime.py:88, 526`이 120초 신선도를 강제하며, `#588`(`refresh_runtime.py:130-183`)은 `phases_ms` 계측만 추가하고 `execute_scheduled_run(overlay_only)` 강결합(`refresh_runtime.py:165`)은 분리하지 않음(**P1-04**). |
| 5 | 게시 I/O: `#589`가 시간당 1회로 재빌드를 제한했고 `#590`이 빌드 중 보고서 변경 시 검증 실패를 고쳤다는 주장 | **`#589` 부분 확인 / `#590` 반박됨** | `#589`(`7b3f18342`, `local_automation.py:610-621`)는 `local-freshness-(kr\|us)-overlay` 이름 패턴만 시간당 1회로 묶었을 뿐 나머지 매니페스트 전수 스캔과 본빌드 내 5중 재읽기는 그대로임. **`#590`(`d21b59903`, `local_automation.py:816-836`)은 `bindings`를 `build_site` 내부에 전달하지 않아 39분 빌드 도중 `latest.json`이 바뀌면 여전히 검증이 실패함(P1-05에서 코드로 입증).** |

### 두 한국 재현 수치(`-8.3%, 36건, 지수 -29.3%` 대 `-12.30%, 71건, 지수 -24.74%`) 불일치 원인 추적 및 최종 결론

두 수치가 크게 갈라진 원인을 Git 커밋 그래프(`git log --graph`)와 `autotrader_replay.py`·`prism_autotrader.py` 코드로 역추적한 결과, **단일 원인이 아니라 ① 코드 브랜치 분기(핵심 원인)와 ② 종료일 1거래일 차이(지수 원인)가 겹친 결과**임이 **확인**되었다.

1. **청산 건수(71건 → 36건)와 전략 수익률(`-12.30%` → `-8.3%`)이 절반으로 바뀐 원인 = 코드 버전 차이(`#582` `915b36559` 대 `#587/#588` `71157c918`)**:
   - 최대 동시 보유 슬롯이 `10개`(`max_slots=10`)이므로 11/30 하루가 추가되었다고 청산 거래가 35건 늘어날 수는 없다.
   - Git 이력을 보면 3레인 비교를 도입한 `#582`(`915b36559`)는 `eef521144`에서 분기되어 **`#583`(손절폭 최소 2%·체결 시 R:R 재검사), `#586`(대기 주문 정리), `#587`(`d30c71063`, 목표가 선택 및 조건부 진입 차단)이 반영되기 전 코드**에서 실행되었다.
   - `#587` 이전(`915b36559`)에는 `_extract_prism_levels`가 가장 먼 저항선(`max(target_candidates)`)을 목표가로 잡아 손익비(`R:R >= 1.5`)를 과대평가했고, `WAIT`+`STARTER_IF_TRIGGERED` 조건부 종목도 가격 도달 확인 없이 즉시 매수해 **71건 과매매와 `-12.30%` 손실**이 발생했다.
   - 반면 `71157c918` 재현은 `#583·#586·#587`이 모두 머지된 뒤 실행되어 가장 가까운 저항선(`min(resistance_candidates)`)으로 손익비를 계산하고 미충족 조건부 진입을 기각하면서 진입 건수가 절반(**36건**, `-8.3%`)으로 줄었다. (또한 손익비 `0.93`은 `autotrader_replay.py` 요약 JSON이 아니라 생성된 SQLite에 `compute_performance_metrics`를 실행해 얻은 값이다.)
2. **KODEX 200 수익률(`-29.3%` → `-24.74%`)이 4.56%p 바뀐 원인 = 종료일 차이(`11/27` 36거래일 대 `11/30` 37거래일)**:
   - `autotrader_replay.py:216-223`의 `_bench_return`은 `마지막 날 종가 / 첫날(10/8) 시가 - 1`로 계산한다. 11/27 기준 `-29.3%`(`0.7070`)였던 지수가 월요일인 11/30 하루 동안 약 `+6.45%` 반등(`0.7070 × 1.0645 = 0.7526`, 즉 `-24.74%`)하면서 기말 수익률만 개선되었고, 기간 중 최저점 기준 MDD(`-30.77%`)는 그대로 유지되었다.
3. **최종 결론 — 어느 쪽 수치도 믿을 수 없다(`신뢰 불가`)**:
   - 두 실행 모두 **P0-06**에서 밝힌 치명적 결함(당일 시가 매수 직후 당일 저가 손절 선반영·고가 익절 미반영, 비수정주가 사용, 1,691건의 `overlay_only` 복사로 인한 당일 재매수, 현금 비중 미보정 비교) 위에서 산출되었다. 또한 `71157c9`에서 승률이 17%, 손익비가 0.93에 그친 구조적 원인은 `#587`이 명시적 목표가가 없을 때 **가장 가까운 미세 저항선(`min(resistance_candidates)`, +1.5~3%)을 익절가로 삼아 상방 이익을 조기 차단**한 반면 하방은 `-2%~-7%` 손절과 익일 시가 갭하락을 그대로 맞았기 때문이다.

---

## 5. 로드맵 (1주 · 1개월 · 3개월)

### 1단계: 즉시 지혈 및 데이터·실행 정합성 복구 (1주차)
- **핵심 작업**:
  1. **P0-01~P0-04 수정**: `strategy-kis`에서 위험 축소 `SELL`을 매수 한도·1% 스프레드 차단에서 즉시 분리하고, `PrismAutoTrader` 청산 루프 시세 누락 `continue` 추가, `overlay_only` 원본 `analysis_run_id` 고정, 미국 shadow 분봉·호가·거래정지 검증 도입.
  2. **P1-04 단기 처방**: 미국 장중 주문용 초경량 시세 캐시(`refresh-kis` 전용 로컬 파일, KIS 호가·분봉만 10초 내 갱신)를 `overlay_only`에서 분리하고 `us_halts` 시각 깎기 및 KST 자정 날짜 버그 수정.
  3. **P1-05·P1-06 단기 처방**: `#590` `bindings`를 `build_site` 내부에 전달해 경쟁 조건을 완결 수정하고, `automation_health.py`에 예약 작업 비활성·`publish`/`refresh-kis` 정지·`SUBMITTING` 고아 감시를 추가.
- **완료 기준(Exit Criteria)**:
  - 미국 정규장 점검 시 120초 시세 만료율 **5% 미만**(현재 67%: 238/355) 달성.
  - 강제 시세 누락·스프레드 확대·프로세스 강제 종료 모의 테스트에서 손절 `SELL` 차단 0건, `SUBMITTING` 고아 미복구 0건, 39분 빌드 중 보고서 교체 실패 0건 통과.

### 2단계: 구조 통합·백테스트 재구축·I/O 병목 해소 (1개월차)
- **핵심 작업**:
  1. **실행 레인 단일화(6장 참조)**: 레거시 `paper` 폐기, `PrismAutoTrader`와 `strategy-kis`를 단일 대사형 실행 엔진으로 통합(P1-01 조건부 진입 밴드 체결 및 P1-02/P1-03 해결).
  2. **백테스트 및 승격 관문 재작성(P0-05, P0-06)**: 수정주가·분봉(또는 익일 시가 진입)·`full` 분석 단일 반영 리플레이 엔진 재구축 및 `satellite_promotion.py`에 절대수익·현금비중 보정 벤치마크·`profit_factor >= 1.15` 기준 추가.
  3. **증분 게시 빌드(P1-05)**: 매니페스트 SQLite 색인 도입 및 기존 `runs/` 페이지 증분 렌더링, 스테이징 디렉터리 원자적 교체, `codex app-server` 환경변수 화이트리스트 격리(P2-02).
  4. **초보자용 7문 1답 카드 UI 개편(P2-06)**.
- **완료 기준(Exit Criteria)**:
  - 게시(`publish`) 전체 실행 시간 **39분 → 2분 이내**, 디스크 읽기량 **2.9GB → 50MB 미만** 달성.
  - 새 리플레이 엔진에서 미래 정보 누출·동일 봉 역전 0건 검증 및 P2-05 통제 실험(규칙 대 규칙+LLM 거부권 대 전체 LLM) 100거래일 백테스트 결과표 확보.

### 3단계: 전진 모의 검증(Walk-Forward) 및 소액 실계좌 위성 운용 여부 판정 (3개월차)
- **핵심 작업**:
  1. 통합된 단일 모의 엔진으로 코드 변경 없는 **동결 상태에서 최소 63거래일(약 3개월) 실시간 KIS 모의투자 및 shadow 동시 전진 검증** 수행.
  2. 브로커 체결 내역과 내부 원장 간 일일 자동 대사(불일치 0건 유지) 및 슬리피지·체결률 실측치 수집.
  3. P2-05 통제 실험 결과에 따라 비효율 에이전트 단계 축소.
- **완료 기준(Exit Criteria)**:
  - 63거래일 이상 연속 무중단 운영, 미소명 HALT/원장 불일치 0건, 비용·세금 차감 후 **순수익 양수(`>0%`)**, **현금 보정 벤치마크 대비 초과수익 양수**, **`profit_factor >= 1.15`** 동시 충족 시에만 소액 위성 자금 전환 심의.

### 소유자가 직접 정해야 하는 의사결정 5가지
1. **모의 실행 주체 단일화 선택**: KIS 모의투자 서버 체결 대사를 정본으로 삼는 `strategy-kis` 기반 단일 엔진으로 합칠지, 로컬 가상 체결(`shadow`)만 남기고 KIS 모의 발주를 끌지 결정해야 한다.
2. **공개 범위 정책(P2-03)**: GitHub Pages에 실계좌 원화 잔고·보유 수량·예정 지정가를 계속 평문 공개할지, 공개 사이트는 비중(%)·리서치 전용으로 돌리고 실계좌 금액은 로컬/비공개 채널로만 볼지 결정해야 한다.
3. **약세장 현금 방어 vs 절대수익 목표(P0-05)**: 지수가 `-25%` 빠질 때 `-8%` 손실로 막은 것을 성공으로 인정할지, 아니면 하락장에서는 현금 100%(절대 손실 제한, 예: 계좌 MDD `-5%` 하드 스톱)를 목표로 할지 투자 철학을 정해야 한다.
4. **익절 후 재진입 정책(P0-03)**: 같은 날/다음 날 동일 종목을 익절한 뒤 추세가 이어질 때 재진입을 허용할지(별도 돌파 조건 요구), 아니면 본분석(`full`) 회차당 1회 매매로 제한할지 정해야 한다.
5. **스토리지 하드웨어 배치**: 포화 상태인 외장 USB `G:`에서 최소한 실시간 실행 상태·매니페스트 색인·시세 캐시만이라도 내장 NVMe/SSD로 옮길지 결정해야 한다.

---

## 6. 버리거나 합칠 것

1. **즉시 폐기 권고 ① — 레거시 내부 모의원장(`tradingagents/execution/paper.py`, `paper_runtime.py`, `paper_approval.py`, `paper_control.py`, `tools/install_investment_operations.ps1`의 `LocalAutomation-paper`)**:
   - **이유**: 초기 현금 하한(250만 원)과 NAV 1% 상한의 자기모순으로 사실상 매수가 막혀 있고(P3-01), `PrismAutoTrader(shadow)` 및 `strategy-kis`와 역할이 100% 겹치면서 예약 작업과 런타임 상태만 늘린다.
2. **즉시 통합 권고 ② — `PrismAutoTrader`와 `strategy-kis`(`demo_runtime.py` + `kis_paper*.py`)를 단일 실행 엔진으로 합병**:
   - **이유**: 현재 `PrismAutoTrader`는 후보 점수·포트폴리오 슬롯·손익비 게이트가 있는 대신 브로커 체결 대사가 없고(P1-03), 반대로 `strategy-kis`는 정교한 브로커 대사·호가 검증이 있는 대신 매수용 일일 한도로 손절을 막는 결함(P0-01)이 있다. 신호·사이징 계층은 하나로 통일하고, 실행 어댑터만 `ShadowAdapter`(분봉/호가 기반 가상 체결)와 `KisPaperAdapter`(브로커 대사 체결)로 갈아끼우는 단일 파이프라인으로 합쳐야 유지보수가 가능해진다.
3. **통합·단순화 권고 ③ — 5종 백테스트/리플레이 코드(`backtest.py`, `eval/archive_backtest.py`, `execution/archive_paper.py`, `execution/autotrader_replay.py`, `execution/research_lean.py` + `ResearchReplay.cs`)**:
   - **이유**: 서로 다른 체결·수수료·수정주가 가정을 가진 백테스트가 5벌이나 존재해 어떤 수치도 정본이 되지 못한다. 시점 무결성이 검증된 **단 하나의 Python 이벤트 기반 리플레이 엔진**(실제 실행 엔진과 동일한 게이트 함수를 호출)만 남기고, 특히 C# `.NET` 의존성을 요구하는 `ResearchReplay.cs` 등 부수 레인은 아카이브/삭제하는 것이 바람직하다.
4. **비활성화·정리 권고 ④ — 로컬 게시 모드와 중복되는 GitHub Actions Pages 배포 경로 및 미구현 데이터 스텁**:
   - **이유**: 로컬 `publish`(`gh-pages` 브랜치 직접 푸시)와 GitHub Actions `work-report-pages-refresh.yml`(`actions/configure-pages`)이 공존해 Pages 설정 충돌 가능성을 만든다(P1-06). 또한 미완성 스텁인 `tradingagents/dataflows/ecos.py`(P2-01)와 레거시 마크다운 키 파서 `Docs/list_api_keys.md` 경로(`api_keys.py:96`, P2-02)는 즉시 걷어내야 한다.
5. **축소 권고 ⑤ — 종목당 다중 에이전트 왕복 토론 + 포트폴리오 이중 Judge + ChatGPT Work 재종합의 중복 LLM 계층**:
   - **이유**: 동일한 종목 근거를 놓고 `trading_graph`(토론·심판·폴리셔) → `portfolio`(Semantic Judge·Action Judge·폴리셔) → `ChatGPT Work`(KR/US 통합 재작성)까지 세 번에 걸쳐 LLM이 문장을 다시 쓰고 요약한다. 포트폴리오 배분·수량 산정은 이미 결정론적 코드(`allocation.py`, `trade_plan.py`)가 수행하므로 중간 Judge/Polisher LLM 호출을 대폭 덜어낼 수 있다.

---

## 7. 검토 범위와 한계

### 직접 읽은 파일 (`ab75ae697` 기준)
- **전체 정독(Full Read)**:
  - 문서·설정: `Docs/prompts_gemini_full_review_20261201_ko.md`(작업본), `README.md`, `AGENTS.md`, `Docs/autotrader_shadow_restart_20261130_ko.md`, `Docs/benchmark_lanes_promotion_ko.md`, `Docs/gemini_review_20261017_ko.md`, `Docs/HYBRID_QUANT_BACKTEST_20261125.json`, `config/scheduled_analysis.toml`, `config/chatgpt_work_tasks.json`, `pyproject.toml`
  - 실행·리스크·리플레이(`tradingagents/execution/`): `prism_autotrader.py`, `automation_health.py`, `rules_signal.py`, `satellite_promotion.py`, `prism_candidate_runtime.py`, `demo_runtime.py`, `kis_strategy_v2.py`, `sizing.py`, `paper_risk_limits.py`, `kis_demo.py`, `kis_demo_us.py`, `kis_paper.py`, `kis_paper_us.py`, `paper_runtime.py`, `paper_quotes.py`, `broker_adapter.py`, `kis_strategy_limits.py`, `demo_strategy_plan.py`, `autotrader_replay.py`, `lane_comparison.py`, `refresh_runtime.py`, `research_backtest.py`, `research_comparison.py`, `public_autotrader_dashboard.py` (및 `paper.py` 1~650줄, `overlay.py` 1~700줄)
  - 백테스트·평가: `tradingagents/backtest.py`, `tradingagents/eval/archive_backtest.py`, `tools/run_hybrid_quant_backtest.py`
  - 데이터·시점 무결성·장중 시세: `tradingagents/dataflows/kr_daily_history.py`, `opendart.py`, `naver_news.py`, `ecos.py`, `fred.py`, `integrity.py`, `yfinance_news.py`, `news_models.py`, `api_keys.py`, `intraday/providers.py`, `intraday/us_halts.py`, `intraday/us_kis_evidence.py`, `scheduled/strategy_research_prices.py`, `scheduled/strategy_research.py`, `scheduled/strategy_research_sources.py` (및 `interface.py` 1~650줄, `y_finance.py` 1~500줄, `intraday/microstructure.py` 1~620줄, `institutional.py` 1~250줄)
  - 에이전트·LLM·UX: `tradingagents/agents/utils/memory.py`, `agents/managers/portfolio_manager.py`, `agents/trader/trader.py`, `llm_clients/codex_app_server.py`, `investor.py` (및 `graph/trading_graph.py` 1~550줄, `schemas/decision.py` 1~160줄)
  - 게시·운영·보안: `tradingagents/local_automation.py`, `work/site.py`, `scheduled/account_site.py`, `.github/scripts/verify_work_pages_handoff.py`, `.github/scripts/verify_public_account_site.py`, `.github/workflows/work-report-pages-refresh.yml`, `tools/run_local_automation.ps1`, `install_local_automation.ps1`, `install_automation_health.ps1`, `install_kis_execution_refresh_task.ps1`, `install_kis_strategy.ps1`, `install_paper_research_task.ps1`, `install_investment_operations.ps1`, `ensure_actions_runner.ps1`, `maintain_project_storage.ps1`, `local_automation_launcher_notifications.ps1`
  - 테스트: `tests/execution/test_autotrader_replay.py`, `test_rules_lanes.py`, `test_autotrader_runtime_wiring.py`
- **부분 검토(핵심 진입점·해당 로직 구간 발췌 확인)**:
  - 초거대 파일인 `scheduled/runner.py`(290~1180, 5780~6185줄 / 총 7,096줄), `scheduled/site.py`(1~800줄 / 총 5,681줄), `scheduled/mobile_site.py`(1~800, 1500~2652줄 / 총 2,948줄), `work/packet.py`(1~350, 480~1550줄 / 총 2,286줄), `scheduled/trade_plan.py`(1~250줄), `scheduled/config.py`(1~300줄), `performance/action_outcomes.py`(1~300줄), `portfolio/pipeline.py`(1~250줄), `portfolio/kis.py`(250~600줄), `youtube/runner.py`(1~220줄), `youtube/verifier.py`(1~160줄), `.github/workflows/daily-codex-analysis.yml`(1~350줄 / 총 1,799줄).

### 전체를 읽지 않은 영역
- `tradingagents/charting/*` (차트 뷰어·스냅샷 서버), `tradingagents/scanner/*` 세부 구현, `tradingagents/portfolio/performance/engine.py`·`etf_alternatives.py`의 세부 TWR/MWR 수식 전 구간, `tradingagents/notifications/telegram.py` 전체 문구 포매팅, `work/runtime.py` 전체 스키마 검증 분기, 나머지 부수 `.github/workflows/*.yml` 및 1,150개 파일 중 위 목록 외 테스트 파일 전체.
- 안전 제약에 따라 외장 아카이브·런타임 경로(`G:\TradingAgentsData`, `H:\TradingAgentsRuntime`), 형제 작업 폴더(`C:\Projects\TradingAgents-*`), `.runtime*`, 비밀 설정 파일(`.env`, `config/api_keys.json`)은 일절 열람하지 않았다.

### 미확인·검증 필요 항목 (안전 제약으로 미실행 — 소유자 직접 확인용 명령 및 기대 결과)

1. **현재 로컬 예약 작업의 실제 활성 상태 및 최근 종료 코드 확인**
   - 실행 명령:
     ```powershell
     Get-ScheduledTask -TaskPath '\TradingAgents\' | Get-ScheduledTaskInfo | Select-Object TaskName, LastRunTime, LastTaskResult, NextRunTime
     Get-ScheduledTask -TaskPath '\TradingAgents\' | Select-Object TaskName, State
     ```
   - 기대 결과: 의도한 작업(`autotrader`, `strategy-kis`, `refresh-kis`, `publish`, `health`)만 `Ready`/`Running`이고 `LastTaskResult`가 `0`(또는 실행 중 `267009`)이어야 하며, 레거시 `paper` 작업과 중복 실행 여부가 명확히 식별되어야 한다.

2. **현재 `autotrader` 정책(`loss_reentry_cooldown_hours: 24`, `mode: "shadow"`) 및 `HALT` 부재 확인**
   - 실행 명령:
     ```powershell
     Test-Path C:\Projects\TradingAgents\.runtime\local-automation\autotrader\HALT
     Get-Content C:\Projects\TradingAgents\.runtime\local-automation\autotrader\enabled.json
     ```
   - 기대 결과: `Test-Path`는 `False`, `enabled.json`은 `"mode": "shadow"`, `"real_orders_enabled": false`, `"loss_reentry_cooldown_hours": 24`가 정확히 들어 있어야 한다.

3. **`autotrader.sqlite` 내 `SUBMITTING` / `UNKNOWN` 고아 주문 의도 존재 여부 점검 (읽기 전용)**
   - 실행 명령(아카이브 여유 시):
     ```powershell
     python -c "import sqlite3; c=sqlite3.connect('file:G:/TradingAgentsData/archive/paper/autotrader.sqlite?mode=ro', uri=True); print(c.execute(\"SELECT market, mode, side, status, COUNT(*) FROM autotrader_order_intents GROUP BY 1,2,3,4\").fetchall())"
     ```
   - 기대 결과: `SUBMITTING` 및 `UNKNOWN` 상태 건수가 `0`이어야 한다. `1` 이상이면 P1-02 시나리오가 이미 실제 원장에서 발생했음을 뜻한다.

4. **최신 코드(`fork/main` `ab75ae697`) 반영 여부 및 테스트 스위트 회귀 검증**
   - 실행 명령(장외 시간 및 디스크 여유 공간 확보 후):
     ```powershell
     git status -sb
     pytest tests/execution/test_autotrader_runtime_wiring.py tests/execution/test_autotrader_replay.py tests/execution/test_rules_lanes.py tests/test_local_automation.py -q
     ```
   - 기대 결과: 로컬 작업 트리를 `ab75ae697`로 동기화하기 전 현재 실행 중인 워커 스냅샷과 충돌이 없는지 확인하고, 기존 단위 테스트 전체 통과 후 본 보고서 3장에서 제안한 신규 회귀 테스트들을 추가해 P0·P1 수정을 검증한다.
