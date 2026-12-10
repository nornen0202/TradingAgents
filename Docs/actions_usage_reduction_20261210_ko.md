# Actions 실행 횟수 재집계와 추가 절감안 (2026-12-10)

이 문서는 #636(2026-12-08 병합) 이후의 실행 횟수를 다시 세고, 추가로 줄일 수 있는 곳을 정리한다. 이 PR이 바꾸는 것은 CI와 CodeQL의 트리거뿐이다. 알림 묶음 발송은 설계만 적고 구현하지 않았다.

## 1. 집계 방법
- `gh api repos/nornen0202/TradingAgents/actions/runs`로 집계했다.
  - 기간 A: `created>=2026-12-08` (2026-12-10 13:00 KST 기준, 약 2.6일).
  - 기간 B: 최근 1,000건. API 상한 때문에 실제 범위는 2026-11-23 ~ 2026-12-10, 약 17일이다.
- 실행 시간은 run의 `updated_at - run_started_at`(벽시계)이다. 과금 분은 확인하지 못했다(미확인).

## 2. 결과

### 기간 A (12-08 이후, 129건)

| 워크플로 | 이벤트 | 건수 | 벽시계 분 |
|---|---|---:|---:|
| CI | push(main) | 20 | 561 |
| CI | pull_request | 20 | 528 |
| CodeQL | pull_request | 20 | 50 |
| CodeQL | push(main) | 20 | 42 |
| Mobile Notifications | workflow_dispatch(로컬) | 22 | 23 |
| Mobile Notifications | workflow_run | 7 | 2 |
| pages build and deployment | dynamic | 12 | 29 |
| Daily YouTube Verified Reports | schedule 2 + dispatch 2 | 4 | 174 |
| Daily PRISM Telegram Reports | schedule 1 + dispatch 2 | 3 | 8 |

- 일별 건수: 12-08 48건, 12-09 71건, 12-10(오전) 10건.
- 12-09가 많았던 이유는 PR 11건이 병합됐기 때문이다(#650~#657 등).
- PR 1건마다 실행이 최소 4번 생긴다: PR의 CI와 CodeQL, 병합 push의 CI와 CodeQL. PR에 커밋을 더 올리면 그만큼 더 늘어난다.

### 기간 B (최근 1,000건, 약 17일)

| 워크플로 / 이벤트 | 건수 |
|---|---:|
| CI pull_request | 212 |
| CodeQL pull_request | 204 |
| CI push(main) | 113 |
| CodeQL push(main) | 113 |
| Notifications workflow_dispatch(로컬 PC) | 103 |
| Notifications workflow_run | 92 |
| pages build and deployment | 59 |
| YouTube schedule 49 / dispatch 15 | 64 |
| PRISM dispatch 15 / schedule 13 | 28 |

- 가장 많았던 날은 11-24(223건)이다. 이날은 CI와 CodeQL의 PR 실행이 136건이었다.
- 실행 수의 약 85%가 CI와 CodeQL이다. 이 둘은 개발 PR 수에 비례한다.

## 3. 이 PR의 변경 (머지 보류, 소유자 검토)

| 변경 | 이전 | 이후 | 기간 A 기준 | 기간 B 기준 |
|---|---|---|---|---|
| CI | PR + main push | PR + 평일 1회 main 통합 실행(06:40 KST) + 수동 | push 20건 제거, 평일 실행 약 2건 추가 | push 113건 제거, 약 12건 추가 |
| CodeQL | PR + main push + 월 1회 | PR + 주 1회(월 03:17 KST) + 수동 | push 20건 제거 | push 113건 제거, 약 2~3건 추가 |

- 예상 감소율은 기간 A 기준 약 29%(129건 중 약 37건), 기간 B 기준 약 21%(1,000건 중 약 211건)다.
- 벽시계 시간으로는 CI push 1건이 Windows 3잡, 약 27분이다. 기간 A에서만 약 560분이 줄어든다.
- 배포 영향은 없다. 운영 스냅샷(`tools/run_local_automation.ps1`)은 `fork/main`을 직접 가져오며 CI 결과를 확인하지 않는다(확인함).

### 위험과 완화
- 같은 날 병합한 PR끼리의 의미 충돌은 PR 단계에서 잡히지 않을 수 있고, 다음 평일 06:40 실행까지 늦게 발견된다.
  - 완화: PR은 병합 ref(`refs/pull/N/merge`)로 실행되므로 base가 크게 바뀐 PR은 다시 돌리면 된다.
  - 급하면 `gh workflow run ci.yml --ref main`으로 수동 실행한다.
- CodeQL main 기준선은 주 1회만 갱신된다. PR 스캔은 그대로다.
- 되돌리기: 두 워크플로의 `on:`에 기존 `push` 블록을 복원하면 된다. 이전 값은 git 이력에 있다.

## 4. 알림 발송 묶음 설계 (구현 안 함)

### 현재 구조
- 로컬 PC가 알림 이벤트마다 `gh workflow run tradingagents-mobile-notifications.yml -f local_event_id=<sha256>`을 1회 호출한다(`tools/local_automation_launcher_notifications.ps1` 80행, `tradingagents/notifications/local.py`).
- 워크플로가 Telegram 토큰을 가지고 실제로 전달한다.
- 이벤트 1개가 Actions 실행 1건이다. 기간 B에서 103건, 30일로 환산하면 약 180~190건으로 이전 집계(192회/30일)와 같은 수준이다.

### 안 1: 묶음 dispatch (권장)
1. 이벤트 큐는 지금처럼 쌓는다.
2. 발송기는 최소 간격(예: 15분)마다 대기 중인 이벤트를 최대 N개(예: 10개) 모아 dispatch 1회로 보낸다. 입력은 `local_event_ids`(쉼표로 구분한 hex64 목록)다.
3. 실패 알림과 위험 축소 알림 같은 긴급 이벤트는 즉시 보내고, 그때 대기 중이던 이벤트도 함께 실어 보낸다.
4. 워크플로는 목록의 각 ID를 지금과 똑같이 검증하고 이벤트별로 전달한다. 수신 증거(results)도 이벤트별로 그대로 남긴다.

- 기대 효과: dispatch 실행 50~70% 감소(30일 약 90~130건). 이벤트는 장중에 몰리기 때문이다.
- 비용: 일반 알림이 최대 15분 늦어진다. 묶음 실행 하나가 실패하면 묶음 전체를 재시도해야 한다. 이벤트별 멱등 키가 이미 있어 중복 전달은 막힌다.
- 바꿀 곳:
  - 워크플로 입력 검증(184행 job 조건, 226행 `LOCAL_EVENT_ID`)
  - 발송기의 수신 증거 경로(`dispatches/<key>.json`을 묶음 ID와 이벤트별 상태로)
  - 관련 테스트(`tests/test_local_launcher_notifications.py`, `tests/test_local_automation.py`)

### 안 2: 로컬 직접 발송
- PC가 Telegram에 직접 보내면 알림 dispatch가 0건이 된다.
- 다만 봇 토큰을 로컬에서 쓰게 되므로 자격 증명 사용이 늘어난다. 소유자 승인이 필요하다.
- 권장하지 않는다. 지금 설계는 "토큰은 신뢰된 main 워크플로만 가진다"이다.

### 안 3: workflow_run 후속 알림 정리
- `workflow_run` 92건은 YouTube·PRISM 등 상위 실행이 끝날 때마다 생긴다.
- 상위 워크플로가 자기 마지막 단계에서 직접 알림을 보내게 하면 이 실행을 없앨 수 있다. 다만 상위 워크플로 6개를 모두 고쳐야 해서 범위가 크다.

## 5. 남은 미확인
- 12월 초 Actions가 멈춘 정확한 원인과 임계치. 공개 저장소의 GitHub 호스팅 러너는 분 단위 과금이 없으므로 분 한도는 아닐 가능성이 크지만, 원인은 확인하지 못했다. 소유자가 GitHub 설정(Actions/Billing)에서 중단 사유를 확인해야 한다.
- 과금 분, 동시 실행 상한 도달 여부.
