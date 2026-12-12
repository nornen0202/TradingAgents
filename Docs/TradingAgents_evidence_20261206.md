# TradingAgents 실제 측정 증거 부록

검토일: **2026-12-06, 한국시간(KST)**  
대상: PR #627 관련 투자 마스터 가이드 및 자동매매 준비도 검토를 위한, 사용자 PC의 기존 연구 산출물 재열람 결과.

## 1. 이 부록이 증명하는 범위

이 문서는 이미 실행되어 저장된 연구 보고서 네 개와, 이후 추가로 확인한 국내·미국 C1 및 C5 원본 JSON의 집계·해시를 대조한 증거 부록이다. JSON 추가 확인은 아래 §7에 통합했다. 새로운 시장 수집, 성과 실험 실행, 주문 또는 운영 설정 변경의 결과가 아니다. **2026-12-06은 재검토일이며, 아래 실측의 생성일이나 자료 정산일이 아니다.** 사용자가 제시한 12월 4일 기준 요약과 별도로, 확보한 상세 보고서의 실측 시각은 아래와 같다.

| 구분 | 요청 또는 설정 범위 | 실제 원자료에서 확인된 관측·측정 범위 | 정산·실측 시각 |
|---|---|---|---|
| C1 국내 | 2026-09-01~2026-12-01 | 검증 원판단 993건; 최초 원판단 관측 2026-10-08 | 정산 기준 2026-12-02 15:00 UTC = 2026-12-03 00:00 KST; 개별 보고서 생성 시각은 본문에 없음 |
| C1 미국 | 2026-09-01~2026-12-01 | 검증 원판단 1,104건; 최초 원판단 관측 2026-10-08 | 위와 같음 |
| C3 일봉·분봉 비교 | **2026-12-02 하루** | 실제 사용 보고서 150개; 두 모드 모두 청산 0건 | 마무리 보고서의 실측 추가 시각: 2026-12-03 06:49 KST |
| C5 학습 | 설정 2026-09-01~2026-10-31; 요청 40세션 | 장전 보고서 관측 11세션, 관측 시작 10-08~끝 10-30, 원문상 측정 구간 16세션 | 정산 설정 2026-12-03 00:00 KST |
| C5 평가 | 설정 2026-11-01~2026-12-02; 요청 23세션 | 장전 보고서 관측 13세션, 관측 시작 **11-04**~끝 12-02, 원문상 측정 구간 **21세션** | 마무리 보고서의 실측 추가 시각: **2026-12-03 15:35 KST** |

**C3 청산 0건과 C5 청산 15건은 서로 다른 기간·실험의 결과다.** 전자는 12월 2일 한 세션 비교이고, 후자는 11월 4일부터 12월 2일까지 관측된 평가 구간의 선택 조합 결과다. 두 수치를 동일 기간 같은 정책의 모순으로 해석하면 안 된다.

본 부록의 “최신 확인 실측”은 **열람한 네 보고서 및 이에 연결된 원본 JSON 범위**에서 가장 늦게 명시된 실측을 뜻한다. 여기서는 C5의 2026-12-03 15:35 KST 기록이다. 이 사실만으로 저장소의 모든 브랜치·PC의 다른 디렉터리·외부 작업에 그 이후 실험이 전혀 없다고 단정하지 않는다. 2026-12-04~12-06 생성의 새 측정 결과는 이 자료들 안에서는 확인되지 않았다. 후속 JSON의 파일 수정 시각도 C1은 12월 3일 03시경, C5는 12월 3일 15:35 KST로 확인했다(파일 수정 시각은 §7에 정확히 기재).

## 2. 원자료 위치와 출처

| 증거 ID | 사용자 PC의 원본 경로 | 이번 검토용 사본 |
|---|---|---|
| E1 | `G:\TradingAgentsData\research\signal-alpha-offline-20261203\KR\signal_alpha.ko.md` | `local_evidence/c1_kr_report.txt` |
| E2 | `G:\TradingAgentsData\research\signal-alpha-offline-20261203\US\signal_alpha.ko.md` | `local_evidence/c1_us_report.txt` |
| E3 | `G:\TradingAgentsData\research\exit-design-20261203\exit_design_study_ko.md` | `local_evidence/c5_report.txt` |
| E4 | `G:\TradingAgentsData\research\validation-sprint-20261203\final_ko.md` | `local_evidence/validation_final.txt` |

검토용 사본의 상위 디렉터리는 `/workspace/scratch/af8528ff90e7/`이다. 사본 앞의 `[Reading ... lines ...]`는 읽기 도구의 표시이며 분석 원문이 아니다. 아래 원문 보존 부분에서는 이 표시만 제거했다.

E4는 초기 산출물 위치를 `signal-alpha-20261203/{KR,US}`라고도 안내한다. 이번에 실제 열람한 C1 파일은 위 표의 **`signal-alpha-offline-20261203`** 경로다. 두 경로를 같다고 치환하지 않았다. E4는 저장된 가격을 사용한 오프라인 재생에서 신호·집계·판정이 같았다고 기록한다.

C3 상세 Markdown을 추가로 확인한 원본 위치는 `G:\TradingAgentsData\research\replay-compare-20261203\autotrader-replay-kr-2026-12-02-2026-12-02-compare-modes.md`이다. 이 부록의 독립 검토 입력 네 파일에는 그 전문이 포함되지 않아, C3 수치의 인용 기준은 E4로 둔다.

## 3. 확인된 사실표와 분모

| 항목 | 국내 | 미국 | 정확한 해석 |
|---|---:|---:|---|
| C1 검증 원판단 | 993건 | 1,104건 | 요청 기간 길이와 실제 관측 기간은 다름 |
| BUY + OVERWEIGHT, 5거래일 Gate 표본 | 0 | 0 | 수익률 0%가 아니라 추정할 선택 표본 없음 |
| BUY + OVERWEIGHT, 20거래일 Gate 표본 | 0 | 0 | 동일 |
| C1 내부 Gate 판정 | INCONCLUSIVE | INCONCLUSIVE | 실패가 확정된 것과도, 통과한 것과도 다름 |
| 후보 비교의 전체 실행 수 | 71 | 47 | 보유기간별 상태 행의 실행 수 합계로 직접 산출 |
| 후보 증거 불완전 실행 | 50/71 | 13/47 | 약 70.42%, 27.66%; 실행 단위 비율이며 원판단 993/1,104의 비율 아님 |
| 후보 증거 결측 사유 | ANALYSIS_UNVERIFIED 88, JUDGMENT_UNVERIFIED 1 | ANALYSIS_UNVERIFIED 80 | 사유 건수이며 불완전 실행 수와 다른 집계 단위 |
| 복수 실행 후보 소속 미확정 원판단 | 0 | 0 | 이 특정 오류 유형이 없다는 뜻; 다른 후보 증거 누락이 해소됐다는 뜻 아님 |
| 다음 원판단의 선택군 전환 | 0/875 = 0.00% | 0/1,001 = 0.00% | 선택군이 전혀 없으므로 안정적인 매수 전략의 증거가 아님 |
| 시장 기준 식별자 | 069500.KS | SPY | E1/E2 설정값 그대로 |
| 진입·청산 비용 설정 | 10 bp / 30 bp | 10 bp / 10 bp | 해당 감사에 쓰인 설정이며 현행 실제 요율을 새로 검증한 값이 아님 |

C1 원문은 다음과 같이 판정 규칙을 명시한다.

> 두 기간 모두 하한이 0 이상이면 PASS, 어느 한 기간의 상한이 0 미만이면 FAIL이다. 그 외는 INCONCLUSIVE다.

이는 **현재 구현이 출력한 규칙의 기록**이다. 두 시장에서 표본이 0이므로 하한·상한이 계산되지 않았으며, 이 문구가 현재 실전 승격을 허용하지 않는다.

### 3.1 C1 후보 비교 상태: 실행 수 전체표

| 시장 | 보유 거래일 | 불완전 후보 증거 | PENDING | PRICE_MISSING | SCORED | TOO_FEW_CANDIDATES | 합계 |
|---|---:|---:|---:|---:|---:|---:|---:|
| KR | 1 | 50 | 0 | 0 | 19 | 2 | 71 |
| KR | 5 | 50 | 2 | 1 | 16 | 2 | 71 |
| KR | 10 | 50 | 4 | 0 | 15 | 2 | 71 |
| KR | 20 | 50 | 8 | 0 | 11 | 2 | 71 |
| US | 1 | 13 | 0 | 1 | 31 | 2 | 47 |
| US | 5 | 13 | 3 | 1 | 28 | 2 | 47 |
| US | 10 | 13 | 8 | 1 | 23 | 2 | 47 |
| US | 20 | 13 | 18 | 1 | 13 | 2 | 47 |

원문에 해당 상태 행이 없으면 이 재구성 표에서는 0으로 표시했다. `SCORED`는 후보 비교 실행 상태이며 BUY 표본 수가 아니다. 5·20거래일의 종료 가격이 아직 도래하지 않은 `PENDING`과 실제 결측 `PRICE_MISSING`도 구별한다.

### 3.2 C3와 C5의 핵심 수치

| 항목 | 확인값 | 해석 경계 |
|---|---|---|
| C3 대상 기간 | 2026-12-02 한 세션 | C5 평가 기간과 다름 |
| C3 일봉/분봉 순수익률 | 각각 +0.0000% | 청산은 각각 0건; 경제성 일치 검증으로 보기 어려움 |
| C3 분봉 커버리지 | 분모 없음, 0/0 점검 | 0% 또는 100%로 변환하지 않음 |
| C3 가격 근거 등급 | MINUTE_PARTIAL_RESEARCH_ONLY | 완전한 분봉 근거가 아님 |
| C5 학습 선택 | `atr2.0/policy/10` | 학습에서 정한 선택, 아래 평가 격자에서 다시 고른 것이 아님 |
| C5 학습 DSR | 0.00487(E4); 0.0049(E3 반올림) | 평가 구간의 유의성이나 미래 수익 확률로 바꾸어 해석하지 않음 |
| C5 선택 조합 평가 순수익률 | +1.9676% | 연구 재현 결과; 실거래 성과 아님 |
| C5 선택 조합 노출 보정 지표 | +7.8333% | 원문 지표명 그대로; 별도의 위험 일치 ETF 성과라고 단정하지 않음 |
| C5 선택 조합 청산 | 15건 | AI 리스크 청산 1 + 시간청산 4 + 목표가 7 + 손절가 3 |
| C5 첫 3세션 가격 손절 | 1건 | 해당 선택 조합에 대한 원문 기록 |
| C5 ETF `069500` 순수익률 | -8.4985% | 원문상 비용 차감 및 MEASURED |
| C5 ETF 대비 차이 | +10.4661%p | 수익률 단순 차이이며 위험 조정 알파의 증명 아님 |
| C4 순수 규칙 대조군 | NO_CONTROL_ENTRIES, 수익률 측정 불가 | 0% 수익률로 치환하여 우위를 계산하지 않음 |
| C5 평가 가격 근거 | MINUTE_PARTIAL_RESEARCH_ONLY | 모든 16개 조합에 같은 제한이 기록됨 |

C5 요청 23세션, 장전 보고서 관측 13세션, 측정 구간 21세션은 서로 다른 지표다. “23세션 모두 완전한 자료로 평가” 또는 “13세션만 NAV를 계산”이라고 이 원문만으로 추정하지 않았다. **네 Markdown 보고서만으로는 분봉 커버리지 분모를 확정하지 못했으나, 추가 원본 JSON 확인으로 선택 조합의 점검 기준 커버리지 525/22,484 = 2.3349937733%, 일봉 대체 종목·세션 285/292를 확인했다(§7).** 이 점검 비율을 전체 분봉 행 누락률이나 모든 구간의 완전성 비율로 바꿔 해석하지 않는다.

학습의 완료 원장은 997건, 확인 원판단은 360건이고 모두 2026-10-08~10-30에 분포한다. 평가의 완료 원장은 975건, 확인 원판단은 663건으로 2026-11-02~12-02에 분포한다. 평가 원장 최초일 11-02와 장전 보고서 관측 시작 11-04를 혼동하지 않는다.

## 4. 관문 명칭과 상태를 읽는 방법

`C1`, `C3`, `C5`는 검증 스프린트의 작업 식별자다. C1 보고서의 **“게이트 0”**은 신호 수준 알파 감사의 내부 판정명이다. 자동매매 준비도 규격의 관문 번호는 별도 체계다. 준비도 코드 `tradingagents/execution/autotrading_readiness.py`는 `gates["0"]`에 측정 신뢰 평가기, `gates["1"]`에 신호 감사 평가기를 연결한다. 따라서 **C1 내부 Gate 0의 결과는 readiness 관문 1(신호 우위)에 대응**한다. readiness 관문 0은 별개의 **측정 신뢰**다. 이 명칭 매핑은 네 실측 원문 외에 함께 확보한 준비도 코드와 `Docs/codex_readiness_followup_20261203_ko.md`를 대조했다.

| 표기 | 이 부록에서의 의미 | 확인 근거 |
|---|---|---|
| C1 `게이트 0 INCONCLUSIVE` | BUY·OVERWEIGHT의 5·20거래일 후보 대비 비용 차감 초과수익을 현재 표본으로 판정할 수 없음 | E1, E2, E4 |
| readiness 관문 0 — 측정 신뢰 | 재현 근거와 shadow 대사 등을 확인하는 별도 관문 | 준비도 코드 `_measurement_gate` 및 `gates["0"]` |
| readiness 관문 1 — 신호 우위 | C1 감사 결과를 읽는 관문. 내부 verdict `INCONCLUSIVE`는 readiness status `UNKNOWN`으로 표시 | 준비도 코드 `_signal_gate` 및 `gates["1"]` |
| E4 `BLOCKED 0건` | 스프린트의 구현·머지 작업 상태 | 투자 준비도 통과나 실주문 허용과 동일하지 않음 |
| `MEASURED` | 해당 계산 결과가 산출됐다는 상태 | 그 옆의 가격 근거·표본·완전성 제약을 별도로 확인해야 함 |
| `MINUTE_PARTIAL_RESEARCH_ONLY` | 불완전한 분봉 자료를 쓰는 연구용 근거 등급 | 완전한 체결 검증·실전 승격 근거로 확대하지 않음 |

readiness의 `BLOCKED_BY_GATE_0`는 번호 순서상 최초로 PASS가 아닌 준비도 관문이 **측정 신뢰(0)**라는 뜻이다. C1 내부 Gate 0만을 이유로 붙인 상태명이라고 해석하지 않는다. 모의투자 왕복 PASS 및 운영 상태 `BLOCKED_BY_GATE_0`의 최신 값은 이 네 파일의 완전한 공통 필드로 들어 있지 않다. 해당 상태의 최종 출처는 본문에서 별도 확인한 최신 준비도·운영 스냅숏으로 제시하고, 이 부록의 C1 내부 판정과 혼동하지 않는다.

## 5. 코드·입력·결과 계보

아래 표는 **네 보고서 원문에 적혀 있는 SHA**를 옮긴 것이다. 별도로 실제 원본 JSON 파일에서 읽은 SHA-256·수정 시각 및 C5 결과 해시의 대조는 §7에 구분해 기록했다.

| 대상 | 원문 기록 |
|---|---|
| C1 코드 HEAD | `74a0117f14be6f3d8c4631d6c727bd9d74cd1509` |
| C1 작업트리 | dirty `False` |
| C5 코드 revision | `bcb60485f78f81dc04732e66a46f66a692d67e48` |
| C5 작업트리 | code_revision_dirty `false` |
| E4 2026-12-03 04:49 KST 시점 로컬 main | `d86d3d3191f670f8912f91d6e7eb51086e346c2a` |
| C5 사전등록 1 | `d54c5db7a9a83e12df0004b2ad142c0904bdc57a` |
| C5 사전등록 정정 2 | `6e9031d1eb9f4174fc62ab067170ba704267750c` |

| SHA-256 대상 | 원문 값 |
|---|---|
| C1 KR 가격 입력 | `e591c40d4b0bf02c223a17f74d4cd50d203934364660bc0e21f61b4f5b0102bd` |
| C1 KR 원장 입력 | `add7a1d344dbd396d316fa5d41f9724c6589308ed5d3b782ca40b37b821d6ccc` |
| C1 US 가격 입력 | `9604978eb00780797cb8d4f6b9efd2357ed9ffbf19027c748da6ec793a3365eb` |
| C1 US 원장 입력 | `27635c1e78e7cf32391260f317d35492b3fdceefb9e4fdd0a0b23a37a611b654` |
| C5 16격자 | `0ae52feae714085eab8e1a3fc81476bc4a54a3af344a542f5d802e8301d8c61e` |
| C5 daily_file | `5c3d5e2a4cfe0f5be5fdce47bcad6d52eb19b918ce9da4c89cdaf51cc115505b` |
| C5 archive_manifest | `277e9b4d4e032eb4815b8964d2d9068b8468ff76e1a7a6cc3d4fba42e4c95df7` |
| C5 replay_sources | `6bf8254b9d0674d4b716a9a34bfdb484839a29b1d44fa8d8afdb52536a1dfa7d` |
| C5 lineage | `13e24f733011d1acba13294e9b47c6ddd467a1cc78464341e27416e321c99108` |
| C5 training_minute_inputs | `null` — 해시 미기록. 빈 파일의 해시와 다름 |
| C5 evaluation_minute_inputs | `67b263228e5f300aed09828a48d4ba36b42a348707369450ccf1043ac7bfb3bb` |
| C3 결과(E4 기록) | `c454c24a35d6fc3455c70df8389466801c67fd4b56d62eefa2cb8f1dff15b38f` |
| C5 결과(E4 기록) | `1635a80e0f9d168ffb02263e440bbac33746fe109669f0930b05869d9c7ba4c4` |

학습 분봉 입력 해시가 `null`인 사실만으로, 실제 어떤 가격 경로가 얼마나 쓰였는지까지 단정하지 않는다. 관련 평가 코드·JSON의 가격 근거 필드를 함께 대조해야 한다.

## 6. 원문에서 이미 인정한 미해결 제한

E4의 C6 검토 결과에는 다음 제한이 남아 있다고 기록되어 있다.

- 혼합 원장·재시도·재분석의 모집단, 한 후보 집합 안에서 서로 다른 진입일.
- 20거래일 블록 가장자리의 낮은 가중치, 날짜 집중 표본, 판단일과 진입일 차이. 원문은 “30건이 이틀에 집중될 수 있다”고 명시한다.
- 기존 일봉 단독 모드의 개장 직후 판단 시가 소급, 재발행 TTL, 선택적 재분석의 증거 파일 누락. C3 비교·C5는 장전 컷오프를 적용한다.
- 기존 C4 산출물의 결측일 처리. C5는 기말 시세 결측 및 무체결 대조군의 순수익을 비운다.
- 분할에 따른 보유 수량, 중간 지수 결측에 따른 최대낙폭 왜곡.

C1의 원문 한계도 중요하다. 원판단 이후 첫 정규장 시가 진입을 사용하며, 조건부 행동·손절·목표·슬롯을 체결에 반영하지 않는다. 후보 증거 또는 해당 보유기간 가격이 없으면 후보 비교와 Gate 표본에서 제외한다. 비용 차감 지표의 비교 상대는 세전·비용 차감 전 수익률이라고 적혀 있다. 따라서 **C1은 완전한 계좌 수익률 비교가 아니다.**

## 7. 원본 JSON 추가 검증 — 2026-12-06 재열람

### 7.1 원본 파일 해시와 시각

후속 확인에서는 실제 원본 JSON 파일을 읽고, 해당 파일의 SHA-256과 UTC 수정 시각을 함께 확보했다. 집계 결과를 `verified_result_statistics_20261206.json`에 보존했다. 이 파일은 **원본 JSON 세 개에서 추출한 검증용 통계**이며, 원본 전체 내용을 모두 복제한 파일이라고 표시하지 않는다. 새 집계가 만들어진 날과 기존 실험이 실행된 날을 구분한다.

| 원본 | 실제 파일 경로 | 원본 수정 시각(UTC) | 한국시간 환산 |
|---|---|---|---|
| KR | `G:\TradingAgentsData\research\signal-alpha-offline-20261203\KR\signal_alpha.json` | `2026-12-02T18:00:32.5846528Z` | 2026-12-03 03:00:32.5846528 KST |
| US | `G:\TradingAgentsData\research\signal-alpha-offline-20261203\US\signal_alpha.json` | `2026-12-02T18:01:40.8030910Z` | 2026-12-03 03:01:40.8030910 KST |
| C5 | `G:\TradingAgentsData\research\exit-design-20261203\exit_design_study.json` | `2026-12-03T06:35:24.8127040Z` | 2026-12-03 15:35:24.8127040 KST |

| 원본 | 실제 파일 SHA-256 |
|---|---|
| KR | `1A44A5E119696CB6653789BB2272431D1D4D71302F79E1B602BA69E113C130EA` |
| US | `769078270BDF14AA9002539F87729048DA27501B3B7BD74059A1919E82D0ED5B` |
| C5 | `1635A80E0F9D168FFB02263E440BBAC33746FE109669F0930B05869D9C7BA4C4` |

C5 실제 JSON 파일 해시는 E4에 기록된 결과 해시 `1635a80e0f9d168ffb02263e440bbac33746fe109669f0930b05869d9c7ba4c4`와 일치한다(대소문자 표기만 다름). C1의 위 두 해시는 **감사 결과 JSON 파일의 해시**다. §5의 가격·원장 입력 해시와 대상이 다르다.

파일 수정 시각은 해당 파일의 메타데이터다. 이 시각을 모든 원자료 수신 시각, 모델 실행 시각 또는 사전등록 시각으로 대신 사용하지 않는다.

### 7.2 C1 등급·즉시 행동·조건부 행동의 실제 분포

추가 집계에서 두 시장 모두 `cohort_only_count = 0`, `raw_selected_count = 0`, `score_present_count = 0`을 확인했다. 여기서 `raw_selected_count`는 **감사 결과 `records` 안에서 BUY·OVERWEIGHT를 고른 수**를 뜻하며, 원본 LLM 토큰 전체를 새로 파싱했다는 뜻이 아니다. 따라서 매수 표본 0을 후보 증거 누락 때문이라고만 설명할 수 없다. 후보 비교 적격 여부를 따지기 전 기록 분포에서도 선택 등급이 없다.

| 등급 | KR | US |
|---|---:|---:|
| BUY | 0 | 0 |
| OVERWEIGHT | 0 | 0 |
| HOLD | 733 | 965 |
| UNDERWEIGHT | 257 | 137 |
| SELL | 0 | 0 |
| NO_TRADE | 3 | 2 |
| 합계 | 993 | 1,104 |

교차 집계 열 순서는 실제 집계 명령의 `rating, entry_action, conditional_entry_action`이다.

| 등급 | 즉시 행동 | 조건부 행동 | KR | US |
|---|---|---|---:|---:|
| HOLD | WAIT | NONE | 410 | 507 |
| HOLD | WAIT | STARTER | 323 | 458 |
| UNDERWEIGHT | WAIT | NONE | 257 | 137 |
| NO_TRADE | WAIT | NONE | 3 | 2 |

**KR 323건, US 458건은 HOLD / WAIT / STARTER**다. 이는 현재 즉시 매수 판단과 조건부 첫 진입 의향이 분리되어 있음을 보여준다. 조건 충족 여부를 따로 재생하지 않은 상태에서 이 기록을 실제 매수로 바꾸거나 C1 BUY 표본에 합산하지 않는다. 반대로 이를 모두 매수 의향이 전혀 없는 원문이라고 간주해서도 안 된다.

`score_present_count = 0`은 현재 감사 기록에서 사용 가능한 유한한 점수가 없다는 뜻이다. 순위 IC나 상위·하위 점수군 비교의 0개 표본을 “점수의 예측력이 0”이라고 해석하지 않는다.

### 7.3 원장 탐색·채택 과정의 집계

다음은 원본 JSON의 `inventory`를 그대로 옮긴 것이다. **실행 단위와 행 단위가 섞여 있고, 서로 중첩될 수 있으므로 한 표의 수치를 모두 더해 단일 탈락 분모를 만들지 않는다.** 특히 `채택 원판단`과 최종 `records_count`는 다른 단계의 집계다. KR 1,023→993, US 1,131→1,104의 차이를 추가 계보 확인 없이 특정 원인으로 단정하지 않는다.

| inventory 항목 | KR | US |
|---|---:|---:|
| 오버레이 실행 | 3294 | 3294 |
| 원분석·재시도 실행 | 84 | 55 |
| 판단 생성 실패 행 | 88 | 84 |
| 재시도에서 복사·재발행된 행 | 1078 | 226 |
| 완료 원장 없음 | 21 | 21 |
| 완료 시각·원장 미확인 실행 | 4 | 4 |
| 원분석 출처 미확인 행 | 217 | 180 |
| 원판단·아티팩트 검증 실패 행 | 1 | 1 |
| 오버레이 행 | 113 | 28 |
| 채택 원판단 | 1023 | 1131 |
| 재시도에서 새로 완료된 원판단 | 21 | 7 |

### 7.4 C5 학습·선택·분봉 근거의 정밀 수치

| 항목 | 원본 JSON 값 |
|---|---:|
| 학습 DSR | 0.0048662821702707875 |
| DSR 설정 수 | 16 |
| DSR 관측 수 | 16 |
| 선택 조합 진입 수 | 21 |
| 선택 조합 청산 수 | 15 |
| 기말 미청산 포지션 수 | 6 |
| 선택 조합 순수익률 | 1.9676160847500235% |
| 평균 노출 | 25.11851617909093% |
| 이익계수 | 1.7417957577898047 |
| 평균 손익비 | 0.8708978788949022 |
| 승률 | 66.66666666666666% |
| 예상 점검 수 | 22,484 |
| 완성된 봉이 있는 점검 | 532 |
| 다음 시가가 있는 점검 | 525 |
| 커버된 점검 | 525 |
| 커버리지 비율 | 0.023349937733499377 = 2.3349937733% |
| 종목·세션 수 | 292 |
| 일봉 대체 종목·세션 수 | 285 |
| 일봉 대체 비율(직접 계산) | 97.6027397260% |
| 다음 시가 없는 신호 수 | 0 |

**평가 선택 조합의 분봉 점검 커버리지는 2.3349937733%이며, 292개 종목·세션 중 285개에서 일봉 대체가 기록되어 있다.** 단순히 “일부 분봉이 부족하다”는 표현보다 제한이 크다. 다만 525/22,484는 코드가 정의한 점검 단위 비율이므로 분봉 행 전체의 보존률, 청산 15건 중 검증 완료 비율, 티커 292종목의 비율로 바꾸어 말하지 않는다. `signals_without_next_open=0`도 충분한 분봉 관측이 있었다는 증거로 대신 쓸 수 없다.

평균 노출이 약 25.12%라는 사실은 평가 기간에 현금이 상당 부분 남아 있었음을 보여준다. ETF와의 +10.4661%p 차이가 종목 선택력·매매 시점·현금 비중 중 무엇에서 왔는지 이 수치만으로 분해할 수 없다. 별도의 동일 노출 비교와 계좌 NAV 분해가 필요하다.

순수 규칙 대조군은 `entries=0`, `closed_trades=0`, `net_return_pct=null`, `minute_coverage.ratio=null`이다. 선택 조합의 실현 청산 15건만으로 기말 미청산 6개를 포함하는 전체 계좌 성과를 대표해서도 안 된다.

DSR의 입력은 설정 16개·관측 16개이며, 이 짧은 학습 자료에서 얻은 0.0048662821702707875를 평가 구간의 성공 확률로 변환하지 않는다.

### 7.5 ETF 비용 한 항목 제거의 산술 민감도 — 전체 재실험 아님

원본 ETF 기준은 `069500`, 시작자금 10,000,000원, 수량 108주, 원시 진입가 91,660원, 기말 종가 84,135원이다. 진입 시각은 `2026-11-04T00:01:00+00:00`(09:01 KST)이며 21세션의 종가가 있다. 보고된 ETF 비용 차감 수익률은 **-8.498501365949995%**다.

C5 정책의 수수료 5bp, 슬리피지 5bp, 국내 매도세 20bp가 ETF 비용 계산에도 적용된 경로를 확인한 뒤, **ETF의 매도세 20bp 항목만 제거한다고 가정**하면 그 차이는 다음과 같다. 이 계산은 세제의 법적 검증을 대신하지 않으며, 분배금·체결·노출·다른 비용을 보정한 최종 벤치마크도 아니다.

```text
제거할 매도세 금액
= 108 × 84,135 × (1 − 0.0005) × 0.002
= 18,164.07342원

수익률 변화(%p)
= 18,164.07342 / 10,000,000 × 100
= 0.181640734200%p

해당 한 항목만 제거한 가정상 ETF 수익률
= -8.498501365949995 + 0.181640734200
= -8.316860631749995%

전략 수익률을 그대로 둔 가정상 ETF 대비 차이
= 1.9676160847500235 − (-8.316860631749995)
= 10.2844767165000185%p
```

반올림하면 ETF **−8.4985% → −8.3169%**, 단순 초과수익 **+10.4661%p → +10.2845%p**다. 이는 기존 수량·기말 가격·슬리피지를 고정한 **단일 비용 항목의 산술 민감도**이며, 전체 평가를 다시 실행하거나 규칙 대조군을 복구한 결과가 아니다. 주식 전략 자체의 세금과 수익률은 이 계산에서 바꾸지 않았다.

### 7.6 시간 필드 검증 주의

KR `source_run_id` 문자열의 시각은 로컬 KST 기준이고 `opened_at` 등은 UTC 오프셋이 명시된 시각이다. 두 문자열을 같은 시간대로 가정해 직접 비교하면 잘못된 선후관계를 만들 수 있으므로, 시간대 정규화와 실제 공개·완료 시각을 대조하기 전에는 미래정보 이용으로 판정하지 않는다. 이번 추가 집계의 run ID 문자열만으로 확정된 look-ahead 결함을 주장하지 않는다.

### 7.7 산출물 계보

추출 JSON은 최종 증거 파일과 함께 보존했고, `TradingAgents_evidence_manifest_20261206.json`에 이 부록과 추출 JSON의 파일명·바이트 수·SHA-256, 원본 JSON 세 개의 경로·해시·수정 시각을 기록했다. 산출물 해시는 원본 데이터 해시와 별개다. 원본 C5 결과 해시가 E4와 일치한다는 대조는 위 §7.1과 같이 수행했다.

## 8. 원문 보존 부록을 읽는 방법

이하에는 사용자가 보유한 연구 자료에서 가져온 원문을 보존한다. 읽기 도구의 줄 수 안내만 제거하고, 본문 제목 수준만 이 문서의 하위 절로 이동했다. C5의 **16개 평가 조합과 기존 학습 선택 표시를 그대로 보존**한다. 평가 결과를 본 뒤 다른 조합을 새 최종안으로 선택하지 않았다. E4의 명령은 당시 재현 안내의 인용이며, 이번 분석에서 신규 수집·실행하라는 지시가 아니다.


## 부록 1. E1 국내 C1 원문

### 신호 수준 알파 감사

KR · 2026-09-01 ~ 2026-12-01 · 정산 기준 2026-12-02T15:00:00+00:00
원판단 993건 · 게이트 0 **INCONCLUSIVE**

코드 HEAD `74a0117f14be6f3d8c4631d6c727bd9d74cd1509` · dirty `False`
가격 입력 SHA-256 `e591c40d4b0bf02c223a17f74d4cd50d203934364660bc0e21f61b4f5b0102bd`
원장 입력 SHA-256 `add7a1d344dbd396d316fa5d41f9724c6589308ed5d3b782ca40b37b821d6ccc`
시장 기준 069500.KS · 진입 비용 10 bp · 청산 비용 30 bp
20거래일 블록 · 재표집 2,000회 · 시드 20261203 · 최소 표본 30

#### BUY + OVERWEIGHT 게이트

| 보유 거래일 | 후보 대비 비용 차감 평균 | 95% 구간 | 표본 | 상태 | 판정 |
|---:|---:|---:|---:|---|---|
| 5 | — | — | 0 | INSUFFICIENT | INCONCLUSIVE |
| 20 | — | — | 0 | INSUFFICIENT | INCONCLUSIVE |

두 기간 모두 하한이 0 이상이면 PASS, 어느 한 기간의 상한이 0 미만이면 FAIL이다.
그 외는 INCONCLUSIVE다.

#### 후보 비교 검증

| 거래일 | 후보 비교 상태 | 실행 수 |
|---:|---|---:|
| 1 | INCOMPLETE_COHORT_EVIDENCE | 50 |
| 1 | SCORED | 19 |
| 1 | TOO_FEW_CANDIDATES | 2 |
| 5 | INCOMPLETE_COHORT_EVIDENCE | 50 |
| 5 | PENDING | 2 |
| 5 | PRICE_MISSING | 1 |
| 5 | SCORED | 16 |
| 5 | TOO_FEW_CANDIDATES | 2 |
| 10 | INCOMPLETE_COHORT_EVIDENCE | 50 |
| 10 | PENDING | 4 |
| 10 | SCORED | 15 |
| 10 | TOO_FEW_CANDIDATES | 2 |
| 20 | INCOMPLETE_COHORT_EVIDENCE | 50 |
| 20 | PENDING | 8 |
| 20 | SCORED | 11 |
| 20 | TOO_FEW_CANDIDATES | 2 |

후보 증거 결측 실행 50건

| 사유 | 건수 |
|---|---:|
| ANALYSIS_UNVERIFIED | 88 |
| JUDGMENT_UNVERIFIED | 1 |

복수 실행의 후보 소속을 확정할 수 없는 원판단 0건

실행별 후보 티커와 확인·정산 개수는 JSON의 `cohort_diagnostics`에 기록한다.

#### 전체 지표

| 거래일 | 등급 | 후보 대비 평균 | 중앙값 | 표본 | 상태 |
|---:|---|---:|---:|---:|---|
| 1 | BUY | — | — | 0 | INSUFFICIENT |
| 1 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 1 | HOLD | -0.14% | -0.21% | 349 | OK |
| 1 | UNDERWEIGHT | 0.36% | -0.23% | 138 | OK |
| 1 | SELL | — | — | 0 | INSUFFICIENT |
| 1 | NO_TRADE | — | — | 0 | INSUFFICIENT |
| 1 | REVIEW | — | — | 0 | INSUFFICIENT |
| 5 | BUY | — | — | 0 | INSUFFICIENT |
| 5 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 5 | HOLD | -0.42% | -0.46% | 293 | OK |
| 5 | UNDERWEIGHT | 0.93% | 0.11% | 132 | OK |
| 5 | SELL | — | — | 0 | INSUFFICIENT |
| 5 | NO_TRADE | — | — | 0 | INSUFFICIENT |
| 5 | REVIEW | — | — | 0 | INSUFFICIENT |
| 10 | BUY | — | — | 0 | INSUFFICIENT |
| 10 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 10 | HOLD | -0.67% | -1.05% | 264 | OK |
| 10 | UNDERWEIGHT | 1.35% | -1.25% | 131 | OK |
| 10 | SELL | — | — | 0 | INSUFFICIENT |
| 10 | NO_TRADE | — | — | 0 | INSUFFICIENT |
| 10 | REVIEW | — | — | 0 | INSUFFICIENT |
| 20 | BUY | — | — | 0 | INSUFFICIENT |
| 20 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 20 | HOLD | 0.36% | -0.81% | 190 | LIMITED_DATES |
| 20 | UNDERWEIGHT | -0.80% | -3.59% | 85 | LIMITED_DATES |
| 20 | SELL | — | — | 0 | INSUFFICIENT |
| 20 | NO_TRADE | — | — | 0 | INSUFFICIENT |
| 20 | REVIEW | — | — | 0 | INSUFFICIENT |

| 거래일 | 선택군 − 나머지 | 평균 순위 IC | 상위 − 하위 20% |
|---:|---:|---:|---:|
| 1 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |
| 5 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |
| 10 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |
| 20 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |

동일 종목의 다음 원판단에서 선택군 여부 전환 0.00% (0/875, OK)

#### 월별·국면별 BUY + OVERWEIGHT

| 구분 | 값 | 거래일 | 후보 대비 비용 차감 평균 | 표본 | 상태 |
|---|---|---:|---:|---:|---|
| 월 | 2026-10 | 1 | — | 0 | INSUFFICIENT |
| 월 | 2026-10 | 5 | — | 0 | INSUFFICIENT |
| 월 | 2026-10 | 10 | — | 0 | INSUFFICIENT |
| 월 | 2026-10 | 20 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 1 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 5 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 10 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 20 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 1 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 5 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 10 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 20 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 1 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 5 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 10 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 20 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 1 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 5 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 10 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 20 | — | 0 | INSUFFICIENT |
| 국면 | defensive | 1 | — | 0 | INSUFFICIENT |
| 국면 | defensive | 5 | — | 0 | INSUFFICIENT |
| 국면 | defensive | 10 | — | 0 | INSUFFICIENT |
| 국면 | defensive | 20 | — | 0 | INSUFFICIENT |
| 국면 | mixed | 1 | — | 0 | INSUFFICIENT |
| 국면 | mixed | 5 | — | 0 | INSUFFICIENT |
| 국면 | mixed | 10 | — | 0 | INSUFFICIENT |
| 국면 | mixed | 20 | — | 0 | INSUFFICIENT |

#### 해석 한계

- 각 종목은 원판단 이후 첫 정규장 시가로 진입하고 그 세션을 1거래일로 센다.
- 같은 실행의 원분석 후보 전체가 확인될 때 동일 가중 평균을 계산한다. 종목별 진입 세션이 다를 수 있다.
  후보 증거 또는 해당 기간 가격이 결측이면 후보 비교와 게이트 표본에서 제외한다.
- 비용 차감 지표의 비교 대상은 세전·비용 차감 전 수익률이다. 조건부 행동과 손절·목표·슬롯은 체결에 반영하지 않는다.
- 점수가 기록된 원분석만 순위 통계에 들어간다. 배치에서 추정한 국면은 모델 판단 분포의 영향을 받는다.
- 20거래일 블록 구간은 날짜 의존성을 근사한다. 표본이 30개 미만이면 INSUFFICIENT이며
  독립된 날짜 범위가 좁거나 유효한 재표집이 적으면 LIMITED_DATES로 표시한다.
- 조정 일봉의 사후 수정, 원장 선별 및 가격 결측은 결과를 바꿀 수 있다. PASS는 실제 수익성을 보장하지 않는다.

## 부록 2. E2 미국 C1 원문

### 신호 수준 알파 감사

US · 2026-09-01 ~ 2026-12-01 · 정산 기준 2026-12-02T15:00:00+00:00
원판단 1,104건 · 게이트 0 **INCONCLUSIVE**

코드 HEAD `74a0117f14be6f3d8c4631d6c727bd9d74cd1509` · dirty `False`
가격 입력 SHA-256 `9604978eb00780797cb8d4f6b9efd2357ed9ffbf19027c748da6ec793a3365eb`
원장 입력 SHA-256 `27635c1e78e7cf32391260f317d35492b3fdceefb9e4fdd0a0b23a37a611b654`
시장 기준 SPY · 진입 비용 10 bp · 청산 비용 10 bp
20거래일 블록 · 재표집 2,000회 · 시드 20261203 · 최소 표본 30

#### BUY + OVERWEIGHT 게이트

| 보유 거래일 | 후보 대비 비용 차감 평균 | 95% 구간 | 표본 | 상태 | 판정 |
|---:|---:|---:|---:|---|---|
| 5 | — | — | 0 | INSUFFICIENT | INCONCLUSIVE |
| 20 | — | — | 0 | INSUFFICIENT | INCONCLUSIVE |

두 기간 모두 하한이 0 이상이면 PASS, 어느 한 기간의 상한이 0 미만이면 FAIL이다.
그 외는 INCONCLUSIVE다.

#### 후보 비교 검증

| 거래일 | 후보 비교 상태 | 실행 수 |
|---:|---|---:|
| 1 | INCOMPLETE_COHORT_EVIDENCE | 13 |
| 1 | PRICE_MISSING | 1 |
| 1 | SCORED | 31 |
| 1 | TOO_FEW_CANDIDATES | 2 |
| 5 | INCOMPLETE_COHORT_EVIDENCE | 13 |
| 5 | PENDING | 3 |
| 5 | PRICE_MISSING | 1 |
| 5 | SCORED | 28 |
| 5 | TOO_FEW_CANDIDATES | 2 |
| 10 | INCOMPLETE_COHORT_EVIDENCE | 13 |
| 10 | PENDING | 8 |
| 10 | PRICE_MISSING | 1 |
| 10 | SCORED | 23 |
| 10 | TOO_FEW_CANDIDATES | 2 |
| 20 | INCOMPLETE_COHORT_EVIDENCE | 13 |
| 20 | PENDING | 18 |
| 20 | PRICE_MISSING | 1 |
| 20 | SCORED | 13 |
| 20 | TOO_FEW_CANDIDATES | 2 |

후보 증거 결측 실행 13건

| 사유 | 건수 |
|---|---:|
| ANALYSIS_UNVERIFIED | 80 |

복수 실행의 후보 소속을 확정할 수 없는 원판단 0건

실행별 후보 티커와 확인·정산 개수는 JSON의 `cohort_diagnostics`에 기록한다.

#### 전체 지표

| 거래일 | 등급 | 후보 대비 평균 | 중앙값 | 표본 | 상태 |
|---:|---|---:|---:|---:|---|
| 1 | BUY | — | — | 0 | INSUFFICIENT |
| 1 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 1 | HOLD | 0.08% | 0.13% | 764 | OK |
| 1 | UNDERWEIGHT | -0.53% | -0.52% | 109 | OK |
| 1 | SELL | — | — | 0 | INSUFFICIENT |
| 1 | NO_TRADE | -2.55% | -2.55% | 2 | INSUFFICIENT |
| 1 | REVIEW | — | — | 0 | INSUFFICIENT |
| 5 | BUY | — | — | 0 | INSUFFICIENT |
| 5 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 5 | HOLD | 0.16% | 0.61% | 703 | OK |
| 5 | UNDERWEIGHT | -1.23% | -1.22% | 108 | OK |
| 5 | SELL | — | — | 0 | INSUFFICIENT |
| 5 | NO_TRADE | 11.24% | 11.24% | 2 | INSUFFICIENT |
| 5 | REVIEW | — | — | 0 | INSUFFICIENT |
| 10 | BUY | — | — | 0 | INSUFFICIENT |
| 10 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 10 | HOLD | 0.28% | 1.48% | 567 | OK |
| 10 | UNDERWEIGHT | -1.63% | -1.28% | 95 | OK |
| 10 | SELL | — | — | 0 | INSUFFICIENT |
| 10 | NO_TRADE | -5.69% | -5.69% | 1 | INSUFFICIENT |
| 10 | REVIEW | — | — | 0 | INSUFFICIENT |
| 20 | BUY | — | — | 0 | INSUFFICIENT |
| 20 | OVERWEIGHT | — | — | 0 | INSUFFICIENT |
| 20 | HOLD | 0.41% | 2.77% | 336 | LIMITED_DATES |
| 20 | UNDERWEIGHT | -5.04% | -3.37% | 26 | INSUFFICIENT |
| 20 | SELL | — | — | 0 | INSUFFICIENT |
| 20 | NO_TRADE | -7.50% | -7.50% | 1 | INSUFFICIENT |
| 20 | REVIEW | — | — | 0 | INSUFFICIENT |

| 거래일 | 선택군 − 나머지 | 평균 순위 IC | 상위 − 하위 20% |
|---:|---:|---:|---:|
| 1 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |
| 5 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |
| 10 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |
| 20 | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) | — (0, INSUFFICIENT) |

동일 종목의 다음 원판단에서 선택군 여부 전환 0.00% (0/1001, OK)

#### 월별·국면별 BUY + OVERWEIGHT

| 구분 | 값 | 거래일 | 후보 대비 비용 차감 평균 | 표본 | 상태 |
|---|---|---:|---:|---:|---|
| 월 | 2026-10 | 1 | — | 0 | INSUFFICIENT |
| 월 | 2026-10 | 5 | — | 0 | INSUFFICIENT |
| 월 | 2026-10 | 10 | — | 0 | INSUFFICIENT |
| 월 | 2026-10 | 20 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 1 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 5 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 10 | — | 0 | INSUFFICIENT |
| 월 | 2026-11 | 20 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 1 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 5 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 10 | — | 0 | INSUFFICIENT |
| 월 | 2026-12 | 20 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 1 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 5 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 10 | — | 0 | INSUFFICIENT |
| 국면 | UNKNOWN | 20 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 1 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 5 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 10 | — | 0 | INSUFFICIENT |
| 국면 | constructive_but_selective | 20 | — | 0 | INSUFFICIENT |

#### 해석 한계

- 각 종목은 원판단 이후 첫 정규장 시가로 진입하고 그 세션을 1거래일로 센다.
- 같은 실행의 원분석 후보 전체가 확인될 때 동일 가중 평균을 계산한다. 종목별 진입 세션이 다를 수 있다.
  후보 증거 또는 해당 기간 가격이 결측이면 후보 비교와 게이트 표본에서 제외한다.
- 비용 차감 지표의 비교 대상은 세전·비용 차감 전 수익률이다. 조건부 행동과 손절·목표·슬롯은 체결에 반영하지 않는다.
- 점수가 기록된 원분석만 순위 통계에 들어간다. 배치에서 추정한 국면은 모델 판단 분포의 영향을 받는다.
- 20거래일 블록 구간은 날짜 의존성을 근사한다. 표본이 30개 미만이면 INSUFFICIENT이며
  독립된 날짜 범위가 좁거나 유효한 재표집이 적으면 LIMITED_DATES로 표시한다.
- 조정 일봉의 사후 수정, 원장 선별 및 가격 결측은 결과를 바꿀 수 있다. PASS는 실제 수익성을 보장하지 않는다.

## 부록 3. E3 C5 원문 — 16격자 전체와 재현 기록

### C5 청산 설계 재현

학습 선택은 `atr2.0/policy/10`이며 학습 DSR은 0.0049이다.
평가 조합은 사전등록 순서대로 나열했다. 선택 플래그는 학습 결과에서 가져왔다.

#### 학습 자료 관측

- 요청 40세션 중 개장 전 보고서 관측 11세션. 관측 시작 2026-10-08, 끝 2026-10-30. 측정 구간 16세션.
- 완료 원장 997건. 최초 2026-10-08, 최종 2026-10-30.
- 확인 원판단 360건. 최초 2026-10-08, 최종 2026-10-30.

#### 평가 자료 관측

- 요청 23세션 중 개장 전 보고서 관측 13세션. 관측 시작 2026-11-04, 끝 2026-12-02. 측정 구간 21세션.
- 완료 원장 975건. 최초 2026-11-02, 최종 2026-12-02.
- 확인 원판단 663건. 최초 2026-11-02, 최종 2026-12-02.

#### 평가 성과

ETF `069500` 비용 차감 수익률(%) -8.4985 (`MEASURED`).

| 조합 | 선택 | 상태 | 가격 근거 | 순수익 % | 노출 보정 % | 평균 손익비 | 이익계수 | 승률 % | 첫 3세션 손절 | C4 대비 %p | ETF 대비 %p | 청산 사유별 건수 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| policy/policy/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | -6.3472 | -64.5005 | 1.5976 | 0.2179 | 12.0000 | 20 | 측정 불가 | 2.1513 | 목표가 달성 3, 손절가 도달 22 |
| policy/policy/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | -6.3472 | -64.5005 | 1.5976 | 0.2179 | 12.0000 | 20 | 측정 불가 | 2.1513 | 목표가 달성 3, 손절가 도달 22 |
| policy/none/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | -5.3804 | -41.7560 | 0.4256 | 0.0405 | 8.6957 | 19 | 측정 불가 | 3.1181 | 거래일 시간청산 2, 손절가 도달 21 |
| policy/none/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | -5.3005 | -36.3122 | 측정 불가 | 0.0000 | 0.0000 | 18 | 측정 불가 | 3.1980 | 손절가 도달 20 |
| atr1.5/policy/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | -0.1724 | -0.7556 | 0.6587 | 0.9410 | 58.8235 | 4 | 측정 불가 | 8.3261 | AI 리스크 청산 (STOP_LOSS) 1, 거래일 시간청산 2, 목표가 달성 7, 손절가 도달 7 |
| atr1.5/policy/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | -0.1182 | -0.5137 | 0.7210 | 0.9270 | 56.2500 | 4 | 측정 불가 | 8.3803 | AI 리스크 청산 (STOP_LOSS) 1, 목표가 달성 8, 손절가 도달 7 |
| atr1.5/none/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 2.1302 | 8.1834 | 0.3838 | 0.3199 | 45.4545 | 2 | 측정 불가 | 10.6288 | AI 리스크 청산 (STOP_LOSS) 1, 거래일 시간청산 4, 손절가 도달 6 |
| atr1.5/none/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 2.3247 | 8.3729 | 0.0255 | 0.0042 | 14.2857 | 2 | 측정 불가 | 10.8232 | AI 리스크 청산 (STOP_LOSS) 1, 손절가 도달 6 |
| atr2.0/policy/10 | ✓ | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 1.9676 | 7.8333 | 0.8709 | 1.7418 | 66.6667 | 1 | 측정 불가 | 10.4661 | AI 리스크 청산 (STOP_LOSS) 1, 거래일 시간청산 4, 목표가 달성 7, 손절가 도달 3 |
| atr2.0/policy/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 2.1327 | 8.4285 | 0.6488 | 1.9463 | 75.0000 | 1 | 측정 불가 | 10.6312 | AI 리스크 청산 (STOP_LOSS) 1, 목표가 달성 8, 손절가 도달 3 |
| atr2.0/none/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 3.7680 | 13.3509 | 0.5306 | 0.6633 | 55.5556 | 0 | 측정 불가 | 12.2665 | AI 리스크 청산 (STOP_LOSS) 1, 거래일 시간청산 6, 손절가 도달 2 |
| atr2.0/none/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 3.3324 | 11.2922 | 0.0211 | 0.0106 | 33.3333 | 0 | 측정 불가 | 11.8309 | AI 리스크 청산 (STOP_LOSS) 1, 손절가 도달 2 |
| atr2.5/policy/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 1.9044 | 7.6041 | 0.6619 | 1.6548 | 71.4286 | 0 | 측정 불가 | 10.4029 | AI 리스크 청산 (STOP_LOSS) 1, 거래일 시간청산 4, 목표가 달성 7, 손절가 도달 2 |
| atr2.5/policy/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 2.0694 | 8.2024 | 0.4082 | 1.8367 | 81.8182 | 0 | 측정 불가 | 10.5679 | AI 리스크 청산 (STOP_LOSS) 1, 목표가 달성 8, 손절가 도달 2 |
| atr2.5/none/10 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 2.7405 | 9.9766 | 0.3590 | 0.4487 | 55.5556 | 0 | 측정 불가 | 11.2390 | AI 리스크 청산 (STOP_LOSS) 1, 거래일 시간청산 6, 손절가 도달 2 |
| atr2.5/none/20 |  | MEASURED | MINUTE_PARTIAL_RESEARCH_ONLY | 3.0458 | 10.4364 | 0.0134 | 0.0067 | 33.3333 | 0 | 측정 불가 | 11.5443 | AI 리스크 청산 (STOP_LOSS) 1, 손절가 도달 2 |
| C4 pure_rules |  | NO_CONTROL_ENTRIES | DAILY_BAR_APPROXIMATION_RESEARCH_ONLY | 측정 불가 | 측정 불가 | 측정 불가 | 측정 불가 | 측정 불가 | None | 측정 불가 | 측정 불가 | — |

#### 재현 기록

```json
{
  "code_revision": "bcb60485f78f81dc04732e66a46f66a692d67e48",
  "code_revision_dirty": false,
  "preregistration_commits": [
    "d54c5db7a9a83e12df0004b2ad142c0904bdc57a",
    "6e9031d1eb9f4174fc62ab067170ba704267750c"
  ],
  "grid_sha256": "0ae52feae714085eab8e1a3fc81476bc4a54a3af344a542f5d802e8301d8c61e",
  "input_hashes": {
    "daily_file_sha256": "5c3d5e2a4cfe0f5be5fdce47bcad6d52eb19b918ce9da4c89cdaf51cc115505b",
    "archive_manifest_sha256": "277e9b4d4e032eb4815b8964d2d9068b8468ff76e1a7a6cc3d4fba42e4c95df7",
    "replay_sources_sha256": "6bf8254b9d0674d4b716a9a34bfdb484839a29b1d44fa8d8afdb52536a1dfa7d",
    "lineage_sha256": "13e24f733011d1acba13294e9b47c6ddd467a1cc78464341e27416e321c99108",
    "training_minute_inputs_sha256": null,
    "evaluation_minute_inputs_sha256": "67b263228e5f300aed09828a48d4ba36b42a348707369450ccf1043ac7bfb3bb"
  },
  "parameters": {
    "market": "KR",
    "train_start": "2026-09-01",
    "train_end": "2026-10-31",
    "evaluation_start": "2026-11-01",
    "evaluation_end": "2026-12-02",
    "as_of": "2026-12-03T00:00:00+09:00",
    "calendar_version": "krx-csat-2024-2026-v1",
    "report_cutoff": "before_open",
    "entry_mode": "llm_gate",
    "policy": {
      "mode": "shadow",
      "enabled": true,
      "live_orders_confirmed": false,
      "live_promotion_override": "",
      "kill_switch": false,
      "max_slots": 10,
      "max_same_sector": 3,
      "kr_initial_capital": 10000000.0,
      "us_initial_capital": 10000.0,
      "micro_split_enabled": true,
      "one_share_nav_ceiling": 0.16,
      "session_entry_ttl_hours": 18,
      "buy_max_premium_pct": 3.0,
      "default_stop_loss_pct": 6.0,
      "min_stop_distance_pct": 2.0,
      "default_target_profit_pct": 14.0,
      "runner_activate_pct": 20.0,
      "runner_trail_drawdown_pct": 10.0,
      "losing_time_stop_days": 30,
      "max_daily_loss_pct": 3.0,
      "fee_bps": 5.0,
      "slippage_bps": 5.0,
      "kr_sell_tax_bps": 20.0,
      "min_vts_trades_for_live": 20,
      "telegram_enabled": false,
      "entry_mode": "llm_gate",
      "loss_reentry_cooldown_hours": 0,
      "exposure_mode": "off",
      "exposure_under_pressure_slot_ratio": 0.5,
      "exposure_correction_slot_ratio": 0.0
    },
    "archive": "G:\\TradingAgentsData\\archive",
    "daily_bars": "G:\\TradingAgentsData\\research\\replay-inputs-20261203\\daily-bars-kr.json",
    "minute_root": "G:\\TradingAgentsData\\research\\minute-bars-20261203",
    "price_basis": "unadjusted",
    "atr_sessions": 14,
    "sharpe_tie_decimals": 12,
    "minimum_sharpe_sessions": 4,
    "training_metric": "unannualized_net_daily_sharpe",
    "source_stale_since": null
  }
}
```

## 부록 4. E4 검증 스프린트 마무리 원문

### 검증 스프린트 마무리 보고

2026-12-03 04:49 KST 기준. C1~C6과 P0 수정 2건이 모두 `fork/main`에 머지됐다. 로컬 `main`은 `d86d3d3191f670f8912f91d6e7eb51086e346c2a`다.

**게이트 0은 한국과 미국 모두 `INCONCLUSIVE`다.** 2026-09-01~12-01 범위에서 검증한 원판단은 한국 993건, 미국 1,104건이다. 실제 원판단은 두 시장 모두 10-08부터 관측됐다. BUY·OVERWEIGHT가 양쪽 모두 0건이어서 5일·20거래일의 비용 차감 후보 대비 초과수익을 추정할 수 없었다. 저장된 가격을 사용한 오프라인 재생에서 개별 신호, 집계와 판정이 같았다.

#### 1. 작업 상태

| 작업 | 상태 | PR | 검수 결과 |
|---|---|---|---|
| C1 신호 알파 감사 | MERGED | [#608](https://github.com/nornen0202/TradingAgents/pull/608), [#612](https://github.com/nornen0202/TradingAgents/pull/612) | 후보 누락·중복 원장 수정. 120개 신호와 가격을 고정한 중복 입력 두 개에서 모두 같은 FAIL을 확인했다. |
| C2 분봉 수집기 | MERGED | [#610](https://github.com/nornen0202/TradingAgents/pull/610) | 12-02 한국 40종목 15,218분봉, 11-30·12-01 미국 SPY 각 391분봉을 실제 저장하고 체크섬을 검증했다. |
| C3 분봉 재생 | MERGED | [#613](https://github.com/nornen0202/TradingAgents/pull/613) | 최신 main 통합 141개 통과. 다음 봉 시가 100→110에도 직전 점검 수량 7,483주가 같았고 과도한 갭에는 현금 부족으로 미체결됐다. 기본 일봉 수치와 체결 해시가 같았다. |
| C4 순수 규칙 대조군 | MERGED | [#609](https://github.com/nornen0202/TradingAgents/pull/609), [#614](https://github.com/nornen0202/TradingAgents/pull/614) | 기본 3개 레인의 수치·체결·NAV 보존. 특별 개장일을 C1·C2와 연동하고 최신 C3 통합 143개 통과. |
| C5 청산 설계 연구 | MERGED | [#618](https://github.com/nornen0202/TradingAgents/pull/618) | `d54c5db7a`에서 16격자·학습 선택·동점을 고정했다. 성과 실행 전 `6e9031d1e`에서 기존 C3 진입·수량과 C4 대조군을 그대로 쓰도록 사전 정정했다. 구현 `bcb60485f` 이후 최신 main 통합 146개 통과. 별도 합성 입력에서 평가가격을 바꿔도 학습 선택이 같고, DSR은 독립 기준값 0.3543362919190058과 일치했다. |
| C6 교차 검토 | MERGED | [#611](https://github.com/nornen0202/TradingAgents/pull/611) | 문서 전용 PR과 두 P0의 실제 수정·머지를 확인한 뒤 C5를 시작했다. |

BLOCKED 0건. 각 PR은 저장소 CI 통과와 오케스트레이터의 최신 main 통합 테스트를 거쳤다. C5에서 사용한 격자 SHA-256은 `0ae52feae714085eab8e1a3fc81476bc4a54a3af344a542f5d802e8301d8c61e`다.

#### 2. C6 지적과 처리

| 우선순위 | 지적 | 처리 |
|---|---|---|
| P0 | 같은 원판단이 다른 full 원장에 복제되면 원래 후보 분모와 게이트가 달라짐 | #612에서 원장별 소속을 보존했다. 수정 전 FAIL→PASS로 바뀌던 동일 입력에서 수정 후 5일 구간이 양쪽 모두 약 −3.5531%p였다. 합성 재현 수치다. |
| P0 | KRX 수능일의 10시 시가를 09:01 체결로 기록 | #614에서 2024~2026 공시 세션을 반영했다. 2026-11-19 09:59:59 완료는 10:01 체결, 10:00 완료는 당일 미체결을 확인했다. |
| P1 | 혼합 원장·재시도·재분석의 모집단, 한 후보 집합 안의 서로 다른 진입일 | #608·#612에서 누락·중복 증거를 보완했다. 혼합 모드와 재분석 모집단, 종목별 진입일 차이는 남아 있다. |
| P1 | 20일 블록 가장자리의 저가중, 날짜 집중 표본, 판단일과 진입일 차이 | 미해결. 끝 날짜의 손실 위치에 따라 구간이 달라지고, 30건이 이틀에 집중될 수 있다. |
| P1 | 개장 직후 판단의 시가 소급, 재발행 TTL, 선택적 재분석의 증거 파일 누락 | C3 비교와 C5는 개장 전 컷오프를 적용한다. 기존 일봉 단독 모드, 재발행 TTL과 증거 파일 누락은 남아 있다. |
| P1 | 시세가 없는 날의 이전 가격 평가와 빈 대조군의 0% | C5는 기말 시세 결측과 무체결 대조군의 순수익을 비운다. 기존 C4 산출물의 결측일 처리는 남아 있다. |
| P1 | 분할에 따른 보유 수량, 중간 지수 결측에 따른 최대낙폭 왜곡 | 미해결. 해당 보유 구간의 손익과 불완전한 경로의 낙폭에는 별도 검증이 필요하다. |

전체 재현 입력과 P2 해석은 [C6 보고서](https://github.com/nornen0202/TradingAgents/blob/d86d3d3191f670f8912f91d6e7eb51086e346c2a/Docs/review_signal_audit_gpt_20261203_ko.md)에 있다.

#### 3. PC 재현 명령과 출력

PowerShell에서 실행한다. C1은 고정 가격을 재생한다. C2는 KIS 시세를 조회한다. C3·C5는 준비된 로컬 입력을 읽는다. 재실행 예시의 보고서 출력에는 `-recheck`를 붙였다.

```powershell
Set-Location C:\Projects\TradingAgents
$py = '.\.venv\Scripts\python.exe'
$A = 'G:\TradingAgentsData\archive'
$R = 'G:\TradingAgentsData\research'
$I = "$R\replay-inputs-20261203"
$M = "$R\minute-bars-20261203"
$asOf = '2026-12-03T00:00:00+09:00'

# C1 한국·미국 감사 → 시장별 signal_alpha.json, signal_alpha.ko.md
foreach ($mkt in 'KR','US') {
    & $py -m tradingagents.eval.signal_alpha_audit --archive $A --market $mkt `
      --start 2026-09-01 --end 2026-12-01 --as-of $asOf `
      --price-snapshot "$R\signal-alpha-20261203\$mkt\price-inputs.json" `
      --output-dir "$R\signal-alpha-20261203-recheck\$mkt"
}

# C2 첫 수집과 백필 → $M 아래 시장/날짜/종목 파일과 SHA-256
& $py -m tradingagents.dataflows.minute_store collect --market KR --date 2026-12-02 `
  --from-archive $A --lookback-days 5 --root $M
& $py -m tradingagents.dataflows.minute_store backfill --market US --date 2026-12-01 `
  --days 2 --tickers SPY --root $M

# C3 12-02 장전 원장 스냅샷과 비수정 일봉·분봉 → 비교 JSON과 한국어 Markdown
$oldTmpDir = $env:TMPDIR
try {
    $env:TMPDIR = "$I\scratch"
    & $py -m tradingagents.execution.autotrader_replay --market KR --start 2026-12-02 --end 2026-12-02 `
      --archive-dir "$I\reports-kr-20261202" --daily-bars "$I\daily-bars-kr-20261202-cohort.json" `
      --minute-store $M --compare-modes --out-dir "$R\replay-compare-20261203-recheck"
} finally {
    $env:TMPDIR = $oldTmpDir
}

# C5 16개 청산 조합 → exit_design_study.json, exit_design_study_ko.md
& $py -m tradingagents.execution.exit_design_study --market KR --archive $A `
  --evaluation-end 2026-12-02 --as-of $asOf --daily-bars "$I\daily-bars-kr.json" `
  --minute-root $M --output-dir "$R\exit-design-20261203-recheck"
```

원래 C1·C2 산출물은 각각 `signal-alpha-20261203/{KR,US}`와 `minute-bars-20261203`에 있다. C3 실측은 후보 영수증과 계보로 확인한 한국 장전 원장 151개, 당일 일봉 42종목과 분봉 수집본을 사용한다. C5의 한국 비수정 일봉 입력은 126종목 26,671행이다. 3종목의 초기 이력 공백이 있고, 훈련 초기인 09-01~10-07에 원본 판단이 관측되지 않았다.

보고 시점에는 C3·C5 전체 실원장 수치가 산출 중이었다. 원래 출력 폴더는 각각 `replay-compare-20261203`, `exit-design-20261203`이다. 아래에 추가되는 실측은 각 실행의 최종 JSON과 한국어 보고서가 생성된 시점의 값이다.

#### 4. 운영 범위

운영 정책·`autotrader/enabled.json`·HALT·운영 원장 DB, Windows 예약 작업 및 GitHub Actions 일정, 실계좌 주문 경로에는 이번 스프린트 변경이 없다. G: 아카이브는 읽기 전용으로 사용했다. C2 첫 수집은 수동 실행했다. 로컬 미추적 예외 3개는 커밋하지 않았으며 main의 추적 파일 변경은 0건이다.

#### C3 실측 결과

2026-12-03 06:49 KST

동일 세션·원장 입력을 확인했다. 실제 사용 보고서 150개, 분봉 커버리지 분모 없음 (0/0 점검), 근거 등급 MINUTE_PARTIAL_RESEARCH_ONLY.

기말 보유분 매도 비용을 반영한 수익률은 일봉 +0.0000%, 분봉 +0.0000%다. 청산은 각각 0건과 0건이다.

결과 SHA-256 `c454c24a35d6fc3455c70df8389466801c67fd4b56d62eefa2cb8f1dff15b38f`.

#### C5 실측 결과

2026-12-03 15:35 KST

학습의 개장 전 보고서는 11/40거래일에서 관측됐다. 평가기간의 관측 시작은 2026-11-04이다.

학습 선택은 atr2.0/policy/10, 학습 DSR은 0.00487이다. 선택 조합의 평가 순수익률 +1.9676%, C4 미측정, 지수 ETF -8.4985%.

평가 근거 등급 MINUTE_PARTIAL_RESEARCH_ONLY, 청산 15건, 첫 3거래일 가격 손절 1건.

결과 SHA-256 `1635a80e0f9d168ffb02263e440bbac33746fe109669f0930b05869d9c7ba4c4`.
