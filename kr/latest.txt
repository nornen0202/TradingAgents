# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-09T03:27:21.881158+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261209T115016_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-09T11:51:22.537330+09:00",
  "analysis_run_id": "20261209T061220_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-09T08:22:22.252666+09:00",
  "analysis_trade_date_oldest": "2026-12-08",
  "analysis_trade_date_latest": "2026-12-08",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-09T11:50:00+09:00",
  "market_data_latest_at": "2026-12-09T11:50:00+09:00",
  "market_data_status": "MISSING"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-09T10:27:31.960196+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-09T10:27:31.960196+09:00",
    "run_started_at": "2026-12-09T10:27:03.986678+09:00",
    "run_finished_at": "2026-12-09T10:27:41.166856+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 7952090,
    "total_unrealized_pnl_krw": -6992146,
    "settled_cash_krw": 1019192,
    "available_cash_krw": 1019192,
    "buying_power_krw": 1019192,
    "total_equity_krw": 8971282
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1241000,
      "market_value_krw": 2482000,
      "unrealized_pnl_krw": -2953000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 182700,
      "market_value_krw": 1827000,
      "unrealized_pnl_krw": -1496851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 294000,
      "market_value_krw": 1470000,
      "unrealized_pnl_krw": -604643
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 151600,
      "market_value_krw": 606400,
      "unrealized_pnl_krw": -368600
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 515000,
      "market_value_krw": 515000,
      "unrealized_pnl_krw": -638000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15830,
      "market_value_krw": 284940,
      "unrealized_pnl_krw": -283375
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 174600,
      "market_value_krw": 174600,
      "unrealized_pnl_krw": -199567
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 164300,
      "market_value_krw": 164300,
      "unrealized_pnl_krw": -118034
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 52000,
      "market_value_krw": 156000,
      "unrealized_pnl_krw": -144000
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 47800,
      "market_value_krw": 95600,
      "unrealized_pnl_krw": -22600
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 86100,
      "market_value_krw": 86100,
      "unrealized_pnl_krw": -86200
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 50000,
      "market_value_krw": 50000,
      "unrealized_pnl_krw": -62931
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 40150,
      "market_value_krw": 40150,
      "unrealized_pnl_krw": -14350
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":40100.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":40223.23789783463,"relative_volume":0.6543269171671283,"spread_bps":12.461059190031154,"day_high":40750.0,"day_low":39800.0,"execution_condition_ko":"위험 대응 조건: 39,350 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"39,350 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1234000.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":1242525.5555474944,"relative_volume":0.584035503066876,"spread_bps":8.100445524503849,"day_high":1255000.0,"day_low":1232000.0,"execution_condition_ko":"위험 대응 조건: 1,185,000 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,185,000 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":86200.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":85981.35378075021,"relative_volume":0.6830413719391539,"spread_bps":11.607661056297156,"day_high":88700.0,"day_low":82200.0,"execution_condition_ko":"편입 시행 확인 후 78,500~79,500원 지지 테스트, 같은 정규장 82,615원 초과 종가, 직후 정규장의 회복선 지지를 순서대로 확인한다. / 85,700원은 12월 8일 고가다. 87,800~89,900원 저항대 돌파와 후속 지지, 93,100~95,200원 다음 저항, 12월 8일 기준 하락 중인 50일선 107,950원은 추세 관찰용이며 단독 매수 신호가 아니다.","risk_condition_ko":"78,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":48100.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":49815.855714678364,"relative_volume":6.570620761755468,"spread_bps":10.38961038961039,"day_high":52500.0,"day_low":47650.0,"execution_condition_ko":"45,650원 초과 정규장 종가와 직전 20거래일 평균 초과 거래량에 이어, 바로 다음 실제 정규장에서 45,400~45,800원 구간과 45,400원 지지를 확인한다. / 50,300원 초과 종가·거래량 증가·되돌림 지지는 관찰만 한다. 다음 저항 51,800원까지 돌파 기준 대비 여유가 약 3%로 추격하지 않는다.","risk_condition_ko":"43,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":164300.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":163372.63599643522,"relative_volume":0.6861557703893391,"spread_bps":6.08457560085184,"day_high":165300.0,"day_low":161000.0,"execution_condition_ko":"166,900~167,000원 구간 상단을 엄격히 초과하는 종가, 일 거래량 개선, 다음 실제 거래일의 지지 여부를 관찰한다. 매수 승인은 아니다. / 170,300~173,100원 저항 소화와 12월 8일 기준 50일선 175,818원 회복·유지 여부를 확인한다.","risk_condition_ko":"158,900 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":152100.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":151609.68598114635,"relative_volume":0.6378888663519626,"spread_bps":6.576783952647156,"day_high":154200.0,"day_low":147600.0,"execution_condition_ko":"154,000~156,000원 관찰대에서 156,000원 초과 종가, 직전 20개 완료 거래일 평균 초과 거래량, 다음 실제 정규장 재시험을 순서대로 확인한다. 모두 충족해도 손익비 재검토 신호일 뿐이다. / 161,400~166,070원 저항대를 거래량과 함께 소화하고 그 위에서 새 지지가 확인되면 새 체결가·지지·저항으로 별도 진입 계획을 평가한다. 173,900~174,900원은 이후 관찰할 직전 고점대로 자동 증액·이익 실현 기준이 아니다.","risk_condition_ko":"146,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":508000.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":516392.84750944073,"relative_volume":1.0348357783779747,"spread_bps":19.665683382497544,"day_high":529000.0,"day_low":507000.0,"execution_condition_ko":"546,000원 회복 후 566,000원 초과 종가와 최근 일봉 대비 거래량 개선을 확인한다. 다음 실제 거래일에 566,000원 지지 또는 재돌파를 확인하고, 가장 가까운 저항까지 비용 차감 후 보상이 갭을 반영한 위험의 최소 2배일 때만 신규 매수를 재심사한다. / 525,000~528,000원 지지가 약해지면 512,000원을 점검한다. 512,000원 이탈 후 487,000~509,000원은 새 지지 형성 여부를 볼 구간이며 자동 매수 구간이 아니다.","risk_condition_ko":"512,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15750.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":15876.136792710333,"relative_volume":0.5440234866607785,"spread_bps":6.34719136781974,"day_high":16030.0,"day_low":15720.0,"execution_condition_ko":"16,050원 초과 일봉 마감과 거래량 증가를 관찰한다. 단독 매수 신호는 아니다. / 16,740~16,920원 저항 상단인 16,920원을 거래량 증가와 함께 종가로 넘고, 다음 확인 가능한 정규장에서 지지 또는 재돌파가 확인되면 비용을 포함한 손익비를 다시 계산한다. 손익비와 현금 전환 근거가 함께 개선될 때만 매수를 재심사한다.","risk_condition_ko":"14,855 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":291500.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":289261.13881501183,"relative_volume":0.8100290561059506,"spread_bps":17.167381974248926,"day_high":294500.0,"day_low":281000.0,"execution_condition_ko":"하락 중인 50일선 294,240원 회복만으로 매수하지 않는다. 299,000~303,500원 저항대 상단을 최근 보통 수준보다 많은 거래량으로 종가에서 엄격히 넘어선 뒤, 다음 실제 거래일에 303,500원 지지 또는 재돌파를 확인한다. / 새 지지가 확인되면 첫 저항대 315,500~320,750원까지의 순보상과 갭·비용을 반영한 계획 위험을 다시 계산한다. 2배에 못 미치면 보류를 유지한다.","risk_condition_ko":"283,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":50000.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":49835.129047426155,"relative_volume":0.7857326801055224,"spread_bps":19.98001998001998,"day_high":50700.0,"day_low":48200.0,"execution_condition_ko":"거래량이 개선되며 일봉 종가가 51,200원을 엄격히 초과한 뒤 다음 정규장에서 해당 가격을 지지하는지 확인한다. 이는 재심사 조건이지 주문 승인이 아니다. / 54,700~55,900원 매물대 앞에서는 추격하지 않는다. 새로 확인된 지지와 수수료·호가 차이·체결 오차·갭 위험을 반영한 손익비 개선을 함께 검토한다.","risk_condition_ko":"47,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":182200.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":182768.6965885756,"relative_volume":0.7370889555879776,"spread_bps":5.486968449931413,"day_high":184200.0,"day_low":181300.0,"execution_condition_ko":"180,300~183,100원 지지 구간 위로 회복한 뒤 후속 저점이 높아지는지 확인한다. 지지 회복만으로 매수하지 않는다. / 193,700원 초과 종가와 거래량 개선이 동반되면 다음 실제 거래일의 지지와 202,000원까지의 비용 반영 보상/위험을 다시 계산한다.","risk_condition_ko":"180,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":52200.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":51979.55527143301,"relative_volume":1.042466773670484,"spread_bps":19.175455417066154,"day_high":53000.0,"day_low":51300.0,"execution_condition_ko":"정규장에서 51,800~52,449원 지지를 시험한 날, 거래량이 직전 거래일보다 증가하고 52,449원 초과로 마감하는지 본다. 다음 실제 정규장의 시초가 이후 재시험 체결가가 52,449원 초과 52,700원 이하인지 확인한다. 두 조건을 충족해도 주문 승인은 아니며, 상대강도와 비용·갭 반영 손익비가 개선된 경우에만 소규모 첫 분할을 다시 심사한다. / 55,200~56,600원 저항대, 58,300원 전고점, 60,379원 부근 50일선의 순차 회복을 관찰한다. 각 저항 돌파는 독립 매수 조건이 아니다.","risk_condition_ko":"50,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":174200.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":173398.28346934624,"relative_volume":1.0927078066875968,"spread_bps":5.742176284811944,"day_high":178100.0,"day_low":165100.0,"execution_condition_ko":"174,000원 초과 종가와 최근 정규 거래일 대비 거래 참여 개선, 다음 실제 정규 세션의 지지 또는 재돌파를 확인한다. 모두 재평가 신호이며 자동 매수 조건이 아니다. / 186,200~189,100원 저항 반응과 12월 8일 기준 194,478원인 50일선의 갱신값 회복·지지를 확인한다.","risk_condition_ko":"160,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"048770.KQ","display_name":"048770","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":4205.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":4194.286230030477,"relative_volume":1.009451395776871,"spread_bps":35.650623885918,"day_high":4300.0,"day_low":3995.0,"execution_condition_ko":"4185원 초과 정규장 종가와 거래량 개선, 다음 실제 정규장의 되돌림 지지·재상회를 확인한다. 첫 저항은 4265~4350원, 후속 저항은 4465~4665원이다. / 12월 16일 한국시간까지 재검토한다. 후속 공시에서 반복 발주, 재고·채권 회수, 단기 만기 일정·차입 약정·가용 한도를 우선 확인한다. 다음 실적 발표일은 미확인이다.","risk_condition_ko":"3,820 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":66300.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":67009.71913469746,"relative_volume":0.7576058355512756,"spread_bps":15.071590052750565,"day_high":69300.0,"day_low":65400.0,"execution_condition_ko":"65,100~66,100원 눌림 뒤 66,100원 초과 종가와 반등 거래량을 확인한다. 바로 다음 실제 정규장에서 66,100원 지지가 유지되고 최신 시세가 66,100원 초과·66,600원 이하일 때만 소액 첫 진입을 검토한다. / 69,800~70,300원은 관찰용 저항대다. 70,300원 초과 종가와 다음 거래일 지지는 재평가 신호일 뿐 매수 허가가 아니다. 71,693원 변동성 밴드 상단까지 1,393원으로 평균 실제 변동폭보다 짧아 추격하지 않는다.","risk_condition_ko":"65,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"011200.KS","display_name":"011200","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":24850.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":24745.05362486377,"relative_volume":2.231970004117704,"spread_bps":20.14098690835851,"day_high":25000.0,"day_low":23850.0,"execution_condition_ko":"같은 정규장에서 저가 23,450~23,650원, 종가 23,700원 초과, 직전 하락 거래일보다 많은 거래량을 확인한다. 바로 다음 실제 정규장에서 23,700원 지지와 23,700원 초과~23,800원 이하의 신선한 체결을 확인한 뒤 손익비를 재검토한다. / 24,250원 회복만으로는 매수하지 않는다. 24,550~24,600원이 지지로 바뀌는지와 24,950원까지 남은 상승 여력을 별도로 점검한다.","risk_condition_ko":"23,450 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":30950.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":31239.03539981616,"relative_volume":0.6477272068645293,"spread_bps":16.142050040355123,"day_high":31600.0,"day_low":30850.0,"execution_condition_ko":"30,550~30,825원 지지 시험, 같은 날 31,113원 초과 마감, 직후 실제 정규장 재시험 후 31,113원 초과 신선한 시세를 순서대로 확인한다. / 32,400~32,553원 상단 돌파가 종가·거래량 증가·재시험으로 확인되면 별도로 재평가한다. 32,553원에서 다음 저항 32,950원까지 397원뿐이므로 이 계획으로는 추격하지 않는다.","risk_condition_ko":"30,550 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"086790.KS","display_name":"086790","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":128100.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":126541.83394584803,"relative_volume":0.779573271922801,"spread_bps":7.809449433814916,"day_high":128200.0,"day_low":125100.0,"execution_condition_ko":"새 정규장에서 123,100~123,400원을 시험하고 그날 완료 종가가 123,400원을 엄격히 웃도는지 확인한다. / 바로 다음 실제 거래 세션에서 시초가를 추격하지 않고 123,400원 위 지지와 최신 매수 가능 호가를 확인한다. 비용·가격 공백 반영 보상/위험이 1.5배에 못 미치면 매수하지 않는다.","risk_condition_ko":"123,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6510.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":6527.22922993368,"relative_volume":0.19300498604504265,"spread_bps":15.372790161414297,"day_high":6600.0,"day_low":6470.0,"execution_condition_ko":"6,390~6,450원 시험, 6,450원 초과 종가, 직전 하락 거래일 대비 거래량 증가, 바로 다음 정규장 지지 재시험을 순서대로 확인한다. 12월 8일 거래량은 20일 평균의 약 45%였으므로 직전 하락일 대비 증가만으로 매수세 복귀를 단정하지 않는다. / 6,680원 재탈환과 6,740원 초과 종가는 수급 관찰 신호다. 이후 6,870원 및 7,040~7,088원 매물 소화를 보되 별도 진입이나 자동 익절 조건으로 사용하지 않는다.","risk_condition_ko":"6,260 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":145700.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":143800.3101602735,"relative_volume":0.7492010213265621,"spread_bps":6.865774116031583,"day_high":145700.0,"day_low":140000.0,"execution_condition_ko":"139,400~140,000원 지지 시험일 종가가 140,000원을 초과하고, 다음 실제 정규장 재시험 후 새 가격이 140,000원 초과~140,600원 이하일 때만 소액 진입 검토. 가격을 충족해도 새 근거와 비용 차감 후 손익비가 부족하면 건너뛴다. / 145,100원 초과 종가에 직전 거래일 대비 거래량 증가와 다음 정규장 지지 전환이 동반되면 별도 재평가. 현 계획의 매수 조건은 아니며 149,400~150,744원과 152,800원은 저항 참고치다.","risk_condition_ko":"139,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":222000.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":219676.74060938004,"relative_volume":0.6120180281656052,"spread_bps":22.547914317925592,"day_high":222000.0,"day_low":216000.0,"execution_condition_ko":"216,500~218,000원 재시험 후 비교 가능한 거래량이 개선된 218,000원 초과 종가와 다음 실제 거래일의 지지를 확인한다. / 220,000~223,000원 매물대의 매도 압력과 비용 반영 손익비를 점검한다. 227,500원 초과 종가와 거래량을 동반한 재시험 성공은 별도 재평가 신호이며 이번 계획의 매수 조건이 아니다.","risk_condition_ko":"213,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":378000.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":372586.7651555563,"relative_volume":3.9636045546746628,"spread_bps":13.236267372600926,"day_high":384000.0,"day_low":341000.0,"execution_condition_ko":"350,180원 초과 종가는 반등 관찰에 그친다. 다음 실제 정규 거래일의 지지를 살피되 355,000~360,000원 접근만으로 추격하지 않는다. / 371,000원 초과 완료 종가와 다음 실제 정규 거래일의 369,000~371,000원 재지지가 확인돼도 자동 매수하지 않는다. 372,500원은 인접 저항 참고치로 단독 상방 목표가 될 수 없다. 2026-12-16 한국시간 기준일까지 재검토하되 주문 만료일로 보지 않는다.","risk_condition_ko":"328,000 이하 하락, 종가 확인 후 (필요 없음) 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":13690.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":13568.251206049012,"relative_volume":0.20509088092054428,"spread_bps":7.301935012778387,"day_high":13760.0,"day_low":13310.0,"execution_condition_ko":"13,850~14,050원 회복 후 13,850원 부근이 지지되는지 관찰한다. 회복만으로는 매수하지 않는다. / 14,280원 초과 일봉 종가, 거래 참여 개선, 다음 확인 가능한 거래일의 돌파선 지지를 확인하면 손익비를 다시 계산한다.","risk_condition_ko":"13,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"109610.KQ","display_name":"109610","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2200.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":2227.814421835814,"relative_volume":0.26567112277707405,"spread_bps":45.45454545454545,"day_high":2280.0,"day_low":2195.0,"execution_condition_ko":"2,260~2,280원 지지 후 2,280원 초과 마감은 반등 관찰에 그친다. 2,350원 저항을 넘지 못하면 추세 전환으로 보지 않는다. / 거래량 증가를 동반한 2,463원 초과 마감과 다음 실제 거래일의 2,425~2,463원 재시험 방어가 함께 확인되면 기술적 판단을 재검토한다. 2,515~2,565원 저항대로 급등하면 추격하지 않는다.","risk_condition_ko":"2,260 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"128940.KS","display_name":"128940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":459000.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":457425.4658674163,"relative_volume":1.1650049941617606,"spread_bps":10.887316276537835,"day_high":470000.0,"day_low":440500.0,"execution_condition_ko":"완료된 한국거래소 정규장 종가가 468300원을 넘은 뒤, 다음 확인된 거래일에 하단 461600원과 상단 468300원 사이의 구간을 재시험하고 다시 상단 위에서 마감하는지 본다. 거래량은 회복의 질을 판단하는 보조 근거이며 이 신호는 주문을 승인하지 않는다. / 새 지지와 손절 기준이 형성되면 하단 477000원과 상단 481000원의 저항대까지 비용 차감 후 손익비가 개선됐는지 확인한다.","risk_condition_ko":"432,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":91100.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":90459.77024138797,"relative_volume":0.3477860767406776,"spread_bps":10.970927043335163,"day_high":91300.0,"day_low":89100.0,"execution_condition_ko":"위험 대응 조건: 88,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"88,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010170.KQ","display_name":"010170","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15010.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":15007.079693822632,"relative_volume":0.7579128931855286,"spread_bps":6.66000666000666,"day_high":15210.0,"day_low":14810.0,"execution_condition_ko":"위험 대응 조건: 14,620 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"14,620 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"108490.KQ","display_name":"로보티즈","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":288500.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":288321.39846076496,"relative_volume":0.8440605877098581,"spread_bps":17.346053772766695,"day_high":295000.0,"day_low":279000.0,"execution_condition_ko":"위험 대응 조건: 259,210 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"259,210 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"180640.KS","display_name":"180640","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":207500.0,"market_data_asof":"2026-12-09T11:50:00+09:00","market_data_clock_status":null,"session_vwap":200852.21536209132,"relative_volume":1.14997264038471,"spread_bps":24.1254523522316,"day_high":208000.0,"day_low":191200.0,"execution_condition_ko":"위험 대응 조건: 188,800 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"188,800 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-09T11:50:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-09T11:52:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"452190.KQ","display_name":"452190","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"추가 실행 조건 없음","risk_condition_ko":"현재 명시된 위험 행동 없음","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-08T14:50:31.871627+09:00",
  "as_of": "2026-12-08T14:42:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
