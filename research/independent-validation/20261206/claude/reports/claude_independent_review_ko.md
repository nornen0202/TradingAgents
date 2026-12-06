# TradingAgents 증거 독립 검수 보고서 (Claude)

- run_id: 20261206T031904Z (출력 폴더 `G:/TradingAgentsData/research/independent-audit-20261206/claude/20261206T031904Z/`)
- 기준 코드: fork/main `6d69c49e4ae1d0d7e340c6a2a222c18ae01854b2`, worktree `C:\Projects\TradingAgents-review-claude-20261206`, 브랜치 `review/claude-evidence-20261206`(upstream 없음, push 안 함)
- 결과 생성 revision과의 관계: C5 관련 모듈 9개는 bcb60485f와, `signal_alpha_audit.py`는 74a0117f(C1)와 바이트 동일하다.
- 환경: Python 3.14.3, numpy 2.4.4, pandas 3.0.2, exchange_calendars 4.13.2. 네트워크는 프로세스 안에서 차단했다. 시세, LLM, 브로커 호출은 없었다.
- 검수 모델: claude-opus-5-5, effort는 세션 기본값.
- 구현 담당 worktree(`TradingAgents-evidence-audit-20261206`)의 결론과 산출물은 쓰지 않았다. 모든 수치는 원결과 JSON, 원본 아카이브, fork/main 코드에서 직접 얻었다.

## 0. 판정 요약 (세 축)

| 축 | 판정 | 이유 |
|---|---|---|
| Measurement | **산술 PASS / 증거 품질 FAIL·UNKNOWN** | 원장, NAV, 비용, 해시, 입력 동결, 시점 출처는 모두 독립 재계산과 일치했다. 그러나 분봉 커버리지가 2.33%이고 체결 285/292가 일봉 대체이다. 종가 틱 진입 8/21은 장중 미래 정보를 쓴다. 분봉 trigger가 다단계 계획을 가격 접촉으로 축약한다. Gate 0이 정책 해시 누락, 비율·건수 불일치, 상쇄 오류를 PASS로 통과시킨다. |
| Economic | **INCONCLUSIVE** | C5 +1.97%는 산술적으로 맞다. 그러나 노출을 맞춘 ETF 경로보다 2.09pp 낮고, training에서 선택된 설계의 Sharpe는 약 −0.59로 역산된다(DSR 0.0049). C1은 BUY/OW 표본이 0이다. 표본 수가 작고 δ와 검정력이 사전 등록되지 않았다. |
| Operational | **NOT_AUTHORIZED** | 이 검수는 운영 권한을 판정하지 않는다. 위의 Measurement 결함만으로도 운영 근거가 되지 못한다. |

## 1. 직접 재계산한 사실

### 1.1 원결과 무결성 (직접 재계산)
- 원결과 SHA-256 네 개가 지시문 값과 일치한다. C1 KR `1a44a5e1…`, C1 US `76907827…`, C5 `1635a80e…`, C3 `c454c24a…`. C5 일봉 입력 `5c3d5e2a…`도 일치한다.
- 입력 동결 해시 4종을 독립 구현으로 다시 계산했고 모두 **PASS**였다(`input_freeze_check.json`).
  - C1 KR archive_manifests_sha256 `add7a1d3…`: 84개 run, 목록 동일.
  - C1 US `27635c1e…`: 55개 run, 목록 동일.
  - C5 replay_sources_sha256 `6bf8254b…`: 1916개.
  - C5 archive_manifest_sha256 `277e9b4d…`: 1972개.
- 참고: C1 price-inputs.json의 파일 해시(`ceaf4f…`)는 내부 panels_sha256(`e591c40d…`)과 다르다. 둘은 대상이 다르다(내부 값은 정규화 digest). `signal-alpha-20261203/*/signal_alpha.json`은 오프라인 결과와 다른 run이다.

### 1.2 C5 원장 (C, 직접 재계산, Decimal prec 50)
- 선택 lane `atr2.0/policy/10`. NAV 21/21행 PASS, 비용 21/21행 PASS(허용오차 계약은 `independent_manifest.json` 참조).
- 순수익률 1.9676160847500%(차이 2.35e-14), 평균 노출 25.1185161791%, R/노출 7.8333292887%.
- PF 1.7417957578, payoff 0.8708978789, 승률 66.6667%. costs_paid 일치.
- 진입 21건 = 청산 15건 + 미청산 6건. 15건의 실현손익 합은 171,214.4985원이다. 미청산 6건은 터미널 비용 차감 후 25,547.109975원이고, 터미널 매도비용은 11,993.8005원이다. 계좌 변화는 196,761.608475원이다. 터미널 비용을 빼지 않은 평가손익 기준 수익률은 2.08755409%이다.
- ATR14×2 손절가를 독립 계산한 값이 손절 청산 3건의 기록 손절가와 정확히 같다(028050 60,742.86 / 010140 14,501.43 / 018260 173,385.71). 21건 모두 손절폭이 7%를 넘는다(7.21%~28.36%).
- 같은 일봉 안에서 손절과 목표가가 동시에 닿은 경우는 목표가 청산 7건 중 0건이었다.
- 10세션 시간청산 4건은 모두 달력 14일 보유였다. 그중 2건은 수익 상태였다(034730 +55,950, 211270 +18,946). 운영 규칙(30일 이상이면서 손실)이었다면 4건 모두 청산되지 않았다.

### 1.3 ETF 벤치마크 (직접 재계산)
- 069500: 수량 108, 진입가 91,660, 최종 종가 84,135. 21세션 가격이 모두 있다.
- 코드 그대로 계산하면 −8.49850136595%(재현 정확). 매도세 20bp를 빼면 −8.31686063175%, 가격만 보면 −8.20968797731%이다.
- 노출 일치 경로(진단용)는 +4.0601%이다. 분배금 입력은 없다(UNKNOWN).

### 1.4 시점 출처 A1 (직접 재계산, `temporal_provenance.csv`)
- 21건 모두 PASS였다. 원보고서 run은 모두 full 모드이고 overlay 출처는 null이며 research_reuse 키도 없다.
- run ID를 KST로 읽은 시각이 manifest started_at과 21/21 일치한다(`scheduled/runner.py:302-305`, timezone Asia/Seoul).
- run finished_at과 ticker 행 finished_at이 모두 장 시작 전 cutoff 이전이다. 진입은 보고서 이후에 일어났다.
- 지시문이 지목한 두 행도 확인했다.
  - 003230 `20261127T045657`: finished 07:17:57 KST, 행 06:13:10. PASS.
  - 033780 `20261130T045635`: finished 07:26:01, 행 06:59:01. PASS.
- 진입 틱: 09:01 13건, 15:29 8건. price_evidence는 21건 모두 DAILY_FALLBACK이다.
- full 모드 재사용·마감 run의 TTL 경로(`prism_autotrader.py:1015-1040`)가 C5에 미친 영향은 **0건**이다. 21건 모두 당일 새로 분석한 full run에서 나왔다.

### 1.5 신호 의미와 단계 귀속 (A, 직접 재계산, `c5_entry_signal_layers.csv`)
- C5 진입 21건의 ticker 단위 판단은 다음과 같다.
  - HOLD + WAIT + STARTER: 20건.
  - HOLD + WAIT + NONE: 1건(003230 11-27, `primary_setup=watch_only`).
- BUY 등급 진입은 0건이다. 모든 진입이 "HOLD 등급의 조건부 소량 진입"을 shadow가 체결한 결과이다.
- portfolio_candidates(`decision_source=RULE+DEEP`)의 신호는 다음과 같다.
  - STARTER_IF_TRIGGERED: 16건.
  - ADD_IF_TRIGGERED(보유가 없는 shadow에서 신규 진입으로 처리): 5건(010140, 267260, 000660, 353200, 278470).
- C1 채택 기록은 KR 993건, US 1104건이다. BUY·OVERWEIGHT는 0건이고 explicit HOLD가 733/965건이다. HOLD+WAIT+STARTER는 KR 323건, US 458건이다. 따라서 C1 gate(BUY/OW 대상)는 n=0으로 판정할 수 없다. C5가 거래한 신호층(조건부 STARTER/ADD)은 C1이 평가하는 신호층(등급)과 다르다.

### 1.6 C1 행 단위 funnel (A/B, 직접 재계산, `raw_stage_reconciliation.csv`)
- KR 2520행, US 1650행 모두 배타적 첫 차단 사유 하나에 귀속된다(항등식 성립).
- 첫 차단 사유별 건수가 C1 inventory와 정확히 같다.
  - KR: 채택 1023, 실패 88, 재사용 1078, origin 미확인 217, 판단 미검증 1, overlay 113.
  - US: 1131 / 84 / 226 / 180 / 1 / 28.
- 요청 범위 안의 채택 행이 records와 같고(993 / 1104) key 집합도 같다.
- 제외 행에 BUY/OW가 없다. fallback HOLD 0건, rating과 original_rating 불일치 0건, null provenance 영수증 0건, cutoff 이후 완료 행 0건이다.

### 1.7 C4 대조군 (D, 직접 재계산, `control_coverage.csv`)
- 5종목 × 21세션 = 105건 모두 "close>MA20>MA60 거짓"과 "ret60≤0"으로 진입이 없었다.
- 가격 데이터는 완전하다(01-14~12-02, 분할 점프 없음). 구현의 `trend_entry_signal`과 불일치 0건이다.
- 판정: **NORMAL_WATCH_ON_COMPLETE_DATA**. 대조 수익률은 현금 0%가 맞다.

### 1.8 커버리지 (직접 재계산)
- 분봉 525/22484 = 2.3349937733%. 분봉 루트에는 KR 2026-12-02만 있다. ticker-session 292건 중 285건이 일봉 대체이다.
- C3: source run 150개, 두 모드 모두 거래 0건, pending {}, 분봉 0/0이다. C3는 0/0을 MINUTE_PARTIAL로 표기하지만, C5의 `_report_evidence`는 같은 0/0을 DAILY_BAR_APPROXIMATION으로 표기한다.

## 2. 남은 측정 문제 (심각도순)

표기: 재현 → 기대 → 실제 → 수정 위치. 모든 재현은 `adversarial_fixtures.py`와 `tests/test_independent_contracts.py`(xfail strict)에 있다. 현재 pytest 결과는 5 passed, 11 xfailed이다.

### P0
없음. 산술, 해시, 시점 출처에서 결과를 뒤집는 오류는 찾지 못했다.

### P1
1. **B1 정책 해시 누락 → Gate 0 PASS**
   - 재현: `_measurement_gate(..., shadow_policy_hash=None)`. 통합 경로는 `build_readiness_report`에서 policy 이력이 없는 경우로 재현했다.
   - 기대: UNKNOWN. 실제: PASS(단위·통합 모두).
   - 수정 위치: `tradingagents/execution/autotrading_readiness.py:589`(None이면 비교 생략), `:1005`(season이 PASS가 아니면 None 전달). None이면 UNKNOWN을 반환하도록 바꿔야 한다.
2. **B2 분봉 비율을 건수와 대조하지 않음**
   - 재현과 결과(기대는 모두 UNKNOWN, 실제는 모두 PASS):
     - expected=0인데 ratio 0.9.
     - covered>expected.
     - 79/100인데 ratio 0.81.
     - 집계는 90%인데 거래 체결이 전부 일봉 대체.
   - 수정 위치: `autotrading_readiness.py:467-487`. covered/expected 정수 일관성(0<expected, 0≤covered≤expected, |ratio−covered/expected|≤1e-9)을 검사해야 한다. 거래 단위 체결 증거(entry/exit price_evidence) 비율도 별도로 요구해야 한다.
3. **B3 대사가 (ticker, 진입일) 건수만 비교함**
   - 재현과 결과(기대는 모두 FAIL, 실제는 모두 PASS):
     - 수량 변경.
     - 같은 달 안의 청산일 변경.
     - 가격·사유 변경.
     - 같은 날 진입 시각 변경.
     - 거래 P&L ±4% NAV 상쇄.
   - 수정 위치: `autotrading_readiness.py:490-524`(키), `:501-562`(월 합계 상쇄). 키를 (ticker, opened_at, closed_at, quantity)로 하고, 거래별 net_pnl·가격 차이를 허용오차로 비교해야 한다. 절대 차이의 합도 검사해야 한다.
4. **KR ETF 069500에 주식 매도세 20bp 부과**
   - 재현: `_net_sale_factor(AutotraderPolicy(), "KR")`.
   - 기대: 0.99900025. 실제: 0.99700125. ETF 수익률 영향은 −0.18164pp이다.
   - 수정 위치: `tradingagents/execution/autotrader_replay.py:927-929`, `exit_design_study.py:212`. ETF 여부에 따라 세율을 분리해야 한다. ETF 면세 근거는 제공된 공식자료이며, 이번 검수에서 다시 조회하지는 않았다.
5. **ETF 중간 가격 결측이 comparable=True로 처리됨**
   - 재현: 5세션 중 3번째 세션 결측.
   - 기대: MDD 근거 불가(None). 실제: comparable=True, MDD −30(전체 경로 −48). readiness `_benchmark`도 이를 수락한다.
   - 수정 위치: `autotrader_replay.py:433-470`, `autotrading_readiness.py:660-683`(670-674). 요청한 모든 세션의 가격이 있어야 comparable로 보고, 결측 세션 수를 기록해야 한다. 이번 C5 데이터는 21/21세션이 있어서 영향이 없다(잠재 결함).
6. **분봉 trigger가 계획을 가격 접촉으로 축약함 (신호 의미)**
   - 재현: `_conditional_entry_ceiling`/`_conditional_entry_plan`은 structured levels의 PULLBACK·BREAKOUT 가격만 쓴다. 종가 확인, 거래량, 다음 세션 재시험, "시초가만으로 매수하지 않는다" 같은 조건은 무시한다.
   - 실제 사례: 003230 11-27. ticker 판단은 NONE/watch_only이다. 후보 trigger 문장은 "11-27 이후 종가 1,326,000 초과와 거래량 확인, 다음 정규장 재시험" 및 시초가 매수 금지를 요구한다. 그런데 shadow는 11-27 09:01에 일봉 시가 1,326,000으로 체결했다.
   - 기대: 진입 불가. 실제: 진입. 미청산이며 평가손익은 음수이다(현재가 1,286,000).
   - 수정 위치: `tradingagents/execution/prism_autotrader.py:246-315`(trigger 해석), `:343-358`(gate).
   - 나머지 20건의 trigger 준수 여부는 자연어 조건이라 전수 확인하지 못했다(미확인). ticker 판단 NONE이 후보 단계에서 STARTER_IF_TRIGGERED로 바뀌는 경로(`portfolio/candidates.py:437` 부근, RULE+DEEP)가 의도된 것인지도 미확인이다.

### P2
7. **종가 틱 일봉 대체 진입의 장중 미래 정보**
   - 21건 중 8건이 15:29 KST에 그날 종가로 체결되었다. 15:29에는 종가를 알 수 없다.
   - 수정 위치: `autotrader_replay.py`의 DAILY_FALLBACK phase 매핑. close−1m에는 직전 확정 가격을 쓰거나, 해당 체결을 근사로 분리 집계해야 한다.
   - 손절은 일중 저가를 정오에 체결하므로(보수적), 목표가는 고가 도달 시 약 13:52에 체결한다.
8. **알 수 없는 MINUTE_ 라벨이 분봉 증거로 승격됨**
   - 재현: evidence_class `MINUTE_SOMETHING_NEW`. 기대: UNKNOWN. 실제: PASS.
   - 수정 위치: `autotrading_readiness.py:480`. 허용 목록으로 바꿔야 한다.
9. **null 영수증 키를 provenance 판정에 씀**
   - 재현: `research_origin({"settings":{"run_mode":"full"}}, {"status":"success","overlay_research_source":None})`. 기대: 미검증. 실제: overlay_only(research_reuse=None이면 reused_full).
   - 수정 위치: `tradingagents/decision_provenance.py:10-15`(키 존재 대신 값 검사).
   - 이번 C1 데이터에서는 해당 행이 0건이다(잠재 결함).
10. **NO_CONTROL_ENTRIES가 정상 관망과 데이터 결측을 구분하지 못함**
    - C4는 완전한 데이터에서 정상 관망한 경우이다. 기대: 대조 수익률 0%(현금)와 NORMAL_WATCH. 실제: null.
    - 수정 위치: `exit_design_study.py:244-245`.
11. **training lane별 수익률이 저장되지 않음**
    - DSR 입력, 시도 분산, 왜도, 첨도를 재계산할 수 없다.
    - 수정 위치: `exit_design_study.py:365`. 선택 규칙도 DSR을 게이트로 쓰지 않는다(`:295-324`).
12. **cutoff 이후 완료 행이 inventory에 집계되지 않음**
    - 수정 위치: `tradingagents/research/archive_backtest.py:138-140`(건너뛰기만 함). 이번 데이터에서는 0건이다.
13. **C3와 C5의 0/0 커버리지 라벨이 다름** (MINUTE_PARTIAL vs DAILY_BAR_APPROXIMATION). C5 `_report_evidence`와 C3 라벨 생성부를 하나로 맞춰야 한다.
14. **매도 비용 결합 방식이 다름**
    - summary의 `liquidated`는 sell_drag를 더하고(`autotrader_replay.py:831`), study_valuation은 곱한다(`:775`).
    - 차이는 미소하며, C5 수치는 재계산과 일치했다.
15. **ATR 변형의 위험 예산 문제**
    - C3 수량을 유지한 채 7% 손절 상한만 제거했다. 21건 모두 손절폭이 7%를 넘고 최대 28.36%이다.
    - 위험 예산 기반 수량 조정이 없어서, 같은 NAV에서도 계획 손실이 커진다.
16. **10세션 시간청산이 운영 규칙과 다름**
    - 수익 포지션 2건이 청산되었다. 운영 규칙(30일 이상이면서 손실)이었다면 4건 모두 유지되었다.
    - 연구 결과를 운영 규칙으로 옮기려면 별도 검증이 필요하다.

## 3. 경제적 해석

- C5 evaluation +1.97%는 원장으로 정확히 재현된다.
- ETF(코드 그대로) 대비 +10.47pp라는 비교는 노출 25%와 11월 초 ETF 급락기의 무노출에서 대부분 나온다.
  - 매도세를 정정하면 +10.28pp이다.
  - 노출 일치 진단 경로와 비교하면 −2.09pp이다.
- training 선택 Sharpe가 약 −0.59로 역산되고 DSR은 0.0049이다. 선택 과정이 우월한 설계를 찾았다는 증거는 없다.
- 거래는 모두 HOLD 등급의 조건부 STARTER/ADD 신호에서 나왔다. 이 신호층은 C1 gate의 평가 대상(BUY/OW)이 아니어서, 신호 알파를 검증하지 못한 상태이다.
- 판정은 **INCONCLUSIVE**이다. 운영 판정은 NOT_AUTHORIZED로 유지한다.

## 4. Gate 메모 (readiness 0~4)

- Gate 0(측정): B1·B2·B3 결함 때문에 현재 PASS를 신뢰할 수 없다. 결함 수정 전에는 Gate 0 PASS를 운영 근거로 쓰지 않아야 한다.
- Gate 2(벤치마크): ETF 세금과 중간 결측 결함이 있다. 이번 C5 데이터에서 결측 영향은 없고, 세금 영향은 −0.18pp이다.
- `_combined`의 우선순위(FAIL > UNKNOWN > NOT_AVAILABLE > PASS)는 코드로 확인했다. 다만 B1/B2가 PASS를 내기 때문에 UNKNOWN 우선 원칙이 무력해진다.
- Gate 1·3·4의 세부 임계값은 이번 검수 범위에서 재계산하지 않았다(미확인).

## 5. 다음 단일 단계

**Gate 0 fail-closed 수정 한 묶음**을 먼저 진행할 것을 권고한다. 내용은 B1(None→UNKNOWN), B2(건수 일관성과 거래 단위 체결 증거), B3(거래 단위 키와 절대 차이), MINUTE_ 허용 목록이다. 그 후 `tests/test_independent_contracts.py`의 xfail이 XPASS로 바뀌는지 확인하고, 이 파일을 갱신한 뒤 재검수한다. 경제 판단(C5 재실행, 노출 일치 대조, ETF 세금 정정)은 측정이 닫힌 뒤에 진행한다.

### Codex(구현 담당)에 대한 요청
1. 위 P1 1~5의 수정과 회귀 테스트. 외부 API 없이 픽스처로 작성한다.
2. trigger 해석(P1-6): 다단계 조건을 구조화 필드로 받아 shadow 체결 조건에 반영하는 설계안. 설계 결정은 Claude 또는 사용자가 한다.
3. training lane별 일간 수익률 저장과 DSR 게이트 도입안.
4. KR ETF 세율 분리. 근거 자료 경로를 코드 주석에 남긴다.

## 6. 미확인 항목
- C5 전체 재실행: 원 실행에 약 11시간이 걸려 하지 않았다. 원장 재계산만 했다.
- training DSR 입력(Sharpe, 분산, 왜도, 첨도)의 재계산: 데이터가 저장되어 있지 않다.
- C5 진입 20건의 자연어 trigger 준수 여부와, ticker NONE이 후보 STARTER로 바뀌는 경로의 의도.
- overlay run 3294개와 시간 미검증 run 4개의 행 단위 검사.
- ETF 분배금(입력 없음). 069500 매도세 면세는 제공된 공식자료에 근거하며 재조회하지 않았다.
- Gate 1·3·4 세부 임계값. 운영 DB와 shadow DB 실제 값(이번 검수에서 운영 SQLite를 열지 않았다).
- evaluation 결과를 본 뒤 설계를 수정했는지 여부.
- PR #627 및 GitHub 상의 링크 내용(네트워크 금지).
- numpy 2.5.1(C1) 환경에서의 resample hash 일치 여부. 이번에는 2.4.4로 재생성했다.
