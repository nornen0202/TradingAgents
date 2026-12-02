# Codex 검증 스프린트 지시서 (2026-12-03)

이 문서는 Codex 세션 하나가 처음부터 끝까지 수행하는 작업 지시서다. 읽는 에이전트는 **오케스트레이터**이며, 아래 6개 작업(C1~C6)을 단계별로 하위 에이전트에 나눠 맡기고 결과를 검수·머지한다.

목표는 하나다. **"LLM 신호에 비용 차감 후 수익 우위가 있는가"를 판정할 도구와, 매일 쌓여야 가치가 생기는 검증 자산(분봉)을 만든다.** 기능 추가·UI·LLM 프롬프트 수정은 이 스프린트의 범위가 아니다.

배경 수치(2026-12-02 기준, G: 아카이브의 재현 결과): 수정된 main(f83595788)으로 돌린 한국 재현은 -6.40%(KODEX 200 -21.96%), 평균 투자 비중 5.1%, 청산 32건 중 손절 27건, 승률 15.6%. 손절을 손절가에 체결했다고 가정해도 -2.9%. 미국 재현(수정 전 코드)은 -7.52%(SPY -4.42%). 손실이 신호 탓인지 진입·청산 설계 탓인지 아직 구분할 수 없다.

---

## 0. 오케스트레이터 운영 규칙

### 0.1 시작 전 점검 (반드시 먼저)

1. `AGENTS.md`, `Docs/review_remediation_roadmap_20261202_ko.md`, `Docs/benchmark_lanes_promotion_ko.md`를 읽는다.
2. 진행 기록(4번)이 있으면 먼저 읽는다. `git fetch` 후 최신 main에서 시작한다. 작업 트리가 깨끗한지 확인한다. 더러우면 아무것도 고치지 말고 상태를 보고한 뒤 멈춘다.
3. **사용 한도 보호:** 한국 예약 분석(04:35~07:35 KST, GitHub Actions `daily-codex-analysis.yml`)과 PC의 Codex 자동화가 같은 Codex 사용 한도를 쓴다. 한도가 바닥나면 그날 분석이 실패하고 모의매매 전진 기록 하루를 잃는다. 따라서 현재 시각이 **KST 03:50~07:35 사이이면 새 하위 에이전트를 띄우지 않는다.** 진행 중인 것은 마무리하고 체크포인트를 남긴 뒤 멈춘다(사용자가 한도 리셋 후 같은 지시로 재개한다).
4. 진행 상태는 `.git/codex_validation_sprint_progress.md`(작업 트리 밖이라 2번의 깨끗한 작업 트리 점검에 걸리지 않음, 커밋하지 않음)에 작업별 `TODO / RUNNING / PR #n / MERGED / BLOCKED(이유)`로 기록한다. 재개 시 이 파일부터 읽고 MERGED인 작업은 다시 하지 않는다.

### 0.2 절대 규칙 (모든 하위 에이전트에게 그대로 전달)

- 실계좌 주문 경로, `autotrader/enabled.json`, HALT 파일, Windows 예약 작업, GitHub Actions 일정, 운영 원장 DB(`H:\TradingAgentsRuntime\...`)를 바꾸지 않는다. 새 기능의 기본값은 기존 동작과 같아야 한다.
- 연구·측정 코드다. 미래 데이터 참조를 막는다: 모든 신호는 판단 완료 시각 이후 첫 정규장부터만 수익을 잰다.
- 외부 API 호출 없이 도는 합성 픽스처 테스트로 정상·빈 응답·미래 날짜·누락·중복을 검증한다. 기존 테스트를 깨지 않는다.
- 결과 파일에는 `code_revision`(git HEAD + dirty 여부), 입력 해시, 파라미터를 남긴다.
- 문서는 한국어로 `Docs/`에 쓴다. 수치를 수익성 근거로 과장하지 않는다.
- 범위 밖 정리·리팩터를 하지 않는다. 다른 세션이 `tradingagents/execution/prism_autotrader.py`와 운영 런타임을 동시에 고치고 있으니 그 파일은 꼭 필요한 최소 변경만 한다.
- G: 아카이브는 **읽기 전용**이다. 쓰기는 지정된 새 출력 폴더에만 한다.

### 0.3 브랜치·PR·머지

- 작업마다 브랜치 `codex/<작업ID>-<짧은이름>` 하나, PR 하나. PR 본문에 변경 요약, 테스트 결과, 남은 한계를 쓴다.
- 이 저장소는 **CI가 통과하면 사용자에게 묻지 않고 바로 머지한다**(프로젝트 규칙). CI 실패는 원인을 고쳐 다시 푸시한다. 같은 실패가 3번 반복되면 BLOCKED로 기록하고 다음 작업으로 넘어간다.
- 같은 파일을 고치는 작업은 동시에 돌리지 않는다(아래 단계 구분이 그 장치다). 머지 직전에 main을 다시 받아 충돌을 해결하고 테스트를 다시 돌린다.

### 0.4 하위 에이전트 사용법

- 하위 에이전트(또는 병렬 작업 기능)를 쓸 수 있으면 같은 단계 안의 작업을 병렬로 맡긴다. 각 에이전트에게는 **0.2 절대 규칙 + 해당 작업 절 전체**를 전달하고, 별도 worktree/브랜치에서 일하게 한다.
- 하위 에이전트를 쓸 수 없는 환경이면 같은 순서로 직접 순차 수행한다.
- 하위 에이전트의 결과는 그대로 믿지 않는다. 오케스트레이터가 diff를 읽고, 해당 테스트를 직접 돌리고, 아래 "완료 기준"을 하나씩 확인한 뒤에 머지한다.

### 0.5 단계

| 단계 | 작업 | 병렬 | 시작 조건 |
|---|---|---|---|
| 1 | C1 신호 알파 감사, C2 분봉 수집기, C4 순수 규칙 대조군 | 3개 병렬 | 0.1 점검 통과 |
| 2 | C3 분봉 재생, C6 교차 검토 | 2개 병렬 | C3은 C2·C4 머지 후, C6은 C1·C4 머지 후 |
| 3 | C5 청산 설계 연구 하네스 | 단독 | C1·C3 머지 후 (C6에서 P0가 나오면 그 수정 먼저) |
| 4 | 마무리 보고 | - | 모든 작업 MERGED 또는 BLOCKED |

C4와 C3은 둘 다 `autotrader_replay.py`를 고치므로 C4가 먼저 머지되어야 한다.

---

## C1 — 신호 수준 알파 감사

**목적:** 매매 규칙(손절·목표·슬롯)과 분리해 "LLM이 고른 종목이 같은 날 후보 전체보다 이후에 더 올랐는가"만 잰다. 게이트 0 판정 도구다.

**재사용:** `tradingagents/eval/archive_backtest.py`의 `_judgments`(원본 판단 추출, 완료 시각 기준 포함), `tradingagents/eval/decision_scores.py`(세션 계산, 가격), `tradingagents/decision_provenance.research_origin`. 새로 만들기 전에 이 코드를 먼저 읽고 겹치는 기능을 재구현하지 않는다.

**구현:** `tradingagents/eval/signal_alpha_audit.py` + CLI
`python -m tradingagents.eval.signal_alpha_audit --archive DIR --market KR|US --start YYYY-MM-DD --end YYYY-MM-DD --as-of ISO --output-dir DIR [--price-snapshot PATH]`

1. 표본: 원본 `full` 분석만. `overlay_only`, 복사된 재시도, 재사용 판단은 원본 판단 하나로 묶는다. 중복 제거 키를 결과에 남긴다.
2. 같은 날 후보 집합 = 그 run이 분석한 전체 종목. 종목마다 rating(BUY/OVERWEIGHT/HOLD/UNDERWEIGHT/SELL/NO_TRADE/REVIEW), 있으면 점수와 action(STARTER/ADD/WAIT/`*_IF_TRIGGERED`)을 붙인다.
3. 수익: 판단 완료 뒤 첫 정규장 시가 진입, 1·5·10·20거래일 뒤 종가. 원시 수익, 시장 지수(069500 / SPY) 대비, 같은 날 후보 평균 대비 초과수익을 모두 계산한다. 편도 비용(기본 정책의 fee+slippage, 한국 매도세)을 반영한 값을 따로 낸다.
4. 지표: 등급별 평균·중앙 초과수익과 표본 수, BUY+OVERWEIGHT 대 나머지 차이, 일별 Spearman rank IC(점수가 있을 때)와 평균 IC, 상위·하위 분위 차이, 월별·시장 국면(`market_regime`)별 분해, 같은 종목 추천이 다음 원본 분석에서 뒤집힌 비율(churn).
5. 신뢰구간: 겹치는 보유 구간 때문에 표본이 독립이 아니다. 날짜 단위 20거래일 블록 부트스트랩(기본 2,000회, 시드 고정) 95% 구간. 표본 30 미만 칸은 `INSUFFICIENT`.
6. 판정(코드 상수로 고정): 비용 차감 5·20거래일 BUY+OVERWEIGHT 초과수익(후보 평균 대비)의 부트스트랩 하한 ≥ 0 이면 `PASS`, 상한 < 0 이면 `FAIL`, 나머지 `INCONCLUSIVE`. 결과에 판정과 기준을 쓴다.
7. 출력: `signal_alpha.json`, `signal_alpha.ko.md`(표와 해석 한계). 가격 입력 해시를 남기고 `--price-snapshot`으로 재사용 가능하게 한다.
8. 테스트(합성 아카이브 3일·5종목): (a) 장중 완료 판단은 다음 세션 시가부터 잰다 (b) `overlay_only`가 표본을 늘리지 않는다 (c) 미래 가격이 결과에 영향이 없다 (d) 부트스트랩이 시드 고정으로 재현된다 (e) 표본 부족 칸 표시.
9. `Docs/signal_alpha_audit_ko.md`에 PowerShell 실행법(`G:\TradingAgentsData\archive` 읽기 전용, 출력은 `G:\TradingAgentsData\research\signal-alpha-<날짜>`)과 해석 방법을 쓴다.

**완료 기준:** 테스트 통과, CLI `--help` 동작, 문서 존재, 판정 기준이 상수로 고정.

## C2 — 분봉 수집기

**목적:** 재현·연구용 분봉을 매일 모아 불변 저장소에 쌓는다. 분봉 이력은 API 보관 기간이 지나면 다시 얻기 어렵다. 주문은 없다.

1. **조사 먼저:** KIS 국내 '주식일별분봉조회'(`FHKST03010230`, `inquire-time-dailychartprice`), 기존 당일 분봉(`FHKST03010200`), 해외 분봉(`HHDFS76950200`)이 과거 며칠까지 주는지, 페이지 크기·연속조회 키·호출 제한을 `koreainvestment/open-trading-api` 공식 예제와 문서로 확인해 `Docs/minute_bar_store_ko.md`에 출처와 함께 적는다. 확인 못 한 것은 "미확인"으로 쓴다.
2. `tradingagents/dataflows/minute_store.py`: 저장 형식 `<root>/<market>/<YYYY-MM-DD>/<ticker>.jsonl.gz` + `.sha256`. 봉마다 거래소 현지 시각(타임존 포함), OHLCV, source, fetched_at. 이미 있는 날짜 파일은 덮어쓰지 않는다(내용이 다르면 conflict 파일로 남김). 정규장 밖 봉·시각 없는 봉·중복 시각은 버리고 note에 센다(기존 `dataflows/intraday/microstructure.py`의 시각 규칙과 같게).
3. `tradingagents/portfolio/kis.py`의 기존 클라이언트·토큰 캐시를 재사용해 과거 일자 분봉을 페이지로 받는 함수를 추가한다. 호출 간격 제한을 지킨다.
4. CLI: `python -m tradingagents.dataflows.minute_store collect --market KR|US --date D [--tickers ... | --from-archive DIR --lookback-days 5] --root DIR`. 종목 기본값은 그날 아카이브 후보 + shadow 보유 종목 + 지수 ETF(069500, SPY). `backfill` 하위 명령은 API가 허용하는 과거 범위만큼 거꾸로 채운다.
5. 로드 API `load_minute_bars(root, market, ticker, day) -> list[MinuteBar]`(시간순). C3이 이것을 쓴다. 인터페이스를 docstring으로 고정한다.
6. `tools/`에 PowerShell 실행 예시만 추가하고 예약 작업은 설치하지 않는다(설치는 소유자 승인 후 별도).
7. 테스트: 페이지 이어 붙이기, 중복·역순·시각 없는 봉, 정규장 경계, 덮어쓰기 방지, 해시 검증. 실제 API 호출 없이.

**완료 기준:** 테스트 통과, 문서에 API 이력 범위 조사 결과(출처 포함), `load_minute_bars` 인터페이스 고정.

## C4 — 순수 규칙 대조군 + 짝지은 신뢰구간 + 재현 메타데이터

**목적:** 로드맵 R15·Gemini P2-05의 남은 항목. 지금 레인 비교는 같은 LLM 후보 안의 진입 정책 비교라 LLM 자체의 가치를 분리하지 못한다.

1. 순수 규칙 대조군 레인 `entry_mode="pure_rules"`(기본 비활성): 모집단을 LLM 보고서 후보가 아니라 고정 유니버스(설정 파일 목록, 기본은 아카이브에 가격이 있는 시장 대표 종목)로 두고, 진입·손절·목표·수량을 `rules_signal.py`의 규칙과 ATR만으로 정한다. LLM 필드(stop, target, action, risk)를 하나도 읽지 않는다는 것을 테스트로 고정한다. 유니버스 정의의 생존 편향 한계를 문서에 쓴다.
2. `lane_comparison.py`에 이 레인을 추가하고, 레인 간 일별 수익 차이(짝지은 차이)에 20거래일 블록 부트스트랩 95% 구간(시드 고정)을 붙인다. 평균 투자 비중과 노출 보정 수익도 함께 낸다.
3. `autotrader_replay.py`의 `experiment_manifest.code_revision`이 `TRADINGAGENTS_SOURCE_SHA`가 없을 때 `null`이 되는 문제: `git rev-parse HEAD`와 작업 트리 dirty 여부로 채우고, 둘 다 실패하면 `"unknown"`과 이유를 남긴다.
4. 재현 결과에 `mfe_measurement` 필드를 추가해 일봉 근사에서는 MFE가 시가·저가·목표 근처만 관측된 하한이라는 사실을 표시한다(계산 방식은 바꾸지 않음).
5. 테스트: 순수 규칙 레인이 LLM 필드를 읽지 않음, 부트스트랩 재현성, `code_revision` 채움, 기존 레인 결과 불변.
6. `Docs/benchmark_lanes_promotion_ko.md`와 로드맵의 해당 줄을 갱신한다.

**완료 기준:** 테스트 통과, 기존 레인 출력 불변(기존 테스트로 확인), 문서 갱신.

## C3 — 분봉 재생 모드 (C2·C4 머지 후)

**목적:** 로드맵 WP-F·R03 잔여. 일봉 근사는 손절을 그날 최저가로 체결해 손실을 과장하고 같은 날 손절·목표 순서와 MFE를 알 수 없다.

1. `autotrader_replay`에 `--price-mode daily|minute`(기본 daily, 기존 결과 불변). minute 모드는 실제 shadow와 같은 5분 점검 시각마다 그 시각까지 완성된 분봉만 보고, 기존과 같은 정책 객체로 진입·손절·목표·시간 청산을 판정한다. 체결가는 점검 시각 다음 봉 시가 + 정책 슬리피지.
2. 분봉이 없는 종목·날은 그날만 일봉 근사로 내려가고 거래마다 `price_evidence = MINUTE | DAILY_FALLBACK`을 기록한다. 요약에 분봉 커버리지 비율을 내고, 80% 미만이면 `evidence_class = MINUTE_PARTIAL_RESEARCH_ONLY`.
3. MFE·MAE를 분봉 기준으로 계산하고 진입 후 시간(분), 청산 사유별 손익 분해 표를 보고서에 추가한다.
4. `--compare-modes`: 같은 입력으로 daily와 minute 결과를 나란히 낸다.
5. 테스트(합성 분봉): (a) 같은 날 손절·목표가 시간 순서대로 처리 (b) 점검 시각 이후 봉을 보지 않음 (c) 갭 하락 시 시가 체결 (d) 분봉 누락 시 `DAILY_FALLBACK` (e) daily 모드 결과가 기존과 동일.

**완료 기준:** 테스트 통과, daily 모드 회귀 없음, 문서(`Docs/minute_replay_ko.md`)에 실행법과 커버리지 해석.

## C6 — GPT 교차 검토 (C1·C4 머지 후, 코드 변경 없음)

**대상:** C1(`signal_alpha_audit`), C4(`pure_rules` 레인, 부트스트랩), `tradingagents/execution/autotrader_replay.py`.

다음을 실패 입력으로 재현 가능한 수준까지 찾는다: 미래 참조(판단 완료 시각, 장전·장후 판단, 시간대), 중복 표본(overlay·재시도·재사용), 생존 편향(후보 집합·유니버스 정의), 겹치는 수익 구간과 부트스트랩 블록 설정, 비용 누락, 수정·비수정 주가 혼용, 표본 부족 칸의 판정, 결과 문구의 과장.

각 지적에 P0/P1/P2, 파일:줄, 재현 입력, 수정 제안을 쓴다. 보고서는 `Docs/review_signal_audit_gpt_20261203_ko.md`로 PR을 연다(문서만). **P0가 있으면 오케스트레이터가 단계 3 전에 해당 작업 브랜치에서 수정 PR을 먼저 머지한다.**

## C5 — 청산 설계 연구 하네스 (C1·C3 머지 후)

**목적:** 손절 27건 중 24건이 진입 3일 안에 났다. 손절 폭이 변동성에 비해 좁은지를 과최적화 없이 검증한다. 운영 정책은 바꾸지 않는다.

1. 격자를 코드 상수로 먼저 고정하고 **결과를 보기 전에 커밋**한다. 정확히 16개 조합(4×2×2, 이 밖의 조합은 추가하지 않음): 손절 = 정책 기본 / ATR14×1.5 / ×2.0 / ×2.5, 목표 = 정책 기본 / 없음(추세 추종 + 트레일링), 시간 청산 = 10 / 20 거래일. LLM이 준 손절은 "정책 기본" 안에서만 쓴다.
2. 학습 구간 2026-09-01~10-31에서 하나를 고르고, 평가 구간 2026-11-01 이후에서만 성과를 보고한다. 평가 구간에서 다시 고르지 않는다.
3. 다중 비교 보정: Deflated Sharpe Ratio(Bailey & López de Prado) 또는 White Reality Check 중 하나를 구현하고 근거 문헌을 문서에 인용한다.
4. 조합별 비용 차감 수익, 노출 보정 수익, 손익비, 승률, 청산 사유 분해, 순수 규칙 대조군(C4)과 지수 대비 차이를 표로 낸다. C3 minute 모드가 가능하면 그것을, 아니면 daily 모드를 쓰고 `evidence_class`를 표시한다.
5. 결과가 좋아도 "운영 변경 제안"까지만 문서(`Docs/exit_design_study_ko.md`)에 쓰고 `enabled.json`은 건드리지 않는다.
6. 테스트: 격자 고정(결과 파일에 격자 해시), 평가 구간 누수 없음, 보정 통계의 알려진 예제 값.

**완료 기준:** 테스트 통과, 격자 커밋이 결과 커밋보다 앞섬(커밋 이력으로 확인 가능), 문서 존재.

---

## 4. 마무리 보고

모든 작업이 MERGED 또는 BLOCKED가 되면 다음을 한 번에 보고한다(커밋하지 않아도 됨):

1. 작업별 상태와 PR 번호, BLOCKED 이유.
2. C6에서 나온 P0/P1과 처리 여부.
3. 사용자가 PC에서 실행할 명령(읽기 전용): C1 감사(KR·US), C2 첫 수집과 backfill, C3 `--compare-modes`, C5 연구. 각 명령의 출력 폴더.
4. 이 스프린트가 하지 않은 것: 운영 정책 변경, 예약 작업 설치, 실계좌 경로.
