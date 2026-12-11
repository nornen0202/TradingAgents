# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-11T03:14:11.745258+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261211T095312_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-11T10:00:02.349939+09:00",
  "analysis_run_id": "20261211T061305_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-11T08:37:46.789690+09:00",
  "analysis_trade_date_oldest": "2026-12-10",
  "analysis_trade_date_latest": "2026-12-10",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-11T09:58:00+09:00",
  "market_data_latest_at": "2026-12-11T09:58:00+09:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-10T15:30:29.748332+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-10T15:30:29.748332+09:00",
    "run_started_at": "2026-12-10T15:27:23.484617+09:00",
    "run_finished_at": "2026-12-10T15:30:50.928663+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 8126270,
    "total_unrealized_pnl_krw": -6817966,
    "settled_cash_krw": 1019192,
    "available_cash_krw": 1019192,
    "buying_power_krw": 1019192,
    "total_equity_krw": 9145462
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1268000,
      "market_value_krw": 2536000,
      "unrealized_pnl_krw": -2899000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 186900,
      "market_value_krw": 1869000,
      "unrealized_pnl_krw": -1454851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 302500,
      "market_value_krw": 1512500,
      "unrealized_pnl_krw": -562143
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 153500,
      "market_value_krw": 614000,
      "unrealized_pnl_krw": -361000
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 533000,
      "market_value_krw": 533000,
      "unrealized_pnl_krw": -620000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15840,
      "market_value_krw": 285120,
      "unrealized_pnl_krw": -283195
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 170400,
      "market_value_krw": 170400,
      "unrealized_pnl_krw": -203767
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 164500,
      "market_value_krw": 164500,
      "unrealized_pnl_krw": -117834
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 54100,
      "market_value_krw": 162300,
      "unrealized_pnl_krw": -137700
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 49200,
      "market_value_krw": 98400,
      "unrealized_pnl_krw": -19800
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 90000,
      "market_value_krw": 90000,
      "unrealized_pnl_krw": -82300
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 49950,
      "market_value_krw": 49950,
      "unrealized_pnl_krw": -62981
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 41100,
      "market_value_krw": 41100,
      "unrealized_pnl_krw": -13400
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1191000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":1185775.2978031496,"relative_volume":1.2373583367991243,"spread_bps":8.392782207301721,"day_high":1198000.0,"day_low":1175000.0,"execution_condition_ko":"위험 대응 조건: 1,185,000 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,185,000 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":178700.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":177978.34866331244,"relative_volume":1.5046038978304443,"spread_bps":5.5975370836831795,"day_high":179300.0,"day_low":177000.0,"execution_condition_ko":"위험 대응 조건: 180,300 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"180,300 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":146700.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":144332.92675608365,"relative_volume":1.5253099228204525,"spread_bps":6.814310051107325,"day_high":147000.0,"day_low":142100.0,"execution_condition_ko":"위험 대응 조건: 146,800 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"146,800 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":83000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":83021.1377025129,"relative_volume":2.1807598146176916,"spread_bps":12.055455093429776,"day_high":85500.0,"day_low":81800.0,"execution_condition_ko":"위험 대응 조건: 88,100 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"88,100 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":39900.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":39342.43750439182,"relative_volume":0.825531248311242,"spread_bps":12.539184952978058,"day_high":40200.0,"day_low":38500.0,"execution_condition_ko":"위험 대응 조건: 39,350 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"39,350 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":46050.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":45582.270811380404,"relative_volume":1.5750968459104908,"spread_bps":10.863661053775122,"day_high":46400.0,"day_low":45150.0,"execution_condition_ko":"46,050~46,900원 눌림 시험, 하락 거래량 감소와 반등 거래량 증가, 46,900원 초과 종가, 바로 다음 거래일 지지 재시험을 순서대로 확인한다. / 첫 저항 50,802원과 최근 고점 저항대 51,500~52,500원을 관찰한다. 52,500원 초과 종가와 다음 거래일 지지는 재평가 신호일 뿐 매수 신호가 아니다.","risk_condition_ko":"45,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":528000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":509132.78723964206,"relative_volume":1.7915673796825042,"spread_bps":18.95734597156398,"day_high":528000.0,"day_low":491500.0,"execution_condition_ko":"501,000~506,000원 시험, 506,000원 초과 종가, 다음 실제 거래일 재시험 지지와 최신 정규장 호가를 순서대로 확인한다. / 543,000~546,000원 고점대 돌파 유지는 추세 관찰용이다. 후속 저항은 566,000원, 592,000원, 615,000~619,000원이다.","risk_condition_ko":"501,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":292000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":285542.083555872,"relative_volume":1.4909712920089038,"spread_bps":17.10863986313088,"day_high":293500.0,"day_low":278500.0,"execution_condition_ko":"같은 실제 정규장에서 291,450~296,495원 시험, 직전 실제 정규장 대비 거래량 증가, 296,495원 초과 종가를 관찰한다. 직후 실제 정규장의 지지 재확인과 첫 저항까지의 비용 차감 후 손익비는 별도로 점검한다. / 315,000원 돌파·유지는 반등 강도 관찰용이다. 330,000~333,000원은 다음 저항대, 354,630원은 중기 추세 재평가선이며 어느 것도 독립 매수 조건이 아니다.","risk_condition_ko":"281,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":160400.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":159602.027293551,"relative_volume":1.4982770413656927,"spread_bps":6.232471174820816,"day_high":160600.0,"day_low":158600.0,"execution_condition_ko":"167,700원 초과 정규장 종가와 다음 확인된 거래일 유지 여부는 반등 관찰용이다. 158,900~160,800원 지지 구간의 상단 종가 회복도 매수 신호가 아니다. / 12월 11일 06:32 한국시간 조회의 마지막 기록은 12월 10일 20:00 야간 자료로, 164,500원과 표시 거래량 0주로는 당일 정규장 가격이나 유동성을 확인할 수 없다. 거래 달력과 실제 세션, 신선한 호가를 별도로 확인한다.","risk_condition_ko":"158,900 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":50500.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":50460.971471055025,"relative_volume":1.4232759711731218,"spread_bps":19.821605550049554,"day_high":51800.0,"day_low":49700.0,"execution_condition_ko":"51,500~51,800원에서 실제 반등 후 다음 거래일에도 지지가 유지되는지 본다. 구간 접촉은 매수 신호가 아니다. / 55,200원 초과 종가 뒤 다음 실제 거래일의 지지 또는 재돌파와 거래 참여를 본다. 56,600원과 58,300원은 저항 참고값이며 자동 익절가는 아니다.","risk_condition_ko":"50,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":16000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":15725.025024353743,"relative_volume":1.102143513511942,"spread_bps":6.251953735542356,"day_high":16070.0,"day_low":15360.0,"execution_condition_ko":"정규장에서 16,110원 상회 후 되밀림을 버티면 단기 반등 신호로만 본다. / 최근 20거래일 평균 대비 거래량이 늘어난 16,810원 초과 종가와 다음 실제 거래일의 16,740~16,810원 지지를 확인한다. 둘 다 매수 승인 조건은 아니다.","risk_condition_ko":"15,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":156800.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":157008.34289401045,"relative_volume":3.937552725040947,"spread_bps":6.37551801083838,"day_high":162400.0,"day_low":156000.0,"execution_condition_ko":"178,800원 초과 종가와 다음 실제 거래일 지지는 반등 관찰 신호일 뿐이다. 183,200~189,100원 저항 앞에서는 추격하지 않는다. / 갱신된 50일선(2026-12-10 기준 191,586원) 초과 종가와 다음 실제 거래일의 지지, 업종 대비 상대강도 회복, 회사 자료로 확인된 발주·납품과 현금 전환 개선, 비용 차감 후 보상 대비 위험 개선을 함께 확인할 때만 신규 배정을 재검토한다.","risk_condition_ko":"165,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":49250.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":48229.925248270105,"relative_volume":1.0901934858174938,"spread_bps":10.15744032503809,"day_high":49350.0,"day_low":47400.0,"execution_condition_ko":"51,200~51,400원 저항을 관찰한다. 51,400원 초과 정규장 종가와 다음 정규 거래일 지지 확인 시 계약 근거와 54,180원까지의 비용 후 손익비를 다시 계산한다. 54,180원 또는 55,300~55,900원까지 갭 상승하면 추격하지 않는다. / 49,050~49,150원 지지와 47,449~47,700원 방어 구간을 순서대로 확인한다. 확인된 하방 신호는 신규 매수 검토보다 보유 위험 관리에 먼저 반영한다.","risk_condition_ko":"47,700 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":66700.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":66256.29119747323,"relative_volume":1.3835421808234698,"spread_bps":15.003750937734434,"day_high":66900.0,"day_low":65000.0,"execution_condition_ko":"확인된 정규장에서 65,400~66,300원 시험, 같은 세션 66,300원 초과 종가, 직후 정규장 재시험과 재회복을 순서대로 확인한다. / 지지 실패 시 62,400~63,150원과 12월 10일 기준 50일선 58,282원을 점검한다. 자동 재진입은 하지 않는다.","risk_condition_ko":"65,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"207940.KS","display_name":"207940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1468000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":1466874.3053593293,"relative_volume":1.2526145921913816,"spread_bps":6.809669731018045,"day_high":1478000.0,"day_low":1452000.0,"execution_condition_ko":"정규장 1,442,000~1,448,000원 시험, 같은 세션의 1,448,000원 초과 종가, 바로 다음 실제 정규장의 지지 재시험을 순서대로 확인한다. / 1,478,000원과 1,487,000~1,500,000원 매물대를 관찰한다. 1,500,000원 초과 종가와 다음 세션 지지 및 거래 개선은 별도 돌파 전략의 재평가 신호일 뿐 이번 매수의 대체 조건이 아니다.","risk_condition_ko":"1,391,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":143800.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":143098.60174533914,"relative_volume":0.4728024775656492,"spread_bps":6.9516857838025725,"day_high":144300.0,"day_low":142200.0,"execution_condition_ko":"139,400~141,752원 구간 시험 후 141,752원 초과 종가와 바로 다음 정규장의 실제 지지 재시험을 관찰한다. 재시험이 확인돼도 비용 반영 후 손익비가 부족하면 현금을 유지한다. / 147,500원 회복은 1차 관찰 신호다. 151,086~152,800원 저항대의 거래 증가 동반 돌파와 지지 재시험은 별도 재평가 신호이며 이번 계획의 대체 매수 조건이 아니다.","risk_condition_ko":"139,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":32050.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":31635.37592962892,"relative_volume":2.170474244583539,"spread_bps":15.58846453624318,"day_high":32200.0,"day_low":31000.0,"execution_condition_ko":"12월 11일부터 확인 가능한 정규장 일봉에서 30,950~31,000원 눌림과 같은 날 31,000원 초과 종가를 본다. 다음 실제 거래일 재지지가 확인돼도 31,150원을 넘거나 비용 반영 후 보상이 부족하면 매수하지 않는다. / 32,400원 초과 종가와 다음 거래일 지지는 별도로 관찰한다. 32,547~32,950원 후속 저항이 가까워 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"30,550 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"004310.KS","display_name":"004310","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":8030.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":8430.735664389354,"relative_volume":13.950465115727276,"spread_bps":12.461059190031154,"day_high":8860.0,"day_low":7910.0,"execution_condition_ko":"8,050~8,180원 재시험 뒤 직전 정규장보다 거래량이 늘어난 8,380원 초과 종가와 다음 실제 거래일의 유지 여부를 확인한다. / 8,800원·8,970원 저항 반응을 관찰한다. 8,970원 돌파 후 지지는 출시·공급 진전과 함께 증액 재심사 근거로만 쓴다. 8,050원 이탈 시 7,770~7,790원은 반응만 관찰한다.","risk_condition_ko":"8,050 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034730.KS","display_name":"034730","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":583000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":578238.1158743916,"relative_volume":1.7631818756506985,"spread_bps":17.167381974248926,"day_high":589000.0,"day_low":570000.0,"execution_condition_ko":"582,000~595,000원 눌림 후 595,000원 초과 종가와 다음 실제 거래일 지지를 확인한다. 회복은 손익비 재검토 신호이며, 595,000원과 같은 가격은 조건 충족이 아니다. / 613,000~619,000원 저항대 상단 돌파 후 다음 거래일 지지 여부를 확인한다. 619,000원 돌파는 독립 매수 신호가 아니다.","risk_condition_ko":"582,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":393500.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":383438.238887993,"relative_volume":3.75367655884606,"spread_bps":12.698412698412698,"day_high":396000.0,"day_low":368000.0,"execution_condition_ko":"2026-12-18까지 확인된 각 거래일 종가에 재검토한다. 주문 전 한국거래소 정규장과 개장 시각, 완료된 일봉·거래량, 최신 정규장 호가, 수정주가 기준선의 실제 주문가격 환산을 확인한다. / 390,000~391,000원과 403,000~404,000원은 저항 구간으로만 추적한다. 첫 저항에서 반등이 꺾이면 원거리 목표가 도달을 전제로 비중을 늘리지 않는다.","risk_condition_ko":"371,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":220500.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":220528.0830827247,"relative_volume":1.1973090158017703,"spread_bps":22.650056625141563,"day_high":222000.0,"day_low":217500.0,"execution_condition_ko":"같은 정규장에서 217,500~218,000원을 시험한 뒤 직전 거래일보다 많은 거래량으로 218,000원 초과 종가를 기록하고, 다음 실제 거래일 신선한 정규장 시세로 218,000원 초과~218,500원 이하 지지가 유지되는지 관찰한다. 충족돼도 주문으로 전환하지 않는다. / 223,000원 초과 종가와 이후 지지, 코스피 대비 상대강도 및 종목 외국인 순매수의 지속 여부를 확인한다. 12월 9일 종목 순매수는 하루치이고 이후 시장 전체 수급은 이 종목 수급을 입증하지 않는다. 뉴스 논조도 실제 포지션의 증거가 아니다.","risk_condition_ko":"213,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6490.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":6427.79783454197,"relative_volume":0.3900050528144587,"spread_bps":15.420200462606013,"day_high":6530.0,"day_low":6320.0,"execution_condition_ko":"6,350~6,400원 지지 시험, 직전 완료 정규장 대비 거래량 증가, 6,400원 초과 종가, 다음 실제 거래일 재시험을 함께 관찰한다. 낮은 기준에서 하루 거래량이 늘어나는 것만으로는 부족하다. 여러 정규장의 지지 유지와 실제 호가·체결 여건 개선을 확인한다. / 6,680~6,740원 저항대에서는 6,740원 초과 종가, 거래량 증가, 다음 실제 거래일 지지를 관찰한다. 7,040원까지 300원으로 최근 평균 실제 변동폭보다 짧으므로 별도 추격 매수 조건으로 쓰지 않는다.","risk_condition_ko":"6,290 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"067290.KQ","display_name":"067290","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2400.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":2365.42514782189,"relative_volume":3.219643568594223,"spread_bps":20.855057351407716,"day_high":2437.0,"day_low":2335.0,"execution_condition_ko":"2,440~2,465원 정규장 재시험, 거래량이 뒷받침하는 2,465원 초과 종가, 다음 실제 정규장의 지지 및 체결 여건을 순서대로 확인한다. 이는 관찰 기준이지 매수 승인이 아니다. / 2,690원 돌파 후 지지가 확인되면 별도로 재평가한다. 기존 관찰 절차를 대체하는 진입 신호는 아니다.","risk_condition_ko":"2,381 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":13330.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":13583.875801223627,"relative_volume":0.8335397089295288,"spread_bps":7.5046904315197,"day_high":14010.0,"day_low":13110.0,"execution_condition_ko":"13960~14000원 돌파 구간과 14280~14560원 첫 저항대 사이의 비용 차감 후 손익비를 우선 본다. 상단 저항 15190~15690원은 참고 구간이지 목표가가 아니다. 하방은 13310~13400원, 13000원, 12270원 순으로 점검한다. / 판단 시각은 2026-12-11 서울 시각 08:34:31이다. 08:21:30 조회 화면의 13800원은 전일 20:00 기준이며 판단일 시세가 아니다. 판단일 정규장 일정·체결·호가·거래량은 미확인이다. 실행 전 정규장 여부와 수정 일봉·실제 호가의 가격 기준을 확인한다.","risk_condition_ko":"13,310 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"048770.KQ","display_name":"048770","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":4195.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":4132.706502947825,"relative_volume":0.7790136319139787,"spread_bps":11.926058437686343,"day_high":4235.0,"day_low":4065.0,"execution_condition_ko":"4,350원 회복 후 4,420원 초과 종가를 확인하고 다음 정규장에서 지지 또는 재돌파 여부와 비용 차감 후 손익비를 재평가한다. 자동 매수하지 않는다. / 4,105~4,135원 지지 반응을 확인한다. 4,105원 미만 종가가 나오면 3,820~3,940원은 하방 관찰에만 사용한다.","risk_condition_ko":"4,105 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1258000.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":1245345.9518866772,"relative_volume":1.3214317924796348,"spread_bps":7.952286282306163,"day_high":1265000.0,"day_low":1223000.0,"execution_condition_ko":"위험 대응 조건: 1,188,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,188,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"086790.KS","display_name":"086790","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":120700.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":121362.12390134,"relative_volume":1.3775570810750444,"spread_bps":8.288437629506838,"day_high":123700.0,"day_low":119400.0,"execution_condition_ko":"위험 대응 조건: 121,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"121,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":88600.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":87408.23318427427,"relative_volume":0.7118447314684899,"spread_bps":11.29305477131564,"day_high":88700.0,"day_low":86500.0,"execution_condition_ko":"위험 대응 조건: 88,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"88,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2385.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":2392.9852470503115,"relative_volume":2.5430122078833906,"spread_bps":20.986358866736623,"day_high":2450.0,"day_low":2350.0,"execution_condition_ko":"위험 대응 조건: 2,455 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"2,455 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010170.KQ","display_name":"010170","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":16040.0,"market_data_asof":"2026-12-11T09:58:00+09:00","market_data_clock_status":null,"session_vwap":15864.714458939186,"relative_volume":3.4849228481028693,"spread_bps":6.236357966947303,"day_high":16290.0,"day_low":15600.0,"execution_condition_ko":"위험 대응 조건: 15,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"15,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-11T09:58:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-11T10:00:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-10T14:56:47.789699+09:00",
  "as_of": "2026-12-10T14:37:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
