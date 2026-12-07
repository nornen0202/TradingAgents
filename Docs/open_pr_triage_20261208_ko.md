# 열린 PR 정리안과 L0 정책 해시 기록 (2026-12-08)

검토 기준은 2026-12-08 07:42 KST에 수집한 PR 정보와 `fork/main`의 `c30585137`이다. 보관된 `git merge-tree` 결과는 네 건 모두 종료 코드 0으로 텍스트 충돌이 없었다. 병합 결과 트리를 `fork/main`과 비교하고, 겹치는 기능은 후속 커밋과 연구 문서에서 확인했다. 당시 PR 헤드의 CI `unit`·`browser`·`test`는 모두 통과로 기록돼 있다. 현재 GitHub 상태와 병합 후 CI는 미확인이다.

## PR별 권고

| PR · 검토 헤드 | 텍스트 충돌 | `main`에 반영된 내용과 남은 차이 | 남은 가치 | 권고 |
|---|---|---|---|---|
| [#570](https://github.com/nornen0202/TradingAgents/pull/570) · `ea2f10d8c` | 없음 | `main`에는 #553 장기 연구와 #569 종가 기반 하이브리드 결과·러너가 이미 있다. C3(#613)은 shadow 정책의 일봉·분봉 체결 민감도를 비교한다. #569의 동일한 목표 비중을 관측 종가와 다음 거래 가능 시가에 적용한 감사와 동결 입력 영수증은 `main`에 없다. | 같은 하이브리드 신호에서 체결을 관측 종가에서 다음 시가로 바꿨을 때 미국 −1.57%p, 한국 +8.72%p의 누적수익 차이가 난 사후 비교를 보존할 수 있다. | **재작업.** 감사 보고서·고정 계획·결과를 연구 기록으로 가져오는 범위부터 검토한다. 재현 코드가 필요하면 실험 진입점을 별도로 두고 #569 기본 출력의 동등성을 확인한다. |
| [#574](https://github.com/nornen0202/TradingAgents/pull/574) · `41df88f75` | 없음 | #570의 `ea2f10d8c` 위에 쌓여 있어 현재 `main`에 병합하면 자체 9개 파일 변경에 #570 변경도 포함된다(총 14개 파일). `main`의 #582 및 C4(#614)는 규칙 진입·LLM 거부·지수 대조와 노출 집계를 이미 다룬다. #574의 코어 ETF·위성 돌파와 배분식 대조는 다른 유니버스·수량 규칙의 역사 실험이다. | 고정 배분에서 미국 59건·한국 51건, 기존 위성 배분식에서 62건·56건의 적격 매수에 연결된 당시 LLM 판단이 각각 0건이었다는 증거 공백을 남긴다. | **닫기.** 돌파·배분 대조와 거부권 분모 0건은 #570 후속 연구 기록에 요약한다. 전진 거부권 효과는 사전등록 L2·L3에서 평가한다. |
| [#576](https://github.com/nornen0202/TradingAgents/pull/576) · `4b7255087` | 없음 | #577(`7237210eb`)에 중복 쓰기 절감·시세 요청 전 비교 준비·완료 실행 재기록 방지 구현(`381cb6a6c`)과 완료 시각 검증 테스트(동일 패치 `023e98809`)가 반영됐다. 보관된 병합 결과 트리와 `main` 트리의 해시가 동일하다. | PR 본문의 재생 계측은 중복 쓰기를 줄인 뒤에도 두 코호트의 다음 정분 시점에 신선한 행이 0/30으로 추정됐다는 기록을 남긴다. | **닫기.** 병합으로 추가되는 파일 변경이 없다. |
| [#602](https://github.com/nornen0202/TradingAgents/pull/602) · `ee62e4efb` | 없음 | `AGENTS.md`에는 공통 저장소 규칙이, 로드맵에는 역할 분담이 있다. `main`의 Codex LLM 어댑터는 TradingAgents 분석용이며, Claude의 세션 시작 훅·저장소 스킬·`CLAUDE.md`는 PR에서 새로 추가된다. 수집된 리뷰 요약에는 미해결 지적이 있고 세부 내용은 미확인이다. | Claude 세션에서 저장소 규칙을 공유하고 Codex로 구현·교차 검토를 요청하는 공통 진입점을 제공한다. | **재작업.** 역할 문서와 클라우드 훅을 분리해 검토한다. 샌드박스를 사용할 수 없으면 실행을 중단하도록 하고, `--worktree` 옵션이 실제 격리 작업 트리를 만들도록 수정하거나 옵션을 제거한다. 인증 초기화 검토와 미해결 리뷰 확인 후 다시 판단한다. |

#570의 원래 Yahoo 응답 빈티지는 미확보였고, 다음 시가도 일봉으로 근사했다. #570·#574가 보고한 전향 표본은 0일이다. #574의 정량 곡선과 거부권 적용 곡선이 같았던 구간은 거부권 효과를 추정할 수 없다. [기존 #553 연구](quant_research_ko.md) · [#569 공개 결과](HYBRID_QUANT_BACKTEST_20261125.json) · [C3 분봉 재생](minute_replay_ko.md) · [기존 진입 레인](benchmark_lanes_promotion_ko.md) · [L2·L3 사전등록](lane_preregistration_and_r5_r6_spec_20261208_ko.md)

## 소유자 실행용 L0 정책 해시 기록

최신 `main`을 받은 저장소 루트에서 실행한다(`policy_history` 모듈이 없는 오래된 체크아웃에서는 실패한다). `$l0Runtime`에는 운영 정책의 `autotrader` 폴더를 포함하는 런타임 루트를, `$l0EffectiveAt`에는 해당 정책이 실제로 적용된 시각을 UTC 오프셋이 포함된 ISO 8601 형식으로 입력한다. 현행 설정이 시즌 시작 때부터 유효했다는 근거가 있을 때만 시즌 시작 시각을 사용한다. [운영 준비도 문서](autotrading_readiness_ko.md) · [CLI 소스](../tradingagents/execution/policy_history.py)

```powershell
$l0Runtime = Read-Host '운영 런타임 루트의 절대 경로'
$l0EffectiveAt = Read-Host 'L0 정책 적용 시각 (ISO 8601, UTC 오프셋 포함)'
python -m tradingagents.execution.policy_history record `
    --enabled-json (Join-Path $l0Runtime 'autotrader\enabled.json') `
    --history (Join-Path $l0Runtime 'autotrader\policy-history.json') `
    --effective-at $l0EffectiveAt
```

`--market`을 생략하면 양 시장 공통 기록이 된다. `record`는 `enabled.json`의 정책 필드(`live_orders_confirmed` 제외)를 재현과 같은 방식으로 해시한다. 마지막 적용 해시와 다르면 지정한 이력 파일에 기록하고 `RECORDED`를, 같으면 `UNCHANGED`를 출력한다. 적용 시각을 생략하면 첫 기록에는 유효한 `season_started_at`을, 그 시각이 없거나 이후 기록이면 실행 시각을 사용한다. 이 명령은 L0 대조군의 정책 해시를 기록한다. R6 사전등록 파일 해시와 분석 모델 식별자는 별도 후속 작업이다. [R6 명세](lane_preregistration_and_r5_r6_spec_20261208_ko.md) · [R12 지시서](roadmap_execution_model_plan_20261208_ko.md#r12--정책-이력의-모델-식별자와-판단-일치율)
