# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-04T08:03:22.067260+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261204T054511_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-04T05:59:43.175544+09:00",
  "analysis_run_id": "20261203T212311_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-03T21:48:35.641322+09:00",
  "analysis_trade_date_oldest": "2026-12-02",
  "analysis_trade_date_latest": "2026-12-02",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-03T20:56:46+00:00",
  "market_data_latest_at": "2026-12-03T20:56:46+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-04T05:58:52.555988+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-04T05:58:52.555988+09:00",
    "run_started_at": "2026-12-04T05:45:11.959918+09:00",
    "run_finished_at": "2026-12-04T05:59:43.175544+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23401193,
    "total_market_value_krw": 21779628,
    "total_unrealized_pnl_krw": -1621565,
    "settled_cash_krw": 0,
    "available_cash_krw": 1016882,
    "buying_power_krw": 115330,
    "total_equity_krw": 22911960
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 540611,
      "current_price_krw": 497804,
      "market_value_krw": 5973656,
      "unrealized_pnl_krw": -513678
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 289759,
      "current_price_krw": 291768,
      "market_value_krw": 3209453,
      "unrealized_pnl_krw": 22094
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 420279,
      "current_price_krw": 386637,
      "market_value_krw": 2319826,
      "unrealized_pnl_krw": -201849
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1862825,
      "current_price_krw": 1931637,
      "market_value_krw": 1931637,
      "unrealized_pnl_krw": 68812
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 550858,
      "current_price_krw": 472436,
      "market_value_krw": 1417309,
      "unrealized_pnl_krw": -235267
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 133288,
      "current_price_krw": 133186,
      "market_value_krw": 1198682,
      "unrealized_pnl_krw": -912
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 264804,
      "current_price_krw": 199776,
      "market_value_krw": 1198661,
      "unrealized_pnl_krw": -390165
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1459426,
      "current_price_krw": 1116045,
      "market_value_krw": 1116045,
      "unrealized_pnl_krw": -343381
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 361247,
      "current_price_krw": 459666,
      "market_value_krw": 919332,
      "unrealized_pnl_krw": 196837
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1407005,
      "current_price_krw": 1844459,
      "market_value_krw": 804304,
      "unrealized_pnl_krw": 190758
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 656691,
      "current_price_krw": 499077,
      "market_value_krw": 499077,
      "unrealized_pnl_krw": -157614
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 564421,
      "current_price_krw": 455860,
      "market_value_krw": 455860,
      "unrealized_pnl_krw": -108561
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134968,
      "current_price_krw": 98164,
      "market_value_krw": 392658,
      "unrealized_pnl_krw": -147214
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 344573,
      "current_price_krw": 343128,
      "market_value_krw": 343128,
      "unrealized_pnl_krw": -1445
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":356.3592,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":359.0064327132489,"relative_volume":0.27327445499937575,"spread_bps":5.61324726354164,"day_high":362.94,"day_low":352.25,"execution_condition_ko":"위험 대응 조건: 347.66 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"347.66 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":841.86,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":853.4651923430873,"relative_volume":0.3450451538517117,"spread_bps":10.220695720380942,"day_high":869.9299,"day_low":830.67,"execution_condition_ko":"위험 대응 조건: 787.27 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"787.27 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":291.38,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":290.733164863666,"relative_volume":0.2849960345621635,"spread_bps":0.6863653522763928,"day_high":292.15,"day_low":288.772,"execution_condition_ko":"위험 대응 조건: 284.41 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"284.41 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":150.335,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":149.52465202030731,"relative_volume":0.44893410030639436,"spread_bps":0.6651810955526593,"day_high":152.33,"day_low":146.1,"execution_condition_ko":"위험 대응 조건: 148.21 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"148.21 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":258.7,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":258.41952598933636,"relative_volume":0.3802292515893741,"spread_bps":0.38652571362494437,"day_high":260.96,"day_low":255.176,"execution_condition_ko":"위험 대응 조건: 255.51 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"255.51 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":343.05,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":341.8864690055182,"relative_volume":0.24856005195822076,"spread_bps":0.582988398530339,"day_high":345.6699,"day_low":337.81,"execution_condition_ko":"2026-12-03 04:43:39 미국 동부시간 기준 계획은 만료 전이지만 실적 공개라는 첫 조건은 충족되지 않았다. 실제 발표와 지지 확인을 2026-12-16 16:00 미국 동부시간까지 점검한다. 이 시각은 예정 발표일로부터 일주일 뒤의 계획 만료이지 거래 가능 시각을 보장하지 않는다. 미충족 시 자동 연장하지 않는다. / 거래량을 동반한 346.06달러 돌파와 354.05~357.34달러 및 366.41~369.82달러 저항 회복은 추세 개선 관찰 신호다. 329.42~330.00달러와 318.80달러는 하단 관찰 가격이며 매수 신호가 아니다.","risk_condition_ko":"334.93 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":377.025,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":378.8628762088746,"relative_volume":0.38056092441588957,"spread_bps":7.427843803056811,"day_high":387.49,"day_low":365.09,"execution_condition_ko":"거래 참여가 개선된 366.17달러 초과 정규장 종가와 바로 다음 정규장의 366.17~367.50달러 재시험을 함께 확인한다. / 354.67~357.15달러는 기존 보유 판단용 지지대다. 340.87달러를 종가로 이탈하면 328.40~332.00달러를 관찰하되 자동 매수하지 않는다.","risk_condition_ko":"354.67 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1392.02,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":1390.9658867077958,"relative_volume":0.41823961452210223,"spread_bps":5.099530627709386,"day_high":1415.8399,"day_low":1374.1766,"execution_condition_ko":"12월 3일 실제 정규장에서 1390.55~1396.67달러 시험과 같은 세션의 1396.67달러 이상 확정 종가를 확인한다. 다음 실제 정규장이 12월 4일로 확인되면 1396.67~1400.00달러의 신선한 가격과 체결 가능한 매수 호가를 재확인한다. / 1423.50달러 초과 종가와 이후 지지 여부는 관찰만 한다. 첫 저항 1457.76달러까지 34.26달러로 일간 평균 실제 변동폭 41.58달러보다 짧아 돌파를 추격하지 않는다. 다음 저항은 1475.25달러다.","risk_condition_ko":"1,390.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1456.51,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":1436.398871467057,"relative_volume":0.2557364703011623,"spread_bps":8.30898434683355,"day_high":1464.0,"day_low":1375.2,"execution_condition_ko":"1,358.55달러를 하회하면 1,332.44–1,332.75달러 지지대 시험을 관찰한다. 12월 2일 거래량은 전일의 약 63%였으며 매수세 복귀의 증거는 아니다. / 1,417.43달러 회복과 1,438.03달러 돌파 후 안착은 추세 개선 관찰 신호다. 1,513.49달러는 저항 참고치이며 매수나 익절 주문을 발동하지 않는다.","risk_condition_ko":"1,294.21 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":219.93,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":219.26496362977574,"relative_volume":0.4275328380341569,"spread_bps":0.4547004660688565,"day_high":220.05,"day_low":217.8,"execution_condition_ko":"217.10~217.34달러 시험, 같은 날 217.34달러 초과 마감, 바로 다음 실제 정규장의 217.34~217.75달러 지지와 매도호가를 순서대로 확인한다. / 220.58달러 위 종가 유지와 거래량을 관찰하고 222.82~223.50달러 및 224.20달러 저항에서 추격하지 않는다.","risk_condition_ko":"215.29 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":346.615,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":345.94721550068306,"relative_volume":0.37746817946268835,"spread_bps":0.5769841040874076,"day_high":349.45,"day_low":343.72,"execution_condition_ko":"AAPL의 348.45~349.46달러 지지 방어, 352.31달러 위 정규장 종가, 다음 확인된 정규 거래일의 재시험을 순서대로 본다. 매수 승인이 아닌 재평가 신호다. / AAPL의 354.40~356.75달러 저항대가 지지로 전환되면 359.44~360.83달러까지의 순보상을 새 지지 이탈 위험과 비교한다.","risk_condition_ko":"348.45 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.02,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":74.19567730060587,"relative_volume":0.5032792189921171,"spread_bps":1.3508949679169355,"day_high":74.57,"day_low":73.9,"execution_condition_ko":"2026-12-10까지 일봉을 재검토한다. 2026-12-02 기준 50일선 78.94달러 회복·유지는 중기 비중 확대의 재평가 신호다. 200일선 86.54달러는 장기 추세 참고선이다. / 거래 전 정규장 호가와 동시점 주당 순자산가치의 괴리, 호가 간격, 순설정·환매를 점검한다. 보수·추적 차이·지분당 금 보유량은 미확인이다.","risk_condition_ko":"71.12 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":374.73,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":375.93924412681355,"relative_volume":0.23855357669173882,"spread_bps":5.869640617913804,"day_high":381.86,"day_low":372.1345,"execution_condition_ko":"365.51~370.00달러 시험 후 종가가 370.00달러를 회복하면 관찰을 유지한다. 지지가 무너지면 물타기하지 않고 360.02달러와 351.14~354.36달러를 차례로 확인한다. / 379.24달러 위 마감 후 다음 거래일 종가 유지는 검토 신호일 뿐이다. 386.90달러 저항에 접근할 때 추격하지 않는다. 이 저항을 넘기면 400.21~402.26달러를 확인한다.","risk_condition_ko":"365.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.4364,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.5939722099296485,"spread_bps":0.9956688405427296,"day_high":100.44,"day_low":100.42,"execution_condition_ko":"100.43달러 초과 정규장 종가가 나오면 다음으로 확인된 정규장의 지지와 100.43달러 이하 지정가 체결 가능성을 재평가한다. 종가 자체는 주문 신호가 아니다. / 100.40~100.41달러는 매수 구간이 아닌 지지 관찰 범위다. 100.40달러 미만 종가가 나오면 신규 매수를 중단하고 분배금 반영 총수익과 유동성을 점검한다.","risk_condition_ko":"100.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1095.35,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":1098.2672461547866,"relative_volume":0.3890345614251586,"spread_bps":3.1953402809152283,"day_high":1107.16,"day_low":1083.96,"execution_condition_ko":"1,094.04달러는 첫 저항이다. 1,101.30달러 위 종가에 거래량 개선과 후속 지지가 동반되면 돌파를 재평가하되 자동 매수하지 않는다. / 실제 정규장 일정과 상태, 거래정지 여부, 호가 신선도와 호가 간격을 확인한다. 판단 시각만으로 장 상태나 진입 조건 충족을 단정하지 않는다.","risk_condition_ko":"1,071.22 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":94.885,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":94.69930766981348,"relative_volume":0.3066946340506646,"spread_bps":1.05346326046933,"day_high":95.03,"day_low":93.61,"execution_condition_ko":"판단 시각인 2026년 12월 3일 미 동부 06:28:27에는 12월 10일 미 동부 17:00 검토 기한이 지나지 않았다. 12월 3일 06:15 관측치 94.36달러는 126초 지연된 장전 가격으로, 정규장 조건 충족의 증거가 아니다. / 93.82~94.08달러 지지 시험과 같은 날 종가 회복을 우선 확인한다. 96.50달러 위에서 종가가 안착하고 재시험에서 지지가 확인되면 새 손익 구도로 재평가한다. 97.76~98.23달러는 후속 저항이지 자동 익절 구간이 아니다.","risk_condition_ko":"93.82 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":666.81,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":663.0945603524061,"relative_volume":0.3112686479140015,"spread_bps":2.3999880000595217,"day_high":667.285,"day_low":657.2,"execution_condition_ko":"눌림은 정규장 657.00~660.00달러 지지 시험, 663.17달러 이상 종가, 바로 다음 실제 정규장 663.17~666.00달러 유지 순으로 확인한다. / 돌파는 681.99달러 초과 종가와 20일 평균 초과 거래량, 바로 다음 실제 정규장 681.99~685.00달러 재지지를 확인한다. 676.54달러 통과만으로 진입하지 않는다.","risk_condition_ko":"657.18 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":250.53,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":248.78544915248702,"relative_volume":0.3418138457087221,"spread_bps":7.586496037053954,"day_high":250.665,"day_low":242.22,"execution_condition_ko":"240.35~240.53달러 지지 반등과 244.81달러 위 종가 및 다음 거래일 유지 여부를 관찰한다. 후자는 추가 매수 재검토 기준일 뿐 주문 신호가 아니다. / 249.72~251.26달러 저항대와 253.37달러 다음 저항은 추세 관찰용이다. 상단을 넘어도 이 계획에서는 추격하지 않는다.","risk_condition_ko":"238.59 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":527.65,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":527.0761634160575,"relative_volume":0.29760184715567256,"spread_bps":1.3266495465689305,"day_high":530.04,"day_low":517.65,"execution_condition_ko":"519.64달러 상회 마감과 바로 다음 정규장의 518.59~519.64달러 재시험을 함께 확인한다. 장전 반등과 목표주가 상향은 주문 근거가 아니다. / 533.94~534.66달러 저항과 546.40달러 후속 고점은 관찰선이며 돌파 매수나 자동 차익실현 기준이 아니다. 503.42~506.39달러 하방 구간도 자동 매수 기준이 아니다.","risk_condition_ko":"518.59 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"URI","display_name":"United Rentals","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1168.94,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":1160.9764848976283,"relative_volume":0.3592702635614219,"spread_bps":4.27737950621931,"day_high":1170.72,"day_low":1114.8,"execution_condition_ko":"URI가 1,104.50달러를 이탈한 뒤 회복하지 못하면 1,066.48~1,077.79달러 지지 시험과 1,077.79~1,090.00달러 회복 종가를 관찰한다. / 1,138.89달러 위 마감과 재시험 지지는 추세 관찰 신호일 뿐 매수 대안이 아니다. 1,168.95~1,175.57달러에서는 보상을 재평가하고, 그 위에 안착하면 1,199.84~1,200.02달러를 다음 저항으로 본다.","risk_condition_ko":"1,066.48 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMT","display_name":"AMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":181.885,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":181.8383063833219,"relative_volume":0.24751963817607717,"spread_bps":3.2986970146777645,"day_high":182.7199,"day_low":181.0,"execution_condition_ko":"180.00~180.49달러 재시험 후 180.49달러 초과 마감과 다음 정규장 유지 여부를 본다. 184.64달러 회복만으로는 매수하지 않는다. / 187.35달러 초과 마감과 다음 정규장 재시험 유지 여부를 본다. 돌파 안착 시 다음 저항은 195.59~197.01달러다.","risk_condition_ko":"177.81 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NEE","display_name":"NEE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":87.44,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":87.42349536330298,"relative_volume":0.35542415226267976,"spread_bps":1.1435759620338632,"day_high":87.9,"day_low":86.7999,"execution_condition_ko":"85.72~85.79달러 정규장 시험, 같은 거래일의 85.79달러 상회 종가와 반등 거래량 개선, 바로 다음 실제 거래일의 지지 유지와 비용 반영 손익비를 순서대로 확인한다. 조건 충족 전 신규 자금은 현금으로 대기한다. / 87.97~88.14달러 돌파와 재시험은 관찰용이다. 88.14달러에서 다음 저항 89.38달러까지 1.24달러로 12월 2일 평균 실제 변동폭 1.54달러보다 짧아 돌파 매수는 하지 않는다.","risk_condition_ko":"85.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":175.09,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":174.41646192739228,"relative_volume":0.5148199925861103,"spread_bps":0.5711185356515551,"day_high":175.32,"day_low":173.2148,"execution_condition_ko":"돌파: 거래 참여가 개선된 정규장에서 174.56달러를 초과해 마감한 뒤, 다음 실제 정규장의 되돌림에서 174.56달러 지지와 174.56~175.25달러의 최신 가격을 확인한다. / 눌림: 같은 정규장에서 170.94~171.83달러의 지지를 시험하고 171.83달러를 초과해 마감한 뒤, 다음 실제 정규장에서 171.83달러 지지와 171.83~172.50달러의 최신 가격을 확인한다.","risk_condition_ko":"170.94 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":574.18,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":571.7868950828029,"relative_volume":0.26984687928889084,"spread_bps":1.5674390658068713,"day_high":574.74,"day_low":568.43,"execution_condition_ko":"564.20~567.13달러 시험과 567.13달러 상회 종가를 먼저 확인한다. 579.41달러는 중간 저항이고, 583.73달러 상회 종가에 거래량 증가와 다음 정규장 지지가 동반되면 별도 돌파 전략을 재평가한다. 593.97~596.92달러는 상단 저항대이지 자동 익절 구간이 아니다. / 12월 3일 미국 동부시간 06:12:16 기준으로 12월 10일 23:59:59 검토 기한은 아직 지나지 않았다. 12월 3일 05:50의 574.10달러는 358초 지연된 개장 전 관측값이므로 진입 확인에 쓰지 않는다. 실제 정규장 운영, 거래중단 여부, 신선한 매수 가능 호가는 주문 검토 전에 확인한다.","risk_condition_ko":"564.2 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":285.37,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":285.10289810381494,"relative_volume":0.3138089029818399,"spread_bps":1.0512115212773172,"day_high":287.5,"day_low":283.39,"execution_condition_ko":"282.32~283.37달러 지지 시험, 당일 283.37달러 이상 종가, 직후 정규장 재시험을 차례로 확인한다. 거래량 개선은 재시험의 신뢰도를 판단하는 보조 근거다. / 290.96~292.14달러 회복은 상승세와 보유 위험을 재평가할 신호이지 자동 익절이나 매수 조건이 아니다. 294.47~295.46달러 저항이 가까워 추격하지 않는다. 거래량을 동반한 302.98달러 초과 종가와 직후 정규장 지지 확인은 별도의 비중 재평가 신호다.","risk_condition_ko":"279.88 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RKT","display_name":"RKT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":14.925,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":15.0014236671725,"relative_volume":0.8260554916140165,"spread_bps":6.700167504187462,"day_high":15.38,"day_low":14.83,"execution_condition_ko":"15.38~15.40달러 지지 재시험, 같은 정규장 15.58달러 이상 종가, 바로 다음 확인된 정규장의 신선한 15.55~15.58달러 호가와 15.55달러 지지 여부를 순서대로 관찰한다. 이 조건만으로 매수하지 않는다. / 16.03달러와 16.09~16.39달러 저항 소화는 추세 확인용이다. 상단을 추격하거나 저항대 통과를 기본 보상에 넣지 않는다. 가격 구조가 달라져 새로 확인한 첫 저항까지의 순보상이 위험을 웃돌 때만 별도 소액 진입을 재평가한다.","risk_condition_ko":"15.38 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":430.282,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":428.81441177210536,"relative_volume":0.3328409479412364,"spread_bps":0.9296056148183892,"day_high":431.415,"day_low":423.37,"execution_condition_ko":"위험 대응 조건: 424.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"424.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":125.98,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":125.89731013989446,"relative_volume":0.26492133687646396,"spread_bps":1.587553579933007,"day_high":126.63,"day_low":125.05,"execution_condition_ko":"위험 대응 조건: 125.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"125.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":354.73,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":353.58237175557383,"relative_volume":0.24128289377028783,"spread_bps":1.127745355097793,"day_high":355.0873,"day_low":350.5,"execution_condition_ko":"위험 대응 조건: 348 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"348 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"XOM","display_name":"XOM","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":161.33,"market_data_asof":"2026-12-03T20:56:46+00:00","market_data_clock_status":null,"session_vwap":161.88770582398024,"relative_volume":0.22069881817960046,"spread_bps":0.6197898912263105,"day_high":162.94,"day_low":161.06,"execution_condition_ko":"위험 대응 조건: 161.43 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"161.43 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T20:56:46+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T20:58:46+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-03T01:23:05.217942+09:00",
  "as_of": "2026-12-02T16:10:38+00:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
