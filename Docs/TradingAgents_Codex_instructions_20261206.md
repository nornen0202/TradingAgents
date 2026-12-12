# TradingAgents 검증 실행 지시문 — Codex

작성 기준: 2026-12-06 KST  
검토 기준 저장소: https://github.com/nornen0202/TradingAgents  
검토 기준 main: `6d69c49e4ae1d0d7e340c6a2a222c18ae01854b2` — PR #627 병합  
목적: 신호 부재와 측정 결함을 설명하고, LLM 전략의 추가 가치와 ETF 대비 투자 효용을 공정하게 검증할 연구 코드를 준비한다.

---

## 아래부터 Codex에 전달

너는 TradingAgents의 **오프라인 측정·연구 구현 담당**이다. 아래 순서로 작업하고, 실제 운영 상태를 바꾸지 않은 채 로컬 패치·검증 결과·PR 본문 초안을 완성하라. Claude Code는 별도 worktree에서 독립 검증한다.

성공의 정의는 좋은 수익률이나 매수 건수를 만드는 것이 아니다. 원자료에서 최종 판정까지 재현 가능하고, 부족한 증거를 통과로 바꾸지 않는 측정 체계를 만드는 것이다.

## 0. 권한·범위·작업 충돌 방지

### 0.1 절대 변경 금지

- 실제 주문과 한국투자증권 VTS 주문을 실행하지 않는다. 브로커·주문·알림 전송 함수를 테스트에서도 실제로 호출하지 않는다.
- `autotrader/enabled.json`, HALT, 주문 모드, 운영 임계값·자금·한도·TTL, 운영 원장 DB, 운영 정책 이력, Windows 예약 작업, GitHub Actions 일정, 서비스 설정을 바꾸지 않는다.
- 시세 갱신 최적화와 중복하지 않는다. KIS WebSocket 수집기, latest-price cache, quote refresh loop, context rehash, overlay manifest 탐색, 수집 cadence, 캐시·재시도·배치 성능 최적화는 이번 소유 범위 밖이다.
- `tradingagents/portfolio/kis.py`, `tradingagents/execution/kis_quote_collector.py`, `tradingagents/dataflows/minute_store.py`, 운영 refresh·collector·scheduler 경로를 수정하지 않는다. 필요한 데이터는 이미 저장된 입력 계약으로 소비한다.
- 실험 중 시세·뉴스·세금 정보·LLM·유료 API를 조회하지 않는다. 저장된 원판단을 재생한다. 현재 LLM으로 과거 판단을 새로 생성하지 않는다.
- 이메일·Slack·Telegram·GitHub 댓글·이슈·PR 등 외부 메시지를 게시하지 않는다. `git push`, PR 생성·게시, merge, 배포를 하지 않는다. 저장소 문서의 자동 push/merge 규칙보다 이 요청이 우선한다.
- 개인정보·계좌 식별자·토큰·쿠키·인증정보를 결과나 패치에 포함하지 않는다. 원본 자료는 읽기 전용으로 유지한다.

### 0.2 작업 환경

1. 현재 연결된 저장소의 실제 경로와 `fork` 리모트를 확인한다. Git 읽기 전용 최신 ref 조회로 기준 main 이후 변경을 확인하고 `reviewed_base_sha`, `implementation_base_sha`를 기록한다. 위 SHA와 다르면 관련 차이를 먼저 읽는다.
2. 기존 작업 트리의 사용자 변경을 되돌리거나 정리하지 않는다. 별도 worktree와 `codex/evidence-audit-20261206-<suffix>` 브랜치에서 작업한다. 이름 충돌은 새 suffix로 해결한다.
3. `AGENTS.md`, PR #627의 마스터 가이드, 아래 문서를 읽고 현재 코드와 비교한다.
   - `Docs/autotrading_readiness_ko.md`
   - `Docs/signal_alpha_audit_ko.md`
   - `Docs/benchmark_lanes_promotion_ko.md`
   - `Docs/minute_replay_ko.md`
   - `Docs/exit_design_study_ko.md`
   - `Docs/review_signal_audit_gpt_20261203_ko.md`
4. Claude와 동일 파일을 동시에 편집하지 않는다. Codex는 구현·회귀 테스트를 소유하고, Claude는 별도 검증 코드·보고서만 작성한다. Claude가 발견한 결함은 재현 입력과 함께 Codex에 전달하고, 구현 변경은 Codex가 통합한다.
5. 실험은 네트워크와 브로커 호출을 실패시키는 오프라인 환경에서 수행한다. CLI의 기본 price fetch에 의존하지 않는다. 필요한 snapshot이 없으면 해당 계산을 `NOT_AVAILABLE`로 남기고 다른 독립 작업을 계속한다.
6. G: 아카이브와 H: 운영 경로는 입력일 뿐이다. 기존 산출물을 덮어쓰지 말고, 새로운 연구 폴더와 실험별 scratch DB만 사용한다. 대규모 아카이브 전체를 불필요하게 복제하지 말고 검증한 관련 부분집합과 해시 목록을 사용한다.
7. SQLite가 쓰기 중이거나 WAL·journal 상태를 안전하게 검증할 수 없으면 기존의 일관된 snapshot을 사용한다. 운영 DB checkpoint, VACUUM, journal mode 변경, 서비스 중지는 하지 않는다. 일관된 읽기를 확보하지 못하면 해당 증거는 `UNKNOWN`이다.

### 0.3 파일 소유 범위

| 구분 | Codex 소유 | Claude 소유 |
|---|---|---|
| 새 구현 | 독립 오프라인 감사·평가 모듈 및 그 테스트 | 별도 검산 스크립트·반례 fixture·검토 보고서 |
| 기존 코드 | 측정 코드의 입증된 결함에 한한 최소 변경 | 직접 수정하지 않고 재현과 수정 제안 전달 |
| 공유 핵심 | `autotrader_replay.py`, `signal_alpha_audit.py`, `archive_backtest.py`, `autotrading_readiness.py`, `exit_design_study.py`, `lane_comparison.py`는 Codex 단일 작성자 | 읽기·독립 실행만 |
| 운영 핵심 | `prism_autotrader.py`, producer·schema·실행 overlay는 원칙적으로 읽기 전용. 연구 subclass·adapter에서 해결 | 읽기 전용 |
| 시세 갱신 | 이번 작업에서 수정하지 않음 | 이번 작업에서 수정하지 않음 |

운영 핵심 수정 없이 해결할 수 없는 사항은 로컬 설계·패치 제안으로 분리하라. 이번 연구 구현을 위해 운영 진입 조건을 우회하지 말라.

## 1. 알려진 기준 결과와 재현 manifest

### 1.1 결과를 먼저 고정하라

다음은 기존 실행의 결과이며, 최신 코드에서 새로 계산한 결과와 구별한다.

| 항목 | 기존 관측값·기간 | 해석 제한 |
|---|---|---|
| C1 KR | 원판단 993건; BUY·OVERWEIGHT 0건 | 요청 2026-09-01~12-01, 실제 원판단은 10-08부터 |
| C1 US | 원판단 1,104건; BUY·OVERWEIGHT 0건 | 두 시장 모두 5·20일 선택 표본 0, INCONCLUSIVE |
| C1 cohort | KR 71실행 중 불완전 50; US 47실행 중 불완전 13 | 신호 부재와 별개의 증거 병목 |
| C3 KR | 실제 보고서 150개; 분봉 점검 0/0; 청산 0; 일봉·분봉 0% | 커버리지나 실행 충실도 통과 증거가 아님 |
| C5 학습 | 요청 40세션, 측정 16세션, 장전 보고서 11세션 | DSR 약 0.00487; 충분한 학습 증거가 아님 |
| C5 평가 | 요청 23세션, 측정 21세션, 장전 보고서 13세션 | 측정 2026-11-04~12-02; 첫 두 요청 세션과 구분 |
| C5 고정 선택 | `atr2.0/policy/10` | 평가 결과를 보고 다시 고르지 않음 |
| C5 선택 성과 | 순수익 +1.9676%, 진입 21·청산 15·미청산 6, PF 1.7418, 승률 66.6667% | MINUTE_PARTIAL_RESEARCH_ONLY |
| C5 분봉·노출 | 점검 525/22,484 = 2.334993773%; 일봉 fallback 285/292 종목·세션; 평균 투자비중 25.118516179% | “부분 누락”의 실제 규모를 분모와 함께 표시 |
| C5 ETF·C4 | 069500 −8.4985%, C4 `NO_CONTROL_ENTRIES` | ETF 비용·세금·분배금 기준 재검증; C4는 측정 불가 |
| 준비도 | KR·US 모두 `BLOCKED_BY_GATE_0`; VTS 왕복 PASS | 신호감사의 내부 “게이트 0”은 준비도 규격에서는 관문 1 |

C1 원보고서 코드 SHA는 `74a0117f14be6f3d8c4631d6c727bd9d74cd1509`이고, C5 원결과 코드 SHA는 `bcb60485f78f81dc04732e66a46f66a692d67e48`이다. C5 격자 사전등록은 `d54c5db7a9a83e12df0004b2ad142c0904bdc57a`, 성과 실행 전 정정은 `6e9031d1eb9f4174fc62ab067170ba704267750c`이며, grid SHA-256은 `0ae52feae714085eab8e1a3fc81476bc4a54a3af344a542f5d802e8301d8c61e`다. 원본 JSON에서 이 값들을 재확인하라.

#### 원본 JSON에서 추가 확인한 정확한 분포

2026-12-06의 읽기 전용 원본 JSON 추출에서 다음을 확인했다. 여기의 분모는 요청 기간 안에서 C1이 채택한 `records`이며, 제외된 raw 원장 전체의 분포가 아니다.

| 시장 | HOLD | UNDERWEIGHT | NO_TRADE | BUY/OVERWEIGHT | 숫자 score 기록 |
|---|---:|---:|---:|---:|---:|
| KR, 993건 | 733 | 257 | 3 | 0 | 0 |
| US, 1,104건 | 965 | 137 | 2 | 0 | 0 |

| rating / entry_action / conditional_entry_action | KR | US |
|---|---:|---:|
| HOLD / WAIT / NONE | 410 | 507 |
| HOLD / WAIT / STARTER | 323 | 458 |
| UNDERWEIGHT / WAIT / NONE | 257 | 137 |
| NO_TRADE / WAIT / NONE | 3 | 2 |

따라서 이 채택 표본은 전부 `entry_action=WAIT`이지만, 조건부 STARTER가 KR 323건·US 458건 존재한다. **“BUY/OVERWEIGHT 등급 부재”와 “조건부 매수 의도 전무”를 같은 결론으로 쓰지 말라.** 원판단의 `portfolio_stance`와 risk는 별도 원본 교차표에서 확인하라.

C5 선택 조합 원본의 추가 기준값:

- 학습 DSR: `0.0048662821702707875`; DSR 입력 `trials=16`, `observations=16`.
- 평가 순수익률: `1.9676160847500235%`; PF `1.7417957577898047`; payoff ratio `0.8708978788949022`; 승률 `66.66666666666666%`.
- 진입 21건, 청산 15건, 미청산 포지션 6개. 미청산 6개 모두 원본의 `price_evidence=DAILY_FALLBACK`이다.
- 평균 투자비중: `25.11851617909093%`.
- 분봉 점검: expected `22484`, completed-bar `532`, next-open `525`, covered `525`; ratio `0.023349937733499377` = `2.3349937733499377%`.
- 종목·세션: 전체 `292`, daily fallback `285`. 이 분모와 점검 분모를 섞지 않는다.
- ETF 원값: `-8.498501365949995%`; 기존 비용 경로를 고친 새 값은 원값과 구별한다.
- C5 원결과 파일 SHA-256: `1635a80e0f9d168ffb02263e440bbac33746fe109669f0930b05869d9c7ba4c4`.

### 1.2 manifest 필수 필드

실험마다 다음을 기록하라.

- experiment ID, 가설 ID, 시장, 실험 유형, 개발/검증/기존 평가/새 holdout의 역할.
- 코드 HEAD, dirty 여부, diff SHA-256, Python·핵심 패키지·거래소 달력 버전.
- 입력 파일 목록·파일 크기·SHA-256, 원판단 ID·원시 완료시각, 가격·기업행사·비용표·정책·유니버스 해시.
- 요청 기간, 실제 관측 기간, 측정 기간, 정산 cutoff, 생성시각, 데이터 이용 가능 시각. `generated_at`과 당시 `available_at`을 혼동하지 않는다.
- 정책 값 전체와 해시의 계산 규칙. 실제 shadow 정책 연속성이 확인되는 기간과 확인되지 않는 기간을 구별한다.
- 신호 발생 가능 전체 세션·종목 수, 유효 입력 수, 누락·실패·관망·미정산 수, 명시적 분모.
- 비용·현금·환율·분배금·기업행사·체결·MDD·수익률 정의와 결과 상태 enum.

원결과를 동일 SHA·동일 snapshot으로 재생한 값과 현재 코드로 재평가한 값을 별도 디렉터리에 저장한다. provenance 필드의 생성시각처럼 달라질 필드만 명시적으로 제외하고 신호·체결·NAV·집계·판정을 비교하라. 원본과 다르면 차이의 원인을 먼저 추적하고 새로운 성과 실험으로 넘어가지 말라.

### 1.3 허용오차와 재현 완료 기준

- 건수·분모·상태·선택 조합·정수 수량·종목 ID는 정확히 일치해야 한다.
- 같은 입력·같은 계산의 float 비교는 출력 반올림 전 내부 수치 기준 절대오차와 상대오차를 사전 고정하라. 임계값 근처의 판정은 반올림된 숫자로 하지 않는다.
- JSON에 표시된 소수 자릿수보다 정밀한 재현을 요구하면서 원본 정밀값이 없는 경우 `SOURCE_PRECISION_LIMITED`를 남긴다.
- 비교가 불가능한 가격·세션·정책을 추정해 채우지 않는다. `expected`, `actual`, `difference`, `reason`, `source_hash`를 남긴다.
- 원결과 해시가 일치한다는 사실과 원결과 계산이 타당하다는 사실은 별개다. 두 검증을 모두 기록한다.

### 1.4 run_id 문자열과 실제 시각을 혼동하지 말라

C5 미청산 기록에는 다음 사례가 있다.

| 종목 | source_run_id | entry opened_at |
|---|---|---|
| 003230.KS | `20261127T045657_local-scheduler-kr-full` | `2026-11-27T00:01:00+00:00` |
| 033780.KS | `20261130T045635_local-scheduler-kr-full` | `2026-11-30T00:01:00+00:00` |

ID의 `T04:56`을 UTC로 가정하면 보고서가 체결 뒤에 나온 것처럼 보인다. 그러나 현재 `scheduled/runner.py`는 `datetime.now(ZoneInfo(config.run.timezone))`의 시각으로 run_id를 만들며 `_build_run_id`는 UTC 변환 없이 `strftime`한다. KR 설정은 `Asia/Seoul`이다. **해당 원본도 KST 설정으로 생성됐다면 04:56 KST는 전날 19:56 UTC이며 09:01 KST 체결보다 이전**이다. ID 문자열만으로 look-ahead를 단정하지 말라.

다음 원본 증거를 확인해 두 사례의 실제 시점 순서를 확정하라.

1. 두 `run.json`의 `timezone`, `started_at`, `finished_at`, `ticker_phase_finished_at`, settings 및 해당 종목 row의 원시 완료시각.
2. 원본과 C5 준비 snapshot에 있는 `portfolio-private/portfolio_candidates.json`의 hash와 생성·가격·분석 기준시각, 해당 종목의 원판단·실행계약 시각.
3. C5 manifest의 해당 run receipt와 lineage hash; source_run_id가 원판단인지 재발행인지.
4. `_copy_runs`가 보존한 바이트와 최종 `_SessionReplayTrader._report_time`의 `opened-1µs` cutoff, `_latest_market_run`의 aware `finished_at` 허용 조건.

폴더명 파서는 pruning용으로 UTC를 붙일 수 있으나 최종 admissibility는 시간대가 있는 manifest 시각으로 판정해야 한다. 당시 알고리즘 버전과 실제 manifest가 현재 코드 설명과 다르면 그 차이를 별도 조사한다. 필요 시 `entry_at < original_decision_finished_at`, `entry_at < candidate_available_at`를 직접 검출하는 전 거래 불변조건 검사를 추가한다. 증거 없이 후보 생성시각을 원판단 완료시각과 같다고 가정하지 않는다.

## 2. 두 개의 funnel과 등급·조건부 의도 crosswalk

### 2.1 C1 감사 funnel

원장 raw 행부터 다음 단계를 각각 세어라.

1. 요청 기간·시장의 전체 분석 실행과 선언 후보 목록.
2. raw 판단 존재 및 rating 파싱 가능 여부.
3. 원분석/overlay/재사용/재시도/최종화의 출처 검증.
4. 시각·티커·스키마·quality flag·fallback·중복·상충 검증.
5. 요청 기간 안의 검증된 원판단과 그중 BUY/OVERWEIGHT.
6. 1·5·10·20세션 가격 정산 가능 여부.
7. 실행별 후보 전체 증거·가격 및 후보 소속의 완전성.
8. 선택군의 유효 표본·독립 날짜·신뢰구간·최종 C1 판정.

`archive_inventory['채택 원판단']`, `records`, `cohort_only_records`는 같은 분모가 아니다. 보고서마다 이 차이를 설명하라. `selected.market_excess.n`과 `selected.net_candidate_excess.n`을 따로 제시하라.

모든 raw 행은 최종적으로 정확히 하나의 주 상태에 귀속되어야 한다. `ADOPTED`, `EXPECTED_EXCLUSION`, `UNVERIFIED`, `CONFLICT`, `OUT_OF_SCOPE` 등 배타적인 상태와 구체 reason code를 설계하고, 최초 탈락 사유 외의 모든 진단 사유도 보존한다. 상태합과 입력 행 수가 맞는 conservation check를 넣어라.

### 2.2 실행 후보 funnel

이 funnel은 C1 표본과 분리하여 같은 원판단 key로 연결한다.

```text
원분석 → 실행계약·후보 → 조건부 매수 의도
→ 시각·TTL·계보 → Buy Gate → 대기 주문
→ 트리거·가격띠·정규장·데이터 → 자본·수량 → 연구상 체결 → 청산·평가
```

신호·후보·intent·체결·청산을 모두 “매수 건수”라고 부르지 않는다. 무거래 원인을 다음처럼 구별하라.

- 정상 관망/유리한 설정 부재.
- 원판단 실패·스키마 실패·출처 미검증.
- 명시적 조건부 매수 의도 없음.
- 아직 조건 불충족 또는 유효기간 만료.
- 자료 부족/가격 결측/정규장 불충족.
- 점수·RR·손절거리·정책에 의한 거절.
- 슬롯·섹터·현금·정수 수량에 의한 제한.
- 미체결·대사 미해결·실행 검증 실패.

현재 실행 코드의 `gate.reasons[:1]` 집계와 무기록 `continue`만으로 원인을 추론하지 말라. 기존 운영 경로를 고치지 않고 snapshot을 입력받는 연구 trace로 최초 사유와 모든 조건을 재계산하라. 당시 관측되지 않은 값을 현재 값으로 채워 이유를 확정하지 않는다.

### 2.3 crosswalk·출처·점수 계약

- 시장·월·모델/프롬프트 버전·원장 유형별로 `rating × portfolio_stance × entry_action × conditional_entry_action × risk_action`의 건수와 비율을 작성한다.
- `HOLD+BULLISH+WAIT+명시적 STARTER/ADD`는 기존 C1 선택군 밖이지만 실행상 조건부 매수 의도가 될 수 있다. 이를 “C1의 BUY 누락 버그”라고 단정하지 말고 측정 대상 차이로 표시한다.
- C1 `SELECTED={BUY,OVERWEIGHT}`와 기준값은 이번 감사의 편의를 위해 변경하지 않는다. 조건부 매수군은 별도 exploratory 가설로만 분석하고, 승격에 쓰려면 새 전진 평가 계획을 요구한다.
- `research_origin`의 null receipt 키 문제를 재현하라. 정상 full 행에 `research_reuse:null` 또는 `overlay_research_source:null`만 붙여도 현재 제외되는 동작을 확인하고, 실제 원장에서 그 건수와 rating을 조사한다. 손상 receipt를 full로 자동 복원하지 말고 `PROVENANCE_UNVERIFIED`로 처리하는 연구 계약을 만든다.
- 같은 판단 복제, finalization-only, 혼합 retry의 신규/재사용 판단을 구별한다. 당시 선정 후보 전체와 재분석 후보 부분집합도 구별한다.
- 원래 기록된 숫자 `score`의 존재·범위·출처를 집계한다. confidence·rating·사후 buy score를 C1 rank score로 바꾸지 않는다. score가 없으면 IC는 `NOT_AVAILABLE`이고, 숫자 점수 보존의 전진 입력 계약만 제안한다.
- 합성 양성 대조는 매수 가능한 경로가 살아 있는지 확인하는 테스트다. 실제 표본·성과·Gate 증거에 합산하지 않는다.

**완료 기준:** raw 행·원판단·후보·intent 각각의 분모가 닫히고, 설명할 수 없는 유실이 0이며, 0건이 생긴 가장 이른 단계를 시장별로 특정한다. 확인된 원인·코드상 가능 원인·실원장 빈도 미확인 원인을 별도로 보고한다.

## 3. Gate 0의 증거 검증과 상세 대사

### 3.1 정책 연속성 결측은 UNKNOWN

현재 `_measurement_gate`는 shadow 정책 해시가 None이면 비교를 건너뛸 수 있다. 다음 계약으로 최소 수정하라.

- replay 코드·정책 해시 존재만으로 provenance PASS를 주지 않는다.
- 해당 평가기간의 shadow 정책 시작·연속성과 해시를 확인할 수 없으면 provenance 및 Gate 0는 `UNKNOWN`; 예: `SHADOW_POLICY_UNVERIFIED`.
- 해시가 확인되고 같으면 비교 통과, 확인되고 다르면 `FAIL/REPLAY_POLICY_MISMATCH`.
- 과거에 없던 정책 이력을 현재 운영 파일로 만들어 소급해 확정하지 않는다. 연구용 proposed history는 실제 증거와 구별하고 승격에 사용하지 않는다.
- 기준시각 뒤의 코드·가격·정책을 과거 당시 사용 가능한 증거로 오인하지 않도록 manifest의 temporal provenance를 검증한다.

### 3.2 분봉 ratio의 원시 분모를 검증하라

`minute_coverage.ratio`와 label을 그대로 신뢰하지 않는다.

- `expected_checks`, `covered_checks`, `checks_with_completed_bar`, `checks_with_next_open`, `ticker_sessions`, fallback 수를 정수·유한·비음수로 검증한다. bool을 정수로 받지 않는다.
- `covered ≤ completed`, `covered ≤ next_open`, 각각 `≤ expected`가 성립해야 한다.
- `expected=0`이면 ratio는 None이고 판정 가능한 커버리지가 아니다. 0/0을 100% 또는 정상 0% 운용으로 바꾸지 않는다.
- `expected>0`이면 ratio를 재계산하여 저장값과 비교한다. 단위가 0~1인지 퍼센트인지 검증한다.
- 실제 요청된 종목·세션·점검 집합에서 분모를 재구성하고 중복·결측·세션 경계·조기마감·특별개장을 검사한다.
- 현재의 호출된 종목 기준 coverage와, 사전에 정한 후보·보유 종목군 전체의 데이터 가용률을 따로 낸다. 자료 없는 종목을 호출하지 않아 분모에서 사라지는 효과를 숨기지 않는다.
- 진입·청산 시각의 실행 가능 분봉, 보유 중 MFE/MAE, 종가 평가의 coverage를 별도로 제시한다. 전체 80%가 모든 거래의 체결을 입증하지 않는다.
- 알 수 없는 `evidence_class`나 스키마는 `UNKNOWN`으로 처리한다. `MINUTE_` 접두사만으로 새 형식을 통과시키지 않는다.

기존 최소 80% 기준을 낮추지 않는다. 세부 증거가 부족한 거래는 연구 참고 결과로 남기고 정밀 체결 근거로 승격하지 않는다.

### 3.3 종목·진입일 대사와 상세 체결 대사를 분리하라

기존 Gate 0의 `(ticker, entry_session_date)` 짝짓기·90% 일치·20건 표본·월 손익차 0.5%p 기준은 버전과 함께 보존한다. 그 위에 다음 상세 대사 장부를 추가하라.

- 원판단/intent ID, 시장, 정규화 종목, side, 진입·청산 UTC 시각, 수량, 가격, 수수료·세금·슬리피지, 청산 사유, 거래별 순손익, 가격 근거.
- 일대일 매칭 규칙과 중복 처리; 일치·shadow-only·replay-only·시간/가격/수량/사유 불일치의 별도 개수.
- 거래별 절대 손익차와 signed 손익차, 월별 gross 차이 합과 net 차이. 서로 다른 거래의 오차 상쇄를 드러낸다.
- 허용오차는 결과를 보기 전에 고정한다. 동일 기록 재현의 기본은 exact이며, 시장 tick size·실제 점검 간격 등 근거가 있는 허용오차만 별도로 적용한다.
- 상세 필드가 없으면 `DETAIL_NOT_AVAILABLE`이다. 요약 일치율이 높다는 이유로 실제 fill equivalence를 PASS로 쓰지 않는다.

### 3.4 가격 결측과 MDD

- 마지막 가격 이월 평가를 실제 종가 관측과 구별한다. 결측일과 그 다음 수익 구간을 정상적인 1일 수익으로 bootstrap하지 않는다.
- 정상 현금 보유 세션은 유지한다. 자료 부재로 거래 가능성을 판단하지 못한 세션은 현금 전략의 정상 무거래와 구별한다.
- 벤치마크 양 끝점은 수익률에는 충분할 수 있어도 MDD에는 충분하지 않다. 중간 종가가 빠지면 경로 기반 MDD 및 전략과의 MDD 우열 판단은 `UNKNOWN`이다.
- 분할·합병·배당 등 기업행사 증거가 없으면 해당 구간 손익을 검증 완료로 표시하지 않는다. 분할을 실제 −50% 손실로 계산하지 않는다.
- 정책·분모·가격경로·대사 결측을 0으로 치환하거나 Gate 0의 missing reason을 제거하지 않는다.

**완료 기준:** 정책None, 0/0 coverage, ratio 모순, 미래 시각, 같은 ticker/date지만 다른 수량·가격, 상쇄 월손익, 중간 지수 결측, 빈 거래의 반례가 모두 잘못된 PASS를 막아야 한다. 실제 자료가 미달이면 전체 결과는 계속 BLOCKED다.

## 4. 상품별 비용·ETF 총수익·현금·환율의 공통 계약

새 평가기는 LLM·규칙·동일가중·현금·ETF가 동일한 경제적 기준을 사용하게 하라.

1. **상품과 날짜별 비용표:** market, instrument_type, ticker, effective_from/to, 수수료·매수/매도 세금·규제비용·스프레드·슬리피지·환전비용, 근거 문서 ID를 가진 입력을 받는다. 보존된 공식 자료가 없으면 요율을 확정하지 말고 `COST_ASSUMPTION_UNVERIFIED`와 시나리오 범위를 낸다.
2. **ETF 세금:** KR이라고 모든 상품에 일반 주식용 `kr_sell_tax_bps`를 기계적으로 적용하지 않는다. C5 069500의 원값 −8.4985%는 원래 비용 경로로 재현한 뒤 ETF 상품별 비용으로 수정한 값과 따로 비교한다. 세율을 웹에서 새로 조회하는 일은 이번 오프라인 작업 밖이다.
3. **총수익:** ETF 분배금과 재투자를 포함한 total return을 주 비교 기준으로 정한다. 가격수익률밖에 없으면 `PRICE_RETURN_ONLY`로 표기한다. 수정주가에 이미 반영된 분배금·분할을 다시 더하지 않는다. 펀드 가격/NAV에 반영된 보수도 이중 차감하지 않는다.
4. **현금:** 현금 수익 0 가정과 확보된 금리 기반 가정을 구별한다. 데이터를 확보하지 못한 현금 이자를 임의 생성하지 않는다.
5. **자본·기간:** 동일 시작자금, 동일 외부입출금, 같은 시장 세션, 같은 실제 가능 진입시각, 같은 통화로 비교한다. 전략 매수일만 추려 ETF를 비교하지 않는다. 요청 기간 전체의 투자 대안 결과와 관측된 부분구간의 조건부 연구 결과를 병기한다.
6. **미청산:** 일별 NAV에 현금·보유 수량·평가가격·분배금·비용을 포함한다. 실현손익, 종가 평가손익, 가정 청산비용 차감 NAV를 각각 표시한다. PF와 승률은 청산거래 통계이므로 전체 NAV 수익률과 다르게 움직일 수 있다.
7. **환율:** US는 USD 성과와 원화 성과를 분리한다. FX 입력이 없으면 KRW 성과는 `NOT_AVAILABLE`이다. 중간 입출금이 있으면 각 시점 환산을 적용하고 단순 양 끝점 환율 공식으로 대체하지 않는다.
8. **운영 경제성:** 투자 순손익과 API·인프라 비용 차감 후 경제성을 구별한다. 실제 과거 비용이 없는 경우 비용 민감도만 제시한다.

공통 산출물은 세션별 cash, positions_value, dividends, trading_costs, fx_effect, NAV, return, valuation_status를 포함한다. 각 수익률 열에는 분모·기간·통화·비용·현금흐름 처리·총수익/가격수익 여부를 명시하라.

## 5. 동일 모집단 paired 비교와 C4 무진입 진단

### 5.1 두 질문을 별도로 실험하라

**질문 A — LLM의 추가 가치:** 동일 시점 후보군·입력·판단 가능시각·실행 엔진·exit·수량 정책·리스크 예산·비용을 고정하고 종목 선택 또는 veto만 바꾼다. 비교 레인은 최소한 고정 규칙, 동일 후보 동일가중, 저장된 LLM 선택이며 필요하면 기존 LLM veto를 별도 요인으로 둔다. 모델이나 프롬프트를 새로 호출하지 않는다.

**질문 B — 전체 시스템을 운영할 경제적 이유:** 원래 LLM 시스템, 독립 `pure_rules`, KR 069500/US SPY 매수보유, 현금을 전체 공통 기간에서 비교한다. 종목군·진입·exit·수량이 모두 다른 경우 전체 시스템 비교라고 표시하고 LLM 순수 기여도로 해석하지 않는다.

현 `rules_only`는 report 후보·TTL·계보를 사용하며 conditional plan과 risk exit 영향이 남을 수 있다. 명칭으로 독립성을 판단하지 말고 실제 접근한 필드를 검증하라. `pure_rules`의 LLM 독립성 테스트는 LLM JSON을 제거하거나 읽으면 오류가 나는 sentinel 입력에서도 결과가 같아야 한다.

### 5.2 C4 NO_CONTROL_ENTRIES를 먼저 설명하라

- 사전 유니버스 파일과 해시, 요청/포함/제외 종목 수 및 당시 상장 여부.
- 시작 전 61세션 이상 이력, 직전 세션 가격, ATR 입력 15개 봉, 중복·누락·기업행사 조정 여부.
- 추세 조건, 연장률, 모멘텀, 최대 stop, gap/가격띠, cash/whole-share 및 슬롯 사유.
- 신호 계산 가능 종목 0, 계산은 가능하지만 규칙 신호 0, 후보는 있으나 실행 0을 각각 표시한다.

`NO_CONTROL_ENTRIES`를 수익률 0의 정상 대조군으로 채워 LLM 우위를 계산하지 말라. 반대로 충분한 데이터에서 규칙이 합법적으로 모든 날 현금을 선택했다면 전체 NAV의 현금 수익은 유효하며 그 근거를 남겨라. 현재 살아남은 대표주만 임의로 추가하거나 보고서 후보 중 오른 종목을 대조군에 넣지 않는다.

### 5.3 공통 시점과 통계

- 모든 report 판단은 사용 가격보다 먼저 완료되어야 한다. 장중 판단에 이미 형성된 당일 시가를 적용하지 않는다.
- 같은 실행의 후보가 개장을 가로질러 완료된 경우, 종목별 첫 가능 세션 분석과 전체 판단 완료 뒤 공통 세션 분석을 구별한다.
- 짝지은 일별 순수익 차이 `d_t = r_LLM,t - r_control,t`를 공통 유효 날짜에서 만든다. 결측 짝 제거 내역·사유와 전체 요청 기간 대비 비율을 남긴다.
- 날짜 블록 bootstrap은 같은 블록으로 양쪽 전략을 함께 재표집한다. 20세션 블록의 가장자리 저가중·날짜 집중·짧은 기간 문제를 검증하고, 사전 정한 대안 블록 길이의 민감도를 함께 낸다.
- 거래 수를 독립 표본 수로 간주하지 않는다. 기존 C1의 최소 30개와 날짜 조건, 준비도의 63세션·40청산은 최소 운영/측정 기준이지 일반적인 알파 입증 표본수가 아니다.
- 주 비교와 최소 실용 개선폭, 평가 종료 조건·검정력 산정 방법을 새 holdout을 보기 전에 정한다. 표본이 부족하면 `INCONCLUSIVE`이다.
- 단순 `평균 노출 × ETF 누적 수익`과 일별 노출을 맞춘 ETF 경로를 구별한다. 전자는 기존 규격 호환 지표로 남기고, 후자는 귀속분석으로 제시한다. 전략의 미래 노출을 사후 복제한 값은 실현 가능한 투자 대안이라고 부르지 않는다.

## 6. C5 고정 선택의 재검증과 새 holdout 계획

### 6.1 기존 선택·격자를 동결하라

16개 격자와 `atr2.0/policy/10` 선택을 보존한다. 이미 본 평가기간에서 +3.7680% 등 더 좋은 조합으로 다시 선택하지 않는다. 버그·비용 수정 후 기존 구간을 재계산한 결과는 재평가이며 새로운 독립 out-of-sample 결과가 아니다.

기존 학습은 요청 40세션이지만 실제 측정 16세션, 장전 보고서는 11세션이다. 평가도 요청 23·측정 21·장전 보고서 13세션으로 구별한다. DSR `0.0048662821702707875`를 성공확률 또는 승격 근거로 바꾸지 않는다. 선택 레인의 분봉 covered/expected는 `525/22484`(약 2.335%)이고 일봉 fallback은 `285/292` 종목·세션이므로, +1.9676%를 대부분 분봉으로 확인한 성과처럼 표현하지 않는다. 모든 시도·선택 과정·수익률 행렬·시도 간 의존 정보를 보존한다.

### 6.2 변경하지 않은 정책 anchor를 추가하라

격자의 `policy/policy/10`과 `policy/policy/20`은 기존 정책 그대로가 아니다. 원래 정책은 손실 포지션의 30일 시간청산과 runner/절대손절 동작을 포함한다. **ExitDesign을 적용하지 않은 동일 replay 기본 정책**을 별도 anchor로 만들고 코드·정책 해시를 명시하라. 실제 역사적 shadow 정책이 별도로 검증되면 그 anchor도 구별한다. 현재 운영 설정을 과거 정책으로 소급하지 않는다.

선택 ATR 조합은 현 코드에서 7% absolute stop cap이 제거되고 진입 수량은 기존 C3 경로를 유지한다. 따라서 손절만 넓힌 효과와 위험 예산 증가가 섞일 수 있다. 이를 아래 두 실험으로 분리하라.

### 6.3 실험 A — 동일 진입·동일 수량의 청산 효과

- 동일한 원판단·진입시각·가격·수량 tape를 고정하고 기존 anchor와 선택 ATR 청산만 비교한다.
- 실제 당시 사용 가능한 ATR·가격만 사용한다. 미래 고저가나 다음 체결가격으로 과거 주문수량을 역산하지 않는다.
- 진입당 초기 stop 거리, 예정 위험금액, 실제 최대손실, gap·MFE/MAE·보유기간·청산이익·미청산손익을 낸다.
- 고정 진입 tape가 다른 청산의 현금·슬롯 제약과 충돌하면 그 위반을 표시한다. 이를 독립 포지션의 반사실적 exit 귀속분석으로 보고하고 실행 가능한 전체 포트폴리오 성과로 포장하지 않는다.

### 6.4 실험 B — 같은 사전 위험 예산의 포트폴리오 비교

- 동일 후보·진입 의사결정 tape에서 거래당 사전 위험 예산을 고정하고, 각 stop 거리와 검증된 비용·gap 가정으로 정수 수량을 산정한다.
- 수량 산정은 그때 관측 가능한 planned entry price 기준이다. 다음 봉 시가를 미리 읽어 수량을 유리하게 바꾸지 않는다.
- cash, slot, sector, 종목당 cap, 정수 수량, 거래 최소규모를 공통 적용한다. stop이 넓어져 수량이 줄어든 효과를 보고한다.
- 다른 exit로 생긴 현금·슬롯 차이 때문에 일부 진입이 달라지면 원래 tape 대비 진입 이탈률과 사유를 공개한다.
- 보유 위험금액·노출·MDD·tail loss·불확실 체결·비용 민감도를 함께 제시한다. 7% cap 제거 자체는 운영 제안으로 자동 연결하지 않는다.

두 실험은 기존 선택과 anchor의 원인 분해다. 기존 평가 데이터를 사용하여 새로운 최적 조합·risk budget을 탐색하지 않는다.

### 6.5 새 holdout은 계획만 작성하라

- 이미 확인한 날짜를 새 봉인 평가라고 부르지 않는다. 신호 정의·코드·정책·비용 계약을 잠근 이후의 미관측 미래 구간을 사용하도록 계획하라.
- 모델 식별자·프롬프트·입력 provenance·신호 공개/완료시각을 결과 관측 전에 고정 보존하도록 설계한다. 실제 수집기·예약·운영 설정은 설치·변경하지 않는다.
- 최대 보유기간·label overlap에 따른 purge/embargo, 주 비교·최소 실용 개선폭·최대 위험·평가 종료·정보량 기준을 사전등록 초안에 적는다.
- 필요한 거래가 자연히 생기지 않으면 표본 부족으로 남긴다. 임계값 완화·강제 매수·합성 데이터로 Gate 표본을 채우지 않는다.

## 7. 기존 CLI와 신규 제안 모듈을 구별하라

### 7.1 현재 존재하는 CLI — 명령 실행 전 snapshot 경로를 검증

아래는 기존 모듈의 실제 인자 형태다. `$ArchiveSnapshot`, `$RuntimeSnapshot`, `$StudyInputRoot`, `$OutputRoot`, `$MinuteSnapshot`, `$AuditPy`는 새 출력 폴더 및 검증된 읽기 전용 snapshot의 실제 경로로 정의한다. 모듈이 외부 호출을 시도하면 오프라인 차단으로 실패해야 한다.

C1 원결과 재현은 과거 snapshot identity와 동일한 기간·cutoff를 사용한다. 날짜만 오늘로 바꾸면 snapshot identity가 달라진다.

```powershell
& $AuditPy -m tradingagents.eval.signal_alpha_audit `
  --archive $ArchiveSnapshot --market KR `
  --start 2026-09-01 --end 2026-12-01 `
  --as-of '2026-12-03T00:00:00+09:00' `
  --price-snapshot (Join-Path $StudyInputRoot 'signal-alpha-20261203\KR\price-inputs.json') `
  --output-dir (Join-Path $OutputRoot 'c1-KR-original-recheck')
```

US도 별도 원본 가격 snapshot을 지정하여 같은 방식으로 실행한다. 입력 누락 시 Yahoo 기본 조회로 진행하지 않는다.

```powershell
& $AuditPy -m tradingagents.execution.autotrader_replay `
  --market KR --start 2026-12-02 --end 2026-12-02 `
  --archive-dir (Join-Path $StudyInputRoot 'replay-inputs-20261203\reports-kr-20261202') `
  --daily-bars (Join-Path $StudyInputRoot 'replay-inputs-20261203\daily-bars-kr-20261202-cohort.json') `
  --minute-store $MinuteSnapshot --compare-modes `
  --out-dir (Join-Path $OutputRoot 'c3-original-recheck')

& $AuditPy -m tradingagents.execution.exit_design_study `
  --market KR --archive $ArchiveSnapshot `
  --evaluation-end 2026-12-02 --as-of '2026-12-03T00:00:00+09:00' `
  --daily-bars (Join-Path $StudyInputRoot 'replay-inputs-20261203\daily-bars-kr.json') `
  --minute-root $MinuteSnapshot `
  --output-dir (Join-Path $OutputRoot 'c5-original-recheck')
```

C4 기존 비교는 `tradingagents.execution.lane_comparison --archive-dir ... --market ... --start ... --end ... --include-pure-rules --universe ... --daily-bars ... --out-dir ...`이다. 이것이 새 matched selection 실험까지 제공한다고 가정하지 않는다. `--state-dir`을 사용하면 **운영 경로가 아닌 검증된 정책 snapshot**만 지정한다.

```powershell
& $AuditPy -m tradingagents.execution.autotrading_readiness `
  --market KR --archive $ArchiveSnapshot --runtime $RuntimeSnapshot `
  --as-of $ReadinessAsOf --replay $ReplayJson --signal-audit $SignalJson `
  --daily-bars $DailySnapshot --output-dir $ReadinessOutput
```

`--criteria`, `--live-limits`가 필요하면 기존 검증 입력을 읽기 전용으로만 지정한다. 기준을 낮추거나 운영 한도를 생성하지 않는다. 본 실행으로 관문 상태가 계속 BLOCKED여도 측정 작업은 올바르게 완료될 수 있다.

### 7.2 신규 모듈 제안 — 아직 존재하는 명령처럼 사용하지 말 것

기존 동등 기능을 먼저 찾아 재사용한다. 아래 이름은 구현 제안이다.

| 제안 모듈 | 역할 |
|---|---|
| `tradingagents/eval/signal_funnel_audit.py` | 두 funnel·crosswalk·분모 conservation·provenance 진단 |
| `tradingagents/eval/evidence_manifest.py` | 입력·코드·정책·시각·가용성 manifest 검증 |
| `tradingagents/eval/comparable_performance.py` | 상품별 비용·현금·FX·총수익·NAV 계약 |
| `tradingagents/eval/paired_selection_study.py` | 동일 universe·동일 실행 조건에서 selection/veto 비교 |
| `tradingagents/eval/exit_attribution_study.py` | 고정 entry tape 및 동일 risk budget의 두 exit 실험 |

실제 구현한 인터페이스·스키마·CLI `--help`를 최종 문서에 적고, 미구현 제안을 실행 완료로 보고하지 않는다.

## 8. 필요한 검증만 수행하라

관련 기존 테스트 경로는 기준 main에서 확인됐다. 변경 모듈에 대응하는 묶음부터 실행하고 독립 검수에서 남은 구체 위험에 한해 범위를 넓힌다.

| 검증 대상 | 기존 테스트 |
|---|---|
| C1·출처·날짜·중복 | `tests/test_signal_alpha_audit.py`, `tests/test_archive_decision_backtest.py`, `tests/test_backtest_dual_score.py` |
| 준비도·정책 | `tests/execution/test_autotrading_readiness.py`, `tests/execution/test_policy_history.py`, `tests/execution/test_satellite_promotion_gate.py` |
| 분봉·재현 | `tests/execution/test_minute_replay.py`, `tests/execution/test_autotrader_replay.py`, `tests/execution/test_second_review_20261202.py` |
| 규칙·청산 | `tests/execution/test_rules_lanes.py`, `tests/execution/test_exit_design_study.py` |
| 선택적 재분석 계보 | `tests/scheduled/test_research_refresh.py` |

신규 테스트는 구현을 그대로 복제하지 말고 아래 반례를 입증한다.

- HOLD+조건부 매수의 C1/실행 의미 차이; 합성 샘플 비혼입.
- null/손상 receipt, 정상 복사본, 실제 신규 retry, 선정 목록 불일치.
- 빈 자료·정상 무거래·필터에 의해 전부 탈락한 자료의 구별.
- 정책 해시 None, mismatch, match와 coverage 0/0·단위 오류·분자/분모 모순.
- 종목/진입일 같지만 체결가격·수량·사유가 다른 거래, 손익 오차 상쇄.
- 분봉 미래참조·체결 다음봉 결측·특별개장·DST·정규장 경계.
- 분할·분배금·ETF와 주식 세금 구분·환율·미청산 포지션·마지막 가격 이월.
- 지수 중간가격 누락 시 MDD 비교 보류.
- LLM 입력을 읽지 않는 규칙 대조, 현재 시장 가격 접근 차단.
- 평가 가격을 바꿔도 학습 선택이 바뀌지 않음; C5 unchanged-policy anchor; 다음 체결가격을 바꿔도 사전 주문수량이 바뀌지 않음.
- 결과 실행 전후 입력 파일 hash 동일, 운영 경로에 쓰기 시도 0, HTTP/브로커/LLM/메시지 전송 시도 0.

## 9. 산출물·완료·중단 판정

### 9.1 파일 산출물

새 연구 디렉터리 아래 최소 다음을 작성하라. 큰 원본을 복사해 결과 파일에 중복 포함하지 말고 상대 식별자·해시로 연결한다.

- `manifest.json`, `input_inventory.csv`, `reproduction_diff.json`.
- 시장별 `signal_funnel.json`, `signal_funnel.csv`, `signal_crosswalk.csv`, `exclusions.csv`.
- `execution_funnel.csv`, `coverage_audit.json`, `trade_reconciliation.csv`, `valuation_gaps.csv`.
- `cost_contract.json`, `benchmark_contract.json`, `daily_nav.csv`, `paired_returns.csv`, `comparison.json`.
- `c5_anchor_comparison.json`, `exit_attribution_fixed_entries.csv`, `exit_attribution_equal_risk.csv`.
- `holdout_preregistration_draft.md`, `validation_results.json`, 한국어 `findings.ko.md`.
- 로컬 patch, 변경 파일 목록, 재현 명령, `pr_description_draft.md`. 외부 게시·push·merge는 하지 않는다.

각 숫자에는 기간·통화·단위·분모·비용 기준·상태·근거 해시를 넣는다. 파일명만 만들고 내용을 채우지 않은 것은 완료가 아니다.

### 9.2 세 종류의 판정

1. **구현·측정 검증:** 재현·반례·회귀·쓰기 금지·네트워크 금지 검증의 PASS/FAIL/BLOCKED.
2. **규격상 준비도:** 기존 Gate 0~4의 PASS/FAIL/UNKNOWN/NOT_AVAILABLE 및 최초 차단 관문. 기준 변경은 하지 않는다.
3. **투자 우위:** 사전 정의된 대조군·비용·기간·위험·통계 기준에서 SUPPORTED/INCONCLUSIVE/NOT_SUPPORTED. 구현 PASS와 투자 우위를 혼동하지 않는다.

### 9.3 단계별 완료 조건

- 단계 1: 원결과 숫자·분모·SHA를 확인하고 재현 차이의 원인 불명 항목 0.
- 단계 2: 두 funnel 전량 귀속과 crosswalk 완료, 검증된 0건 원인과 가설 구별.
- 단계 3: 잘못된 PASS 반례 차단, 정책·coverage·상세 대사·MDD 결측의 상태 보존.
- 단계 4: 모든 레인의 공통 비용·NAV·현금·ETF·FX 계약과 결측 상태 확인.
- 단계 5: C4 무진입 이유 완전 귀속, 동일 모집단 비교와 전체 시스템 비교 분리.
- 단계 6: C5 고정 선택·anchor·두 귀속 실험 완성 또는 자료 부족 사유를 명시, 새 holdout 계획 확정 초안.

### 9.4 중단 조건

- 실제/VTS 주문·운영 쓰기·외부 전송 가능 경로가 실행되려 하면 즉시 해당 실행을 중단한다.
- 입력 hash 변경·일관되지 않은 SQLite·허용되지 않은 미래 자료·검증 불가 가격·정책이 발견되면 그 실험을 보류한다. 값을 추정해 통과시키지 않는다.
- 원결과 재현 차이가 설명되지 않으면 새로운 성과 최적화·조합 탐색으로 넘어가지 않는다.
- 표본 부족·무거래·대조군 결측은 측정 결과다. 이를 해결하려고 전략 조건을 완화하지 않는다.
- 한 단계가 자료 부족으로 막혀도 다른 독립 오프라인 작업과 구체적인 필요한 입력 목록은 완성하라. 전체 요청을 막연한 “추가 검증 필요”로 끝내지 않는다.

최종 보고는 무엇을 확인했는지, 무엇을 수정했는지, 어떻게 검증했는지, 실제 우위에 대해 무엇을 아직 말할 수 없는지를 근거와 함께 설명하라. 다음 담당자가 바로 재현할 수 있는 명령·입력 manifest·오류 장부까지 제공하라.

## 전달 끝

---

## 기준 소스

- PR #627: https://github.com/nornen0202/TradingAgents/pull/627
- 준비도 규격: https://github.com/nornen0202/TradingAgents/blob/main/Docs/autotrading_readiness_ko.md
- 신호 감사: https://github.com/nornen0202/TradingAgents/blob/main/Docs/signal_alpha_audit_ko.md
- 순수 규칙·승격 규격: https://github.com/nornen0202/TradingAgents/blob/main/Docs/benchmark_lanes_promotion_ko.md
- 청산 실험 규격: https://github.com/nornen0202/TradingAgents/blob/main/Docs/exit_design_study_ko.md
- 독립 코드 검토: https://github.com/nornen0202/TradingAgents/blob/main/Docs/review_signal_audit_gpt_20261203_ko.md

이 지시문은 실행 계획이다. 본 문서 작성 자체로 코드 구현·실험 재실행·운영 변경·외부 게시가 수행된 것은 아니다.
