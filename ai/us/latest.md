# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-10T14:28:30.060321+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261210T180109_local-scheduler-us-full",
  "producer_finished_at": "2026-12-10T20:48:31.085063+09:00",
  "analysis_run_id": "20261210T180109_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-10T20:18:58.194481+09:00",
  "analysis_trade_date_oldest": "2026-12-09",
  "analysis_trade_date_latest": "2026-12-09",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-09T04:10:00-05:00",
  "market_data_latest_at": "2026-12-10T05:40:00-05:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-10T20:19:40.040489+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-10T20:19:40.040489+09:00",
    "run_started_at": "2026-12-10T18:01:09.232924+09:00",
    "run_finished_at": "2026-12-10T20:48:31.085063+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23293556,
    "total_market_value_krw": 20436374,
    "total_unrealized_pnl_krw": -2857182,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 119750,
    "total_equity_krw": 21575316
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 538124,
      "current_price_krw": 446476,
      "market_value_krw": 5357721,
      "unrealized_pnl_krw": -1099771
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 288427,
      "current_price_krw": 286730,
      "market_value_krw": 3154034,
      "unrealized_pnl_krw": -18663
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 418346,
      "current_price_krw": 372316,
      "market_value_krw": 2233897,
      "unrealized_pnl_krw": -276179
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1854256,
      "current_price_krw": 1773169,
      "market_value_krw": 1773169,
      "unrealized_pnl_krw": -81087
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 548324,
      "current_price_krw": 442002,
      "market_value_krw": 1326006,
      "unrealized_pnl_krw": -318968
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132675,
      "current_price_krw": 132670,
      "market_value_krw": 1194033,
      "unrealized_pnl_krw": -43
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 263586,
      "current_price_krw": 177157,
      "market_value_krw": 1062943,
      "unrealized_pnl_krw": -518574
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1452712,
      "current_price_krw": 975480,
      "market_value_krw": 975480,
      "unrealized_pnl_krw": -477232
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 359585,
      "current_price_krw": 460006,
      "market_value_krw": 920013,
      "unrealized_pnl_krw": 200842
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1400534,
      "current_price_krw": 1860711,
      "market_value_krw": 811391,
      "unrealized_pnl_krw": 200667
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 653670,
      "current_price_krw": 467610,
      "market_value_krw": 467610,
      "unrealized_pnl_krw": -186060
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 561824,
      "current_price_krw": 427917,
      "market_value_krw": 427917,
      "unrealized_pnl_krw": -133907
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134347,
      "current_price_krw": 98753,
      "market_value_krw": 395015,
      "unrealized_pnl_krw": -142374
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342988,
      "current_price_krw": 337145,
      "market_value_krw": 337145,
      "unrealized_pnl_krw": -5843
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":216.11,"market_data_asof":"2026-12-09T04:10:00-05:00","market_data_clock_status":null,"session_vwap":216.9175654853621,"relative_volume":0.005125420619112328,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"215.69~216.12달러 지지 재시험 당일의 216.12달러 초과 종가와 바로 다음 실제 정규장의 지지 방어를 확인한다. / 221.56달러 돌파 후 안착과 거래 참여 개선은 관찰만 한다. 다음 저항은 224.20~224.45달러이며 돌파 매수는 하지 않는다.","risk_condition_ko":"215.69 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.5098,"market_data_asof":"2026-12-10T04:50:00-05:00","market_data_clock_status":null,"session_vwap":100.50597567280742,"relative_volume":0.26964321761229465,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"100.47달러 초과~100.49달러 이하에서 완료 일봉과 다음 정규장 가격을 모두 확인한다. 100.47달러 미만 종가가 나오면 100.43달러를 후속 관찰 기준으로만 본다. / 100.50달러 초과 종가와 다음 정규장 안착은 추세 참고 신호이며 대체 매수 조건이 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:50:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:53:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":730.64,"market_data_asof":"2026-12-10T04:20:00-05:00","market_data_clock_status":null,"session_vwap":732.4471610101335,"relative_volume":0.03390109487803779,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"747.92~752.88달러 회복과 거래량 개선은 반등 관찰 신호다. 772.74~785.17달러 저항 앞에서는 추격하지 않는다. / 852.36달러 초과 정규장 종가 후 다음 정규장에서 841.39~852.36달러 재시험과 상단 재돌파를 확인한다.","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":348.59,"market_data_asof":"2026-12-10T04:05:00-05:00","market_data_clock_status":null,"session_vwap":348.32225989411666,"relative_volume":0.06156364179972234,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"348.14~348.16달러 재시험 방어 후 350.42달러 회복 여부를 관찰한다. 354.70달러는 첫 저항이며 이 경로는 매수를 승인하지 않는다. / 360.83달러 초과 종가와 4,130만 주 초과 거래량 이후, 바로 다음 정규 세션에서 359.50~360.83달러를 재시험하고 360.83달러를 다시 초과하는지 확인한다.","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":321.08,"market_data_asof":"2026-12-10T04:05:00-05:00","market_data_clock_status":null,"session_vwap":321.71721369825076,"relative_volume":0.33773577951488115,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"318.62~321.23달러 회복과 326.57달러 재돌파는 관찰 신호다. 328.92~329.82달러 첫 저항이 가까워 단독 매수 신호로 쓰지 않는다. / 335.03달러 상회 마감 뒤 다음 거래일 지지, 최신 정규장 시세가 335.03달러 초과~337.00달러 이하인지, 비용 반영 손익비를 차례로 확인한다. 344.08달러는 다음 저항이다.","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1310.0,"market_data_asof":"2026-12-10T04:30:00-05:00","market_data_clock_status":null,"session_vwap":1326.3694117647058,"relative_volume":0.029059369495202797,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"1,336.85달러를 회복·유지한 뒤 비교 가능한 최근 정규장보다 거래량이 늘고 정규장 종가가 1,359.89달러를 엄격히 초과하며, 다음 실제 거래일에도 돌파선을 지키거나 되찾으면 재평가한다. 이 조건은 주문을 발동하지 않는다. / 첫 저항대 1,376.00~1,386.51달러를 넘어 안착하면 다음 저항대 1,438.03~1,464.00달러까지의 보상과 확인된 지지선까지의 위험을 비용 차감 후 다시 비교한다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":133.0308,"market_data_asof":"2026-12-10T04:35:00-05:00","market_data_clock_status":null,"session_vwap":132.63281630613287,"relative_volume":0.24558323018074524,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$134.39~$135.38 회복을 관찰한다. $135.38 초과 정규장 종가는 관찰 신호일 뿐이다. 다음 거래일 재시험을 보되 $136.51과 $138.81~$141.18 저항을 앞두고 추격하지 않는다. / $141.18 초과 정규장 종가와 다음 실제 거래일의 지지가 확인되면, 가까운 $146.24까지의 보상을 재시험 실패 손실·갭·왕복 거래비용과 먼저 비교한다. $150.57 도달을 전제하거나 손절 폭을 억지로 좁히지 않는다. 두 가격 확인만으로 자동 매수하지 않는다.","risk_condition_ko":"128.75 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:35:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:38:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.34,"market_data_asof":"2026-12-10T04:20:00-05:00","market_data_clock_status":null,"session_vwap":74.54227476759303,"relative_volume":0.14054951018009612,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"76.95달러 초과 마감과 다음 정규장 지지 확인 후 실제 진입가부터 다음 저항까지의 보상을 유효한 무효화 거리 및 거래비용과 비교한다. 76.95달러에서 50일선 78.05달러까지 1.10달러는 평균 실제 변동폭 1.64달러보다 작다는 경고이지 일률적인 매수 금지 기준은 아니다. 손익비를 맞추려고 손절을 억지로 당기거나 200일선 85.89달러를 단기 목표로 쓰지 않는다. / 78.05달러 회복·유지는 중기 약세 완화 신호이며, 85.89달러는 별도의 장기 추세 기준이다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1406.0682,"market_data_asof":"2026-12-10T04:30:00-05:00","market_data_clock_status":null,"session_vwap":1405.4245490541134,"relative_volume":0.015598159559829742,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"2026-12-17까지 정규장 운영 여부와 시세 최신성을 따로 확인하고, 지지 시험·종가 회복·다음 정규장 재시험 순서를 관찰한다. 기한 안에 모두 확인되더라도 자동 진입하지 않는다. 체결 가능 가격과 비용, 새 지지·저항과 갭 위험, 공식 일정 및 포트폴리오 여력이 개선될 때만 별도 스타터를 검토한다. / 1,429~1,438달러는 첫 저항이다. 1,451~1,458달러는 상단 관찰 구간이며, 1,458달러에서 1,475.25달러까지 17.25달러는 12월 9일 기준 평균 실제 변동폭 39.02달러의 절반에도 못 미쳐 추격하지 않는다.","risk_condition_ko":"1,390 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":336.76,"market_data_asof":"2026-12-10T09:54:12+00:00","market_data_clock_status":null,"session_vwap":339.19246743389226,"relative_volume":0.21784351934059018,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"347.65달러는 첫 반등 점검선이다. 351.39~353.76달러 회복 구간의 상단을 정규장 종가로 엄격히 넘고 다음 정규장 재시험을 통과해야 최초 매수를 검토한다. / 379.24~381.87달러는 첫 저항, 401.86~402.30달러는 중장기 추세 회복 관찰 구간이다. 두 구간 모두 자동 매도 목표가 아니며, 401.86~402.30달러 회복을 소규모 진입의 필수 조건으로 삼지 않는다.","risk_condition_ko":"332.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T09:54:12+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T09:57:12+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":348.37,"market_data_asof":"2026-12-10T09:04:49+00:00","market_data_clock_status":null,"session_vwap":347.74172993735755,"relative_volume":0.1079708936145225,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"362.17달러 초과 종가와 거래량 증가를 확인한 뒤, 바로 다음 실제 정규장에서 360.51~362.17달러 지지 재시험과 362.17달러 재돌파를 확인한다. / 상방은 376.18~387.49달러 저항과 하락 중인 50일선 418.70달러, 하방은 343.65달러와 331.12~336.72달러, 그 아래 318.88~321.57달러를 관찰한다.","risk_condition_ko":"331.12 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T09:04:49+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T09:07:49+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":280.64,"market_data_asof":"2026-12-10T04:20:00-05:00","market_data_clock_status":null,"session_vwap":280.58705498878214,"relative_volume":0.11626346825860201,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"283.33~283.38달러 회복은 예비 신호다. 285.80달러 초과 종가와 다음 실제 거래일 지지 확인 없이는 매수하지 않는다. / 반등 시 291.76달러와 299.75~301.45달러를 차례로 점검한다. 12월 9일 기준 50일선 307.67달러와 200일선 334.95달러는 중장기 추세 재평가 기준이다.","risk_condition_ko":"278.22 이하 하락, 종가 확인 후 (거래량 조건 없음) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":254.4006,"market_data_asof":"2026-12-10T09:04:49+00:00","market_data_clock_status":null,"session_vwap":254.17427383395213,"relative_volume":0.07748838237599831,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 10일부터 완료된 정규장 종가가 252.33달러 초과, 255.70달러 미만이어야 한다. 그 직후 실제 다음 정규장에서 252.33달러 초과~252.90달러 이하의 지지 재시험을 확인한다. / 267.00달러 초과 종가와 거래량 회복 및 재시험은 별도 재평가 신호다. 첫 저항 270.75달러까지 3.75달러뿐이므로 이번 소규모 진입의 대체 조건은 아니다.","risk_condition_ko":"251.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T09:04:49+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T09:07:49+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":326.51,"market_data_asof":"2026-12-09T04:15:00-05:00","market_data_clock_status":null,"session_vwap":332.1326530612245,"relative_volume":0.01313309186393224,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"ETN이 337.10달러를 종가로 회복하고 이후 349.96달러를 평소보다 많은 일거래량으로 종가 돌파하는지 본다. 다음 거래일 지지 또는 재돌파를 확인해도 356.00~362.95달러까지의 보상 대비 위험을 다시 계산한다. / 324.25~326.46달러 지지와 320.09달러 무효화선은 신규 매수와 별개로 보유 위험을 판단하는 기준이다. 308.22달러와 301.43달러는 하방 관찰 수준이지 손절을 늦출 근거가 아니다.","risk_condition_ko":"324.25 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":126.11,"market_data_asof":"2026-12-09T05:05:00-05:00","market_data_clock_status":null,"session_vwap":125.58598675496688,"relative_volume":0.03195400126505362,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"124.27~125.05달러 정규장 저점 시험, 거래량 개선을 동반한 125.05달러 초과 마감, 다음 거래일 지지 재시험을 순서대로 확인한다. / 128.34~128.75달러 회복은 추세 재개 관찰 신호다. 128.75달러 초과 마감 후 거래량과 지지 전환이 확인돼도 자동 매수하지 않고 130.52달러와 132.53~133.19달러까지의 보상과 위험을 다시 계산한다.","risk_condition_ko":"123.03 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":437.82,"market_data_asof":"2026-12-09T05:25:00-05:00","market_data_clock_status":null,"session_vwap":438.00637813211847,"relative_volume":0.006867237611513126,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$441.49 초과 종가와 갱신된 20일 평균을 넘는 거래량을 확인한 뒤, 다음 실제 정규장의 $441.41~$441.49 지지 전환과 $441.49 초과 시세를 확인한다. / $432.24~$434.78 시험 후 거래량 개선과 $434.78 초과 종가를 확인하고, 다음 실제 정규장에 지지 유지와 $434.78 초과 시세를 확인한다.","risk_condition_ko":"430.96 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:25:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1082.5,"market_data_asof":"2026-12-10T05:10:00-05:00","market_data_clock_status":null,"session_vwap":1077.9176877159912,"relative_volume":0.025360003696839998,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"COST의 1,071.22~1,079.13달러 지지 방어와 1,084.18~1,086.39달러 회복대 재확인을 관찰한다. 원안의 종가와 다음 정규장 조건을 모두 충족해도 주문 신호가 아니다. / 새 정규장 지지가 형성되면 실제 진입가와 검증된 무효화 수준으로 손익비를 다시 계산한다. 1,094.04~1,101.30달러 저항대의 지지 전환도 재평가 계기다. 1,118.45달러 전고점은 확정 목표가나 대체 진입 신호가 아니다.","risk_condition_ko":"1,071.22 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T05:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T05:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SO","display_name":"SO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":95.588,"market_data_asof":"2026-12-10T03:55:00-05:00","market_data_clock_status":null,"session_vwap":94.22222222222223,"relative_volume":7.022590473776894e-05,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 10~17일에는 94.96달러 초과 정규장 종가와 바로 다음 정규장의 94.65~94.96달러 재시험을 관찰한다. 두 단계가 충족되어도 현재 가격 구조에서는 매수하지 않는다. / 거래량 증가를 동반한 95.50~95.63달러 돌파와 지지 전환, 또는 이후 정규장에서 더 유리한 진입가와 근거 있는 무효화 수준이 형성되면 별도 셋업을 평가한다. 가까운 저항까지의 순보상이 비용과 갭을 반영한 위험을 뚜렷하게 넘어야 하며, 97.02달러를 끌어와 추격을 정당화하지 않는다.","risk_condition_ko":"93.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T03:55:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T03:58:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":673.0765,"market_data_asof":"2026-12-09T05:10:00-05:00","market_data_clock_status":null,"session_vwap":671.3517682468021,"relative_volume":0.019372940717123456,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"681.99~682.16달러는 전고점 저항대다. 682.16달러를 엄격히 웃도는 거래량 동반 종가와 다음 거래일 재시험만 조건부 신규 진입에 사용한다. / 672.00~673.77달러는 눌림 관찰 구간이며 독립 매수 신호가 아니다. 이탈하면 664.48~667.73달러를 확인하고, 하단 종가 이탈 뒤에는 655.86~657.16달러를 관찰한다. 하위 지지대는 손절 연기나 자동 재진입의 근거가 아니다.","risk_condition_ko":"664.48 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":175.9247,"market_data_asof":"2026-12-09T05:30:00-05:00","market_data_clock_status":null,"session_vwap":176.62795623014472,"relative_volume":0.00637874580764176,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"178.24달러 초과 종가와 거래량 확대 후 다음 실제 정규장에서 돌파 가격 지지 확인. / 175.13~175.40달러 구간에서 지지 형성 후 거래량을 동반한 175.40달러 초과 종가와 다음 실제 정규장 지지 확인.","risk_condition_ko":"172 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":343.026,"market_data_asof":"2026-12-10T05:40:00-05:00","market_data_clock_status":null,"session_vwap":343.40485829959516,"relative_volume":0.00888849492845207,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"정규장 종가가 346.82달러를 엄격히 초과하고 거래량이 뚜렷하게 확대된 뒤, 다음 실제 거래일에 343.59달러 지지를 재확인한다. / 343.59달러를 회복하지 못하면 335.42~336.22달러의 종가 지지를 관찰하되 별도 매수 신호로 쓰지 않는다.","risk_condition_ko":"335.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T05:40:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T05:43:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":205.0,"market_data_asof":"2026-12-09T05:45:00-05:00","market_data_clock_status":null,"session_vwap":205.27209302325582,"relative_volume":0.002153538265757621,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$201.34~$202.03 시험 후 $202.03 초과 종가와 바로 다음 실제 거래일의 지지 재시험. 확인된 실행 가격이 $202.03 초과~$204.15 이하일 때만 첫 진입을 검토한다. / $209.77 초과 종가에 거래량 확대가 동반되고 다음 거래일에도 안착하면 별도 돌파 계획을 재평가한다. 이번 눌림 매수의 대체 신호는 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:45:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:48:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":290.87,"market_data_asof":"2026-12-09T05:50:00-05:00","market_data_clock_status":null,"session_vwap":291.3470031545741,"relative_volume":0.0023055096582121556,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"287.11~287.27달러 눌림과 289.62달러 초과 종가가 같은 정규장에서 형성된 뒤 다음 실제 정규장에서 지지 확인 / 292.08달러는 첫 저항, 294.50~295.46달러는 후속 저항이다. 어느 쪽도 단독 매수 또는 자동 익절 신호가 아니다.","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:50:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:53:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":96.1795,"market_data_asof":"2026-12-10T05:30:00-05:00","market_data_clock_status":null,"session_vwap":96.29102074118607,"relative_volume":0.023173240131006672,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"정규장 저가가 $95.30~$95.83 안에 들고 같은 날 종가가 $95.83을 엄격히 초과한 뒤 다음 정규장에서 $95.83 재시험 후 지지. / $97.19 위 종가와 평소 같은 시간대보다 활발한 거래, 다음 정규장 지지 전환을 별도로 관찰한다. $98.23 및 $99.14~$100.00은 저항이며 현재 눌림 진입의 대체 신호가 아니다.","risk_condition_ko":"95.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T05:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T05:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"OKTA","display_name":"Okta","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":206.0,"market_data_asof":"2026-12-09T04:40:00-05:00","market_data_clock_status":null,"session_vwap":206.2970512566792,"relative_volume":0.02538551120575912,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 9일 저가 208.25달러를 이탈하면 204.22~205.01달러 지지 반응을 관찰한다. / 지지 구간 방어, 212.62달러 초과 종가, 직전 정규장 대비 거래량 증가, 다음 정규장 재시험이 모두 확인되면 스타터의 실질 보상과 위험 예산을 점검한다.","risk_condition_ko":"204.22 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:40:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:43:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":510.5055,"market_data_asof":"2026-12-09T04:50:00-05:00","market_data_clock_status":null,"session_vwap":516.2419786096257,"relative_volume":0.007115317211843622,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"514.42~514.82달러 지지 시험과 519.99달러 초과 종가가 같은 정규장에서 나오는지 확인한다. 거래량은 직전 완료 정규장과 비교하고 20일 평균도 참여 강도의 참고치로 본다. / 532.90~535.01달러 저항 돌파와 재시험은 관찰만 한다. 535.01달러에서 다음 저항 544.73달러까지 약 하루 평균 변동폭만 남아 추격하지 않는다.","risk_condition_ko":"504.98 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:50:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:53:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":248.5515,"market_data_asof":"2026-12-10T04:00:00-05:00","market_data_clock_status":null,"session_vwap":252.0,"relative_volume":6.775054251327976e-06,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$250.15~$251.26 재시험 후 거래량을 동반해 $251.26을 초과해 마감하는지, 바로 다음 정규장에도 구간 내 지지가 유지되는지 확인한다. / $255.22 회복과 $258.23 초과 종가 및 후속 안착은 관찰만 한다. 두 가격 모두 자동 매수나 차익 실현 기준이 아니다.","risk_condition_ko":"246.94 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SNPS","display_name":"Synopsys","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":450.5,"market_data_asof":"2026-12-10T04:55:00-05:00","market_data_clock_status":null,"session_vwap":450.69683050068903,"relative_volume":0.023535483714731773,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"거래량을 동반한 470.35달러 초과 정규장 종가를 확인한 뒤 바로 다음 실제 거래일에 지지 전환과 최신 정규장 시세를 확인한다. 지지 전환은 호가 한 건으로 판단하지 않는다. / 453.76달러는 50일선 관찰 기준일 뿐 매수 조건이 아니다. 이 선을 지키지 못하면 437.24~440.21달러를, 그 아래에서는 419.81~423.11달러와 388.69~391.86달러를 차례로 본다. 돌파가 유지되면 487.36~491.39달러에서 보유를 재평가한다.","risk_condition_ko":"437.24 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T04:55:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T04:58:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":572.2872,"market_data_asof":"2026-12-10T05:30:00-05:00","market_data_clock_status":null,"session_vwap":571.5503073439016,"relative_volume":0.01359223514434879,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"거래소 일정·거래 상태·새 공시·시세 신선도를 확인한 뒤 567.13~568.43달러 지지 시험, 거래량을 동반한 575.11달러 초과 종가, 바로 다음 정규장 재시험을 순서대로 점검한다. / 585.00~587.87달러는 첫 저항이다. 587.87달러 돌파가 유지되면 593.66~596.92달러를 관찰하되 별도 매수 신호나 손익비 산정 목표로 쓰지 않는다.","risk_condition_ko":"564.57 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-10T05:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-10T05:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":349.89,"market_data_asof":"2026-12-09T05:05:00-05:00","market_data_clock_status":null,"session_vwap":350.02398401065955,"relative_volume":0.006076913025015561,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"360.00–361.27은 첫 저항, 363.36–363.73은 돌파 판단 구간으로 관찰한다. / 345.72–345.75를 지키고 종가가 349.82를 회복하면 반등의 질은 개선되지만 별도 매수 신호는 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-10T03:33:16.405868+09:00",
  "as_of": "2026-12-10T03:08:26+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
