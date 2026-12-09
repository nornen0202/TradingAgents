# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-09T19:24:18.362088+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261210T040940_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-10T04:10:57.048926+09:00",
  "analysis_run_id": "20261209T180043_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-09T19:56:56.048160+09:00",
  "analysis_trade_date_oldest": "2026-12-08",
  "analysis_trade_date_latest": "2026-12-08",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-09T19:09:25+00:00",
  "market_data_latest_at": "2026-12-09T19:09:25+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-10T02:44:15.701266+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-10T02:44:15.701266+09:00",
    "run_started_at": "2026-12-10T02:41:44.743210+09:00",
    "run_finished_at": "2026-12-10T02:44:28.710514+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23237066,
    "total_market_value_krw": 20358817,
    "total_unrealized_pnl_krw": -2878249,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 118630,
    "total_equity_krw": 21496639
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 536819,
      "current_price_krw": 446342,
      "market_value_krw": 5356110,
      "unrealized_pnl_krw": -1085728
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 287727,
      "current_price_krw": 286950,
      "market_value_krw": 3156455,
      "unrealized_pnl_krw": -8551
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 417331,
      "current_price_krw": 369783,
      "market_value_krw": 2218702,
      "unrealized_pnl_krw": -285289
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1849761,
      "current_price_krw": 1750652,
      "market_value_krw": 1750652,
      "unrealized_pnl_krw": -99109
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 546995,
      "current_price_krw": 437875,
      "market_value_krw": 1313626,
      "unrealized_pnl_krw": -327360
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
      "current_price_krw": 174686,
      "market_value_krw": 1048120,
      "unrealized_pnl_krw": -529563
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1449191,
      "current_price_krw": 976881,
      "market_value_krw": 976881,
      "unrealized_pnl_krw": -472310
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 358714,
      "current_price_krw": 463000,
      "market_value_krw": 926000,
      "unrealized_pnl_krw": 208572
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1397138,
      "current_price_krw": 1863772,
      "market_value_krw": 812725,
      "unrealized_pnl_krw": 203482
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 652085,
      "current_price_krw": 462038,
      "market_value_krw": 462038,
      "unrealized_pnl_krw": -190047
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 560462,
      "current_price_krw": 411644,
      "market_value_krw": 411644,
      "unrealized_pnl_krw": -148818
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134021,
      "current_price_krw": 98562,
      "market_value_krw": 394249,
      "unrealized_pnl_krw": -141837
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342157,
      "current_price_krw": 340629,
      "market_value_krw": 340629,
      "unrealized_pnl_krw": -1528
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":335.335,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":339.28698053866475,"relative_volume":0.37683636454284464,"spread_bps":6.858608298914888,"day_high":342.295,"day_low":334.4,"execution_condition_ko":"위험 대응 조건: 336.34 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"336.34 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":739.57,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":741.8572358012888,"relative_volume":0.3391263929826483,"spread_bps":38.174655818928265,"day_high":747.78,"day_low":728.0,"execution_condition_ko":"위험 대응 조건: 716.38 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":216.665,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":218.10112886239926,"relative_volume":0.32735409563453516,"spread_bps":0.9231053263168932,"day_high":219.435,"day_low":216.48,"execution_condition_ko":"위험 대응 조건: 215.58 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"215.58 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":351.32,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":349.95820820658855,"relative_volume":0.24880577140653098,"spread_bps":23.37380993101856,"day_high":354.1593,"day_low":338.06,"execution_condition_ko":"위험 대응 조건: 318.88 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"318.88 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":280.505,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":283.0647969098074,"relative_volume":0.507419261404579,"spread_bps":4.278227387785822,"day_high":285.12,"day_low":279.9,"execution_condition_ko":"위험 대응 조건: 281.5 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"281.5 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1327.31,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":1329.9939795347236,"relative_volume":0.2140627168622795,"spread_bps":38.60698763898991,"day_high":1344.9999,"day_low":1287.61,"execution_condition_ko":"1283.30~1290.00달러 회복은 지지 관찰 신호일 뿐 매수 조건이 아니다. 하단 이탈 후 1174.00~1196.20달러는 하방 관찰 구간이지 감축을 미룰 근거가 아니다. / 1337.80달러 초과 종가와 직전 완료 거래일 대비 정규장 거래량 증가를 확인한 뒤, 바로 다음 거래일에만 1335.96~1337.80달러 재시험을 평가한다. 비교 기준일 거래량이 낮았다면 소폭 증가를 강한 매수 참여로 해석하지 않는다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.4962,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":100.4954270156271,"relative_volume":0.5029654517623733,"spread_bps":0.9950743818105494,"day_high":100.5,"day_low":100.49,"execution_condition_ko":"12월 9일 이후 적격 정규장 종가와 바로 다음 실제 정규장의 최신 매도호가 및 매수 지정가가 모두 $100.47 초과~$100.49 이하인지 확인한다. / $100.51~$100.52 회복, 거래 참여 개선, 이후 $100.57 접근은 추세 관찰용이며 별도 매수·익절 신호가 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1409.696,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":1415.9812227187815,"relative_volume":0.3075838601779519,"spread_bps":5.248301394346084,"day_high":1429.0,"day_low":1406.79,"execution_condition_ko":"$1,408–1,410 회복은 관찰만 한다. $1,390–1,397 시험과 당일 $1,397 초과 정규장 마감, 다음 실제 정규장 재시험 지지가 모두 충족돼야 스타터를 검토한다. / $1,436.99–1,451.26 저항 소화, $1,460.40 상회 후 지지, $1,475.25 전고점 반응을 관찰한다. $1,460.40에서 전고점까지 $14.85는 일봉 평균진폭 $40.24보다 짧아 돌파를 추격하지 않는다.","risk_condition_ko":"1,372.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":131.355,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":133.28802926791403,"relative_volume":0.39000484259441753,"spread_bps":1.5227653418594342,"day_high":134.39,"day_low":129.71,"execution_condition_ko":"판단 기준은 2026-12-09 미국 동부시간 04:41:23이다. 제공된 마지막 완료 일봉은 12월 8일 종가 $129.86이다. 12월 9일 04:30에 보고된 $128.85는 127초 지연된 장전 가격으로, 거래일 일정·정규장 상태·거래 정지 여부·체결 가능 호가 또는 가격 조건 충족을 확인해 주지 않는다. / $132.46–$132.93 구간을 관찰한다. 완료된 정규장 종가가 $132.93을 엄격히 웃돌고 다음으로 확인된 정규장에서 그 위를 지키거나 다시 웃돌면, 1차 공시에서 중대한 회계 불확실성이 해소된 경우에만 첫 매수를 재심사한다. 가격 회복만으로는 매수하지 않는다.","risk_condition_ko":"126.54 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":331.78,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":331.08863587858974,"relative_volume":0.3771907164627226,"spread_bps":16.28418925846689,"day_high":334.06,"day_low":324.25,"execution_condition_ko":"320.09달러 종가 지지 유지, 331.96달러 회복, 직전 20개 완료 세션 평균을 넘는 정규장 거래량을 동반한 337.22달러 초과 종가, 바로 다음 정규장의 재시험 방어를 순서대로 관찰한다. / 349.96달러 첫 저항을 소화한 뒤 새 지지가 형성되거나, 더 유리한 가격과 근거 있는 무효화선이 생기면 별도 진입 구도로 재검토한다. 356.00~362.95달러는 후속 저항이며, 372.90달러와 392.62달러는 중장기 추세 참고선이다.","risk_condition_ko":"320.09 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":73.67,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":74.72871174370266,"relative_volume":0.39757867429526367,"spread_bps":2.7173913043472857,"day_high":75.4746,"day_low":73.47,"execution_condition_ko":"완료된 정규장 종가가 74.93~75.15달러 저항대 상단을 엄격히 넘으면 다음 확인된 거래일에 75.15달러가 지지되는지 또는 재돌파되는지 본다. 거래 참여 개선은 참고 신호이며 매수 승인이 아니다. / 76.89~77.21달러 저항대를 통과하고 갱신된 50일선 위 정규장 종가와 다음 거래일 지지가 확인되면 재평가한다. 78.18달러는 2026-12-08 기준 50일선이며, 86.02달러는 200일선 참고값이지 목표가가 아니다. 새 상단 목표와 무효화선으로 비용 반영 손익비가 2대 1 이상인지 확인한다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":311.7893,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.39616196069328874,"spread_bps":6.417867342683486,"day_high":318.045,"day_low":310.63,"execution_condition_ko":"315.10달러와 317.18달러 회복은 초기 반등 관찰 신호일 뿐 매수 조건은 아니다. 회사 전망이 확인된 뒤 321.12달러 초과 종가와 다음 정규장 재시험을 확인한다. / 328.92~329.82달러는 첫 저항대이며 자동 익절 구간은 아니다. 335.80달러와 366.21달러는 각각 중기와 장기 추세 회복 기준이다.","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":349.78,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.2764460542246487,"spread_bps":2.001515433113448,"day_high":353.8446,"day_low":349.65,"execution_condition_ko":"354.70달러 회복은 12월 8일 고점 회복일 뿐이다. 거래량을 동반한 360.83달러 초과 종가와 다음 정규장 재시험·재돌파를 구분해 추적한다. / 348.16–350.54달러에서 하락이 멈추고 350.54달러를 회복하는지 관찰한다. 별도 매수 신호는 아니며 348.16달러 이탈 시 343.72–345.01달러 지지 구간을 먼저 본다.","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":256.1,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.30515565091779817,"spread_bps":1.9520955745997763,"day_high":260.8,"day_low":255.7756,"execution_condition_ko":"정규장 저가가 255.66~256.23달러이고 같은 날 종가가 256.23달러를 엄격히 웃돈 뒤, 다음 실제 거래일에 256.23달러 초과 256.90달러 이하에서 지지가 유지되는지 확인한다. / 267.00달러를 엄격히 웃도는 종가에 거래 참여 확대와 다음 거래일 지지가 동반되면 272.63~275.34달러까지의 여유를 검토한다. 별도 돌파 검토일 뿐 이 계획의 매수 신호는 아니다.","risk_condition_ko":"252.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":438.38,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":439.4758330260033,"relative_volume":0.38266418059192786,"spread_bps":4.563917666925029,"day_high":441.49,"day_low":434.78,"execution_condition_ko":"실제 거래 일정과 V의 거래 가능 상태를 확인한다. 거래량을 동반한 441.41달러 초과 종가 또는 눌림 구간 시험 후 432.24달러 초과 종가가 나오면 직후 거래일 지지와 비용 차감 후 손익비를 재심사한다. / 영국 조사 원문과 조치 범위, V의 실적·전망 원문, 국경 간 결제량, 인센티브 차감 후 순매출과 시장 추정치 변화를 확인한다. 연준 결정과 소비·금리·달러 방향은 미확인이다.","risk_condition_ko":"429.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":204.71,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":204.86022216095986,"relative_volume":0.3080049599280781,"spread_bps":11.719322232531331,"day_high":206.24,"day_low":202.65,"execution_condition_ko":"$201.34~$202.03 눌림을 시험한 일봉이 $202.03 초과로 마감한 뒤, 바로 다음 확인 거래일의 재시험과 지지 유지 여부를 본다. / $207.21~$209.77 저항대에서 $209.77 초과 마감에 거래량 증가와 후속 지지가 동반되는지 본다. 이 돌파는 이번 조건부 스타터의 대체 경로가 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANET","display_name":"Arista Networks","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":193.87,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":194.79478058151557,"relative_volume":0.2619023883987202,"spread_bps":21.13565481867137,"day_high":196.41,"day_low":191.0,"execution_condition_ko":"188.73~190.20달러 눌림 시험, 190.20달러 초과 종가, 다음 거래 세션의 재시험과 거래량을 동반한 회복을 순서대로 확인한다. 12월 8일 거래량은 전일보다 약 42% 늘었지만 12월 3일 반등 때보다 적어 추세 전환 근거로는 부족하다. / 198.62~201.15달러 저항 통과와 204.66달러 돌파 후 지지 전환을 관찰한다. 207.17달러까지 2.51달러에 불과하므로 이번 계획에서는 돌파 매수를 승인하지 않는다.","risk_condition_ko":"188.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":341.41,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":344.03054621733276,"relative_volume":0.39374035533038315,"spread_bps":7.90872742717327,"day_high":346.79,"day_low":335.42,"execution_condition_ko":"매수 후보: 실제 정규장 저가가 323.95~326.47달러에 들어오고 같은 날 종가가 326.47달러를 엄격히 넘어야 한다. 바로 다음 실제 거래일 정규장에서 326.47달러를 재시험한 뒤 최신 가격이 다시 그 위에 있어야 하며, 그날 확인하지 못하면 해당 신호는 폐기한다. / 돌파 관찰: 341.35~343.59달러 저항대에서 343.59달러 초과 종가, 비교 가능한 정규장 거래량 개선, 후속 재시험 지지를 확인한다. 이는 눌림목 진입의 대체 신호가 아니며 346.90달러는 다음 저항 참고선이다.","risk_condition_ko":"323.95 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":516.79,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":519.1958829296335,"relative_volume":0.257174778438393,"spread_bps":9.480782067778092,"day_high":522.285,"day_low":516.1601,"execution_condition_ko":"판단 시각은 2026년 12월 9일 05:29:49 미국 동부시간이며 조건부 계획은 만료되지 않았다. 확보된 장중 봉은 12월 8일 05:05 개장 전 자료로, 12월 9일 정규장 상태나 조건 충족을 보여주지 않는다. 주문 전 실제 정규장 여부, 거래정지, 최신 체결 가능 호가와 스프레드, 임박한 실적·공시 일정을 확인한다. / 532.31~532.90달러는 저항 관찰 구간이다. 532.90달러 돌파는 별도 재평가 신호일 뿐 추격 매수를 허용하지 않는다. 조건 미충족 시 신규 자금은 현금으로 두고, 시장 노출이 목적이라면 비용과 시장 하락 위험을 감안해 미국 광역 분산 상장지수펀드와 비교한다.","risk_condition_ko":"506.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"IBM","display_name":"IBM","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":283.4,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":286.68395251790906,"relative_volume":0.5732359505249366,"spread_bps":15.181203551695768,"day_high":290.34,"day_low":282.94,"execution_condition_ko":"280.51~281.00달러 정규장 재시험, 거래량이 뒷받침하는 281.00달러 초과 정규장 종가, 다음 실제 정규장 지지 확인 / 286.91달러 전일 고가와 290.38~293.14달러 저항 반응은 관찰하되 추격 매수 신호로 쓰지 않는다.","risk_condition_ko":"280.51 이하 하락, 종가 확인 후 (거래량 조건 없음.) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":175.58,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":176.28123757796575,"relative_volume":0.2565647747860103,"spread_bps":1.7086715079026704,"day_high":177.265,"day_low":175.41,"execution_condition_ko":"정규장에서 $174.34–$175.13을 시험한 뒤 $175.13 초과로 마감하고 다음 거래일 재시험을 견디면 소액 진입을 검토한다. 재시험 뒤에도 신선한 정규장 가격은 $175.13을 엄격히 초과해야 한다. / $178.24 초과 일봉 마감 후 지지 전환과 같은 시간대 대비 정규장 거래 참여 개선을 관찰한다. $178.24 돌파와 지연 장전 고가 $178.90은 별도 매수 신호가 아니다.","risk_condition_ko":"174.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":346.72,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":349.8562430599726,"relative_volume":0.20967001231153568,"spread_bps":6.346458964372435,"day_high":351.91,"day_low":346.4125,"execution_condition_ko":"HD 345.72~348.63달러 지지 구간을 관찰하고, 거래량이 개선된 352.20달러 초과 정규장 종가와 다음 실제 정규장 재시험을 확인한다. / 360.00~363.36달러로 바로 상승하면 추격하지 않는다. 363.36달러 돌파 후 지지 전환은 별도 재평가 사항이며 이번 계획의 대체 매수 신호가 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1079.76,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":1080.7750420598063,"relative_volume":0.2875376417201976,"spread_bps":4.445349978699533,"day_high":1086.59,"day_low":1075.365,"execution_condition_ko":"위험 대응 조건: 1,082 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,082 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":288.75,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":289.03425635268366,"relative_volume":0.22100769880841808,"spread_bps":4.501774738117755,"day_high":291.6,"day_low":287.27,"execution_condition_ko":"위험 대응 조건: 287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":95.465,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":95.95178876335386,"relative_volume":0.2757864329546578,"spread_bps":1.0475043209558599,"day_high":97.185,"day_low":95.3,"execution_condition_ko":"위험 대응 조건: 93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":676.29,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":678.5329515513255,"relative_volume":0.28296820907037656,"spread_bps":6.062532807913352,"day_high":681.49,"day_low":672.955,"execution_condition_ko":"위험 대응 조건: 665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"JNJ","display_name":"JNJ","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":264.26,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":264.6613313625975,"relative_volume":0.3278705785144904,"spread_bps":1.8922550002842684,"day_high":268.1,"day_low":263.12,"execution_condition_ko":"위험 대응 조건: 262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":124.34,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":125.16777366540707,"relative_volume":0.24856090363794048,"spread_bps":2.4126422453658076,"day_high":126.31,"day_low":124.27,"execution_condition_ko":"위험 대응 조건: 124.87 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"124.87 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":569.77,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":573.5256468956857,"relative_volume":0.23081956912094967,"spread_bps":3.5102499297958,"day_high":577.92,"day_low":569.09,"execution_condition_ko":"위험 대응 조건: 565.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"565.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"META","display_name":"Meta Platforms","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":643.6632,"market_data_asof":"2026-12-09T19:09:25+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.3955098813156959,"spread_bps":4.196815083664003,"day_high":662.64,"day_low":643.5,"execution_condition_ko":"확인된 정규장에서 650.60~655.20달러 구간을 방어한 뒤 658.54달러를 웃도는 정규장 종가와 다음 확인된 거래일의 지지를 관찰한다. / 거래량을 동반한 669.30달러 초과 종가와 다음 거래일 지지 전환을 관찰한다. 676.35~681.07달러까지 비용 차감 후 보상 여유가 부족하면 매수하지 않는다.","risk_condition_ko":"650.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T19:09:25+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T19:11:25+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-10T01:27:02.606316+09:00",
  "as_of": "2026-12-09T11:10:00-05:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
