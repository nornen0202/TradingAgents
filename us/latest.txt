# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-11T07:22:40.779765+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261211T055516_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-11T05:59:25.099887+09:00",
  "analysis_run_id": "20261210T180109_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-10T20:18:58.194481+09:00",
  "analysis_trade_date_oldest": "2026-12-09",
  "analysis_trade_date_latest": "2026-12-09",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-10T20:57:55+00:00",
  "market_data_latest_at": "2026-12-10T20:57:55+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-11T05:59:13.872520+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-11T05:59:13.872520+09:00",
    "run_started_at": "2026-12-11T05:55:16.812705+09:00",
    "run_finished_at": "2026-12-11T05:59:25.099887+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23293556,
    "total_market_value_krw": 19714875,
    "total_unrealized_pnl_krw": -3578681,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 119750,
    "total_equity_krw": 20853817
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 538124,
      "current_price_krw": 428749,
      "market_value_krw": 5144990,
      "unrealized_pnl_krw": -1312502
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 288427,
      "current_price_krw": 280024,
      "market_value_krw": 3080272,
      "unrealized_pnl_krw": -92425
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 418346,
      "current_price_krw": 359125,
      "market_value_krw": 2154754,
      "unrealized_pnl_krw": -355322
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1854256,
      "current_price_krw": 1703361,
      "market_value_krw": 1703361,
      "unrealized_pnl_krw": -150895
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 548324,
      "current_price_krw": 422492,
      "market_value_krw": 1267477,
      "unrealized_pnl_krw": -377497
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
      "current_price_krw": 165277,
      "market_value_krw": 991662,
      "unrealized_pnl_krw": -589855
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1452712,
      "current_price_krw": 911856,
      "market_value_krw": 911856,
      "unrealized_pnl_krw": -540856
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 359585,
      "current_price_krw": 450654,
      "market_value_krw": 901309,
      "unrealized_pnl_krw": 182138
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1400534,
      "current_price_krw": 1808862,
      "market_value_krw": 788781,
      "unrealized_pnl_krw": 178057
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 653670,
      "current_price_krw": 434728,
      "market_value_krw": 434728,
      "unrealized_pnl_krw": -218942
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 561824,
      "current_price_krw": 426069,
      "market_value_krw": 426069,
      "unrealized_pnl_krw": -135755
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134347,
      "current_price_krw": 96353,
      "market_value_krw": 385413,
      "unrealized_pnl_krw": -151976
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342988,
      "current_price_krw": 330145,
      "market_value_krw": 330145,
      "unrealized_pnl_krw": -12843
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":250.28,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":252.24005166250723,"relative_volume":0.40754438935834186,"spread_bps":0.7991050023965882,"day_high":258.53,"day_low":249.185,"execution_condition_ko":"위험 대응 조건: 251.11 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"251.11 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":324.68,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":329.06771761281226,"relative_volume":0.5185730508433433,"spread_bps":3.079671091126417,"day_high":340.58,"day_low":323.66,"execution_condition_ko":"위험 대응 조건: 332.3 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"332.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":691.36,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":707.2190482620624,"relative_volume":0.5795353987704209,"spread_bps":3.6162441688062774,"day_high":738.265,"day_low":691.01,"execution_condition_ko":"위험 대응 조건: 716.38 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":212.275,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":213.77133028087536,"relative_volume":0.6117414421230568,"spread_bps":0.9421074944656004,"day_high":217.13,"day_low":212.27,"execution_condition_ko":"위험 대응 조건: 215.69 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"215.69 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":341.4,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":344.97489972117484,"relative_volume":0.40409114465715107,"spread_bps":0.5858059224990086,"day_high":351.78,"day_low":341.28,"execution_condition_ko":"위험 대응 조건: 343.72 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":329.68,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":342.2011920572085,"relative_volume":0.30460955482222507,"spread_bps":1.5171974329022888,"day_high":360.67,"day_low":329.57,"execution_condition_ko":"위험 대응 조건: 331.12 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"331.12 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":272.19,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":275.7521580431333,"relative_volume":0.5103692472676246,"spread_bps":0.7346998751024411,"day_high":282.29,"day_low":270.56,"execution_condition_ko":"위험 대응 조건: 278.22 이하 하락, 종가 확인 후 (거래량 조건 없음) 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"278.22 이하 하락, 종가 확인 후 (거래량 조건 없음) 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":322.91,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":329.72725498862343,"relative_volume":0.9420415763505405,"spread_bps":3.100006200013105,"day_high":345.7,"day_low":322.25,"execution_condition_ko":"318.62~321.23달러 회복과 326.57달러 재돌파는 관찰 신호다. 328.92~329.82달러 첫 저항이 가까워 단독 매수 신호로 쓰지 않는다. / 335.03달러 상회 마감 뒤 다음 거래일 지지, 최신 정규장 시세가 335.03달러 초과~337.00달러 이하인지, 비용 반영 손익비를 차례로 확인한다. 344.08달러는 다음 저항이다.","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.505,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":100.50618055895357,"relative_volume":0.7953318306686559,"spread_bps":0.9949753743599936,"day_high":100.51,"day_low":100.5,"execution_condition_ko":"100.47달러 초과~100.49달러 이하에서 완료 일봉과 다음 정규장 가격을 모두 확인한다. 100.47달러 미만 종가가 나오면 100.43달러를 후속 관찰 기준으로만 본다. / 100.50달러 초과 종가와 다음 정규장 안착은 추세 참고 신호이며 대체 매수 조건이 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":["feed_limited:execution_strength","feed_limited:orderbook"],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1370.159,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":1380.721592339664,"relative_volume":0.4445145618109847,"spread_bps":3.9408866995071237,"day_high":1413.68,"day_low":1363.96,"execution_condition_ko":"2026-12-17까지 정규장 운영 여부와 시세 최신성을 따로 확인하고, 지지 시험·종가 회복·다음 정규장 재시험 순서를 관찰한다. 기한 안에 모두 확인되더라도 자동 진입하지 않는다. 체결 가능 가격과 비용, 새 지지·저항과 갭 위험, 공식 일정 및 포트폴리오 여력이 개선될 때만 별도 스타터를 검토한다. / 1,429~1,438달러는 첫 저항이다. 1,451~1,458달러는 상단 관찰 구간이며, 1,458달러에서 1,475.25달러까지 17.25달러는 12월 9일 기준 평균 실제 변동폭 39.02달러의 절반에도 못 미쳐 추격하지 않는다.","risk_condition_ko":"1,390 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1291.62,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":1308.8626937809938,"relative_volume":0.33649358358285386,"spread_bps":4.026201279093035,"day_high":1350.3724,"day_low":1285.86,"execution_condition_ko":"1,336.85달러를 회복·유지한 뒤 비교 가능한 최근 정규장보다 거래량이 늘고 정규장 종가가 1,359.89달러를 엄격히 초과하며, 다음 실제 거래일에도 돌파선을 지키거나 되찾으면 재평가한다. 이 조건은 주문을 발동하지 않는다. / 첫 저항대 1,376.00~1,386.51달러를 넘어 안착하면 다음 저항대 1,438.03~1,464.00달러까지의 보상과 확인된 지지선까지의 위험을 비용 차감 후 다시 비교한다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":125.245,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":128.0758066095018,"relative_volume":0.4543934680779144,"spread_bps":0.798435067268563,"day_high":132.8896,"day_low":125.1,"execution_condition_ko":"$134.39~$135.38 회복을 관찰한다. $135.38 초과 정규장 종가는 관찰 신호일 뿐이다. 다음 거래일 재시험을 보되 $136.51과 $138.81~$141.18 저항을 앞두고 추격하지 않는다. / $141.18 초과 정규장 종가와 다음 실제 거래일의 지지가 확인되면, 가까운 $146.24까지의 보상을 재시험 실패 손실·갭·왕복 거래비용과 먼저 비교한다. $150.57 도달을 전제하거나 손절 폭을 억지로 좁히지 않는다. 두 가격 확인만으로 자동 매수하지 않는다.","risk_condition_ko":"128.75 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":320.27,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":325.3864379261825,"relative_volume":0.3924488855624322,"spread_bps":2.497970399050274,"day_high":335.13,"day_low":320.13,"execution_condition_ko":"ETN이 337.10달러를 종가로 회복하고 이후 349.96달러를 평소보다 많은 일거래량으로 종가 돌파하는지 본다. 다음 거래일 지지 또는 재돌파를 확인해도 356.00~362.95달러까지의 보상 대비 위험을 다시 계산한다. / 324.25~326.46달러 지지와 320.09달러 무효화선은 신규 매수와 별개로 보유 위험을 판단하는 기준이다. 308.22달러와 301.43달러는 하방 관찰 수준이지 손절을 늦출 근거가 아니다.","risk_condition_ko":"324.25 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":73.03,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":73.75395945643827,"relative_volume":0.5548492465122687,"spread_bps":1.369394043136613,"day_high":75.01,"day_low":72.96,"execution_condition_ko":"76.95달러 초과 마감과 다음 정규장 지지 확인 후 실제 진입가부터 다음 저항까지의 보상을 유효한 무효화 거리 및 거래비용과 비교한다. 76.95달러에서 50일선 78.05달러까지 1.10달러는 평균 실제 변동폭 1.64달러보다 작다는 경고이지 일률적인 매수 금지 기준은 아니다. 손익비를 맞추려고 손절을 억지로 당기거나 200일선 85.89달러를 단기 목표로 쓰지 않는다. / 78.05달러 회복·유지는 중기 약세 완화 신호이며, 85.89달러는 별도의 장기 추세 기준이다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"OKTA","display_name":"Okta","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":196.675,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":199.51559453071314,"relative_volume":0.5924289090616817,"spread_bps":2.5422651582551388,"day_high":213.0,"day_low":194.36,"execution_condition_ko":"12월 9일 저가 208.25달러를 이탈하면 204.22~205.01달러 지지 반응을 관찰한다. / 지지 구간 방어, 212.62달러 초과 종가, 직전 정규장 대비 거래량 증가, 다음 정규장 재시험이 모두 확인되면 스타터의 실질 보상과 위험 예산을 점검한다.","risk_condition_ko":"204.22 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":124.6,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":124.4977678433503,"relative_volume":0.35051648568503196,"spread_bps":0.8026004253774954,"day_high":125.69,"day_low":123.5,"execution_condition_ko":"124.27~125.05달러 정규장 저점 시험, 거래량 개선을 동반한 125.05달러 초과 마감, 다음 거래일 지지 재시험을 순서대로 확인한다. / 128.34~128.75달러 회복은 추세 재개 관찰 신호다. 128.75달러 초과 마감 후 거래량과 지지 전환이 확인돼도 자동 매수하지 않고 130.52달러와 132.53~133.19달러까지의 보상과 위험을 다시 계산한다.","risk_condition_ko":"123.03 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":345.4,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":344.5123989146218,"relative_volume":0.3568336757519423,"spread_bps":3.1846672746473503,"day_high":349.25,"day_low":342.0,"execution_condition_ko":"360.00–361.27은 첫 저항, 363.36–363.73은 돌파 판단 구간으로 관찰한다. / 345.72–345.75를 지키고 종가가 349.82를 회복하면 반등의 질은 개선되지만 별도 매수 신호는 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":204.43,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":204.30475172044834,"relative_volume":0.3986961934837636,"spread_bps":0.4892248232670876,"day_high":205.7799,"day_low":202.77,"execution_condition_ko":"$201.34~$202.03 시험 후 $202.03 초과 종가와 바로 다음 실제 거래일의 지지 재시험. 확인된 실행 가격이 $202.03 초과~$204.15 이하일 때만 첫 진입을 검토한다. / $209.77 초과 종가에 거래량 확대가 동반되고 다음 거래일에도 안착하면 별도 돌파 계획을 재평가한다. 이번 눌림 매수의 대체 신호는 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":250.8,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":251.63552332480785,"relative_volume":0.3559724206319516,"spread_bps":3.588588289240352,"day_high":253.045,"day_low":249.93,"execution_condition_ko":"$250.15~$251.26 재시험 후 거래량을 동반해 $251.26을 초과해 마감하는지, 바로 다음 정규장에도 구간 내 지지가 유지되는지 확인한다. / $255.22 회복과 $258.23 초과 종가 및 후속 안착은 관찰만 한다. 두 가격 모두 자동 매수나 차익 실현 기준이 아니다.","risk_condition_ko":"246.94 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":292.6,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":290.88570344796125,"relative_volume":0.4437591978556692,"spread_bps":3.418686540631867,"day_high":293.39,"day_low":287.67,"execution_condition_ko":"287.11~287.27달러 눌림과 289.62달러 초과 종가가 같은 정규장에서 형성된 뒤 다음 실제 정규장에서 지지 확인 / 292.08달러는 첫 저항, 294.50~295.46달러는 후속 저항이다. 어느 쪽도 단독 매수 또는 자동 익절 신호가 아니다.","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SO","display_name":"SO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":93.92,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":93.99876917938424,"relative_volume":0.24067641544320645,"spread_bps":1.0647926316355338,"day_high":95.0596,"day_low":93.56,"execution_condition_ko":"12월 10~17일에는 94.96달러 초과 정규장 종가와 바로 다음 정규장의 94.65~94.96달러 재시험을 관찰한다. 두 단계가 충족되어도 현재 가격 구조에서는 매수하지 않는다. / 거래량 증가를 동반한 95.50~95.63달러 돌파와 지지 전환, 또는 이후 정규장에서 더 유리한 진입가와 근거 있는 무효화 수준이 형성되면 별도 셋업을 평가한다. 가까운 저항까지의 순보상이 비용과 갭을 반영한 위험을 뚜렷하게 넘어야 하며, 97.02달러를 끌어와 추격을 정당화하지 않는다.","risk_condition_ko":"93.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1066.54,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":1070.774020572393,"relative_volume":0.46419229715960897,"spread_bps":5.531154933273817,"day_high":1082.9699,"day_low":1061.98,"execution_condition_ko":"COST의 1,071.22~1,079.13달러 지지 방어와 1,084.18~1,086.39달러 회복대 재확인을 관찰한다. 원안의 종가와 다음 정규장 조건을 모두 충족해도 주문 신호가 아니다. / 새 정규장 지지가 형성되면 실제 진입가와 검증된 무효화 수준으로 손익비를 다시 계산한다. 1,094.04~1,101.30달러 저항대의 지지 전환도 재평가 계기다. 1,118.45달러 전고점은 확정 목표가나 대체 진입 신호가 아니다.","risk_condition_ko":"1,071.22 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":507.95,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":510.5427952913718,"relative_volume":0.3892587146629184,"spread_bps":0.590626753422637,"day_high":517.91,"day_low":507.3675,"execution_condition_ko":"위험 대응 조건: 504.98 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"504.98 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SNPS","display_name":"Synopsys","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":442.43,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":447.45099172543587,"relative_volume":0.7367172020541743,"spread_bps":2.0340132210853716,"day_high":461.0,"day_low":441.03,"execution_condition_ko":"위험 대응 조건: 437.24 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"437.24 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":663.09,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":665.5518148321725,"relative_volume":0.27152030228438456,"spread_bps":2.4126907533622077,"day_high":674.74,"day_low":660.47,"execution_condition_ko":"위험 대응 조건: 664.48 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"664.48 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":430.39,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":431.68014540938435,"relative_volume":0.3033112795647785,"spread_bps":1.161777519603939,"day_high":438.1226,"day_low":428.53,"execution_condition_ko":"위험 대응 조건: 430.96 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"430.96 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":173.84,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":174.33308828490217,"relative_volume":0.32312271519312186,"spread_bps":1.7256751704104882,"day_high":176.295,"day_low":173.5,"execution_condition_ko":"위험 대응 조건: 172 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"172 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":563.33,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":565.2187065147837,"relative_volume":0.34728598247623166,"spread_bps":1.4201519562600466,"day_high":572.55,"day_low":561.76,"execution_condition_ko":"위험 대응 조건: 564.57 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"564.57 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":335.035,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":337.48063538412543,"relative_volume":0.4322234418709259,"spread_bps":1.1942080907604256,"day_high":343.9,"day_low":334.71,"execution_condition_ko":"위험 대응 조건: 335.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"335.42 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":95.135,"market_data_asof":"2026-12-10T20:57:55+00:00","market_data_clock_status":null,"session_vwap":94.72548778302544,"relative_volume":0.36468493898588084,"spread_bps":1.051137856730448,"day_high":95.88,"day_low":93.96,"execution_condition_ko":"위험 대응 조건: 95.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"95.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T20:57:55+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T20:59:55+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-11T02:24:42.995530+09:00",
  "as_of": "2026-12-10T11:05:00-05:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
