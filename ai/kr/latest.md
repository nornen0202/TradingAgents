# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-02T00:37:34.222796+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261201T152815_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-01T15:29:16.631494+09:00",
  "analysis_run_id": "20261201T090005_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-01T11:37:59.766819+09:00",
  "analysis_trade_date_oldest": "2026-11-30",
  "analysis_trade_date_latest": "2026-11-30",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-01T15:28:00+09:00",
  "market_data_latest_at": "2026-12-01T15:28:00+09:00",
  "market_data_status": "MISSING"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-01T15:29:05.535957+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-01T15:29:05.535957+09:00",
    "run_started_at": "2026-12-01T15:28:15.946974+09:00",
    "run_finished_at": "2026-12-01T15:29:16.631494+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 8179510,
    "total_unrealized_pnl_krw": -6764726,
    "settled_cash_krw": 1016882,
    "available_cash_krw": 1016882,
    "buying_power_krw": 1016882,
    "total_equity_krw": 9196392
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1261000,
      "market_value_krw": 2522000,
      "unrealized_pnl_krw": -2913000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 192700,
      "market_value_krw": 1927000,
      "unrealized_pnl_krw": -1396851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 327500,
      "market_value_krw": 1637500,
      "unrealized_pnl_krw": -437143
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 141000,
      "market_value_krw": 564000,
      "unrealized_pnl_krw": -411000
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 479500,
      "market_value_krw": 479500,
      "unrealized_pnl_krw": -673500
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 16120,
      "market_value_krw": 290160,
      "unrealized_pnl_krw": -278155
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 172000,
      "market_value_krw": 172000,
      "unrealized_pnl_krw": -202167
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
      "current_price_krw": 53000,
      "market_value_krw": 159000,
      "unrealized_pnl_krw": -141000
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 45500,
      "market_value_krw": 91000,
      "unrealized_pnl_krw": -27200
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 83100,
      "market_value_krw": 83100,
      "unrealized_pnl_krw": -89200
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 48400,
      "market_value_krw": 48400,
      "unrealized_pnl_krw": -64531
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 41550,
      "market_value_krw": 41550,
      "unrealized_pnl_krw": -12950
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":192700.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":194375.15657157364,"relative_volume":0.8339643989054805,"spread_bps":5.155968032998196,"day_high":198700.0,"day_low":189200.0,"execution_condition_ko":"위험 대응 조건: 189,800 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"189,800 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":41550.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":42607.26204638816,"relative_volume":0.9792113889667915,"spread_bps":12.070006035003018,"day_high":43850.0,"day_low":41500.0,"execution_condition_ko":"위험 대응 조건: 39,600 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"39,600 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1261000.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":1284693.0597092432,"relative_volume":1.094005088576621,"spread_bps":7.958615200955034,"day_high":1329000.0,"day_low":1236000.0,"execution_condition_ko":"1,290,000~1,320,000원 저항대 상단의 공식 종가 돌파와 다음 실제 거래일의 지지 전환을 확인한다. 11월 30일 기준 50일선 1,410,420원은 갱신한 뒤 회복과 기울기 개선을 본다. / 000660.KS 종목별 외국인 순매수의 지속 여부, 회사 원공시·공식 전망, 실적 및 공시 일정을 확인한다. 심리는 12월 1일 기사 표본에 한정되며 직접 소셜 자료·기준일 환율·미국 10년물 금리·시장 전망치 합의는 미확인이다.","risk_condition_ko":"1,237,000 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":83100.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":84161.77032270902,"relative_volume":0.9141354270259654,"spread_bps":12.099213551119178,"day_high":88000.0,"day_low":79200.0,"execution_condition_ko":"12월 1일부터 약 한 주간 공식 일봉을 점검한다. 83,000원 회복은 관찰 신호일 뿐이다. 93,400~100,700원은 보상 대비 위험을 다시 평가할 저항 구간이지 자동 익절 구간은 아니다. / 최신 50일선의 하락이 멈추고 주가가 그 위에 안착하는지 본다. 11월 30일의 110,548원은 고정 매수선이 아니다.","risk_condition_ko":"79,200 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":45500.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":46192.95174222614,"relative_volume":0.6862716019581531,"spread_bps":11.007154650522839,"day_high":46750.0,"day_low":45250.0,"execution_condition_ko":"전일 고가 46,200원 회복은 예비 신호다. 45,550~45,900원과 43,100~43,752원은 지지 관찰 구간이며 별도 매수 경로가 아니다. 48,950~49,209원과 50,300원에서는 돌파 지속성과 남은 손익비를 재평가한다. / 12월 4일 예정 소각의 완료 및 잔여 자사주 처리를 확인한다. 2026-12-01 09:54:18 한국시간 기준 계획은 만료 전이지만 거래소 일정과 최신 호가, 완료 일봉 돌파는 별도 확인이 필요하다. 2026-12-08 18:00 한국시간은 첫 진입 가능 시각이나 거래소 마감이 아닌 연구 검토 시한이다. 그때까지 조건을 모두 충족하지 못하면 미발동 계획은 연장하지 않는다.","risk_condition_ko":"45,250 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":16120.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":16131.377747144541,"relative_volume":2.149157361984541,"spread_bps":6.186204763377668,"day_high":16480.0,"day_low":15550.0,"execution_condition_ko":"16,120원 위 완료 일봉과 바로 다음 정규장의 지지 재시험을 순서대로 확인한다. 15,100~15,180원은 하방 관찰 구간이며 별도 매수 조건이 아니다. / 16,800~17,010원 저항대, 최신 50일선 회복과 상대강도지수 50 회복을 관찰한다. 11월 30일 기준 50일선은 17,486.2원, 200일선은 23,871.25원이다.","risk_condition_ko":"15,550 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":479500.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":476478.6502427674,"relative_volume":1.17676205945524,"spread_bps":10.126582278481013,"day_high":492500.0,"day_low":450000.0,"execution_condition_ko":"직전 거래일보다 거래량이 많은 460,000원 상향 마감과 다음 실제 거래일의 458,000~460,000원 방어 및 재돌파를 순서대로 확인한다. 508,710원은 중기 저항이지 목표가가 아니다. / 되밀림에서는 2026-12-01 지연 관측의 거래량가중평균가격 455,275원과 2026-11-30 종가 453,000원을 참고한다. 453,000원을 회복하지 못하면 관망하며, 두 값은 단독 매수 신호가 아니다.","risk_condition_ko":"425,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":327500.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":319882.5395043805,"relative_volume":1.1556166030846575,"spread_bps":15.117157974300833,"day_high":333000.0,"day_low":305500.0,"execution_condition_ko":"완료 일봉 저가 305,500~306,500원과 종가 306,500원 이상을 함께 확인한 뒤 바로 다음 확인된 정규장의 새 시세와 지지 유지 여부를 점검한다. 11월 30일 저가 292,500원은 눌림 요건을 충족하지 않았다. / 321,000~322,000원 저항 돌파와 322,000원 재지지, 거래량 개선을 관찰한다. 339,000원과 353,188원은 후속 저항이지 목표주가나 자동 익절선이 아니다.","risk_condition_ko":"292,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":164300.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":164318.46310446385,"relative_volume":0.37960776971458277,"spread_bps":6.029544769369912,"day_high":166300.0,"day_low":162700.0,"execution_condition_ko":"관측 거래량 가중평균가격 164,412원과 전일 고점 165,000원 회복 뒤 166,300원 돌파·지지를 관찰한다. 장중 회복은 매수 신호가 아니다. / 169,646원 상회 종가와 다음 한국거래소 거래일의 지지 또는 재돌파가 모두 확인되면 손익비를 다시 계산한다. 179,918원은 다음 저항이지 목표가가 아니다.","risk_condition_ko":"165,000 이상 도달, 장중 확인 시 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":172000.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":174426.48735601766,"relative_volume":1.0062454949444992,"spread_bps":5.670541536716756,"day_high":180900.0,"day_low":166400.0,"execution_condition_ko":"166,400원과 165,500원은 반등 유지 여부를 볼 지지 후보다. 장초 고점 171,200원 돌파나 장중 거래량가중평균가 회복만으로 매수하지 않는다. / 172,400~174,400원 저항대 상단 돌파와 다음 실제 거래일 재시험 이후 손익비를 다시 계산한다. 186,300~188,200원은 첫 저항, 201,814원은 11월 30일 기준 50일선으로 추세 재평가 때 갱신한다.","risk_condition_ko":"160,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":141000.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":141099.71086707292,"relative_volume":1.3855442474203157,"spread_bps":48.79749041477867,"day_high":146800.0,"day_low":134600.0,"execution_condition_ko":"138,100원 위 일봉 마감과 다음 실제 거래일 지지는 반등 지속 신호로만 관찰한다. 첫 저항 상단인 145,600원 위 일봉 마감과 다음 거래일 지지가 확인되면 새 저항과 무효화 가격으로 손익비를 다시 산정한다. / 2026-11-16 제출된 3분기 원공시와 주석에서 표시통화·단위·연결 범위·주식 수 조정 기준과 해당 시 미국예탁증서 대 보통주 환산비율을 확인한다. 자료 제공업체의 보고통화 표기는 원화이나 거래통화나 제공업체 표기만으로 발행사 기준을 확정하지 않는다. 확인 전에는 재무 수치를 잠정적으로 해석하고 주당순이익 비교와 기준이 불명확한 선행 주가수익비율은 제외한다.","risk_condition_ko":"131,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":53000.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":53623.868871618324,"relative_volume":0.7348497019176127,"spread_bps":18.921475875118258,"day_high":54400.0,"day_low":52700.0,"execution_condition_ko":"53,900~54,300원 회복 구간과 54,300원 초과 완료 일봉 종가를 확인한다. 다음 실제 거래일의 53,900원 재지지와 54,300원 위 회복 또는 유지를 점검하되 54,700원 첫 저항까지 비용·갭을 감안한 보상 우위가 없으면 건너뛴다. / 52,700원 미만 종가가 나오면 방어 규칙을 적용하고 52,400원 회복 여부와 52,100원 미만 종가를 점검한다. 49,200~49,800원은 지지 확인 전 저가 매수 근거가 아니다.","risk_condition_ko":"52,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":48400.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":48691.67384065237,"relative_volume":0.9705625400185833,"spread_bps":10.251153254741158,"day_high":49400.0,"day_low":47500.0,"execution_condition_ko":"49,000원 초과 일봉 마감 뒤 다음 실제 거래일의 지지 또는 재돌파를 확인한다. 재시험 저점과 49,850~50,000원 저항을 기준으로 손익비를 다시 계산한다. 가격 확인만으로 매수하지 않는다. / 47,700원과 46,800~46,900원을 먼저 보고, 하방에서는 45,100원과 43,750~44,100원을 관찰한다. 2026-12-04 서울 날짜 기준으로 판단을 재검토한다. 이는 거래 일정이나 주문 만료 시각이 아니다.","risk_condition_ko":"46,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6310.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":6424.425406863188,"relative_volume":1.1082234155419428,"spread_bps":15.860428231562253,"day_high":6670.0,"day_low":6290.0,"execution_condition_ko":"위험 대응 조건: 6,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"6,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034230.KS","display_name":"034230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":9740.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":10032.333420345012,"relative_volume":4.302881186438526,"spread_bps":10.31459515214028,"day_high":11610.0,"day_low":9410.0,"execution_condition_ko":"위험 대응 조건: 11,240 이하 하락, 장중 확인 시 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"11,240 이하 하락, 장중 확인 시 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"지금 실행 검토 가능","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1297000.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":1288615.6518795795,"relative_volume":0.999006712868042,"spread_bps":84.38818565400844,"day_high":1343000.0,"day_low":1270000.0,"execution_condition_ko":"정규장 저가가 1,272,000~1,280,000원에 들고 같은 날 공식 종가가 1,280,000원을 웃돈 뒤, 다음 확인된 정규 거래일에 해당 가격대가 지지되는지 본다. / 1,332,000원 회복만으로는 매수하지 않는다. 1,343,000원 상회 공식 종가, 최근 평균 대비 뚜렷한 거래량 증가, 다음 확인된 정규 거래일의 안착을 함께 확인한다.","risk_condition_ko":"1,272,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":222000.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":221829.23398253918,"relative_volume":0.7308654922838013,"spread_bps":44.742729306487696,"day_high":226000.0,"day_low":219000.0,"execution_condition_ko":"219,250~220,000원 방어와 223,000원 회복은 관찰 신호일 뿐 매수 조건이 아니다. / 226,000원 초과 종가와 직전 완료 일봉 대비 거래량 증가를 확인한 뒤, 실제 다음 정규장에 지지 전환과 가격 범위를 확인한다. 관찰 기한은 2026-12-08 18:00 한국 표준시이며 자동 연장하지 않는다.","risk_condition_ko":"217,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2475.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":2498.0902479782667,"relative_volume":0.8626521649396177,"spread_bps":20.222446916076848,"day_high":2550.0,"day_low":2425.0,"execution_condition_ko":"수정 일봉 248개의 마지막 확정 기준일은 2026-11-30이다. 그날 종가는 2,475원 확인선에 못 미쳤다. 12월 1일 오전 관측에는 공급자 보고 지연 25초가 있었고, 판단 시점의 최신 호가·스프레드·거래정지 여부·실제 정규장 상태는 미확인이다. 주문 전에 별도로 확인한다. / 11월 18일·20일 순매수 순위 보도는 관심 신호일 뿐 지속적 매집을 입증하지 않는다. 창업회장 개인 담보를 회사 채무로 보지 않으며, 해외 인공지능 관련주 강세와 012030.KS의 직접 연결도 확인되지 않았다.","risk_condition_ko":"2,425 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"064400.KS","display_name":"LG CNS","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":75900.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":75789.41804681662,"relative_volume":0.6355173307036202,"spread_bps":13.131976362442547,"day_high":76700.0,"day_low":74400.0,"execution_condition_ko":"76400원 초과 종가의 거래량 개선과 다음 실제 거래일의 76400~76600원 재시험을 순서대로 확인한다. 75500~75521원은 참고 지지대이지 별도 매수 신호가 아니다. / 78000~80000원과 82100~83334원에서는 매도 압력을 소화하는지와 남은 상승 여력을 재평가한다. 12월 3일 발표와 11월 23일 급락에 대한 공식 설명을 점검한다.","risk_condition_ko":"71,600 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":139300.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":137272.4888448027,"relative_volume":1.4519553867851953,"spread_bps":7.160759040458289,"day_high":139900.0,"day_low":135000.0,"execution_condition_ko":"136,000~136,100원 지지 반응을 관찰하되 자동 매수하지 않는다. 137,850원 이상 일봉 마감 후 바로 다음 확인된 정규장에서 137,850~138,000원 재지지를 확인한다. / 136,000원 이탈 후 회복에 실패하면 134,000~135,000원을 관찰하고, 134,000원 미만 종가가 나오면 126,200~127,100원에서 다시 평가한다.","risk_condition_ko":"136,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"011200.KS","display_name":"011200","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":22950.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":22869.484735274295,"relative_volume":0.5727680732268257,"spread_bps":21.762785636561482,"day_high":23150.0,"day_low":22650.0,"execution_condition_ko":"22,700~22,800원 최종 저가, 같은 날 22,800원 초과 마감, 다음 실제 거래일 22,800~22,900원 지지를 순서대로 확인한다. / 23,150원 초과 마감은 단기 탄력 점검 신호다. 23,800~23,850원은 첫 저항, 24,250원은 중기 박스권 상단이다. 어느 수준도 단독 매수 신호는 아니다.","risk_condition_ko":"21,994 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"180640.KS","display_name":"180640","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":269500.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":261498.75201238005,"relative_volume":0.458805419140577,"spread_bps":18.570102135561747,"day_high":277000.0,"day_low":252500.0,"execution_condition_ko":"275,500원 종가 회복은 반등 관찰 기준일 뿐 매수 신호가 아니다. / 직전 완료 거래일보다 거래량이 늘면서 279,500원 초과 종가가 나오고 다음 거래일에 277,000~279,500원 구간이 지지로 확인되면 스타터를 재심사한다. 전일 거래량이 낮았다면 후속 보통주 거래대금과 매수세까지 확인한다. 2026-12-08 한국시간까지 계획을 재검토하되, 이 날짜는 주문 만료나 거래소 일정이 아니다.","risk_condition_ko":"251,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"104620.KQ","display_name":"104620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":4520.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":4631.459825369163,"relative_volume":0.6879193847659896,"spread_bps":11.068068622025455,"day_high":4850.0,"day_low":4390.0,"execution_condition_ko":"11월 30일 수정 종가는 4,390원으로 11월 9일 대비 67.9% 올랐지만 50일 이동평균은 하락 중인 200일 이동평균 아래다. 4,695원 이상 종가와 다음 실제 정규장의 4,680~4,695원 방어를 순서대로 관찰한다. 4,850원 돌파에 거래 증가가 동반되고 재시험에서도 지키면 상방 여력을 다시 평가하되 추격하지 않는다. / 11월 16일 전자공시 분기보고서는 접수만 확인됐다. 원문에서 재무제표 통화·표시 단위·주당 산정 기준과 예탁증서 대 보통주 환산비율의 적용 여부를 확인하기 전에는 출처 간 금액·주당이익·가치평가를 비교하지 않는다. 공급사의 영업이익 분류와 운전자본 유출 원인도 원문과 대조한다.","risk_condition_ko":"4,555 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"128940.KS","display_name":"128940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":491500.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":493865.1507294883,"relative_volume":0.6366576737529909,"spread_bps":20.42900919305414,"day_high":508000.0,"day_low":486000.0,"execution_condition_ko":"486,000원 지지가 유지된 뒤 494,000원 이상으로 마감하는지 본다. 496,118원은 12월 1일 오전에 관측된 거래량 가중 평균가이지 고정 진입가가 아니다. / 508,000~510,000원 저항대를 회복한 뒤 523,000원 초과 종가와 20거래일 평균 약 131,376주를 웃도는 거래량이 함께 나오는지 본다. 두 가격 경로 모두 재검토 신호일 뿐 매수 승인이 아니다.","risk_condition_ko":"486,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":60600.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":60993.21259360213,"relative_volume":0.6601174457593465,"spread_bps":16.299918500407497,"day_high":62500.0,"day_low":60100.0,"execution_condition_ko":"위험 대응 조건: 61,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"61,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":31100.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":31089.81685983979,"relative_volume":0.5427491541229771,"spread_bps":31.89792663476874,"day_high":32100.0,"day_low":30600.0,"execution_condition_ko":"위험 대응 조건: 29,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"29,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":14130.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":14263.50157282125,"relative_volume":0.7722671258097388,"spread_bps":7.125044531528322,"day_high":14810.0,"day_low":13830.0,"execution_condition_ko":"위험 대응 조건: 13,830 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"13,830 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":342500.0,"market_data_asof":"2026-12-01T15:28:00+09:00","market_data_clock_status":null,"session_vwap":343493.58750402794,"relative_volume":1.1838701509962597,"spread_bps":14.461315979754158,"day_high":355000.0,"day_low":336000.0,"execution_condition_ko":"위험 대응 조건: 336,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"336,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-01T15:28:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-01T15:30:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"209640.KQ","display_name":"209640","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"추가 실행 조건 없음","risk_condition_ko":"현재 명시된 위험 행동 없음","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

```json
{"ticker":"282720.KQ","display_name":"282720","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":null,"market_data_asof":null,"market_data_clock_status":"missing","session_vwap":null,"relative_volume":null,"spread_bps":null,"day_high":null,"day_low":null,"execution_condition_ko":"추가 실행 조건 없음","risk_condition_ko":"현재 명시된 위험 행동 없음","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 시각 재확인","reference_strategy":{"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","decision_state_ko":"-","market_data_asof":null},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":false,"row_valid_until":null,"expired_at_build":false,"provider_limitations":[],"provider_blockers":["work_packet_row_invalid_timestamp"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-01T14:42:56.194701+09:00",
  "as_of": "2026-12-01T14:36:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
