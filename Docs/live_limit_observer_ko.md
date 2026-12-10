# 실계좌 한도 관찰기 (live limit observer)

관찰 전용 기록기다. PRISM 추종 후보마다 "실계좌였다면 `live_guardrails.evaluate_new_entry`를 통과했을까"를 기록한다. 주문을 보내거나 대기열에 넣거나 승인하거나 바꾸거나 막지 않는다. 실계좌 경로(`mode=kis_live`, `LIVE_PROMOTION_GATE_BLOCKED`)와 `prism_autotrader.py`, L0 정책 해시는 건드리지 않았다.

## 무엇을 기록하나

- 위치: `<state>/autotrader/live-limit-observations/<market>/<YYYY-MM-DD>.jsonl` (날짜는 시장 현지 날짜). 같은 폴더의 `.lock`은 단일 기록자용 잠금이다.
- 이 폴더 밖(아카이브, 사이트, `strategy.json`, `public.json`, 게시되는 영수증, Telegram)에는 아무것도 쓰지 않는다.
- 한 줄 = 후보 하나의 판정. 필드: `observed_at`, `market`, `ticker`, `source`(`shadow` | `vts_follow`), `baseline_id`, `would_pass`(true/false/null), `resized`, `decision_status`(ALLOW/RESIZE/BLOCK), `reason_codes`, `binding_limit`, `quantity`(주), `suggested_quantity`(주), `risk_pct_of_cap`(위성 한도 대비 %), `quantity_basis`, `snapshot_age_seconds`, `stale_for_live`, `loss_limits_observed`.
- 금액(KRW/USD 잔고, NAV, 현금, 노출 금액)은 어떤 필드에도 없다. 주 수와 퍼센트, 불리언, 코드만 있다.

## 판정 의미

- `would_pass: true` = 평가기가 `ALLOW`를 낸 경우만. `RESIZE`(수량을 줄여야 통과)는 `would_pass: false`, `resized: true`이고 `suggested_quantity`를 함께 적는다.
- `would_pass: null` = 판정 불가. 이유는 `reason_codes`: `LIVE_LIMITS_UNAVAILABLE`(한도 파일이 없거나 형식이 틀리거나 `effective_at` 전이거나 필수 한도가 비어 있음), `ACCOUNT_STATE_UNAVAILABLE`(보관된 실계좌 스냅샷 또는 USD 환산용 환율이 없음), `STOP_UNAVAILABLE`(손절가 없음), `SIZING_UNAVAILABLE`(진입가 또는 수량을 정할 수 없음), `OBSERVER_ERROR`(평가 중 예외). 추측으로 채우지 않는다.
- 시장이 `allowed_markets`에 없으면(현재 US만 허용) KR 후보는 `would_pass: false`, `MARKET_NOT_ALLOWED`. 평가기가 같은 답을 내는 경우이며, 이때는 계좌·수량 정보가 없어도 기록한다.
- `binding_limit`은 평가기가 낸 첫 사유 코드다(`TRADE_RISK_LIMIT`, `CAPITAL_LIMIT`, `SYMBOL_WEIGHT_LIMIT`, `DAILY_BUY_LIMIT` 등). 여러 한도가 걸리면 가장 빡빡한 것이 아니라 평가기의 나열 순서상 첫 번째다.
- 신선도: 평가는 스냅샷의 관측 시각을 기준으로 한다(그래서 `STALE_ACCOUNT_STATE`로 막히지 않는다). 후보 시각과 스냅샷 관측 시각의 차이를 `snapshot_age_seconds`(소수 3자리), 한도의 `max_snapshot_age_seconds`(기본 120초) 초과 여부를 `stale_for_live`로 따로 적는다. 비교는 정확한 시간차로 하므로 120.5초는 stale이다. 결과는 "그 계좌 상태를 전제로 하면 통과했을까"이며 `stale_for_live: true`면 실제 주문 시점에는 새 스냅샷이 필요하다. 보관된 스냅샷은 최소 한 번의 실행만큼 오래된 것이라 `stale_for_live`는 거의 항상 true다. 즉 `would_pass: true`는 대부분 "그 오래된 상태를 전제로 하면 통과"이며 실주문 시점의 통과를 뜻하지 않는다.

## 계좌 상태와 가정 (읽을 때 주의)

- 계좌 스냅샷은 `trade_plan_sources.load_trade_plan_sources`가 읽는 같은 정확-실행 스냅샷(보관소의 최신 성공 실행)을 읽기만 한다. 새 API 호출은 없다. 스냅샷은 KRW 기준이라 US는 스냅샷 안의 브로커 환율로 USD 환산한다. 환율이 없으면 `ACCOUNT_STATE_UNAVAILABLE`.
- 위성 슬리브는 한도(`satellite_cap_*`)만큼 자금이 있고 아직 사용한 금액이 없는 것으로 평가한다(노출 0). 기존 실계좌 보유는 위성 노출로 세지 않는다.
- 일일 신규 매수 수는 같은 날 이 관찰기가 직전까지 `would_pass: true`로 판정한 서로 다른 종목 수다(실제로 샀다면 센 값).
- 손실 한도(일 손실, 낙폭)는 NAV 시점이 하나뿐이라 실제로 관찰하지 못한다. 항상 `loss_limits_observed: false`.
- 수량: 후보에 `quantity`가 있으면(shadow 원장 보유 항목) 그대로, 없으면(VTS 후보 영수증) `한도 ÷ 슬롯 수(min(10, max_slots)) × slot_fraction ÷ 진입가`의 내림값을 쓰고 `quantity_basis: slot_fraction_of_cap`으로 표시한다. 1주 미만이면 `SIZING_UNAVAILABLE`.

## 후보 출처와 연결 지점

- `vts_follow`: `<lane>/<market>-vts-candidates.json`의 `entries`(생성 후 10분 이내, 만료 전). `demo_runtime.advance`가 `_follow_candidates` 직후 `_observe_live_limits`를 호출한다. 이 호출은 자체 `try/except`로 모든 예외를 삼키고, `result`와 주문 경로에 아무것도 쓰지 않는다.
- `shadow`: `<archive>/paper/autotrader.sqlite`의 `autotrader_positions`(mode=shadow, 당일 진입분)를 읽기 전용으로 읽는다. `prism_autotrader.py`는 수정하지 않았다. 대기 중인 진입(`autotrader_pending_entries`)은 수량이 없어 읽지 않는다.
- 후보 수는 틱·시장당 두 출처를 합쳐 50개, 하루 파일은 2 MiB 상한(초과하면 더 기록하지 않음). 같은 (종목, 출처, baseline)의 판정이 직전과 같으면 다시 쓰지 않는다.
- 활성 조건: 팔로우 모드(`shadow`/`kis_vts`)이고 후보 생산에 blocker가 없으며 `<state>/autotrader/live-limits.json`이 존재할 때. 이 파일이 없으면 아무 파일도 만들지 않는다. 파일은 읽기만 한다.
- 별도 스위치는 없다. 운영 `<state>/autotrader`에 실제 `live-limits.json`이 이미 있으므로, 배포 후 첫 VTS 팔로우 틱부터 기록이 자동으로 시작된다. 멈추려면 그 파일 이름을 바꾸거나(읽기 전용 소비자라 내용은 건드리지 않는다) 팔로우 게이트(`prism_candidate_gate`)를 끄면 된다.
- 지연 한도: 보관소 스캔(`locate_account_run`)은 평가할 후보가 있을 때만, 시장당 120초에 한 번(모듈 내 캐시, 실패도 캐시)만 한다. 예외는 밖으로 나가지 않는다.
- 일일 신규 매수 수는 그날 파일에서 한 번이라도 `would_pass: true`였던 서로 다른 종목 수다. 이후 null·차단 행이 앞선 통과를 지우지 않는다.
- 한도 파일의 JSON 실수는 문자열로, 정수값 실수(`max_snapshot_age_seconds: 120.0`)는 정수로 바꿔 읽는다. 소수·음수·0·NaN 나이 한도는 `INVALID_LIMITS`(`LIVE_LIMITS_UNAVAILABLE`과 함께 기록)로 fail-closed. 한도가 불완전하면 `MARKET_NOT_ALLOWED`보다 `LIVE_LIMITS_UNAVAILABLE`이 먼저다.

## 요약 읽기

```
python -m tradingagents.execution.live_limit_observer summary --state-dir <state> [--date YYYY-MM-DD]
```

`{"markets": {...}, "stale_for_live_count": N, "note": ...}` JSON을 출력한다. 시장별로 날짜, 후보 수, `pass`(=`pass_fresh`+`pass_stale`), `resize`, `blocked`, `unknown`, `stale_for_live_count`, 상위 사유 코드(상위 5개)가 있다. 후보당 마지막 판정만 센다. `pass_stale`은 오래된 스냅샷 기준 통과이므로 "그 상태를 전제로 한" 통과일 뿐 주문 시점의 통과가 아니다(`note`에도 적혀 있다). 금액은 없다. `--date`를 생략하면 시장별 최신 파일을 쓴다.

## 하지 않는 것

주문 전송·큐잉·승인·차단, 실계좌 자격 증명 사용, 네트워크·브로커 호출, `live-limits.json`·정책·HALT·원장 수정, 금액 기록과 게시.
