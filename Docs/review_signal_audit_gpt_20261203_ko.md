# C6 교차 검토 — 신호 알파 감사와 일봉 재현

**단계 3 전에 수정이 필요한 P0는 두 건이다.** 중복 원장이 C1 후보 평균을 바꿔 동일한 120건의 원판단으로 게이트를 뒤집었다. KRX 지연 개장일에는 C1이 진입 날짜를 잘못 고르고 C4 보고서 레인이 공식 개장 전 시각으로 시가 체결을 기록했다. 아래 수치는 합성 입력에서 계산의 차이를 드러내기 위한 값이다.

검토한 코드는 C1 [#608](https://github.com/nornen0202/TradingAgents/pull/608)과 C4 [#609](https://github.com/nornen0202/TradingAgents/pull/609)가 합쳐진 `40845b245723a1588e689521cd650e578628e580`이다. 검토 시작 시 `git status --porcelain`은 비어 있었다. 파일·줄은 이 커밋 기준이다. 실원장, 계좌, 주문 연결 없이 로컬 가격 함수·합성 원장·임시 모의 장부를 사용했다.

## #608에서 닫힌 문제

`tests/test_signal_alpha_audit.py:22`의 미국 5종목 판단에서 마지막 `EEE`의 `finished_at`만 빼고 `summary.total_tickers=5`로 두었다. 2024-11-14 하루, 정산 `2025-01-01T00:00:00Z`, 가격은 같은 파일 `_prices`를 주입했다. Git에 보관된 각 버전의 `archive_backtest.py`와 `signal_alpha_audit.py`를 함께 로드해 같은 바이트로 실행했다.

| 실행한 C1 버전 | 5거래일 후보 상태 | 후보 수 | 5거래일 게이트 표본 |
|---|---|---:|---:|
| 수정 전 `7a0257bda` | `SCORED` | 4 | 2 |
| 수정 후 `3ebd69cb1` | `INCOMPLETE_COHORT_EVIDENCE` | 5 | 0 |
| 검토 기준 `40845b245` | `INCOMPLETE_COHORT_EVIDENCE` | 5 | 0 |

세 실행의 원장 SHA-256은 `af634c67914e410718f44b3c0e8dd8c5f381984254a90841887584d8526b2298`, 가격 SHA-256은 `6c2d9c0145e3c9cdc3863121d4e37f713bd0e4803db33cc7523faed6798da571`로 같았다. 수정 후 결측 후보 때문에 실행 전체의 후보 대비 지표를 보류하고, 검증된 종목의 원시·시장 대비 수익은 보존한다. 같은 키의 *상충하는* 판단, 명시적 행 수 불일치, 가격 결측도 기존 회귀 테스트에서 보류됨을 확인했다. 다음 P0의 입력은 판단 바이트까지 **일치하는** 중복이다.

## P0-1 · 동일한 원판단을 다른 full 실행에도 기록하면 원래 후보 분모에서 종목이 사라진다

**위치** `tradingagents/eval/archive_backtest.py:204`, `tradingagents/eval/archive_backtest.py:216`, `tradingagents/eval/signal_alpha_audit.py:388`, `tradingagents/eval/signal_alpha_audit.py:215`.

매일 `b_full`이 AAA(HOLD), BBB(BUY), CCC(HOLD)를 판단한다. 먼저 정렬되는 `a_full`에 AAA의 시각·판단을 그대로 한 번 더 기록했다. 전역 키로 원판단 한 건을 남기는 과정에서 해당 행의 `source`도 하나만 남는다. `claims`는 충돌을 처리하는 데만 쓰고, 각 실행의 모집단은 남은 `source`로 재구성한다. `b_full`의 원장에는 세 행이 있고 선언 수도 3이어서 행 수 검사도 통과한다.

| 입력 | 원판단 / 선택 표본 | BBB의 후보 평균 | BBB의 5·20거래일 비용 차감 후보 초과 | 전체 판정 |
|---|---:|---:|---:|---|
| `b_full`만 | 120 / 40 | 13.3333% | −3.5531%p | `FAIL` |
| 동일 AAA를 `a_full`에도 기록 | 120 / 40 | 5.0000% | +4.7802%p | `PASS` |

**수정 제안** 원판단의 고유 키와 각 실행이 주장한 후보 키 집합을 따로 저장한다. 일치하는 원판단의 수익은 한 번 계산하고, 실행별 후보 평균에는 검증된 키를 각각 연결한다. 원본 소속을 결정할 수 없으면 해당 실행의 후보 지표를 보류한다. 새 회귀 기준은 실행 이름의 정렬순서나 사본 추가에 대한 원래 실행의 후보 수·게이트 불변성이다.

<details><summary>저장소 루트에서 재현하는 Python 입력</summary>

```python
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
from tests import test_signal_alpha_audit as fx
from tradingagents.eval.decision_scores import exchange_sessions
from tradingagents.eval.signal_alpha_audit import run_signal_alpha_audit

days = [s[0] for s in exchange_sessions("US", date(2024, 1, 3), date(2024, 3, 6))][:40]

def prices(symbol, start, end):
    close = {"AAA": 130., "BBB": 110., "CCC": 100., "SPY": 100.}[symbol]
    return pd.DataFrame({"Open": 100., "Close": close}, index=pd.bdate_range(start, end))

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    archive = root / "archive"
    for label in ("base", "duplicate"):
        for day in days:
            rows = fx._rows(day)[:3]
            for row, rating in zip(rows, ("HOLD", "BUY", "HOLD")):
                row["decision"]["rating"] = rating
            subset = rows if label == "base" else rows[:1]
            fx._run(archive, day, "b_full" if label == "base" else "a_full",
                    subset, declared_count=len(subset))
        result = run_signal_alpha_audit(archive, "US", days[0], days[-1], fx.CUTOFF,
                                        root / label, fetch=prices)
        print(label, len(result["records"]), result["gate"]["verdict"],
              result["gate"]["by_horizon"]["5"]["ci95"], result["input_hashes"])
```

공통 가격 해시는 `d269f4f7a6c04c880c1b8f0b7de65de9af516ab8fa819c1a7b2213871a20cd49`, 원장 해시는 순서대로 `d14281e10f77482a4c320c9ec627c344eddbd4da70baafeb105dc4759e935714`, `37a91dc4b26fd905da270b19fb24d79164dac349803022cc6798d689fadfc490`이다. 미국 기본 비용은 진입·청산 각 10bp, 블록은 20거래일, 시드는 `20261203`, 반복은 2,000회다.

</details>

## P0-2 · KRX 지연 개장일의 가격 사용 시각이 한 시간 빠르다

**위치** `tradingagents/eval/decision_scores.py:29`, `tradingagents/eval/signal_alpha_audit.py:105`, `tradingagents/execution/autotrader_replay.py:210`, `tradingagents/execution/autotrader_replay.py:545`. 휴장일 추가 처리는 `tradingagents/scheduled/market_calendar.py:19`에 있다.

2026-11-19 주식 정규장은 10:00~16:30 KST였다. 설치된 `exchange-calendars 4.13.2`의 XKRX와 이를 사용하는 두 경로는 09:00~15:30을 반환한다. 비교한 2024-11-14에도 같은 차이가 있다. [KRX 2026년 거래시간 공시](https://kind.krx.co.kr/external/2026/11/05/000141/20261105000216/99303.htm) · [KRX 2024년 거래시간 공시](https://kind.krx.co.kr/external/2024/10/31/000086/20241031000185/99303.htm)

| 2026-11-19 합성 입력 | 관측 | 정규장 기준 기대값 |
|---|---|---|
| C1 원판단 완료 08:45 KST | 당일 09:00 진입으로 기록 | 당일 10:00 |
| C1 원판단 완료 09:30 KST | 11월 20일 09:00 진입 | 당일 10:00 |
| C4 보고서 08:45 완료, `reports_at_open=True`, 시가 10,000원 | 당일 09:01에 시가 기준 매수 | 10시 시가를 이용하는 모의 체결은 공식 개장 이후 |

**재현** `evaluation_sessions("KR", "2026-11-19", 1, published_at=datetime.fromisoformat("2026-11-19T09:30:00+09:00"))`와 `_sessions("KR", date(2026,11,19), date(2026,11,19))`로 달력 경계를 확인할 수 있다. C4는 `tests/execution/test_rules_lanes.py:68`의 `_run`과 `_cand("111111", 10000)`, 당일 `Bar(10000,10010,9990,10000)`만 넣고 `sessions` 인자 없이 실행한다. 반면 미국 2024-03-11 09:29:59 EDT는 당일, 같은 날 13:30:00 UTC 정확히 개장 시점은 다음 날, 3월 8일 금요일 16:01 EST는 DST 전환 후 월요일 13:30 UTC로 맞았다.

C1 원장은 `005930.KS`·`000660.KS` 순서로 08:45·09:30 완료, 두 종목 모두 BUY, 기준 거래일 11월 18일, 정산 `2026-12-01T20:00:00Z`, 각 가격 100이다. 원장·가격 해시는 각각 `898d55d85641d72b656ab4b7fcd645f19452caaa87a6ab8970d36048a7212b57`, `3ed0ae547913bc67439c3a3e867cce99f0cc7b4ca66aaf815ddc3dbfb0382544`다. C4의 당일 세션 해시는 `d913259d9db313fa2c07aaf8e068c194ad50cbaadc5145979775cf10fa611ab9`이고 모의 매수 74주의 기록 시각은 `2026-11-19T00:01:00+00:00`이다.

**수정 제안** 두 연구 경로가 공통으로 참조하는 거래소별 세션 일정에 공시 기반 특별 개장·폐장 시각을 반영하고 출처 및 버전을 기록한다. 09:30, 실제 개장 직전, 정확히 10:00을 C1·C4 공통 회귀 입력으로 고정한다. 이 날짜가 들어간 기존 일봉 재현도 다시 산출해야 한다.

## P1 · 모집단과 원판단의 출처

| 대상·위치 | 재현 입력과 관측 | 수정 제안 |
|---|---|---|
| **C1의 혼합 full·재시도 원장** · `tradingagents/decision_provenance.py:10`, `tradingagents/eval/archive_backtest.py:123`, `tradingagents/eval/archive_backtest.py:192` | ① 5행·선언 5인 정상 full에서 EEE에 `research_reuse: null` 또는 `overlay_research_source: null`만 추가하면 4종목 `SCORED`, 결측 사유 0건, 게이트 표본 2건이다. ② 반대로 재시도 상위 영수증에서 AAA를 재사용, BBB·CCC를 재분석으로 선언한 뒤 AAA의 행별 영수증을 생략하고 자식 시각을 쓰면, 같은 AAA 결정이 서로 다른 완료 시각의 새 판단 두 건으로 채택된다. 원래 생성기는 복사 시 원시각과 행별 영수증을 보존한다(`tradingagents/scheduled/research_recovery.py:570`). ②는 기록이 모순될 때의 실패다. | 재사용 증거의 구조·원본 키·시각과 실행 영수증의 종목 목록을 대조한다. 출처를 검증할 수 없는 행은 실행의 증거 결측으로 처리한다. 정상 복사·종료 처리에는 새 신호 표본을 만들지 않는다. |
| **C1의 재분석 모집단** · `tradingagents/eval/archive_backtest.py:113`, `tradingagents/eval/archive_backtest.py:127`, `tradingagents/eval/signal_alpha_audit.py:186` | 부모는 AAA 성공, BBB·CCC 실패. 다음 날 자식 명단 3종목 중 AAA는 부모 원시각을 유지한 복사본, BBB·CCC만 새 판단이다. 부모는 `INCOMPLETE_COHORT_EVIDENCE`, 자식은 `SCORED`에 `candidate_tickers=[BBB,CCC]`다. 이는 재분석한 2종목의 평균이다. 별도로 단순 full의 행·선언 수를 2로 맞추되 `active_universe.selected_tickers=[AAA,BBB,CCC]`로 두어도 2종목이 `SCORED`다. 생성기는 `total_tickers=len(ticker_summaries)`로 쓴다(`tradingagents/scheduled/runner.py:718`). 두 숫자의 일치만으로 선정 명단을 복원할 수 없다. | 당시 선정 명단·재분석 명단·검증된 원판단 수를 별도 공시한다. 전체 선정 후보를 비교한다면 부모 원판단을 종목별 원시각으로 연결하거나 보류한다. 재분석 종목만 비교할 경우 별도 지표로 표시한다. 명시적 명단끼리 충돌하면 게이트에서 제외한다. |
| **C1의 서로 다른 진입 세션** · `tradingagents/eval/signal_alpha_audit.py:105`, `tradingagents/eval/signal_alpha_audit.py:215` | 2024-11-14 미국 AAA(BUY)는 14:00Z, BBB(HOLD)는 15:00Z 완료. 두 종목과 SPY에 같은 경로를 준다. 양일 시가 100, 14일 종가 110, 다음 날 종가 90. 1일 시장 초과는 둘 다 0인데 AAA의 후보 대비 비용 차감 초과는 +9.7802%p다. AAA에는 14일 상승, BBB에는 15일 하락이 들어간다. 이는 이미 문서화된 종목별 진입 방식이 만드는 날짜 효과다. | 종목 선택 효과를 해석할 때 같은 진입 세션의 포트폴리오를 별도 집계하거나, 전체 판단 완료 뒤 공통 진입 세션으로 다시 비교한다. 개장을 가로지른 실행 수와 두 추정치의 차이를 표시한다. |

## P1 · 일별 블록과 표본 부족 판정

**위치** `tradingagents/eval/signal_alpha_audit.py:235`, `tradingagents/eval/signal_alpha_audit.py:263`, `tradingagents/eval/signal_alpha_audit.py:309`, `tradingagents/execution/lane_comparison.py:58`, `tradingagents/execution/lane_comparison.py:69`.

1. **블록 경계에서 손실 날짜의 가중치가 변한다.** 연속 40세션 중 38일은 +1%, 양 끝 두 날은 −25%로 두었다. 일평균은 −0.30%다. C1의 20일 이동 블록 2,000회 구간은 [+0.35%, +1.00%]로 `OK`였고 같은 칸을 5·20일 게이트에 주면 `PASS`다. 손실을 가운데 두 날(0부터 세어 19·20번)로 옮기면 평균은 같고 구간은 [−1.60%, −0.95%]로 `FAIL`이다. C4에서도 비교 레인의 일수익을 0으로 놓았을 때 끝점 손실의 5,000회 구간은 [+0.35, +1.00]%p였다. 게이트에 합성 칸을 넣은 통계 단위 실험이다. 가능한 블록 시작점 21개 중 첫날과 마지막 날을 담는 시작점은 각각 1개뿐이다. **제안** 끝점 가중치 및 유효 블록 수를 공시하고, 짧은 계열에서 원형 블록 등 경계 보정 방법과 부호가 불일치하면 판정을 보류한다. 20일 보유 신호의 중첩을 이유로 개별 종목을 독립 재표집해서는 안 된다.
2. **관측일이 이틀이어도 `OK`다.** 40세션의 10번째와 30번째 날에 종목별 +1%를 각각 15건씩 넣으면 `n=30, n_dates=2, ci95=[1%,1%], status=OK`이며 양 기간에 넣으면 `PASS`다. 20세션 이상 벌어졌는지 검사하지만 실질 관측일 수 하한이 없다. 블록은 `decision_date`로 묶으므로 금요일 장후·월요일 장전 판단이 같은 월요일 시가에 들어가도 서로 다른 날짜로 표집될 수 있다. **제안** 신호 행 수·고유 진입 세션 수·겹치지 않는 보유 구간 수를 함께 제시한다. 시간 근거가 부족한 칸은 `LIMITED_DATES`로 두고 `entry_session` 단위 군집 결과도 확인한다.

재현은 위 P0-1의 `days`에 아래 함수를 적용한다. C1의 값은 소수 수익률이고 C4의 입력은 %p다.

```python
from tradingagents.eval.signal_alpha_audit import _Bootstrap
from tradingagents.execution.lane_comparison import _paired_interval

bootstrap = _Bootstrap(days)
for losses in ((0, 39), (19, 20)):
    points = [(day, -.25 if i in losses else .01) for i, day in enumerate(days)]
    print(bootstrap.cell(points))
    print(_paired_interval({d: v * 100 for d, v in points}, dict.fromkeys(days, 0.)))
print(bootstrap.cell([(days[9], .01)] * 15 + [(days[29], .01)] * 15))
```

C4는 동일 세션의 **일별 순자산 수익률 차이**를 먼저 만들고 이 계열을 재표집한다. 첫날 분모는 초기자본이다. 그러므로 이 구간의 단위는 일평균 %p이며 누적 수익률 차이의 구간으로 읽을 수 없다. 정상 회귀에서는 39세션 이하, 한쪽만 빠진 날짜, 같은 날 중복 순자산을 각각 구간 보류 또는 오류로 처리한다. C1의 29건 이하는 `INSUFFICIENT`이고 빈 입력의 게이트는 `INCONCLUSIVE`다.

**P2 · 양쪽에서 같은 날짜가 누락된 경우.** `tradingagents/execution/autotrader_replay.py:425`는 주입 세션의 정렬·중복·범위를 검사한다. `tradingagents/execution/lane_comparison.py:64`는 양쪽에 남은 날짜 수만 대조한다. 41개 연속 세션 중 21번째 날을 양쪽에서 빼고 나머지 순자산을 100으로 주면 `paired_sessions=40, status=ok, ci95_pct=[0,0]`다. 기본 CLI는 자체 거래소 달력을 생성한다. 사용자 지정 세션 또는 복원된 곡선을 받는 경로에서는 예상 거래일 집합을 검증하고 다일 가격 변화를 1일 블록에 넣지 않아야 한다.

## P1 · 보고서 레인의 시각과 재사용

아래 세 사례는 기존 보고서 레인과 C4가 그 레인을 재사용하는 경계를 구분하기 위한 것이다. `pure_rules` 자체는 보고서 입력 없이 실행된다.

| 대상·위치 | 재현 입력과 관측 | 수정 제안 |
|---|---|---|
| **기본 보고서 레인의 개장 직후 판단** · `tradingagents/execution/autotrader_replay.py:495`, `tradingagents/execution/autotrader_replay.py:545`, `tradingagents/execution/lane_comparison.py:124` | 2026-11-23 09:00:30 KST 완료, 시가 10,000, TTL 30시간, `_cand("111111",10000)`. 기본 재현은 당일 09:01에 10,005원으로 매수한다. 30초 전에 이미 형성된 시가에 슬리피지를 붙인 값이다. `reports_at_open=True`에서는 24일 09:01에 처음 산다. `--include-pure-rules`로 비교하면 세 보고서 레인도 엄격한 경계를 쓴다. | 기존 결과에는 `report_cutoff=tick`을 표시하고 단계 3의 모든 일봉 연구 호출자가 엄격한 경계를 명시하게 한다. 기본 호환 동작의 수익률을 엄격한 시점 비교에 합치지 않는다. |
| **full 재발행이 새 TTL을 연다** · `tradingagents/execution/prism_autotrader.py:1025`, `tradingagents/execution/prism_autotrader.py:1243`, `tradingagents/execution/autotrader_replay.py:162` | 같은 종목의 원본 완료는 위 개장 40시간 전, TTL 30시간. 원본만 또는 원본을 참조하는 08:30 `overlay_only`는 매수 0건. 같은 시각 `run_mode=full`에 `research_recovery.finalization_only=true`, `reused_tickers=[111111]`, 행별 `research_reuse`를 주면 엄격한 보고서 재현도 09:01에 74주를 산다. 일반 full을 만나면 계보 탐색이 끝나서 재사용한 종목도 자식 완료 시각을 얻는다. | 연구 재현에서 복사·최종화 종목은 검증된 부모 판단의 ID·완료 시각으로 TTL과 재진입을 계산하고 실제 신규 분석만 새 ID를 받게 한다. 단순 오버레이와 혼합 재시도의 회귀를 분리한다. |
| **선택적 재분석 증거가 임시 아카이브에서 사라진다** · `tradingagents/execution/autotrader_replay.py:256`, `tradingagents/execution/prism_autotrader.py:1034`, `tradingagents/scheduled/research_refresh.py:114` | `tests/scheduled/test_research_refresh.py:30`의 `cohort`·`revision`으로 미국 3종목 중 AAPL만 재분석. `NOW=2026-10-22T12:00Z`, 자식에 `portfolio-private/portfolio_candidates.json`을 작성하고 13:00Z 기준 `verified_revision`을 호출하면 원본 `True`, `_copy_runs(..., before=13:00Z)` 직후 사본 `False`다. 원장·후보 파일만 복사해 부모/자식 `tickers/*/{analysis,execution_contract}.json` 검증이 실패한다. 해당 계보의 신규 진입이 차단되며 보고서에 의한 보유 위험 청산은 별도 경로다. | 재현에 필요한 파일을 검증된 상대경로·해시와 함께 복사하거나, 읽기 전용 원본에서 재생 시각 기준으로 계보 영수증을 검증한다. 자식 검증 성공과 손상 입력 거절을 모두 고정한다. |

## P1 · 가격을 확인하지 못한 날짜도 C4의 수익 표본에 들어간다

**위치** `tradingagents/execution/autotrader_replay.py:529`, `tradingagents/execution/autotrader_replay.py:562`, `tradingagents/execution/autotrader_replay.py:614`, `tradingagents/execution/lane_comparison.py:46`.

KR 2024-03-04부터 40정규장, `max_slots=max_same_sector=1`, 초기자본 1,000만원을 사용했다. 005930 하나에 시작 전 180역일 내 거래일별 `_trend(10000,0.4)`를 만들고 첫 거래일 `Bar(10000,10010,9990,10000)`, 이후 39거래일은 가격을 비웠다. 069500은 전 기간 100이다. 순수 규칙은 첫날 428주를 매수했다. 마지막으로 확인한 가격 10,000원이 남은 39일 종가와 기말 예상 매도 가격을 모두 대신했다. 종가 순자산은 첫날과 마지막 날 모두 9,995,718.93원이다. 현금 레인과의 짝은 40일 전부 유효하고 일평균 차이는 −0.00107027%p, 95% 구간은 [−0.00107027, 0]%p로 `ok`였다.

가격을 전부 비우고 같은 40일에 `llm_gate`, `pure_rules`를 실행하면 기본 대표주 5개 중 편입 0개, 두 레인 거래 0건인데 `paired_sessions=40, ci95_pct=[0,0], status=ok`다. 실제 신호가 없어 현금을 보유한 날과 관측 자체가 불가능한 날을 현재 출력으로는 가르기 어렵다. 고정 명단의 시작 전 이력 필터는 미래 종가를 사용하지 않지만, 해당 시점의 전체 상장·폐지 종목을 복원하지도 않는다.

**수정 제안** 선정·편입·실제 신호 계산 가능 종목 수와 제외 사유를 남긴다. 보유 종목별 마지막 관측일·종가 결측·기말 평가 가능 여부를 일별로 전달하고, 결측일 및 그 다음 수익 구간을 정상 1일 수익으로 재표집하지 않는다. 정상적으로 현금만 보유한 세션은 유지한다. 상장폐지 정산 자료가 없으면 미평가 포지션과 잔존 노출을 공시한다.

## P1 · 주식분할과 지수 경로의 결측이 손익·낙폭을 바꾼다

| 대상·위치 | 재현 입력과 관측 | 수정 제안 |
|---|---|---|
| **보유 중 2대1 분할** · `tradingagents/execution/autotrader_replay.py:333`, `tradingagents/execution/autotrader_replay.py:619`, `tradingagents/execution/autotrader_replay.py:644` | 2026-11-23 개장 1시간 전 `_cand("111111",10000)`, 이틀간 각 일자의 OHLC가 모두 10,000 → 5,000. 이 가격 변화가 분할이라는 합성 조건에서 보유 74주의 경제적 수량은 148주가 되어야 한다. 재현은 74주 그대로 4,997.5원에 손절해 거래 −50.2249%, 계좌 −3.718%를 기록한다. `suspected_corporate_actions`는 −50% 경고만 붙인다. 실제 급락과 분할은 같은 OHLC로 구분할 수 없다. C1의 Yahoo 경로는 `auto_adjust=True`(`tradingagents/eval/decision_scores.py:51`), C4 로컬 패널은 `unadjusted`만 허용한다. 기존 기본 조회는 비수정 전략 일봉과 별도 수정 지수를 쓴다(`tradingagents/execution/autotrader_replay.py:758`). | 체결은 당시 호가 기준을 유지하고 확인된 효력일·분할비율로 수량과 주문 가격을 변환한다. 기업행사 근거가 없으면 영향받은 보유 구간·비교 수익률에 검증 보류를 표시한다. 배당·분할·지수 추종 비용 기준도 레인별로 명시한다. |
| **지수 중간 종가 결측** · `tradingagents/execution/autotrader_replay.py:294`, `tradingagents/execution/autotrader_replay.py:315` | 요청 3세션, 시가 100, 지수 종가 100→50→100. `_benchmark_summary`의 수익률 0%, MDD −50%. 가운데 봉을 빼면 `priced_sessions=2`인데도 `comparable=True`, 수익률 0%, MDD 0%다. 양 끝점 검사는 기간 수익률에는 충분하지만 경로의 낙폭까지 뒷받침하지 않는다. | 수익률과 MDD의 가용 상태를 구분한다. 중간 날짜가 누락되면 관측된 경로의 낙폭으로 표시하고 전략과의 MDD 우열 판정을 보류한다. |

## P2 · 비용과 결과 문구의 해석

**위치** `tradingagents/eval/signal_alpha_audit.py:178`, `tradingagents/eval/signal_alpha_audit.py:223`, `tradingagents/execution/autotrader_replay.py:598`, `tradingagents/execution/lane_comparison.py:157`, `tradingagents/execution/satellite_promotion.py:101`.

- **C1의 비용 기준.** 모든 종목과 지수가 보합일 때 미국 선택 종목 순수익은 `0.999 / 1.001 − 1`, 약 −0.1998%다. 후보·지수 비교군은 총수익률이므로 비용 차감 초과도 −0.1998%p다. 이것은 비용을 뺀 선택 종목이 비용 없는 기준을 이겼는지를 묻는다. 동일 회전·동일 비용 후보 바스켓 대비 종목 선택 효과는 이 입력에서 0이다. 현재 계산은 C1 문서에서 밝힌 방식이다. **제안** 표 제목에 ‘선택군 순수익 − 후보 총수익’을 쓰고, 양측 비용을 맞춘 비교를 제시할 때 별도 열로 병기한다.
- **C4의 기말 비용.** 위 428주 보유 사례에서 매수 수수료 2,141.07원은 `costs_paid`에, 매수 슬리피지는 매입가에 이미 반영됐다. 표시 수익률은 −0.043%, 기말 매도 슬리피지·수수료·세금 30bp를 가정한 청산 수익률은 −0.171%다. 일별 블록·노출 보정 분자는 전자, `excess_vs_index_pct`는 승격 측정의 보수적 수익률을 사용한다. 지수 수익이 0%여도 같은 표의 ‘수익률’과 ‘지수 대비’가 이 차이만큼 어긋날 수 있다. **제안** 종가 평가·예상 청산·지급 수수료·세금과 가격에 포함된 슬리피지를 열 제목에서 구분한다. 기말 가격이 누락된 사례의 청산액은 추정치로 표시한다.
- **연구 근거의 범위.** `tradingagents/execution/lane_comparison.py:229`의 비교표는 같은 모집단에서 LLM 판단만 바꾼 실험처럼 읽힐 수 있다. 예컨대 보고서에 111111만 있고 기본 목록에 005930만 유효하면, 레인 차이에는 두 종목 가격과 ATR 청산·수량 효과까지 합산된다. 실제 출력의 가정 문구는 이를 밝히며 빈 가격 실험도 승격 `eligible=False`였다. **제안** 표 바로 옆에 각 레인의 비교 가능 종목·거래 수와 모집단을 표시하고, 순수 규칙 대비 차이는 두 전략 전체의 차이로 설명한다.

## 영향 범위와 재검증

`0c68f1e30`의 기존 재현에도 시가를 쓰는 개장 1분 후 틱, 두 파일만 복사하는 계보 재현, 이전 가격 대체, 거래소 달력 호출이 있었다. 위 09:00:30 보고서를 같은 정책·가격으로 구 버전과 현재 기본 모드에 각각 주입했다. 세 보고서 레인 모두 청산 거래, 보유 포지션, 일별 순자산, 비용, 기말 청산 수익률, 대기 주문 상태가 일치했다. 둘 다 11월 23일 체결이고 C4 개장 기준을 켜면 세 레인 모두 24일 체결이다. C4에서 추가된 범위는 개장 기준 보고서 레인과 순수 규칙의 비교 및 일별 수익 구간이다. C1의 실행별 후보 평균·게이트 문제는 이 일봉 매매 레인의 체결 코드로 전파되지 않는다. 기존 `archive_backtest`도 `evaluation_sessions`를 공유하므로 KRX 특별 개장일은 함께 점검해야 한다.

검증 환경은 Windows, Python 3.14.3, `exchange-calendars 4.13.2`다. 아래 8개 파일의 기존 테스트 **117개 통과**, Python 3.14의 기존 LangChain/Pydantic 호환 경고 1건이었다. 테스트와 별도 합성 재현은 DNS·인터넷 소켓을 차단하고 실행했으며 접속 시도는 0건이었다. 처음에는 Windows 임시 파일 경로 길이 때문에 여러 픽스처 생성이 실패해, 같은 worktree에 짧은 확장 경로를 지정한 뒤 전체를 다시 실행했다.

```powershell
python -m pytest -q tests/test_signal_alpha_audit.py tests/test_archive_decision_backtest.py `
  tests/test_backtest_dual_score.py tests/test_calendar_access.py `
  tests/execution/test_autotrader_replay.py tests/execution/test_rules_lanes.py `
  tests/execution/test_second_review_20261202.py tests/scheduled/test_research_refresh.py
```

P0 수정 후에는 위 117개 회귀와 두 P0 재현을 함께 실행한다. 중복을 추가해도 `b_full`의 3개 후보와 판정이 보존되고, KRX 공시에 맞게 09:30 완료 판단이 당일 10시에 진입하는지 확인한다. 이 보고서에서는 실제 원장의 영향 건수·과거 성과·분봉 체결을 추정하지 않았다.
