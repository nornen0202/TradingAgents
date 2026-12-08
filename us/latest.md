# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-08T19:18:28.021005+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261209T040214_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-09T04:03:07.605521+09:00",
  "analysis_run_id": "20261208T195843_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-08T20:12:12.916350+09:00",
  "analysis_trade_date_oldest": "2026-12-07",
  "analysis_trade_date_latest": "2026-12-07",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-08T19:00:58+00:00",
  "market_data_latest_at": "2026-12-08T14:02:00-05:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-09T02:29:30.154299+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-09T02:29:30.154299+09:00",
    "run_started_at": "2026-12-09T02:27:37.705189+09:00",
    "run_finished_at": "2026-12-09T02:29:44.357507+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23208836,
    "total_market_value_krw": 20272849,
    "total_unrealized_pnl_krw": -2935987,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 118486,
    "total_equity_krw": 21410527
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 536167,
      "current_price_krw": 447496,
      "market_value_krw": 5369961,
      "unrealized_pnl_krw": -1064050
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 287378,
      "current_price_krw": 285740,
      "market_value_krw": 3143142,
      "unrealized_pnl_krw": -18018
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 416824,
      "current_price_krw": 376653,
      "market_value_krw": 2259921,
      "unrealized_pnl_krw": -241027
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1847514,
      "current_price_krw": 1725693,
      "market_value_krw": 1725693,
      "unrealized_pnl_krw": -121821
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 546330,
      "current_price_krw": 424059,
      "market_value_krw": 1272179,
      "unrealized_pnl_krw": -366813
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132192,
      "current_price_krw": 132164,
      "market_value_krw": 1189480,
      "unrealized_pnl_krw": -254
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 262627,
      "current_price_krw": 171186,
      "market_value_krw": 1027118,
      "unrealized_pnl_krw": -548648
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1447430,
      "current_price_krw": 951159,
      "market_value_krw": 951159,
      "unrealized_pnl_krw": -496271
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 358278,
      "current_price_krw": 462891,
      "market_value_krw": 925782,
      "unrealized_pnl_krw": 209226
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1395441,
      "current_price_krw": 1885904,
      "market_value_krw": 822377,
      "unrealized_pnl_krw": 213874
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 651293,
      "current_price_krw": 448746,
      "market_value_krw": 448746,
      "unrealized_pnl_krw": -202547
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 559781,
      "current_price_krw": 403516,
      "market_value_krw": 403516,
      "unrealized_pnl_krw": -156265
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 133858,
      "current_price_krw": 98245,
      "market_value_krw": 392981,
      "unrealized_pnl_krw": -142454
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 341741,
      "current_price_krw": 340794,
      "market_value_krw": 340794,
      "unrealized_pnl_krw": -947
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":339.66,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":341.50695769175536,"relative_volume":0.3505064036590715,"spread_bps":3.827751196172115,"day_high":347.65,"day_low":338.515,"execution_condition_ko":"위험 대응 조건: 337.67 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"337.67 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":341.5,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":338.8583459923427,"relative_volume":0.33594728567293874,"spread_bps":19.323671497583607,"day_high":345.26,"day_low":331.1201,"execution_condition_ko":"위험 대응 조건: 318.88 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"318.88 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":326.175,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":323.1169655131769,"relative_volume":0.4403446664674044,"spread_bps":15.02353175637204,"day_high":329.0,"day_low":320.1,"execution_condition_ko":"위험 대응 조건: 326.02 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"326.02 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":308.43,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":308.9569730094054,"relative_volume":0.3013735964477414,"spread_bps":1.6210345442465062,"day_high":315.09,"day_low":305.55,"execution_condition_ko":"위험 대응 조건: 297.8 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"297.8 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":217.75,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":217.41535880862696,"relative_volume":0.29954770568296585,"spread_bps":0.45929498220190174,"day_high":218.15,"day_low":216.78,"execution_condition_ko":"217.48~217.78달러 시험, 반등 거래량 개선, 217.78달러 초과 종가, 다음 실제 정규장 재시험 후 신선한 217.78달러 초과 시세를 순서대로 확인한다. 실제 거래 상태·세션·주요 발표 일정은 체결 전에 재확인한다. / 221.56달러 돌파는 증액 관찰 신호이지 스타터의 대안이 아니다. 첫 저항 222.93달러까지 1.37달러로, 12월 7일 평균 실제 변동폭 3.03달러보다 짧아 추격하지 않는다.","risk_condition_ko":"215.57 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.48,"market_data_asof":"2026-12-09T04:01:28+09:00","market_data_clock_status":null,"session_vwap":100.48560367055364,"relative_volume":0.588149696910759,"spread_bps":0.9951734089656072,"day_high":100.49,"day_low":100.48,"execution_condition_ko":"$100.40~$100.42 재시험 시 공식 분배금·분배락일·순자산가치를 대조한다. $100.38은 하방 재평가 기준이지 자동 매수선이나 완화된 손절선이 아니다. / 실제 거래 일정과 거래 가능 상태, 최신 정규장 호가, 공식 수익률·보수·분배 일정, 1·3개월 국채 금리와 실효 연방기금금리, 실제 이용 가능한 대안의 순수익을 확인한다. 산식과 기준일이 불명확한 야후 파이낸스 표시값 3.62는 제외한다.","risk_condition_ko":"100.4 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T04:01:28+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T04:03:28+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1432.43,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":1436.1583440976967,"relative_volume":0.3777477296918733,"spread_bps":3.0719606789036913,"day_high":1451.2599,"day_low":1427.06,"execution_condition_ko":"12월 7일 저가 $1,408.27을 내주면 $1,390–$1,397 눌림과 거래량을 동반한 회복을 관찰한다. 전일 저가 이탈 자체는 매수 신호가 아니다. / $1,444 초과 정규장 종가와 다음 거래일 지지가 확인되면 $1,458.98 및 $1,475.25까지의 보상 여유를 별도 재검토한다. 이번 계획은 돌파 매수를 승인하지 않는다.","risk_condition_ko":"1,372 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":352.35,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":351.5862183557801,"relative_volume":0.3471544978776393,"spread_bps":0.8514382210625823,"day_high":353.38,"day_low":348.16,"execution_condition_ko":"343.65~344.69달러 지지대 시험 후 완료 일봉 종가가 344.69달러를 엄격히 상회하고, 직후 첫 실제 정규장에서 344.69달러 초과·346.89달러 미만의 재지지가 이어지는지 확인한다. / 353.38달러 상회 마감에 거래량 증가와 다음 세션 지지가 동반되는지 관찰한다. 후속 저항은 354.40~356.75달러와 359.32~360.83달러다. 돌파는 이번 계획의 별도 진입 경로가 아니다.","risk_condition_ko":"343.65 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":259.64,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":258.774286691945,"relative_volume":0.3687145931868632,"spread_bps":1.5405353360300584,"day_high":261.56,"day_low":255.66,"execution_condition_ko":"$252.33~$254.15 지지 시험, 거래량을 동반한 $256.16 초과 종가, 바로 다음 정규장 재시험을 순서대로 확인한다. $259.21은 비중 확대 검토 기준이지 첫 진입의 대체 신호가 아니다. / $262.96~$267.00 저항대는 별도로 관찰한다. 거래량을 동반한 $267.00 돌파와 재시험 지지 이후에만 $273.47을 다음 저항 후보로 본다. 이번 매수 조건에는 포함하지 않는다.","risk_condition_ko":"252.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":730.55,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":724.1544676557243,"relative_volume":0.46361384185104504,"spread_bps":15.057148723564751,"day_high":741.21,"day_low":716.38,"execution_condition_ko":"758.70달러 위 종가와 다음 실제 정규장 재시험 지지는 단기 반등 재검토 신호일 뿐이다. 772.74~785.17달러 저항까지의 비용 차감 후 손익비가 개선되지 않으면 매수하지 않는다. / 860.97~869.93달러 구간 상단을 종가로 넘고 다음 실제 정규장에서 지지하면 중기 추세와 신규 배분을 재심사한다.","risk_condition_ko":"719.62 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":130.97,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":130.81335688790756,"relative_volume":0.41605287680252534,"spread_bps":0.7636794073840855,"day_high":132.93,"day_low":128.75,"execution_condition_ko":"정규장에서 134.58달러를 엄격히 상회한 뒤 132.46~134.58달러가 지지로 전환되는지 관찰한다. 돌파 구간 거래량 증가와 첫 저항 141.18달러에서의 흐름은 관찰 항목이지 매수 조건이 아니다. / 147.33~148.87달러 저항대 상단을 넘는 정규장 종가와 다음 실제 거래 세션의 지지가 확인되면 가격 판단을 다시 한다. 비중 확대는 후속 분기보고서 원문에서 제한적인 재무 영향과 시정 계획을 확인하고, 실제 출하와 현금 전환 개선을 확인한 뒤에만 재심사한다.","risk_condition_ko":"124.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1310.615,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":1309.6496392158394,"relative_volume":0.22801103949962037,"spread_bps":29.466323656267907,"day_high":1335.955,"day_low":1290.0001,"execution_condition_ko":"완료된 정규장 종가가 1,341.98달러를 엄격히 상회하고 그날 최종 정규장 거래량이 직전 20거래일 평균을 초과하는지 확인한다. 다음 정규장에서 1,335.52~1,341.98달러를 실제로 재시험해 하단을 지킨 뒤 상단을 엄격히 재회복하면 위험 대비 보상을 다시 평가한다. / 돌파가 유지되면 1,386.51달러와 1,438.03~1,464.00달러에서 후속 상승 여력을 점검한다. 핵심 지지 이탈 후 1,194.02~1,196.20달러와 1,153.87~1,174.00달러는 관찰 구간이며 손절 확대 근거가 아니다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":286.6465,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":287.19885454639314,"relative_volume":0.35564078643394975,"spread_bps":1.0465907306957931,"day_high":290.39,"day_low":283.87,"execution_condition_ko":"291.76달러 회복 후 일봉 종가가 294.19달러를 엄격히 상회하고 다음 거래일에도 그 수준이 지지되는지 확인한다. 거래량 개선은 보강 근거다. 299.75~301.45달러까지 비용 차감 후 손익비를 다시 평가하기 전에는 매수하지 않는다. / 286.74달러 하회 시 283.06~283.12달러 지지를 재점검한다. 종가로 이탈하면 278.00~280.00달러, 이후 262.53~264.02달러를 관찰하되 자동 매수 구간으로 사용하지 않는다.","risk_condition_ko":"283.06 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.48,"market_data_asof":"2026-12-08T19:00:58+00:00","market_data_clock_status":null,"session_vwap":74.65896420514063,"relative_volume":0.32470255106109197,"spread_bps":2.685284640171324,"day_high":75.15,"day_low":74.48,"execution_condition_ko":"74.93달러 초과 종가는 관찰 신호다. 다음 거래일에 지지 여부를 확인한다. 73.40~74.12달러 눌림 뒤 74.12달러 초과 종가도 안정화 신호일 뿐 매수 신호는 아니다. / 73.40달러 이탈 후에는 72.31달러, 71.12달러, 67.78달러를 차례로 관찰하되 기존 손절 기준을 낮추지 않는다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T19:00:58+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T19:02:58+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1085.6125,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":1087.9188808531553,"relative_volume":0.2740179948132343,"spread_bps":4.880721610085344,"day_high":1094.58,"day_low":1082.82,"execution_condition_ko":"COST가 정규장에서 1,083.42~1,087.90달러를 시험하고 1,087.90달러를 초과해 마감한 뒤, 다음 확인된 거래일 정규장에서 상단을 재시험하고 다시 1,087.90달러를 웃도는지 본다. / 1,118.00~1,118.45달러는 별도 저항 관찰 구간이다. 1,118.45달러 초과 종가, 평소보다 강한 거래량, 이후 지지 전환이 확인되면 별도로 재평가한다. 이 계획은 돌파 매수를 허용하지 않는다.","risk_condition_ko":"1,083.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":676.415,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":674.6111079694801,"relative_volume":0.24435966443988838,"spread_bps":2.5133614731265888,"day_high":676.63,"day_low":672.0,"execution_condition_ko":"돌파는 682.16달러 초과 종가, 직전 5거래일 평균 초과 거래량, 바로 다음 정규장에서 682.16달러 위 지지 또는 재돌파를 모두 확인한다. / 657.16~663.13달러 눌림을 시험한 뒤 663.13달러 초과 종가와 다음 정규장 지지가 나오면 별도로 재평가한다. 이번 조건부 매수의 대체 신호는 아니다.","risk_condition_ko":"657.16 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANET","display_name":"Arista Networks","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":192.75,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":194.59566742071678,"relative_volume":0.3351003397082466,"spread_bps":7.778670884435175,"day_high":198.6,"day_low":190.21,"execution_condition_ko":"186.32~188.96달러 지지 시험, 반등 거래량 개선, 188.96달러 초과 종가, 다음 실제 정규장 재시험을 순서대로 확인한다. / 204.66달러 초과 종가와 거래량 증가, 이후 재시험 방어는 추세 재평가 신호다. 207.17~212.15달러 저항까지 2.51~7.49달러로 12.21달러 평균진폭보다 짧아 별도 진입을 승인하지 않는다.","risk_condition_ko":"184.29 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":332.11,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":328.5610320970796,"relative_volume":0.2998523586133142,"spread_bps":1.8064671524056808,"day_high":333.5,"day_low":324.41,"execution_condition_ko":"GE 정규장에서 328.58달러를 시험한 뒤 상회 마감하는지, 직후 정규장에서 지지가 유지되고 신선한 매수 가능 호가가 진입 범위에 들어오는지 순서대로 확인한다. / 341.35~341.97달러 저항과 343.59달러 돌파는 관찰만 한다. 돌파선에서 347.00달러까지 남은 3.41달러는 2026-12-07 기준 평균진폭 9.32달러보다 짧아 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"323.97 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":436.38,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":435.02924073878626,"relative_volume":0.26103351184086443,"spread_bps":0.9166953133956792,"day_high":436.39,"day_low":432.25,"execution_condition_ko":"423.37~426.64달러 눌림, 같은 정규장의 426.64달러 초과 종가, 직후 정규장 재지지를 순서대로 확인 / 436.38~438.12달러 저항과 438.12달러 초과 종가의 거래 참여를 관찰한다. 다음 저항 441.41달러까지 3.29달러에 불과해 돌파는 진입 대안이 아니다.","risk_condition_ko":"423.37 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":291.13,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":289.80597936798335,"relative_volume":0.31136351868459544,"spread_bps":6.867896020053865,"day_high":291.4,"day_low":287.12,"execution_condition_ko":"눌림목: 정규장에서 281.92~283.82달러를 시험하고 같은 날 종가가 283.82달러를 엄격히 웃돌아야 한다. 바로 다음 확인된 정규장에서 이 가격대의 지지가 유지되는 흐름을 확인하고, 체결 가능한 최신 호가도 283.82달러보다 높아야 한다. / 돌파는 별도 관찰: 291.96달러는 2026-12-07 고가일 뿐이다. 299.74~302.98달러 저항 구간을 지나 종가가 302.98달러를 엄격히 웃돌고, 거래 참여가 개선되며 재시험에 성공하면 별도로 검토한다. 이 계획의 매수 조건은 아니다.","risk_condition_ko":"281.92 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":518.85,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":517.8861256329803,"relative_volume":0.2879491732846215,"spread_bps":10.019653936567533,"day_high":522.92,"day_low":514.82,"execution_condition_ko":"검증된 정규장에서 저가가 517.00~518.67달러에 들고 같은 날 종가가 518.67달러를 엄격히 넘어야 한다. 바로 다음 실제 정규장의 재시험에서 지지 유지와 체결 여건을 확인한다. / 532.90달러 돌파 후 유지와 평소 같은 시간대 대비 거래량 증가를 관찰한다. 535.05달러 초과 종가는 돌파 근거를 강화하며 다음 저항은 543.76~544.73달러다. 어느 쪽도 대체 매수 신호나 자동 익절 기준은 아니다.","risk_condition_ko":"517 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":576.005,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":575.6190662345581,"relative_volume":0.22399083028387282,"spread_bps":2.604144061251047,"day_high":578.5,"day_low":573.8001,"execution_condition_ko":"573.72~575.10달러 눌림 이후 576.39달러 초과 종가와 다음 실제 정규장 재시험을 확인한다. / 587.87달러 돌파는 관찰만 한다. 593.90~596.92달러 저항대 전체를 거래량 증가와 함께 넘고 재시험에서 지지하면 별도로 재평가한다.","risk_condition_ko":"565.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":254.355,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":254.23117915553848,"relative_volume":0.2709533595950215,"spread_bps":5.50465930090885,"day_high":255.22,"day_low":252.89,"execution_condition_ko":"250.74~251.26달러 구간을 시험한 뒤 정규장 종가가 251.26달러를 회복하면 재검토만 한다. 이 눌림 구간은 별도 매수 조건이 아니다. / 공시 본문에서 재무제표 통화·단위, 보통주 또는 주식예탁증서 기준과 해당 시 환산비율을 확인한 뒤 재무 규모나 주당순이익을 비교한다. 공급업체 자료의 수집 시각에는 시간대가 없어 12월 8일 자료 채택 시한인 미 동부시간 05:41 이전 확보 여부를 확인하지 못했다. 해당 수치와 가치평가 배수는 판단에서 제외했다.","risk_condition_ko":"250.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NEE","display_name":"NEE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":85.86,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":86.08697819345728,"relative_volume":0.26777902616533483,"spread_bps":2.3291021311279865,"day_high":87.135,"day_low":85.735,"execution_condition_ko":"86.64–86.80달러는 1차 관찰 지지이며 이번 계획의 매수 신호는 아니다. 85.69–85.79달러를 시험한 날 종가가 85.79달러를 엄격히 넘고 거래량이 개선될 때만 진입 검토를 시작한다. / 88.58달러 돌파 후 지지 전환과 거래량 개선이 나타나도 이번 계획은 돌파 매수를 승인하지 않는다. 89.38달러까지의 0.80달러는 12월 7일 평균 실제 변동폭 1.47달러보다 짧다.","risk_condition_ko":"85.69 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":203.49,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":202.71001205299282,"relative_volume":0.20509105060747096,"spread_bps":2.948692746215956,"day_high":203.58,"day_low":201.3402,"execution_condition_ko":"완료된 정규장 일봉의 저가가 200.79~202.03달러이고 같은 날 종가가 202.03달러를 엄격히 초과하는지 확인 / 신호 다음 실제 정규 세션의 지지 재시험·반등과 정상 거래 상태, 신선한 실행 호가 확인","risk_condition_ko":"197.95 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANT","display_name":"ANT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":114.425,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":115.12255502536131,"relative_volume":0.24766940353161568,"spread_bps":4.369674459252536,"day_high":120.24,"day_low":110.48,"execution_condition_ko":"120.15달러를 엄격히 웃도는 정규장 종가와 직전 완료 세션 대비 일간 거래량 증가를 관찰한다. 다음 실제 거래일의 지지 전환과 원공시·보상 대비 위험 개선이 함께 확인돼야 매수를 다시 심사한다. 지연 장전 고가 117.611달러 회복만으로는 부족하다. / 123.20·126.00·128.27달러에서 매도 압력을, 113.73달러와 111.52~111.96달러에서 지지 여부를 점검한다.","risk_condition_ko":"113.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":["feed_limited:execution_strength","feed_limited:orderbook"],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":177.09,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":176.84443024635206,"relative_volume":0.24218225404399052,"spread_bps":1.1293692472743695,"day_high":177.5263,"day_low":175.13,"execution_condition_ko":"위험 대응 조건: 172.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"172.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":125.825,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":126.07480776492181,"relative_volume":0.2375391522491207,"spread_bps":1.5898251192365676,"day_high":126.75,"day_low":124.87,"execution_condition_ko":"위험 대응 조건: 125.05 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"125.05 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":96.5,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":96.37033553615238,"relative_volume":0.23744401735344625,"spread_bps":1.0363231255510768,"day_high":96.68,"day_low":95.67,"execution_condition_ko":"위험 대응 조건: 96.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"96.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":348.915,"market_data_asof":"2026-12-08T14:02:00-05:00","market_data_clock_status":null,"session_vwap":350.11986655563436,"relative_volume":0.2766799042497006,"spread_bps":3.438986645268658,"day_high":352.0,"day_low":347.82,"execution_condition_ko":"위험 대응 조건: 345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T14:02:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T14:04:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-09T01:33:53.013538+09:00",
  "as_of": "2026-12-09T01:07:40+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
