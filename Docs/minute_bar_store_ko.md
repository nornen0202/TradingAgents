# KIS 정규장 1분봉 보관

## KIS API 조사

2026-12-03에 한국투자증권 개발자센터의 API 가이드 및 공식 GitHub 예제를 확인했다. 보관 상한은 종목별로 실제 조회 가능한 시작일을 보장하지 않는다.

| 조회 / TR ID | 이력과 페이지 크기 | 연속 조회 |
| --- | --- | --- |
| 국내 주식일별분봉조회 `FHKST03010230` | 최대 1년 보관, 실전 시세 API 호출당 최대 120개. 모의투자는 미지원. | `FID_INPUT_DATE_1`과 `FID_INPUT_HOUR_1`로 날짜와 시각을 지정한다. 가이드에는 응답 `tr_cont=M`일 때 요청 `tr_cont=N`도 안내한다. 공식 백테스터는 같은 날짜에서 시각 기준으로 거슬러 올라간다. [가이드](https://apiportal.koreainvestment.com/apiservice-apiservice?/uapi/domestic-stock/v1/quotations/inquire-time-dailychartprice), [단건 예제](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/domestic_stock/inquire_time_dailychartprice/inquire_time_dailychartprice.py), [백테스터 예제](https://github.com/koreainvestment/open-trading-api/blob/main/backtester/kis_backtest/providers/kis/data.py) |
| 국내 주식당일분봉조회 `FHKST03010200` | 당일만, 실전·모의 호출당 최대 30개. 장중 최신 봉의 체결량은 첫 체결 전까지 이전 봉 값일 수 있다. | `FID_INPUT_HOUR_1`로 당일 기준 시각을 지정한다. 공식 예제의 요청 헤더는 초기 조회다. 전일 이력 조회는 미지원. [가이드](https://apiportal.koreainvestment.com/apiservice-apiservice?/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice), [공식 예제](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/domestic_stock/inquire_time_itemchartprice/inquire_time_itemchartprice.py) |
| 해외주식분봉조회 `HHDFS76950200` | 정규장 과거 조회 약 1개월, 호출당 최대 120개. 미국 주간거래 코드(`BAY`·`BAQ`·`BAA`)는 최대 1일치, 모의투자는 미지원. 정규장 1분봉의 보관 시작일과 종목별 완전성은 미확인. | 처음에는 `PINC=1`, `NEXT`와 `KEYB`는 공백이다. 다음부터 `NEXT=1`, `KEYB`는 직전 페이지의 가장 오래된 `xymd+xhms`에서 1분을 뺀 `YYYYMMDDHHMMSS`다. `tr_cont`를 쓰는 GitHub 예제도 있으나, 가이드의 요청 헤더 명세와 별도 공식 연속조회 예제는 `NEXT`와 `KEYB` 방식을 지정한다. [가이드](https://apiportal.koreainvestment.com/apiservice-apiservice?/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice), [함수 예제](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/overseas_stock/inquire_time_itemchartprice/inquire_time_itemchartprice.py), [연속조회 예제](https://github.com/koreainvestment/open-trading-api/blob/1570e83dac0a36365c836f97c5339a9810daf1a8/rest/get_ovsstk_chart_price.py) |

2026-04-20 기준 유량 공지는 REST 기본 한도를 앱키 기준 실전 초당 18건, 모의 초당 1건으로 안내한다. 토큰 발급은 초당 1건이고 동시 호출에는 100~150ms 간격을 권장한다. 분봉 TR별 별도 한도는 미확인이다. [KIS 유량 공지](https://apiportal.koreainvestment.com/community/10000000-0000-0011-0000-000000000001/post/d0d1a83f-6f8d-4437-9700-6d26702fd989)

## 수집과 백필

`--date`는 거래소 현지 거래일이다. `collect`는 한 거래일을 수집한다. `backfill`은 그 날짜부터 거꾸로 채운다. `--days`는 시작점에 포함되는 달력 일수다. 생략하면 실행일 기준 KR 1년, US 1개월까지 조회한다. `--days`를 지정해도 이 범위를 넘지 않는다. 휴장일과 장 마감 1분이 지나지 않은 세션은 건너뛴다.

```powershell
$ArchiveDir = 'G:\Research\archive-snapshot'
$OutputRoot = 'G:\Research\minute-bars'

python -m tradingagents.dataflows.minute_store collect --market KR --date 2026-12-02 --from-archive $ArchiveDir --lookback-days 5 --root $OutputRoot
python -m tradingagents.dataflows.minute_store backfill --market US --date 2026-12-01 --days 7 --tickers SPY AAPL --root $OutputRoot

.\tools\run_minute_store_example.ps1 -Market KR -SessionDate 2026-12-02 -ArchiveDir $ArchiveDir -OutputRoot $OutputRoot
```

- `--tickers`를 생략하면 해당 날짜를 포함해 최근 `--lookback-days`일에 완료된 같은 시장의 아카이브 후보, 정규장 중 보유 이력이 있는 shadow 종목과 ETF(`069500`, `SPY`)를 사용한다. `--from-archive` 기본값은 `TRADINGAGENTS_ARCHIVE_DIR`, 이어서 `./archive`다. 후보는 `runs/<연도>/<run_id>/run.json`과 같은 실행의 `portfolio-private/portfolio_candidates.json`에서 읽는다. 완료 시각의 현지 날짜와 수집 시작 시각을 검사한다.
- shadow 종목은 아카이브 스냅샷의 `paper/autotrader.sqlite`에서 읽기 전용으로 조회한다. 보유 시작과 청산 시각으로 보유 구간이 해당 정규장과 겹치는지 판단한다. SQLite 입력은 롤백 저널 형식의 스냅샷을 사용한다. 아카이브가 비어 있으면 ETF만 포함한다. `--tickers`를 지정하면 지정 종목을 사용한다.
- 기존 `KisClient`의 앱키 설정과 토큰 캐시를 사용한다. 수집기 인스턴스의 토큰 발급과 시세 GET은 재시도를 포함해 시작 간격을 1.05초 이상 둔다. 같은 키를 다른 프로세스와 공유할 때 적용되는 KIS 합산 한도는 별도로 고려한다. 저장 경로는 아카이브와 분리된 출력 폴더로 지정한다. 위 스크립트는 수동 실행 예시다.
- KR은 KRX 시장 코드 `J`로 장 마감 시각부터 같은 날짜의 `FID_INPUT_HOUR_1`을 줄여 페이지를 읽는다. US는 `NAS`, `NYS`, `AMS` 시세 응답으로 거래소를 찾고 종목당 한 번의 연속 조회로 필요한 날짜를 덮는다. 요청 개수는 페이지당 120이다. 비어 있는 응답은 실행 기록에 남기고 추후 재수집할 수 있다. 커서 정체나 조회 오류는 해당 요청의 오류로 보고한다.

## 저장과 읽기 계약

`<root>/<market>/<YYYY-MM-DD>/<ticker>.jsonl.gz`에는 시간순으로 한 줄에 한 봉을 저장한다. 필드는 `timestamp`(현지 오프셋 포함 ISO 8601), `open`, `high`, `low`, `close`, `volume`, `source`, `fetched_at`(UTC)이다. KR 파일명은 영문이 섞일 수 있는 여섯 자리 코드이며 입력 시 `A` 접두사와 `.KS`·`.KQ` 접미사를 허용한다. US 파일명은 표준 대문자 표기다. [KRX 종목코드 예시](https://data.krx.co.kr/comm/srt/srtLoader/index.cmd?screenId=MDCSTAT305)

시장 캘린더의 정규장 시작·종료 시각을 모두 포함하고, US 조기 폐장도 반영한다. 공급자 현지 날짜와 시각이 모두 확인되는 행을 사용한다. 미완성·미래 봉과 요청 날짜 외 봉을 제외한다. 같은 시각에 같은 OHLCV가 여러 번 나오면 한 봉을 보관하고, 값이 충돌하면 그 시각의 봉을 제외한다. 실행 기록의 `rejected`에 제외 행 수를 사유별로 남긴다.

각 파일의 `.sha256`은 gzip 바이트의 SHA-256이다. `.note.json`에는 Git HEAD·dirty 여부, 호출·세션 파라미터, 수집한 `output2` 페이지와 종목 선정 근거의 입력 해시를 기록한다. Git을 읽을 수 없는 경우 상태를 미확인으로 남긴다. `_notes/`의 실행 기록에는 빈 응답, 재수집, 충돌, 오류도 함께 남긴다. 같은 봉을 재수집하면 기존 파일의 최초 `fetched_at`을 보존한다. 시각·OHLCV·출처가 바뀌면 `<ticker>.conflict.<내용해시>.jsonl.gz`와 해당 사이드카를 남긴다. 데이터 파일은 사이드카가 준비된 뒤 게시된다.

```python
from tradingagents.dataflows.minute_store import load_minute_bars

bars = load_minute_bars(root, "KR", "005930.KS", "2026-12-02")
```

`load_minute_bars(root, market, ticker, day) -> list[MinuteBar]`는 원본 경로의 체크섬을 확인한 뒤 반환한다. `timestamp`는 거래소 타임존의 `datetime`, `fetched_at`은 UTC `datetime`, `volume`은 정수다. 미수집 날짜에는 빈 리스트를 반환한다. 검증 실패 시 `MinuteStoreIntegrityError` 예외가 발생한다. 이후 수익 측정에서는 판단 완료 시각 이후 첫 정규장부터 봉을 사용한다.

KIS의 실제 이력 경계, 종목별 누락 및 정정 시점은 미확인이다. KIS 무료 시세의 범위와 아카이브 후보·shadow 보유 범위가 수집 가능한 표본을 결정한다. 페이지가 정상 종료돼도 모든 분의 봉이 있다는 보장은 없다. [해외주식분봉조회 가이드](https://apiportal.koreainvestment.com/apiservice-apiservice?/uapi/overseas-price/v1/quotations/inquire-time-itemchartprice)
