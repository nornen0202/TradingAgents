# 보고서 주문 카드 (R7: M2·M5·M6)

전략 페이지의 종목 카드 위에 "오늘 무엇을 얼마나"를 결정론적으로 계산해 붙인 **사람이 읽는 참고 정보**입니다. 주문 승인이 아니며, 모든 카드와 요약에서 `order_ready: false`, `execution_authorized: false`입니다. 주문·집행 경로(`prism_autotrader`, `live_guardrails`, `kis_*`, 원장)는 읽지도 바꾸지도 않습니다.

- 계산: `tradingagents/scheduled/order_card.py` (`build_order_cards`, 외부 입출력 없음)
- 설정: `config/strategy_order_card.json` (엄격 검증, 누락·잘못된 값이면 카드는 `설정 미확인`이고 수량을 계산하지 않음. 기본값을 추정하지 않음)
- 연결: `mobile_site.build_mobile_site`가 `build_trade_plan`, `attach_research_plans` 다음에 각 행의 `order_card`와 시장별 `order_card_summary`를 붙임. 공개(public) 페이지에는 들어가지 않음.

## 설정 값

| 키 | 값 | 의미 |
|---|---|---|
| `satellite_capital_krw` | 20,000,000 | 위성 자본(소유자 확인). 미국은 같은 환율로 달러 환산 |
| `risk_per_trade_pct` | 0.5 | 거래당 위험(위성 자본 대비 %) |
| `max_stop_distance_pct` | 12.0 | 진입가 대비 손절 거리 상한. 넘으면 수량 0 |
| `atr_stop_multiple` | 2.0 | ATR 손절 배수 |
| `max_symbol_weight_pct` | 20.0 | 한 종목 최대 비중 |
| `min_target_pct` | 5.0 | 목표 상승여력 하한(M6) |
| `earnings_blackout_before` | 3 | 실적 발표 전 거래일 수(M5) |
| `max_same_sector_holdings` | 3 | 같은 섹터 보유 종목 수 기준(M5) |
| `post_stop_cooldown_hours` | 24 | 손절 매도 후 재진입 금지 시간(M5) |
| `track_record_min_samples` | 30 | 과거 성적 표시에 필요한 최소 표본 |
| `status` | provisional | 잠정값 |

## 카드 필드

- **상태**: `주문 가능 후보`(체크리스트 전부 충족이고 구조화된 가격 조건이 1개 이상, 수량 > 0, 경고 없음) / `대기` / `매수 보류 권고`(경고 배지가 하나라도 있음) / `권장 제외`(M6) / `보유 점검`(보유 중이고 신규 진입 계획 없음) / `해당 없음`(매도·축소·회피 방향의 비보유) / `설정 미확인`. 우선순위는 권장 제외 > 매수 보류 > 주문 가능 후보 > 대기.
- **권장 수량**: `lane_options.risk_quantity`(R5와 같은 계산)로 구한 정수 주. 위성 자본 × 0.5%를 `진입가 − 손절가 × (1 − 갭 여유)`로 나눈 값을 현금·종목 비중 한도와 함께 내림합니다. 갭 여유는 한국 1.0%, 미국 0.5%. 수수료는 기존 비용 프로필(미국은 환전 비용 포함)을 씁니다.
  - **진입가**: 트레이드 플랜의 매수 진입 가격 범위의 **상단**. 범위가 없으면 `대기`이고 수량이 없습니다.
  - **손절가**: 진입 구간의 **아래쪽 끝(트레이드 플랜 행의 `price_low`, 없으면 분석 진입 가격선의 가장 낮은 `low`)보다 엄격하게 낮은** 분석의 지지·무효화·손절선(구조화 가격만)과, ATR14가 주어지면 `진입가 − 2 × ATR14` 중 **더 낮은 값**(거리가 더 넓은 쪽). 구간 안이나 구간 끝과 같은 값은 손절로 쓰지 않습니다. 쓸 수 있는 값이 없으면 `손절 기준 미확인`(구간 안 값만 있으면 `손절 기준 미확인(진입구간 안)`)이고 수량이 없습니다.
  - **현금**: 트레이드 플랜 `capital_context.new_buy_budget_krw`(가용 현금·주문가능금액 중 작은 값 − 최소 보유 현금)만 씁니다. 플랜이 거절한 스냅샷(미래·시각 없음)이나 완충액을 빼지 않은 원 계좌 값은 쓰지 않습니다. 예산이 없으면 `미확인`으로 표시하고 위성 자본까지만 한도로 두며 수량 라벨에 `· 현금 미확인`이 붙습니다.
  - **여러 카드의 예산 공유**: `주문 가능 후보`인 카드끼리는 신규 매수 예산을 트레이드 플랜 행 순서(우선순위)대로 누적해서 나눠 씁니다. 앞선 후보가 쓴 만큼 줄어든 잔여 예산이 다음 후보의 현금 한도이고, 한도에 걸린 카드는 `budget_capped`로 표시하고 제한 요인을 다시 계산합니다(`CAPITAL_LIMIT`). 후보가 못 된 카드는 예산을 쓰지 않고 전체 예산 기준의 독립 계산값(참고용)을 보여 줍니다. 카드마다 `예산 잔여 기준`이 표시되고 요약에 배분·잔여 예산이 들어갑니다. 예산을 모르면 나누지 않습니다.
  - **보유 종목 추가 매수**: 기존 보유 수량 × 진입가를 종목 비중 한도에 이미 쓴 값(`symbol_committed`)으로 넣어 추가분만 계산합니다. 보유 수량을 계좌에서 확인할 수 없으면 `보유 수량 미확인`으로 수량을 표시하지 않습니다. 목표 상승여력 필터(M6)도 보유 종목의 매수 흐름에 똑같이 적용합니다.
  - **미국**: 트레이드 플랜이 요구하는 것과 같은, 독립적으로 제공되고 시점이 검증된 환율이 필요합니다. 환율 시각이 24시간을 넘었거나 없으면 `환율 미확인`이고 수량이 없습니다.
  - 표시: 수량, 진입가, 손절가와 거리, 위험 금액(수량 × 갭 여유 반영 1주 손실)과 위성 자본 대비 %, 거래대금, 제한 요인(`TRADE_RISK_LIMIT` / `CAPITAL_LIMIT` / `SYMBOL_WEIGHT_LIMIT`).
  - 경고 상태의 수량은 `N주 · 참고용 · 보류`, 제외는 `· 참고용 · 제외`, 조건 충족 전은 `· 참고용 (조건 충족 전)`으로 표시합니다. 주문 가능 후보가 아닌 카드의 수량은 전체 예산 기준의 독립 계산값이라 여러 카드의 수량을 합산해 주문하면 안 됩니다.
- **진입 체크리스트** `{label, met, evidence}`: `met`은 true / false / null(미확인).
  - 가격 조건: 검증된 가격 대조(`research_plan.price_checks`)의 `MET` / `NOT_MET`만 true / false로 옮기고 나머지는 null.
  - 상대 거래량: 분석의 `min_relative_volume`이 숫자일 때만 시세 행의 상대 거래량과 비교. 시세 시각이 없으면 null.
  - VWAP: 분석이 `vwap_required`일 때만 VWAP 거리가 양수인지 판정.
  - 시세 시각: 거래량·VWAP 판정에는 현재 거래일(시장 현지 날짜)의 시각이 있는 시세만 씁니다. 과거 시각, 미래 시각, 해석할 수 없는 값은 null.
  - 시세·계좌 최신성: 트레이드 플랜 행 상태가 `CONDITIONAL`·`OBSERVE`이고 `valid_until`이 지금보다 뒤이며 계좌가 최신일 때만 true(미국은 환율 시각도 24시간 이내). `UNSIZED`, `NO_QUANTITY`, `RECHECK`, 만료·시각 없음은 null.
  - 원 신호 만료: 연구 계획의 `source_expired`가 true이거나 `source_valid_until`이 이미 지났으면 `시그널 만료` 항목(false)이 추가되고 가격 항목은 모두 false. 만료를 **확인할 수 없는 경우**도 가격 항목은 모두 null입니다: `source_expired`가 정확히 false가 아님(null·누락 포함), `source_valid_until`이 없거나 해석 불가, `missing`(추가로 확인할 자료)이 목록이 아니거나 비어 있지 않음, `review_due`가 정확히 false가 아님, `price_basis_verified`가 true가 아님. 어느 경우든 주문 가능 후보가 될 수 없습니다.
  - 실행 게이트: 전략 페이지 자신의 게이트(`marketExecutionBlocked` / `planBlocked` / 행의 `baseLiveReadiness`)와 같은 기준을 빌드 시점에 적용합니다. 최신 전체 분석 확인(`latest_attempt`·`latest_completed_analysis`·`freshness_receipt.analysis_run_id`의 실행 ID 일치, 둘 다 `SUCCESS`, 시작 ≤ 종료 ≤ 지금), `source_health == OK`, `universe_coverage.complete == true`, `guardrails.expired_at_build`가 true가 아님, 시세 `market_data_status == FRESH`와 시세 유효 시각(최초 시세 + min(최대 허용 초, 600초), `guardrails.valid_until`) 이전, 계좌(`account_fresh`, 영수증 `account_snapshot_health == VALID`, 계좌 시각 일치, 24시간 이내), 행의 `quality`(`expired_at_build`가 아니고 `row_valid_until`이 미래이며 `investor_state`가 `CONDITIONAL`, 또는 `READY`이면서 `execution_ready`·`generated_in_current_run`과 즉시 실행 계약이 모두 충족). 하나라도 어긋나면 체크리스트에 `실행 게이트` 항목(false)이 붙고 카드는 `주문 가능 후보`가 될 수 없으며(`대기`, `execution_blocked: true`, 이유 `현재 주문 없음 · 장중 조건 재확인`) 요약의 `execution_gate`에 시장 수준 사유가 기록됩니다. 게이트에 필요한 필드가 하나도 없으면 막힌 것으로 봅니다. Work 분석 준비 상태처럼 빌드 시점에 없는 값은 페이지(JS)가 이어서 적용합니다.
  - 자유 문장: 원문 확인 순서(`intraday_pilot_rule`, `close_confirm_rule`, `next_day_followthrough_rule`)와 트레이드 플랜의 발동 조건 문장은, 같은 확인 방식의 구조화된 가격선이 이미 덮는 것을 뺀 나머지를 구조화 항목이 있어도 **항상** 항목으로 나열하고 null입니다. 자유 문장에서 충족 여부를 읽지 않으며, 그 항목이 있으면 주문 가능 후보가 될 수 없습니다.
  - 구조화된 가격 항목이 하나도 없는 카드는 거래량·VWAP이 모두 충족이어도 주문 가능 후보가 될 수 없습니다.
- **오늘 할 일**: `없음` / `지정가 주문 예시 (가격·수량 표시, 참고용)`(주문 가능 후보일 때만) / `보유분 손절 상향 검토`(보유 중이고 새 손절가가 기존 손절가보다 높다는 구조화 근거가 있을 때만. 새 손절가 = 활성 이익실현 계획의 추적 손절가 또는 `현재가 − 2 × ATR14`).
- **이 유형 신호의 과거 성적**: 이 빌드에는 자료원이 없어 `검증 전`, 표본 0/30으로만 표시합니다. 숫자를 만들지 않습니다.

## 경고 배지 (M5)와 목표 필터 (M6)

경고(`warn`)는 상태를 `매수 보류 권고`로 바꿉니다. 모르는 값은 정보(`info`) 배지로만 표시하며 보류·제외의 근거가 아닙니다.

| 코드 | 조건 | 모를 때 |
|---|---|---|
| `EARNINGS_WITHIN_3D` | 실적 발표일이 다음 거래 세션부터 3거래일 이내(`earnings_blocked`) | `EARNINGS_UNKNOWN`(날짜가 없거나 해석 불가이거나 **과거 날짜**이면 미확인. 지난 발표일은 다음 발표 시점을 알려 주지 않으므로 며칠 전이든 안전으로 보지 않음. 요약 `EARNINGS_DATE`에도 기록. 오늘 이후의 날짜가 블랙아웃 구간 밖일 때만 확인으로 인정) |
| `REGIME_CORRECTION` | 시장 레짐이 `CORRECTION` | `REGIME_UNKNOWN`(코드베이스가 정의한 `UPTREND`·`UNDER_PRESSURE`·`CORRECTION`만 인정, 그 밖의 값은 미확인) |
| `SAME_SECTOR_3PLUS` | 후보 자신을 뺀 같은 섹터 보유가 3종목 이상 | `SECTOR_UNKNOWN`(후보 섹터 없음), `SECTOR_COUNT_UNKNOWN`(섹터 없는 보유 행과 페이로드에 행이 없는 계좌 보유 종목까지 더하면 기준에 닿을 수 있음) |
| `MIN_QTY_EXCEEDS_RISK` | 1주의 갭 여유 반영 손실이 거래당 위험 한도보다 큼 | (손절·진입 미확인이면 계산 안 함) |
| `STOP_TOO_WIDE` | 손절 거리가 12% 초과 → 수량 0 | (손절 미확인이면 계산 안 함) |
| `RECENT_STOP_OUT_24H` | 24시간 안에 같은 종목 손절 매도 이력 | `STOP_OUT_HISTORY_UNKNOWN`(최근 손절 이력 미확인, 요약 `unavailable_checks`에도 기록) |
| `TARGET_BELOW_5PCT` | 구조화된 최종 목표가의 진입가 대비 상승여력이 5% 미만 → `권장 제외` | `TARGET_UNKNOWN`(제외하지 않음) |

목표가는 활성화된 이익실현 계획의 1·2단계 가격, `TAKE_PROFIT` 가격선, 진입가보다 높은 `TRIM` 가격선 중 가장 높은 값입니다(진입가보다 낮은 `TRIM`은 위험 대응선으로 보고 제외). `RESISTANCE`는 목표로 보지 않습니다. 매수 흐름(트레이드 플랜의 매수 진입 범위)이 있는 모든 카드에 적용합니다. 보유 종목이라도 추가 매수 흐름이 있으면 적용하고, 매수 흐름이 없는 보유 점검 카드에는 목표 항목을 두지 않습니다.

카드마다 확인하지 못한 입력은 정보 배지로 따로 보입니다: `ATR14 미확인`, `최근 손절 이력 미확인`, `이 유형 신호의 과거 성적 검증 전`, `실적 발표일 미확인`, `시장 레짐 미확인`, `섹터 미확인`. 정보 배지는 상태를 바꾸지 않습니다.

## 이 빌드에서 미확인인 것 (`order_card_summary.unavailable_checks`)

- `ATR14`: 검증된 로컬 일봉 공급원이 사이트 빌드 경로에 없습니다(네트워크 호출은 추가하지 않음). 차트 증거 파일의 일봉은 수정주가 기준 대조 전에는 같은 단위로 쓸 수 없어 연결하지 않았습니다. `atr_loader`를 주입하면(`atr_loader_from_bars`가 `wilder_atr`로 계산) 같은 카드 계산이 ATR 손절을 반영합니다.
- `EARNINGS_DATE`: 행 자체의 연구 증거(`earnings_date`, `event_guard`)에 날짜가 있을 때만 확인됩니다.
- `MARKET_REGIME`: 전략 페이지의 시장 페이로드에 레짐 값이 없거나 알려진 상태(`UPTREND`·`UNDER_PRESSURE`·`CORRECTION`)가 아니면 미확인입니다.
- `RECENT_STOP_OUT_24H`: 계좌 스냅샷에 최근 손절 매도 이력이 없습니다(플랜이 거절한 스냅샷은 이 확인에도 쓰지 않습니다).
- `TRACK_RECORD`: 신호 유형별 성적 자료가 없습니다.

## 화면

시장 탭 상단(종목 카드 위)에 `order_card_summary`(카드 수, 신규 매수 예산·배분·잔여, 확인하지 못한 항목, 메모, `카드 계산 실패`·`설정 미확인` 경고)가 나옵니다. 페이지 자신의 게이트(`planBlocked`, 행의 RECHECK·RESEARCH, Work 준비 상태 포함)가 막으면 주문 카드 블록은 `현재 주문 없음 · 장중 조건 재확인`만 보여 주고 주문 가능 후보 상태, 수량, 지정가 예시, 예산 줄을 숨깁니다. 요약 줄과 전략표의 `오늘 할 일` 줄, 요약 블록도 같은 문구로 바뀝니다. 빌드 시점에 막힌 카드(`execution_blocked`)도 같게 보입니다. 종목 카드 상단에 배지, 실행 상태 아래에 "주문 카드" 블록(상태, 오늘 할 일, 수량·가격·위험, 예산 잔여 기준, 체크리스트, 과거 성적)이 나옵니다. 배지·체크리스트에 객체가 아닌 값이 섞여 있어도 건너뜁니다. 전략 요약표의 전략 칸에는 `오늘 할 일 · … · 상태` 한 줄이 붙습니다. 모든 텍스트는 이스케이프되며 인라인 이벤트 핸들러는 없습니다.
