# 로드맵 실행 계획: 모델 분담과 코덱스 1차 지시서 (2026-12-08)

[수익·안정성 극대화 후속 로드맵](profit_stability_roadmap_20261208_ko.md)의 작업 패키지 R0~R12를 Claude Opus 5.5, Claude Sonnet 5.5, Codex GPT-6.2 Astra, Codex GPT-6.2 Sol 네 모델에 나눠 맡기는 계획이다. 2절 이후는 코덱스 오케스트레이터가 그대로 읽고 수행하는 지시서다.

## 1. 모델 분담

### 1.1 원칙

1. **비싼 모델은 "결정"에만, 싼 모델은 "양"에 쓴다.** 토큰을 가장 많이 쓰는 일은 코드 읽기, 구현, 테스트 수정 반복이다. 이 일은 구독 한도로 도는 코덱스가 맡고, Claude에는 지시서와 짧은 결과만 들어오게 한다.
2. **지시서가 곧 품질이다.** 지시가 모호하면 싼 모델이 여러 번 되돌아와 결국 더 든다. Opus가 쓰는 것은 파일·함수·완료 기준·테스트 명령이 박힌 지시서다.
3. **구현과 검수는 다른 모델이 한다.** 같은 모델은 자기 실수를 잘 못 본다. Sol이 구현하면 Astra나 Claude가, Astra가 구현하면 Claude가 검수한다.
4. **위험이 큰 곳에만 이중 검수를 건다.** 주문 경로, 정책 기본값, 통계 판정에만. 문서와 화면은 한 번만 본다.
5. **Claude 컨텍스트에 원문을 넣지 않는다.** 코덱스 결과는 PR 번호, 테스트 결과, 남은 한계 세 줄로만 받는다.

### 1.2 역할표

| 모델 | 쓰는 곳 | 쓰지 않는 곳 |
|---|---|---|
| **Claude Opus 5.5** | 설계 결정과 사전등록 문서(레인 정의, 주 가설, 통계 판정 기준), R5·R6·R10 지시서 작성, 주문 경로·정책 기본값에 닿는 PR의 최종 검수, 단계 종료 시 종합 판정. 단계당 한두 번의 짧은 세션. | 구현, 테스트 수정 반복, 대량 코드 탐색, PR 지켜보기 |
| **Claude Sonnet 5.5** | 일상 오케스트레이션: 코덱스 PR의 diff 요약 검수, 테스트 결과 확인, 머지, 진행 보고. 소규모 패키지 지시서(R0·R2·R11·R12). 문서. 사용자와의 대화. | 통계 설계 판단, 대규모 구현 |
| **Codex GPT-6.2 Sol** | 기본 구현 담당. 명세가 분명한 구현, 픽스처 테스트 작성, 테스트 수정 반복, 저장소 탐색, 기계적 다중 파일 수정. R1·R2·R4·R7·R8·R11·R12와 R5·R6의 세부 구현. | 설계가 열려 있는 작업 |
| **Codex GPT-6.2 Astra** | 어려운 구현과 교차 검수 전용. `prism_autotrader.py`에 닿는 R3·R5 핵심부, R6 레인 엔진, R10 한도 연결. Sol이 만든 PR 중 위험 등급 "높음"의 독립 검수. Sol이 같은 실패를 2번 반복한 작업의 인계. | 문서, 화면, 단순 필드 추가 |

Astra는 Sol보다 작업당 비용과 한도 소모가 약 2~3배다(공개 비교 기준, 출처는 문서 끝). 그래서 기본은 Sol이고 Astra는 위 세 경우에만 쓴다. 추론 강도는 Sol 구현 `high`, Astra 구현·검수 `high`, 탐색·요약 `medium`으로 두고 `xhigh`는 쓰지 않는다.

### 1.3 패키지별 배정

| ID | 패키지 | 지시서 | 구현 | 검수 | 위험 |
|---|---|---|---|---|---|
| R0 | 열린 PR 정리안, L0 정책 해시 기록 | Sonnet | Sol(정리안 조사) | Sonnet | 낮음 |
| R1 | 원장·재현 거래 필드 | 이 문서 | Sol | Astra | 높음(원장 스키마) |
| R2 | 분봉 일일 수집 예약 스크립트 | 이 문서 | Sol | Sonnet | 낮음 |
| R3 | 트리거 구조화, 종가 근사 수정 | 이 문서 | Astra | Opus | 높음(진입 판정) |
| R4 | 순위 점수, 주간 IC·무작위 대조 | 이 문서 | Sol | Astra | 중간(통계) |
| R5 | 위험 기준 크기·ATR 손절·추적 손절·필터 | Opus | Astra 핵심, Sol 테스트 | Opus | 높음 |
| R6 | 다중 레인 shadow, 사전등록 | Opus | Astra 엔진, Sol 화면 | Opus | 높음 |
| R7 | 주문 카드, 매수 금지 경고 | Sonnet | Sol | Sonnet | 낮음 |
| R8 | 계좌 첫 화면, 매매 일지 | Sonnet | Sol | Sonnet | 낮음 |
| R9 | VTS 20회 왕복, 정지 훈련 | Sonnet | Sol | Astra | 중간 |
| R10 | 실계좌 한도 연결(차단 유지), 반자동 승인 | Opus | Astra | Opus + 소유자 | 높음 |
| R11 | 원장 백업, 경보 등록 상태 보고 | 이 문서 | Sol | Sonnet | 낮음 |
| R12 | 정책 이력에 모델 식별자, 시드 일치율 | 이 문서 | Sol | Sonnet | 낮음 |

### 1.4 단계

| 단계 | 패키지 | 병렬 | 시작 조건 |
|---|---|---|---|
| 1차(지금) | R0, R1, R2, R4, R11, R12 → Sol 6개 병렬. R3 → Astra 단독 | 7 | 이 문서 머지 |
| 1차 검수 | R1·R4는 Astra, R3은 Opus, 나머지 Sonnet | — | 각 PR 생성 |
| 2차 | Opus가 R5·R6 지시서와 레인 사전등록 작성 → R5(Astra+Sol) → R6(Astra+Sol), 병행 R7·R8·R9(Sol) | 3~4 | R1·R3·R4 머지, 소유자가 L1 세부 값 확정 |
| 3차 | R10(Astra), 다중 레인 전진 운용 시작 | 1 | R5·R6·R9 머지 |

R3과 R5는 둘 다 `prism_autotrader.py`를 고치므로 R3이 먼저 머지되어야 한다. R1도 같은 파일의 체결 기록부를 건드리므로 R1과 R3은 서로 다른 함수만 고치고, 머지 순서는 R1 → R3이다.

### 1.5 토큰 예산 관리

- 코덱스 실행마다 남는 `var/ledger.jsonl`의 `codex_tokens`와 5시간·주간 한도 소모를 단계 보고에 적는다.
- **한국 예약 분석과 같은 코덱스 한도를 쓴다. KST 03:50~07:35에는 새 코덱스 작업을 시작하지 않는다.** 진행 중인 것은 체크포인트를 남기고 멈춘다.
- 같은 실패 2회면 Sol → Astra로 인계, Astra에서도 2회면 BLOCKED로 남기고 Claude에 올린다. 무한 재시도 금지.
- Claude 쪽은 PR당 검수 1회를 원칙으로 한다. 수정 요청은 한 번에 모아서 보낸다.

## 2. 코덱스 1차 지시서

읽는 에이전트는 **오케스트레이터**다. 아래 7개 작업을 하위 에이전트(작업마다 별도 worktree)에 맡기고 결과를 검수해 PR을 만든다.

### 2.0 공통 규칙 (하위 에이전트에게 그대로 전달)

- 실계좌·VTS 주문 경로, `autotrader/enabled.json`, HALT 파일, 운영 원장 DB(`H:\TradingAgentsRuntime\...`, `G:\TradingAgentsData\archive\paper\*.sqlite`), Windows 예약 작업의 **등록 상태**, GitHub Actions 일정을 바꾸지 않는다. 새 스크립트는 저장소에 추가만 하고 설치·등록은 소유자가 한다.
- 새 기능의 기본값은 현행 동작과 같아야 한다. 기존 테스트를 깨지 않는다.
- 외부 API 호출 없는 합성 픽스처 테스트로 정상·빈 응답·미래 날짜·누락·중복을 검증한다(AGENTS.md 규칙).
- 작업 트리는 `git worktree add C:\Projects\TradingAgents-r<n> -b codex/R<n>-<이름> fork/main`. 주 작업 트리 `C:\Projects\TradingAgents`는 건드리지 않는다.
- PR은 `nornen0202/TradingAgents` 대상, 본문에 변경 요약·테스트 결과·남은 한계. 문서는 한국어로 `Docs/`.
- **머지 기준:** CI가 통과하면 바로 머지한다. GitHub Actions가 실행되지 않는 동안에는 소유자 결정(2026-12-08)에 따라 **로컬 전체 테스트(`python -m pytest -q`)와 `ruff check . --select E9,F63,F7,F82`가 통과하면 머지한다.** 통과 결과(통과·실패·건너뜀 수, 실행 환경)를 PR 본문에 적는다. main에서도 같은 환경에서 실패하는 테스트는 그 사실을 확인해 적고 제외할 수 있다. Actions가 복구되면 CI 통과 기준으로 돌아간다.
- 모델: R3은 `gpt-6.2-astra`, 나머지는 `gpt-6.2-sol`. 추론 강도 `high`.
- 진행 기록은 공유 Git 디렉터리의 `codex_roadmap_wave1_progress.md`(커밋하지 않음)에 `TODO / RUNNING / PR #n / MERGED / BLOCKED(이유)`.

### R0 — 열린 PR 정리안과 L0 정책 해시

1. 열린 PR #570, #574, #576, #602 각각에 대해 main과의 충돌 여부, main에 이미 들어간 내용과의 중복, 남은 가치 한 줄, 권고(머지·재작업·닫기)를 `Docs/open_pr_triage_20261208_ko.md`로 쓴다. **PR을 닫거나 머지하지 않는다.**
2. 소유자 실행용 명령을 같은 문서에 적는다: `python -m tradingagents.execution.policy_history record --enabled-json ... --history ...`. 직접 실행하지 않는다.

완료 기준: 문서 하나, 코드 변경 없음.

### R1 — 원장·재현 거래 필드 (관문 0 대사 해제)

목적: 12-06 감사가 "운영 필드 추가 필요"로 남긴 것. 관문 0의 거래 단위 대사가 실데이터에서 UNKNOWN에 머무는 원인을 없앤다.

1. `prism_autotrader.py`의 shadow 체결 기록에 거래별 `fee`, `tax`, `slippage`, `price_evidence`(시세 출처와 관측 시각), `original_decision_id`(원판단 실행 ID와 종목)를 추가한다. 기존 DB는 `ALTER TABLE ... ADD COLUMN`으로 호환(이미 `min_entry_price` 등을 그렇게 추가한 선례를 따른다). 기존 행은 NULL.
2. `autotrader_replay.py` 출력의 거래에도 같은 이름의 필드와 shadow와 공통으로 계산되는 `intent_id`(시장·종목·원판단 ID·진입 세션 날짜의 해시)를 넣는다. shadow의 기존 `intent_id` 생성 방식은 바꾸지 않고 `reconcile_key` 열을 새로 둔다.
3. `autotrading_readiness.py`의 `trade_reconciliation`이 새 키와 필드를 읽어 판정하게 한다. 필드가 없으면 지금처럼 UNKNOWN.
4. 테스트: 구 스키마 DB 열기, 신·구 행 혼재, 재현과 shadow가 같은 키를 내는지, 수량·가격·사유가 다르면 FAIL.

완료 기준: 합성 원장에서 대사가 PASS/FAIL을 내고, 구 스키마에서는 UNKNOWN. 체결 가격·수량 계산은 한 줄도 바뀌지 않는다(기존 테스트의 체결 해시 동일).

### R2 — 분봉 일일 수집 예약 스크립트

1. `tools/install_minute_collection.ps1`: 한국 정규장 마감 후와 미국 정규장 마감 후 각각 `python -m tradingagents.dataflows.minute_store collect`를 부르는 예약 작업 정의. 대상은 shadow 보유·대기 종목과 최근 5일 후보(`--from-archive`), 미국은 SPY 포함. `install_automation_health.ps1`의 형식을 따른다.
2. 수집 결과 요약(종목 수, 봉 수, 실패 종목)을 `health/minute-collection.json`에 남기고 `automation_health`가 2거래일 연속 실패를 경보하게 한다.
3. 테스트: 수집 대상 선정 로직(픽스처 원장), 요약 파일, 경보 조건. 실제 API 호출 없음.

완료 기준: 스크립트와 문서(`Docs/minute_bar_store_ko.md` 갱신). 설치는 하지 않는다.

### R3 — 조건부 트리거 구조화 (Astra)

목적: 보고서가 "종가 X 초과와 거래량 확인 후 다음 정규장 재시험, 시초가 매수 금지"라고 썼는데 자동매매가 가격만 보고 09:01에 체결한 003230(2026-11-27) 유형을 막는다.

1. 판단 스키마(`tradingagents/schemas/decision.py`와 후보 생성부)에 선택 필드 `entry_conditions`를 추가한다: `price_level`, `direction`(above/below), `close_confirm`(bool), `volume_confirm`(bool), `retest_next_session`(bool), `no_open_buy`(bool). 없으면 현행 동작.
2. 포트폴리오 매니저 프롬프트가 이 필드를 채우게 한다. 자연어 트리거 문장은 그대로 두고 구조화 필드를 함께 낸다.
3. `prism_autotrader.py::_conditional_entry_plan`과 진입 게이트가 필드를 판정한다. `close_confirm`이면 직전 정규장 종가가 수준을 넘은 뒤 세션부터, `retest_next_session`이면 그다음 세션부터, `no_open_buy`면 개장 후 30분 이내 진입 금지, `volume_confirm`이면 확인 세션 거래량이 20일 평균 이상. 판정에 필요한 자료가 없으면 진입하지 않는다(fail-closed).
4. 종목 판단이 `NONE/watch_only`인데 후보 단계에서 `STARTER_IF_TRIGGERED`로 바뀌는 경로(`portfolio/candidates.py`의 RULE+DEEP 부근)를 찾아, 의도된 승격이면 근거 필드를 남기고 아니면 차단한다. 어느 쪽인지 PR 본문에 근거와 함께 쓴다.
5. 일봉 대체 진입이 15:29에 당일 종가를 쓰는 재현 근사(`minute_replay.py`의 DAILY_FALLBACK 경로)를 직전 확정 가격으로 바꾸거나 근사 체결로 분리 집계한다.
6. 테스트: 003230 사례를 합성 입력으로 고정(진입 0건), 각 조건의 경계, 필드 없는 구 보고서는 현행과 동일, 자료 결측 시 미진입.

완료 기준: 위 회귀 통과. 구조화 필드가 없는 기존 보고서의 재현 결과가 바이트 단위로 같다. 이 변경은 진입 규칙을 바꾸므로 PR 본문에 "정책 변경, 머지 후 시즌 재시작 필요"를 명시한다.

### R4 — 순위 점수와 주간 신호 집계

1. 판단 스키마에 필수 `conviction_score`(0~100 정수)를 추가하고 포트폴리오 매니저 프롬프트가 "오늘 분석한 후보들 사이의 상대 확신"으로 채우게 한다. 누락 시 검증 실패가 아니라 `null`로 받고 집계에서 제외(구 원장 호환).
2. `tradingagents/eval/signal_rank_audit.py` 신설: 실행별 순위 IC(스피어만), 상·하위 20% 5·20거래일 수익 차, **같은 날 같은 섹터 무작위 종목 대비 백분위**(시드 고정 100회), 시장 베타를 뺀 잔차 수익. C1 `signal_alpha_audit`의 세션·가격·부트스트랩 함수를 재사용한다.
3. 감사 대상을 `HOLD + WAIT + STARTER/ADD` 조건부 신호층으로 넓힌 집계를 별도 표로 낸다(지금 C1은 BUY/OW만 본다).
4. 출력 `signal_rank.json`, `signal_rank.ko.md`. 표본 30 미만 칸은 `INSUFFICIENT`.
5. 테스트: 점수와 수익이 완전 상관·무상관·역상관인 합성 입력, 동점, 섹터 종목 1개뿐인 날, 미래 가격 무영향, 시드 재현.

완료 기준: 테스트 통과, 문서 `Docs/signal_rank_audit_ko.md`.

### R11 — 원장 백업과 경보 등록 상태

1. `tools/backup_ledgers.ps1`: `autotrader.sqlite`, `enabled.json`, `policy-history.json`을 SQLite 온라인 백업(`.backup`)으로 지정 폴더에 날짜별 사본, 30일 보관. 원본은 읽기만.
2. `automation_health`가 경보·수집·백업 예약 작업의 등록 여부와 마지막 실행 결과를 `health/status.json`에 넣고, 미등록이면 경보한다.
3. `Docs/pc_outage_runbook_ko.md`: PC가 꺼졌을 때 열린 포지션 처리 절차(shadow는 영향 없음, 실계좌 단계에서는 증권사 서버 측 손절 주문 병행 필요).

완료 기준: 스크립트·테스트·문서. 설치는 하지 않는다.

### R12 — 정책 이력의 모델 식별자와 판단 일치율

1. `policy_history`의 해시 입력과 기록에 분석 모델 식별자(`quick/deep/judge/writer_model`)를 포함한다. 모델만 바뀌어도 정책 변경으로 잡히게. 기존 이력 파일은 그대로 읽힌다(모델 항목 없음 = 미확인).
2. `tradingagents/eval/decision_consistency.py`: 같은 입력 묶음으로 만든 판단 N회분을 받아 등급·진입 행동·순위 상위 5개의 일치율을 계산한다. **LLM 호출은 하지 않는다**(입력은 이미 만든 판단 파일).
3. 테스트: 완전 일치, 완전 불일치, 일부 누락.

완료 기준: 테스트 통과, `Docs/autotrading_readiness_ko.md`의 정책 변경 근거 절 갱신.

### 2.9 마무리 보고

모든 작업이 PR 생성 또는 BLOCKED가 되면 한 번에 보고한다: 작업별 상태·PR 번호·모델·코덱스 토큰, BLOCKED 이유, 하지 않은 것(주문 경로, 운영 설정, 예약 작업 등록).

## 3. 소유자가 2차 전에 정할 것

1. L1 레인 세부 값(거래당 위험 0.5%, 2×ATR, 추격 +1%)과 주 가설. 사전등록 뒤에는 못 바꾼다.
2. 위성 자본 상한 금액.
3. GitHub Actions가 멈춘 원인 확인(머지 기준은 2026-12-08에 로컬 전체 테스트 통과로 정함).

## 출처

- [GPT-6.2 Sol vs Astra in Codex 비용 비교](https://bestagent.dev/gpt-6-2-sol-vs-astra-codex-cost-tested-2026)
- [OpenAI upgrades ChatGPT and Codex with new GPT-6.2 Astra and Sol models](https://9to5mac.com/2026/11/17/openai-upgrades-chatgpt-and-codex-with-new-gpt-6-2-astra-and-sol-models)
