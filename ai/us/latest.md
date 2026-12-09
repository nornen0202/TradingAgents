# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-09T10:58:36.525163+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261209T055919_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-09T06:00:10.893426+09:00",
  "analysis_run_id": "20261208T195843_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-08T20:12:12.916350+09:00",
  "analysis_trade_date_oldest": "2026-12-07",
  "analysis_trade_date_latest": "2026-12-07",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-08T15:59:00-05:00",
  "market_data_latest_at": "2026-12-08T15:59:00-05:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-09T06:00:00.714728+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-09T06:00:00.714728+09:00",
    "run_started_at": "2026-12-09T05:59:19.314452+09:00",
    "run_finished_at": "2026-12-09T06:00:10.893426+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23208836,
    "total_market_value_krw": 20257361,
    "total_unrealized_pnl_krw": -2951475,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 118486,
    "total_equity_krw": 21395117
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 536167,
      "current_price_krw": 444406,
      "market_value_krw": 5332872,
      "unrealized_pnl_krw": -1101139
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 287378,
      "current_price_krw": 286476,
      "market_value_krw": 3151245,
      "unrealized_pnl_krw": -9915
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 416824,
      "current_price_krw": 373871,
      "market_value_krw": 2243231,
      "unrealized_pnl_krw": -257717
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1847514,
      "current_price_krw": 1709865,
      "market_value_krw": 1709865,
      "unrealized_pnl_krw": -137649
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 546330,
      "current_price_krw": 432260,
      "market_value_krw": 1296780,
      "unrealized_pnl_krw": -342212
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132192,
      "current_price_krw": 132157,
      "market_value_krw": 1189420,
      "unrealized_pnl_krw": -314
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 262627,
      "current_price_krw": 170726,
      "market_value_krw": 1024356,
      "unrealized_pnl_krw": -551410
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1447430,
      "current_price_krw": 971262,
      "market_value_krw": 971262,
      "unrealized_pnl_krw": -476168
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 358278,
      "current_price_krw": 465383,
      "market_value_krw": 930767,
      "unrealized_pnl_krw": 214211
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1395441,
      "current_price_krw": 1870937,
      "market_value_krw": 815850,
      "unrealized_pnl_krw": 207347
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 651293,
      "current_price_krw": 449522,
      "market_value_krw": 449522,
      "unrealized_pnl_krw": -201771
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 559781,
      "current_price_krw": 409816,
      "market_value_krw": 409816,
      "unrealized_pnl_krw": -149965
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 133858,
      "current_price_krw": 97850,
      "market_value_krw": 391403,
      "unrealized_pnl_krw": -144032
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 341741,
      "current_price_krw": 340972,
      "market_value_krw": 340972,
      "unrealized_pnl_krw": -769
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":337.91,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":340.6871973083157,"relative_volume":0.3549347688923422,"spread_bps":4.443457009552759,"day_high":347.65,"day_low":337.64,"execution_condition_ko":"위험 대응 조건: 337.67 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"337.67 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":341.8,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":340.4211770889648,"relative_volume":0.3205509005184614,"spread_bps":6.725441174321043,"day_high":345.26,"day_low":331.1201,"execution_condition_ko":"위험 대응 조건: 318.88 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"318.88 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":328.87,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":324.696381147948,"relative_volume":0.43596477541655465,"spread_bps":8.819280772447971,"day_high":329.94,"day_low":320.1,"execution_condition_ko":"위험 대응 조건: 326.02 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"326.02 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":311.68,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":309.3932456249309,"relative_volume":0.32665810733279455,"spread_bps":2.5670645616732157,"day_high":315.09,"day_low":305.55,"execution_condition_ko":"위험 대응 조건: 297.8 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"297.8 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.485,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":100.48548287598636,"relative_volume":0.5732912439793294,"spread_bps":0.9951734089656072,"day_high":100.49,"day_low":100.48,"execution_condition_ko":"$100.40~$100.42 재시험 시 공식 분배금·분배락일·순자산가치를 대조한다. $100.38은 하방 재평가 기준이지 자동 매수선이나 완화된 손절선이 아니다. / 실제 거래 일정과 거래 가능 상태, 최신 정규장 호가, 공식 수익률·보수·분배 일정, 1·3개월 국채 금리와 실효 연방기금금리, 실제 이용 가능한 대안의 순수익을 확인한다. 산식과 기준일이 불명확한 야후 파이낸스 표시값 3.62는 제외한다.","risk_condition_ko":"100.4 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1422.09,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":1433.6303412024727,"relative_volume":0.37636979449401264,"spread_bps":4.287576921589355,"day_high":1451.2599,"day_low":1421.77,"execution_condition_ko":"12월 7일 저가 $1,408.27을 내주면 $1,390–$1,397 눌림과 거래량을 동반한 회복을 관찰한다. 전일 저가 이탈 자체는 매수 신호가 아니다. / $1,444 초과 정규장 종가와 다음 거래일 지지가 확인되면 $1,458.98 및 $1,475.25까지의 보상 여유를 별도 재검토한다. 이번 계획은 돌파 매수를 승인하지 않는다.","risk_condition_ko":"1,372 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":353.89,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":352.22829707848985,"relative_volume":0.3908513651990453,"spread_bps":0.28269749954035944,"day_high":354.7,"day_low":348.16,"execution_condition_ko":"343.65~344.69달러 지지대 시험 후 완료 일봉 종가가 344.69달러를 엄격히 상회하고, 직후 첫 실제 정규장에서 344.69달러 초과·346.89달러 미만의 재지지가 이어지는지 확인한다. / 353.38달러 상회 마감에 거래량 증가와 다음 세션 지지가 동반되는지 관찰한다. 후속 저항은 354.40~356.75달러와 359.32~360.83달러다. 돌파는 이번 계획의 별도 진입 경로가 아니다.","risk_condition_ko":"343.65 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":259.285,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":259.07706604588645,"relative_volume":0.362135355231149,"spread_bps":0.7714858818076612,"day_high":261.56,"day_low":255.66,"execution_condition_ko":"$252.33~$254.15 지지 시험, 거래량을 동반한 $256.16 초과 종가, 바로 다음 정규장 재시험을 순서대로 확인한다. $259.21은 비중 확대 검토 기준이지 첫 진입의 대체 신호가 아니다. / $262.96~$267.00 저항대는 별도로 관찰한다. 거래량을 동반한 $267.00 돌파와 재시험 지지 이후에만 $273.47을 다음 저항 후보로 본다. 이번 매수 조건에는 포함하지 않는다.","risk_condition_ko":"252.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":217.785,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":217.59722724015722,"relative_volume":0.3192755133021274,"spread_bps":0.4591684459439771,"day_high":218.225,"day_low":216.78,"execution_condition_ko":"217.48~217.78달러 시험, 반등 거래량 개선, 217.78달러 초과 종가, 다음 실제 정규장 재시험 후 신선한 217.78달러 초과 시세를 순서대로 확인한다. 실제 거래 상태·세션·주요 발표 일정은 체결 전에 재확인한다. / 221.56달러 돌파는 증액 관찰 신호이지 스타터의 대안이 아니다. 첫 저항 222.93달러까지 1.37달러로, 12월 7일 평균 실제 변동폭 3.03달러보다 짧아 추격하지 않는다.","risk_condition_ko":"215.57 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":738.69,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":726.5708268397203,"relative_volume":0.428761582377564,"spread_bps":9.064772535093155,"day_high":741.21,"day_low":716.38,"execution_condition_ko":"758.70달러 위 종가와 다음 실제 정규장 재시험 지지는 단기 반등 재검토 신호일 뿐이다. 772.74~785.17달러 저항까지의 비용 차감 후 손익비가 개선되지 않으면 매수하지 않는다. / 860.97~869.93달러 구간 상단을 종가로 넘고 다음 실제 정규장에서 지지하면 중기 추세와 신규 배분을 재심사한다.","risk_condition_ko":"719.62 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":129.78,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":130.69990533676054,"relative_volume":0.3977321314559513,"spread_bps":1.540476007086978,"day_high":132.93,"day_low":128.75,"execution_condition_ko":"정규장에서 134.58달러를 엄격히 상회한 뒤 132.46~134.58달러가 지지로 전환되는지 관찰한다. 돌파 구간 거래량 증가와 첫 저항 141.18달러에서의 흐름은 관찰 항목이지 매수 조건이 아니다. / 147.33~148.87달러 저항대 상단을 넘는 정규장 종가와 다음 실제 거래 세션의 지지가 확인되면 가격 판단을 다시 한다. 비중 확대는 후속 분기보고서 원문에서 제한적인 재무 영향과 시정 계획을 확인하고, 실제 출하와 현금 전환 개선을 확인한 뒤에만 재심사한다.","risk_condition_ko":"124.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1299.94,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":1307.186410553193,"relative_volume":0.2394287671133153,"spread_bps":9.846608304998481,"day_high":1335.955,"day_low":1290.0001,"execution_condition_ko":"완료된 정규장 종가가 1,341.98달러를 엄격히 상회하고 그날 최종 정규장 거래량이 직전 20거래일 평균을 초과하는지 확인한다. 다음 정규장에서 1,335.52~1,341.98달러를 실제로 재시험해 하단을 지킨 뒤 상단을 엄격히 재회복하면 위험 대비 보상을 다시 평가한다. / 돌파가 유지되면 1,386.51달러와 1,438.03~1,464.00달러에서 후속 상승 여력을 점검한다. 핵심 지지 이탈 후 1,194.02~1,196.20달러와 1,153.87~1,174.00달러는 관찰 구간이며 손절 확대 근거가 아니다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":284.24,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":286.5347038663939,"relative_volume":0.41079901320819934,"spread_bps":0.7034327518282854,"day_high":290.39,"day_low":283.87,"execution_condition_ko":"291.76달러 회복 후 일봉 종가가 294.19달러를 엄격히 상회하고 다음 거래일에도 그 수준이 지지되는지 확인한다. 거래량 개선은 보강 근거다. 299.75~301.45달러까지 비용 차감 후 손익비를 다시 평가하기 전에는 매수하지 않는다. / 286.74달러 하회 시 283.06~283.12달러 지지를 재점검한다. 종가로 이탈하면 278.00~280.00달러, 이후 262.53~264.02달러를 관찰하되 자동 매수 구간으로 사용하지 않는다.","risk_condition_ko":"283.06 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.4,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":74.59951951774131,"relative_volume":0.3294932812633915,"spread_bps":1.3441763559385864,"day_high":75.15,"day_low":74.335,"execution_condition_ko":"74.93달러 초과 종가는 관찰 신호다. 다음 거래일에 지지 여부를 확인한다. 73.40~74.12달러 눌림 뒤 74.12달러 초과 종가도 안정화 신호일 뿐 매수 신호는 아니다. / 73.40달러 이탈 후에는 72.31달러, 71.12달러, 67.78달러를 차례로 관찰하되 기존 손절 기준을 낮추지 않는다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1085.44,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":1086.86329261653,"relative_volume":0.30398826836730125,"spread_bps":5.711285315549602,"day_high":1094.58,"day_low":1082.82,"execution_condition_ko":"COST가 정규장에서 1,083.42~1,087.90달러를 시험하고 1,087.90달러를 초과해 마감한 뒤, 다음 확인된 거래일 정규장에서 상단을 재시험하고 다시 1,087.90달러를 웃도는지 본다. / 1,118.00~1,118.45달러는 별도 저항 관찰 구간이다. 1,118.45달러 초과 종가, 평소보다 강한 거래량, 이후 지지 전환이 확인되면 별도로 재평가한다. 이 계획은 돌파 매수를 허용하지 않는다.","risk_condition_ko":"1,083.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":677.02,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":675.5056683615164,"relative_volume":0.2594705594922831,"spread_bps":3.6914262932912014,"day_high":678.89,"day_low":672.0,"execution_condition_ko":"돌파는 682.16달러 초과 종가, 직전 5거래일 평균 초과 거래량, 바로 다음 정규장에서 682.16달러 위 지지 또는 재돌파를 모두 확인한다. / 657.16~663.13달러 눌림을 시험한 뒤 663.13달러 초과 종가와 다음 정규장 지지가 나오면 별도로 재평가한다. 이번 조건부 매수의 대체 신호는 아니다.","risk_condition_ko":"657.16 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANET","display_name":"Arista Networks","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":193.48,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":193.9904251198523,"relative_volume":0.384995796473498,"spread_bps":10.33591731266091,"day_high":198.6,"day_low":190.21,"execution_condition_ko":"186.32~188.96달러 지지 시험, 반등 거래량 개선, 188.96달러 초과 종가, 다음 실제 정규장 재시험을 순서대로 확인한다. / 204.66달러 초과 종가와 거래량 증가, 이후 재시험 방어는 추세 재평가 신호다. 207.17~212.15달러 저항까지 2.51~7.49달러로 12.21달러 평균진폭보다 짧아 별도 진입을 승인하지 않는다.","risk_condition_ko":"184.29 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":334.51,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":330.5247732607808,"relative_volume":0.33940652651087666,"spread_bps":7.174244462378629,"day_high":334.92,"day_low":324.41,"execution_condition_ko":"GE 정규장에서 328.58달러를 시험한 뒤 상회 마감하는지, 직후 정규장에서 지지가 유지되고 신선한 매수 가능 호가가 진입 범위에 들어오는지 순서대로 확인한다. / 341.35~341.97달러 저항과 343.59달러 돌파는 관찰만 한다. 돌파선에서 347.00달러까지 남은 3.41달러는 2026-12-07 기준 평균진폭 9.32달러보다 짧아 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"323.97 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":437.18,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":435.70658818165,"relative_volume":0.28004427013986083,"spread_bps":2.058625067191963,"day_high":437.55,"day_low":432.25,"execution_condition_ko":"423.37~426.64달러 눌림, 같은 정규장의 426.64달러 초과 종가, 직후 정규장 재지지를 순서대로 확인 / 436.38~438.12달러 저항과 438.12달러 초과 종가의 거래 참여를 관찰한다. 다음 저항 441.41달러까지 3.29달러에 불과해 돌파는 진입 대안이 아니다.","risk_condition_ko":"423.37 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":290.79,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":290.0604809147714,"relative_volume":0.3504467758567285,"spread_bps":8.255933952528693,"day_high":291.59,"day_low":287.12,"execution_condition_ko":"눌림목: 정규장에서 281.92~283.82달러를 시험하고 같은 날 종가가 283.82달러를 엄격히 웃돌아야 한다. 바로 다음 확인된 정규장에서 이 가격대의 지지가 유지되는 흐름을 확인하고, 체결 가능한 최신 호가도 283.82달러보다 높아야 한다. / 돌파는 별도 관찰: 291.96달러는 2026-12-07 고가일 뿐이다. 299.74~302.98달러 저항 구간을 지나 종가가 302.98달러를 엄격히 웃돌고, 거래 참여가 개선되며 재시험에 성공하면 별도로 검토한다. 이 계획의 매수 조건은 아니다.","risk_condition_ko":"281.92 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":517.32,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":518.039389358161,"relative_volume":0.30949175783643557,"spread_bps":1.7397187454700977,"day_high":522.92,"day_low":514.82,"execution_condition_ko":"검증된 정규장에서 저가가 517.00~518.67달러에 들고 같은 날 종가가 518.67달러를 엄격히 넘어야 한다. 바로 다음 실제 정규장의 재시험에서 지지 유지와 체결 여건을 확인한다. / 532.90달러 돌파 후 유지와 평소 같은 시간대 대비 거래량 증가를 관찰한다. 535.05달러 초과 종가는 돌파 근거를 강화하며 다음 저항은 543.76~544.73달러다. 어느 쪽도 대체 매수 신호나 자동 익절 기준은 아니다.","risk_condition_ko":"517 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":577.02,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":576.2171619262477,"relative_volume":0.24508912242147043,"spread_bps":3.2928086791514013,"day_high":578.5,"day_low":573.8001,"execution_condition_ko":"573.72~575.10달러 눌림 이후 576.39달러 초과 종가와 다음 실제 정규장 재시험을 확인한다. / 587.87달러 돌파는 관찰만 한다. 593.90~596.92달러 저항대 전체를 거래량 증가와 함께 넘고 재시험에서 지지하면 별도로 재평가한다.","risk_condition_ko":"565.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":254.44,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":254.22099694599157,"relative_volume":0.27871634203819107,"spread_bps":6.28980265744149,"day_high":255.22,"day_low":252.89,"execution_condition_ko":"250.74~251.26달러 구간을 시험한 뒤 정규장 종가가 251.26달러를 회복하면 재검토만 한다. 이 눌림 구간은 별도 매수 조건이 아니다. / 공시 본문에서 재무제표 통화·단위, 보통주 또는 주식예탁증서 기준과 해당 시 환산비율을 확인한 뒤 재무 규모나 주당순이익을 비교한다. 공급업체 자료의 수집 시각에는 시간대가 없어 12월 8일 자료 채택 시한인 미 동부시간 05:41 이전 확보 여부를 확인하지 못했다. 해당 수치와 가치평가 배수는 판단에서 제외했다.","risk_condition_ko":"250.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":97.03,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":96.60495703054214,"relative_volume":0.34065691405259935,"spread_bps":2.0612181799454015,"day_high":97.17,"day_low":95.67,"execution_condition_ko":"12월 8일 또는 그 이후의 실제 정규장 종가가 97.00달러를 초과하고 일봉 거래량이 직전 20거래일 평균을 넘는지 확인한다. / 다음 정규장에서 97.00달러 재시험 지지가 확인되고 신선한 호가가 97.00달러 초과·97.76달러 미만이며 비용과 불리한 체결을 반영한 손익비가 1.5배 이상인지 확인한다.","risk_condition_ko":"96.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":203.59,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":203.10742189594313,"relative_volume":0.2474949158256939,"spread_bps":2.4563385817106616,"day_high":204.2099,"day_low":201.3402,"execution_condition_ko":"완료된 정규장 일봉의 저가가 200.79~202.03달러이고 같은 날 종가가 202.03달러를 엄격히 초과하는지 확인 / 신호 다음 실제 정규 세션의 지지 재시험·반등과 정상 거래 상태, 신선한 실행 호가 확인","risk_condition_ko":"197.95 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANT","display_name":"ANT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":116.7613,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":115.28943848960384,"relative_volume":0.22465031398341564,"spread_bps":2.569923330620734,"day_high":120.24,"day_low":110.48,"execution_condition_ko":"120.15달러를 엄격히 웃도는 정규장 종가와 직전 완료 세션 대비 일간 거래량 증가를 관찰한다. 다음 실제 거래일의 지지 전환과 원공시·보상 대비 위험 개선이 함께 확인돼야 매수를 다시 심사한다. 지연 장전 고가 117.611달러 회복만으로는 부족하다. / 123.20·126.00·128.27달러에서 매도 압력을, 113.73달러와 111.52~111.96달러에서 지지 여부를 점검한다.","risk_condition_ko":"113.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":["feed_limited:execution_strength","feed_limited:orderbook"],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":177.085,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":176.9469380829491,"relative_volume":0.3035072811140458,"spread_bps":1.6942930562223555,"day_high":177.5263,"day_low":175.13,"execution_condition_ko":"위험 대응 조건: 172.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"172.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":126.28,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":126.12100514476828,"relative_volume":0.281620091938617,"spread_bps":0.7920478396899224,"day_high":126.75,"day_low":124.87,"execution_condition_ko":"위험 대응 조건: 125.05 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"125.05 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NEE","display_name":"NEE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":85.39,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":85.88943586999812,"relative_volume":0.34178922662437916,"spread_bps":1.1710287487563809,"day_high":87.135,"day_low":85.33,"execution_condition_ko":"위험 대응 조건: 85.69 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"85.69 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":348.51,"market_data_asof":"2026-12-08T15:59:00-05:00","market_data_clock_status":null,"session_vwap":349.7370523033552,"relative_volume":0.2982130330821277,"spread_bps":1.7220595832616463,"day_high":352.0,"day_low":347.82,"execution_condition_ko":"위험 대응 조건: 345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-09T03:34:44.576973+09:00",
  "as_of": "2026-12-08T13:09:00-05:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
