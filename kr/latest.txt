# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-04T12:21:42.601962+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261204T152916_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-04T15:29:56.303348+09:00",
  "analysis_run_id": "20261204T062609_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-04T09:12:06.179597+09:00",
  "analysis_trade_date_oldest": "2026-12-03",
  "analysis_trade_date_latest": "2026-12-03",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-04T15:29:00+09:00",
  "market_data_latest_at": "2026-12-04T15:29:00+09:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-04T15:29:48.120574+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-04T15:29:48.120574+09:00",
    "run_started_at": "2026-12-04T15:29:16.083099+09:00",
    "run_finished_at": "2026-12-04T15:29:56.303348+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 8137270,
    "total_unrealized_pnl_krw": -6806966,
    "settled_cash_krw": 1016882,
    "available_cash_krw": 1016882,
    "buying_power_krw": 1016882,
    "total_equity_krw": 9154152
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1258000,
      "market_value_krw": 2516000,
      "unrealized_pnl_krw": -2919000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 189700,
      "market_value_krw": 1897000,
      "unrealized_pnl_krw": -1426851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 307000,
      "market_value_krw": 1535000,
      "unrealized_pnl_krw": -539643
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 156200,
      "market_value_krw": 624800,
      "unrealized_pnl_krw": -350200
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 530000,
      "market_value_krw": 530000,
      "unrealized_pnl_krw": -623000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15390,
      "market_value_krw": 277020,
      "unrealized_pnl_krw": -291295
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 169200,
      "market_value_krw": 169200,
      "unrealized_pnl_krw": -204967
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 162500,
      "market_value_krw": 162500,
      "unrealized_pnl_krw": -119834
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 52500,
      "market_value_krw": 157500,
      "unrealized_pnl_krw": -142500
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 46850,
      "market_value_krw": 93700,
      "unrealized_pnl_krw": -24500
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 83400,
      "market_value_krw": 83400,
      "unrealized_pnl_krw": -88900
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 49600,
      "market_value_krw": 49600,
      "unrealized_pnl_krw": -63331
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 41550,
      "market_value_krw": 41550,
      "unrealized_pnl_krw": -12950
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":307000.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":311229.2315475116,"relative_volume":0.6645759488663052,"spread_bps":16.220600162206,"day_high":320750.0,"day_low":302000.0,"execution_condition_ko":"위험 대응 조건: 305,500 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"305,500 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":83400.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":89487.80804669567,"relative_volume":0.9508278002173114,"spread_bps":11.968880909634949,"day_high":95200.0,"day_low":82300.0,"execution_condition_ko":"위험 대응 조건: 83,500 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"83,500 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15390.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":15920.012031244054,"relative_volume":1.142026544616329,"spread_bps":19.639934533551553,"day_high":16810.0,"day_low":15300.0,"execution_condition_ko":"위험 대응 조건: 15,950 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"15,950 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":52500.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":55377.93735289024,"relative_volume":1.2978621544765332,"spread_bps":19.249278152069298,"day_high":58300.0,"day_low":51800.0,"execution_condition_ko":"위험 대응 조건: 52,700 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"52,700 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":49600.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":51903.65480834315,"relative_volume":1.685312628183189,"spread_bps":10.085728693898135,"day_high":55900.0,"day_low":49050.0,"execution_condition_ko":"위험 대응 조건: 50,200 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"50,200 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":41550.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":43499.45404942409,"relative_volume":1.127826736919438,"spread_bps":12.143290831815422,"day_high":45750.0,"day_low":41250.0,"execution_condition_ko":"위험 대응 조건: 42,600 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"42,600 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1258000.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1340141.0232826069,"relative_volume":1.3402482797000814,"spread_bps":8.022462896109104,"day_high":1431000.0,"day_low":1245000.0,"execution_condition_ko":"판단 시각은 2026-12-04 06:58:41 한국시간이다. 기준 일봉은 12월 3일이며 제공 시세의 기준 시각도 12월 3일 20:00 한국시간이다. 실제 거래소 정규장 일정, 최신 일봉과 후속 정규장 시세, 수정 일봉과 주문 호가의 가격 기준 일치 여부를 확인한다. 현재 진입 요건 충족은 미확인이다. / 눌림 경로의 첫 재평가 가격은 1,364,000원, 돌파 경로는 1,542,875원이다. 둘 다 확정 매도 목표가 아니다. 1,236,000~1,237,000원은 하단 지지 관찰용이며 매수 신호가 아니다.","risk_condition_ko":"1,275,000 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":189700.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":199163.60669899074,"relative_volume":1.3578160762118952,"spread_bps":5.303632988597189,"day_high":210500.0,"day_low":188400.0,"execution_condition_ko":"202,500원 초과 정규장 종가와 직전 정규장 대비 거래량 증가를 함께 확인하면 다음 실제 정규장의 202,500~203,000원 재지지와 업종 대비 상대 강세를 점검한다. / 200,000원은 심리 기준일 뿐 지지선이나 매수 신호가 아니다. 이탈과 업종 동반 약세가 나타나면 193,100~194,500원과 189,200~191,700원을 차례로 점검한다. 두 번째 구간은 추가 매수 근거가 아니다.","risk_condition_ko":"193,100 이하 하락, 다음 거래일 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":530000.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":568150.6391012797,"relative_volume":2.0479742346135446,"spread_bps":18.885741265344667,"day_high":615000.0,"day_low":526000.0,"execution_condition_ko":"509,000~524,231원 정규장 시험, 524,231원 초과 회복 마감과 거래 참여 개선, 다음 정규장 지지 여부를 한 경로로 추적한다. / 619,000원 초과 마감과 거래 참여 확대는 추세 재평가에만 사용한다. 509,000원 회복 실패와 492,000원 하회 마감은 별도의 매도 위험 신호로 감시한다.","risk_condition_ko":"492,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":46850.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":49020.32350780136,"relative_volume":1.5855997268268167,"spread_bps":10.666666666666668,"day_high":51800.0,"day_low":45800.0,"execution_condition_ko":"083450.KQ의 46,250~46,400원 저가 시험과 같은 날 46,400~46,900원 종가를 관찰한다. 바로 다음 실제 거래일의 신선한 정규장 호가와 체결 유동성까지 만료 전에 확인해야 한다. / 49,400원 회복과 50,300원 종가 돌파 뒤 지지 전환은 추세 관찰 신호다. 약 50,935원에 추가 저항이 있어 별도 매수 경로로 쓰지 않는다.","risk_condition_ko":"46,250 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":156200.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":164467.26996737227,"relative_volume":1.801311682149713,"spread_bps":6.43293663557414,"day_high":173900.0,"day_low":154500.0,"execution_condition_ko":"155,710~156,000원 시험 뒤 156,000원 이상 종가, 바로 다음 실제 정규장의 지지 재확인 및 비용 차감 후 손익비 / 174,900원 위 안착과 177,200~183,600원 저항대 반응, 190,587.5원 부근 200일선 회복과 50일선 하락 둔화. 모두 추세 관찰용이다.","risk_condition_ko":"151,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":169200.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":178003.00626376245,"relative_volume":1.2975759989017568,"spread_bps":23.781212841854934,"day_high":189100.0,"day_low":167600.0,"execution_condition_ko":"정규장 저가 174,000~174,700원 시험과 같은 날 175,000~176,500원 회복 종가, 직후 다음 정규장 재지지를 함께 확인한다. 셋이 모두 충족돼도 자동 매수하지 않는다. / 186,200~188,200원 저항에서 거래 참여와 종가를 점검한다. 188,200원 위 종가와 다음 정규장 유지는 관찰 신호이고 198,726원은 다음 저항이다. 249,538.5원은 장기 추세 참고선이다.","risk_condition_ko":"174,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":162500.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":166305.95131288198,"relative_volume":0.7919414257354146,"spread_bps":6.151953245155338,"day_high":173100.0,"day_low":162000.0,"execution_condition_ko":"170,300원 상회 종가와 최근 일별 수준 대비 거래량 개선이 나온 뒤 다음 확인 거래일에도 돌파선을 지키는지 본다. 177,962~178,000원 저항까지 비용 차감 후 여유가 부족하면 추격하지 않는다. / 164,100~165,500원 구간에서 지지가 확인되고 165,500원을 웃도는 종가가 나온 뒤 다음 확인 거래일에도 상단을 지키는지 본다. 가격 확인만으로 첫 편입을 승인하지 않는다.","risk_condition_ko":"164,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"048770.KQ","display_name":"048770","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":3980.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":4117.877663795139,"relative_volume":0.390749319009626,"spread_bps":12.57071024512885,"day_high":4300.0,"day_low":3940.0,"execution_condition_ko":"위험 대응 조건: 4,105 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"4,105 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":66400.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":67532.28717908054,"relative_volume":1.2287032023130868,"spread_bps":30.211480362537763,"day_high":69400.0,"day_low":65100.0,"execution_condition_ko":"실제 정규장 일정과 시세를 확인한 뒤 지지 구간 시험, 당일 종가 회복, 다음 실제 거래일의 지지 유지와 손익비를 순서대로 점검한다. 유효기간 안에 모두 확인하고 실행하지 못하면 자동 연장하지 않는다. / 67,800원 상향 종가와 거래량 확대, 이후 지지 유지는 추세 점검용이다. 69,700~70,300원 저항까지 여력이 좁아 별도 매수 신호로 쓰지 않는다.","risk_condition_ko":"62,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6520.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":6779.108311692965,"relative_volume":1.7824066636376874,"spread_bps":15.349194167306216,"day_high":7040.0,"day_low":6500.0,"execution_condition_ko":"확인된 첫 1~3거래일에 완성 일봉과 다음 정규장 반응을 점검한다. 개장 직후 급등, 단순 구간 접촉, 분봉만으로 진입하지 않는다. / 11월 25~26일 외국인 장중 순매도 순위는 종일 및 후속 거래일 수급으로 확인한다. 신고가만으로 매물 소화를 단정하지 않으며, 같은 보도에서 파생된 뉴스와 심리를 독립 증거로 합산하지 않는다.","risk_condition_ko":"6,285 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":218500.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":217822.63473950216,"relative_volume":1.0390606504116566,"spread_bps":22.857142857142858,"day_high":220000.0,"day_low":215500.0,"execution_condition_ko":"215,500~217,500원 시험 뒤 거래량이 뒷받침된 217,500원 이상 종가와 다음 거래 세션 재지지를 관찰한다. / 거래량이 개선된 227,500원 초과 종가와 다음 거래 세션의 227,500원 재지지를 관찰한다. 저항 위 갭 출발은 신호가 아니다.","risk_condition_ko":"215,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"046970.KQ","display_name":"046970","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6650.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":7329.22389563139,"relative_volume":2.68888565093517,"spread_bps":15.117157974300833,"day_high":8000.0,"day_low":6590.0,"execution_condition_ko":"12월 4일부터 7,460원 초과 정규장 종가와 평소를 웃도는 거래량을 관찰한다. 바로 다음 실제 거래일의 재시험까지 12월 9일 23:59:59 한국시간 전에 완료되지 않으면 주문 없이 만료하고 재평가한다. / 7,130원을 잃으면 6,470~6,533원에서 하락이 진정되는지 관찰한다. 구간 회복만으로는 주문하지 않는다.","risk_condition_ko":"7,130 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2580.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":2668.64340131113,"relative_volume":2.840959260305418,"spread_bps":19.51219512195122,"day_high":2795.0,"day_low":2540.0,"execution_condition_ko":"2,670원은 첫 저항이자 되돌림 진입의 손익비 비교 기준이다. 2,730원은 거래량을 동반한 종가 돌파와 다음 정규장 지지까지 관찰하되, 검증 가능한 상단 여력 없이는 주문하지 않는다. / 12월 4일 수집분의 최신 봉은 12월 3일 20:00으로 당일 정규장 체결·호가·투자자별 수급을 확인할 수 없다. 12월 2일 거래량은 수정 일봉 약 796.9만 주와 보도 약 780.4만 주의 집계 기준이 일치하는지 미확인이다. 평균 대비 거래량은 동일 자료 안에서만 비교한다. 기사 4건 중 3건은 수급·시세 기사로 매수 주체나 지속성을 입증하지 않는다.","risk_condition_ko":"2,530 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"011200.KS","display_name":"011200","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":23400.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":23395.042124197575,"relative_volume":0.9230009012897797,"spread_bps":21.344717182497334,"day_high":23650.0,"day_low":23000.0,"execution_condition_ko":"22,600~22,700원 시험 후 같은 날 22,700~22,850원 종가 회복, 바로 다음 실제 거래일의 같은 범위 내 최신 정규장 매수 가능 호가와 비용 반영 손익비 확인. / 23,550원 상회 종가와 다음 거래일 지지 여부 관찰. 23,800~24,000원과 24,250원은 추격 매수나 자동 익절 신호가 아니다.","risk_condition_ko":"22,600 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":140800.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":141115.31771002055,"relative_volume":1.0773441575848643,"spread_bps":28.51033499643621,"day_high":144400.0,"day_low":140000.0,"execution_condition_ko":"12월 4일 또는 그 이후 실제 정규장의 저가 139,454~140,100원과 같은 날 완료 종가 140,100~141,600원을 먼저 확인한다. 바로 다음 실제 정규장에서 140,100원 지지 유지와 허용 구간 내 신선한 시세를 확인한다. / 145,100원 위 종가 이후 지지 전환은 별도로 관찰한다. 첫 저항까지 4,638원으로 평균진폭 6,428원보다 짧아 첫 돌파는 매수 신호가 아니다.","risk_condition_ko":"139,454 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"006340.KS","display_name":"대원전선","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":10540.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":11148.74975054387,"relative_volume":1.0655087543009611,"spread_bps":9.411764705882353,"day_high":11700.0,"day_low":10510.0,"execution_condition_ko":"10,690~11,020원 재시험에서 하락 구간의 거래가 줄고 회복 구간의 거래가 늘면서 11,020원 이상 종가가 형성되는지 확인. / 12,390원 돌파와 지지 전환은 강세 관찰용이다. 상단 저항까지 110~210원뿐이므로 이 경로로는 신규 진입하지 않는다. 10,510~10,570원과 10,100~10,340원도 새 지지 관찰용이다.","risk_condition_ko":"10,690 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":30850.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":31241.891672517424,"relative_volume":0.5886613400809705,"spread_bps":32.57328990228013,"day_high":31950.0,"day_low":30625.0,"execution_condition_ko":"30,550~30,600원 시험 후 30,600원 이상 종가 회복과 다음 거래일 지지를 확인한다. 32,100원은 참고 저항이며 첫 돌파는 매수 신호가 아니다. / 완료 일거래량 개선을 동반한 32,950원 초과 종가와 다음 거래일 지지를 확인한다.","risk_condition_ko":"30,550 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":14390.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":14812.018289583017,"relative_volume":0.5461050616519105,"spread_bps":41.52249134948097,"day_high":15240.0,"day_low":14270.0,"execution_condition_ko":"12월 4일 또는 그 이후 실제 정규장 저가가 14,000~14,320원에 들고 같은 일봉 종가가 14,320원을 초과한 뒤, 다음 실제 거래일의 최신 정규장 시세에서 14,320원 지지와 14,320~14,450원 가격이 확인되면 첫 진입의 타당성을 다시 심사한다. / 12월 3일 고가 15,260원과 12월 2일 고가 15,690원을 저항으로 관찰한다. 15,690원 초과 종가에 거래량 개선과 재시험 지지가 동반되면 별도로 재평가하되 추격하거나 자동 매수하지 않는다.","risk_condition_ko":"13,933.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1263000.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1264444.9395017794,"relative_volume":0.7101489957703592,"spread_bps":7.908264136022144,"day_high":1288000.0,"day_low":1250000.0,"execution_condition_ko":"같은 완료 일봉에서 1,248,000~1,253,650원 지지 시험과 거래 참여 개선을 동반한 1,272,333원 초과 종가를 확인한다. 다음 실제 거래일 재시험이 유지되고 1,272,333~1,275,000원 신선 호가가 확인되어도 현재 손익 구조에서는 주문하지 않는다. / 1,292,000~1,305,000원 저항 상단 위 종가와 후속 지지 전환이 나오면 새 진입가에서 손익비를 다시 계산한다. 1,343,000~1,350,526원은 박스권 상단 관찰 구간이며 별도 매수 신호가 아니다.","risk_condition_ko":"1,248,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"128940.KS","display_name":"128940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":478000.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":485400.68986342096,"relative_volume":0.5801682197057675,"spread_bps":10.48767697954903,"day_high":494500.0,"day_low":476000.0,"execution_condition_ko":"508,000원 회복 시 514,805~523,000원 저항대를 점검한다. 523,000원 위 종가와 다음 실제 거래일 지지 또는 재탈환은 재심사 신호이지 매수 지시가 아니다. / 482,000~489,500원 지지대를 점검한다. 하단 이탈 후 465,000~467,000원과 450,770원은 다음 관찰 구간일 뿐, 자동 매수나 손절 하향 기준이 아니다.","risk_condition_ko":"482,000 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":90300.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":90877.8699566038,"relative_volume":0.5228984974846596,"spread_bps":11.043622308117063,"day_high":92100.0,"day_low":89800.0,"execution_condition_ko":"위험 대응 조건: 90,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"90,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"232140.KQ","display_name":"232140","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":14240.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":15318.144150631248,"relative_volume":0.996930851837692,"spread_bps":7.034822370735139,"day_high":16070.0,"day_low":14080.0,"execution_condition_ko":"위험 대응 조건: 14,210 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"14,210 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":343000.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":355372.27822008735,"relative_volume":1.0847873499728056,"spread_bps":14.440433212996389,"day_high":371000.0,"day_low":341500.0,"execution_condition_ko":"위험 대응 조건: 344,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"344,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"054920.KQ","display_name":"054920","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":5830.0,"market_data_asof":"2026-12-04T15:29:00+09:00","market_data_clock_status":null,"session_vwap":5637.1660155473055,"relative_volume":9.935595427637459,"spread_bps":16.849199663016005,"day_high":6150.0,"day_low":5030.0,"execution_condition_ko":"위험 대응 조건: 4,489 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"4,489 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-04T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-04T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-04T14:52:11.447819+09:00",
  "as_of": "2026-12-04T14:42:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
