# 검증 통과 후 국내·미국 KIS 전략 지속 모의매매

기존 TradingAgents 실행 판단과 주문 제안을 전용 KIS 모의계좌에 연결한다. 별도 Workbench나 새로운 투자 판단 모델은 만들지 않는다. 실계좌 자동 주문은 비활성으로 유지한다.

## 활성화 조건과 기존 기능의 연결

`LocalAutomation-strategy-kis`가 매분 실행된다. 국내·미국별로 기존 유한 검증 캠페인의 주문 접수·체결·취소가 모두 확인되어야 신규 전략 주문을 허용한다. 화면의 성공 표시만 신뢰하지 않고 원래 캠페인 상태, 불변 주문 조건, SQLite 브로커 관측, 모의계좌 소유자 식별값을 다시 대조한다. 모의 키·계좌가 바뀌면 기존 검증으로 활성화하지 않는다.

기존 `decision_bundle_v2.json`과 `portfolio-private/proposed_orders.json`을 `archive_paper.build_step`으로 읽는다. 성공 완료된 실제 분석, 현재 실행 가능 판정, 같은 종목·방향의 명시적 제안, 원래 발행·관측·만료 시각을 모두 요구한다. 새로운 시세를 가져와 오래된 판단을 새 판단으로 바꾸지 않는다. 실행 신호·가격·계좌의 120초 기준과 원래의 더 이른 만료를 보존한다.

방향은 기존 STARTER/ADD/BUY, REDUCE/EXIT/TAKE_PROFIT 실행 판단을 따른다. 주문 수량은 기존 제안 이하이며, 모의계좌의 실제 가용 현금·매도 가능 수량·집중도와 다음 초기 한도로 제한한다.

| 항목 | 국내 | 미국 |
|---|---:|---:|
| 지정가 주문당 한도 | 10만원 | 500달러 |
| 일일 신규 매수 합계 상한 | 30만원 | 1,000달러 |
| 일일 원주문 수 상한(신규 매수 기준, 전송된 주문 합계) | 3건 | 3건 |
| 일일 매도 주문 상한(위험 축소, 폭주 방지용) | 10건 | 10건 |
| 종목 집중도 상한 | 35% | 35% |

매도는 신규 매수의 3건 예산과 1% 가격 이탈·스프레드 제한에 막히지 않는다(지정가는 호가 기준 5%까지, 매수는 1%). 브로커가 거부했거나 전송되지 않은 시도는 예산을 쓰지 않는다. 한 종목의 호가 문제는 다른 보유 종목의 위험 축소를 막지 않는다.

1주 가격이 주문 한도보다 높으면 주문하지 않는다. 미국은 명시적 제안 수량이 없을 때 날짜 있는 증권사 기준환율로 원화 제안 예산의 달러 한도를 계산한다. 확인할 수 없으면 차단한다. 실제 자금은 모의계좌 USD 현금만 사용하며 자동 환전·신용·공매도·시간외·시장가 주문은 하지 않는다. 허용 종목은 기존 포트폴리오 관심목록으로 고정하며, 미국 거래소는 날짜 있는 해당 거래소 시세 응답으로 확인한다.

## 주문의 지속 운용

시장당 한 번에 전략 주문 하나만 미완료 상태로 유지한다. 기존 주문부터 대조하고 신규 후보는 위험 축소 매도를 먼저 검토한다. 같은 실행 보고서·종목·방향은 영구 식별자로 한 번만 소비한다. 네트워크 전송 전에 시도를 저장하며, 재시작 후 UNKNOWN이나 전송 직전 중단 기록을 다시 보내지 않는다.

미체결 잔량은 5분 경과, 장 마감 10분 전, 중지 설정 또는 검증 조건 상실 시 취소를 확인한다. 취소 요청 접수와 실제 취소 확인은 별도 상태다. 부분체결은 누적 수량·금액의 변화를 검증하고 중복 합산하지 않는다. 이전 거래일의 미완료 주문은 대조 결과가 확정될 때까지 신규 주문을 막는다. 통신 오류·조회 제한·불명확한 응답은 숨기지 않고 대기/차단으로 표시한다.

전략이 실제로 매수해 확인한 수량까지만 매도한다. 연결 검증용 주문, 수동 보유분, 기존 내부 가상체결은 전략 보유 수량과 성과에 넣지 않는다. 기존 내부 모의매매 작업과 원장은 계속 독립적으로 운용된다.

## 투자자가 확인하는 화면

기존 `http://127.0.0.1:8766/`의 **KIS 전략 지속 모의매매**에서 시장별 검증 통과 여부, 최근 점검, 대기·차단 이유를 확인한다. 주문 표에는 종목·원래 전략 실행 ID, 매수/매도, 주문/체결 수량, 지정가/실제 누적 평균 체결가, 주문 상태, 취소 접수/확인, 마지막 관측 시각이 나온다. 계좌번호·키·토큰·브로커 주문번호는 공개하지 않는다. 화면은 읽기전용이다.

성과는 해당 전략의 **확인된 매도 대금 − 매수 대금 + 남은 전략 보유 수량의 최신 시세 평가**다. 국내 KRW와 미국 USD를 분리하고 최근 확인한 평가 이력을 보존한다. 지정가를 실제 체결가로 대체하지 않는다. 누적 체결 금액이 없거나 시세가 오래됐으면 현재 손익은 미확인으로 표시하며, 이전에 확인한 평가 기록은 원래 시각으로 보여 준다. 비용과 정산을 확인하지 않았으므로 순손익·계좌 전체 수익률·정산 성과로 표현하지 않는다.

## 운영·검증

설치: `tools/install_kis_strategy.ps1 -EnableDemoStrategy`. 기존 분석·발행·내부 모의매매·유한 검증 작업의 주기는 바꾸지 않는다. 작업은 `fork/main`의 불변 소스 스냅샷을 사용한다. 설정은 `.runtime/local-automation/kis-strategy/enabled.json`의 `KIS_DEMO_STRATEGY`, 명시적 활성, 실주문 비활성을 모두 요구한다.

신규 주문 중지: `.runtime/local-automation/kis-strategy/HALT`. 중지 중에도 기존 주문의 대조·취소 정리는 진행한다. 유한 검증의 HALT도 신규 전략 주문을 차단한다. 상태·원장을 지워 재실행 한도나 불명확한 주문을 우회하지 않는다.

실제 운영 결과는 `archive/paper/kis-strategy-runtime.json`, 시장별 `kis-strategy/*-strategy.sqlite`, 예약 작업 완료 기록과 화면을 대조한다. 로그에는 상태·시각·횟수만 기록한다. 기존 이 채팅 후속 점검이 정규장 검증 이후 지속 전략 매매의 신호 연결, 차단 이유, 실제 주문·체결·취소, 성과 근거를 확인해 보고한다. PC 전원과 Windows 로그인이 필요하고 채팅 후속 보고에는 Codex 앱 실행이 필요하다.

## 2026-11-25 운영 경로와 관측

`LocalAutomation-refresh-kis`는 기존 경량 갱신으로 새 시세를 수집한다. Windows 설치 도구 `tools/install_kis_execution_refresh_task.ps1 -EnableExecutionRefresh`는 기존 및 신규 생산자 락을 확보한 뒤 활성화한다. 예약 오버레이와 Work 직전 갱신도 같은 시세 생산자 락을 사용한다. 일반 연구나 알림이 생산 중이어도 경량 갱신을 진행한다. 원복할 때는 새 작업을 먼저 비활성화하고 기존·신규 락에 실행이 없을 때 `execution-refresh-enabled.json`의 `enabled`를 `false`로 설정한다.

로컬 조회 화면 `http://127.0.0.1:8766/`은 갱신 원본의 거래일과 완료 시각, 정상 전략이 실제 선택한 원본, 관측 자료의 경과 시간과 신선도, 전략 신호와 현금·수량 검사를 표시한다. 실현·미실현 손익과 수수료·세금·환전 비용은 정산 근거가 확인된 범위에서 거래 통화로 표시한다.

정상 모의 전략 알림은 기존 개인 Telegram 수신 설정을 사용한다. 로컬 `notifications/kis-strategy-enabled.json`에 `mode=KIS_DEMO_STRATEGY`, `enabled=true`, `real_orders_enabled=false`, 오프셋이 있는 `enabled_at`이 필요하다. 확인된 체결 진행, 대사 오류와 정산을 확인한 실현 순손익을 알린다. 전송 전 거절이나 연결 실패는 재시도할 수 있다. Telegram 요청 이후 영수증을 잃은 경우 `DELIVERY_UNKNOWN`으로 기록하고 원래 이벤트를 보류한다. [Telegram Bot API](https://core.telegram.org/bots/api#sendmessage)

실전 준비 검사는 별도 `kis-live-readiness` 폴더의 승인 문서, 계좌 범위, 거래일, 호가, 현금과 수량 한도를 검사하고 구성 해시와 결과를 기록한다. `kis_live_readiness.preview`는 가상 계좌 값으로 KR·US 실전 API 요청 양식을 검증하는 오프라인 계약이다. 현재 운용의 실계좌 호스트 주문 요청 수는 0이다. [KIS API 규격](https://apiportal.koreainvestment.com/apiservice)

2026-10-18은 휴장이므로 실제 장중 체결·취소·성과는 이후 정규장 관측으로 확인해야 한다. 오프라인 검증은 두 시장의 실제 전송 계층을 모의 HTTP 응답으로 실행하고, 승인 전 무통신, 실제 조건 충족 후 주문, 재시작/중복/응답 유실, 부분체결/취소, 미래·누락·잘못된 시각, 계좌 불일치, 모의 자금·보유 한도, 금액 누락·역행, 화면의 과거 시점 필터링을 확인한다.

체결 금액 필드는 KIS 공식 [국내 주문체결 조회](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/domestic_stock/inquire_daily_ccld/chk_inquire_daily_ccld.py)의 `tot_ccld_amt`, [미국 주문체결 조회](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/overseas_stock/inquire_ccnl/chk_inquire_ccnl.py)의 `ft_ccld_amt3`를 사용한다. 해당 값과 체결 수량·원주문 조건이 검증되는 경우에만 금액 성과에 반영한다.

## 2026-10-19 정규장 운영에서 확인한 보완

- Windows 예약 작업은 Codex MSIX 앱의 가상화된 LocalAppData 저장소를 공유하지 않을 수 있다. 이번 운영에서는 앱 안에서 보이던 DPAPI 설정이 예약 작업에서는 존재하지 않았다. 사용자 범위 DPAPI 암호문만 실제 사용자 저장소에 복사하고, 예약 작업과 동일한 실행 계정에서 국내·미국 설정 복호화와 브로커 생성까지 검증했다. 평문 키를 저장하거나 계좌 정보를 출력하지 않았다.
- 국내 VTS는 취소 완료 후 원주문에 `cncl_yn=N`, `cncl_cfrm_qty=1`, 잔량 0을 반환하고, 별도 취소 주문 행에 `cncl_yn=Y`를 표시했다. 원주문의 확인 취소 수량과 원주문 수량·체결·잔량이 일치할 때만 취소 완료로 해석한다. 잔량 0만으로는 취소로 간주하지 않는다. 기존 주문 식별자와 원장을 유지한 읽기 조회로 복구하며 재주문하지 않는다.
- [KIS 공식 일별주문체결조회 예제](https://github.com/koreainvestment/open-trading-api/blob/main/examples_llm/domestic_stock/inquire_daily_ccld/chk_inquire_daily_ccld.py)의 취소확인수량 별칭 `cnc_cfrm_qty`도 지원한다. 두 필드가 함께 오면 값이 같아야 한다. 누락·음수·비정상 형식·불일치·미래 또는 잘못된 주문시각은 검증을 우회할 수 없다.

## 2026-12-09 VTS 전략 원본 신선도 240초 (소유자 결정)

- 소유자가 2026-12-09 14:30 KST에 결정했다. 오버레이 원본이 약 150~180초마다 갱신되어 120초 기준에서는 틱의 절반이 `SOURCE_SIGNALS_EXPIRED_OR_UNDATED`로 막혔다. VTS(모의계좌) 전략 주문 경로(`allocation_mode == KIS_DEMO_STRATEGY_NATIVE`)에 한해 원본 관측 신선도 창을 240초(엄격히 미만)로 늘렸다. 상수는 `demo_runtime.STRATEGY_SOURCE_MAX_AGE_SECONDS`이다.
- 실계좌 경로(`kis_live*`, `paper_runtime`, `refresh_runtime`, `source_handoff`, `prism_candidate_runtime` 등)와 `ARCHIVED_PROPOSALS` 모드는 기존 120초를 유지한다. `diagnose_source`와 `demo_strategy_plan.plan`의 기본값은 120초이다.
- 주문 시점 검사(호가·시세 120초, 상·하단 호가 확인, `recheck_entry`의 실시간 호가 재검증, 계좌·환율 신선도, 일일 한도, 장 시작·마감 경계)는 바뀌지 않았다. 보관된 진입 증거의 시세 나이는 같은 240초 창을 쓰되, 저장된 계획의 `quote_max_age_seconds` 검증(120초 이하)은 그대로이다.
- 제출 단계: `kis_paper*.submit`의 신호 나이(`available_at`) 검사는 브로커 인스턴스 속성 `signal_max_age_seconds`(기본 `None`=정책의 120초)로 분리했다. `demo_runtime.advance`가 VTS 전략 경로에서만 240초로 설정하며, 허용 범위는 정책 시세 나이 이상 240 이하의 정수이다. 불변 `PaperOrderPolicy`와 저널에 묶인 정책 행은 바뀌지 않는다. 시세·계좌 나이와 주문 마감(`deadline`)은 계속 120초 기준이다. 이전에 알려졌던 제출 단계 BLOCKED 제한은 해소되었다.

## 2026-12-09 VTS 레인의 PRISM 후보 추종(follow-shadow) (소유자 결정)

- 소유자가 2026-12-09 15:21 KST에 결정했다("shadow 유지, 모의 계좌가 추종"). 자동매매(`autotrader/enabled.json`)는 `mode=shadow` 그대로 가상 매매를 계속하고, VTS(모의계좌) 전략 레인이 같은 연구 결과에서 같은 `evaluate_prism_buy_gate`로 후보를 직접 만들어 모의계좌에 주문한다. 지금까지 PRISM 후보 경로는 자동매매 정책이 `kis_vts`일 때만 동작했고, 그 모드에서는 shadow 매매가 멈췄다.
- 동작: `kis-strategy/enabled.json`의 `prism_candidate_gate`가 `true`이고 자동매매 정책이 `shadow`(활성, `live_orders_confirmed=false`)이면, VTS 틱이 시장별로 한 번 대사 직후·계획 전에 `prism_candidate_runtime.produce(..., follow_shadow=True)`를 호출한다. 후보는 VTS 전략 저널(`kis-strategy/*-strategy.sqlite`)이 이미 보유한 종목을 제외하고, 보유 1주 로트의 위험 청산 힌트를 함께 만든다. 생산 실패는 `candidate_production.blockers`에 기록될 뿐 틱, 대사, 기존 청산 경로를 멈추지 않는다.
- 쓰는 파일은 `autotrader/` 아래의 `<market>-vts-candidates.json`(추가 필드 `follow_mode: "shadow"`), 같은 이름의 `.lock`, `forward-observations/<market>/*.json`(관측 전용) 뿐이다. shadow 모드의 자동매매는 이 파일들을 읽거나 쓰지 않고(대시보드 오버레이도 `kis_vts`일 때만 읽음), 자동매매 정책·원장(`paper/autotrader.sqlite`)·상태 파일은 건드리지 않는다. 자동매매 정책이 `kis_vts`이면 기존처럼 자동매매가 유일한 생산자이며 전략 틱은 후보 파일을 다시 쓰지 않는다.
- 거부·차단: 자동매매 정책이 `kis_live`이면(확인 여부와 무관) 후보를 만들거나 인가하지 않고 시장 결과를 `BLOCKED`(`PRISM_FOLLOW_LIVE_POLICY_REFUSED`)로 남긴다. `enabled=false`, `live_orders_confirmed=true`는 비활성(`PRISM_FOLLOW_POLICY_INACTIVE`), `kill_switch=true`는 관측만 하고 전송을 막으며(`KILL_SWITCH_ACTIVE`), `autotrader/HALT`는 생산과 후보 인가를 모두 멈춘다(`PRISM_CANDIDATE_HALTED`). 정책 파일을 읽을 수 없으면 `PRISM_FOLLOW_POLICY_UNVERIFIED`로 기록하고 후보를 인가하지 않는다.
- 한도는 바뀌지 않았다: 1주 수량, `native_order_limits`·`native_daily_buy_limits`의 주문·일일 금액 한도, 세션당 신규 진입 1건(`DAILY_NEW_ENTRY_LIMIT`), 하루 3주문, 주문 시점 120초 시세·일자 확인 상·하단 호가·`recheck_bridged_entry`, `buy_max_premium_pct` 추격 상한, `kis-strategy/HALT`·`kis-validation/HALT`·`autotrader/HALT`를 포함한 `order_halt_paths`, `real_orders_enabled=false`, 계좌 `environment == "demo"`.
- 관측: `archive/paper/kis-strategy-runtime.json`의 시장별 `follow_mode`(`shadow`|`kis_vts`|`null`)와 `candidate_production`(생산자, 대기 진입 수와 종목, 제외 사유, 위험 청산 후보 수, blockers).
- 활성화: 병합 후 소유자가 `kis-strategy/enabled.json`에 `"prism_candidate_gate": true`를 설정한다(이 변경에서는 편집하지 않았다). `allocation_mode`가 `DEMO_NATIVE_ONE_SHARE_V1`이고 시장별 native 한도가 묶여 있어야 한다(기존 검사).
- 비활성화·원복: 같은 키를 `false`로 되돌리거나 삭제한다. 키가 없거나 `false`이면 이 변경 이전과 같은 경로이다(후보 생산·정책 읽기·추가 결과 필드 없음). 즉시 멈추려면 `autotrader/HALT`를 만든다. `autotrader/enabled.json`, shadow 시즌, L0 정책 해시(`565e9ec1…083e6`)는 이 기능과 무관하며 바뀌지 않는다.
