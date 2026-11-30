# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-11-30T20:03:17.245279+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261130T151644_local-freshness-kr-overlay",
  "producer_finished_at": "2026-11-30T15:32:55.603920+09:00",
  "analysis_run_id": "20261130T045635_local-scheduler-kr-full",
  "analysis_completed_at": "2026-11-30T06:59:01.791278+09:00",
  "analysis_trade_date_oldest": "2026-11-27",
  "analysis_trade_date_latest": "2026-11-27",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-11-30T15:29:00+09:00",
  "market_data_latest_at": "2026-11-30T15:29:00+09:00",
  "market_data_status": "STALE"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-11-30T15:30:27.299454+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-11-30T15:30:27.299454+09:00",
    "run_started_at": "2026-11-30T15:16:44.777136+09:00",
    "run_finished_at": "2026-11-30T15:32:55.603920+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 7816000,
    "total_unrealized_pnl_krw": -7128236,
    "settled_cash_krw": 1016882,
    "available_cash_krw": 1016882,
    "buying_power_krw": 1016882,
    "total_equity_krw": 8832882
  },
  "positions": [
    {
      "ticker": "000660.KS",
      "name": "SK하이닉스",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 2717500,
      "current_price_krw": 1201000,
      "market_value_krw": 2402000,
      "unrealized_pnl_krw": -3033000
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
      "current_price_krw": 306500,
      "market_value_krw": 1532500,
      "unrealized_pnl_krw": -542143
    },
    {
      "ticker": "010120.KS",
      "name": "LS ELECTRIC",
      "quantity": 4.0,
      "sellable_quantity": 4.0,
      "average_cost_krw": 243750,
      "current_price_krw": 131600,
      "market_value_krw": 526400,
      "unrealized_pnl_krw": -448600
    },
    {
      "ticker": "267260.KS",
      "name": "HD현대일렉트릭",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 1153000,
      "current_price_krw": 453000,
      "market_value_krw": 453000,
      "unrealized_pnl_krw": -700000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15100,
      "market_value_krw": 271800,
      "unrealized_pnl_krw": -296515
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 167900,
      "market_value_krw": 167900,
      "unrealized_pnl_krw": -206267
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 164200,
      "market_value_krw": 164200,
      "unrealized_pnl_krw": -118134
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 53400,
      "market_value_krw": 160200,
      "unrealized_pnl_krw": -139800
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 45300,
      "market_value_krw": 90600,
      "unrealized_pnl_krw": -27600
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 80000,
      "market_value_krw": 80000,
      "unrealized_pnl_krw": -92300
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 46800,
      "market_value_krw": 46800,
      "unrealized_pnl_krw": -66131
    },
    {
      "ticker": "403870.KQ",
      "name": "HPSP",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 54500,
      "current_price_krw": 42600,
      "market_value_krw": 42600,
      "unrealized_pnl_krw": -11900
    }
  ]
}
```

## 종목별 원안과 조건 — 현재 재검증 필요

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":166800.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":164239.82474348808,"relative_volume":1.0869736236755527,"spread_bps":5.94000594000594,"day_high":167800.0,"day_low":160700.0,"execution_condition_ko":"161,500원과 163,600~167,000원 매물대는 관찰용이다. 167,000원 초과 정규장 종가와 거래량을 확인한 뒤 다음 실제 거래일에 167,000~168,000원 되돌림 지지를 확인한다. / 11월 13일 전자공시 분기보고서에서 보고 기준·재공품·채권·영업외손익을 확인한다. 11월 4일 거래계획은 방향·규모·이행 확인 전 수급 신호로 쓰지 않는다.","risk_condition_ko":"145,900 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":42350.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":41511.86992998691,"relative_volume":1.1472545053340693,"spread_bps":11.757789535567314,"day_high":42650.0,"day_low":40100.0,"execution_condition_ko":"실제 거래 일정과 정규장 시세를 확인한 뒤 42,450~42,600원 돌파·재시험을 점검한다. 39,300원과 36,800~37,350원은 눌림과 지지를 관찰하는 구간이지 별도 매수선이 아니다. / 11월 28일 외국인 매수 보도는 11월 27일 종가 이후의 간접 신호다. 실제 순매수 규모와 지속성, 동종 장비주 대비 상대강도, 담보 조건 변경과 자기주식 순집행을 확인한다. 업종 반등과 뉴스 심리는 수주 증거가 아니다.","risk_condition_ko":"36,800 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":305500.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":301818.1087586626,"relative_volume":0.7933436956848782,"spread_bps":16.16814874696847,"day_high":309000.0,"day_low":292500.0,"execution_condition_ko":"292000~294500원 지지 시험과 294500원 이상 회복 마감, 직후 정규장의 294500~298500원 최신 시세와 하단 지지를 순서대로 확인한다. / 301260원 50일선 회복과 309500원 초과 마감 후 되돌림 지지는 추세 관찰용이다. 322000원 위 일봉 안착 후에만 339000원과 353015원을 다음 저항으로 평가한다.","risk_condition_ko":"292,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":53400.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":53007.92926722504,"relative_volume":0.7653888350540174,"spread_bps":18.535681186283597,"day_high":53700.0,"day_low":52100.0,"execution_condition_ko":"52,600원 돌파 실패 뒤 48,500~48,900원 시험과 회복을 관찰한다. 50,880원은 11월 27일 거래 참고치일 뿐이다. / 53,900~54,700원은 저항대다. 54,700원 위 일봉 마감과 후속 지지는 반등 지속의 재평가 신호이며 추격이나 자동 추가 매수 신호는 아니다.","risk_condition_ko":"46,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":131500.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":128949.23246226754,"relative_volume":0.8077483653981922,"spread_bps":7.555723460521345,"day_high":131700.0,"day_low":123000.0,"execution_condition_ko":"118,250~118,300원 지지 시험 당일 118,300원 이상 정규장 종가와 다음 실제 거래일의 118,300~118,600원 지지 유지를 함께 확인한다. / 123,600원 상회 종가와 비교 가능한 거래량 개선은 추세 관찰 신호일 뿐 대체 매수 신호가 아니다. 다음 저항은 128,700~131,300원이다.","risk_condition_ko":"112,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":187800.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":185784.93324955148,"relative_volume":0.7494401733706434,"spread_bps":5.169294391315585,"day_high":189000.0,"day_low":181200.0,"execution_condition_ko":"005930.KS의 179,900원 회복, 184,563원 상회 마감과 일간 거래 참여 개선을 관찰한다. / 190,604~193,700원 저항대 상단 위 종가와 다음 실제 정규장의 지지 또는 재돌파를 확인하면, 검증 가능한 다음 저항과 새 지지로 순손익비를 다시 계산한다.","risk_condition_ko":"169,000 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15060.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":14857.508108011043,"relative_volume":1.1848197427851779,"spread_bps":6.572461386789353,"day_high":15180.0,"day_low":14490.0,"execution_condition_ko":"14,730원 돌파 뒤 되밀림에서 재지지되는지 관찰한다. 거래 참여는 신선한 정규장 자료가 있을 때만 평가하며, 돌파 자체로 매수하지 않는다. / 14,980~15,120원 저항대 상단 초과 종가와 다음 실제 거래일의 재지지 후 손익비를 갱신한다. 15,623원은 다음 저항 참고선이지 목표가가 아니다. 2026-12-07까지 관찰 결과를 재검토한다.","risk_condition_ko":"13,900 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":79700.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":78048.70849999478,"relative_volume":0.5688451640782023,"spread_bps":12.523481527864746,"day_high":80200.0,"day_low":73500.0,"execution_condition_ko":"직전 20거래일 평균을 웃도는 거래량과 78,000원 초과 정규장 종가, 바로 다음 실제 정규장의 77,000~78,000원 재시험과 77,000원 이상 종가를 순서대로 확인한다. 모두 충족해도 손익비를 재평가하기 전에는 매수하지 않는다. / 재시험 종가가 확정된 뒤 별도의 실제 정규장에서 구간 내 신선한 체결 가능 호가를 확인한다. 81,700원까지의 비용 차감 후 상승 여지가 갭 스트레스 손실을 충분히 웃돈다는 근거가 있을 때만 소규모 첫 진입을 다시 심사한다. 현재 수치로는 정당화되지 않는다.","risk_condition_ko":"66,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":452000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":447515.31642757234,"relative_volume":1.1937744854452472,"spread_bps":10.982976386600768,"day_high":458000.0,"day_low":425500.0,"execution_condition_ko":"421,000원 위 종가가 나오면 다음 확인 가능한 정규장에서 지지 또는 재돌파를 관찰한다. 시초가가 430,000~437,500원에 바로 닿으면 추격하지 않는다. / 437,500원 위 종가와 후속 안착이 확인되면 459,500원까지 비용 후 손익비를 다시 계산한다. 갱신된 50일선 회복과 안착 전에는 중기 추세 전환으로 판단하지 않는다.","risk_condition_ko":"391,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":45150.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":45256.475245221096,"relative_volume":0.8941396896857126,"spread_bps":11.055831951354339,"day_high":46200.0,"day_low":43100.0,"execution_condition_ko":"43,100원 회복은 첫 관찰 신호다. 43,707원 위 정규장 종가와 다음 실제 정규장의 43,481~43,707원 지지 및 43,707원 위 종가를 확인한다. / 45,560원 위 정규장 종가가 확인되면 48,950~50,300원 저항까지의 여유를 실제 진입 가능 호가 기준으로 갭·비용을 반영한 하방 위험과 다시 비교한다.","risk_condition_ko":"38,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1201000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1192432.6960484707,"relative_volume":0.9825095012935622,"spread_bps":8.080808080808081,"day_high":1219000.0,"day_low":1153000.0,"execution_condition_ko":"1,117,000원은 관찰선일 뿐이다. 1,158,000원 상회 정규장 종가와 다음 확인된 정규장의 1,150,900~1,158,000원 지지 전환이 나오면 1,183,000~1,212,000원 저항까지의 비용 반영 손익비를 다시 계산한다. / 판단 시각은 2026-11-30T05:08:49.198074+09:00이고 일봉 기준일은 2026-11-27이다. 거래소 일정과 당일 정규장 시세·외국인 및 프로그램 수급은 미확인이다. 11월 27일 지연 야간 기록은 당일 정규장 증거로 쓰지 않는다.","risk_condition_ko":"1,022,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":46750.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":46235.19914230677,"relative_volume":0.7760918110300624,"spread_bps":10.476689366160294,"day_high":46900.0,"day_low":45100.0,"execution_condition_ko":"44,100원 초과 정규장 종가와 직전 20거래일 평균 초과 거래량을 확인한 뒤 다음 실제 거래일의 44,100원 지지 또는 재돌파를 점검한다. 가격 신호는 재평가 조건이지 주문 승인이 아니다. / 2026-11-16 판매·공급계약 정정은 접수만 확인됐다. 원문에서 계약 금액·일정·이행 조건의 변경을 확인한다.","risk_condition_ko":"42,957 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":163600.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":162853.1379506653,"relative_volume":0.5186108914100273,"spread_bps":6.110601894286587,"day_high":165000.0,"day_low":161100.0,"execution_condition_ko":"164,300원 위 정규장 종가와 최근 반등일 대비 거래 참여 회복을 확인하고, 실제 다음 거래일에 164,300원 지지 또는 재돌파가 유지되는지 본다. 이는 재평가 신호일 뿐이며 166,800~168,000원 부근에서는 추격하지 않는다. / 2026-12-04 한국시간까지 확인 가능한 일봉으로 별도 지지 구조와 손익비를 재평가한다. 이 날짜는 검토 시한이며, 진입 활성화 또는 만료 시각이 아니다.","risk_condition_ko":"159,900 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"347700.KQ","display_name":"347700","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":25150.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":24221.988790820506,"relative_volume":1.4662602082297174,"spread_bps":19.90049751243781,"day_high":25400.0,"day_low":23100.0,"execution_condition_ko":"22,700원 초과~23,850원 이하 반등 종가와 바로 다음 실제 거래일의 지지 유지 여부를 순서대로 확인한다. / 25,200원 위 종가와 지지 전환은 관찰만 한다. 26,800원과 28,300원은 저항 참고치로, 자동 익절가가 아니다.","risk_condition_ko":"22,700 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":14000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":13926.056461519966,"relative_volume":0.7144800283205989,"spread_bps":7.135212272565108,"day_high":14300.0,"day_low":13280.0,"execution_condition_ko":"눌림 구간 시험, 같은 정규장 종가 회복, 바로 다음 실제 정규장의 지지 유지를 순서대로 확인한다. 진입 가능 여부는 14,870원까지의 비용 차감 손익비와 호가로 다시 판단한다. / 14,870~14,980원은 돌파 관찰 구간이다. 14,980원에서 다음 저항대 15,440~15,800원까지는 460~820원으로 최근 평균 실제 변동폭보다 짧아 돌파를 별도 매수 전략으로 삼지 않는다.","risk_condition_ko":"13,920 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"011200.KS","display_name":"011200","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":22750.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":22576.921071591714,"relative_volume":0.6608064830536434,"spread_bps":21.810250817884405,"day_high":22800.0,"day_low":22350.0,"execution_condition_ko":"확인된 같은 정규장의 저가 21,850~22,000원과 종가 22,000원 이상을 확인한 뒤, 직후 정규장의 지지 유지와 22,000~22,100원 최신 시세를 함께 확인한다. 가격 조건을 충족해도 비용과 갭을 반영한 보상이 부족하면 매수하지 않는다. / 거래 참여가 회복된 22,750원 초과 종가와 직후 정규장 재시험의 지지가 확인되면 추세를 재평가한다. 23,600~23,800원과 24,000원은 돌파 이후 저항 참고치이며 돌파 자체는 매수 승인이 아니다.","risk_condition_ko":"21,850 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":61300.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":60434.7976956714,"relative_volume":0.4593392782226824,"spread_bps":16.194331983805668,"day_high":61300.0,"day_low":58800.0,"execution_condition_ko":"60,100~60,550원 저항에서 거래량을 동반한 60,550원 초과 종가와 다음 실제 거래일의 되돌림 방어를 순서대로 확인한다. / 56,300~56,600원 지지 시험 후 거래량을 동반한 58,800원 회복은 재평가 신호일 뿐 독립 매수 조건이 아니다. 56,300원 이탈 후 미회복 시 55,100~55,650원과 53,000원을 관찰한다.","risk_condition_ko":"56,300 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":223000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":220847.44726252896,"relative_volume":0.6392606232044797,"spread_bps":45.14672686230248,"day_high":223000.0,"day_low":217000.0,"execution_condition_ko":"068270.KS의 실제 거래소 정규장 일정과 최신 정규장 시세를 확인한다. 조정과 종가 회복을 같은 일봉에서 확인한 뒤 바로 다음 정규장 지지를 점검한다. 기존 계획의 10:30 필드와 특정 시각을 요구하지 않는 실행 문구가 충돌한다. 별도 시각을 요구할 근거가 없으므로 이번 결정은 세션 확인을 기준으로 하며, 주문 전에 실행 설정도 이에 맞는지 재확인한다. / 223,000원 위 정규장 종가와 20일 평균을 웃도는 거래량은 돌파 관찰에만 사용한다. 시장 반등이 잦아든 뒤에도 종목 상대 강세가 유지되는지 확인한다. 시장 전체 외국인 수급을 종목 매수로 해석하지 않는다.","risk_condition_ko":"211,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"180640.KS","display_name":"180640","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":275000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":269057.5283263496,"relative_volume":0.3615824521704658,"spread_bps":18.1653042688465,"day_high":279500.0,"day_low":251500.0,"execution_condition_ko":"253,000원 회복과 239,000~241,500원 눌림 지지는 관찰만 한다. 직전 거래일 대비 거래량 증가만으로 지속 매집을 판단하지 않는다. / 2026-11-30 06:42:55 한국시간 기준 만료 시각은 지나지 않았다. 12월 4일 재검토하며 2026-12-04T23:59:59+09:00까지 두 가격 확인이 끝나지 않으면 자동 연장 없이 만료한다. 이 시각은 장 종료 시각이 아니다.","risk_condition_ko":"239,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2460.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":2452.24784858936,"relative_volume":1.0035225689252814,"spread_bps":20.304568527918782,"day_high":2530.0,"day_low":2365.0,"execution_condition_ko":"정규장에서 2,220~2,240원 시험 후 2,240원 초과 종가를 회복하고, 바로 다음 실제 거래일에 2,240원을 다시 지지하는지 본다. / 평소보다 활발한 거래를 동반한 2,490원 초과 정규장 종가와 다음 실제 거래일 재지지는 별도 돌파 계획의 재평가 신호다. 다음 저항은 2,640원이며 이번 스타터의 대체 조건은 아니다.","risk_condition_ko":"2,220 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":31350.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":30850.221143480754,"relative_volume":0.5116902740593778,"spread_bps":15.961691939345572,"day_high":31450.0,"day_low":30100.0,"execution_condition_ko":"11월 30일 이후 완료된 정규장에서 30,300원 회복과 거래량 개선을 확인하고, 직후 실제 정규장에서 30,300~30,350원 지지를 재점검한다. 두 단계가 기한 안에 확인되지 않으면 주문하지 않고 자동 연장하지 않는다. / 31,400~31,750원은 첫 저항이다. 32,950~33,130원 상단을 거래량과 함께 종가로 넘어선 뒤 새 지지가 형성되고 비용·갭을 반영한 손익비와 원공시상 현금흐름·차환 여력이 개선될 때만 핵심 비중 확대를 재검토한다.","risk_condition_ko":"29,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"128940.KS","display_name":"128940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":494000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":502016.9626972877,"relative_volume":0.7890953938469688,"spread_bps":10.126582278481013,"day_high":523000.0,"day_low":489500.0,"execution_condition_ko":"477,000~478,000원 지지와 회복은 관찰만 한다. 464,000~465,000원 시험부터 시작하는 세 가격 조건이 모두 충족돼야 초기분을 검토할 수 있다. / 506,000~506,300원 돌파와 재지지는 관찰만 한다. 509,000원과 523,000원 저항으로의 갭 상승이나 돌파를 추격하지 않는다.","risk_condition_ko":"464,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058610.KQ","display_name":"에스피지","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":97700.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":98317.78155287167,"relative_volume":1.5611764040907108,"spread_bps":10.15744032503809,"day_high":100900.0,"day_low":94600.0,"execution_condition_ko":"88,100~89,600원 시험 후 89,600원 이상 종가와 다음 실제 거래일의 지지 유지를 순서대로 확인한다. 다음 날 범위 재진입이 지지 재시험인지 반등 약화인지 구분한다. / 94,600원 초과 종가와 이후 94,000~94,600원 지지 여부는 관찰만 한다. 85,750원은 이탈 후 재평가 기준이며, 102,235원은 하락 중인 200일선 저항이지 목표가가 아니다.","risk_condition_ko":"88,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1329000.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1313588.3546923506,"relative_volume":0.5235420991510215,"spread_bps":22.770398481973434,"day_high":1332000.0,"day_low":1288000.0,"execution_condition_ko":"1,321,000~1,330,000원 저항대 상단을 초과하는 일봉 종가, 최근 저항 재시험 대비 거래량 회복, 다음 실제 거래일의 지지를 확인한다. / 1,272,000원 이탈 후 거래량 개선을 동반한 종가 회복을 관찰한다. 회복하지 못하면 1,246,559원과 1,220,220~1,220,595원 지지대를 점검한다. 지지 도달만으로는 매수하지 않는다.","risk_condition_ko":"1,272,000 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034230.KS","display_name":"034230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":11380.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":11435.486335443673,"relative_volume":0.9260261334665028,"spread_bps":8.78348704435661,"day_high":11720.0,"day_low":11240.0,"execution_condition_ko":"위험 대응 조건: 11,410 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"11,410 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":137600.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":137607.11795578388,"relative_volume":1.4896399542088599,"spread_bps":36.45643456069997,"day_high":140800.0,"day_low":136100.0,"execution_condition_ko":"위험 대응 조건: 139,600 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"139,600 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"204620.KQ","display_name":"204620","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6600.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":6530.628385402419,"relative_volume":0.8392157607216464,"spread_bps":15.16300227445034,"day_high":6630.0,"day_low":6400.0,"execution_condition_ko":"위험 대응 조건: 6,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"6,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"033780.KS","display_name":"033780","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":174100.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":175109.74044988048,"relative_volume":1.1604145309910705,"spread_bps":28.86002886002886,"day_high":177200.0,"day_low":173100.0,"execution_condition_ko":"위험 대응 조건: 175,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"175,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"001210.KS","display_name":"001210","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":6340.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":6411.0417919451065,"relative_volume":0.39884231258948777,"spread_bps":15.735641227380016,"day_high":6540.0,"day_low":6290.0,"execution_condition_ko":"위험 대응 조건: 5,850 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"5,850 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"319400.KQ","display_name":"319400","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":19440.0,"market_data_asof":"2026-11-30T15:29:00+09:00","market_data_clock_status":null,"session_vwap":19561.09266721173,"relative_volume":1.8902650501365001,"spread_bps":5.142710208279763,"day_high":20350.0,"day_low":19120.0,"execution_condition_ko":"위험 대응 조건: 18,080 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"18,080 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-11-30T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-11-30T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

## 별도로 발행된 Work 보고서 — 현재 입력과 시각이 다를 수 있음
```json
{
  "published_at": "2026-11-30T14:59:25.615459+09:00",
  "as_of": "2026-11-30T14:34:00+09:00",
  "markdown_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.md",
  "readable_url": "https://nornen0202.github.io/TradingAgents/work/v1/kr/report/latest.html"
}
```
