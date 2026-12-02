# 신호 수준 알파 감사

게이트 0은 원분석에서 BUY 또는 OVERWEIGHT로 평가한 종목의 이후 수익률이 같은 실행 후보들의 평균을 웃돌았는지 측정한다. 등급이 만드는 종목 선택 효과를 보기 위해 손절, 목표가, 슬롯, 실제 체결, 조건부 행동의 발동 여부는 수익률 계산에 적용하지 않는다.

## PowerShell 실행

저장소 루트에서 실행한다. `G:\TradingAgentsData\archive`는 읽기 전용 입력이다. 결과 경로는 `G:\TradingAgentsData\research\signal-alpha-<날짜>` 아래 새 디렉터리를 사용한다. `--start`와 `--end`는 시장 현지의 판단 완료 날짜를 양끝 포함으로 선택한다. `--as-of`에는 UTC 오프셋 또는 `Z`를 포함한다. 다음 예제의 날짜는 분석할 기간에 맞게 바꾼다.

```powershell
$archive = 'G:\TradingAgentsData\archive'
$output = 'G:\TradingAgentsData\research\signal-alpha-20261203'
$asOf = '2026-12-03T00:00:00+09:00'

python -m tradingagents.eval.signal_alpha_audit --archive $archive --market KR `
    --start 2025-09-01 --end 2026-10-30 --as-of $asOf --output-dir $output
```

가격 스냅샷을 생략하면 Yahoo Finance의 조정 일봉을 읽는다. 같은 시장, 원장, 분석 기간, 정산 시각으로 재현할 때는 다음과 같이 저장된 스냅샷을 넘긴다. 가격 공급자 호출 없이 실행하며 스냅샷의 범위, 종목, SHA-256을 검증한다.

```powershell
python -m tradingagents.eval.signal_alpha_audit --archive $archive --market KR `
    --start 2025-09-01 --end 2026-10-30 --as-of $asOf `
    --output-dir "${output}-replay" --price-snapshot (Join-Path $output 'price-inputs.json')
```

| 파일 | 내용 |
|---|---|
| `signal_alpha.json` | 건별 등급과 점수·행동, 완료 시각, 중복 제거 키, 진입·청산 세션과 수익률, 후보 목록 증거, 집계, 게이트 판정. Git HEAD와 dirty 여부, 원장·가격 입력 SHA-256, 계산 파라미터를 포함한다. |
| `signal_alpha.ko.md` | 한국어 요약표와 해석 한계 |
| `price-inputs.json` | 재실행용 종목별 가격 패널과 검증 해시 |

## 표본과 수익률

- 완료 시각과 구조화 등급을 검증할 수 있는 원본 `full` 분석의 수익률을 측정한다. 시장·정규화 티커·UTC 완료 시각을 묶어 판단을 한 번만 집계한다. 오버레이, 재사용으로 표시된 판단, 종료 처리만 다시 한 실행, 원장에 명시적으로 건너뛴 분석은 후보 수에 더하지 않는다. 재시도에서 실제로 새로 완료한 판단은 포함한다.
- 서로 다른 full 원장에 같은 판단이 있으면 각 실행의 후보 소속을 `cohorts`에 보존한다. `source`는 판단 레코드의 대표 원장이며, `candidate_sources`는 감사에 포함된 실행 중 그 판단을 기록한 실행 전체다. 모든 소속의 증거가 완전하고 모든 후보 집합이 하나의 후보 집합에 포함되면, 가장 큰 집합을 기록한 실행을 `candidate_reference_sources`에 남겨 그 후보 평균을 한 번 적용한다. 겹치는 판단의 후보 집합이 서로 포함되지 않거나 여러 소속 중 증거가 불완전한 실행이 있으면 해당 판단의 후보 비교를 `AMBIGUOUS_COHORT_MEMBERSHIP`으로 보류한다. 실행별 후보 평균과 유효한 개별·시장 수익률은 확인 가능한 범위에서 기록한다.
- 종목은 완료 시각보다 **엄격히 이후**인 첫 정규장 시가에 진입한다. 개장 전 판단은 당일 진입이 가능하며 개장 시각과 같거나 장중인 판단은 다음 거래일로 넘어간다. 진입 세션을 1거래일로 세어 1·5·10·20거래일째 종가를 사용한다. 해당 세션 다음 현지 자정 이후에 일봉을 정산한다. 빈 가격, 중복 날짜, 잘못된 가격은 결측으로 처리한다.
- 시장 비교의 기준은 한국 `069500.KS`, 미국 `SPY`다. 각 종목과 동일한 진입·청산 세션으로 시장 수익률을 잰다. 후보 비교는 해당 실행의 원분석 후보 전체가 확인될 때 선택 종목을 포함한 동일 가중 평균을 사용한다. 실행이 개장이나 자정을 가로지르면 각 후보는 자기 완료 시각에 맞는 진입 세션을 사용한다. 요청 날짜 범위를 벗어난 원판단도 같은 실행의 후보 평균에 들어갈 수 있으며 `cohort_only_records`에 기록한다. 후보가 2개 미만이거나 한 종목의 필요 가격이 결측 또는 미정산이면 그 실행의 해당 보유 기간 후보 비교를 비워 둔다.
- 원장에 드러난 원분석 후보 중 완료 시각, 판단, 티커가 확인되지 않거나 같은 키의 판단이 충돌하면 실행의 후보 비교 상태는 `INCOMPLETE_COHORT_EVIDENCE`다. 원장에 선언된 행 수와 실제 수가 다를 때도 이 상태를 적용한다. 해당 실행의 후보 대비 지표와 게이트 표본을 비워 두며, 검증된 개별 수익률과 시장 대비 초과수익률은 유지한다. JSON의 `cohort_diagnostics`에 실행이 주장한 판단 키, 확인된 티커 목록, 후보 수, 검증된 후보 티커 수, 식별할 수 없는 증거 결측 건수, 사유와 기간별 가격 정산 수를 기록한다. 후보 수는 확인된 티커의 수이며 티커가 확인되지 않은 결측은 별도 집계한다.
- 기본 Autotrader 정책의 수수료와 슬리피지를 진입과 청산에 적용하고 한국은 청산에 연구용 매도세를 더한다. 현재 기본값은 수수료 5 bp, 슬리피지 5 bp, 한국 매도세 20 bp다. 비용 차감 수익률은 청산 순수취액 ÷ 진입 총지출액 − 1이다. 비용 차감 초과수익률도 비용 차감 전 시장·후보 수익률을 기준으로 한다.

## 해석

- 등급별로 평균·중앙 초과수익률과 이용 가능한 표본 수를 확인한다. 선택군은 BUY와 OVERWEIGHT이며 나머지 유효 등급을 비교군으로 사용한다. 월과 시장 국면별 지표는 같은 계산을 하위 표본에 적용한다. 국면은 원판단이나 진입 전에 확인된 배치 기록을 우선 사용하고, 배치 분포에서 추정하거나 `UNKNOWN`으로 남긴다.
- 실제 숫자 `score`가 원판단이나 원장 행에 기록된 종목만 순위에 사용한다. 점수가 없는 등급이나 신뢰도를 점수로 바꾸지 않는다. 순위 IC는 날짜별 점수와 원시 수익률의 Spearman 상관계수이며 두 변수 모두 순위 변동이 필요하다. 상·하위 각 20%는 날짜별 점수로 구성하며 경계 동점은 함께 포함한다. 양쪽이 겹치는 날은 제외한다. 두 통계는 유효한 날짜에 동일 가중한다.
- 추천 뒤집힘은 동일 종목의 연속 원판단에서 선택군 여부가 바뀐 횟수를 연속 원판단 짝의 수로 나눈 값이다. 한 종목의 첫 판단에는 비교 대상이 없다.
- 평균과 평균 차이의 95% 구간은 연속 20거래일 이동 블록의 재표집 2,000회로 계산한다. 같은 날 자료는 함께 뽑고 휴장일 판단은 다음 거래일 블록에 넣는다. 한 칸의 표본이 30개 미만이면 `INSUFFICIENT`다. 비교군이 있는 경우 양쪽 각각 30개가 필요하며, 일별 순위 통계의 단위는 날짜다. 전체 거래일이 40일 미만이거나, 한 집단의 첫 관측일과 마지막 관측일 간격이 20거래일 미만이거나, 유효 재표집이 95% 미만이면 `LIMITED_DATES`다. 두 상태에서 점추정치는 참고용으로 읽는다.
- 게이트 기준은 코드 상수로 고정되어 있다. 5·20거래일 두 기간의 BUY + OVERWEIGHT 비용 차감 후보 대비 초과수익률 95% 구간 하한이 모두 0 이상이면 `PASS`다. 어느 한 기간의 상한이 0 미만이면 `FAIL`이다. 그 외는 `INCONCLUSIVE`다.

가격 공급자의 조정 일봉은 나중에 바뀔 수 있다. 실패·제외 판단과 가격이 없는 종목이 몰리면 관측 가능한 표본이 치우칠 수 있다. 배치에서 추정한 국면은 원판단의 분포에 의존한다. 실행별 후보 구성과 진입 시각이 달라질 수 있으므로 게이트 판정은 이 원장·가격·비용 가정 아래의 신호 증거로 해석한다.

## 오프라인 검증

```powershell
python -m pytest -q tests/test_signal_alpha_audit.py tests/test_archive_decision_backtest.py tests/test_backtest_dual_score.py
python -m tradingagents.eval.signal_alpha_audit --help
```

### 중복 원장 재현

저장소 루트에서 아래 Python 코드를 실행한다. 합성 가격과 40거래일의 판단을 사용한다. 두 번 모두 원판단 120건, 5거래일 선택 표본 40건, 게이트 `FAIL`이 나와야 한다.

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
        gate = result["gate"]
        five = gate["by_horizon"]["5"]
        print(label, len(result["records"]), five["n"], gate["verdict"], five["ci95"], result["input_hashes"])
```
