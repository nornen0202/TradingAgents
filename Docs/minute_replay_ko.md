# 자동매매 분봉 재생

`autotrader_replay`의 `--price-mode minute`는 저장된 C2 정규장 1분봉에 shadow 정책을 적용한다. 비교할 일봉은 같은 종목·가격 단위의 비수정 OHLC 패널을 사용한다. 기본 `--price-mode daily`는 기존 일봉 재생이다.

## 실행

아래 경로와 날짜를 준비한 입력에 맞춘다. 아카이브에는 `runs/`를, 분봉 스토어에는 `KR/` 또는 `US/`를 직접 포함하는 상위 폴더를 지정한다.

```powershell
$Archive = 'G:\Research\archive-snapshot'
$MinuteStore = 'G:\Research\minute-bars'
$Out = 'G:\Research\replay-c3-20261203'
$DailyBars = Join-Path $Out 'daily-bars-kr.json'

python -m tradingagents.execution.autotrader_replay --market KR --start 2026-11-23 --end 2026-12-02 --archive-dir $Archive --daily-bars $DailyBars --minute-store $MinuteStore --out-dir $Out --price-mode minute

python -m tradingagents.execution.autotrader_replay --market KR --start 2026-11-23 --end 2026-12-02 --archive-dir $Archive --daily-bars $DailyBars --minute-store $MinuteStore --out-dir $Out --compare-modes
```

- 분봉 및 비교 실행은 로컬 입력만 읽는다. `--daily-bars` 생략 시 아카이브 아래의 `replay/daily-bars-kr.json` 또는 `replay/daily-bars-us.json`을 읽는다. 형식은 `market`, `price_basis: "unadjusted"`, 그리고 `ticker`, `date`(YYYY-MM-DD), `open`, `high`, `low`, `close`를 담은 `rows` 배열이다.
- `--out-dir`는 두 입력 폴더 외부의 새 경로를 사용한다. `--state-dir`가 필요하면 연구용으로 복사한 정책 파일을 지정한다. JSON과 한국어 Markdown을 각각 `-minute` 또는 `-compare-modes` 접미사로 저장한다.
- 비교는 같은 세션, 정책, 일봉 패널과 개장 전 보고서 스냅샷으로 두 모드를 실행한다. 비교의 일봉 모드에도 개장 전 컷오프를 적용한다. 단독 일봉 명령은 기존 점검 시각 컷오프를 유지한다.
- C4 대조군에는 `--entry-mode pure_rules`를 추가한다. 필요하면 `--universe`로 종목 코드의 JSON 배열을 지정한다. Python에서는 두 레인에 동일한 `price_mode="minute"`과 `minute_bars_loader(market, ticker, day)`를 전달한다.

### 비수정 일봉 패널 준비

일봉 파일이 없으면 아래 예시를 `make_daily_panel.py`로 저장한다. 패널 준비 단계에는 설정된 KIS 시세 클라이언트가 필요하다. 기존 비수정 일봉 시세 로더를 호출하며 완성된 파일로 위 재생 명령을 오프라인에서 실행한다.

```python
from datetime import date, timedelta
from pathlib import Path
import sys

from tradingagents.atomic_io import atomic_write_json
from tradingagents.execution.autotrader_replay import BENCHMARKS, kis_bars_loader
from tradingagents.execution.prism_autotrader import RULES_HISTORY_CALENDAR_DAYS

market, first, last, output, *tickers = sys.argv[1:]
market = market.upper()
start = date.fromisoformat(first) - timedelta(days=RULES_HISTORY_CALENDAR_DAYS + 10)
end = date.fromisoformat(last)
load = kis_bars_loader(adjusted=False)
rows = []
for ticker in sorted(set(tickers) | {BENCHMARKS[market]}):
    for day, bar in sorted(load(market, ticker, start, end).items()):
        rows.append({
            "ticker": ticker, "date": day.isoformat(),
            "open": bar.open, "high": bar.high, "low": bar.low, "close": bar.close,
        })
atomic_write_json(Path(output), {"market": market, "price_basis": "unadjusted", "rows": rows})
```

끝의 종목 코드 목록을 분석 보고서의 대상, 보유 종목, 순수 규칙 유니버스에 맞춘다. 로더는 지수 비교에 쓸 ETF도 같은 비수정 기준으로 받아온다. 시작일 앞의 일봉은 순수 규칙과 기술 지표의 계산에 사용된다.

```powershell
$DailyBars = Join-Path $Out 'daily-bars-kr.json'
python .\make_daily_panel.py KR 2026-11-23 2026-12-02 $DailyBars 000660 005930 035420
```

## 정책 점검과 체결

C2의 `timestamp`는 국내 KIS의 `stck_cntg_hour`와 해외 KIS의 현지 기준 시각 `xhms`를 거래소 현지 시각으로 보존한다. 재생은 C2의 완성 판정과 동일하게 해당 분의 시작으로 해석한다. 예를 들어 09:04 봉은 09:05부터 완성봉으로 사용한다. C2에 보관된 폐장 시각 봉은 이 규칙에서 완성 구간이 정규장을 벗어나므로 재생에서 제외한다. [C2 저장 계약](minute_bar_store_ko.md), [KIS 국내 백테스터](https://github.com/koreainvestment/open-trading-api/blob/main/backtester/kis_backtest/providers/kis/data.py), [KIS 해외분봉 필드](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/overseas_stock/inquire_time_itemchartprice/chk_inquire_time_itemchartprice.py)

1. 판단이 완료된 뒤 처음 열리는 정규장부터 보고서를 평가할 수 있다. 각 거래일에는 해당 개장 시각보다 앞서 완료된 보고서만 사용한다. 장중 완료된 판단은 다음 정규장에서 기존 정책의 유효기간을 적용받는다.
2. 정규장 개장 5분 뒤부터 5분 간격으로 직전 1분봉의 종가를 정책에 전달한다. KR 09:05 점검의 관측가는 09:04 봉의 종가다. 진입 조건, 손절, 목표, 추적 청산과 시간 청산은 모두 같은 shadow 정책으로 판정한다. 점검 사이에 스친 가격은 고가·저가에 남아도 정책 판정을 발동하지 않는다.
3. 매수 우선순위와 정수 주 수량을 점검 시점의 관측가, 현금, 정책 비용률로 확정한다. 같은 점검 뒤에 체결될 매도 대금, 보유 슬롯, 손익은 점검 시점에 가용하지 않다. 앞선 매수에 예약한 현금과 슬롯은 같은 점검의 후속 후보가 사용할 수 없다.
4. 09:05에 결정한 주문은 09:06 봉 시가에 정책 슬리피지를 한 번 반영해 체결한다. 수수료와 KR 매도세도 정책대로 계산한다. 예약한 후속 주문의 현금을 남긴 상태에서 전체 매수 수량을 체결할 현금이 부족하면 그 주문을 `UNFILLED_INSUFFICIENT_CASH`로 기록한다.
5. 직전 완성봉이나 정확한 다음 체결봉이 누락되면 이후 점검에서 정책을 다시 평가한다. 폐장 시각부터는 체결할 수 없다. 순수 규칙 대조군은 첫 점검 직후 대기열이 만료되므로 첫 체결봉이 누락된 경우 당일 진입을 건너뛴다. 일봉 근사 종목의 순수 규칙 대기열은 기존 개장 2분 후 만료를 적용한다.
6. 유효한 정규장 분봉이 하나도 없는 종목·날짜에만 기존 일봉 경로인 시가, 보유 종목의 저가, 목표 도달 시 목표가, 종가를 사용한다. 혼합 재생에서는 이 네 점검 시각을 분 단위로 맞춘다. 분봉이 있는 종목의 기말 평가에는 폐장까지 완성된 마지막 봉의 종가를 사용한다. 일봉과 분봉의 원본은 읽기 전용으로 취급하며, C2 파일 무결성이 깨졌으면 재생을 중단한다.

일봉만 있는 날에 `entry_conditions`를 판정할 수 있는 현재 시세는 개장 점검의 시가뿐이다. `direction=above`는 관측가가 `price_level`보다 커야 하고 `below`는 작아야 한다. 기준선과 같은 가격은 재시험의 접촉으로 기록할 수 있다. 돌파 확인에는 기준선을 넘은 후속 시세가 필요하다.

## 커버리지와 손익

| 필드 | 의미 |
| --- | --- |
| `expected_checks` | 정책이 검토한 후보, 대기열 또는 보유 이력으로 분봉을 확인한 각 종목·거래일의 점검 예정 횟수 합계. 개장 5분 뒤부터 5분 간격이며 다음 봉 시작이 폐장보다 이른 점검만 센다. |
| `checks_with_completed_bar`, `checks_with_next_open` | 직전 완성봉과 다음 정규장 체결봉이 각각 존재하는 점검 수. |
| `covered_checks`, `ratio` | 두 봉이 모두 존재하는 점검 수와 `covered_checks / expected_checks`. 분모가 0이면 비율은 `null`이다. |
| `signals_without_next_open` | 완성봉으로 정책 조건을 충족했으나 다음 시가를 확보하지 못한 신호 횟수. |
| `daily_fallback_ticker_sessions` | 정규장 유효 분봉이 없어 일봉 근사 대상으로 잡힌 종목·거래일 수. |
| `skipped_late_daily_fallback_entries` | 폐장 1분 전 일봉 대체 점검에서 시가를 참고해 매수 요건을 충족했으나 당시 체결 가능 가격이 없어 보류한 시도 횟수. 1건 이상일 때 재현 JSON 최상위에 기록한다. |

한 봉만 있는 날은 두 봉이 모두 필요한 점검을 충족하지 못한다. 비율 80% 미만 또는 분모 0이면 `MINUTE_PARTIAL_RESEARCH_ONLY`, 80% 이상이면 `MINUTE_REPLAY_RESEARCH_ONLY`다. 비율은 평가에 들어온 종목·거래일에 따라 달라진다. 80% 이상이더라도 누락된 체결과 일봉 근사가 남을 수 있다.

v1 출력의 거래별 `price_evidence`는 보유 기간 중 일봉 근사 대상일이 한 번이라도 있으면 문자열 `DAILY_FALLBACK`, 그 외에는 문자열 `MINUTE`다. `entry_execution`, `exit_execution`에 점검 시각, 관측가, 슬리피지 전 체결가 및 각 체결의 근거를 남긴다. 보유 시간(분)은 두 체결 시각 사이의 경과 시간으로 휴장 시간도 포함한다.

새로 생성한 v1 출력에는 `fill_price_evidence`도 포함된다. `entry`와 `exit`에 각각 `source`와 `observed_at`을 저장한다. 분봉 시가 체결의 관측 시각은 해당 봉의 시작 시각이다. 일봉 저가·목표가·종가 근사처럼 실제 장중 관측 시각을 확인할 수 없으면 출처에 `_UNVERIFIED_TIME`을 붙이고 관측 시각을 `null`로 둔다.

MFE와 MAE는 매수 체결가 기준으로 보유 구간 안에 완성된 분봉의 고가·저가와 체결가의 최대 유리·불리 변동을 계산한다. 매도 봉은 매도 시가에서 체결되므로 그 봉의 이후 고가·저가는 포함하지 않는다. `holding_minute_coverage`로 관측한 봉 수와 보유 중 정규장 예상 봉 수를 확인할 수 있다. 일부 봉이 빠진 값은 MFE와 MAE 절댓값의 하한이며, 보유 중 일봉 근사 대상일이 있으면 두 값은 `null`이다. 청산 사유별 표의 순손익은 수수료·세금 차감 후 금액이다.

JSON의 `experiment_manifest`에는 Git HEAD와 작업 트리 dirty 여부, 파라미터, 세션·정책·보고서·일봉 해시 및 종목·날짜별 분봉 해시가 있다. 분봉 해시는 정규장 검증을 통과해 재생에 들어온 시각과 OHLC를 시간순으로 직렬화해 계산한다. 비교 JSON은 `modes.daily`와 `modes.minute`에 각 결과와 매니페스트를 담는다.

일봉 근사는 같은 날의 고가와 저가 순서를 알 수 없다. 분봉 재생도 5분 간격 사이의 실제 체결 가능 수량, 호가 스프레드, 주문 지연을 알 수 없다. 두 결과는 측정 가정의 차이를 해석하는 연구 자료다.
