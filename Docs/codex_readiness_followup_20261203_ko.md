# Codex 후속 작업 지시서: 자동매매 준비도 관문 (2026-12-03)

이 문서는 [실전 투자 수익성·자동매매 준비도 심층 리뷰](https://claude.ai/code/artifact/b16cb513-7edc-4f0d-a123-e08432e9a43b)(2026-12-02)의 후속 작업 중, 같은 날 진행 중인 [Codex 검증 스프린트](codex_validation_sprint_20261203_ko.md)(C1~C6)와 겹치지 않는 것만 담은 지시서다. 읽는 에이전트는 **오케스트레이터**이며 F1~F3을 수행하고 검수·머지한다.

리뷰의 결론: 실행 계층은 확실히 음수(KR PF 0.27, US 0.20), 한국 재현이 지수를 이긴 것은 평균 투자 비중 5.1%의 착시(같은 비중의 지수 약 -1.1% 대비 -5.3%p), 추천 신호의 예측력은 미확인. 자동매매 전에 관문 0~4를 순서대로 통과해야 한다. 이 지시서는 그 **관문을 코드로 판정하는 도구**를 만든다. 수익 전략 자체(손절·보유 기간·청산)는 스프린트 C5가 맡으므로 여기서 다루지 않는다.

## 0. 운영 규칙

### 0.1 스프린트와의 경계 (가장 중요)

- 같은 PC에서 검증 스프린트가 `C:\Projects\TradingAgents` 작업 트리로 진행 중이다. **그 작업 트리를 건드리지 않는다.** 이 작업은 별도 worktree(예: `git worktree add C:\Projects\TradingAgents-followup -b codex/F1-promotion-gate origin/main`)에서만 한다. 작업마다 worktree 하나.
- 스프린트가 고치는 파일은 수정하지 않는다: `tradingagents/execution/autotrader_replay.py`, `tradingagents/execution/lane_comparison.py`, `tradingagents/execution/prism_autotrader.py`, `tradingagents/execution/rules_signal.py`, `tradingagents/eval/*`, `tradingagents/dataflows/minute_store.py`, `tradingagents/portfolio/kis.py`. 읽기는 자유.
- 스프린트 산출물(C1 `signal_alpha.json`, C3 minute 재생 결과)은 **있으면 읽고, 없으면 `NOT_AVAILABLE`로 표시**한다. 그 모듈을 import하지 말고 JSON 계약(아래)만 소비한다. 스프린트가 아직 안 끝났어도 이 작업은 완료할 수 있어야 한다.
- 진행 기록은 공유 Git 디렉터리(`git rev-parse --git-common-dir`, 보통 `C:\Projects\TradingAgents\.git\`)의 `codex_readiness_followup_progress.md`(커밋하지 않음)에 둔다. 연결된 worktree에서는 `.git`이 디렉터리가 아니라 파일이므로 `.git/…` 경로로 쓰면 실패한다. 형식은 `TODO / RUNNING / PR #n / MERGED / BLOCKED(이유)`로 남긴다. 재개 시 먼저 읽는다.

### 0.2 사용 한도 보호

한국 예약 분석과 같은 Codex 한도를 쓴다. **KST 03:50~07:35 사이에는 새 하위 에이전트·새 작업을 시작하지 않는다.** 진행 중인 것은 체크포인트를 남기고 멈춘다.

### 0.3 절대 규칙 (하위 에이전트에게 그대로 전달)

- 실계좌·VTS 주문 경로, `autotrader/enabled.json`, HALT 파일, 예약 작업, GitHub Actions 일정, 운영 원장 DB(`H:\TradingAgentsRuntime\...`)를 바꾸지 않는다. 원장 DB는 읽기 전용으로 열거나(`mode=ro`) 임시 복사본을 읽는다. G: 아카이브도 읽기 전용.
- 새 판정 도구는 **아무것도 허가하지 않는다.** 결과는 보고서뿐이며 어떤 결과도 `live_orders_confirmed`나 모드를 바꾸지 않는다.
- 외부 API 호출 없는 합성 픽스처 테스트로 검증한다. 기존 테스트를 깨지 않는다. 결과 파일에 `code_revision`(git HEAD + dirty), 입력 해시, 기준값을 남긴다.
- 문서는 한국어로 `Docs/`에. 수치를 수익성 근거로 과장하지 않는다.

### 0.4 브랜치·PR·머지

작업마다 브랜치 `codex/F<n>-<이름>` 하나, PR 하나(`nornen0202/TradingAgents` 대상). **CI가 통과하면 사용자에게 묻지 않고 바로 머지한다**(프로젝트 규칙). 같은 실패 3회면 BLOCKED. 머지 직전 main을 다시 받아 충돌 해결 후 테스트 재실행.

### 0.5 순서

| 단계 | 작업 | 병렬 |
|---|---|---|
| 1 | F1 승격 관문 강화, F3 실계좌 위험 한도 평가기 | 2개 병렬 |
| 2 | F2 준비도 보고서(관문 0~4) + shadow↔재현 대사 | F1 머지 후 |
| 3 | 마무리 보고 | - |

---

## F1 — 승격 관문 강화 (`satellite_promotion.py`)

**목적:** 하락장에서 현금만 들고 있어도 통과하는 구멍을 막는다. 지금은 노출 보정 *낙폭*만 보고 노출 보정 *수익*은 보지 않는다.

1. `PromotionCriteria`에 추가(기존 criteria 파일은 그대로 로드되어야 함):
   - `require_exposure_adjusted_excess: bool = True` — 레인 순수익률 − (평균 투자 비중 × 지수 수익률) > `min_exposure_adjusted_excess_pct`(기본 0.0). 평균 투자 비중이 없으면 이 조건은 `UNKNOWN` 차단 사유.
   - `min_closed_trades` 기본값 20 → 40.
   - `max_stop_exit_share_pct: float | None = 60.0` — 청산 사유가 손절인 비율 상한. 청산 사유가 없으면 `UNKNOWN` 차단.
   - `required_signal_verdict: str | None = "PASS"` — 입력으로 받은 신호 감사 판정(아래 계약)이 이 값이 아니면 차단. 판정 입력이 없으면 `SIGNAL_AUDIT_NOT_AVAILABLE` 차단.
2. 신호 감사 입력 계약(스프린트 C1 출력, import 금지): JSON 경로를 받아 `market`과 판정 필드를 읽는다. 필드 이름이 C1 머지 시점에 다르면 C1의 실제 출력에 맞추되, 못 찾으면 `SIGNAL_AUDIT_UNREADABLE`로 차단(통과로 간주하지 않음).
3. 차단 사유마다 코드·메시지·실제값·기준값을 남긴다. 기존 사유 코드와 스키마 버전 처리(`v1` 유지 또는 `v2`로 올리고 이전 읽기 호환)를 문서화한다.
4. 테스트: 하락장 현금 레인(지수 -20%, 노출 5%, 레인 -2%)이 차단됨, 노출 보정 초과 양수·PF·거래 수 충족 레인이 통과(신호 판정 PASS 입력 시), 손절 비율 61% 차단, 신호 판정 없음/읽기 불가 차단, NaN 차단 유지, 옛 criteria 파일 로드.
5. `Docs/benchmark_lanes_promotion_ko.md`의 관문 설명 갱신.

**완료 기준:** 테스트 통과, 기존 테스트 통과, 문서 갱신. `lane_comparison.py`는 수정하지 않는다(시그니처 호환 유지로 해결).

## F3 — 실계좌 위험 한도 평가기 (신규 `tradingagents/execution/live_guardrails.py`)

**목적:** 관문 4(소액 실계좌)의 한도를 미리 결정론적 코드로 고정한다. **주문 경로에 연결하지 않는다**(연결은 소유자 결정 후 별도 작업).

1. `LiveRiskLimits`(모든 금액·비율은 소유자 입력, 예시 값만 문서에): 위성 자본 상한(KRW/USD), 거래당 위험 상한(위성 자본 대비 %, 예시 0.5), 일일 손실 한도(예시 2%), 위성 낙폭 자동 정지(예시 -10%), 하루 신규 매수 건수(예시 3), 허용 시장(예시 `["US"]`), 종목당 비중 상한. 기본값은 "설정 안 됨 → 모든 신규 매수 차단".
2. `evaluate_new_entry(limits, account_state, proposal) -> GuardrailDecision`: 수량 × (진입가 − 손절가)로 거래 위험을 계산해 상한 초과 시 차단 또는 허용 수량으로 축소안 제시. 위험 축소 매도는 **어떤 한도로도 막지 않는다**(AGENTS.md 규칙).
3. `evaluate_kill_switch(limits, equity_curve) -> KillDecision`: 일일 손실·위성 낙폭 한도 도달 시 `HALT_TO_SHADOW` 권고와 근거.
4. 테스트: 설정 없음 → 매수 차단·매도 허용, 위험 초과 축소, 일일 손실 도달, 낙폭 정지, 비허용 시장, 수량 0 처리, 소수점·통화 경계.
5. `Docs/live_guardrails_ko.md`: 각 한도의 의미, 리뷰가 제안한 출발점, 연결 전 필요한 소유자 결정 목록.

**완료 기준:** 테스트 통과, 어떤 실행 모듈도 이 파일을 import하지 않음(테스트로 고정).

## F2 — 자동매매 준비도 보고서 (신규 `tradingagents/execution/autotrading_readiness.py`, F1 머지 후)

**목적:** 관문 0~4의 현재 상태를 시장별로 한 화면에 낸다. 사용자가 "지금 어디까지 왔나"를 매번 사람 분석 없이 확인하게 한다.

CLI: `python -m tradingagents.execution.autotrading_readiness --market KR|US --archive DIR --runtime DIR --as-of ISO --output-dir DIR [--replay PATH ...] [--signal-audit PATH] [--criteria PATH]`

1. 관문 0 측정 신뢰: (a) 재현 결과의 `evidence_class`가 분봉 기반인지(C3 결과가 있으면), 분봉 커버리지 ≥ 80% (b) **shadow↔재현 대사**: 같은 기간 shadow 원장 청산과 재현 청산을 (종목, 진입 세션 날짜)로 짝지어 일치율, 미일치 목록, 기간 손익 차이(%p)를 계산. 기준 일치율 ≥ 90%, 월 손익 차이 ≤ 0.5%p. (c) 재현 `experiment_manifest.code_revision`과 정책 해시 존재.
2. 관문 1 신호 우위: 신호 감사 JSON 판정 그대로 표시(PASS/FAIL/INCONCLUSIVE/NOT_AVAILABLE).
3. 관문 2 전진 shadow: shadow 원장(읽기 전용)에서 현재 시즌(`season_started_at`) 이후 세션 수, 청산 수, 순수익, 노출 보정 초과수익, PF, MDD, 손절 비율을 계산하고 F1 `evaluate_satellite_promotion`으로 판정. 정책 해시가 시즌 중 바뀌었으면 마지막 변경일부터 다시 센다. 63세션 도달 예상일(거래소 달력)을 표시.
4. 관문 3 VTS: 기존 `archive/paper/kis-roundtrip-validation.json` 등 VTS 기록이 있으면 왕복 수, 미해결 UNKNOWN 수, 대사 상태를 읽고 없으면 `NOT_STARTED`.
5. 관문 4 실계좌: F3 한도 설정 존재 여부만 표시(`LIMITS_NOT_SET` 기본).
6. 출력: `readiness.json`(관문별 PASS/FAIL/UNKNOWN/NOT_AVAILABLE, 기준값, 실제값, 근거 파일 해시), `readiness.ko.md`(초보자도 읽을 수 있는 한 쪽 요약 + 다음에 할 일). 앞 관문이 PASS가 아니면 뒤 관문은 계산은 하되 전체 판정은 `BLOCKED_BY_GATE_<n>`.
7. 테스트(합성 원장 SQLite + 합성 재현 JSON): 대사 일치/불일치, 시즌 중 정책 변경 시 재계산, 신호 감사 없음, 원장 읽기 전용(쓰기 시도 없음), 하락장 현금 레인이 관문 2 FAIL.
8. `Docs/autotrading_readiness_ko.md`: PowerShell 실행 예시(G:·H: 읽기 전용, 출력은 `G:\TradingAgentsData\research\readiness-<날짜>`), 관문 기준표, 해석 한계.

**완료 기준:** 테스트 통과, 문서 존재, 실제 원장 파일을 연 적이 있다면 읽기 전용임을 테스트로 확인.

## 3. 마무리 보고

모든 작업이 MERGED 또는 BLOCKED가 되면 한 번에 보고한다: 작업별 상태·PR 번호, BLOCKED 이유, 사용자가 PC에서 실행할 읽기 전용 명령(F2 KR·US)과 출력 폴더, 하지 않은 것(주문 경로 연결, 운영 정책 변경, 예약 작업).
