# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-04T00:21:18.555141+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261203T152915_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-03T15:30:35.195727+09:00",
  "analysis_run_id": "20261202T061236_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-02T08:41:51.916673+09:00",
  "analysis_trade_date_oldest": "2026-12-01",
  "analysis_trade_date_latest": "2026-12-01",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-03T15:29:00+09:00",
  "market_data_latest_at": "2026-12-03T15:29:00+09:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-03T15:30:21.646346+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-03T15:30:21.646346+09:00",
    "run_started_at": "2026-12-03T15:29:15.283206+09:00",
    "run_finished_at": "2026-12-03T15:30:35.195727+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 8648800,
    "total_unrealized_pnl_krw": -6295436,
    "settled_cash_krw": 1016882,
    "available_cash_krw": 1016882,
    "buying_power_krw": 1016882,
    "total_equity_krw": 9665682
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1337000,
      "market_value_krw": 2674000,
      "unrealized_pnl_krw": -2761000
    },
    {
      "ticker": "005930.KS",
      "name": "삼성전자",
      "quantity": 10.0,
      "sellable_quantity": 10.0,
      "average_cost_krw": 332385,
      "current_price_krw": 201000,
      "market_value_krw": 2010000,
      "unrealized_pnl_krw": -1313851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 315500,
      "market_value_krw": 1577500,
      "unrealized_pnl_krw": -497143
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 172000,
      "market_value_krw": 688000,
      "unrealized_pnl_krw": -287000
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 591000,
      "market_value_krw": 591000,
      "unrealized_pnl_krw": -562000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 16600,
      "market_value_krw": 298800,
      "unrealized_pnl_krw": -269515
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 183200,
      "market_value_krw": 183200,
      "unrealized_pnl_krw": -190967
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 169600,
      "market_value_krw": 169600,
      "unrealized_pnl_krw": -112734
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 56300,
      "market_value_krw": 168900,
      "unrealized_pnl_krw": -131100
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 48600,
      "market_value_krw": 97200,
      "unrealized_pnl_krw": -21000
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 90900,
      "market_value_krw": 90900,
      "unrealized_pnl_krw": -81400
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 54700,
      "market_value_krw": 54700,
      "unrealized_pnl_krw": -58231
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 45000,
      "market_value_krw": 45000,
      "unrealized_pnl_krw": -9500
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":56000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":55735.39818146137,"relative_volume":0.6359208520098703,"spread_bps":17.71479185119575,"day_high":56600.0,"day_low":53400.0,"execution_condition_ko":"위험 대응 조건: 52,700 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"52,700 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":90800.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":90289.14636446271,"relative_volume":0.8124170592513833,"spread_bps":10.995052226498077,"day_high":93100.0,"day_low":83500.0,"execution_condition_ko":"위험 대응 조건: 85,100 이하 하락, 종가 확인 후 손절 조건 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"85,100 이하 하락, 종가 확인 후 손절 조건","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"SELL","strategy_ko":"매도·청산 검토","decision_state_ko":"투자 근거 무효화","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":48600.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":48488.832640407585,"relative_volume":1.071197119769578,"spread_bps":20.470829068577277,"day_high":49400.0,"day_low":46400.0,"execution_condition_ko":"우선 관찰할 눌림 경로는 43,870~44,000원 시험, 거래 참여가 개선된 44,000원 초과 공식 종가, 다음 실제 거래일의 44,000원 위 지지 순서다. 45,250~45,536원은 관찰대일 뿐이다. / 대안인 돌파 경로는 거래 참여가 개선된 46,750원 초과 공식 종가와 다음 실제 거래일의 46,750원 이상 되돌림 지지를 요구한다. 48,950원과 50,300원은 상승 여력 평가 기준이지 자동 익절가가 아니다.","risk_condition_ko":"43,870 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":591000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":569460.2912718705,"relative_volume":2.61178915717982,"spread_bps":16.65278934221482,"day_high":619000.0,"day_low":492000.0,"execution_condition_ko":"450,000~458,000원 시험과 같은 날 458,000원 이상 종가를 한 묶음으로 확인한 뒤, 바로 다음 실제 정규장에서 458,000~463,000원과 458,000원 지지 여부를 확인한다. / 492,500원 돌파와 지지 유지 및 거래 참여 개선은 반등 관찰용이다. 504,170원 초과 종가와 다음 정규장 지지는 추가 비중 재심사 기준이며 별도 매수 신호가 아니다.","risk_condition_ko":"450,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":171800.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":167540.82543804494,"relative_volume":2.025121933872397,"spread_bps":5.873715124816446,"day_high":174900.0,"day_low":151300.0,"execution_condition_ko":"146,800원 종가 돌파와 후속 지지, 157,506원 종가 회복을 관찰한다. 190,183원은 장기 저항 참고치다. 조건부 진입이 미충족 상태로 만료되면 자동 연장하지 않는다. / LS증권의 목표가 28.3% 하향은 이익 추정치와 평가 배수 중 무엇이 바뀌었는지, 관련 보도가 판단 시각 전에 공개됐는지 확인되지 않아 매수·매도 근거에서 제외한다.","risk_condition_ko":"131,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":181700.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":180889.74794483322,"relative_volume":0.7008497557906571,"spread_bps":5.451076587626057,"day_high":184700.0,"day_low":174700.0,"execution_condition_ko":"164,800~166,400원 시험, 같은 정규장의 166,400원 이상 종가와 반등을 뒷받침하는 거래량, 다음 정규장의 166,400~168,000원 지지 여부를 순서대로 확인한다. / 180,900원 종가 돌파와 재시험, 184,800~188,200원 저항대 통과는 관찰만 한다. 50일선 200,762원은 2026-12-01 기준값이며 비중 재평가 때 갱신한다.","risk_condition_ko":"164,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":199500.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":199008.76710899363,"relative_volume":0.6546990624242579,"spread_bps":24.783147459727385,"day_high":202000.0,"day_low":194500.0,"execution_condition_ko":"12월 2일 이후 검증된 정규장의 지지대 시험·종가 회복·거래량 증가와 바로 다음 정규장의 191,700원 지지 유지를 확인한다. 해당 다음 장에서 확인이 안 되거나 유효기간이 지나면 추격하지 않는다. / 198,700원과 201,500원 위 안착은 반등 강도 관찰 신호다. 206,000~216,000원은 후속 저항대이며 223,444원은 12월 1일 기준 50일선이다.","risk_condition_ko":"189,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":44800.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":44629.54164036286,"relative_volume":0.9003086200233723,"spread_bps":11.055831951354339,"day_high":45500.0,"day_low":42950.0,"execution_condition_ko":"39,840~40,100원 시험 당일 반등 거래량 개선을 동반한 40,100원 이상 종가와 다음 실제 거래일 40,100~40,800원 지지, 동종 장비주 대비 상대강도 개선을 확인한다. / 43,850~44,000원 돌파 후 지지 여부는 관찰 신호다. 47,430~48,040원대 회복·지지는 중기 추세 재평가 신호이지 자동 증액 신호가 아니다.","risk_condition_ko":"39,840 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1331000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1327462.0937629926,"relative_volume":0.7405018748449177,"spread_bps":7.4487895716946,"day_high":1364000.0,"day_low":1279000.0,"execution_condition_ko":"1,236,000~1,237,000원 시험 후 1,237,000원 초과 정규장 종가와 다음 거래일 지지 유지 여부. / 1,317,000~1,329,000원 저항과 최신 50일선 회복·유지 여부. 12월 1일 기준 저항 상단에서 50일선까지 71,440원으로 평균진폭보다 짧아 첫 돌파는 관찰 신호일 뿐이다.","risk_condition_ko":"1,236,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":54700.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":53079.672659544085,"relative_volume":1.5375726005224815,"spread_bps":18.099547511312217,"day_high":55300.0,"day_low":48500.0,"execution_condition_ko":"48,850~49,400원과 49,850~50,000원은 저항 관찰 구간이다. 첫 저항 돌파만으로 사지 않는다. 전력주 동반 강세가 잦아든 뒤의 상대 강도는 보조 증거이며, 하락 중인 50일선은 추세 재평가 기준이지 목표가가 아니다. / 47,500원 이탈 시 46,800~46,900원, 그 아래로는 43,900~44,100원을 관찰한다. 두 구간은 자동 매수나 손절 유예 구간이 아니다.","risk_condition_ko":"47,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":16550.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":16514.656202016384,"relative_volume":1.044322492777733,"spread_bps":5.997001499250374,"day_high":16740.0,"day_low":16070.0,"execution_condition_ko":"2026-12-02 06:25 한국시간 판단에 사용한 최신 완료 일봉은 2026-12-01이다. 아침 조회값은 2026-12-01 20:00 한국시간 기준 지연 자료다. 실제 거래일, 신선한 정규장 체결 또는 완료 종가, 수정주가와 실거래가의 가격 기준 일치를 확인한다. / 16,480원은 반등 관찰선이다. 17,405원 초과 종가 이후 17,280~17,405원 구간의 지지 전환을 확인하고, 하방에서는 15,530~15,550원과 보유 위험 한도를 함께 점검한다.","risk_condition_ko":"15,530 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":315500.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":316339.66169432143,"relative_volume":0.7274718068962454,"spread_bps":15.83531274742676,"day_high":330000.0,"day_low":311500.0,"execution_condition_ko":"12월 2일부터 실제 정규장의 322,000원 재시험과 당일 확정 종가 회복, 직후 실제 정규장의 322,000원 초과~324,500원 이하 최신 체결을 순서대로 관찰한다. 두 조건을 충족해도 주문하지 않는다. 333,000원에서 첫 저항 339,000원까지는 약 1.8%이므로 돌파를 추격하지 않는다. 353,505원은 200일선 회복 관찰값이지 목표가가 아니다. / 12월 2일 한국시간 07:10:35 기준, 기존 계획의 2026-12-09T18:00:00+09:00 시각은 아직 지나지 않았다. 이 시각은 약 일주일간의 가격 관찰 종료에만 사용하며 개장·장 마감·주문 승인 시각이 아니다. 원안의 '특정 시각 없음'과 구조화된 '10:30'은 충돌한다. 이번 결정에는 어느 쪽도 매수 시각으로 적용하지 않으며 새 실행안을 승인하기 전에 재확인한다.","risk_condition_ko":"322,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":169600.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":168072.0985580614,"relative_volume":0.46817415467662793,"spread_bps":5.894488653109343,"day_high":170300.0,"day_low":164100.0,"execution_condition_ko":"166,300~167,100원: 167,100원 초과 정규장 종가와 거래 참여 회복을 관찰한다. 돌파 다음 실제 거래일에 166,300원 지지와 첫 저항까지의 비용 차감 후 손익비를 확인한다. / 161,100~162,700원: 지지대 방어를 점검한다. 하단 이탈이 확정되면 155,100원과 144,900원을 다음 하방 참고선으로만 본다.","risk_condition_ko":"161,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"011200.KS","display_name":"011200","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":23000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":23003.515400624834,"relative_volume":0.5445610898359451,"spread_bps":43.29004329004329,"day_high":23550.0,"day_low":22700.0,"execution_condition_ko":"22,650~22,800원 시험, 같은 날 22,800원 이상 정규장 마감, 실제 다음 거래일 22,800~22,950원 지지 유지가 순서대로 확인되는지 점검한다. / 23,150원 단독 돌파는 관찰만 한다. 거래량이 개선된 23,800원 상회 마감과 이후 23,700~23,800원의 지지 전환이 확인되면 24,250원까지 남은 여력과 실적 지속성을 따져 증액을 별도로 검토한다.","risk_condition_ko":"22,650 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":91900.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":92445.49403190505,"relative_volume":0.7148800531483397,"spread_bps":10.863661053775122,"day_high":95000.0,"day_low":91100.0,"execution_condition_ko":"91,900~92,300원 지지 회복을 먼저 확인한다. 1차 지지가 깨진 뒤 89,800~90,700원은 새 지지 관찰 구간이며 자동 매수하지 않는다. / 96,100~97,700원에서 반등 강도를 점검한다. 99,000~100,500원 저항대 상단을 직전 정규장보다 늘어난 거래량과 함께 종가로 넘고 재시험에서도 방어하면 별도 진입 계획을 재평가한다.","risk_condition_ko":"91,900 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2595.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":2575.532959830698,"relative_volume":1.9806328423198172,"spread_bps":19.10219675262655,"day_high":2670.0,"day_low":2530.0,"execution_condition_ko":"2530~2550원 저항대 위 종가 안착과 후속 지지는 관찰만 한다. 2640원은 다음 저항으로, 매수 신호나 차익실현 주문가가 아니다. / 12월 2일 또는 그 이후에 완성된 유효 일봉이 먼저 필요하다. 직후 정규장 재시험까지 12월 9일 23:59:59 한국시간 내에 완료하지 못하면 연장 없이 만료한다. 이 시각은 거래소 마감이 아니라 계획의 유효 기한이다.","risk_condition_ko":"2,355 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":65500.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":66073.1870791548,"relative_volume":1.362748700848563,"spread_bps":15.278838808250573,"day_high":67800.0,"day_low":62300.0,"execution_condition_ko":"거래량을 동반한 62,650원 초과 완결 일봉과 다음 실제 정규장의 62,500~62,650원 지지를 순서대로 확인한다. 64,600~65,100원 부근에서는 추격하지 않는다. / 59,800~60,100원 지지대를 회복하지 못하면 신규 매수를 보류한다. 58,600~58,800원과 54,900~56,100원은 하방 점검 구간이며 추가 매수 기준이 아니다.","risk_condition_ko":"59,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":218500.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":217958.64691646944,"relative_volume":0.9287458925790547,"spread_bps":22.80501710376283,"day_high":227500.0,"day_low":215500.0,"execution_condition_ko":"226,000원 초과 종가와 거래량을 확인한 뒤 다음 실제 거래일 정규장의 최신 체결가로 226,000원 재시험 지지를 확인한다. / 219,000~220,000원 지지 후 223,000원 종가 회복은 관찰 신호일 뿐 매수 조건이 아니다. 첫 지지를 잃으면 217,000~218,000원, 이어 214,000~216,000원을 확인한다.","risk_condition_ko":"214,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6680.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":6579.361242842439,"relative_volume":1.0185140235165089,"spread_bps":14.981273408239701,"day_high":6720.0,"day_low":6300.0,"execution_condition_ko":"6,290원 부근 재시험과 저점 상승, 거래량을 동반한 6,400원 이상 종가, 다음 확인된 정규장의 6,400원 방어를 순서대로 점검한다. / 거래량을 동반한 6,740원 초과 종가가 나온 뒤 다음 정규장에서 6,700~6,740원이 지지로 바뀌는지 본다. 상단 목표가 검증 전에는 주문 신호가 아니다.","risk_condition_ko":"6,143 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":140900.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":141655.4601997488,"relative_volume":0.8145942748171018,"spread_bps":7.09471443774388,"day_high":145100.0,"day_low":140100.0,"execution_condition_ko":"12월 2일부터 같은 실제 정규장에서 134,800~135,000원 지지 시험과 거래량을 동반한 138,100원 이상 종가를 관찰한다. 다음 실제 정규장에서 회복대 유지, 138,100~138,200원 체결 가능성, 첫 저항 통과 근거와 순손익비를 모두 확인하면 소액 첫 진입이 가능하다. / 139,900원 단독 돌파는 매수 신호가 아니다. 별도 관찰 중인 144,100원 초과 종가가 다음 실제 정규장에도 지지되면 148,275~149,400원과 152,800원까지의 여유를 재평가한다. 이 돌파는 이번 조건부 진입 경로가 아니다.","risk_condition_ko":"134,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"180640.KS","display_name":"180640","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":266000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":262960.3210708909,"relative_volume":0.5415292510998456,"spread_bps":18.779342723004696,"day_high":277500.0,"day_low":255000.0,"execution_condition_ko":"251,500~252,500원 시험, 거래량 증가를 동반한 252,500원 초과 종가, 다음 실제 정규장의 252,500~255,000원 지지를 순서대로 확인한다. / 273,221원 회복, 277,000원 재시험, 279,500원 초과 종가와 후속 지지는 추세 재평가용이다. 251,500원 이탈 뒤 239,000~246,000원은 새 지지 관찰 구간일 뿐 재진입 신호나 손절 변경 기준이 아니다.","risk_condition_ko":"251,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15040.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":14816.844573003069,"relative_volume":0.7427503538986566,"spread_bps":6.646726487205051,"day_high":15260.0,"day_low":14320.0,"execution_condition_ko":"거래량이 회복된 14,980원 초과 정규장 일봉 마감과 다음 실제 거래 세션의 14,980원 지지 전환을 관찰한다. / 13,830~13,941원 시험 후 14,050원 이상 마감과 다음 실제 거래 세션의 14,050원 유지를 관찰한다. 진입 전 14,668원에 닿으면 눌림 경로는 건너뛴다.","risk_condition_ko":"13,830 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"128940.KS","display_name":"128940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":490000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":488677.02836514957,"relative_volume":0.6489460453704052,"spread_bps":10.198878123406425,"day_high":508000.0,"day_low":482000.0,"execution_condition_ko":"486,000~491,000원 눌림 후 491,000원 이상 마감하고 다음 실제 정규장에서 지지를 재확인하는지 본다. 지지 확인만으로는 매수하지 않는다. / 508,000~511,000원은 첫 저항이다. 거래 참여가 개선되면서 523,000원 위에서 일봉이 마감되면 박스권 이탈을 재평가하되 이번 최초 진입 조건으로 쓰지 않는다.","risk_condition_ko":"486,000 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"471800.KQ","display_name":"471800","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15820.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":14590.701405354528,"relative_volume":0.6267752622327077,"spread_bps":null,"day_high":15820.0,"day_low":12090.0,"execution_condition_ko":"2026-12-02 07:30:19 한국 표준시 기준 검토 기한은 지나지 않았다. 일봉 기준일은 2026-12-01이며 마지막 장중 봉은 전날 20:00 한국 표준시의 지연 자료다. 실제 거래소 정규장 일정과 최신 정규장 종가·거래량·체결·호가를 확인한다. 일봉은 9개뿐이며 당일 거래량가중평균가격과 단기 변동성 지표는 미검증이다. / 확인된 기업 뉴스 12건 중 최신은 11월 24일 보도다. 상장일 기관 순매도와 거래 집중이 보도됐지만 정확한 첫날 종가와 후속 기관 수급은 미확인이다. 보호예수 해제 일정·물량과 후속 수급을 확인한다. 공시 조회 0건은 공시가 없다는 뜻이 아니며, 미국 인공지능주 반등은 간접 심리 신호다.","risk_condition_ko":"11,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"014990.KS","display_name":"014990","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":3030.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":2969.057698006303,"relative_volume":0.8210613803206062,"spread_bps":16.488046166529266,"day_high":3205.0,"day_low":2785.0,"execution_condition_ko":"판단 시점은 2026-12-02 한국시간 07:30:29이며 가격 기준은 12월 1일 완료 일봉이다. 마지막 제공 장중 봉은 12월 1일 20:00에 거래량 0주로 기록돼 판단일 정규장 체결을 입증하지 않는다. 주문 전 거래일·정규장 여부, 공식 경보·정지 상태, 최신 호가·잔량을 확인한다. 투자경고 지정예고는 확정 지정이나 정지가 아니다. / 3,375~3,480원 저항대 상단의 종가 돌파와 후속 지지, 또는 3,153원 종가 회복과 지지 유지를 관찰한다. 3,020원 아래의 2,836원과 2,680~2,760원은 하단 관찰 기준일 뿐 자동 매수 가격이 아니다.","risk_condition_ko":"3,153 이하 하락, 다음 거래일 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT_CLOSE","strategy_ko":"종가 확인 후 판단","decision_state_ko":"조건 충족, 종가 확인 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"064400.KS","display_name":"LG CNS","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":90800.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":85164.20067057727,"relative_volume":3.3611571673640763,"spread_bps":11.019283746556473,"day_high":91000.0,"day_low":75000.0,"execution_condition_ko":"공식 정규장 일정과 시세 시각을 확인한 뒤 거래량이 개선된 76,700원 초과·78,500원 미만 종가와 다음 실제 정규장의 76,700원 지지 재시험을 차례로 관찰한다. 둘 다 확인돼도 손익비를 다시 평가하기 전에는 매수하지 않는다. / 78,500~80,400원과 82,100~82,600원 저항대의 반응 및 71,800~73,100원 지지대 방어 여부를 관찰한다.","risk_condition_ko":"74,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"018880.KS","display_name":"018880","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":3675.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":3689.4376135572634,"relative_volume":1.2213798181197724,"spread_bps":13.596193065941536,"day_high":3770.0,"day_low":3625.0,"execution_condition_ko":"3,428~3,440원을 시험한 뒤 3,440원 이상으로 마감하고 다음 확인된 정규 거래일에도 지지를 유지하는지 본다. / 3,560원 초과 마감 뒤 다음 확인된 정규 거래일에 돌파 구간을 재시험하는지 본다. 3,655~3,740원까지의 여유가 작으면 추격하지 않는다.","risk_condition_ko":"3,175 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012330.KS","display_name":"현대모비스","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":354500.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":350472.52222976554,"relative_volume":0.9990315803497393,"spread_bps":14.035087719298245,"day_high":360000.0,"day_low":333000.0,"execution_condition_ko":"345,642원 회복만으로 추격하지 않는다. 355,000원 상회 종가 후 다음 실제 거래일 종가가 353,180~355,000원 구간을 지키는지 본다. / 364,500원 상회 종가 후 다음 실제 거래일 종가가 364,500원 이상이면 새 목표가와 손절 기준으로 손익비를 다시 산정한다. 452,695원은 하락 중인 200일선으로 목표가가 아니다.","risk_condition_ko":"336,000 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1261000.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1255035.1411705646,"relative_volume":1.1438643532527133,"spread_bps":7.933359777865927,"day_high":1292000.0,"day_low":1248000.0,"execution_condition_ko":"위험 대응 조건: 1,264,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,264,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":31100.0,"market_data_asof":"2026-12-03T15:29:00+09:00","market_data_clock_status":null,"session_vwap":31094.588990598993,"relative_volume":0.488364671636857,"spread_bps":16.06425702811245,"day_high":31400.0,"day_low":30550.0,"execution_condition_ko":"위험 대응 조건: 29,950 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"29,950 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-03T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-03T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-12-03T15:04:51.332054+09:00",
  "as_of": "2026-12-03T14:35:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
