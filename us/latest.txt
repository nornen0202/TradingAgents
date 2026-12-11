# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-11T20:39:44.000201+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261212T052247_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-12T05:27:41.799862+09:00",
  "analysis_run_id": "20261211T180208_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-11T20:19:19.897899+09:00",
  "analysis_trade_date_oldest": "2026-12-10",
  "analysis_trade_date_latest": "2026-12-10",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-11T15:26:00-05:00",
  "market_data_latest_at": "2026-12-11T20:26:19+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-12T04:42:14.470909+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-12T04:42:14.470909+09:00",
    "run_started_at": "2026-12-12T04:41:02.733697+09:00",
    "run_finished_at": "2026-12-12T04:42:27.001126+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23286491,
    "total_market_value_krw": 19924007,
    "total_unrealized_pnl_krw": -3362484,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 119714,
    "total_equity_krw": 21062913
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 537961,
      "current_price_krw": 436939,
      "market_value_krw": 5243272,
      "unrealized_pnl_krw": -1212264
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 288339,
      "current_price_krw": 280903,
      "market_value_krw": 3089935,
      "unrealized_pnl_krw": -81801
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 418219,
      "current_price_krw": 353758,
      "market_value_krw": 2122550,
      "unrealized_pnl_krw": -386765
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1853694,
      "current_price_krw": 1799802,
      "market_value_krw": 1799802,
      "unrealized_pnl_krw": -53892
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 548158,
      "current_price_krw": 423934,
      "market_value_krw": 1271804,
      "unrealized_pnl_krw": -372671
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132635,
      "current_price_krw": 132679,
      "market_value_krw": 1194112,
      "unrealized_pnl_krw": 397
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 263506,
      "current_price_krw": 169647,
      "market_value_krw": 1017886,
      "unrealized_pnl_krw": -563152
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1452272,
      "current_price_krw": 913691,
      "market_value_krw": 913691,
      "unrealized_pnl_krw": -538581
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 359476,
      "current_price_krw": 449878,
      "market_value_krw": 899756,
      "unrealized_pnl_krw": 180803
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1400110,
      "current_price_krw": 1812708,
      "market_value_krw": 790458,
      "unrealized_pnl_krw": 179919
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 561654,
      "current_price_krw": 462546,
      "market_value_krw": 462546,
      "unrealized_pnl_krw": -99108
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 653472,
      "current_price_krw": 397206,
      "market_value_krw": 397206,
      "unrealized_pnl_krw": -256266
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134306,
      "current_price_krw": 96990,
      "market_value_krw": 387962,
      "unrealized_pnl_krw": -149264
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342884,
      "current_price_krw": 333027,
      "market_value_krw": 333027,
      "unrealized_pnl_krw": -9857
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":688.77,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":691.7304046279942,"relative_volume":0.48013111939152714,"spread_bps":8.13090761256146,"day_high":700.88,"day_low":681.8,"execution_condition_ko":"위험 대응 조건: 689.77 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"689.77 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":268.06,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":266.7489996490566,"relative_volume":0.6187978453793291,"spread_bps":0.7461016190398347,"day_high":269.72,"day_low":262.07,"execution_condition_ko":"위험 대응 조건: 262.53 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"262.53 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1371.96,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":1378.717273175128,"relative_volume":0.3463509290683794,"spread_bps":2.697235333783734,"day_high":1389.3299,"day_low":1361.0,"execution_condition_ko":"위험 대응 조건: 1,363 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,363 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1349.02,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":1345.6159561842562,"relative_volume":0.3442835412126788,"spread_bps":12.372524106046946,"day_high":1370.63,"day_low":1285.0,"execution_condition_ko":"판단일은 2026-12-11, 완료 일봉 기준일은 2026-12-10이다. 12월 11일 미국 동부시간 04:34에 수신된 자료의 실제 봉은 전날 04:10이다. 이를 당일 시세로 쓰지 말고 실제 정규장 여부, 거래 가능 상태, 시세·거래량의 신선도와 예정 공시를 별도로 확인한다. / 1280.00~1290.00달러 지지와 1302.38달러 회복은 관찰만 한다. 1337.17~1359.89달러 저항대를 통과해 거래량을 동반한 종가 돌파와 다음 실제 거래일 재시험을 확인하면 1438.03~1464.00달러 저항까지의 순보상 여력을 점검한다.","risk_condition_ko":"1,280 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":339.6,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":340.42630021565776,"relative_volume":0.32752622652518876,"spread_bps":0.5889281507667448,"day_high":342.3525,"day_low":338.22,"execution_condition_ko":"실제 정규장 운영·거래정지 여부와 호가 신선도를 확인한 뒤 340.00~340.87달러 방어, 거래량을 동반한 342.33달러 초과 종가, 다음 실제 거래 세션의 재시험을 순서대로 확인한다. / 345.65달러 회복과 350.04달러 위 안착은 별도 증액 검토 기준이다. 354.70달러와 360.01~360.83달러는 후속 저항이지 독립 매수 신호가 아니다.","risk_condition_ko":"340 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":347.035,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":342.0534772012454,"relative_volume":0.870267760885551,"spread_bps":2.8815952511300438,"day_high":353.22,"day_low":329.5,"execution_condition_ko":"AVGO의 317.06~318.04달러 회복과 322.66달러 초과 종가는 단기 반등 참고일 뿐이다. 334.46~345.70달러는 중기 저항 관찰 구간이고, 345.70달러 초과 종가와 다음 거래일 재시험이 모두 필요하다. / AVGO가 314.16달러 미만에 정규장을 마감하면 전술 비중을 축소하고, 305.55~306.69달러와 300.75달러를 차례로 점검한다. 366.13달러는 상승 여력 평가 기준이지 자동 익절 가격이 아니다.","risk_condition_ko":"314.16 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":330.34,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":328.0587061355525,"relative_volume":0.2968311569411707,"spread_bps":3.0270924776741603,"day_high":332.0699,"day_low":321.81,"execution_condition_ko":"$323.66~$324.26 회복과 재시험은 단기 반등 확인에 그친다. $331.27과 $336.37~$340.58도 단독 매수 신호가 아니다. / $347.94 초과 정규장 종가와 거래량 증가를 확인한 뒤 다음 실제 거래일 재시험이 지지되고 신선한 정규장 시세가 $347.94 초과~$350.29 이하일 때만 초기 진입을 검토한다.","risk_condition_ko":"317.49 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.545,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":100.54475336711124,"relative_volume":0.6916679620057737,"spread_bps":0.9945795414979268,"day_high":100.55,"day_low":100.54,"execution_condition_ko":"실제 정규장 일정, 거래정지 여부, 신선한 호가와 분배 일정을 확인한다. 2026-12-04 공시의 적용 대상은 원문으로 확인해야 하며, 색인만으로 SGOV 상장폐지를 추정하지 않는다. / 2026-12-10 종가·고가 구간인 100.50~100.51달러와 2026-12-11 지연 장전 고점 100.54달러는 추격 여부를 판단할 관찰선이다. 100.44달러 지지 실패 후에는 100.40달러 부근을 관찰하되 별도 매수 신호로 쓰지 않는다.","risk_condition_ko":"100.13 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":212.135,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":213.4192854279042,"relative_volume":0.44216430923926386,"spread_bps":0.9427736400495066,"day_high":214.535,"day_low":212.135,"execution_condition_ko":"2026-12-11 미국 동부시간 04:50:44 기준, 12월 18일 23:59:59 동부시간의 검토 기한은 지나지 않았다. 이 기한은 주문 활성 시각이나 거래소 마감 시각이 아니다. 12월 11일 실제 정규장 일정·최신 시세·진입 충족 여부는 미확인이다. 기한 내 두 단계가 완료되지 않으면 자동 연장하지 않고 재평가한다. / 12월 10일 실제 변동폭은 6.17달러, 평균 실제 변동폭은 3.20달러, 상대강도지수는 40.21이었다. 과매도 반등을 전제하지 말고 다음 완료 일봉과 재시험, 첫 저항까지 남은 상승 여력을 확인한다.","risk_condition_ko":"209.23 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":252.21,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":253.0697169637006,"relative_volume":0.33806333975352637,"spread_bps":0.792989968677302,"day_high":255.895,"day_low":250.6,"execution_condition_ko":"판단 이후 249.19달러 초과 정규장 종가와 직후 거래 세션의 248.41~249.19달러 재시험 및 재회복을 관찰한다. 256.41달러 초과 정규장 종가가 확인되면 261.56~267.00달러를 다음 저항으로 본다. / 248.41달러 지지 실패 후 244.84~245.31달러를 관찰하고, 거래량 증가와 함께 하단이 무너지면 235.96달러를 주시한다.","risk_condition_ko":"248.41 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":319.19,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":321.53219851789015,"relative_volume":0.37397622255477286,"spread_bps":5.326732363032977,"day_high":324.42,"day_low":319.02,"execution_condition_ko":"정규장에서 319.57~319.93달러를 회복해 되밀림에도 지킨 뒤, 평소보다 활발한 정규장 거래를 동반한 330.87달러 초과 종가가 나오는지 확인한다. 매수 승인이 아닌 재심사 조건이다. / 돌파 다음 확인 가능한 정규장에서 330.87달러 지지 또는 재돌파를 확인하고, 실제 호가를 기준으로 첫 저항 336.89달러까지의 비용 후 손익비를 다시 계산한다. 356.01~362.95달러는 첫 저항을 넘은 뒤 평가할 구간이다.","risk_condition_ko":"313.33 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":297.865,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":304.3356391372843,"relative_volume":0.7156728877198343,"spread_bps":7.386268255832481,"day_high":311.85,"day_low":295.01,"execution_condition_ko":"DELL 정규장에서 $307.68과 $318.88의 순차 회복 여부 확인. 둘 다 매수 신호는 아니다. / 거래량이 개선되며 $329.99를 초과해 정규장을 마감한 뒤 다음 거래일에 $328.90~$329.99 지지가 유지되는지 확인한다.","risk_condition_ko":"297.1 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":127.775,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":126.43240646632589,"relative_volume":0.4437035771397438,"spread_bps":1.5651901706065292,"day_high":128.92,"day_low":123.88,"execution_condition_ko":"정규장에서 124.30–125.08달러 지지 구간을 회복하고 다음 재시험에서 유지하는지 관찰 / 134.39달러를 엄격히 상회하는 정규장 종가와 다음 정규장의 유지 여부 확인. 거래량 개선은 보조 근거이며 주문 신호가 아니다.","risk_condition_ko":"124.3 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":73.545,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":73.40848719110653,"relative_volume":0.34606583612970376,"spread_bps":1.3598966478554588,"day_high":73.74,"day_low":72.81,"execution_condition_ko":"73.88달러 회복과 75.01~75.15달러 저항 구간 소화는 반등 진척만 보여주며 매수 신호는 아니다. / 76.17달러 초과 정규장 종가와 다음 실제 거래일 지지는 재평가 신호다. 77.87달러 회복·유지 시 중기 하락 판단을 재검토한다. 85.74달러는 장기 저항이지 현재 손익비 산정에 쓸 목표가가 아니다.","risk_condition_ko":"72.36 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":94.625,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":94.79716833538426,"relative_volume":0.24083333039563895,"spread_bps":1.05680317040855,"day_high":95.65,"day_low":94.48,"execution_condition_ko":"93.50~93.70달러 지지 시험 후 저점 갱신 없이 95.82달러 초과 일봉 마감: 다음 실제 정규장에서 지지와 진입 범위를 재확인한다. / 97.19달러 초과 일봉 마감과 거래량 개선, 다음 정규장 지지 유지가 확인되면 99.09~100.00달러를 다음 저항으로 관찰한다. 별도 매수나 추격 승인이 아니며 새 가격에서 손익을 다시 계산한다.","risk_condition_ko":"93.5 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":291.52,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":292.9088941673265,"relative_volume":0.21557865365260637,"spread_bps":3.4307671195267564,"day_high":295.1099,"day_low":290.78,"execution_condition_ko":"290.13달러의 거래량 동반 회복과 다음 거래일 지지를 우선 추적한다. 299.04~302.98달러는 저항대다. 거래량을 동반한 302.98달러 초과 종가와 다음 거래일 지지는 비중 확대를 별도로 재평가할 신호이지 이번 눌림 매수의 대체 조건이나 차익실현 주문이 아니다. / 기사 23건은 완만하게 긍정적이나 기업 발표 비중이 높아 실제 수급이나 호재의 선반영을 입증하지 못한다. 전용 소셜 자료와 관련 거시·업종 방향은 미확인이다.","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":205.655,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":207.53283022408635,"relative_volume":0.3349761418434379,"spread_bps":3.8901045465589146,"day_high":208.44,"day_low":204.89,"execution_condition_ko":"2026-12-11부터 완료된 실제 정규장 일봉의 저가가 201.34~202.03달러에 들어오고 같은 날 종가가 202.03달러를 초과하는지 본다. 바로 다음 실제 거래일에 지지 유지와 최신 시세·매수 가능 호가를 확인한다. / 208.62달러를 지나 209.77달러 위에 안착하고 거래 참여가 늘면 돌파를 별도 재평가한다. 이번 계획으로는 추격하지 않는다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":344.649,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":346.1231221543584,"relative_volume":0.46523413501479305,"spread_bps":3.7726540621325784,"day_high":349.15,"day_low":340.005,"execution_condition_ko":"328.58~328.78달러 시험 후 거래량을 동반한 328.78달러 초과 정규장 종가와 다음 실제 거래일의 지지 재시험을 순서대로 확인 / 347.28달러 초과 돌파에 거래량이 실리고 346.82~347.28달러가 지지로 전환되면 별도로 재평가. 현재 조건부 매수에는 미포함","risk_condition_ko":"323.93 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":124.82,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":125.3402116754083,"relative_volume":0.2719441136436078,"spread_bps":0.801185754916549,"day_high":126.54,"day_low":124.34,"execution_condition_ko":"123.03~123.50달러의 정규장 재시험, 같은 날 123.50달러 초과 종가와 검증된 직전 20거래일 평균 초과 거래량, 다음 실제 거래일의 같은 지지 구간 재시험을 순서대로 확인한다. / 126.70달러 회복 후 재시험 유지 여부를 본다. 다음 저항 128.41달러까지 1.71달러로 12월 10일 보고 평균 진폭 2.70달러보다 짧아 첫 돌파는 추격하지 않는다.","risk_condition_ko":"123.03 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":660.27,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":663.676926100629,"relative_volume":0.2552482011031234,"spread_bps":3.7856704800987306,"day_high":667.16,"day_low":656.5576,"execution_condition_ko":"657.16~660.47달러 정규장 지지 시험, 비교 가능한 최근 정규장보다 많은 거래량을 동반한 660.47달러 초과 종가, 다음 정규장 재시험을 순서대로 확인한다. 재시험 후 호가가 663.34달러 이상이면 추격하지 않는다. / 682.16달러 초과 종가 이후 681.54~682.16달러 재시험이 성공하면 새로 검토한다. 자동 매수 신호는 아니다.","risk_condition_ko":"657.16 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SPG","display_name":"Simon Property Group","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":229.355,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":229.5269320589303,"relative_volume":0.3101577965210706,"spread_bps":6.542647155039178,"day_high":230.83,"day_low":226.2,"execution_condition_ko":"225.89~226.05달러 방어 후 229.72달러 초과 종가와 다음 실제 정규장 228.67~229.72달러 재시험 지지를 확인한다. / 234.92달러 초과 종가와 평소 같은 시간대 대비 거래량 증가는 비중 확대 재검토 신호이지 자동 매수 신호가 아니다.","risk_condition_ko":"221.69 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SO","display_name":"SO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":92.9751,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":93.53918842155989,"relative_volume":0.26445649764840135,"spread_bps":1.075557945684874,"day_high":94.58,"day_low":92.8865,"execution_condition_ko":"2026-12-11 미국 동부시간 06:14:28 기준 재심사 기한은 지나지 않았다. 당일 거래 가능 여부, 정규장 시세의 최신성, 진입 조건 충족 여부는 미확인이다. 전일 장전 8주 봉은 신호에서 제외한다. / 완료 정규장 종가와 거래량으로 $94.72 회복을 확인한 뒤 다음 확인된 정규장의 재시험에서 비용·갭 반영 손익비를 다시 계산한다. 이후 $95.56~$95.63, $96.20~$96.25, $97.02는 순차 관찰 구간이며 목표가나 매수 승인이 아니다.","risk_condition_ko":"93.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SMDS","display_name":"SMDS","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":9.745,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":9.823157745888496,"relative_volume":0.16207762834826153,"spread_bps":10.261672652642162,"day_high":10.135,"day_low":9.485,"execution_condition_ko":"거래소와 원공시에서 SMDS의 발행인·증권 유형·거래 및 정지 상태를 대조한다. 미국 달러 호가만으로 재무제표 통화나 주당 기준을 추정하지 않는다. 표시 통화·단위·보고기간과 예탁증권 해당 시 보통주 환산비율을 확인할 때까지 공급업체의 재무금액이나 주당순이익을 비교하지 않는다. 순손실과 음의 잉여현금흐름 표시는 검증 항목이며, 시간대가 없는 조회 자료는 기준시점 증거에서 제외했다. / 10.42 회복 후 10.66 초과 종가의 돌파 경로와, 10.01~10.09 시험 후 같은 정규장에서 10.23을 초과해 마감하는 눌림 경로를 관찰한다. 어느 쪽도 자동 매수 조건이 아니다.","risk_condition_ko":"10.01 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":["feed_limited:execution_strength","feed_limited:orderbook"],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1056.715,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":1060.8240092379906,"relative_volume":0.38000752240871943,"spread_bps":4.163670085923527,"day_high":1072.9799,"day_low":1052.14,"execution_condition_ko":"위험 대응 조건: 1,053.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,053.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":429.38,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":431.2687253765799,"relative_volume":0.29484305905482855,"spread_bps":1.6301626669459643,"day_high":434.0799,"day_low":426.74,"execution_condition_ko":"위험 대응 조건: 423.37 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"423.37 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":173.67,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":174.51465568178173,"relative_volume":0.2632057450793684,"spread_bps":1.151476768955139,"day_high":175.27,"day_low":173.47,"execution_condition_ko":"위험 대응 조건: 173.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"173.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":253.125,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":253.0573128754093,"relative_volume":0.1994180326482535,"spread_bps":3.5555555555545673,"day_high":254.46,"day_low":249.95,"execution_condition_ko":"위험 대응 조건: 247.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"247.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":346.18,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":349.0071578434474,"relative_volume":0.24191114592036667,"spread_bps":5.200358246901651,"day_high":351.475,"day_low":345.78,"execution_condition_ko":"위험 대응 조건: 342 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"342 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":561.3,"market_data_asof":"2026-12-11T15:26:00-05:00","market_data_clock_status":null,"session_vwap":562.4292121571566,"relative_volume":0.31895539619838914,"spread_bps":3.385572117139742,"day_high":565.14,"day_low":560.66,"execution_condition_ko":"위험 대응 조건: 561.71 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"561.71 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T15:26:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T15:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AES","display_name":"AES","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15.04,"market_data_asof":"2026-12-11T20:26:19+00:00","market_data_clock_status":null,"session_vwap":null,"relative_volume":0.0,"spread_bps":2792.1847246891653,"day_high":15.04,"day_low":15.04,"execution_condition_ko":"2026-12-11 기준 2–5영업일 내 인수대금과 단기 배당 정산을 재점검한다. 이는 주문 가능 기간이나 만료 시점이 아니다. / 회사·거래소·브로커 자료에서 공식 주당 인수대금, 최종 매매일, 상장폐지 효력 시점, 주식 처리 결과와 배당 조건이 확인되면 계좌 내역과 대조한다.","risk_condition_ko":"청산 후보","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-11T20:26:19+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T20:28:19+00:00","expired_at_build":true,"provider_limitations":["status_unavailable:luld_status","status_unavailable:news_halt_status","feed_limited:orderbook"],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-12T01:57:47.125893+09:00",
  "as_of": "2026-12-11T11:04:00-05:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
