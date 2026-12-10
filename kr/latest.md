# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-10T11:22:00.744097+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261210T152723_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-10T15:30:50.928663+09:00",
  "analysis_run_id": "20261210T095714_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-10T12:06:48.505172+09:00",
  "analysis_trade_date_oldest": "2026-12-09",
  "analysis_trade_date_latest": "2026-12-09",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": null,
  "market_data_latest_at": null,
  "market_data_status": "MISSING"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-10T14:27:37.700710+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-10T14:27:37.700710+09:00",
    "run_started_at": "2026-12-10T14:25:04.357198+09:00",
    "run_finished_at": "2026-12-10T14:27:54.975916+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 8183490,
    "total_unrealized_pnl_krw": -6760746,
    "settled_cash_krw": 1019192,
    "available_cash_krw": 1019192,
    "buying_power_krw": 1019192,
    "total_equity_krw": 9202682
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1283000,
      "market_value_krw": 2566000,
      "unrealized_pnl_krw": -2869000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 187800,
      "market_value_krw": 1878000,
      "unrealized_pnl_krw": -1445851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 306000,
      "market_value_krw": 1530000,
      "unrealized_pnl_krw": -544643
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 153800,
      "market_value_krw": 615200,
      "unrealized_pnl_krw": -359800
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 530000,
      "market_value_krw": 530000,
      "unrealized_pnl_krw": -623000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15880,
      "market_value_krw": 285840,
      "unrealized_pnl_krw": -282475
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 169100,
      "market_value_krw": 169100,
      "unrealized_pnl_krw": -205067
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 165700,
      "market_value_krw": 165700,
      "unrealized_pnl_krw": -116634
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
      "current_price_krw": 50350,
      "market_value_krw": 100700,
      "unrealized_pnl_krw": -17500
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 89600,
      "market_value_krw": 89600,
      "unrealized_pnl_krw": -82700
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 49900,
      "market_value_krw": 49900,
      "unrealized_pnl_krw": -63031
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 41150,
      "market_value_krw": 41150,
      "unrealized_pnl_krw": -13350
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"296,650~297,000원 시험 후 297,000원 초과 일봉 마감과 다음 정규장 지지 재시험은 안정화 신호로만 본다. 297,000원 초과~297,500원 이하에 돌아와도 현재 손익비로는 매수하지 않는다. / 303,500원 초과 일봉 마감과 다음 정규장 지지가 확인되면 309,000~309,500원 및 315,500~316,000원 저항까지의 순손익비를 다시 계산한다. 303,500원 체결을 가정해도 두 번째 저항까지 12,000~12,500원으로, 289,000원까지의 14,500원보다 작다. 중기 추세 회복은 327,000~333,000원 회복과 50일선 하락 둔화를 함께 본다.","risk_condition_ko":"292,650 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 9일 수정 일봉 종가 163,700원과 158,900~160,600원 지지대를 점검한다. 167,700원 상회만으로 매수하지 않고 170,300~173,100원 저항과 175,138원 회복을 확인한다. / 12월 10일 10:14:53 관측가 166,500원은 당시 거래량가중평균가 166,662원과 고점 167,700원 아래였다. 상대 거래량 1.20배, 전일 상대강도지수 44.27과 양의 이동평균 수렴·확산 지표 막대는 반등 참고치다. 전일 거래량은 20일 평균의 약 59%였다. 이후 돌파, 최신 호가, 현재 정규장 상태 및 배송 보도에 대한 주가 반응은 미확인이다.","risk_condition_ko":"158,900 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"1,333,920~1,337,000원 저항대 상단의 완료 일봉 종가 돌파와 바로 다음 거래일 시초가 이후 되돌림에서 1,337,000원 초과 지지를 확인한다. 두 조건은 주문 신호가 아니라 실제 호가와 손익비를 다시 평가할 계기다. / 1,226,000~1,231,405원과 1,185,000~1,200,000원 지지대를 종가로 점검한다. 업종 대비 상대 강도와 종목 단위 외국인·기관 수급을 확인하되 코스피 전체 수급으로 대신하지 않는다.","risk_condition_ko":"1,226,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"46,980원 재시험 뒤 회복 구간 거래량이 비슷한 길이의 직전 하락 구간보다 늘고, 완료 일봉 종가가 46,980원을 엄격히 초과하는지 확인한다. / 47,900원 돌파와 지지는 별도 관찰 신호다. 50,200~50,300원 저항 상단을 종가로 넘은 뒤에만 51,800~52,500원을 재평가한다.","risk_condition_ko":"46,350 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"거래량 확대를 동반한 546,000원 초과 종가, 실제 다음 정규장의 543,000~546,000원 지지 확인, 최신 호가 기준 비용 차감 손익비 재평가 / 522,000원 재시험 때 매도 압력과 외국인 순매도 완화, 동종주 대비 상대강도 확인. 이 신호들만으로는 매수하지 않음","risk_condition_ko":"522,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"실제 편입 반영 후 동종 기판주 대비 상대강세, 직전 거래일 대비 거래량 증가, 95,200원 초과 완료 일봉 종가를 함께 확인한다. 거래량은 20일 평균과도 대조한다. / 돌파 바로 다음 확인된 정규장에서 95,100~95,200원 재시험을 지킨 뒤 95,200원을 다시 넘는지 확인한다. 개장 후 첫 30분에는 매수하지 않고, 96,000원 초과는 추격하지 않는다.","risk_condition_ko":"87,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"실제 한국거래소 정규장과 시세 시각을 먼저 확인한다. 51,400원 초과 종가와 20거래일 평균 초과 거래량 이후 다음 정규장의 지지 재시험을 확인한다. 53,844원과 55,300~55,900원은 이후 매물 소화 점검 구간이다. / 거래량을 동반한 갱신 50일선 회복과 하락 기울기 완화, 후속 납품의 수금 및 영업현금흐름 개선이 확인될 때 정규 비중을 재평가한다.","risk_condition_ko":"49,550 이하 하락, 장중 확인 시 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"55,200원 초과 일봉 종가와 다음 실제 거래일의 지지 또는 재돌파를 관찰한다. 56,600~58,300원은 저항대이며 매수 신호나 확정 목표가가 아니다. / 12월 9일 기준 60,001원인 50일선을 최신 값으로 갱신해 종가 회복과 다음 거래일 지지를 확인한다. 원공시·수요·동종주 대비 상대강세와 비용 후 손익비까지 개선될 때만 소규모 진입을 재심사한다.","risk_condition_ko":"50,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"191,700원 초과 종가와 전 거래일 대비 거래량 증가를 확인한 뒤 다음 실제 거래일 재지지를 점검한다. 12월 9일 거래량은 20일 평균의 약 72%였으므로 전일 대비 증가만으로 매수세가 강하다고 보지 않는다. / 005930.KS의 SK하이닉스 대비 상대 강도와 종목별 외국인·기관 수급을 점검한다. 코스피 전체 순매수를 종목 수급으로 대체하지 않는다. 거래량이 빈약하고 상대 강도까지 악화되면 가격 조건을 충족해도 보류한다.","risk_condition_ko":"180,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"159,600원 초과 종가와 거래량 532,168주 초과를 함께 확인한 뒤, 다음 실제 정규장에서 개장 후 첫 30분을 제외하고 지지 재시험과 159,600원 초과·160,500원 이하의 최신 가격을 확인한다. / 외국인 매수와 기관 매도가 엇갈렸다. 중복 가능성이 있는 보도를 연속 순매수로 세지 않고 후속 거래대금과 동종주 대비 강세로 돌파의 질을 판단한다. 직전 한 거래일의 거래량을 넘었다는 사실만으로 지속적인 매수세를 인정하지 않는다.","risk_condition_ko":"146,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"16,740~16,833원 저항 구간에서는 상단 초과 확정 종가·거래량·다음 실제 거래일 재시험을 순서대로 확인한다. 12월 10일 09:59 관측 저점 15,750원과 12월 9일 저점 15,650원 이탈 후 회복이 지연되면 15,300~15,370원 지지 후보를 점검한다. 이 저점들은 매수 신호가 아니다. / 공시 원문에서 재무제표 통화·표시 단위, 주당순이익의 기준 주식, 해당하는 경우 미국예탁증서 대 보통주 환산 비율을 확인하기 전 재무 금액과 주당순이익을 비교하지 않는다. 원화로 거래된다는 사실은 재무제표 통화를 입증하지 않는다. 공급자료의 분기 영업이익률 약 10.7%는 원문과 공개 시각이 미확인이다. 세전이익의 약 42%에 해당하는 금융 항목의 성격도 불명확해 분기 순이익 연환산과 근거 미확인 예상 주가수익비율 9.29배에 따른 저평가 판단은 하지 않는다.","risk_condition_ko":"15,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"166000원은 12월 10일 관측 저점이지 확인된 지지가 아니다. 이탈 후 회복하지 못하면 164875~165100원과 160700~161200원을 차례로 본다. / 171186~171500원 회복은 관찰 신호일 뿐이다. 돌파 당일 업종 대비 종가 상대강도와 외국인 순매수의 지속성을 점검한다. 12월 9일 외국인 순매수는 기관 순매도와 엇갈렸다.","risk_condition_ko":"160,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"39,350~39,800원 일봉 지지 후보와 40,500원 재시험을 관찰한다. 41,048원 일봉 거래량가중이동평균 회복은 단기 개선 단서이며 41,879원 관측 거래량가중평균가격은 고정 매수선이 아니다. / 43,150원 초과 종가에 거래량 증가가 동반되고 다음 거래일에 돌파선 지지가 확인되면 단기 반등 평가를 상향한다. 이후 일봉 저항은 45,750~45,950원, 이동평균 저항은 46,547~47,361원이다.","risk_condition_ko":"39,350 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"010170.KQ","display_name":"010170","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"15,926~15,950원 재시험과 반등 구간 거래량 증가를 확인하고, 같은 정규장 확정 종가가 15,950원을 엄격히 초과하는지 본다. 직후 첫 확인 정규장에서 지지가 유지되고 시초가 이후 신선한 체결이 15,950원 초과, 16,000원 이하인지 확인한다. 모두 충족돼도 현 손익 구조에서는 재평가만 하고 주문하지 않는다. / 16,290원 회복만으로 매수하지 않는다. 16,490원 초과 확정 종가와 후속 지지·수급 개선은 별도 재평가 신호다. 16,750~17,060원은 저항 후보이며 자동 익절가는 아니다.","risk_condition_ko":"15,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"90,900원 초과 정규장 종가와 직전 완료 거래일 대비 총거래량 증가를 먼저 확인한다. 공식 다음 거래일에 해당 가격의 지지 재시험이 확인되면 실제 체결 위험을 반영해 손익비를 다시 계산한다. 둘 다 확인돼도 매수 승인은 아니다. / 92,000원 초과 종가 뒤 91,900~92,000원의 지지 전환을 관찰한다. 93,500~95,000원 저항까지 여유가 좁으면 추격하지 않는다.","risk_condition_ko":"89,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"13,734~13,808원 회복 후 거래량이 개선되며 13,960원 초과로 일봉이 마감하는지 확인한다. 돌파는 재검토 신호일 뿐이다. / 돌파 다음 실제 거래일에 13,960원 위 안착과 13,734~13,808원 구간의 지지 여부를 확인하고 실제 진입 후보가에서 14,270원까지 갭과 거래비용을 반영한 손익비를 다시 계산한다.","risk_condition_ko":"13,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"391,000원 초과 종가와 직전 완료 일봉 대비 거래량 증가를 확인한 뒤 다음 실제 정규장의 390,000~391,000원 재시험 지지와 391,000원 재돌파를 확인한다. / 383,800~384,000원 장중 참고대와 371,000~374,000원 직전 돌파 지지대를 관찰한다. 두 구간 모두 반등만으로 매수하지 않는다.","risk_condition_ko":"376,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"034730.KS","display_name":"034730","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"같은 정규장의 595000~600000원 재시험과 600000원 초과 종가를 먼저 확인한다. 다음 정규장의 지지 유지와 개장 후 첫 30분이 지난 뒤의 유효 매도호가를 확인한다. / 613000~613500원 안착과 619000원 재돌파는 관찰만 한다. 619000원에서 다음 저항 628000원까지 9000원뿐이므로 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"582,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"222,500~223,000원은 초기 저항으로만 관찰한다. 226,000~227,500원 상단 저항대는 거래량을 동반한 종가 돌파와 다음 거래일 지지 전환을 확인한다. / 217,100~218,700원 지지 후보대와 12월 10일 오전 관측 저점 218,500원의 방어 여부를 본다. 218,500원 이탈 후 회복 실패는 경고이지 단독 매매 신호가 아니다.","risk_condition_ko":"217,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"086790.KS","display_name":"086790","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"127,900원 회복은 예비 신호다. 128,300~129,000원 저항과 124,500원 장중 지지를 관찰한다. 하락 시 123,100원, 121,500~122,000원, 115,600~116,800원에서 일봉 반응을 확인하되 기존 청산 기준은 유지한다. / 12월 9일 외국인 112.4억원 순매도와 기관 106.9억원 순매수는 하루치이며 동종 금융지주도 함께 올랐다. 여러 거래일에 걸친 외국인 매도 완화·기관 매수 지속과 동종주 대비 강세를 확인한다.","risk_condition_ko":"123,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"6,390~6,413원 방어, 최근 일봉 대비 뚜렷한 거래량 증가를 동반한 6,500원 초과 마감, 다음 정규 거래일의 6,500원 지지 재확인을 차례로 본다. / 6,580~6,600원 첫 저항과 6,680원 회복 여부를 본다. 후속 저항은 6,720~6,740원과 7,040원이며 자동 매수나 이익실현 가격은 아니다.","risk_condition_ko":"6,390 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 10일부터 67,600원 초과 정규장 종가를 확인한 뒤, 바로 다음 실제 거래일에 66,400원 초과~67,600원 이하 재시험이 버티는지 확인한다. 첫 저항 기준 손익비가 부족하면 범위 안에서도 매수하지 않는다. / 68,600원 첫 저항과 69,800~70,300원 주요 저항을 관찰한다. 거래량 증가를 동반한 70,300원 초과 종가는 별도 재평가 사유이며 자동 매수·증액 신호가 아니다.","risk_condition_ko":"66,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"2026-12-10 또는 그 이후의 완료 일봉이 2,605원 위에서 마감하고, 바로 다음 실제 거래일에 2,600~2,605원 재시험 후 2,605원 위를 회복하는지 확인한다. / 거래량을 동반한 2,705원 상회와 2,730~2,740원 상단 위 일봉 안착은 별도로 관찰한다. 2,795원과 2,880원은 후속 저항이며 추격 매수 신호가 아니다.","risk_condition_ko":"2,554.25 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"030530.KQ","display_name":"030530","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"31,236~31,300원 지지대를 재시험한 뒤 31,900원을 초과해 마감하고 다음 실제 거래일에도 회복 가격대가 유지되는지 확인한다. 가격만 충족되면 관찰을 유지한다. / 34,500~34,800원 저항대 상단을 초과해 마감하면 거래 증가와 재시험 지지를 관찰한다. 후속 저항은 35,450원과 36,750~36,850원이며 수익 목표가 아니다.","risk_condition_ko":"31,236 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"036460.KS","display_name":"036460","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"36,500원 이탈 뒤 회복에 실패하면 36,150~36,300원, 이어 35,850~35,900원을 관찰한다. 두 구간은 매수 신호가 아니다. / 37,200원 초과 종가와 평균 상회 거래량 뒤 다음 실제 거래일의 37,000~37,200원 지지를 확인한다. 진입 후에는 38,500~39,000원에서 잔여 상승 여력을 재평가한다.","risk_condition_ko":"35,050 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"147,500원 초과 종가와 직전 완료 거래일 대비 거래량 증가, 그 직후 확인된 정규장의 지지 재시험 관찰 / 144,000원 회복과 142,900원 지지 여부 확인. 지지 붕괴 시 141,447원과 139,400~140,000원 관찰","risk_condition_ko":"142,900 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"1,251,000~1,252,000원 회복은 관찰 신호일 뿐이다. 1,267,000원 초과 종가와 다음 실제 거래일 재시험이 1차 편입 검토 기준이다. / 1,338,645~1,343,000원은 상단 저항대다. 1,343,000원 초과 종가에 거래량이 늘고 후속 지지가 유지되면 추가 편입을 재검토한다.","risk_condition_ko":"1,209,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"048770.KQ","display_name":"048770","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"12월 10일 11:36 관측 거래량 가중평균가 4,267.9원, 12월 9일 고가 4,300원, 일봉 거래량 가중 이동평균 4,347.2원 회복은 관찰 신호일 뿐 매수 신호가 아니다. / 거래량이 회복된 4,420원 초과 완료 종가가 나오면 다음 실제 거래일의 지지와 만기 대응 재원을 확인한다. 첫 매물대 4,625~4,665원에 도달하면 보상 여력을 재평가하되 자동 익절하지 않는다.","risk_condition_ko":"4,105 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"2026-12-09 수정 종가 31,000원은 50일 평균 29,854원 위였으나 상대강도지수는 51.9로 둔화했다. 다음 날 오전 동시간대 상대 거래량 1.08배는 일봉 돌파의 증거가 아니다. 일부 증권사 계좌의 하루 순매수도 시장 전체 수급을 대표하지 않는다. / 최근 일봉 대비 거래량 증가를 동반한 32,950원 초과 정규장 종가와 다음 실제 거래일의 32,950원 이상 종가를 확인한다. 이는 재심사 신호이지 매수 주문이 아니다.","risk_condition_ko":"29,850 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"452190.KQ","display_name":"452190","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"추가 실행 조건 없음","risk_condition_ko":"현재 명시된 위험 행동 없음","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-10T13:46:32.560753+09:00",
  "as_of": "2026-12-10T13:33:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
