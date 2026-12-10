# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-10T11:22:00.744097+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261210T042523_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-10T04:28:31.548964+09:00",
  "analysis_run_id": "20261209T180043_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-09T19:56:56.048160+09:00",
  "analysis_trade_date_oldest": "2026-12-08",
  "analysis_trade_date_latest": "2026-12-08",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-09T14:27:00-05:00",
  "market_data_latest_at": "2026-12-09T19:27:21+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-10T04:28:20.886869+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-10T04:28:20.886869+09:00",
    "run_started_at": "2026-12-10T04:25:23.009315+09:00",
    "run_finished_at": "2026-12-10T04:28:31.548964+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23237066,
    "total_market_value_krw": 20176755,
    "total_unrealized_pnl_krw": -3060311,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 118630,
    "total_equity_krw": 21314577
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 536819,
      "current_price_krw": 440285,
      "market_value_krw": 5283422,
      "unrealized_pnl_krw": -1158416
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 287727,
      "current_price_krw": 284784,
      "market_value_krw": 3132627,
      "unrealized_pnl_krw": -32379
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 417331,
      "current_price_krw": 368164,
      "market_value_krw": 2208984,
      "unrealized_pnl_krw": -295007
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1849761,
      "current_price_krw": 1739189,
      "market_value_krw": 1739189,
      "unrealized_pnl_krw": -110572
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 546995,
      "current_price_krw": 434306,
      "market_value_krw": 1302920,
      "unrealized_pnl_krw": -338066
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132353,
      "current_price_krw": 132331,
      "market_value_krw": 1190986,
      "unrealized_pnl_krw": -196
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 262947,
      "current_price_krw": 172066,
      "market_value_krw": 1032397,
      "unrealized_pnl_krw": -545286
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1449191,
      "current_price_krw": 965938,
      "market_value_krw": 965938,
      "unrealized_pnl_krw": -483253
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 358714,
      "current_price_krw": 458746,
      "market_value_krw": 917493,
      "unrealized_pnl_krw": 200065
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1397138,
      "current_price_krw": 1855226,
      "market_value_krw": 808999,
      "unrealized_pnl_krw": 199756
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 652085,
      "current_price_krw": 459563,
      "market_value_krw": 459563,
      "unrealized_pnl_krw": -192522
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 560462,
      "current_price_krw": 409083,
      "market_value_krw": 409083,
      "unrealized_pnl_krw": -151379
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134021,
      "current_price_krw": 97276,
      "market_value_krw": 389107,
      "unrealized_pnl_krw": -146979
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342157,
      "current_price_krw": 336047,
      "market_value_krw": 336047,
      "unrealized_pnl_krw": -6110
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":334.56,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":338.9430533754955,"relative_volume":0.3810448952698118,"spread_bps":9.261610623963737,"day_high":342.295,"day_low":333.2392,"execution_condition_ko":"위험 대응 조건: 336.34 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"336.34 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":733.41,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":741.3235325524876,"relative_volume":0.3458300731510635,"spread_bps":15.522241738490889,"day_high":747.78,"day_low":728.0,"execution_condition_ko":"위험 대응 조건: 716.38 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":216.39,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":217.95786571175813,"relative_volume":0.33549573428141094,"spread_bps":0.9241717111030826,"day_high":219.435,"day_low":216.01,"execution_condition_ko":"위험 대응 조건: 215.58 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"215.58 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":349.81,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":349.9213527927355,"relative_volume":0.24926447830114676,"spread_bps":16.302715689218562,"day_high":354.1593,"day_low":338.06,"execution_condition_ko":"위험 대응 조건: 318.88 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"318.88 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":279.84,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":282.89227289453106,"relative_volume":0.5030851208740138,"spread_bps":3.5732151790188924,"day_high":285.12,"day_low":278.97,"execution_condition_ko":"위험 대응 조건: 281.5 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"281.5 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1321.505,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":1329.5163169222492,"relative_volume":0.21481564387689486,"spread_bps":17.849174475679742,"day_high":1344.9999,"day_low":1287.61,"execution_condition_ko":"1283.30~1290.00달러 회복은 지지 관찰 신호일 뿐 매수 조건이 아니다. 하단 이탈 후 1174.00~1196.20달러는 하방 관찰 구간이지 감축을 미룰 근거가 아니다. / 1337.80달러 초과 종가와 직전 완료 거래일 대비 정규장 거래량 증가를 확인한 뒤, 바로 다음 거래일에만 1335.96~1337.80달러 재시험을 평가한다. 비교 기준일 거래량이 낮았다면 소폭 증가를 강한 매수 참여로 해석하지 않는다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.4948,"market_data_asof":"2026-12-10T04:27:15+09:00","market_data_clock_status":null,"session_vwap":100.49541009783098,"relative_volume":0.5138091400046868,"spread_bps":0.9950743818105494,"day_high":100.5,"day_low":100.49,"execution_condition_ko":"12월 9일 이후 적격 정규장 종가와 바로 다음 실제 정규장의 최신 매도호가 및 매수 지정가가 모두 $100.47 초과~$100.49 이하인지 확인한다. / $100.51~$100.52 회복, 거래 참여 개선, 이후 $100.57 접근은 추세 관찰용이며 별도 매수·익절 신호가 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T04:27:15+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T04:29:15+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1409.36,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":1415.6078158637447,"relative_volume":0.3068022770214233,"spread_bps":4.399284761446074,"day_high":1429.0,"day_low":1406.45,"execution_condition_ko":"$1,408–1,410 회복은 관찰만 한다. $1,390–1,397 시험과 당일 $1,397 초과 정규장 마감, 다음 실제 정규장 재시험 지지가 모두 충족돼야 스타터를 검토한다. / $1,436.99–1,451.26 저항 소화, $1,460.40 상회 후 지지, $1,475.25 전고점 반응을 관찰한다. $1,460.40에서 전고점까지 $14.85는 일봉 평균진폭 $40.24보다 짧아 돌파를 추격하지 않는다.","risk_condition_ko":"1,372.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":130.86,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":133.18376546585034,"relative_volume":0.3837423756065153,"spread_bps":2.2926139620191153,"day_high":134.39,"day_low":129.71,"execution_condition_ko":"판단 기준은 2026-12-09 미국 동부시간 04:41:23이다. 제공된 마지막 완료 일봉은 12월 8일 종가 $129.86이다. 12월 9일 04:30에 보고된 $128.85는 127초 지연된 장전 가격으로, 거래일 일정·정규장 상태·거래 정지 여부·체결 가능 호가 또는 가격 조건 충족을 확인해 주지 않는다. / $132.46–$132.93 구간을 관찰한다. 완료된 정규장 종가가 $132.93을 엄격히 웃돌고 다음으로 확인된 정규장에서 그 위를 지키거나 다시 웃돌면, 1차 공시에서 중대한 회계 불확실성이 해소된 경우에만 첫 매수를 재심사한다. 가격 회복만으로는 매수하지 않는다.","risk_condition_ko":"126.54 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":330.2,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":331.061459795594,"relative_volume":0.3680758916990331,"spread_bps":13.022607852935591,"day_high":334.06,"day_low":324.25,"execution_condition_ko":"320.09달러 종가 지지 유지, 331.96달러 회복, 직전 20개 완료 세션 평균을 넘는 정규장 거래량을 동반한 337.22달러 초과 종가, 바로 다음 정규장의 재시험 방어를 순서대로 관찰한다. / 349.96달러 첫 저항을 소화한 뒤 새 지지가 형성되거나, 더 유리한 가격과 근거 있는 무효화선이 생기면 별도 진입 구도로 재검토한다. 356.00~362.95달러는 후속 저항이며, 372.90달러와 392.62달러는 중장기 추세 참고선이다.","risk_condition_ko":"320.09 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":73.8501,"market_data_asof":"2026-12-09T14:27:00-05:00","market_data_clock_status":null,"session_vwap":74.58110919493747,"relative_volume":0.43792215215593955,"spread_bps":1.3529053642704616,"day_high":75.4746,"day_low":73.47,"execution_condition_ko":"완료된 정규장 종가가 74.93~75.15달러 저항대 상단을 엄격히 넘으면 다음 확인된 거래일에 75.15달러가 지지되는지 또는 재돌파되는지 본다. 거래 참여 개선은 참고 신호이며 매수 승인이 아니다. / 76.89~77.21달러 저항대를 통과하고 갱신된 50일선 위 정규장 종가와 다음 거래일 지지가 확인되면 재평가한다. 78.18달러는 2026-12-08 기준 50일선이며, 86.02달러는 200일선 참고값이지 목표가가 아니다. 새 상단 목표와 무효화선으로 비용 반영 손익비가 2대 1 이상인지 확인한다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T14:27:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T14:29:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":311.065,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.39407347790268865,"spread_bps":4.177176549973345,"day_high":318.045,"day_low":309.7,"execution_condition_ko":"315.10달러와 317.18달러 회복은 초기 반등 관찰 신호일 뿐 매수 조건은 아니다. 회사 전망이 확인된 뒤 321.12달러 초과 종가와 다음 정규장 재시험을 확인한다. / 328.92~329.82달러는 첫 저항대이며 자동 익절 구간은 아니다. 335.80달러와 366.21달러는 각각 중기와 장기 추세 회복 기준이다.","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":348.7975,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.2856760527436484,"spread_bps":0.8602027211071587,"day_high":353.8446,"day_low":348.14,"execution_condition_ko":"354.70달러 회복은 12월 8일 고점 회복일 뿐이다. 거래량을 동반한 360.83달러 초과 종가와 다음 정규장 재시험·재돌파를 구분해 추적한다. / 348.16–350.54달러에서 하락이 멈추고 350.54달러를 회복하는지 관찰한다. 별도 매수 신호는 아니며 348.16달러 이탈 시 343.72–345.01달러 지지 구간을 먼저 본다.","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":255.54,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.31311655119032256,"spread_bps":2.348888192922106,"day_high":260.8,"day_low":254.84,"execution_condition_ko":"정규장 저가가 255.66~256.23달러이고 같은 날 종가가 256.23달러를 엄격히 웃돈 뒤, 다음 실제 거래일에 256.23달러 초과 256.90달러 이하에서 지지가 유지되는지 확인한다. / 267.00달러를 엄격히 웃도는 종가에 거래 참여 확대와 다음 거래일 지지가 동반되면 272.63~275.34달러까지의 여유를 검토한다. 별도 돌파 검토일 뿐 이 계획의 매수 신호는 아니다.","risk_condition_ko":"252.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":438.29,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":439.3782729145004,"relative_volume":0.3879116191715859,"spread_bps":3.422664886880407,"day_high":441.49,"day_low":434.78,"execution_condition_ko":"실제 거래 일정과 V의 거래 가능 상태를 확인한다. 거래량을 동반한 441.41달러 초과 종가 또는 눌림 구간 시험 후 432.24달러 초과 종가가 나오면 직후 거래일 지지와 비용 차감 후 손익비를 재심사한다. / 영국 조사 원문과 조치 범위, V의 실적·전망 원문, 국경 간 결제량, 인센티브 차감 후 순매출과 시장 추정치 변화를 확인한다. 연준 결정과 소비·금리·달러 방향은 미확인이다.","risk_condition_ko":"429.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":204.435,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":204.8334281092365,"relative_volume":0.3051566433813649,"spread_bps":5.86969281940934,"day_high":206.24,"day_low":202.65,"execution_condition_ko":"$201.34~$202.03 눌림을 시험한 일봉이 $202.03 초과로 마감한 뒤, 바로 다음 확인 거래일의 재시험과 지지 유지 여부를 본다. / $207.21~$209.77 저항대에서 $209.77 초과 마감에 거래량 증가와 후속 지지가 동반되는지 본다. 이 돌파는 이번 조건부 스타터의 대체 경로가 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANET","display_name":"Arista Networks","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":193.61,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":194.7330586904745,"relative_volume":0.25782486788737474,"spread_bps":14.975084557590584,"day_high":196.41,"day_low":191.0,"execution_condition_ko":"188.73~190.20달러 눌림 시험, 190.20달러 초과 종가, 다음 거래 세션의 재시험과 거래량을 동반한 회복을 순서대로 확인한다. 12월 8일 거래량은 전일보다 약 42% 늘었지만 12월 3일 반등 때보다 적어 추세 전환 근거로는 부족하다. / 198.62~201.15달러 저항 통과와 204.66달러 돌파 후 지지 전환을 관찰한다. 207.17달러까지 2.51달러에 불과하므로 이번 계획에서는 돌파 매수를 승인하지 않는다.","risk_condition_ko":"188.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":340.79,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":343.8934440272969,"relative_volume":0.3861058078478055,"spread_bps":14.67351430667645,"day_high":346.79,"day_low":335.42,"execution_condition_ko":"매수 후보: 실제 정규장 저가가 323.95~326.47달러에 들어오고 같은 날 종가가 326.47달러를 엄격히 넘어야 한다. 바로 다음 실제 거래일 정규장에서 326.47달러를 재시험한 뒤 최신 가격이 다시 그 위에 있어야 하며, 그날 확인하지 못하면 해당 신호는 폐기한다. / 돌파 관찰: 341.35~343.59달러 저항대에서 343.59달러 초과 종가, 비교 가능한 정규장 거래량 개선, 후속 재시험 지지를 확인한다. 이는 눌림목 진입의 대체 신호가 아니며 346.90달러는 다음 저항 참고선이다.","risk_condition_ko":"323.95 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":516.47,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":519.0903865732275,"relative_volume":0.2512313280788782,"spread_bps":6.00292400491967,"day_high":522.285,"day_low":515.8539,"execution_condition_ko":"판단 시각은 2026년 12월 9일 05:29:49 미국 동부시간이며 조건부 계획은 만료되지 않았다. 확보된 장중 봉은 12월 8일 05:05 개장 전 자료로, 12월 9일 정규장 상태나 조건 충족을 보여주지 않는다. 주문 전 실제 정규장 여부, 거래정지, 최신 체결 가능 호가와 스프레드, 임박한 실적·공시 일정을 확인한다. / 532.31~532.90달러는 저항 관찰 구간이다. 532.90달러 돌파는 별도 재평가 신호일 뿐 추격 매수를 허용하지 않는다. 조건 미충족 시 신규 자금은 현금으로 두고, 시장 노출이 목적이라면 비용과 시장 하락 위험을 감안해 미국 광역 분산 상장지수펀드와 비교한다.","risk_condition_ko":"506.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"IBM","display_name":"IBM","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":283.15,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":286.4334173623339,"relative_volume":0.5757917877036519,"spread_bps":15.187101559327063,"day_high":290.34,"day_low":281.99,"execution_condition_ko":"280.51~281.00달러 정규장 재시험, 거래량이 뒷받침하는 281.00달러 초과 정규장 종가, 다음 실제 정규장 지지 확인 / 286.91달러 전일 고가와 290.38~293.14달러 저항 반응은 관찰하되 추격 매수 신호로 쓰지 않는다.","risk_condition_ko":"280.51 이하 하락, 종가 확인 후 (거래량 조건 없음.) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":175.795,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":176.2426600254477,"relative_volume":0.25807483562729533,"spread_bps":1.1377211445480533,"day_high":177.265,"day_low":175.41,"execution_condition_ko":"정규장에서 $174.34–$175.13을 시험한 뒤 $175.13 초과로 마감하고 다음 거래일 재시험을 견디면 소액 진입을 검토한다. 재시험 뒤에도 신선한 정규장 가격은 $175.13을 엄격히 초과해야 한다. / $178.24 초과 일봉 마감 후 지지 전환과 같은 시간대 대비 정규장 거래 참여 개선을 관찰한다. $178.24 돌파와 지연 장전 고가 $178.90은 별도 매수 신호가 아니다.","risk_condition_ko":"174.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":346.36,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":349.5659732296861,"relative_volume":0.21525608188282833,"spread_bps":4.622540663911483,"day_high":351.91,"day_low":345.75,"execution_condition_ko":"HD 345.72~348.63달러 지지 구간을 관찰하고, 거래량이 개선된 352.20달러 초과 정규장 종가와 다음 실제 정규장 재시험을 확인한다. / 360.00~363.36달러로 바로 상승하면 추격하지 않는다. 363.36달러 돌파 후 지지 전환은 별도 재평가 사항이며 이번 계획의 대체 매수 신호가 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1081.1,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":1080.7463739931816,"relative_volume":0.2870625910045854,"spread_bps":3.3299109248818337,"day_high":1086.59,"day_low":1075.365,"execution_condition_ko":"위험 대응 조건: 1,082 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,082 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":288.605,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":289.00075598103444,"relative_volume":0.22457429052700498,"spread_bps":7.969093775445427,"day_high":291.6,"day_low":287.27,"execution_condition_ko":"위험 대응 조건: 287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":95.58,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":95.92411983594916,"relative_volume":0.2789983697827973,"spread_bps":2.0927069163959424,"day_high":97.185,"day_low":95.3,"execution_condition_ko":"위험 대응 조건: 93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":675.5,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":678.3365232937217,"relative_volume":0.2857917603568152,"spread_bps":3.9967138130884305,"day_high":681.49,"day_low":672.955,"execution_condition_ko":"위험 대응 조건: 665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"JNJ","display_name":"JNJ","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":264.26,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":264.6471094730503,"relative_volume":0.32671289652263036,"spread_bps":3.7834361166820303,"day_high":268.1,"day_low":263.12,"execution_condition_ko":"위험 대응 조건: 262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":124.73,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":125.1282069616515,"relative_volume":0.2485161587612156,"spread_bps":0.8018281682239599,"day_high":126.31,"day_low":124.27,"execution_condition_ko":"위험 대응 조건: 124.87 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"124.87 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":569.25,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":573.0460881770689,"relative_volume":0.2416025098907271,"spread_bps":2.63534703128117,"day_high":577.92,"day_low":568.2,"execution_condition_ko":"위험 대응 조건: 565.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"565.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"META","display_name":"Meta Platforms","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":643.955,"market_data_asof":"2026-12-09T19:27:21+00:00","market_data_clock_status":null,"session_vwap":661.4621616625564,"relative_volume":0.4084923637280786,"spread_bps":7.300347154804848,"day_high":662.64,"day_low":639.7514,"execution_condition_ko":"위험 대응 조건: 650.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"650.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:27:21+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:29:21+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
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
