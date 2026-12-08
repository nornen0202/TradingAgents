# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-08T08:06:07.004394+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261208T055929_local-freshness-us-overlay",
  "producer_finished_at": "2026-12-08T06:00:20.871216+09:00",
  "analysis_run_id": "20261207T201259_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-07T20:32:20.876287+09:00",
  "analysis_trade_date_oldest": "2026-12-04",
  "analysis_trade_date_latest": "2026-12-04",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-07T20:35:00+00:00",
  "market_data_latest_at": "2026-12-07T20:59:56+00:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-08T06:00:12.217040+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-08T06:00:12.217040+09:00",
    "run_started_at": "2026-12-08T05:59:29.447536+09:00",
    "run_finished_at": "2026-12-08T06:00:20.871216+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 14,
    "total_purchase_amount_krw": 23245904,
    "total_market_value_krw": 20341785,
    "total_unrealized_pnl_krw": -2904119,
    "settled_cash_krw": 0,
    "available_cash_krw": 1019192,
    "buying_power_krw": 118675,
    "total_equity_krw": 21479652
  },
  "positions": [
    {
      "ticker": "TSM",
      "name": "TSMC(ADR)",
      "quantity": 12.0,
      "sellable_quantity": 12.0,
      "average_cost_krw": 537023,
      "current_price_krw": 448672,
      "market_value_krw": 5384068,
      "unrealized_pnl_krw": -1060216
    },
    {
      "ticker": "RSP",
      "name": "INVESCO S&P 500 EQUAL WEIGHT",
      "quantity": 11.0,
      "sellable_quantity": 11.0,
      "average_cost_krw": 287837,
      "current_price_krw": 286881,
      "market_value_krw": 3155697,
      "unrealized_pnl_krw": -10511
    },
    {
      "ticker": "GOOGL",
      "name": "알파벳 A",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 417490,
      "current_price_krw": 379039,
      "market_value_krw": 2274239,
      "unrealized_pnl_krw": -230703
    },
    {
      "ticker": "MPWR",
      "name": "모놀리식 파워 시스템",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1850464,
      "current_price_krw": 1722001,
      "market_value_krw": 1722001,
      "unrealized_pnl_krw": -128463
    },
    {
      "ticker": "ETN",
      "name": "이턴 코퍼레이션",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 547203,
      "current_price_krw": 432192,
      "market_value_krw": 1296578,
      "unrealized_pnl_krw": -345031
    },
    {
      "ticker": "SGOV",
      "name": "ISHARES 0-3M TREASURY BOND",
      "quantity": 9.0,
      "sellable_quantity": 9.0,
      "average_cost_krw": 132403,
      "current_price_krw": 132357,
      "market_value_krw": 1191216,
      "unrealized_pnl_krw": -418
    },
    {
      "ticker": "NVDA",
      "name": "엔비디아",
      "quantity": 6.0,
      "sellable_quantity": 6.0,
      "average_cost_krw": 263047,
      "current_price_krw": 172309,
      "market_value_krw": 1033856,
      "unrealized_pnl_krw": -544426
    },
    {
      "ticker": "GEV",
      "name": "GE 버노바",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1449741,
      "current_price_krw": 964408,
      "market_value_krw": 964408,
      "unrealized_pnl_krw": -485333
    },
    {
      "ticker": "AAPL",
      "name": "애플",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 358850,
      "current_price_krw": 460067,
      "market_value_krw": 920134,
      "unrealized_pnl_krw": 202434
    },
    {
      "ticker": "LLY",
      "name": "일라이 릴리",
      "quantity": 0.436065,
      "sellable_quantity": 0.436065,
      "average_cost_krw": 1397670,
      "current_price_krw": 1881381,
      "market_value_krw": 820404,
      "unrealized_pnl_krw": 210929
    },
    {
      "ticker": "DELL",
      "name": "델 테크놀로지스",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 652333,
      "current_price_krw": 440182,
      "market_value_krw": 440182,
      "unrealized_pnl_krw": -212151
    },
    {
      "ticker": "AVGO",
      "name": "브로드컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 560675,
      "current_price_krw": 408718,
      "market_value_krw": 408718,
      "unrealized_pnl_krw": -151957
    },
    {
      "ticker": "GLDM",
      "name": "SPDR GOLD MINISHARES TRUST",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 134072,
      "current_price_krw": 98520,
      "market_value_krw": 394083,
      "unrealized_pnl_krw": -142207
    },
    {
      "ticker": "AMZN",
      "name": "아마존닷컴",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 342287,
      "current_price_krw": 336201,
      "market_value_krw": 336201,
      "unrealized_pnl_krw": -6086
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":731.49,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":727.6823548391955,"relative_volume":0.5753301276620921,"spread_bps":9.157571740007965,"day_high":739.92,"day_low":719.625,"execution_condition_ko":"위험 대응 조건: 757.89 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"757.89 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":349.22,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":348.3021101994425,"relative_volume":0.34073796717539745,"spread_bps":0.5726228991892178,"day_high":352.16,"day_low":345.33,"execution_condition_ko":"위험 대응 조건: 343.72 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":334.095,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":331.07857096097223,"relative_volume":0.38309674347005856,"spread_bps":10.484535310417817,"day_high":336.52,"day_low":318.88,"execution_condition_ko":"위험 대응 조건: 342.78 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"342.78 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":328.175,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":329.46678835018884,"relative_volume":0.46567142830881497,"spread_bps":4.571149948956531,"day_high":335.0,"day_low":326.46,"execution_condition_ko":"위험 대응 조건: 340.94 이하 하락, 다음 거래일 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"340.94 이하 하락, 다음 거래일 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":310.25,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":308.5374877966279,"relative_volume":0.37178756386710327,"spread_bps":2.2564267870092087,"day_high":311.495,"day_low":300.75,"execution_condition_ko":"위험 대응 조건: 310 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"310 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":255.24,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":255.53164256549883,"relative_volume":0.36272322565354187,"spread_bps":0.7835762419687444,"day_high":257.84,"day_low":254.15,"execution_condition_ko":"$251.11~$252.33 지지, $255.80~$256.40 회복·재시험, $260.96~$262.96 및 $267.00 저항을 순서대로 본다. $267.00 위 안착 시 $273.55~$275.34를 관찰하되, 상단 저항은 별도 매수나 사전 익절 신호가 아니다. / 일봉 기준은 2026-12-04다. 2026-12-07 04:25:49 미국 동부시간 현재 계획은 만료 전이지만 진입 조건은 미확인이다. 같은 날 04:10 장전 $254.33은 수신 기준 약 305초 지연된 값이다. 이 값과 판단 시각만으로 실제 정규장 일정, 거래정지 여부, 호가 신선도나 조건 충족을 확인할 수 없다.","risk_condition_ko":"251.11 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":340.725,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":341.8101971635371,"relative_volume":0.47241016539358055,"spread_bps":4.40147302630547,"day_high":346.22,"day_low":337.6702,"execution_condition_ko":"356.34~357.04달러 회복은 예비 관찰 신호이며 매수 조건이 아니다. / 365.12달러 초과 정규장 종가와 직후 실제 정규 세션의 지지 재시험을 확인한다. 365.12~366.61달러 밖에서는 추격하지 않는다.","risk_condition_ko":"347.01 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1428.51,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":1423.2550007540221,"relative_volume":0.4096249703193075,"spread_bps":5.041098959571786,"day_high":1438.34,"day_low":1408.4454,"execution_condition_ko":"1,393.93~1,397.00달러 시험 후 1,397.00달러 이상 종가 회복과 다음 확인된 정규장의 구간 내 지지를 점검한다. 공식 행사 결과 확인은 별도 필수 조건이다. / 1,436.99달러 위 종가와 거래량 개선은 관찰 신호일 뿐이다. 1,458.08~1,458.23달러와 1,475.25달러까지의 여유를 재평가하되 이 계획으로 돌파 매수하지 않는다.","risk_condition_ko":"1,372.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":217.775,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":218.4359046386536,"relative_volume":0.5454043618772674,"spread_bps":0.9183158088071183,"day_high":220.29,"day_low":217.48,"execution_condition_ko":"217.10~218.00달러 눌림 회복과 225.03달러 돌파 후 지지 전환을 감시한다. 221.56~222.93달러 및 224.20~225.03달러 저항대 접근 자체는 매수 신호가 아니다. / 업종별 상승 참여와 RSP의 VOO 대비 상대강도를 함께 추적한다. 두 매체 기사 16건의 우호적 논조는 독립 소셜 자료나 실제 순유입의 증거가 아니다.","risk_condition_ko":"215.62 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1307.795,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":1304.194703870589,"relative_volume":0.34405070451036357,"spread_bps":15.671165437819353,"day_high":1320.99,"day_low":1283.3,"execution_condition_ko":"1,320.00~1,334.98달러 시험 후 같은 정규장 종가가 1,334.98달러 이상이고, 다음 정규장에서도 지지가 유지되며 신규 호가가 1,334.98~1,339.74달러일 때 진입 여건을 재검토한다. / 1,386.51달러는 첫 반등 저항이자 재평가 지점이지 자동 익절가가 아니다. 1,464.00달러 돌파 후 지지가 확인돼도 다음 저항인 1,513.49~1,515.51달러까지 49.49~51.51달러에 그쳐 돌파를 추격하지 않는다.","risk_condition_ko":"1,320 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.475,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":100.47599905702992,"relative_volume":0.8422516473266733,"spread_bps":0.9952724558352939,"day_high":100.48,"day_low":100.47,"execution_condition_ko":"새 정규장 종가와 바로 다음 거래 세션의 신선한 호가가 100.46~100.48달러인지, 하단 매수 호가와 잔량이 유지되는지 확인한다. / 100.53달러 회복과 100.58달러 위 안착은 반등 참고 신호다. 12월 4일 거래량은 20일 평균의 약 91%였으며 거래량 개선은 반등 판단에만 참고한다. 100.71~100.72달러는 월초 하락 전 비교 구간이지 익절 목표가가 아니다.","risk_condition_ko":"100.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":130.7816,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":130.29154047919442,"relative_volume":0.5821712985853089,"spread_bps":0.7642630593443315,"day_high":132.46,"day_low":126.54,"execution_condition_ko":"131.20달러는 12월 7일 오전 고점, 129.98달러는 당시 거래량 가중평균가다. 둘 다 관찰값이며 신규 매수 기준이나 고정 지지선이 아니다. / 136.51~138.81달러 회복, 이후 150.98달러 위 일봉 마감과 다음 거래일 150.68~150.98달러 지지를 순서대로 확인한다. 공시·수출 위험이 줄지 않거나 예상 보상이 부족하면 가격이 회복돼도 대기한다.","risk_condition_ko":"126.54 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":287.7,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":289.11860685543166,"relative_volume":0.36093390421726784,"spread_bps":1.042553561188258,"day_high":291.76,"day_low":286.8,"execution_condition_ko":"291.76달러를 상향 통과한 뒤 294.42~296.00달러 저항을 소화하는지 관찰한다. 매수 신호는 아니다. / 304.97달러 초과 공식 종가와 다음 확인된 거래 세션의 재시험 유지를 확인하면 사업 근거와 비용 차감 후 손익비를 다시 심사한다.","risk_condition_ko":"283.25 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.765,"market_data_asof":"2026-12-07T20:58:54+00:00","market_data_clock_status":null,"session_vwap":74.50147909310529,"relative_volume":0.37730159285479953,"spread_bps":2.67451190157933,"day_high":74.93,"day_low":74.12,"execution_condition_ko":"2026-12-07 04:39 미국 동부시간 기준 최신 확인 일봉은 12-04다. 수신 분봉의 실제 시각은 12-06 04:25로 약 하루 지연됐다. 당일 정규장 운영 여부, 거래정지 상태, 최신 체결은 확인되지 않아 해당 분봉의 가격·거래량을 주문에 쓰지 않는다. / 76.95달러와 78.53달러의 종가 회복 여부, 다음 거래일 지지, 실제 예상 체결가의 손익비를 2026-12-11까지 확보한 검증 일봉으로 재검토한다. 12-11은 검토일이며 주문 만료일이 아니다. 확인이 부족하면 대기를 유지한다.","risk_condition_ko":"73.15 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-07T20:58:54+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:00:54+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1096.75,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":1104.5851703506835,"relative_volume":0.31263869835008756,"spread_bps":1.640778823015238,"day_high":1117.27,"day_low":1094.65,"execution_condition_ko":"12월 7일 이후 확인 가능한 정규장 종가부터 관찰한다. 최초 매수 검토는 돌파 확인 종가의 바로 다음 실제 거래일이다. 2026년 12월 14일 18:00 미국 동부시간은 판단 시점에 아직 지나지 않은 약 일주일의 검토 기한이지, 거래소 마감이나 주문 만료 시각이 아니다. 기한까지 조건이 충족되지 않으면 자동 연장하지 않는다. / 1,101.30~1,107.16달러와 1,078.19~1,082.36달러는 지지 관찰 구간이며 별도 매수 신호가 아니다.","risk_condition_ko":"1,101.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":433.55,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":435.1705899843696,"relative_volume":0.27970424906036406,"spread_bps":260.6253165722704,"day_high":438.12,"day_low":433.17,"execution_condition_ko":"V의 423.37~424.33달러 시험 후 424.33달러 이상 종가 회복과 다음 정규장 지지, 또는 441.41달러 초과 거래량 동반 종가와 다음 정규장 지지 전환을 확인한다. / V의 실적 발표 일정과 공시를 공식 자료에서 확인한다. 검증된 가이던스·이익 추정치로 밸류에이션을 재평가하기 전에는 비중 확대를 보류한다.","risk_condition_ko":"419.89 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WELL","display_name":"WELL","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":254.49,"market_data_asof":"2026-12-07T20:59:56+00:00","market_data_clock_status":null,"session_vwap":255.48177751060405,"relative_volume":0.31229968849869827,"spread_bps":70.48044167743495,"day_high":258.12,"day_low":254.28,"execution_condition_ko":"우선 관찰: 정규장에서 250.74~251.26달러 구간을 시험하고 같은 날 251.26달러를 초과해 마감한 뒤, 다음 실제 거래일에 251.26달러 지지가 확인되는지 본다. / 대안: 12월 4일보다 뚜렷하게 강한 거래 참여로 254.99달러를 초과해 마감하고, 다음 실제 거래일에 그 가격을 재시험한 뒤 지키거나 회복하는지 본다.","risk_condition_ko":"250.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:59:56+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:01:56+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":674.55,"market_data_asof":"2026-12-07T20:59:56+00:00","market_data_clock_status":null,"session_vwap":676.7281473804563,"relative_volume":0.4033980748128729,"spread_bps":116.59656113939899,"day_high":682.16,"day_low":673.805,"execution_condition_ko":"657.16~660.00달러 정규장 시험, 같은 날 660.00달러 이상 공식 종가, 다음 실제 정규장의 최신 시세에서 660.00달러 지지 또는 회복을 순서대로 확인한다. 만료 전 조건이 갖춰지지 않으면 자동 연장하지 않는다. / 676.49~676.54달러 첫 저항 통과만으로 추격하지 않는다. 681.99달러를 거래량이 늘어난 정규장 종가로 넘고 후속 지지를 확인하면 별도 계획을 검토한다.","risk_condition_ko":"651.68 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:59:56+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:01:56+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":203.145,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":203.7127256301634,"relative_volume":0.30705875716614167,"spread_bps":7.874790825868519,"day_high":207.2507,"day_low":202.03,"execution_condition_ko":"204.69~206.15달러를 시험한 뒤 거래량이 회복되며 구간 안에서 반등 마감하는지, 그 직후 다음 거래일에도 지지가 유지되는지 확인한다. / 210.09달러 상회 종가와 재시험 지지는 212.30~212.69달러까지의 보상 여력을 재평가할 신호일 뿐 이번 계획의 매수 대안은 아니다.","risk_condition_ko":"204.69 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":96.35,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":96.43284213173342,"relative_volume":0.3751739826251431,"spread_bps":156.3314226159458,"day_high":96.81,"day_low":96.035,"execution_condition_ko":"93.61~93.82달러 눌림을 우선 관찰한다. 실제 구간 시험, 매도세 둔화, 93.82달러 초과 종가와 다음 정규장 지지가 모두 필요하다. / 96.20~96.25달러 돌파는 96.25달러 초과 종가, 뚜렷한 일거래량 증가, 다음 정규장 지지 또는 재돌파를 확인한다.","risk_condition_ko":"93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":522.16,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":523.9156201489901,"relative_volume":0.3393718036597827,"spread_bps":15.691677669978187,"day_high":531.62,"day_low":520.49,"execution_condition_ko":"517.00~518.68달러 시험과 같은 날의 518.68달러 초과 종가, 바로 다음 정규장의 518.68~522.00달러 지지 확인을 순서대로 추적한다. / 532.90달러를 넘겨 마감하고 거래량이 개선되면 543.76~544.73달러 저항까지의 여력을 재평가한다. 12월 4일 거래량은 20일 평균보다 12.4% 적었고, 돌파선에서 첫 저항까지의 10.86달러는 평균 실제 변동폭 9.25달러의 약 1.2배에 불과하다. 돌파 자체로 매수하지 않으며 단일 기관의 601달러 목표가도 적정가치나 매도 목표로 쓰지 않는다.","risk_condition_ko":"517 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":125.72,"market_data_asof":"2026-12-07T20:59:56+00:00","market_data_clock_status":null,"session_vwap":126.11856322436591,"relative_volume":0.3222552698522938,"spread_bps":14.309563558310884,"day_high":128.45,"day_low":125.48,"execution_condition_ko":"128.02~128.64달러 저항 회복과 다음 정규장의 지지 전환을 본다. 125.05~126.44달러에서의 반등이나 장전 고점은 독립 매수 신호가 아니다. / 129.57~130.00달러의 매도 압력이 완화되는지 확인한다. 그 저항을 소화하기 전에는 131.82~133.19달러를 기대 보상에 넣지 않는다.","risk_condition_ko":"125.05 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:59:56+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:01:56+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":289.485,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":290.067249015,"relative_volume":0.31718333067740506,"spread_bps":230.16353725015063,"day_high":291.93,"day_low":288.57,"execution_condition_ko":"282.04~283.39달러 지지 시험과 같은 날 283.39달러 상회 종가를 확인한 뒤 바로 다음 정규장에서 지지와 진입 범위를 재확인한다. / 290.04~291.07달러 회복은 박스권 내 반등 신호다. 다음 저항은 294.47~295.46달러이고 상단 저항은 299.81~302.98달러다. 저항 회복만으로 추격하지 않는다.","risk_condition_ko":"282.04 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"CVX","display_name":"CVX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":212.055,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":213.19049216991752,"relative_volume":0.2587959093781433,"spread_bps":0.9433072351669765,"day_high":215.19,"day_low":211.925,"execution_condition_ko":"824만 주 초과 거래를 동반한 218.22달러 초과 종가를 알림으로 삼는다. 다음 정규장에 218.22달러를 지키는 재시험과 218.22~219.34달러의 새 체결 가능 호가를 확인한다. 214.51달러 회복만으로는 매수하지 않는다. / 210.75~211.32달러 지지 구간을 잃으면 204.31~204.71달러를 점검한다. 어느 구간도 저가 매수를 허용하지 않는다.","risk_condition_ko":"204.31 이하 하락, 종가 확인 후 (정규장 전체 거래량이 824만 주를 초과하면 매도세가 동반된 이탈로 본다.) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-A","display_name":"BRK-A","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":865909.375,"market_data_asof":"2026-12-07T20:35:00+00:00","market_data_clock_status":null,"session_vwap":868931.1225049898,"relative_volume":0.9645316549426138,"spread_bps":null,"day_high":879816.875,"day_low":863070.0625,"execution_condition_ko":"868,100~868,458달러 시험과 같은 날 상단 이상 마감, 직후 정규장 재확인을 순서대로 본다. 첫 지지가 깨지면 859,800~860,800달러에서는 반응만 관찰한다. / 877,011~879,594달러 상단 돌파 시 거래량 확대와 안착을 관찰하고, 893,311~894,950달러에서는 보상 대비 위험을 재평가한다. 자동 매수·차익실현 신호는 아니다.","risk_condition_ko":"868,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:35:00+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T20:37:00+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":176.8,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":176.92678947297964,"relative_volume":0.27755077856605836,"spread_bps":283.9733597846121,"day_high":177.83,"day_low":176.5,"execution_condition_ko":"눌림목 우선: PG가 정규장에서 175.37~175.66달러를 시험한 뒤 175.66달러 위로 마감하고, 다음 실제 거래일 정규장에서 175.37달러 지지와 같은 매수 범위를 확인한다. / 돌파 대안: 직전 비교 가능 거래일보다 거래량이 늘며 178.24달러 위로 마감한 뒤, 다음 실제 거래일 정규장에서 178.24달러 지지와 178.24~179.66달러 범위를 확인한다.","risk_condition_ko":"174.56 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":576.36,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":578.4327808605955,"relative_volume":0.28076722621223554,"spread_bps":23.780800041659873,"day_high":587.69,"day_low":575.11,"execution_condition_ko":"577.16~578.37달러 지지 시험과 종가 회복을 추적한다. 1차 지지가 무너지면 565.60~568.43달러에서 새 지지 형성만 관찰하며 자동 매수하지 않는다. / 587.56달러 위 정규장 안착은 추세 확인용이다. 595.15~596.92달러까지 7.59~9.36달러인 반면 577.16달러까지 하방 거리는 10.40달러이므로 돌파를 추격하지 않는다.","risk_condition_ko":"565.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"NEE","display_name":"NEE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":87.055,"market_data_asof":"2026-12-07T15:59:00-05:00","market_data_clock_status":null,"session_vwap":87.01876436742248,"relative_volume":0.45871178499824344,"spread_bps":6.8957591081487495,"day_high":87.655,"day_low":86.64,"execution_condition_ko":"85.71~85.73달러 시험 당일 85.73달러 이상 종가 회복과 다음 정규장 재시험을 확인한다. 회복에 실패하면 84.80달러는 관찰만 한다. / 87.85~88.58달러는 중간 저항이다. 89.38달러 초과 종가와 직전 20거래일 평균 초과 거래량, 다음 정규장 지지 확인이 필요하다. 그 위의 근거 있는 목표가 없으면 매수하지 않는다.","risk_condition_ko":"82.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T15:59:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T16:01:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMT","display_name":"AMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":188.84,"market_data_asof":"2026-12-07T20:59:56+00:00","market_data_clock_status":null,"session_vwap":189.88461827173816,"relative_volume":0.3859458913854048,"spread_bps":713.7997802082781,"day_high":192.32,"day_low":187.9059,"execution_condition_ko":"184.10~184.86달러 눌림 시험과 같은 정규장의 종가 회복을 우선 감시한다. 실패하면 180.00~181.19달러 지지를 관찰하되 자동 진입하지 않는다. / 187.97달러는 직전 고가다. 193.74달러 초과 종가와 최근 정규장 같은 시간대 대비 거래량 확대가 확인되면 별도로 재평가한다. 196.00~197.01달러는 다음 저항 후보이며 현재 매수 대안이나 익절 주문가가 아니다.","risk_condition_ko":"178.21 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:59:56+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:01:56+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":352.2,"market_data_asof":"2026-12-07T20:59:56+00:00","market_data_clock_status":null,"session_vwap":354.9615543212872,"relative_volume":0.4789473825965177,"spread_bps":883.9124626423716,"day_high":359.96,"day_low":350.6683,"execution_condition_ko":"350.50~352.97달러 시험, 같은 정규장 352.97달러 위 종가, 바로 다음 정규장의 352.97달러 지지와 순손익비를 순서대로 확인한다. / 360.00~363.36달러 저항에서 363.36달러 위 종가와 거래 참여 개선을 관찰한다. 별도의 매수 조건은 아니다.","risk_condition_ko":"350.5 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-07T20:59:56+00:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-07T21:01:56+00:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-04T23:10:54.958444+09:00",
  "as_of": "2026-12-03T20:55:00+00:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/us/report/latest.html"
}
```
