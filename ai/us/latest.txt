# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-09T16:33:20.762384+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261209T235416_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-09T23:55:09.469915+09:00",
  "analysis_run_id": "20261209T180043_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-09T19:56:56.048160+09:00",
  "analysis_trade_date_oldest": "2026-12-08",
  "analysis_trade_date_latest": "2026-12-08",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-09T14:53:00+00:00",
  "market_data_latest_at": "2026-12-09T09:54:00-05:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-09T19:57:32.806341+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-09T19:57:32.806341+09:00",
    "run_started_at": "2026-12-09T18:00:43.958935+09:00",
    "run_finished_at": "2026-12-09T20:16:41.776664+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23237066,
    "total_market_value_krw": 20171545,
    "total_unrealized_pnl_krw": -3065521,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 118630,
    "total_equity_krw": 21309367
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 536819,
      "current_price_krw": 444288,
      "market_value_krw": 5331459,
      "unrealized_pnl_krw": -1110379
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 287727,
      "current_price_krw": 286048,
      "market_value_krw": 3146533,
      "unrealized_pnl_krw": -18473
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 417331,
      "current_price_krw": 372601,
      "market_value_krw": 2235610,
      "unrealized_pnl_krw": -268381
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1849761,
      "current_price_krw": 1692986,
      "market_value_krw": 1692986,
      "unrealized_pnl_krw": -156775
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 546995,
      "current_price_krw": 426537,
      "market_value_krw": 1279613,
      "unrealized_pnl_krw": -361373
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132353,
      "current_price_krw": 132338,
      "market_value_krw": 1191042,
      "unrealized_pnl_krw": -140
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 262947,
      "current_price_krw": 169195,
      "market_value_krw": 1015173,
      "unrealized_pnl_krw": -562510
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1449191,
      "current_price_krw": 952559,
      "market_value_krw": 952559,
      "unrealized_pnl_krw": -496632
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 358714,
      "current_price_krw": 464251,
      "market_value_krw": 928502,
      "unrealized_pnl_krw": 211074
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1397138,
      "current_price_krw": 1885855,
      "market_value_krw": 822355,
      "unrealized_pnl_krw": 213112
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 652085,
      "current_price_krw": 438494,
      "market_value_krw": 438494,
      "unrealized_pnl_krw": -213591
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 560462,
      "current_price_krw": 403625,
      "market_value_krw": 403625,
      "unrealized_pnl_krw": -156837
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134021,
      "current_price_krw": 98483,
      "market_value_krw": 393933,
      "unrealized_pnl_krw": -142153
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342157,
      "current_price_krw": 339661,
      "market_value_krw": 339661,
      "unrealized_pnl_krw": -2496
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":340.17,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":340.00329477715957,"relative_volume":1.2049479243914911,"spread_bps":12.346041917750641,"day_high":342.295,"day_low":337.51,"execution_condition_ko":"위험 대응 조건: 336.34 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"336.34 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":740.225,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":737.8979467717608,"relative_volume":1.0167020092786292,"spread_bps":18.66125760649235,"day_high":746.93,"day_low":728.0,"execution_condition_ko":"위험 대응 조건: 716.38 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":219.18,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":218.5550895623064,"relative_volume":0.49735293753303117,"spread_bps":1.3687068001916707,"day_high":219.435,"day_low":217.47,"execution_condition_ko":"위험 대응 조건: 215.58 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"215.58 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":352.27,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":352.32103959725686,"relative_volume":0.9659323551751486,"spread_bps":1.4194262679012228,"day_high":353.8446,"day_low":351.17,"execution_condition_ko":"위험 대응 조건: 343.72 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":350.0,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":345.5789701718547,"relative_volume":0.7038763961856397,"spread_bps":17.704674605214443,"day_high":352.9,"day_low":338.06,"execution_condition_ko":"위험 대응 조건: 318.88 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"318.88 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":316.45,"market_data_asof":"2026-12-09T14:53:00+00:00","market_data_clock_status":null,"session_vwap":315.2716225362021,"relative_volume":1.3102547455333835,"spread_bps":6.949709375790601,"day_high":318.045,"day_low":311.0,"execution_condition_ko":"위험 대응 조건: 305.55 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T14:53:00+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T14:55:00+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":284.455,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":284.2130822471141,"relative_volume":2.257216807088314,"spread_bps":2.8124450694316776,"day_high":285.12,"day_low":283.5,"execution_condition_ko":"위험 대응 조건: 281.5 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"281.5 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1333.16,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":1318.121071556994,"relative_volume":0.4838432100418279,"spread_bps":39.877888049024605,"day_high":1338.28,"day_low":1287.61,"execution_condition_ko":"1283.30~1290.00달러 회복은 지지 관찰 신호일 뿐 매수 조건이 아니다. 하단 이탈 후 1174.00~1196.20달러는 하방 관찰 구간이지 감축을 미룰 근거가 아니다. / 1337.80달러 초과 종가와 직전 완료 거래일 대비 정규장 거래량 증가를 확인한 뒤, 바로 다음 거래일에만 1335.96~1337.80달러 재시험을 평가한다. 비교 기준일 거래량이 낮았다면 소폭 증가를 강한 매수 참여로 해석하지 않는다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.4977,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":100.49495137396576,"relative_volume":1.2415810862657752,"spread_bps":0.9950743818105494,"day_high":100.5,"day_low":100.49,"execution_condition_ko":"12월 9일 이후 적격 정규장 종가와 바로 다음 실제 정규장의 최신 매도호가 및 매수 지정가가 모두 $100.47 초과~$100.49 이하인지 확인한다. / $100.51~$100.52 회복, 거래 참여 개선, 이후 $100.57 접근은 추세 관찰용이며 별도 매수·익절 신호가 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1416.93,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":1419.7210229921068,"relative_volume":0.6982536290876882,"spread_bps":6.140706887121231,"day_high":1429.0,"day_low":1406.79,"execution_condition_ko":"$1,408–1,410 회복은 관찰만 한다. $1,390–1,397 시험과 당일 $1,397 초과 정규장 마감, 다음 실제 정규장 재시험 지지가 모두 충족돼야 스타터를 검토한다. / $1,436.99–1,451.26 저항 소화, $1,460.40 상회 후 지지, $1,475.25 전고점 반응을 관찰한다. $1,460.40에서 전고점까지 $14.85는 일봉 평균진폭 $40.24보다 짧아 돌파를 추격하지 않는다.","risk_condition_ko":"1,372.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":259.695,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":259.87876550434294,"relative_volume":0.8861736597476262,"spread_bps":3.0807147258179652,"day_high":260.8,"day_low":258.815,"execution_condition_ko":"정규장 저가가 255.66~256.23달러이고 같은 날 종가가 256.23달러를 엄격히 웃돈 뒤, 다음 실제 거래일에 256.23달러 초과 256.90달러 이하에서 지지가 유지되는지 확인한다. / 267.00달러를 엄격히 웃도는 종가에 거래 참여 확대와 다음 거래일 지지가 동반되면 272.63~275.34달러까지의 여유를 검토한다. 별도 돌파 검토일 뿐 이 계획의 매수 신호는 아니다.","risk_condition_ko":"252.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":132.557,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":134.21514101892217,"relative_volume":1.7726591001932352,"spread_bps":1.5088645794047701,"day_high":134.39,"day_low":129.71,"execution_condition_ko":"판단 기준은 2026-12-09 미국 동부시간 04:41:23이다. 제공된 마지막 완료 일봉은 12월 8일 종가 $129.86이다. 12월 9일 04:30에 보고된 $128.85는 127초 지연된 장전 가격으로, 거래일 일정·정규장 상태·거래 정지 여부·체결 가능 호가 또는 가격 조건 충족을 확인해 주지 않는다. / $132.46–$132.93 구간을 관찰한다. 완료된 정규장 종가가 $132.93을 엄격히 웃돌고 다음으로 확인된 정규장에서 그 위를 지키거나 다시 웃돌면, 1차 공시에서 중대한 회계 불확실성이 해소된 경우에만 첫 매수를 재심사한다. 가격 회복만으로는 매수하지 않는다.","risk_condition_ko":"126.54 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":329.05,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":329.08564296404734,"relative_volume":1.0206251246116493,"spread_bps":25.843328620725313,"day_high":331.265,"day_low":324.25,"execution_condition_ko":"320.09달러 종가 지지 유지, 331.96달러 회복, 직전 20개 완료 세션 평균을 넘는 정규장 거래량을 동반한 337.22달러 초과 종가, 바로 다음 정규장의 재시험 방어를 순서대로 관찰한다. / 349.96달러 첫 저항을 소화한 뒤 새 지지가 형성되거나, 더 유리한 가격과 근거 있는 무효화선이 생기면 별도 진입 구도로 재검토한다. 356.00~362.95달러는 후속 저항이며, 372.90달러와 392.62달러는 중장기 추세 참고선이다.","risk_condition_ko":"320.09 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.98,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":74.84303144348671,"relative_volume":0.4538280230846004,"spread_bps":1.3336000533427892,"day_high":75.07,"day_low":74.81,"execution_condition_ko":"완료된 정규장 종가가 74.93~75.15달러 저항대 상단을 엄격히 넘으면 다음 확인된 거래일에 75.15달러가 지지되는지 또는 재돌파되는지 본다. 거래 참여 개선은 참고 신호이며 매수 승인이 아니다. / 76.89~77.21달러 저항대를 통과하고 갱신된 50일선 위 정규장 종가와 다음 거래일 지지가 확인되면 재평가한다. 78.18달러는 2026-12-08 기준 50일선이며, 86.02달러는 200일선 참고값이지 목표가가 아니다. 새 상단 목표와 무효화선으로 비용 반영 손익비가 2대 1 이상인지 확인한다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1084.045,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":1083.5876215927312,"relative_volume":0.5897734643403857,"spread_bps":8.39440803280352,"day_high":1086.59,"day_low":1078.0,"execution_condition_ko":"정규장 1,082~1,084달러 시험, 같은 날 1,088달러 초과 마감, 다음 실제 거래일 재시험 후 1,088달러 초과 호가를 순서대로 확인한다. 가격 요건을 충족해도 순손익비에 여유가 없으면 매수하지 않는다. / 1,095~1,101달러는 첫 저항이다. 1,118.45달러 초과 마감과 정규장 거래 참여 및 가격 유지 여부는 중기 추세 관찰용이며 이번 스타터의 대체 신호가 아니다.","risk_condition_ko":"1,082 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":439.39,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":438.0911954997099,"relative_volume":0.670834244674904,"spread_bps":3.6413290851166367,"day_high":440.95,"day_low":434.78,"execution_condition_ko":"실제 거래 일정과 V의 거래 가능 상태를 확인한다. 거래량을 동반한 441.41달러 초과 종가 또는 눌림 구간 시험 후 432.24달러 초과 종가가 나오면 직후 거래일 지지와 비용 차감 후 손익비를 재심사한다. / 영국 조사 원문과 조치 범위, V의 실적·전망 원문, 국경 간 결제량, 인센티브 차감 후 순매출과 시장 추정치 변화를 확인한다. 연준 결정과 소비·금리·달러 방향은 미확인이다.","risk_condition_ko":"429.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":96.565,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":96.76664794947352,"relative_volume":0.3146681154290953,"spread_bps":0.0,"day_high":97.185,"day_low":96.45,"execution_condition_ko":"95.66~95.90달러 시험, 같은 정규장 종가 95.90달러 초과, 다음 확인된 정규장에서 재시험 후 95.90달러 초과를 순서대로 확인한다. / 97.76~98.23달러 구간 돌파, 거래량 확대와 98.23달러 지지 여부는 관찰만 한다. 99.15~100.00달러 저항은 손익비 평가용이며 자동 매수·익절 신호가 아니다.","risk_condition_ko":"93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":205.11,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":204.58723707664885,"relative_volume":0.5390385490918923,"spread_bps":15.612802498048065,"day_high":206.13,"day_low":202.65,"execution_condition_ko":"$201.34~$202.03 눌림을 시험한 일봉이 $202.03 초과로 마감한 뒤, 바로 다음 확인 거래일의 재시험과 지지 유지 여부를 본다. / $207.21~$209.77 저항대에서 $209.77 초과 마감에 거래량 증가와 후속 지지가 동반되는지 본다. 이 돌파는 이번 조건부 스타터의 대체 경로가 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANET","display_name":"Arista Networks","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":192.9,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":192.46851571141792,"relative_volume":0.32442627767294635,"spread_bps":26.466696074106277,"day_high":194.2296,"day_low":191.0,"execution_condition_ko":"188.73~190.20달러 눌림 시험, 190.20달러 초과 종가, 다음 거래 세션의 재시험과 거래량을 동반한 회복을 순서대로 확인한다. 12월 8일 거래량은 전일보다 약 42% 늘었지만 12월 3일 반등 때보다 적어 추세 전환 근거로는 부족하다. / 198.62~201.15달러 저항 통과와 204.66달러 돌파 후 지지 전환을 관찰한다. 207.17달러까지 2.51달러에 불과하므로 이번 계획에서는 돌파 매수를 승인하지 않는다.","risk_condition_ko":"188.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":342.18,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":341.5233273797324,"relative_volume":0.6965922522270481,"spread_bps":16.654249024849694,"day_high":344.385,"day_low":335.42,"execution_condition_ko":"매수 후보: 실제 정규장 저가가 323.95~326.47달러에 들어오고 같은 날 종가가 326.47달러를 엄격히 넘어야 한다. 바로 다음 실제 거래일 정규장에서 326.47달러를 재시험한 뒤 최신 가격이 다시 그 위에 있어야 하며, 그날 확인하지 못하면 해당 신호는 폐기한다. / 돌파 관찰: 341.35~343.59달러 저항대에서 343.59달러 초과 종가, 비교 가능한 정규장 거래량 개선, 후속 재시험 지지를 확인한다. 이는 눌림목 진입의 대체 신호가 아니며 346.90달러는 다음 저항 참고선이다.","risk_condition_ko":"323.95 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":521.4,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":519.1411406431382,"relative_volume":0.49455805153126314,"spread_bps":5.753629581326682,"day_high":522.285,"day_low":517.2101,"execution_condition_ko":"판단 시각은 2026년 12월 9일 05:29:49 미국 동부시간이며 조건부 계획은 만료되지 않았다. 확보된 장중 봉은 12월 8일 05:05 개장 전 자료로, 12월 9일 정규장 상태나 조건 충족을 보여주지 않는다. 주문 전 실제 정규장 여부, 거래정지, 최신 체결 가능 호가와 스프레드, 임박한 실적·공시 일정을 확인한다. / 532.31~532.90달러는 저항 관찰 구간이다. 532.90달러 돌파는 별도 재평가 신호일 뿐 추격 매수를 허용하지 않는다. 조건 미충족 시 신규 자금은 현금으로 두고, 시장 노출이 목적이라면 비용과 시장 하락 위험을 감안해 미국 광역 분산 상장지수펀드와 비교한다.","risk_condition_ko":"506.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"IBM","display_name":"IBM","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":288.875,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":287.7204182669893,"relative_volume":1.3180384241939136,"spread_bps":8.651566798747254,"day_high":290.34,"day_low":283.27,"execution_condition_ko":"280.51~281.00달러 정규장 재시험, 거래량이 뒷받침하는 281.00달러 초과 정규장 종가, 다음 실제 정규장 지지 확인 / 286.91달러 전일 고가와 290.38~293.14달러 저항 반응은 관찰하되 추격 매수 신호로 쓰지 않는다.","risk_condition_ko":"280.51 이하 하락, 종가 확인 후 (거래량 조건 없음.) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":176.57,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":176.62875938090693,"relative_volume":0.37514286518195933,"spread_bps":5.662193533774663,"day_high":177.265,"day_low":176.12,"execution_condition_ko":"정규장에서 $174.34–$175.13을 시험한 뒤 $175.13 초과로 마감하고 다음 거래일 재시험을 견디면 소액 진입을 검토한다. 재시험 뒤에도 신선한 정규장 가격은 $175.13을 엄격히 초과해야 한다. / $178.24 초과 일봉 마감 후 지지 전환과 같은 시간대 대비 정규장 거래 참여 개선을 관찰한다. $178.24 돌파와 지연 장전 고가 $178.90은 별도 매수 신호가 아니다.","risk_condition_ko":"174.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":125.923,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":126.0097211477009,"relative_volume":0.5295275990801275,"spread_bps":2.382559663264991,"day_high":126.31,"day_low":125.3,"execution_condition_ko":"127.37달러 회복과 128.33~128.75달러 안착은 관찰 신호일 뿐 매수 조건이 아니다. 124.87~125.05달러 지지를 잃으면 123.03~123.27달러와 121.15달러를 차례로 점검한다. 하락 자체는 매수 신호가 아니다. / 공시 두 건은 접수 기록만 확인됐다. 원문에서 재무제표 통화·표시 단위·주식 기준과 미국예탁증서 적용 여부 및 해당 시 원주 환산비율을 확인하기 전에는 금액이나 주당순이익을 확정 비교하지 않는다. 공급업체 자료의 판단 시점 가용성과 다음 실적 일정은 미확인이다. 기준일과 추정치 구성이 불명확한 예상 주가수익비율 39.1배는 적정가 산정에서 제외한다.","risk_condition_ko":"124.87 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":349.5,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":349.4171294994376,"relative_volume":0.36265354769460684,"spread_bps":14.867762687633503,"day_high":351.55,"day_low":347.01,"execution_condition_ko":"HD 345.72~348.63달러 지지 구간을 관찰하고, 거래량이 개선된 352.20달러 초과 정규장 종가와 다음 실제 정규장 재시험을 확인한다. / 360.00~363.36달러로 바로 상승하면 추격하지 않는다. 363.36달러 돌파 후 지지 전환은 별도 재평가 사항이며 이번 계획의 대체 매수 신호가 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":576.1288,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":576.0989899754933,"relative_volume":0.6312509793187514,"spread_bps":9.366381628015258,"day_high":577.92,"day_low":573.7897,"execution_condition_ko":"573.72~575.44달러 시험 후 575.44달러 초과 종가와 실제 다음 거래일 지지 재시험을 확인한다. 회복하지 못하면 565.51~567.13달러에서의 지지 형성만 관찰한다. / 580.00달러 회복과 587.87달러 돌파 유지는 관찰용이다. 돌파선에서 다음 저항 593.90~596.92달러까지는 6.03~9.05달러로, 12월 8일 기준 평균 실제 변동폭 8.83달러 안팎에 불과해 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"565.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"META","display_name":"Meta Platforms","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":659.525,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":659.0835229330763,"relative_volume":1.0672269735766116,"spread_bps":6.823092377090261,"day_high":662.64,"day_low":650.0,"execution_condition_ko":"확인된 정규장에서 650.60~655.20달러 구간을 방어한 뒤 658.54달러를 웃도는 정규장 종가와 다음 확인된 거래일의 지지를 관찰한다. / 거래량을 동반한 669.30달러 초과 종가와 다음 거래일 지지 전환을 관찰한다. 676.35~681.07달러까지 비용 차감 후 보상 여유가 부족하면 매수하지 않는다.","risk_condition_ko":"650.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":289.865,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":289.3165852915474,"relative_volume":0.35843537797731323,"spread_bps":13.455003363750368,"day_high":291.6,"day_low":287.27,"execution_condition_ko":"위험 대응 조건: 287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":679.12,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":677.0019102793003,"relative_volume":0.45861533140601807,"spread_bps":5.745390797062284,"day_high":680.59,"day_low":672.955,"execution_condition_ko":"위험 대응 조건: 665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"JNJ","display_name":"JNJ","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":266.115,"market_data_asof":"2026-12-09T09:54:00-05:00","market_data_clock_status":null,"session_vwap":265.603789794512,"relative_volume":0.6433041139594625,"spread_bps":7.515124187428906,"day_high":268.1,"day_low":264.42,"execution_condition_ko":"위험 대응 조건: 262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T09:54:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T09:56:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-09T23:09:45.807192+09:00",
  "as_of": "2026-12-08T04:10:00-05:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
