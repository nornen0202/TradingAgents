# TradingAgents US 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-09T14:08:41.129797+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/us/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261209T180043_local-scheduler-us-full",
  "producer_finished_at": "2026-12-09T20:16:41.776664+09:00",
  "analysis_run_id": "20261209T180043_local-scheduler-us-full",
  "analysis_completed_at": "2026-12-09T19:56:56.048160+09:00",
  "analysis_trade_date_oldest": "2026-12-08",
  "analysis_trade_date_latest": "2026-12-08",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-08T04:10:00-05:00",
  "market_data_latest_at": "2026-12-09T05:30:00-05:00",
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
{"ticker":"NVDA","display_name":"NVIDIA","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":128.85,"market_data_asof":"2026-12-09T04:30:00-05:00","market_data_clock_status":null,"session_vwap":128.78037979574228,"relative_volume":0.1646252669511314,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"판단 기준은 2026-12-09 미국 동부시간 04:41:23이다. 제공된 마지막 완료 일봉은 12월 8일 종가 $129.86이다. 12월 9일 04:30에 보고된 $128.85는 127초 지연된 장전 가격으로, 거래일 일정·정규장 상태·거래 정지 여부·체결 가능 호가 또는 가격 조건 충족을 확인해 주지 않는다. / $132.46–$132.93 구간을 관찰한다. 완료된 정규장 종가가 $132.93을 엄격히 웃돌고 다음으로 확인된 정규장에서 그 위를 지키거나 다시 웃돌면, 1차 공시에서 중대한 회계 불확실성이 해소된 경우에만 첫 매수를 재심사한다. 가격 회복만으로는 매수하지 않는다.","risk_condition_ko":"126.54 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AVGO","display_name":"Broadcom","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":306.288,"market_data_asof":"2026-12-09T04:00:00-05:00","market_data_clock_status":null,"session_vwap":307.88932434742264,"relative_volume":0.05477808713463096,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"315.10달러와 317.18달러 회복은 초기 반등 관찰 신호일 뿐 매수 조건은 아니다. 회사 전망이 확인된 뒤 321.12달러 초과 종가와 다음 정규장 재시험을 확인한다. / 328.92~329.82달러는 첫 저항대이며 자동 익절 구간은 아니다. 335.80달러와 366.21달러는 각각 중기와 장기 추세 회복 기준이다.","risk_condition_ko":"305.55 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GOOGL","display_name":"Alphabet","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":282.6,"market_data_asof":"2026-12-09T04:15:00-05:00","market_data_clock_status":null,"session_vwap":282.6392932471215,"relative_volume":0.07939751940060515,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"283.12~283.87달러 회복, 286.53달러 유지, 상대강도지수 50 회복은 초기 개선 신호이며 단독 매수 조건이 아니다. / 290.39~291.92달러 돌파 구간 위 첫 저항은 299.75~301.45달러다. 308.84달러와 335.08달러는 중장기 추세 점검 기준이지 당일 목표가가 아니다.","risk_condition_ko":"281.5 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LLY","display_name":"Eli Lilly","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1431.13,"market_data_asof":"2026-12-09T04:25:00-05:00","market_data_clock_status":null,"session_vwap":1425.6779469825156,"relative_volume":0.011998813823273823,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$1,408–1,410 회복은 관찰만 한다. $1,390–1,397 시험과 당일 $1,397 초과 정규장 마감, 다음 실제 정규장 재시험 지지가 모두 충족돼야 스타터를 검토한다. / $1,436.99–1,451.26 저항 소화, $1,460.40 상회 후 지지, $1,475.25 전고점 반응을 관찰한다. $1,460.40에서 전고점까지 $14.85는 일봉 평균진폭 $40.24보다 짧아 돌파를 추격하지 않는다.","risk_condition_ko":"1,372.74 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:25:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"SGOV","display_name":"iShares 0-3 Month Treasury Bond ETF","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":100.4981,"market_data_asof":"2026-12-09T04:45:00-05:00","market_data_clock_status":null,"session_vwap":100.49531504617056,"relative_volume":0.18178117838636332,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 9일 이후 적격 정규장 종가와 바로 다음 실제 정규장의 최신 매도호가 및 매수 지정가가 모두 $100.47 초과~$100.49 이하인지 확인한다. / $100.51~$100.52 회복, 거래 참여 개선, 이후 $100.57 접근은 추세 관찰용이며 별도 매수·익절 신호가 아니다.","risk_condition_ko":"100.47 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:45:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:48:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RSP","display_name":"RSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":217.915,"market_data_asof":"2026-12-09T04:00:00-05:00","market_data_clock_status":null,"session_vwap":217.63333333333333,"relative_volume":0.00011832749883857744,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 8일 완료 일봉을 기준으로 삼는다. 실제 거래일·정규장 거래 가능 상태와 신선한 가격을 확인한 뒤 $221.56 돌파, 다음 거래일 되돌림, $222.00 이하의 체결 가능 가격과 비용 차감 후 손익비를 차례로 확인한다. / 운용사 최신 편입 종목·업종 비중과 보수, 같은 시점의 시장가격·순자산가치, 순설정·환매, 동일가중 기준지수 대비 총수익 추적 품질을 확인한다. 보도 논조나 순자산 변화만으로 자금 유입을 추정하지 않는다.","risk_condition_ko":"215.58 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GEV","display_name":"GE Vernova","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":726.3,"market_data_asof":"2026-12-08T04:10:00-05:00","market_data_clock_status":null,"session_vwap":730.2970960536113,"relative_volume":0.02105863541019279,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"755.37~769.40달러 회복, 거래량을 동반한 769.40달러 초과 마감, 바로 다음 정규장 되돌림 방어를 순서대로 확인한다. 상대강도지수 50 회복은 보강 신호일 뿐 필수 조건은 아니다. / 716.38~719.62달러 지지대를 관찰한다. 이탈 시 691.72달러와 671.79달러는 하단 참고점일 뿐 추가 매수나 손절 연기 기준이 아니다.","risk_condition_ko":"716.38 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ETN","display_name":"Eaton","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":325.4222,"market_data_asof":"2026-12-09T04:05:00-05:00","market_data_clock_status":null,"session_vwap":325.4530698659139,"relative_volume":0.010001321178878165,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"320.09달러 종가 지지 유지, 331.96달러 회복, 직전 20개 완료 세션 평균을 넘는 정규장 거래량을 동반한 337.22달러 초과 종가, 바로 다음 정규장의 재시험 방어를 순서대로 관찰한다. / 349.96달러 첫 저항을 소화한 뒤 새 지지가 형성되거나, 더 유리한 가격과 근거 있는 무효화선이 생기면 별도 진입 구도로 재검토한다. 356.00~362.95달러는 후속 저항이며, 372.90달러와 392.62달러는 중장기 추세 참고선이다.","risk_condition_ko":"320.09 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GLDM","display_name":"SPDR Gold MiniShares Trust","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":74.711,"market_data_asof":"2026-12-08T04:10:00-05:00","market_data_clock_status":null,"session_vwap":74.37555263472338,"relative_volume":0.05846444640509169,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"완료된 정규장 종가가 74.93~75.15달러 저항대 상단을 엄격히 넘으면 다음 확인된 거래일에 75.15달러가 지지되는지 또는 재돌파되는지 본다. 거래 참여 개선은 참고 신호이며 매수 승인이 아니다. / 76.89~77.21달러 저항대를 통과하고 갱신된 50일선 위 정규장 종가와 다음 거래일 지지가 확인되면 재평가한다. 78.18달러는 2026-12-08 기준 50일선이며, 86.02달러는 200일선 참고값이지 목표가가 아니다. 새 상단 목표와 무효화선으로 비용 반영 손익비가 2대 1 이상인지 확인한다.","risk_condition_ko":"73.4 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T04:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T04:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AMZN","display_name":"Amazon","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":257.25,"market_data_asof":"2026-12-09T04:00:00-05:00","market_data_clock_status":null,"session_vwap":257.55771850268115,"relative_volume":0.026725495781977904,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"정규장 저가가 255.66~256.23달러이고 같은 날 종가가 256.23달러를 엄격히 웃돈 뒤, 다음 실제 거래일에 256.23달러 초과 256.90달러 이하에서 지지가 유지되는지 확인한다. / 267.00달러를 엄격히 웃도는 종가에 거래 참여 확대와 다음 거래일 지지가 동반되면 272.63~275.34달러까지의 여유를 검토한다. 별도 돌파 검토일 뿐 이 계획의 매수 신호는 아니다.","risk_condition_ko":"252.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"TSM","display_name":"Taiwan Semiconductor Manufacturing","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":337.02,"market_data_asof":"2026-12-09T04:45:00-05:00","market_data_clock_status":null,"session_vwap":338.983799572614,"relative_volume":0.16851104077190993,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"337.42~337.67달러 지지 회복과 347.65달러 재돌파는 관찰 신호일 뿐 매수 허가가 아니다. / 354.36달러를 초과하는 거래량 동반 종가와 다음 실제 거래일의 재시험을 확인한다. 12월 9일 04:58:34 미국 동부시간 기준 계획은 만료 전이지만 거래소 일정, 신선한 정규장 시세 및 진입 조건 충족은 확인되지 않았다. 12월 16일 18:00 미국 동부시간까지 조건을 확인하고 정규장에서 집행하지 못하면 만료 처리하고 새 일봉으로 재평가한다. 만료 시각은 폐장이나 최초 진입 시각이 아니다.","risk_condition_ko":"336.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:45:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:48:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"AAPL","display_name":"Apple","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":352.92,"market_data_asof":"2026-12-09T04:00:00-05:00","market_data_clock_status":null,"session_vwap":352.5237634053007,"relative_volume":0.020550752222568597,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"354.70달러 회복은 12월 8일 고점 회복일 뿐이다. 거래량을 동반한 360.83달러 초과 종가와 다음 정규장 재시험·재돌파를 구분해 추적한다. / 348.16–350.54달러에서 하락이 멈추고 350.54달러를 회복하는지 관찰한다. 별도 매수 신호는 아니며 348.16달러 이탈 시 343.72–345.01달러 지지 구간을 먼저 본다.","risk_condition_ko":"343.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MPWR","display_name":"Monolithic Power Systems","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1280.0,"market_data_asof":"2026-12-09T04:15:00-05:00","market_data_clock_status":null,"session_vwap":1277.0069605568447,"relative_volume":0.009520904283425337,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"1283.30~1290.00달러 회복은 지지 관찰 신호일 뿐 매수 조건이 아니다. 하단 이탈 후 1174.00~1196.20달러는 하방 관찰 구간이지 감축을 미룰 근거가 아니다. / 1337.80달러 초과 종가와 직전 완료 거래일 대비 정규장 거래량 증가를 확인한 뒤, 바로 다음 거래일에만 1335.96~1337.80달러 재시험을 평가한다. 비교 기준일 거래량이 낮았다면 소폭 증가를 강한 매수 참여로 해석하지 않는다.","risk_condition_ko":"1,283.3 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"DELL","display_name":"Dell Technologies","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":333.4,"market_data_asof":"2026-12-09T04:00:00-05:00","market_data_clock_status":null,"session_vwap":334.43719225101535,"relative_volume":0.05368002180771385,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"331.12~331.50달러 지지 후보를 관찰한다. 331.12달러 이탈 후 회복하지 못하면 318.88~320.39달러 구간을 점검한다. / 345.28달러 회복은 초기 반등 신호일 뿐이다. 200일선 359.34달러를 포함한 355.17~362.17달러 저항대 상단을 정규장 종가로 넘어야 다음 거래일 재시험을 평가한다.","risk_condition_ko":"318.88 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"V","display_name":"V","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":437.03,"market_data_asof":"2026-12-09T05:20:00-05:00","market_data_clock_status":null,"session_vwap":437.1123872026251,"relative_volume":0.0038249656384280774,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"실제 거래 일정과 V의 거래 가능 상태를 확인한다. 거래량을 동반한 441.41달러 초과 종가 또는 눌림 구간 시험 후 432.24달러 초과 종가가 나오면 직후 거래일 지지와 비용 차감 후 손익비를 재심사한다. / 영국 조사 원문과 조치 범위, V의 실적·전망 원문, 국경 간 결제량, 인센티브 차감 후 순매출과 시장 추정치 변화를 확인한다. 연준 결정과 소비·금리·달러 방향은 미확인이다.","risk_condition_ko":"429.02 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"PG","display_name":"PG","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":176.7852,"market_data_asof":"2026-12-09T05:00:00-05:00","market_data_clock_status":null,"session_vwap":177.27795874049946,"relative_volume":0.0020565345508361888,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"정규장에서 $174.34–$175.13을 시험한 뒤 $175.13 초과로 마감하고 다음 거래일 재시험을 견디면 소액 진입을 검토한다. 재시험 뒤에도 신선한 정규장 가격은 $175.13을 엄격히 초과해야 한다. / $178.24 초과 일봉 마감 후 지지 전환과 같은 시간대 대비 정규장 거래 참여 개선을 관찰한다. $178.24 돌파와 지연 장전 고가 $178.90은 별도 매수 신호가 아니다.","risk_condition_ko":"174.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"IBM","display_name":"IBM","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":284.67,"market_data_asof":"2026-12-09T04:45:00-05:00","market_data_clock_status":null,"session_vwap":284.5752832438879,"relative_volume":0.049877476551386656,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"280.51~281.00달러 정규장 재시험, 거래량이 뒷받침하는 281.00달러 초과 정규장 종가, 다음 실제 정규장 지지 확인 / 286.91달러 전일 고가와 290.38~293.14달러 저항 반응은 관찰하되 추격 매수 신호로 쓰지 않는다.","risk_condition_ko":"280.51 이하 하락, 종가 확인 후 (거래량 조건 없음.) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:45:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:48:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"KO","display_name":"KO","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":97.3672,"market_data_asof":"2026-12-09T05:15:00-05:00","market_data_clock_status":null,"session_vwap":97.25435224960434,"relative_volume":0.017606021828685647,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"95.66~95.90달러 시험, 같은 정규장 종가 95.90달러 초과, 다음 확인된 정규장에서 재시험 후 95.90달러 초과를 순서대로 확인한다. / 97.76~98.23달러 구간 돌파, 거래량 확대와 98.23달러 지지 여부는 관찰만 한다. 99.15~100.00달러 저항은 손익비 평가용이며 자동 매수·익절 신호가 아니다.","risk_condition_ko":"93.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:15:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:18:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"GE","display_name":"GE","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":333.01,"market_data_asof":"2026-12-08T04:30:00-05:00","market_data_clock_status":null,"session_vwap":333.5925925925926,"relative_volume":0.00210108934902407,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"매수 후보: 실제 정규장 저가가 323.95~326.47달러에 들어오고 같은 날 종가가 326.47달러를 엄격히 넘어야 한다. 바로 다음 실제 거래일 정규장에서 326.47달러를 재시험한 뒤 최신 가격이 다시 그 위에 있어야 하며, 그날 확인하지 못하면 해당 신호는 폐기한다. / 돌파 관찰: 341.35~343.59달러 저항대에서 343.59달러 초과 종가, 비교 가능한 정규장 거래량 개선, 후속 재시험 지지를 확인한다. 이는 눌림목 진입의 대체 신호가 아니며 346.90달러는 다음 저항 참고선이다.","risk_condition_ko":"323.95 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T04:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T04:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ABBV","display_name":"ABBV","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":291.82,"market_data_asof":"2026-12-09T05:10:00-05:00","market_data_clock_status":null,"session_vwap":291.26182760855477,"relative_volume":0.005642625165451406,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"292달러 회복과 294.50~295.50달러 접근은 관찰 신호일 뿐이다. 299.54~302.98달러 구간 안에서의 마감도 진입 신호가 아니다. 12월 8일 거래량 555만 주는 직전 20거래일 평균 547만 주보다 약 1.5% 많아 돌파 확인에 필요한 뚜렷한 증가로 보지 않는다. / 정규장 일정, 거래정지 여부, 시세 신선도와 유동성을 별도로 확인한다. 기업 뉴스 상세 사건 3건, 뉴스 기반 심리 기사 24건, 공시 접수 목록 7건, 상세 거시 보도 1건이 검토 범위다. 기사와 목표가 변경은 실수급 증거가 아니며, 포지셔닝과 연준 결정 및 주가 반응은 미확인이다.","risk_condition_ko":"287.11 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:10:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:13:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"ANET","display_name":"Arista Networks","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":189.98,"market_data_asof":"2026-12-08T05:40:00-05:00","market_data_clock_status":null,"session_vwap":191.0674690903136,"relative_volume":0.0295867882291975,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"188.73~190.20달러 눌림 시험, 190.20달러 초과 종가, 다음 거래 세션의 재시험과 거래량을 동반한 회복을 순서대로 확인한다. 12월 8일 거래량은 전일보다 약 42% 늘었지만 12월 3일 반등 때보다 적어 추세 전환 근거로는 부족하다. / 198.62~201.15달러 저항 통과와 204.66달러 돌파 후 지지 전환을 관찰한다. 207.17달러까지 2.51달러에 불과하므로 이번 계획에서는 돌파 매수를 승인하지 않는다.","risk_condition_ko":"188.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T05:40:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T05:43:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"JNJ","display_name":"JNJ","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":269.3101,"market_data_asof":"2026-12-09T04:45:00-05:00","market_data_clock_status":null,"session_vwap":268.2216905901116,"relative_volume":0.0015563736694564293,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$271.12를 엄격히 웃도는 정규장 종가, 20거래일 평균을 웃도는 완결 거래량, 다음 실제 정규장의 돌파선 재시험을 확인한다. / $265.01~$266.49 첫 지지가 약해지면 $262.61~$263.37을 관찰한다. 어느 구간의 반등도 독립 매수 조건이 아니다.","risk_condition_ko":"262.61 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:45:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:48:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"RTX","display_name":"RTX","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":202.39,"market_data_asof":"2026-12-08T05:40:00-05:00","market_data_clock_status":null,"session_vwap":202.67093596059112,"relative_volume":0.009959614376978102,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"$201.34~$202.03 눌림을 시험한 일봉이 $202.03 초과로 마감한 뒤, 바로 다음 확인 거래일의 재시험과 지지 유지 여부를 본다. / $207.21~$209.77 저항대에서 $209.77 초과 마감에 거래량 증가와 후속 지지가 동반되는지 본다. 이 돌파는 이번 조건부 스타터의 대체 경로가 아니다.","risk_condition_ko":"201.34 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T05:40:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T05:43:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"LIN","display_name":"LIN","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":517.64,"market_data_asof":"2026-12-08T05:05:00-05:00","market_data_clock_status":null,"session_vwap":517.53125,"relative_volume":0.0018229624981045756,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"판단 시각은 2026년 12월 9일 05:29:49 미국 동부시간이며 조건부 계획은 만료되지 않았다. 확보된 장중 봉은 12월 8일 05:05 개장 전 자료로, 12월 9일 정규장 상태나 조건 충족을 보여주지 않는다. 주문 전 실제 정규장 여부, 거래정지, 최신 체결 가능 호가와 스프레드, 임박한 실적·공시 일정을 확인한다. / 532.31~532.90달러는 저항 관찰 구간이다. 532.90달러 돌파는 별도 재평가 신호일 뿐 추격 매수를 허용하지 않는다. 조건 미충족 시 신규 자금은 현금으로 두고, 시장 노출이 목적이라면 비용과 시장 하락 위험을 감안해 미국 광역 분산 상장지수펀드와 비교한다.","risk_condition_ko":"506.33 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T05:05:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T05:08:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"MA","display_name":"MA","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":677.02,"market_data_asof":"2026-12-08T05:20:00-05:00","market_data_clock_status":null,"session_vwap":676.088,"relative_volume":0.0009120457890077793,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"682.16달러 초과 종가와 20거래일 평균 초과 거래량을 확인한 뒤, 다음 정규장에서 681.99~682.16달러 재시험과 상단 재돌파가 순서대로 나오는지 확인한다. / 672.00달러 또는 665.73~668.83달러에서 하락이 멈추고 종가가 회복되는지 본다. 두 구간은 자동 매수 조건이 아니다.","risk_condition_ko":"665.73 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T05:20:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T05:23:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"COST","display_name":"Costco Wholesale","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1087.74,"market_data_asof":"2026-12-09T04:50:00-05:00","market_data_clock_status":null,"session_vwap":1087.52849002849,"relative_volume":0.005627285998217728,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"정규장 1,082~1,084달러 시험, 같은 날 1,088달러 초과 마감, 다음 실제 거래일 재시험 후 1,088달러 초과 호가를 순서대로 확인한다. 가격 요건을 충족해도 순손익비에 여유가 없으면 매수하지 않는다. / 1,095~1,101달러는 첫 저항이다. 1,118.45달러 초과 마감과 정규장 거래 참여 및 가격 유지 여부는 중기 추세 관찰용이며 이번 스타터의 대체 신호가 아니다.","risk_condition_ko":"1,082 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:50:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:53:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"WMT","display_name":"WMT","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":126.51,"market_data_asof":"2026-12-09T05:30:00-05:00","market_data_clock_status":null,"session_vwap":126.37761732851986,"relative_volume":0.008157739938166013,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"127.37달러 회복과 128.33~128.75달러 안착은 관찰 신호일 뿐 매수 조건이 아니다. 124.87~125.05달러 지지를 잃으면 123.03~123.27달러와 121.15달러를 차례로 점검한다. 하락 자체는 매수 신호가 아니다. / 공시 두 건은 접수 기록만 확인됐다. 원문에서 재무제표 통화·표시 단위·주식 기준과 미국예탁증서 적용 여부 및 해당 시 원주 환산비율을 확인하기 전에는 금액이나 주당순이익을 확정 비교하지 않는다. 공급업체 자료의 판단 시점 가용성과 다음 실적 일정은 미확인이다. 기준일과 추정치 구성이 불명확한 예상 주가수익비율 39.1배는 적정가 산정에서 제외한다.","risk_condition_ko":"124.87 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:30:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:33:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"HD","display_name":"HD","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":348.0,"market_data_asof":"2026-12-08T05:25:00-05:00","market_data_clock_status":null,"session_vwap":347.67391304347825,"relative_volume":0.0014959151065127923,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"HD 345.72~348.63달러 지지 구간을 관찰하고, 거래량이 개선된 352.20달러 초과 정규장 종가와 다음 실제 정규장 재시험을 확인한다. / 360.00~363.36달러로 바로 상승하면 추격하지 않는다. 363.36달러 돌파 후 지지 전환은 별도 재평가 사항이며 이번 계획의 대체 매수 신호가 아니다.","risk_condition_ko":"345.72 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-08T05:25:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-08T05:28:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"BRK-B","display_name":"BRK-B","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":577.31,"market_data_asof":"2026-12-09T05:00:00-05:00","market_data_clock_status":null,"session_vwap":576.8963414634146,"relative_volume":0.004986305955498544,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"573.72~575.44달러 시험 후 575.44달러 초과 종가와 실제 다음 거래일 지지 재시험을 확인한다. 회복하지 못하면 565.51~567.13달러에서의 지지 형성만 관찰한다. / 580.00달러 회복과 587.87달러 돌파 유지는 관찰용이다. 돌파선에서 다음 저항 593.90~596.92달러까지는 6.03~9.05달러로, 12월 8일 기준 평균 실제 변동폭 8.83달러 안팎에 불과해 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"565.51 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T05:00:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T05:03:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"META","display_name":"Meta Platforms","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":653.2012,"market_data_asof":"2026-12-09T04:55:00-05:00","market_data_clock_status":null,"session_vwap":653.1565558754253,"relative_volume":0.051908239705862134,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"확인된 정규장에서 650.60~655.20달러 구간을 방어한 뒤 658.54달러를 웃도는 정규장 종가와 다음 확인된 거래일의 지지를 관찰한다. / 거래량을 동반한 669.30달러 초과 종가와 다음 거래일 지지 전환을 관찰한다. 676.35~681.07달러까지 비용 차감 후 보상 여유가 부족하면 매수하지 않는다.","risk_condition_ko":"650.6 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":"2026-12-09T04:55:00-05:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":"2026-12-09T04:58:00-05:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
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
