# TradingAgents KR 최신 공개 입력

schema: tradingagents.ai-context/v1
문서 생성: 2026-12-08T23:55:50.315825+00:00

이 문서는 이미 공개된 자료의 축약 전사이며 새 분석·주문 승인이 아닙니다. 원분석 거래일(완료 일봉), 분석 완료, 장중 시세, 계좌 관측, 문서 생성은 서로 다른 시각입니다. 휴장·주말의 마지막 완료 거래일을 장애로 단정하지 마세요. null은 미확인이지 0이 아닙니다. 빌드 당시 실행 상태는 현재 상태가 아니며 row_valid_until과 현재 세션을 다시 확인해야 합니다. 현재 문서를 읽지 못하면 과거 대화의 계좌·한도를 최신 사실로 재사용하지 마세요.

통화: 계좌 요약·평단·평가액의 *_krw는 모두 원화입니다. 종목별 last_price·VWAP·고저가는 KR 시장 KRW, US 시장 USD이며 서로 직접 비교하지 마세요.

## 원본 링크

- https://nornen0202.github.io/TradingAgents/account/public.json
- https://nornen0202.github.io/TradingAgents/mobile/strategy.json
- https://nornen0202.github.io/TradingAgents/work/v1/kr/status.json

## 원분석·시세 시각
```json
{
  "producer_run_id": "20261208T152904_local-freshness-kr-overlay",
  "producer_finished_at": "2026-12-08T15:29:37.802773+09:00",
  "analysis_run_id": "20261208T061211_local-scheduler-kr-full",
  "analysis_completed_at": "2026-12-08T08:03:51.273391+09:00",
  "analysis_trade_date_oldest": "2026-12-07",
  "analysis_trade_date_latest": "2026-12-07",
  "analysis_lineage_status": "RESOLVED",
  "market_data_oldest_at": "2026-12-08T15:29:00+09:00",
  "market_data_latest_at": "2026-12-08T15:29:00+09:00",
  "market_data_status": "MISSING"
}
```

## 계좌 관측값 — 계좌번호·주문·인증정보 제외
```json
{
  "status": "available",
  "as_of": "2026-12-08T15:29:30.306141+09:00",
  "snapshot_health": "VALID",
  "currency": "KRW",
  "latest_attempt": {
    "status": "VALID",
    "account_as_of": "2026-12-08T15:29:30.306141+09:00",
    "run_started_at": "2026-12-08T15:29:04.129907+09:00",
    "run_finished_at": "2026-12-08T15:29:37.802773+09:00",
    "selected_for_public_account": true
  },
  "summary": {
    "position_count": 13,
    "total_purchase_amount_krw": 14944236,
    "total_market_value_krw": 8069680,
    "total_unrealized_pnl_krw": -6874556,
    "settled_cash_krw": 1019192,
    "available_cash_krw": 1019192,
    "buying_power_krw": 1019192,
    "total_equity_krw": 9088872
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
      "current_price_krw": 186500,
      "market_value_krw": 1865000,
      "unrealized_pnl_krw": -1458851
    },
    {
      "ticker": "278470.KS",
      "name": "에이피알",
      "quantity": 5.0,
      "sellable_quantity": 5.0,
      "average_cost_krw": 414928,
      "current_price_krw": 292000,
      "market_value_krw": 1460000,
      "unrealized_pnl_krw": -614643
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
      "current_price_krw": 544000,
      "market_value_krw": 544000,
      "unrealized_pnl_krw": -609000
    },
    {
      "ticker": "010140.KS",
      "name": "삼성중공업",
      "quantity": 18.0,
      "sellable_quantity": 18.0,
      "average_cost_krw": 31573,
      "current_price_krw": 15910,
      "market_value_krw": 286380,
      "unrealized_pnl_krw": -281935
    },
    {
      "ticker": "042700.KS",
      "name": "한미반도체",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 374167,
      "current_price_krw": 170700,
      "market_value_krw": 170700,
      "unrealized_pnl_krw": -203467
    },
    {
      "ticker": "035420.KS",
      "name": "NAVER",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 282334,
      "current_price_krw": 163200,
      "market_value_krw": 163200,
      "unrealized_pnl_krw": -119134
    },
    {
      "ticker": "058470.KQ",
      "name": "리노공업",
      "quantity": 3.0,
      "sellable_quantity": 3.0,
      "average_cost_krw": 100000,
      "current_price_krw": 53800,
      "market_value_krw": 161400,
      "unrealized_pnl_krw": -138600
    },
    {
      "ticker": "083450.KQ",
      "name": "GST",
      "quantity": 2.0,
      "sellable_quantity": 2.0,
      "average_cost_krw": 59100,
      "current_price_krw": 45600,
      "market_value_krw": 91200,
      "unrealized_pnl_krw": -27000
    },
    {
      "ticker": "353200.KS",
      "name": "대덕전자",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 172300,
      "current_price_krw": 85400,
      "market_value_krw": 85400,
      "unrealized_pnl_krw": -86900
    },
    {
      "ticker": "034020.KS",
      "name": "두산에너빌리티",
      "quantity": 1.0,
      "sellable_quantity": 1.0,
      "average_cost_krw": 112931,
      "current_price_krw": 49650,
      "market_value_krw": 49650,
      "unrealized_pnl_krw": -63281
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
{"ticker":"005930.KS","display_name":"삼성전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":186500.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":184051.98339339436,"relative_volume":0.5665631710290675,"spread_bps":5.3604931653712145,"day_high":186500.0,"day_low":180300.0,"execution_condition_ko":"위험 대응 조건: 183,100 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"183,100 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"278470.KS","display_name":"에이피알","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":292000.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":290583.4440995048,"relative_volume":0.5649139553854019,"spread_bps":17.10863986313088,"day_high":299000.0,"day_low":283500.0,"execution_condition_ko":"위험 대응 조건: 295,770 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"295,770 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"042700.KS","display_name":"한미반도체","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":170700.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":166421.15973431524,"relative_volume":0.6940254207401004,"spread_bps":40.73319755600814,"day_high":170800.0,"day_low":160700.0,"execution_condition_ko":"위험 대응 조건: 161,200 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"161,200 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010120.KS","display_name":"LS ELECTRIC","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":153800.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":150880.6252420078,"relative_volume":0.7872525356289929,"spread_bps":6.495615459564793,"day_high":154000.0,"day_low":146800.0,"execution_condition_ko":"위험 대응 조건: 146,500 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"146,500 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"REDUCE","strategy_ko":"비중 축소 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"267260.KS","display_name":"HD현대일렉트릭","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":544000.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":530652.0670816232,"relative_volume":0.9225938783359457,"spread_bps":18.365472910927455,"day_high":546000.0,"day_low":512000.0,"execution_condition_ko":"525,000~526,000원 지지 시험과 526,000~535,000원 회복 마감이 함께 나오면 다음 정규장에서 범위 유지와 손익비를 재평가한다. 566,000원 위 마감과 후속 안착은 별도 관찰 신호이며, 592,000원 및 615,000~619,000원은 후속 저항이다. / 목표주가 20회 하향이 이익 추정치 변화인지 평가배수 조정인지 확인한다. 12월 8일 기본계약 재보도와 공매도 보도는 판단 시각 전 게시 여부가 미확인이므로 진입 근거에서 제외한다. 공매도 거래대금은 잔고가 아니며 제한 적용은 거래소 원문에서 확인한다. 뉴스 논조를 실제 투자자 보유 현황으로 해석하지 않는다.","risk_condition_ko":"525,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"000660.KS","display_name":"SK하이닉스","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1268000.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1234866.1790381286,"relative_volume":0.7350085958517968,"spread_bps":7.877116975187081,"day_high":1268000.0,"day_low":1185000.0,"execution_condition_ko":"정규장 지지 재시험, 같은 날 공식 종가 회복, 바로 다음 실제 거래일의 최신 정규장 가격을 차례로 확인한다. 세 조건은 첫 진입을 검토할 자격이지 자동 주문 신호가 아니다. / 1,285,000원 회복은 초기 개선 신호다. 1,332,000~1,364,000원 돌파 이후 거래량 개선과 1,364,000원 지지 전환을 따로 관찰한다. 다음 저항 후보는 1,431,000원이며 어느 저항도 이 계획의 별도 매수 경로가 아니다.","risk_condition_ko":"1,190,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"010140.KS","display_name":"삼성중공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":15910.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":15658.57233342139,"relative_volume":0.5594020577535578,"spread_bps":6.224712107065049,"day_high":16050.0,"day_low":15030.0,"execution_condition_ko":"15,300원 보조 지지와 15,387~15,532원 회복은 관찰용이다. 16,600~16,810원에 가까우면 추격하지 않는다. 50일선 17,004.8원은 중기 추세 점검선, 13,530~13,900원은 핵심 지지 이탈 뒤 관찰 구간이다. / 12월 7일 외국인 714,000주 순매수의 지속 여부와 수주 보도 뒤 실제 가격·거래량 반응을 본다. 하루 순매수는 매집 추세가 아니며, 12월 7~8일에 집중된 보도의 중복은 독립 확인이 아니다.","risk_condition_ko":"14,855 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034020.KS","display_name":"두산에너빌리티","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":49650.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":48891.67939389779,"relative_volume":0.6162207791555421,"spread_bps":10.045203415369162,"day_high":49750.0,"day_low":47700.0,"execution_condition_ko":"50,000원 정규장 안착은 예비 관찰 신호다. 51,200원 초과 종가에 거래량 개선이 동반되고 다음 정규장에 그 가격을 유지하거나 재돌파하면 단기 반등의 지속성을 재평가한다. 어느 신호도 매수 승인이 아니다. / 2026-12-08 06:37:44 한국시간 기준 최신 완료 일봉은 12월 7일이다. 제공된 최신 장중 봉은 12월 7일 20:00 한국시간의 야간 자료로, 12월 8일 정규장 여부·호가·신호 충족을 입증하지 못한다. 당일자 보도는 판단 시각 전 게재가 확인되지 않아 제외했다.","risk_condition_ko":"47,800 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058470.KQ","display_name":"리노공업","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":53800.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":53019.38390649184,"relative_volume":0.48181803363210524,"spread_bps":18.39926402943882,"day_high":54200.0,"day_low":50500.0,"execution_condition_ko":"51,800~52,060원 지지를 관찰하고, 55,600원 상회 종가와 다음 실제 정규장 지지가 확인되면 재심사한다. 가격 도달만으로 매수하지 않는다. / 56,600~58,300원에서는 추격하지 않는다. 58,300원 위에 안착해도 새 지지와 60,781원까지의 순보상 여력을 다시 계산한다.","risk_condition_ko":"51,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"353200.KS","display_name":"대덕전자","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":85400.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":83411.47203342455,"relative_volume":0.6469162515243184,"spread_bps":11.675423234092236,"day_high":85700.0,"day_low":78500.0,"execution_condition_ko":"79,200~79,500원 시험 후 79,500원 초과 종가와 다음 실제 거래일 지지를 본다. 87,800~88,000원 회복 시 93,100~95,200원 저항을 다시 점검한다. 둘 다 단독 매수 신호가 아니다. / 95,200원 초과 정규장 종가에 거래 증가가 동반되고 다음 실제 거래일 종가에도 그 수준을 지키거나 되찾으면, 발행사 자료의 출하·마진·현금 회수 근거와 함께 신규 진입을 재평가한다. 장기 이동평균 회복 자체는 필수 조건이 아니다.","risk_condition_ko":"79,200 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"083450.KQ","display_name":"GST","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":45600.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":44709.78662977261,"relative_volume":1.1881007000486432,"spread_bps":10.95890410958904,"day_high":45700.0,"day_low":43300.0,"execution_condition_ko":"45,250~45,500원 구간을 시험한 뒤 45,500원 초과 종가와 다음 확인된 정규장의 45,250원 방어를 함께 확인한다. 실제 진입 가능가에서 46,750원 또는 이를 소화한 뒤의 49,400원까지 보상을 다시 계산한다. / 49,400원 회복만으로 추격하지 않는다. 50,300원 초과 종가와 후속 50,200원 지지 전환이 함께 확인되면 51,800원까지 남은 보상을 재평가한다.","risk_condition_ko":"45,250 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"403870.KQ","display_name":"HPSP","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":41550.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":40815.76278510856,"relative_volume":0.5184582248752502,"spread_bps":11.940298507462687,"day_high":41550.0,"day_low":39350.0,"execution_condition_ko":"39,900원 방어와 12월 7일 거래량가중이동평균 약 40,900원 회복은 초기 안정 신호이며 단독 매수 신호가 아니다. / 거래가 개선된 43,850원 상회 종가 후 다음 확인된 거래일에 재시험 지지와 45,500원까지의 손익비를 다시 본다. 재시험 없는 상승이나 45,500~45,950원에 근접한 갭 상승은 추격하지 않는다.","risk_condition_ko":"39,900 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"035420.KS","display_name":"NAVER","is_held":true,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":163200.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":161367.69263507877,"relative_volume":0.440206137687931,"spread_bps":24.585125998770742,"day_high":163200.0,"day_low":158900.0,"execution_condition_ko":"164,220원 회복과 167,000원 위 일봉 종가 및 다음 실제 거래일의 지지는 단기 반등 관찰 신호다. 매수 승인은 아니다. / 170,300~173,100원 저항대 상단 종가 돌파와 다음 실제 거래일 지지 확인 뒤, 176,454원이었던 50일선을 갱신해 순손익비를 다시 계산한다.","risk_condition_ko":"159,400 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"HOLD","strategy_ko":"보유 유지","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"068270.KS","display_name":"068270","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":219500.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":216922.31556956834,"relative_volume":0.619559208658905,"spread_bps":22.753128555176335,"day_high":220000.0,"day_low":213000.0,"execution_condition_ko":"실제 정규장의 215,500~216,200원 지지 시험, 직전 조정일보다 거래량이 늘어난 217,500원 이상 종가, 바로 다음 정규장의 217,500~217,600원 매수 가능 호가를 순서대로 확인한다. / 221,500~222,500원에서 남은 보상 여유를 재평가한다. 225,000~227,500원 상단의 거래량 동반 종가 돌파는 관찰만 한다.","risk_condition_ko":"215,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"012030.KS","display_name":"012030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":2710.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":2639.856754939112,"relative_volume":1.6919149100732411,"spread_bps":18.433179723502302,"day_high":2740.0,"day_low":2455.0,"execution_condition_ko":"눌림 구간 2,540~2,585원과 2,585원 회복, 2,730~2,795원 저항 구간의 종가 반응을 확인한다. 저항 구간은 목표가나 자동 익절선이 아니다. / 2,880원 초과 종가의 거래량과 다음 실제 정규장 재시험, 최신 체결·호가를 확인한다.","risk_condition_ko":"2,500 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"086790.KS","display_name":"086790","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":126400.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":126998.81580486483,"relative_volume":0.887423995387795,"spread_bps":7.990411506192569,"day_high":129000.0,"day_low":123400.0,"execution_condition_ko":"121,000~121,130원 지지 시험, 같은 정규장 123,100원 이상 마감, 다음 정규장 122,300원 이상 유지 순으로 확인한다. / 125,800원과 127,175~127,800원 저항대를 관찰한다. 127,800원 초과 종가, 직전 정규장 대비 완료 거래량 증가, 다음 정규장 재지지가 나와도 최근 여러 정규장 대비 거래 참여와 상방 보상 근거를 확인하기 전에는 매수하지 않는다.","risk_condition_ko":"121,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"326030.KS","display_name":"326030","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":91200.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":89862.26971187493,"relative_volume":0.46474415872309455,"spread_bps":11.092623405435386,"day_high":91500.0,"day_low":88200.0,"execution_condition_ko":"같은 실제 정규장의 지지 시험과 회복 종가를 먼저 확인하고, 바로 다음 실제 정규장의 재시험이 실패하거나 확인되지 않으면 해당 신호로 매수하지 않는다. / 93,500~95,000원, 97,100원, 99,000~100,500원 순으로 저항을 점검한다. 거래가 늘며 100,500원 위에서 마감하면 박스권 판단을 재검토하되 자동 매수하지 않는다.","risk_condition_ko":"89,800 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003490.KS","display_name":"003490","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":31400.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":31255.77178043202,"relative_volume":0.717893244820493,"spread_bps":15.936254980079681,"day_high":32150.0,"day_low":30825.0,"execution_condition_ko":"31,000~31,150원 시험 후 31,150원 종가 회복과 다음 실제 거래일 지지를 확인한다. 32,400원 돌파는 매수 신호가 아니며, 거래량을 동반한 32,950원 초과 마감과 다음 거래일 지지도 이번 계획에서는 추세 관찰에만 쓴다. 30,550~30,625원은 첫 지지 실패 뒤 관찰할 구간이며 자동 진입선이 아니다. / 원공시 게시 시각·연결 범위·보고통화·표시 단위·주당 기준·미국예탁증서 대 보통주 비율을 확인한다. 거래통화로 재무제표 통화를 추정하지 않았으며, 검증되지 않은 재무 금액과 주당순이익 및 예상 주가수익비율은 비교 근거에서 제외했다. 외환손익의 실현 여부, 단기투자자산 가용성, 차입 만기와 차환 조건도 재점검한다.","risk_condition_ko":"29,870 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"064400.KS","display_name":"LG CNS","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":89900.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":86280.68793340502,"relative_volume":1.5010144786232629,"spread_bps":11.129660545353367,"day_high":90400.0,"day_low":80300.0,"execution_condition_ko":"83,100~84,100원 시험, 같은 날 84,100원 초과 종가, 다음 실제 거래일의 신선한 정규장 시세에서 84,100원 위 지지 유지를 순서대로 확인한다. / 89,765~90,800원 통과만으로 추격하지 않는다. 92,500원 초과 종가와 일간 거래량 증가, 후속 재시험 지지가 모두 확인될 때만 98,700원까지의 별도 기회를 평가한다.","risk_condition_ko":"83,100 이하 하락, 다음 거래일 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"BUY_ON_CONFIRMATION","strategy_ko":"조건 확인 후 분할매수 검토","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003350.KS","display_name":"003350","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":13660.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":13682.031823719462,"relative_volume":0.5809231675706606,"spread_bps":7.307270734380709,"day_high":14280.0,"day_low":13000.0,"execution_condition_ko":"13,570원 시험 후 13,900원 이상 종가 회복과 다음 실제 거래 세션의 지지 유지를 관찰한다. 13,900원에서 첫 저항 14,560원까지 660원, 무효화선까지 330원으로 비용 전 손익비가 2:1에 불과하므로 단순 회복을 추격하지 않는다. / 14,980~15,260원 저항대 상단을 최근 일봉 대비 거래량 증가와 함께 종가로 넘고 다음 실제 거래 세션에서도 지키는지 관찰한다. 15,260원에서 다음 저항 15,690~15,775원까지 430~515원뿐이므로 시초가 급등을 추격하지 않는다.","risk_condition_ko":"13,570 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"128940.KS","display_name":"128940","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":449000.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":442546.58247909363,"relative_volume":1.3566090799465707,"spread_bps":11.142061281337048,"day_high":477000.0,"day_low":432000.0,"execution_condition_ko":"468,000~469,000원 시험 뒤 469,000원 이상 종가를 회복하는지 본다. 지지 회복만으로는 매수하지 않는다. / 494,500~508,000원 저항대 상단 돌파와 다음 정규장 508,000원 지지는 예비 신호다. 516,000원 부근 저항을 거쳐 거래량이 늘며 523,000원을 초과 마감하고 다음 정규장에서 그 수준을 지키는지 확인한다.","risk_condition_ko":"468,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"006340.KS","display_name":"대원전선","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":11590.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":11540.798056933058,"relative_volume":1.5245882871080105,"spread_bps":8.631851532153647,"day_high":11860.0,"day_low":11000.0,"execution_condition_ko":"10,640원 재하회는 반등 약화 경고다. 10,510~10,620원 시험, 10,620원 이상 종가, 다음 실제 정규장 지지를 순서대로 관찰한다. 체결 자체는 지지 확인이 아니다. / 11,460~11,700원 저항대와 12,390원 전고점을 관찰한다. 11,700원에서 전고점까지의 690원은 12월 7일 평균진폭 821.4원보다 짧아 추격하지 않는다.","risk_condition_ko":"10,510 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"WAIT","strategy_ko":"조건 충족 전 대기","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"003230.KS","display_name":"003230","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":1216000.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":1211626.8159430488,"relative_volume":1.027345973455222,"spread_bps":16.474464579901152,"day_high":1252000.0,"day_low":1194000.0,"execution_condition_ko":"위험 대응 조건: 1,221,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"1,221,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"028050.KS","display_name":"028050","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":68700.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":67593.60132256277,"relative_volume":0.6850050619274201,"spread_bps":14.524328249818446,"day_high":68800.0,"day_low":66100.0,"execution_condition_ko":"위험 대응 조건: 65,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"65,100 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"034730.KS","display_name":"034730","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":595000.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":595396.8263697727,"relative_volume":1.5749499159573257,"spread_bps":16.764459346186086,"day_high":610000.0,"day_low":571000.0,"execution_condition_ko":"위험 대응 조건: 550,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"550,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"011200.KS","display_name":"011200","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":24050.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":23986.719514432487,"relative_volume":0.6430160476388236,"spread_bps":20.855057351407716,"day_high":24550.0,"day_low":23700.0,"execution_condition_ko":"위험 대응 조건: 24,250 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"24,250 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"090430.KS","display_name":"090430","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":141200.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":141153.83803943527,"relative_volume":0.4721807744494025,"spread_bps":42.3728813559322,"day_high":144200.0,"day_low":139400.0,"execution_condition_ko":"위험 대응 조건: 140,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"140,000 이하 하락, 종가 확인 후 신규 진입 보류·보유 위험 대응 계획 재확인","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"실행 조건 감시 중","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"024840.KQ","display_name":"024840","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":4725.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":4760.849578921772,"relative_volume":1.0102046881643842,"spread_bps":10.576414595452142,"day_high":4990.0,"day_low":4580.0,"execution_condition_ko":"위험 대응 조건: 4,480 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"4,480 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
```

```json
{"ticker":"058610.KQ","display_name":"에스피지","is_held":false,"strategy_code":"DATA_CHECK","strategy_ko":"데이터 확인 전 대기","last_price":101500.0,"market_data_asof":"2026-12-08T15:29:00+09:00","market_data_clock_status":null,"session_vwap":99835.879031016,"relative_volume":1.4362631072430614,"spread_bps":9.828009828009828,"day_high":102800.0,"day_low":96000.0,"execution_condition_ko":"위험 대응 조건: 94,600 이하 하락, 종가 확인 후 리스크 축소 (매수 돌파·거래량 조건과 별도 판정)","risk_condition_ko":"94,600 이하 하락, 종가 확인 후 리스크 축소","decision_state_ko":"데이터 확인 전 대기","data_status_ko":"시세 유효기간 만료","reference_strategy":{"strategy_code":"AVOID","strategy_ko":"신규 매수 회피","decision_state_ko":"조건 충족 전 대기","market_data_asof":"2026-12-08T15:29:00+09:00"},"quality_at_build":{"execution_ready":false,"data_ready":false,"action_ready":false,"action_status":"DATA_RECHECK_REQUIRED","current_execution_promotion":"BLOCKED","generated_in_current_run":true,"row_valid_until":"2026-12-08T15:31:00+09:00","expired_at_build":true,"provider_limitations":[],"provider_blockers":["work_packet_row_expired"]}}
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
