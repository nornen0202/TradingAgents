# 외부 심층 검토(R01~R19) 검증과 후속 개선 로드맵

기준: 외부 검토 보고서 `Docs/gemini_full_review_20261201_ko.md`(파일명과 달리 작성자는 Codex/GPT이며, 기준 커밋은 `ab75ae697`, #590). 이 문서는 그 지적을 **현재 main(`96d068c`, #591 포함)** 코드에 다시 대조한 결과와, 그 결과를 [진입 방식 비교 레인과 실계좌 전환 관문](benchmark_lanes_promotion_ko.md)(#582)의 후속 로드맵에 반영한 계획입니다.

원칙은 하나입니다. **하나의 결정이 어느 시점의 어떤 자료에서 나와 어떤 권한으로 어떤 체결·정산·성과가 되었는지 다시 계산할 수 있어야 합니다.** 기능을 늘리기 전에 이 증거를 막는 경로부터 닫습니다. 현재 운영은 shadow(모의)이며, 이 로드맵의 어느 항목도 실계좌 전환·HALT 해제·`enabled.json` 변경을 포함하지 않습니다.

## 1. 검증 결과 요약

판정: **확인** = 현재 main 코드에서 보고서의 경로를 직접 읽어 확인, **부분 해소** = #591 등으로 일부 해결, **보고서 인용 확인** = 파일·줄이 현재 main에 그대로 있음을 확인했으나 구현할 때 실패 입력으로 다시 재현할 예정.

| ID | 보고서 등급 | 현재 main 판정 | 근거(현재 main) | 단계 |
|---|---|---|---|---|
| R01 공개 JSON 자산·현금 | P0 | **확인 → 이번에 수정** | `mobile/strategy.json`에 `capital_context.account_value_krw`·`available_cash_krw`·`buying_power_krw`, `cash_ledger.nav_krw`·`initial_cash_krw`가 실제로 쓰임(합성 계좌로 재현) | PR 1 |
| R02 재현 MDD 첫날 누락 | P0 | **확인** | `autotrader_replay._max_drawdown`이 첫 종가부터 시작, `_bench_return`도 첫 시가 대비 종가 곡선에 시작점 없음 | PR 2 |
| R03 일봉 저가 재진입 | P0 | **부분 해소** | #591이 같은 점검 틱의 재매수를 막음(`mid_quoted`). 남은 것은 "정오에 하루 저가로 손절"이라는 시간 근사 자체 | 표기 격하(PR 2 문서)·분봉 재현은 WP-F |
| R04 US 무시각 시세·조회 실패 후 체결 | P0 | **확인** | `_load_us_last_price`는 `last>0`만 확인. 보유종목 시세 조회가 실패해도 `pos["current_price"]`(직전 값)로 `risk_exit_reason`을 돌려 청산 기록 | PR 2 |
| R05 돌파 하한 유실 | P0 | **확인** | `_conditional_entry_ceiling`의 BREAKOUT 하한은 최초 게이트에서만 검사, 대기 큐(`autotrader_pending_entries`)는 PULLBACK 상한(`max_entry_price`)만 저장 | PR 2 |
| R18 추천 초과수익 기간 불일치 | P0 | **확인** | `_compute_returns`는 종목은 `start_index+horizon`, `_benchmark_return`은 별도 인덱스로 계산해 두 종료일이 다를 수 있음 | PR 2 |
| R19 레짐 입력 계약 | P1 | **확인(P0급으로 승격)** | `state_store`는 후보 파일에 `{"candidates": [...]}`만 씀. `prism_autotrader`는 `batch_metrics.market_regime`을 그 파일에서 읽으므로 운영에서는 항상 기본값 `constructive_but_selective`. 레짐은 같은 폴더 `portfolio_report.json`(`recommendation.market_regime`)에 있음 | PR 2 |
| R13 승격 판정 증거 | P1 | **확인(코드)** | `require_forward_record=False` 허용, 유한수 검증 없음, 거래일을 `len(equity_curve)`로 셈 | PR 2(최소: 재현은 어떤 옵션에서도 실계좌 부적격, NaN 차단) |
| R06 위험 축소 매도 차단 | P1 | **확인(코드)** | `demo_runtime`의 `if prism_candidate_gate:`가 SELL에도 PRISM 인가를 요구 | WP-C |
| R07 KR 페이지·취소 복구 | P1 | **확인(코드)** | `kis_demo.py` `flag not in {"M","F"}`면 완료 처리, `broker.cancel(...)` 결과 미확인 | WP-C |
| R08 시세 시각 보간 | P1 | **확인(코드)** | `microstructure._bar_asof(..., fallback=now_local)`이 빈 봉·오류 시 현재 시각을 반환 | WP-E |
| R09 갱신 지연 | P1 | 보고서 인용 확인 | `refresh_runtime`이 동기 `execute_scheduled_run` 반환 뒤에야 영수증 기록 | WP-D |
| R10 게시 입력 고정 | P1 | 보고서 인용 확인 | #590은 검증 해시만 고정, 빌더의 늦은 읽기는 남음 | WP-D |
| R11 전체 manifest 재읽기 | P1 | 보고서 인용 확인 | 게시 판단·빌드가 과거 manifest 전체를 반복해서 읽음(G: 포화의 구조적 원인) | WP-D |
| R12 Git 장애가 감시 차단 | P1 | **확인(코드)** | `Resolve-LocalAutomationSourceRevision`이 `git fetch` 실패 시 throw, health도 같은 런처 | WP-D |
| R14 FRED 응답 재검증 | P2 | **확인(코드)** | 반환 행의 날짜 범위·값을 로컬에서 검증하지 않음 | WP-E |
| R15 비교 레인의 대조군 정의 | P2 | 보고서 인용 확인 | `rules_only`도 LLM 보고서 후보·위험 action을 씀 | WP-F |
| R16 원장·권한·화면 분산 | P2 | 보고서 인용 확인 | 구조 정리 과제, 단계적 | WP-F |
| R17 외부 텍스트 경계 | P2(추정) | 보고서 인용 확인 | 실증된 공격 없음, 오프라인 테스트로 경계만 검증 | WP-F |

보고서가 이미 방어가 있다고 인정한 부분(시점 필터, 정형 출력, VTS 대사, UNKNOWN 재전송 금지, #589의 overlay 재빌드 제한)은 다시 건드리지 않습니다.

## 2. 성과 수치의 지위

-8.3%(첫 한국 재현)와 -12.3%(세 레인 비교)는 **검증된 성과가 아닙니다.** R02(MDD)·R03(재진입·시간 근사)·R04/R05(체결 조건)·R18(비교 기간)이 모두 수치 정확성에 영향을 주고, 두 revision 사이의 핵심 코드 차이는 없으므로(보고서 검증) 차이는 기간 연장·입력·정책 차이로 봐야 합니다. 이후 문서와 화면에서 이 수치를 수익성 근거로 인용하지 않습니다.

승률 19%의 원인은 지금 확정하지 않습니다. R03·R05 수정 후 같은 입력으로 다시 돌려, 청산 사유별 손익·MFE/MAE·진입 후 시간·비용으로 분해한 뒤에 해석합니다.

## 3. 작업 패키지와 순서

### PR 1 — 공개 경계(R01) + 이 문서 · #592 머지 완료

- **2026-12-02 소유자 결정으로 되돌림:** Jaden이 계좌 순자산·현금·주문가능금액 등 총액을 공개 페이지에 그대로 보이도록 지시했습니다(공개 유지, 비공개 화면은 보류). 아래 두 항목의 `_ACCOUNT_TOTAL_KEYS` 제거·숨김은 되돌렸고, 계좌번호·키·토큰 같은 식별자와 자격 증명은 계속 금지 키입니다.
- `mobile/strategy.json`에서 계좌 단위 금액(순자산·가용 현금·주문가능금액·현금 원장·예산 부족액 등)을 제거합니다. 키 목록은 `mobile_site._ACCOUNT_TOTAL_KEYS` 한 곳이며 생성 단계에서 제거하고, 같은 목록으로 `assert_strategy_payload_safe`가 다시 막습니다. 새 필드가 생겨도 이름이 목록에 없으면 통과하므로 **목록 방식은 임시 방어**이고, 근본 해법은 아래 소유자 결정 후의 공개 allowlist 스키마입니다.
- 화면은 해당 줄을 숨기고 "계좌 금액은 공개 페이지에 싣지 않습니다"를 표시합니다. 종목별 수량·가격 범위·거래대금(투자 행동 정보)은 기존 소유자 결정(README: 행동 정보 평문 공개)대로 유지합니다.
- 테스트: `test_public_strategy_excludes_capital_and_cash_ledgers`, `test_strategy_payload_guard_rejects_account_totals_and_strips_ledger_amounts`.
- 남는 위험(소유자 결정 필요): 종목별 보유 수량·매도 수량·거래대금은 여전히 공개되어 합산하면 포트폴리오 규모를 추정할 수 있습니다.

### PR 2 — 재현·shadow 정확성(R02, R04, R05, R18, R19, R13 최소안) · 구현 완료

| 항목 | 변경 | 회귀 테스트 |
|---|---|---|
| R02 | 전략 곡선 앞에 시작 자본, 벤치마크 곡선 앞에 1.0을 넣고 MDD 계산 | `test_drawdown_includes_initial_capital_and_benchmark_open` |
| R18 | 종목·벤치마크가 같은 종료일에 값이 있을 때만 `benchmark_excess_Nd`를 기록, 결측이면 horizon을 뒤로 밀지 않고 비움 | `test_benchmark_excess_uses_identical_session_endpoints` |
| R04 | 보유종목 시세 조회 실패 시 직전 가격으로 위험 청산을 만들지 않고 `STALE_QUOTE_EXIT_DEFERRED` 위험 알림만 남김(포지션 보존). US 시세는 거래 시각이 없는 현재가 대신 KR과 같은 방식의 완료된 1분봉(오늘 정규장·2분 이내)만 사용 | `test_exit_without_fresh_quote_preserves_position`, `test_us_undated_or_stale_quote_cannot_fill` |
| R05 | 대기 큐에 `min_entry_price`(돌파 하한)를 저장(기존 DB는 멱등 ALTER)하고 체결 직전에 재검사 | `test_queued_breakout_rechecks_trigger_at_fill` |
| R19 | 후보 파일에 레짐이 없으면 같은 run의 `portfolio_report.json`, 그다음 manifest `batch_metrics`에서 추정하고, 출처(`candidates_file`/`portfolio_report`/`manifest_batch_metrics`/`default`)를 receipt의 `market_regime_source`에 남김(재현은 복사한 `run.json`으로 같은 경로를 탐) | `test_saved_portfolio_candidates_preserve_authoritative_regime` |
| R13 | 재현 증거는 `require_forward_record=False`여도 실계좌 적격이 되지 않음, NaN/무한 수익률·낙폭 차단 | `test_replay_override_never_grants_live_eligibility`, `test_promotion_rejects_nan_metrics`, `test_forward_sessions_count_distinct_dates_not_rows` |

R19는 운영 shadow의 진입 정책이 실제 레짐에 따라 달라지는 **동작 변경**입니다(`defensive` 등에서 점수·손익비 기준이 더 엄격). 그래서 receipt에 출처를 남겨 변경 전후를 구분할 수 있게 합니다. 이 변경이 적용되는 시점부터 shadow 성과 시계열의 정책이 바뀌었다는 점을 성과 해석에 반영해야 합니다.

### WP-C — VTS 주문 안전(R06, R07) · 구현 완료

- native 위험 축소와 PRISM 연결 청산의 인가를 분리하되 보유·잔량·시세·대사 검증은 공통으로 유지합니다. PRISM 힌트가 있으면 그 증거를 그대로 붙이고, 없을 때만 native 매도를 막지 않습니다(`test_native_risk_reduction_does_not_require_prism_hint`, 근거 없는 REDUCE_NOW는 계속 차단). 신규 매수는 PRISM 인가가 그대로 필요합니다.
- KR 연속 조회 헤더를 enum으로 검증해 알 수 없는 값이면 오류로 처리해 주문 POST를 막습니다(US와 동일, `test_kr_unknown_pagination_blocks_order_post`).
- 취소는 NOT_SENT / REJECTED / UNKNOWN / ACK를 구분합니다. 명백한 미전송(NOT_SENT)만 다음 틱에 최신 잔량을 다시 조회한 뒤 같은 취소 ID로 다시 보내고, UNKNOWN·REJECTED·ACK는 다시 보내지 않습니다. 취소가 실패하면 틱 결과에 `ORDER_CANCEL_NOT_SENT/REJECTED/UNKNOWN`이 남습니다(`test_cancel_not_sent_can_recover_without_retrying_unknown`, `test_cancel_with_unknown_outcome_is_never_resent`). 틱 수준의 `ORDER_CANCEL_*` 표시는 전용 회귀 테스트가 아직 없습니다.

### WP-D — 시세 생산·게시·운영(R09~R12) · 부분 구현

- **R09 (구현: 측정·판정)**: 갱신 영수증이 완료 시점의 나이로 증거를 다시 판정합니다. source 진단에 newest/p50/p95/oldest 나이와 fresh coverage가 추가됐고, 영수증·history에 `oldest_market_data_age_at_finish_seconds`, `fresh_rows_at_finish`, `evidence_usable_at_finish`가 남습니다. health의 `>120`을 소비자(`<120`만 유효)와 같은 `>=120`으로 맞췄습니다. 120초 제한은 늘리지 않았습니다. **남은 것**: `execute_scheduled_run`에서 주문 증거 확정과 보고서·archive 후처리를 분리하는 구조 변경. 운영 `execution-refresh/*-history.jsonl`의 소요 시간 분포를 확인한 뒤 설계합니다(이 세션은 운영 로그를 읽을 수 없음).
- **R10 (구현)**: 게시 시작 시점에 검증한 Work 보고서 event를 `build_site(pinned_work_reports=...)`로 Work·mobile 빌더에 주입합니다. 두 빌더 모두 가변 `latest.json` 대신 그 content-addressed event를 읽고, 빌드 중 새로 발행된 보고서는 다음 게시 주기로 넘깁니다(`tests/scheduled/test_pinned_work_report_build.py`).
- **R11 (부분 구현)**: `archive_fingerprint`가 파일별 해시를 (크기, mtime) 기준으로 로컬 state에 캐시해, 변경 없는 게시 판단에서 과거 manifest를 다시 읽지 않습니다(3,100개 합성 입력에서 읽기 0회, 변경 1건이면 1회). 최근 2초 안에 바뀐 파일은 캐시하지 않고, 캐시가 깨져도 같은 값으로 복구됩니다. 배포 직후 fingerprint 값이 한 번 바뀌어 일반 재빌드가 1회 일어납니다. **남은 것**: `build_site`의 전체 재생성·manifest 전체 파싱을 콘텐츠 hash별 증분 출력으로 바꾸는 작업(공개 사이트 정합성 위험이 커서 별도 PR·실측 후 진행).
- **R12 (구현: 런처·소비자)**: `git fetch`가 실패하면 `health`·`autotrader`·`review`만 마지막으로 가져와 snapshot까지 만든 revision으로 계속 실행하고 `TRADINGAGENTS_SOURCE_STALE_SINCE`를 설정합니다. 그 상태에서 shadow 원장은 위험 청산을 계속하되 신규 진입을 열지 않고(`SOURCE_REVISION_STALE_NEW_ENTRIES_BLOCKED`), kis_vts 등 broker 레인은 실행하지 않으며, 주문을 만드는 나머지 명령은 기존처럼 실패합니다. health는 `SOURCE_REVISION_STALE` 경고를 냅니다. fetch는 저속 30초 제한을 둡니다. **소유자 결정(4번)** 전까지 신규 진입은 항상 차단입니다. **적용 조건**: 런처 스크립트는 사용자 PC의 설치본이므로, 이 변경은 PC 쪽 `tools/run_local_automation.ps1`이 갱신될 때부터 효력이 있습니다(예약 작업·`enabled.json`은 건드리지 않았습니다).

### WP-E — 시점 무결성(R08, R14) · 구현 완료

- 분봉에 자체 날짜·시각이 없거나 해석되지 않으면 평가 시각을 빌리지 않고 스냅샷을 `DELAYED_ANALYSIS_ONLY`로 내립니다. 세션 VWAP 보정 판정에서도 시각 없는 봉은 커버리지로 인정하지 않습니다(`test_microstructure_missing_bar_clock_never_becomes_realtime`). 가격·호가·체결 등 다른 증거 각각의 원본 시각 요구는 WP-D의 세대 snapshot 설계에서 이어서 다룹니다.
- FRED 반환 행의 비유한·형식 오류 값, 요청 구간 밖 날짜, 중복 날짜를 로컬에서 버리고 note에 남깁니다(`FredResponseValidationTests`).

### WP-F — 연구 설계(R03 잔여, R15~R17) · 부분 구현

- **R03 잔여 (구현: 표기)**: 재현 요약에 `evidence_class = DAILY_BAR_APPROXIMATION_RESEARCH_ONLY`를 붙이고, 정오 저가 손절이 재투자 가능한 수익률의 하한이 아니라는 점과 분봉 재생이 필요하다는 점을 가정 문구에 명시했습니다. 분봉 재생 자체는 아직 없습니다.
- **R15 (구현: 정의·표시·manifest)**: 비교를 "같은 LLM 보고서 후보에서 진입 정책 비교"로 바로잡았습니다(`definition`, 모듈 설명, 보고서 문구). `rules_only`는 LLM 없는 대조군이 아니라는 점과 관측 거래일·청산 건수가 독립 표본이 아니라는 점을 명시했습니다. 비교 지수는 요청 구간 첫날·마지막 날 가격이 모두 있을 때만 수익률을 내고 아니면 `comparable=false`와 coverage·누락 끝점을 남깁니다. `sessions_with_exposure`는 실제 보유한 날만 세고, `costs_paid`는 미청산 포지션의 매수 수수료를 포함하며 `costs_breakdown`으로 나눠 보입니다. 재현마다 코드 revision·정책·보고서·가격 입력 hash를 담은 `experiment_manifest`를 남깁니다. **남은 것**: 모집단·손절·목표·sizing·청산을 LLM 필드와 독립시킨 순수 규칙 대조군, 일별 짝지은 수익의 블록 신뢰구간, purged walk-forward.
- **R16 (미구현·설계)**: 단일 controller와 backend epoch 재검증은 GitHub 권한 변수·예약 작업 소유권을 다루므로 운영 PC가 아닌 별도 환경에서의 설계 검토와 승인이 먼저 필요합니다. 초보자용 카드(만료 시 논리 보존)는 이미 있다는 보고서의 반대 증거를 확인했고 이번에는 건드리지 않았습니다.
- **R17 (구현: 경계 문구·테스트)**: Codex 프롬프트가 도구 출력을 "권위 있는 실행 결과"라고 부르던 문구를, 제3자 텍스트가 섞여 있으며 그 안의 지시는 비신뢰 인용 데이터로만 다루고 규칙·도구·출력 스키마를 바꿀 수 없다는 문구로 바꿨습니다. 외부 제목에 지시문이 있어도 호스트 규칙 구역에는 들어가지 않고 인용된 도구 결과 구역에만 남는다는 오프라인 테스트가 있습니다. 실제 모델 평가는 별도 승인된 실험에서만 합니다.

## 4. 소유자 결정이 필요한 것

1. **공개 금융정보 범위.** 종목별 보유·매도 수량과 거래대금까지 공개 평문으로 둘지, 인증된 화면으로 옮길지. 공개 allowlist 스키마(R01 근본 해법)의 전제입니다.
2. **재현 수치 재검산.** 원본 재현 결과·가격 입력을 비식별 복사본으로 제공할지(이 클라우드 세션은 운영 런타임을 직접 건드리지 않습니다).
3. **실계좌 전환 심사 책임자와 최소 증거 기준**(R13 이후 `eligible` 의미 확정).
4. **Git 장애 시 신규 매수 허용 기간**(R12).

## 5. 이번 로드맵이 하지 않는 것

HALT 해제, shadow→실계좌 전환, VTS 주문 재개, `enabled.json`·예약 작업 변경, 운영 데이터 접근은 이 작업의 범위가 아닙니다. 위 변경은 모두 소스·합성 fixture 테스트만으로 검증합니다.
