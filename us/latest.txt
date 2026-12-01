# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-01T13:31:08.945735+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261201T175714_local-scheduler-us-full",
  "producer_finished_at": "2026-12-01T20:17:57.910378+09:00",
  "analysis_run_id": "20261201T175714_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-01T19:56:57.796045+09:00",
  "analysis_trade_date_oldest": "2026-11-30",
  "analysis_trade_date_latest": "2026-11-30",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-01T08:57:20+00:00",
  "market_data_latest_at": "2026-12-01T05:30:00-05:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-01T19:57:31.136585+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-01T19:57:31.136585+09:00",
    "run_started_at": "2026-12-01T17:57:14.374407+09:00",
    "run_finished_at": "2026-12-01T20:17:57.910378+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23535303,
    "total_market_value_krw": 21539210,
    "total_unrealized_pnl_krw": -1996093,
    "settled_cash_krw": 0,
    "available_cash_krw": 1016882,
    "buying_power_krw": 115991,
    "total_equity_krw": 22672083
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 543709,
      "current_price_krw": 495602,
      "market_value_krw": 5947235,
      "unrealized_pnl_krw": -577278
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 291420,
      "current_price_krw": 290746,
      "market_value_krw": 3198212,
      "unrealized_pnl_krw": -7414
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 422687,
      "current_price_krw": 395442,
      "market_value_krw": 2372652,
      "unrealized_pnl_krw": -163475
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1873501,
      "current_price_krw": 1787171,
      "market_value_krw": 1787171,
      "unrealized_pnl_krw": -86330
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 554015,
      "current_price_krw": 446792,
      "market_value_krw": 1340378,
      "unrealized_pnl_krw": -321669
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 266322,
      "current_price_krw": 209804,
      "market_value_krw": 1258826,
      "unrealized_pnl_krw": -339106
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 134052,
      "current_price_krw": 133936,
      "market_value_krw": 1205431,
      "unrealized_pnl_krw": -1038
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1467790,
      "current_price_krw": 1057637,
      "market_value_krw": 1057637,
      "unrealized_pnl_krw": -410153
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 363317,
      "current_price_krw": 470462,
      "market_value_krw": 940925,
      "unrealized_pnl_krw": 214290
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1415068,
      "current_price_krw": 1847201,
      "market_value_krw": 805499,
      "unrealized_pnl_krw": 188437
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 660454,
      "current_price_krw": 448429,
      "market_value_krw": 448429,
      "unrealized_pnl_krw": -212025
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 567655,
      "current_price_krw": 442761,
      "market_value_krw": 442761,
      "unrealized_pnl_krw": -124894
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 135741,
      "current_price_krw": 96346,
      "market_value_krw": 385385,
      "unrealized_pnl_krw": -157582
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 346548,
      "current_price_krw": 348669,
      "market_value_krw": 348669,
      "unrealized_pnl_krw": 2121
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.4283,"market_data_asof":"2026-12-01T04:40:00-05:00","market_data_clock_status":null,"session_vwap":100.43290436440459,"relative_volume":0.11040547612185576,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"2026-12-01 미국 동부시간 04:40 지연 장전 관측 범위인 100.42~100.46달러를 같은 가격 기준의 정규장에서 재검증한다. 100.4329달러는 고정 장전 관측값이지 실시간 거래량가중평균가격이 아니다. 실제 거래 일정과 신선한 호가도 별도로 확인한다. / 공식 분배락 일정, 보유 내역, 듀레이션, 보수, 최신 30일 공시수익률, 같은 시점의 순자산가치와 호가를 확인한다. 산식·기간·공개 시각이 확인되지 않은 표시 수익률 3.64%는 기대수익에 쓰지 않는다.","risk_condition_ko":"100.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:40:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:43:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":218.49,"market_data_asof":"2026-12-01T04:10:00-05:00","market_data_clock_status":null,"session_vwap":217.97520661157026,"relative_volume":0.0008036552901798754,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"완결된 후보 일봉과 바로 다음 실제 정규장을 한 쌍으로 추적한다. 그 다음 정규장에 지지와 호가를 확인하지 못하면 신호를 폐기하고, 재검토 기한 내 새 후보 일봉을 기다린다. / 219.00달러 돌파 후 지지와 거래량 개선은 관찰 신호일 뿐 매수 대안이 아니다. 220.95~222.93달러 및 223.50~224.20달러에서 남은 상승 여력을 재평가한다.","risk_condition_ko":"215.03 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1390.72,"market_data_asof":"2026-12-01T04:20:00-05:00","market_data_clock_status":null,"session_vwap":1394.2625,"relative_volume":0.004030831441145546,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"1370.76~1378.29달러 지지 시험, 같은 정규장의 1389.79달러 이상 종가, 다음 실제 정규장의 지지 유지를 순서대로 확인한다. 명목 호가 관찰 구간은 1389.79~1399.76달러지만 스타터 검토는 비용 전에도 1390.47달러 이하로 제한하고 순손익비 조건을 별도로 적용한다. / 1415.00달러 상회 종가와 다음 정규장 재시험 지지는 별도 증액 검토 신호다. 1435.26~1458.23달러와 1475.25달러는 후속 저항이지 목표 수익이나 자동 익절 가격이 아니다.","risk_condition_ko":"1,370.76 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":354.0,"market_data_asof":"2026-12-01T08:57:20+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.0,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$352.11 시험 후 종가 회복과 바로 다음 정규장 지지 유지를 확인한다. 회복에 실패하면 $342.56~$343.64를 관찰하되 자동 매수하지 않는다. / $359.44~$360.83 저항대에서 $360.83 초과 종가와 후속 지지, 거래량 개선을 관찰한다. 돌파는 이번 눌림 진입의 대안이 아니며 $363.13은 변동성 밴드 상단 참고선이지 목표가가 아니다.","risk_condition_ko":"340.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T08:57:20+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T09:00:20+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":328.4,"market_data_asof":"2026-12-01T08:57:23+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.0,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"337.00달러 회복은 관찰 신호다. 354.50달러 초과 종가와 다음 정규장 352.28~354.50달러 지지가 확인되면 다른 진입 요건을 점검한다. 다음 저항은 379.03~384.69달러다. / 324.26달러 이탈 시 319.73달러 방어를 확인하고, 315.00~317.50달러 구간 하단 이탈을 점검한다. 295.00~297.00달러와 265.00~274.35달러는 이후 관찰 구간이다.","risk_condition_ko":"319.73 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T08:57:23+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T09:00:23+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":296.4988,"market_data_asof":"2026-12-01T04:10:00-05:00","market_data_clock_status":null,"session_vwap":295.4492203274554,"relative_volume":0.07082174872838279,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"2026-12-01 미국 동부시간 04:27:56 기준 계획은 만료 전이지만 발동하지 않았다. 04:10 장전 자료는 299초 지연됐고 상대 거래량은 약 0.07배였다. 실제 정규장 개장 여부, 거래정지 여부, 호가 신선도는 별도로 확인한다. / 296.00~297.35달러 돌파와 지지 여부를 관찰하되 돌파만으로 매수하지 않는다. 302.56~304.97달러는 후속 저항대다. 315.71달러와 335.82달러는 11월 30일 기준 하락 중인 50일선과 200일선이다.","risk_condition_ko":"278.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1352.65,"market_data_asof":"2026-12-01T04:05:00-05:00","market_data_clock_status":null,"session_vwap":1310.2885771543085,"relative_volume":0.008616169003832662,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"1,337.80달러 상회 정규장 종가와 다음 실제 정규 세션의 1,330.42~1,337.80달러 재시험 지지를 추적한다. 2026-12-08 미국 동부시간 17:00까지 조건이 충족되지 않으면 신규 배정액은 현금으로 두고 계획을 만료한다. / 1,355.38달러는 지연 장전 고가로만 참고한다. 첫 저항대 1,363.36~1,378.06달러의 상단 돌파 종가와 후속 지지를 확인하면 증액을 재검토한다. 1,483.84~1,513.49달러는 그 이후의 중기 관찰 구간이지 적정가나 매도 목표가가 아니다.","risk_condition_ko":"1,285.85 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":258.74,"market_data_asof":"2026-12-01T08:57:23+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.0,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"돌파는 262.48달러 초과 정규장 종가와 다음 실제 거래일의 같은 가격 재시험 및 지지를 함께 확인한다. / 눌림은 255.27~255.63달러 정규장 테스트, 같은 날 258.34달러 이상 종가 회복, 다음 실제 거래일의 258.34달러 이상 지지를 모두 확인한다.","risk_condition_ko":"255.27 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T08:57:23+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T09:00:23+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":368.08,"market_data_asof":"2026-12-01T04:40:00-05:00","market_data_clock_status":null,"session_vwap":368.15666748376026,"relative_volume":0.0684071911854496,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"2026-12-01 이후 확인된 정규장에서 362.80~365.37달러를 재시험하고 365.37달러 이상으로 마감하는지 본다. 바로 다음 거래 가능한 정규장의 365.37~366.00달러 호가는 스타터 검토 조건이지 자동 매수 신호가 아니다. / 369.69~372.52달러 저항대는 별도로 관찰한다. 372.52달러 위 종가, 거래량 확대, 되돌림 지지가 확인되면 386.90달러, 402.14달러, 415.34달러를 차례로 관찰한다.","risk_condition_ko":"362.8 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:40:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:43:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":153.09,"market_data_asof":"2026-12-01T04:30:00-05:00","market_data_clock_status":null,"session_vwap":152.5414732427376,"relative_volume":0.05373015790184197,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$153.47–$153.71 회복은 초기 관찰 신호다. $156.08 초과 정규장 종가에 거래량 개선이 동반되고 다음 실제 거래일에 $154.90–$156.08 하단이 지켜지는지 본다. / 첫 저항 $159.92–$165.05와 다음 저항 $171.50, 하방 지지 $145.39–$146.88과 $141.17을 추적한다. 첫 저항을 소화하기 전에는 더 먼 저항을 목표로 삼아 손익비를 높여 잡지 않는다.","risk_condition_ko":"145.39 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":782.39,"market_data_asof":"2026-12-01T04:10:00-05:00","market_data_clock_status":null,"session_vwap":779.3494828524769,"relative_volume":0.008284067692082914,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"778.98~787.81달러 회복은 관찰만 한다. 836.93~845.00달러는 반등 재평가 구간이고, 11월 30일 기준 50일선 876.53달러와 200일선 949.62달러는 추세 참고선이지 추가매수 신호가 아니다. / 747.00달러 이탈 뒤 708.97~719.74달러와 671.79~691.72달러를 하단 지지 후보로 관찰하되 자동 재진입하지 않는다.","risk_condition_ko":"752.8 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":332.3973,"market_data_asof":"2026-12-01T04:05:00-05:00","market_data_clock_status":null,"session_vwap":332.6075697211155,"relative_volume":0.011726373009438419,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"333.95~335.15달러 회복 후 335.15달러 위 정규장 종가와 다음 정규장의 지지를 확인한다. 342.50달러가 저항으로 남으면 추격하지 않는다. / 342.50달러가 지지로 바뀌어도 다음 저항 하단 348.98달러까지 기준가 대비 6.48달러뿐이다. 실제 진입가와 새 무효화 가격에 비용·갭 여유를 반영해 상방 우위가 명확해질 때만 소규모 진입을 재심사한다.","risk_condition_ko":"328.97 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":324.3,"market_data_asof":"2026-12-01T08:57:23+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.0,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"AVGO 329.78~329.82달러 회복은 반등 관찰 신호일 뿐이다. 339.19달러 상회 종가와 다음 정규 거래일 339.19~342.00달러 지지 확인이 모두 필요하다. 366.27달러는 장기 추세 저항이며 자동 익절선은 아니다. / 318.80달러 미회복 시 312.34~313.13달러, 300.86~301.08달러 순으로 지지 형성을 관찰한다. 278.00달러는 더 깊은 하락의 참고 저점이다. 어느 구간도 자동 매수선이 아니다.","risk_condition_ko":"318.8 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T08:57:23+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T09:00:23+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":72.29,"market_data_asof":"2026-12-01T04:10:00-05:00","market_data_clock_status":null,"session_vwap":72.02995989620193,"relative_volume":0.01462799010290237,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"72.39달러 회복은 초기 관찰 신호다. 72.96–73.48달러 저항대를 종가로 넘어선 뒤 다음 확인된 정규장에서 73.48–74.00달러 구간의 지지 여부를 확인한다. / 11월 30일 기준 50일선 79.50달러 부근을 회복해 지키고 거시 여건과 금 가격 반응이 맞물리면 중기 비중을 재평가한다. 200일선 86.80달러는 장기 추세 기준이지 단기 목표가가 아니다.","risk_condition_ko":"71.46 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMT","display_name":"AMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":184.57,"market_data_asof":"2026-12-01T04:20:00-05:00","market_data_clock_status":null,"session_vwap":185.5,"relative_volume":7.49318534523036e-05,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"178.21~180.11달러 지지 시험과 180.11달러 이상 마감을 우선 확인한다. 183.24달러 아래에서는 하락만으로 매수하지 않는다. / 185.34달러 회복과 거래량을 동반한 187.35달러 돌파·재시험은 관찰만 한다. 191.88~193.74달러와 195.66~197.01달러는 상승 여력을 점검할 저항 구간이며 자동 익절선이 아니다.","risk_condition_ko":"178.21 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":291.27,"market_data_asof":"2026-12-01T04:50:00-05:00","market_data_clock_status":null,"session_vwap":291.02374670184696,"relative_volume":0.0012730896624469,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"287.94달러 지지 시험 당일 291.74달러 이상 종가와 다음 실제 정규장의 291.74~292.70달러 회복 유지를 차례로 확인한다. 호가 한 번이나 범위 진입만으로는 매수하지 않는다. / 302.98달러 상회 종가, 거래 참여 개선, 후속 재시험 지지가 확인되면 별도 돌파 계획을 검토한다. 현 눌림 계획을 대체하거나 자동 차익실현을 지시하는 신호는 아니다.","risk_condition_ko":"279.88 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:50:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:53:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":530.54,"market_data_asof":"2026-12-01T04:50:00-05:00","market_data_clock_status":null,"session_vwap":530.6235294117647,"relative_volume":0.0007518355055762211,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"LIN 돌파: 정규장 종가가 533.94달러를 초과한 뒤 바로 다음 확인된 정규장에서 533.39~533.94달러 재시험 지지를 확인한다. / LIN 눌림: 같은 정규장에서 524.36~528.37달러를 시험하고 527.94달러 위에서 마감한 뒤 바로 다음 확인된 정규장에서 527.94달러 재시험 지지를 확인한다.","risk_condition_ko":"524.36 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:50:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:53:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":428.4365,"market_data_asof":"2026-12-01T05:10:00-05:00","market_data_clock_status":null,"session_vwap":429.2028985507246,"relative_volume":0.0009202294561581852,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"우선: 실제 정규장에서 425.81~426.77달러를 시험한 뒤 426.77달러를 초과해 마감하고, 다음 실제 정규장의 신선한 호가도 그 위를 유지하는지 본다. / 관찰 전용: 평소보다 뚜렷하게 강한 거래량을 동반한 432.01달러 초과 종가와 다음 정규장 재시험을 본다. 돌파선에서 첫 저항 435.95달러까지 3.94달러로 평균진폭 8.99달러의 절반도 안 된다. 441.41달러를 목표로 바꿔 추격을 정당화하지 않는다.","risk_condition_ko":"418.41 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":129.01,"market_data_asof":"2026-12-01T05:30:00-05:00","market_data_clock_status":null,"session_vwap":129.40991420400383,"relative_volume":0.012361736550902384,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 1일자 이후 실제 정규장 종가 128.75달러 이상과 바로 다음 실제 거래 세션의 매수 가능 가격 128.39~128.75달러를 순서대로 확인한다. 정규장 일정·거래정지 여부와 호가 시각·호가 차이는 실행 전에 별도로 확인한다. / 133.16~133.19달러와 134.84달러는 상승 여력 재평가 구간이다. 추격 매수나 자동 익절 가격이 아니다. 첫 지지 이탈 뒤에는 125.84달러와 123.27~123.83달러를 관찰하되 기존 계획을 자동으로 되살리지 않는다.","risk_condition_ko":"128.39 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"URI","display_name":"United Rentals","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1097.8035,"market_data_asof":"2026-12-01T04:00:00-05:00","market_data_clock_status":null,"session_vwap":1080.0,"relative_volume":3.520446937732787e-05,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$1,064~1,074 시험 후 저점에서 반등해 구간 내에서 마감하는지, 직후 정규장에서 $1,064~1,067 지지가 유지되는지 확인한다. / $1,090~1,110 저항과 $1,110 상회 후 지지 전환 여부를 점검한다. $1,150~1,169는 다음 저항이며 돌파는 현 계획의 매수 조건이 아니다.","risk_condition_ko":"1,053 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1073.01,"market_data_asof":"2026-12-01T05:15:00-05:00","market_data_clock_status":null,"session_vwap":1076.301131418625,"relative_volume":0.008502474014591288,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"같은 정규장에서 저가 1,066–1,075달러 시험과 1,075달러 이상 종가를 확인한다. 다음 정규장에서 1,075달러 지지와 1,075–1,077.75달러의 최신 가격을 함께 확인한다. / 1,066달러 미만 종가 이후에는 1,053.55–1,055.39달러 지지 여부만 관찰한다. 신규 매수 신호는 아니다.","risk_condition_ko":"1,066 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"JNJ","display_name":"JNJ","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":271.48,"market_data_asof":"2026-12-01T05:25:00-05:00","market_data_clock_status":null,"session_vwap":271.3605633802817,"relative_volume":0.001690263585984723,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"275.02달러 회복 마감과 다음 정규장 재시험을 우선 확인한다. 상방은 279.88달러, 285.67달러, 288.81달러 순으로 보고, 하방은 266.73달러와 263.37~263.40달러를 구분한다. 249.15달러는 장기 추세 참고선이다. / 재무 원공시의 공개 시각, 보고 통화·단위, 주당 수치의 주식 기준, 예탁증서 환산비와 적용 여부는 미확인이다. 거래 통화로 이를 추정하지 않고 공급사 수치는 기준시점 실적·주당순이익·가치평가 비교에서 제외한다. 특수 비용의 현금성, 운전자본 효과를 제외한 반복 현금창출력과 회사 실적 전망을 원공시에서 확인한다.","risk_condition_ko":"266.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:25:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":172.54,"market_data_asof":"2026-12-01T05:00:00-05:00","market_data_clock_status":null,"session_vwap":172.99266503667482,"relative_volume":0.0016676315219246204,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"171.40~172.21달러 정규장 눌림, 같은 날 172.21달러 위 종가, 다음 정규장 172.21달러 이상 지지를 순서대로 확인한다. / 174.56달러 위 종가와 후속 지지는 별도 증액 검토 신호이며 이번 첫 진입의 대체 조건은 아니다.","risk_condition_ko":"170.67 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":245.06,"market_data_asof":"2026-12-01T05:20:00-05:00","market_data_clock_status":null,"session_vwap":244.88888888888889,"relative_volume":5.800917740581584e-05,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"238.59~238.93달러 재시험과 같은 날 238.93달러 이상 종가를 확인한 뒤, 바로 다음 정규장에 238.93~239.50달러 범위와 체결 여건을 점검한다. 가격 조건만으로 주문하지 않는다. / 245.15~245.27달러의 회복·유지는 반등 진척 신호다. 250.45~251.26달러와 253.37달러는 저항이며 단독 매수·증액·이익실현 신호가 아니다.","risk_condition_ko":"238.59 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":94.9762,"market_data_asof":"2026-12-01T05:15:00-05:00","market_data_clock_status":null,"session_vwap":95.39361948955917,"relative_volume":0.025143867697985278,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"94.60~94.73달러 지지대 하단을 지킨 날 95.94달러 이상으로 마감하고, 직후 정규장에서 95.86~95.94달러 재시험이 유지되는지 확인한다. / 97.35달러 회복 후 평소보다 많은 정규장 거래량으로 98.30~98.78달러 저항대를 돌파·안착하는지 관찰한다. 100.56달러는 다음 저항이며 현재 계획의 대체 진입 신호가 아니다.","risk_condition_ko":"94.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":664.3,"market_data_asof":"2026-12-01T05:20:00-05:00","market_data_clock_status":null,"session_vwap":665.1246660730187,"relative_volume":0.007108378974517964,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"11월 30일 저점 658.46달러를 이탈한 뒤 회복하지 못하면 649.05~652.16달러 지지 시험을 관찰한다. 저점 이탈 자체는 매수 신호가 아니다. / 같은 정규장에서 눌림 시험과 종가 회복이 확인되면 직후 정규장의 신선한 호가와 비용·갭 반영 보상 대 위험을 점검한다.","risk_condition_ko":"649.05 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":353.77,"market_data_asof":"2026-12-01T05:15:00-05:00","market_data_clock_status":null,"session_vwap":355.4539559014267,"relative_volume":0.0027928639459200003,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"350.70~355.29달러 시험과 같은 날 355.29달러 이상 정규장 종가, 다음 실제 정규장의 지지 및 비용 후 손익비를 순서대로 확인한다. / 평소보다 많은 거래량을 동반한 363.65달러 초과 정규장 종가는 별도 재평가 신호다. 눌림 매수의 대체 조건이나 추격 매수 신호가 아니다.","risk_condition_ko":"347.71 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T05:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T05:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":575.05,"market_data_asof":"2026-12-01T09:59:25+00:00","market_data_clock_status":null,"session_vwap":575.1969480209824,"relative_volume":0.00764111459302488,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"11월 30일 저가 573.82달러부터 570.00달러까지의 지지와 576.91~580.51달러 회복 구간을 관찰한다. 회복만으로는 매수하지 않는다. / 거래량이 늘어난 583.73달러 초과 종가가 나오면 바로 다음 실제 정규장의 재시험 지지와 신선한 호가를 점검한다. 거래소 일정·단축장·거래정지 여부와 진입 조건 충족은 확인되지 않았다.","risk_condition_ko":"570 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T09:59:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T10:02:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"T","display_name":"T","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":23.0426,"market_data_asof":"2026-12-01T04:45:00-05:00","market_data_clock_status":null,"session_vwap":23.092778457772337,"relative_volume":0.0018494468090083237,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"11월 30일이 최신 완료 일봉이다. 12월 1일 지연 개장 전 시세로 주문하지 않는다. 지지 시험과 같은 날의 완료 종가, 바로 다음 정규장의 거래 가능 상태와 최신 호가를 순서대로 확인한다. / 원안 본문의 시각 제한 없음과 구조화 필드의 10:30 표기가 충돌한다. 이번 결정은 고정 시각을 적용하지 않는다. 주문 화면에 10:30 제한이 남아 있으면 주문 전에 적용 규칙을 재확인한다.","risk_condition_ko":"22.75 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:45:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:48:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SHEL","display_name":"SHEL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":97.3,"market_data_asof":"2026-12-01T04:55:00-05:00","market_data_clock_status":null,"session_vwap":97.20151376367932,"relative_volume":0.08436939424672357,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"96.72~96.81달러는 단기 강도 관찰대다. 97.49~98.12달러 저항대로 곧장 올라가도 추격하지 않는다. / 99.13달러 초과 마감과 20거래일 평균 초과 거래량을 확인한 뒤 다음 정규장의 재시험과 회복을 순서대로 확인한다. 정규장 운영, 거래정지 여부, 시세 신선도는 별도로 점검한다.","risk_condition_ko":"95.26 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-01T04:55:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-01T04:58:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-01T09:23:22.920242+09:00",
  "as_of": "2026-11-30T20:43:00+00:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
