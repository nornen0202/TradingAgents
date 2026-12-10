# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-10T19:41:56.463121+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261211T040607_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-11T04:09:45.642346+09:00",
  "analysis_run_id": "20261210T180109_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-10T20:18:58.194481+09:00",
  "analysis_trade_date_oldest": "2026-12-09",
  "analysis_trade_date_latest": "2026-12-09",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-10T19:08:33+00:00",
  "market_data_latest_at": "2026-12-10T19:08:33+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-11T00:51:34.157018+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-11T00:51:34.157018+09:00",
    "run_started_at": "2026-12-11T00:46:01.491597+09:00",
    "run_finished_at": "2026-12-11T00:52:10.598966+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23293556,
    "total_market_value_krw": 20097953,
    "total_unrealized_pnl_krw": -3195603,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 119750,
    "total_equity_krw": 21236895
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 538124,
      "current_price_krw": 437329,
      "market_value_krw": 5247950,
      "unrealized_pnl_krw": -1209542
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 288427,
      "current_price_krw": 283351,
      "market_value_krw": 3116863,
      "unrealized_pnl_krw": -55834
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 418346,
      "current_price_krw": 364953,
      "market_value_krw": 2189721,
      "unrealized_pnl_krw": -320355
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1854256,
      "current_price_krw": 1729741,
      "market_value_krw": 1729741,
      "unrealized_pnl_krw": -124515
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 548324,
      "current_price_krw": 438312,
      "market_value_krw": 1314937,
      "unrealized_pnl_krw": -330037
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132675,
      "current_price_krw": 132673,
      "market_value_krw": 1194058,
      "unrealized_pnl_krw": -18
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 263586,
      "current_price_krw": 169210,
      "market_value_krw": 1015264,
      "unrealized_pnl_krw": -566253
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1452712,
      "current_price_krw": 943272,
      "market_value_krw": 943272,
      "unrealized_pnl_krw": -509440
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 359585,
      "current_price_krw": 460046,
      "market_value_krw": 920092,
      "unrealized_pnl_krw": 200921
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1400534,
      "current_price_krw": 1838166,
      "market_value_krw": 801559,
      "unrealized_pnl_krw": 190835
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 653670,
      "current_price_krw": 463320,
      "market_value_krw": 463320,
      "unrealized_pnl_krw": -190350
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 561824,
      "current_price_krw": 435718,
      "market_value_krw": 435718,
      "unrealized_pnl_krw": -126106
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134347,
      "current_price_krw": 97693,
      "market_value_krw": 390772,
      "unrealized_pnl_krw": -146617
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342988,
      "current_price_krw": 334686,
      "market_value_krw": 334686,
      "unrealized_pnl_krw": -8302
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":249.915,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":253.18059817132743,"relative_volume":0.3992774288537403,"spread_bps":1.200408138767226,"day_high":258.53,"day_low":249.28,"execution_condition_ko":"위험 대응 조건: 251.11 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"251.11 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":324.49,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":330.1253310632136,"relative_volume":0.5523185785946962,"spread_bps":12.014602362871377,"day_high":340.58,"day_low":323.66,"execution_condition_ko":"위험 대응 조건: 332.3 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"332.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":696.4354,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":711.2786357607594,"relative_volume":0.5892522991817606,"spread_bps":10.053859964094011,"day_high":738.265,"day_low":691.01,"execution_condition_ko":"위험 대응 조건: 716.38 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":212.89,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":214.22901892895746,"relative_volume":0.582580136326218,"spread_bps":0.4697151177819736,"day_high":217.13,"day_low":212.64,"execution_condition_ko":"위험 대응 조건: 215.69 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"215.69 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":342.78,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":346.11475364177124,"relative_volume":0.3957829680191359,"spread_bps":0.8752607547657282,"day_high":351.78,"day_low":342.15,"execution_condition_ko":"위험 대응 조건: 343.72 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":333.52,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":345.42994626170406,"relative_volume":0.3188281986353179,"spread_bps":11.393619573038963,"day_high":360.67,"day_low":330.0,"execution_condition_ko":"위험 대응 조건: 331.12 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"331.12 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":272.335,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":277.16585498159947,"relative_volume":0.5252951640535571,"spread_bps":2.937504589850337,"day_high":282.29,"day_low":271.5,"execution_condition_ko":"위험 대응 조건: 278.22 이하 하락, 종가 확인 후 (거래량 조건 없음) 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"278.22 이하 하락, 종가 확인 후 (거래량 조건 없음) 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":325.2,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":330.6308748869359,"relative_volume":1.0805766149430007,"spread_bps":2.152488430374477,"day_high":345.7,"day_low":322.8,"execution_condition_ko":"318.62~321.23달러 회복과 326.57달러 재돌파는 관찰 신호다. 328.92~329.82달러 첫 저항이 가까워 단독 매수 신호로 쓰지 않는다. / 335.03달러 상회 마감 뒤 다음 거래일 지지, 최신 정규장 시세가 335.03달러 초과~337.00달러 이하인지, 비용 반영 손익비를 차례로 확인한다. 344.08달러는 다음 저항이다.","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.505,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":100.50605222469657,"relative_volume":0.7207135210825556,"spread_bps":0.9949753743599936,"day_high":100.51,"day_low":100.5,"execution_condition_ko":"100.47달러 초과~100.49달러 이하에서 완료 일봉과 다음 정규장 가격을 모두 확인한다. 100.47달러 미만 종가가 나오면 100.43달러를 후속 관찰 기준으로만 본다. / 100.50달러 초과 종가와 다음 정규장 안착은 추세 참고 신호이며 대체 매수 조건이 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1369.175,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":1385.7485914234794,"relative_volume":0.43964659513127874,"spread_bps":2.410210528237276,"day_high":1413.68,"day_low":1369.175,"execution_condition_ko":"2026-12-17까지 정규장 운영 여부와 시세 최신성을 따로 확인하고, 지지 시험·종가 회복·다음 정규장 재시험 순서를 관찰한다. 기한 안에 모두 확인되더라도 자동 진입하지 않는다. 체결 가능 가격과 비용, 새 지지·저항과 갭 위험, 공식 일정 및 포트폴리오 여력이 개선될 때만 별도 스타터를 검토한다. / 1,429~1,438달러는 첫 저항이다. 1,451~1,458달러는 상단 관찰 구간이며, 1,458달러에서 1,475.25달러까지 17.25달러는 12월 9일 기준 평균 실제 변동폭 39.02달러의 절반에도 못 미쳐 추격하지 않는다.","risk_condition_ko":"1,390 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1306.3,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":1312.6863912719843,"relative_volume":0.2928338391474119,"spread_bps":21.96784428089845,"day_high":1350.3724,"day_low":1286.29,"execution_condition_ko":"1,336.85달러를 회복·유지한 뒤 비교 가능한 최근 정규장보다 거래량이 늘고 정규장 종가가 1,359.89달러를 엄격히 초과하며, 다음 실제 거래일에도 돌파선을 지키거나 되찾으면 재평가한다. 이 조건은 주문을 발동하지 않는다. / 첫 저항대 1,376.00~1,386.51달러를 넘어 안착하면 다음 저항대 1,438.03~1,464.00달러까지의 보상과 확인된 지지선까지의 위험을 비용 차감 후 다시 비교한다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":126.68,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":128.5443637446933,"relative_volume":0.4972368336283654,"spread_bps":1.5787811809280092,"day_high":132.8896,"day_low":125.41,"execution_condition_ko":"$134.39~$135.38 회복을 관찰한다. $135.38 초과 정규장 종가는 관찰 신호일 뿐이다. 다음 거래일 재시험을 보되 $136.51과 $138.81~$141.18 저항을 앞두고 추격하지 않는다. / $141.18 초과 정규장 종가와 다음 실제 거래일의 지지가 확인되면, 가까운 $146.24까지의 보상을 재시험 실패 손실·갭·왕복 거래비용과 먼저 비교한다. $150.57 도달을 전제하거나 손절 폭을 억지로 좁히지 않는다. 두 가격 확인만으로 자동 매수하지 않는다.","risk_condition_ko":"128.75 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":322.9,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":327.1790060636589,"relative_volume":0.3362706957002644,"spread_bps":9.597968945926352,"day_high":335.13,"day_low":320.52,"execution_condition_ko":"ETN이 337.10달러를 종가로 회복하고 이후 349.96달러를 평소보다 많은 일거래량으로 종가 돌파하는지 본다. 다음 거래일 지지 또는 재돌파를 확인해도 356.00~362.95달러까지의 보상 대비 위험을 다시 계산한다. / 324.25~326.46달러 지지와 320.09달러 무효화선은 신규 매수와 별개로 보유 위험을 판단하는 기준이다. 308.22달러와 301.43달러는 하방 관찰 수준이지 손절을 늦출 근거가 아니다.","risk_condition_ko":"324.25 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":73.345,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":73.93153174750726,"relative_volume":0.5903091169612223,"spread_bps":1.363419455994397,"day_high":75.01,"day_low":73.195,"execution_condition_ko":"76.95달러 초과 마감과 다음 정규장 지지 확인 후 실제 진입가부터 다음 저항까지의 보상을 유효한 무효화 거리 및 거래비용과 비교한다. 76.95달러에서 50일선 78.05달러까지 1.10달러는 평균 실제 변동폭 1.64달러보다 작다는 경고이지 일률적인 매수 금지 기준은 아니다. 손익비를 맞추려고 손절을 억지로 당기거나 200일선 85.89달러를 단기 목표로 쓰지 않는다. / 78.05달러 회복·유지는 중기 약세 완화 신호이며, 85.89달러는 별도의 장기 추세 기준이다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"OKTA","display_name":"Okta","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":197.44,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":202.15579253000175,"relative_volume":0.47604614878992624,"spread_bps":12.664319546110788,"day_high":213.0,"day_low":196.4503,"execution_condition_ko":"12월 9일 저가 208.25달러를 이탈하면 204.22~205.01달러 지지 반응을 관찰한다. / 지지 구간 방어, 212.62달러 초과 종가, 직전 정규장 대비 거래량 증가, 다음 정규장 재시험이 모두 확인되면 스타터의 실질 보상과 위험 예산을 점검한다.","risk_condition_ko":"204.22 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":124.9638,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":124.39152208044807,"relative_volume":0.3454882328795187,"spread_bps":1.6005121638921271,"day_high":125.69,"day_low":123.5,"execution_condition_ko":"124.27~125.05달러 정규장 저점 시험, 거래량 개선을 동반한 125.05달러 초과 마감, 다음 거래일 지지 재시험을 순서대로 확인한다. / 128.34~128.75달러 회복은 추세 재개 관찰 신호다. 128.75달러 초과 마감 후 거래량과 지지 전환이 확인돼도 자동 매수하지 않고 130.52달러와 132.53~133.19달러까지의 보상과 위험을 다시 계산한다.","risk_condition_ko":"123.03 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":344.79,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":343.8602328673812,"relative_volume":0.32061355675776404,"spread_bps":6.3801403630887785,"day_high":349.25,"day_low":342.0,"execution_condition_ko":"360.00–361.27은 첫 저항, 363.36–363.73은 돌파 판단 구간으로 관찰한다. / 345.72–345.75를 지키고 종가가 349.82를 회복하면 반등의 질은 개선되지만 별도 매수 신호는 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":204.9,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":204.09185670467573,"relative_volume":0.3940411521961943,"spread_bps":3.9041530427985007,"day_high":205.7799,"day_low":202.77,"execution_condition_ko":"$201.34~$202.03 시험 후 $202.03 초과 종가와 바로 다음 실제 거래일의 지지 재시험. 확인된 실행 가격이 $202.03 초과~$204.15 이하일 때만 첫 진입을 검토한다. / $209.77 초과 종가에 거래량 확대가 동반되고 다음 거래일에도 안착하면 별도 돌파 계획을 재평가한다. 이번 눌림 매수의 대체 신호는 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":252.41,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":251.61100426000007,"relative_volume":0.27672752879751905,"spread_bps":9.9000099000099,"day_high":253.045,"day_low":249.93,"execution_condition_ko":"$250.15~$251.26 재시험 후 거래량을 동반해 $251.26을 초과해 마감하는지, 바로 다음 정규장에도 구간 내 지지가 유지되는지 확인한다. / $255.22 회복과 $258.23 초과 종가 및 후속 안착은 관찰만 한다. 두 가격 모두 자동 매수나 차익 실현 기준이 아니다.","risk_condition_ko":"246.94 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":292.095,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":290.35155865761453,"relative_volume":0.4260921231566227,"spread_bps":1.7117718550475485,"day_high":293.39,"day_low":287.67,"execution_condition_ko":"287.11~287.27달러 눌림과 289.62달러 초과 종가가 같은 정규장에서 형성된 뒤 다음 실제 정규장에서 지지 확인 / 292.08달러는 첫 저항, 294.50~295.46달러는 후속 저항이다. 어느 쪽도 단독 매수 또는 자동 익절 신호가 아니다.","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SO","display_name":"SO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":94.25,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":94.0537526604402,"relative_volume":0.1812299367196785,"spread_bps":2.122015915120449,"day_high":95.0596,"day_low":93.56,"execution_condition_ko":"12월 10~17일에는 94.96달러 초과 정규장 종가와 바로 다음 정규장의 94.65~94.96달러 재시험을 관찰한다. 두 단계가 충족되어도 현재 가격 구조에서는 매수하지 않는다. / 거래량 증가를 동반한 95.50~95.63달러 돌파와 지지 전환, 또는 이후 정규장에서 더 유리한 진입가와 근거 있는 무효화 수준이 형성되면 별도 셋업을 평가한다. 가까운 저항까지의 순보상이 비용과 갭을 반영한 위험을 뚜렷하게 넘어야 하며, 97.02달러를 끌어와 추격을 정당화하지 않는다.","risk_condition_ko":"93.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1071.7248,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":1072.5456909091167,"relative_volume":0.39027824653846077,"spread_bps":3.6391629925105344,"day_high":1082.9699,"day_low":1069.33,"execution_condition_ko":"COST의 1,071.22~1,079.13달러 지지 방어와 1,084.18~1,086.39달러 회복대 재확인을 관찰한다. 원안의 종가와 다음 정규장 조건을 모두 충족해도 주문 신호가 아니다. / 새 정규장 지지가 형성되면 실제 진입가와 검증된 무효화 수준으로 손익비를 다시 계산한다. 1,094.04~1,101.30달러 저항대의 지지 전환도 재평가 계기다. 1,118.45달러 전고점은 확정 목표가나 대체 진입 신호가 아니다.","risk_condition_ko":"1,071.22 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":510.42,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":511.4631623329918,"relative_volume":0.3479173549718553,"spread_bps":5.094143694037715,"day_high":517.91,"day_low":508.88,"execution_condition_ko":"위험 대응 조건: 504.98 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"504.98 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SNPS","display_name":"Synopsys","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":443.74,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":449.3949719020006,"relative_volume":0.6819735316712596,"spread_bps":5.406866720735539,"day_high":461.0,"day_low":442.0,"execution_condition_ko":"위험 대응 조건: 437.24 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"437.24 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":662.725,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":667.0907121470688,"relative_volume":0.24886541347141833,"spread_bps":5.433798224959452,"day_high":674.74,"day_low":662.23,"execution_condition_ko":"위험 대응 조건: 664.48 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"664.48 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":429.51,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":432.5952157724355,"relative_volume":0.27663947858531746,"spread_bps":3.957215516940744,"day_high":438.1226,"day_low":429.51,"execution_condition_ko":"위험 대응 조건: 430.96 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"430.96 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":174.2061,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":174.57288877893828,"relative_volume":0.27816836540389367,"spread_bps":2.296343073656379,"day_high":176.295,"day_low":173.76,"execution_condition_ko":"위험 대응 조건: 172 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"172 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":564.01,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":565.828466556329,"relative_volume":0.33185397698585334,"spread_bps":4.96339496215363,"day_high":572.55,"day_low":561.76,"execution_condition_ko":"위험 대응 조건: 564.57 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"564.57 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":337.895,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":338.22810263446104,"relative_volume":0.39005718566316616,"spread_bps":4.43938026251468,"day_high":343.9,"day_low":335.915,"execution_condition_ko":"위험 대응 조건: 335.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"335.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":94.88,"market_data_asof":"2026-12-10T19:08:33+00:00","market_data_clock_status":null,"session_vwap":94.65166673955008,"relative_volume":0.35568890373413364,"spread_bps":1.0536852642106216,"day_high":95.88,"day_low":93.96,"execution_condition_ko":"위험 대응 조건: 95.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"95.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T19:08:33+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T19:10:33+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-10T23:22:54.000435+09:00",
  "as_of": "2026-12-09T04:10:00-05:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
