# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-10T05:03:03.114670+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261210T122942_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-10T12:32:25.109784+09:00",
  "analysis_run_id": "20261210T095714_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-10T12:06:48.505172+09:00",
  "analysis_trade_date_oldest": "2026-12-09",
  "analysis_trade_date_latest": "2026-12-09",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-10T12:31:00+09:00",
  "market_data_latest_at": "2026-12-10T12:31:00+09:00",
  "market_data_status": "MISSING"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-09T15:28:58.902031+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-09T15:28:58.902031+09:00",
    "run_started_at": "2026-12-09T15:25:48.730030+09:00",
    "run_finished_at": "2026-12-09T15:29:15.659765+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 7898360,
    "total_unrealized_pnl_krw": -7045876,
    "settled_cash_krw": 1019192,
    "available_cash_krw": 1019192,
    "buying_power_krw": 1019192,
    "total_equity_krw": 8917552
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1228000,
      "market_value_krw": 2456000,
      "unrealized_pnl_krw": -2979000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 182200,
      "market_value_krw": 1822000,
      "unrealized_pnl_krw": -1501851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 289000,
      "market_value_krw": 1445000,
      "unrealized_pnl_krw": -629643
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 154400,
      "market_value_krw": 617600,
      "unrealized_pnl_krw": -357400
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 509000,
      "market_value_krw": 509000,
      "unrealized_pnl_krw": -644000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15820,
      "market_value_krw": 284760,
      "unrealized_pnl_krw": -283555
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 171500,
      "market_value_krw": 171500,
      "unrealized_pnl_krw": -202667
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 163800,
      "market_value_krw": 163800,
      "unrealized_pnl_krw": -118534
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 52400,
      "market_value_krw": 157200,
      "unrealized_pnl_krw": -142800
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 46800,
      "market_value_krw": 93600,
      "unrealized_pnl_krw": -24600
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 87500,
      "market_value_krw": 87500,
      "unrealized_pnl_krw": -84800
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 49800,
      "market_value_krw": 49800,
      "unrealized_pnl_krw": -63131
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 40600,
      "market_value_krw": 40600,
      "unrealized_pnl_krw": -13900
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1282000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":1279594.274399593,"relative_volume":0.7272199966261034,"spread_bps":7.797270955165692,"day_high":1312000.0,"day_low":1250000.0,"execution_condition_ko":"위험 대응 조건: 1,226,000 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,226,000 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":55000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":54170.10133554533,"relative_volume":1.2709618986997169,"spread_bps":18.198362147406733,"day_high":55200.0,"day_low":52600.0,"execution_condition_ko":"위험 대응 조건: 50,500 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"50,500 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":90000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":91556.44164367422,"relative_volume":1.3242555366610869,"spread_bps":11.117287381878821,"day_high":95100.0,"day_low":88100.0,"execution_condition_ko":"위험 대응 조건: 87,400 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"87,400 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":50000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":50056.911661789854,"relative_volume":0.7412538046675002,"spread_bps":10.005002501250624,"day_high":51400.0,"day_low":49150.0,"execution_condition_ko":"위험 대응 조건: 49,550 이하 하락, 장중 확인 시 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"49,550 이하 하락, 장중 확인 시 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":525000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":529261.4312161924,"relative_volume":0.9159094304890132,"spread_bps":19.065776930409914,"day_high":543000.0,"day_low":518000.0,"execution_condition_ko":"위험 대응 조건: 522,000 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"522,000 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15890.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":15868.403456544322,"relative_volume":0.4881176984994548,"spread_bps":6.295247088448222,"day_high":16110.0,"day_low":15720.0,"execution_condition_ko":"위험 대응 조건: 15,300 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"15,300 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":187700.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":187720.04485934033,"relative_volume":1.0260512797117083,"spread_bps":5.326231691078561,"day_high":191700.0,"day_low":184100.0,"execution_condition_ko":"191,700원 초과 종가와 전 거래일 대비 거래량 증가를 확인한 뒤 다음 실제 거래일 재지지를 점검한다. 12월 9일 거래량은 20일 평균의 약 72%였으므로 전일 대비 증가만으로 매수세가 강하다고 보지 않는다. / 005930.KS의 SK하이닉스 대비 상대 강도와 종목별 외국인·기관 수급을 점검한다. 코스피 전체 순매수를 종목 수급으로 대체하지 않는다. 거래량이 빈약하고 상대 강도까지 악화되면 가격 조건을 충족해도 보류한다.","risk_condition_ko":"180,300 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":168500.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":169964.8035697106,"relative_volume":1.790220019445314,"spread_bps":5.932957579353308,"day_high":178800.0,"day_low":165600.0,"execution_condition_ko":"166000원은 12월 10일 관측 저점이지 확인된 지지가 아니다. 이탈 후 회복하지 못하면 164875~165100원과 160700~161200원을 차례로 본다. / 171186~171500원 회복은 관찰 신호일 뿐이다. 돌파 당일 업종 대비 종가 상대강도와 외국인 순매수의 지속성을 점검한다. 12월 9일 외국인 순매수는 기관 순매도와 엇갈렸다.","risk_condition_ko":"160,700 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":154000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":155054.17048846933,"relative_volume":0.7353778472301534,"spread_bps":6.495615459564793,"day_high":159600.0,"day_low":151000.0,"execution_condition_ko":"159,600원 초과 종가와 거래량 532,168주 초과를 함께 확인한 뒤, 다음 실제 정규장에서 개장 후 첫 30분을 제외하고 지지 재시험과 159,600원 초과·160,500원 이하의 최신 가격을 확인한다. / 외국인 매수와 기관 매도가 엇갈렸다. 중복 가능성이 있는 보도를 연속 순매수로 세지 않고 후속 거래대금과 동종주 대비 강세로 돌파의 질을 판단한다. 직전 한 거래일의 거래량을 넘었다는 사실만으로 지속적인 매수세를 인정하지 않는다.","risk_condition_ko":"146,800 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":49800.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":48188.36258224542,"relative_volume":3.506639456683556,"spread_bps":10.035122930255895,"day_high":49950.0,"day_low":46350.0,"execution_condition_ko":"46,980원 재시험 뒤 회복 구간 거래량이 비슷한 길이의 직전 하락 구간보다 늘고, 완료 일봉 종가가 46,980원을 엄격히 초과하는지 확인한다. / 47,900원 돌파와 지지는 별도 관찰 신호다. 50,200~50,300원 저항 상단을 종가로 넘은 뒤에만 51,800~52,500원을 재평가한다.","risk_condition_ko":"46,350 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":302750.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":297797.75181005406,"relative_volume":0.881639044832644,"spread_bps":16.515276630883566,"day_high":303500.0,"day_low":290000.0,"execution_condition_ko":"296,650~297,000원 시험 후 297,000원 초과 일봉 마감과 다음 정규장 지지 재시험은 안정화 신호로만 본다. 297,000원 초과~297,500원 이하에 돌아와도 현재 손익비로는 매수하지 않는다. / 303,500원 초과 일봉 마감과 다음 정규장 지지가 확인되면 309,000~309,500원 및 315,500~316,000원 저항까지의 순손익비를 다시 계산한다. 303,500원 체결을 가정해도 두 번째 저항까지 12,000~12,500원으로, 289,000원까지의 14,500원보다 작다. 중기 추세 회복은 327,000~333,000원 회복과 50일선 하락 둔화를 함께 본다.","risk_condition_ko":"292,650 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":165500.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":166300.83085787002,"relative_volume":0.6835693408148328,"spread_bps":6.044122091266243,"day_high":167700.0,"day_low":164200.0,"execution_condition_ko":"12월 9일 수정 일봉 종가 163,700원과 158,900~160,600원 지지대를 점검한다. 167,700원 상회만으로 매수하지 않고 170,300~173,100원 저항과 175,138원 회복을 확인한다. / 12월 10일 10:14:53 관측가 166,500원은 당시 거래량가중평균가 166,662원과 고점 167,700원 아래였다. 상대 거래량 1.20배, 전일 상대강도지수 44.27과 양의 이동평균 수렴·확산 지표 막대는 반등 참고치다. 전일 거래량은 20일 평균의 약 59%였다. 이후 돌파, 최신 호가, 현재 정규장 상태 및 배송 보도에 대한 주가 반응은 미확인이다.","risk_condition_ko":"158,900 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":40950.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":41636.621859701336,"relative_volume":0.8332524368186962,"spread_bps":12.202562538133007,"day_high":43150.0,"day_low":40200.0,"execution_condition_ko":"39,350~39,800원 일봉 지지 후보와 40,500원 재시험을 관찰한다. 41,048원 일봉 거래량가중이동평균 회복은 단기 개선 단서이며 41,879원 관측 거래량가중평균가격은 고정 매수선이 아니다. / 43,150원 초과 종가에 거래량 증가가 동반되고 다음 거래일에 돌파선 지지가 확인되면 단기 반등 평가를 상향한다. 이후 일봉 저항은 45,750~45,950원, 이동평균 저항은 46,547~47,361원이다.","risk_condition_ko":"39,350 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034730.KS","display_name":"034730","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":609000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":605916.0543085136,"relative_volume":0.7653724852491007,"spread_bps":16.433853738701725,"day_high":619000.0,"day_low":595000.0,"execution_condition_ko":"같은 정규장의 595000~600000원 재시험과 600000원 초과 종가를 먼저 확인한다. 다음 정규장의 지지 유지와 개장 후 첫 30분이 지난 뒤의 유효 매도호가를 확인한다. / 613000~613500원 안착과 619000원 재돌파는 관찰만 한다. 619000원에서 다음 저항 628000원까지 9000원뿐이므로 대체 매수 신호로 쓰지 않는다.","risk_condition_ko":"582,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"086790.KS","display_name":"086790","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":125100.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":125834.45320755242,"relative_volume":0.7283771778083803,"spread_bps":7.990411506192569,"day_high":127900.0,"day_low":124500.0,"execution_condition_ko":"127,900원 회복은 예비 신호다. 128,300~129,000원 저항과 124,500원 장중 지지를 관찰한다. 하락 시 123,100원, 121,500~122,000원, 115,600~116,800원에서 일봉 반응을 확인하되 기존 청산 기준은 유지한다. / 12월 9일 외국인 112.4억원 순매도와 기관 106.9억원 순매수는 하루치이며 동종 금융지주도 함께 올랐다. 여러 거래일에 걸친 외국인 매도 완화·기관 매수 지속과 동종주 대비 강세를 확인한다.","risk_condition_ko":"123,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6380.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":6449.342619719427,"relative_volume":0.33030427697061737,"spread_bps":15.661707126076742,"day_high":6580.0,"day_low":6370.0,"execution_condition_ko":"6,390~6,413원 방어, 최근 일봉 대비 뚜렷한 거래량 증가를 동반한 6,500원 초과 마감, 다음 정규 거래일의 6,500원 지지 재확인을 차례로 본다. / 6,580~6,600원 첫 저항과 6,680원 회복 여부를 본다. 후속 저항은 6,720~6,740원과 7,040원이며 자동 매수나 이익실현 가격은 아니다.","risk_condition_ko":"6,390 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":66900.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":67440.11845760673,"relative_volume":0.57533681652566,"spread_bps":14.936519790888724,"day_high":68600.0,"day_low":66400.0,"execution_condition_ko":"12월 10일부터 67,600원 초과 정규장 종가를 확인한 뒤, 바로 다음 실제 거래일에 66,400원 초과~67,600원 이하 재시험이 버티는지 확인한다. 첫 저항 기준 손익비가 부족하면 범위 안에서도 매수하지 않는다. / 68,600원 첫 저항과 69,800~70,300원 주요 저항을 관찰한다. 거래량 증가를 동반한 70,300원 초과 종가는 별도 재평가 사유이며 자동 매수·증액 신호가 아니다.","risk_condition_ko":"66,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2605.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":2625.2742566149836,"relative_volume":1.052124919924194,"spread_bps":19.21229586935639,"day_high":2705.0,"day_low":2580.0,"execution_condition_ko":"2026-12-10 또는 그 이후의 완료 일봉이 2,605원 위에서 마감하고, 바로 다음 실제 거래일에 2,600~2,605원 재시험 후 2,605원 위를 회복하는지 확인한다. / 거래량을 동반한 2,705원 상회와 2,730~2,740원 상단 위 일봉 안착은 별도로 관찰한다. 2,795원과 2,880원은 후속 저항이며 추격 매수 신호가 아니다.","risk_condition_ko":"2,554.25 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":145300.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":145434.45022001173,"relative_volume":0.7052610967880986,"spread_bps":6.879944960440317,"day_high":147500.0,"day_low":142900.0,"execution_condition_ko":"147,500원 초과 종가와 직전 완료 거래일 대비 거래량 증가, 그 직후 확인된 정규장의 지지 재시험 관찰 / 144,000원 회복과 142,900원 지지 여부 확인. 지지 붕괴 시 141,447원과 139,400~140,000원 관찰","risk_condition_ko":"142,900 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"048770.KQ","display_name":"048770","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":4185.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":4263.643727027281,"relative_volume":0.6359539922532943,"spread_bps":35.86371787208608,"day_high":4420.0,"day_low":4105.0,"execution_condition_ko":"12월 10일 11:36 관측 거래량 가중평균가 4,267.9원, 12월 9일 고가 4,300원, 일봉 거래량 가중 이동평균 4,347.2원 회복은 관찰 신호일 뿐 매수 신호가 아니다. / 거래량이 회복된 4,420원 초과 완료 종가가 나오면 다음 실제 거래일의 지지와 만기 대응 재원을 확인한다. 첫 매물대 4,625~4,665원에 도달하면 보상 여력을 재평가하되 자동 익절하지 않는다.","risk_condition_ko":"4,105 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010170.KQ","display_name":"010170","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":16640.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":16075.59085149256,"relative_volume":5.245200860940804,"spread_bps":6.011421701232341,"day_high":16850.0,"day_low":14920.0,"execution_condition_ko":"15,926~15,950원 재시험과 반등 구간 거래량 증가를 확인하고, 같은 정규장 확정 종가가 15,950원을 엄격히 초과하는지 본다. 직후 첫 확인 정규장에서 지지가 유지되고 시초가 이후 신선한 체결이 15,950원 초과, 16,000원 이하인지 확인한다. 모두 충족돼도 현 손익 구조에서는 재평가만 하고 주문하지 않는다. / 16,290원 회복만으로 매수하지 않는다. 16,490원 초과 확정 종가와 후속 지지·수급 개선은 별도 재평가 신호다. 16,750~17,060원은 저항 후보이며 자동 익절가는 아니다.","risk_condition_ko":"15,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"데이터 확인 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":89600.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":89952.68336480432,"relative_volume":0.4916736032381977,"spread_bps":11.166945840312675,"day_high":90900.0,"day_low":89200.0,"execution_condition_ko":"90,900원 초과 정규장 종가와 직전 완료 거래일 대비 총거래량 증가를 먼저 확인한다. 공식 다음 거래일에 해당 가격의 지지 재시험이 확인되면 실제 체결 위험을 반영해 손익비를 다시 계산한다. 둘 다 확인돼도 매수 승인은 아니다. / 92,000원 초과 종가 뒤 91,900~92,000원의 지지 전환을 관찰한다. 93,500~95,000원 저항까지 여유가 좁으면 추격하지 않는다.","risk_condition_ko":"89,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":13450.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":13652.19981385454,"relative_volume":0.2875973806918728,"spread_bps":14.869888475836431,"day_high":13960.0,"day_low":13400.0,"execution_condition_ko":"13,734~13,808원 회복 후 거래량이 개선되며 13,960원 초과로 일봉이 마감하는지 확인한다. 돌파는 재검토 신호일 뿐이다. / 돌파 다음 실제 거래일에 13,960원 위 안착과 13,734~13,808원 구간의 지지 여부를 확인하고 실제 진입 후보가에서 14,270원까지 갭과 거래비용을 반영한 손익비를 다시 계산한다.","risk_condition_ko":"13,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"030530.KQ","display_name":"030530","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":32050.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":32946.55657424618,"relative_volume":1.4445066813663332,"spread_bps":15.6128024980484,"day_high":34500.0,"day_low":31100.0,"execution_condition_ko":"31,236~31,300원 지지대를 재시험한 뒤 31,900원을 초과해 마감하고 다음 실제 거래일에도 회복 가격대가 유지되는지 확인한다. 가격만 충족되면 관찰을 유지한다. / 34,500~34,800원 저항대 상단을 초과해 마감하면 거래 증가와 재시험 지지를 관찰한다. 후속 저항은 35,450원과 36,750~36,850원이며 수익 목표가 아니다.","risk_condition_ko":"31,236 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":31550.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":31378.8424599812,"relative_volume":0.8330217598176334,"spread_bps":15.860428231562253,"day_high":31850.0,"day_low":30950.0,"execution_condition_ko":"2026-12-09 수정 종가 31,000원은 50일 평균 29,854원 위였으나 상대강도지수는 51.9로 둔화했다. 다음 날 오전 동시간대 상대 거래량 1.08배는 일봉 돌파의 증거가 아니다. 일부 증권사 계좌의 하루 순매수도 시장 전체 수급을 대표하지 않는다. / 최근 일봉 대비 거래량 증가를 동반한 32,950원 초과 정규장 종가와 다음 실제 거래일의 32,950원 이상 종가를 확인한다. 이는 재심사 신호이지 매수 주문이 아니다.","risk_condition_ko":"29,850 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":382500.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":383757.14042444166,"relative_volume":2.1519815233231703,"spread_bps":13.080444735120995,"day_high":390000.0,"day_low":377000.0,"execution_condition_ko":"위험 대응 조건: 376,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"376,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":221500.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":221109.26752060265,"relative_volume":0.5931736424640299,"spread_bps":22.547914317925592,"day_high":223000.0,"day_low":218500.0,"execution_condition_ko":"위험 대응 조건: 217,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"217,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"036460.KS","display_name":"036460","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":36450.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":36590.540017467945,"relative_volume":0.7411295210739364,"spread_bps":13.70801919122687,"day_high":37000.0,"day_low":36400.0,"execution_condition_ko":"위험 대응 조건: 35,050 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"35,050 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1242000.0,"market_data_asof":"2026-12-10T12:31:00+09:00","market_data_clock_status":null,"session_vwap":1231571.1429753206,"relative_volume":0.6375586131069507,"spread_bps":8.061265618702137,"day_high":1251000.0,"day_low":1209000.0,"execution_condition_ko":"위험 대응 조건: 1,209,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,209,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-10T12:31:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-10T12:33:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"452190.KQ","display_name":"452190","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"추가 실행 조건 없음","risk_condition_ko":"현재 명시된 위험 행동 없음","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-09T14:51:59.764474+09:00",
  "as_of": "2026-12-09T14:41:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
