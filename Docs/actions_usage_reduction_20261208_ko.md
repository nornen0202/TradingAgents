# R0a GitHub Actions 실행량 절감 제안

2026-12-08 03:07 KST에 fork의 Actions가 다시 활성화됐다. 이 제안은 운영 반영과 머지 없이 검토한다. 제공된 최근 30일 TSV 기준으로 대상 네 워크플로의 1,088회 중 **약 71회(6.5%)** 감소를 예상한다. 이 중 32회는 YouTube 예약 실행이 줄면서 함께 줄어드는 모바일 알림 실행이다.

| 워크플로 | 현재 트리거와 호출 경로 | 관측된 실행 수 | 제안 | 30일당 예상 절감 | 위험 | 되돌리기 |
| --- | --- | --- | --- | --- | --- | --- |
| TradingAgents Mobile Notifications | 생산자 6개 워크플로의 `workflow_run: completed`. 로컬 outbox·런처 실패, 운영자 재전송/건조 실행, 클라우드 누락 후속 처리에서 `workflow_dispatch`. | 전체 3,023회, 표본 307회. 완료 이벤트 115회(YouTube 83회, PRISM 32회), dispatch 192회. | 완료 이벤트에 `branches: [main]` 적용. 기존 생산자 목록, 저장소 출처 확인, dispatch 입력 및 재시도 정책 유지. | **직접 0회**, YouTube의 짧은 예약 실행 감소로 **간접 약 32회**. 표본은 모두 main이며 PRISM 후속 32회는 유지. | 새 생산자가 main 밖에서 실행되더라도 현재 출처 정책상 알림 자격이 없으며, 향후 정책을 넓히면 트리거와 검사 조건을 함께 검토해야 한다. | `tradingagents-mobile-notifications.yml`의 `workflow_run.branches`를 제거. 간접 절감은 YouTube cron을 복구하면 함께 되돌아간다. |
| CI | 모든 `pull_request`와 main `push`. 저장소 내 CI 전용 dispatch 경로는 발견되지 않았다. | 전체 1,791회, 표본 351회. PR 243회(취소 89회), push 108회(취소 21회). | main push에서 `Docs/**/*.md`만 바뀐 경우를 제외한다. 테스트·런타임이 직접 읽는 문서와 혼합 변경은 포함한다. 모든 PR, 테스트 단계 및 필수 `test` 체크 유지. | **약 3회**(push의 2.8%, 전체의 0.9%). #600, #606, #607의 main push. | 제외된 문서만 main에 직접 올리면 해당 커밋의 CI 결과가 생기지 않는다. GitHub의 변경 파일 평가 한도에 걸리는 대형 push는 실제 트리거가 경로 집계와 다를 수 있다. 필수 PR 체크에는 경로 필터가 없다. | `ci.yml`에서 `push.paths`를 제거. |
| CodeQL | main 대상 `pull_request`, main `push`, 매주 일요일 18:17 UTC. 저장소 내 CodeQL 전용 dispatch 경로는 발견되지 않았다. | 전체 1,049회, 표본 345회. PR 235회, push 108회, 예약 2회. | main push에서 `Docs/**/*.md`만 바뀐 경우를 제외한다. 정기 검사는 매월 1일 18:17 UTC로 변경한다. main 대상 PR과 코드 변경 push에서 기존 Python `security-extended` 분석 유지. | **약 4회**(문서 push 3회 + 관측 예약 2회에서 월간 예상 1회를 뺀 1회). | 코드 변경이 드문 기간에 스캐너·질의 업데이트로 발견되는 기존 문제의 탐지가 늦어질 수 있다. 30일 재실행 예상은 월간 cron도 지연이나 누락 없이 생성된다는 가정이다. | `codeql.yml`에서 `push.paths-ignore`를 제거하고 `17 18 * * 0` 복구. |
| Daily YouTube Verified Reports | 일일 예약 05:20·05:55·06:25·06:55 KST 및 수동/로컬/클라우드 watchdog dispatch. 로컬 watchdog의 복구 대상 창은 06:50–15:00 KST이며 기존 수집·차단 작업·실패 예산을 확인한다. | 전체 835회, 표본 85회. 예약 67회(성공 66회, 실패 1회), dispatch 18회(로컬 watchdog 17회, 출처 표식 없는 시작 실패 1회). | 05:20 주 예약과 06:55 마지막 백업을 유지한다. 중간 예약 05:55·06:25는 두 예약 게이트의 설정에서도 함께 제거한다. | **약 32회**(예약의 47.8%, 전체의 37.6%). 지연이 없는 30일 달력에서는 예약 슬롯 60개 감소. | 첫 예약이 누락되거나 차단되고 로컬 watchdog도 입장시키지 못하면 다음 네이티브 시도가 06:55까지 늦어질 수 있다. 제거된 백업 자체의 시작 실패 알림도 해당 실행과 함께 사라진다. 남은 실행의 수집·게시·알림과 수동 복구 경로는 유지한다. | `daily-youtube-reports.yml`에 `55 20 * * *`, `25 21 * * *`와 두 게이트의 해당 JSON 항목을 복구. |

## 실행 수와 중복 추정 방법

- `.tmp_codex/runs_{notifications,ci,codeql,youtube,prism}.tsv`에는 헤더가 없다. 각 파일을 `run_id`로 세어 중복 ID가 없음을 확인했다. `run_attempt > 1`도 같은 run ID 한 건으로 집계했다. 시작 실패·취소·진행 중 실행을 포함했다. 제공 표본에는 Actions 중단과 예약 지연이 포함되어 월간 정상 슬롯 수와 차이가 난다.
- CI와 CodeQL의 main push 108건은 TSV의 `display_title`을 로컬 first-parent 커밋 제목에 유일하게 연결했다. 말줄임표로 끝나는 제목은 고유 접두사로 연결했다. 각 커밋을 첫 번째 부모와 비교해 제안된 경로 조건을 대입했으며, 두 워크플로에서 각각 같은 3건이 해당했다. 이 계산은 각 push가 대응 커밋의 변경을 반영한다는 가정이다. TSV에는 push의 before SHA와 실제 GitHub 결정이 없다.
- main push 108건 중 명시적 PR 병합 제목 55건과 PR 번호로 끝나는 제목 39건, 합계 94건(87.0%)이 PR과 연결된 것으로 보인다. TSV에는 head SHA, PR의 정확한 병합 트리, 개별 job 실행 결과가 없다. 따라서 상당수가 이미 검사를 받았어도 같은 소스가 성공적으로 검증됐는지는 미확인이다. 코드와 CI 입력을 포함하는 main push를 유지해 직접 변경과 병합 이후 통합 상태를 검사한다. PR의 취소 89건은 전체 CI의 25.4%이며 기존 동시성 취소가 이미 적용된다. 취소된 실행도 실행 수에 포함된다.
- YouTube 예약 실행을 생성 시각 순으로 정렬하고 간격이 60분을 넘으면 새 묶음으로 나눴다. 4건이 모인 16개 묶음에서 생성 순서가 cron 순서와 같다고 가정하고 가운데 2건씩 선택했다. 3건짜리 묶음 하나는 슬롯을 특정하기 어려워 절감 추정에서 제외했다. 선택된 32건은 모두 성공했고 생성부터 마지막 업데이트까지 9–19초였다. 같은 기준으로 전체 예약 67건 중 64건은 30초 이하의 성공으로, 수집 없이 끝났을 가능성이 높다. TSV에는 cron 문자열과 job/step 결과가 없어 실제 수집 여부와 순서 일치는 미확인이다.
- 모바일 알림의 `[upstream=…]`을 같은 기간 YouTube·PRISM의 run ID와 연결했다. YouTube에서 절감 후보로 고른 32건은 각각 후속 알림 실행 1건과 연결됐다. 후속 워크플로의 성공은 검사가 정상 종료됐음을 나타낼 수 있으며, 실제 Telegram 전송 여부는 TSV에서 미확인이다.

## 알림과 복구 경로

- GitHub 완료 이벤트의 생산자는 Daily Codex Analysis, Intraday Overlay Refresh, Account Portfolio Report Verify, Daily YouTube Verified Reports, Daily PRISM Telegram Reports, Work Report Pages Refresh다. `tradingagents.notifications.telegram.inspect_workflow_run`이 신뢰된 저장소의 main 및 실제 작업·배포 결과를 확인해 무작업 성공을 제외하고 실제 실패를 알린다. 따라서 main 필터는 기존 알림 자격을 그대로 적용한다.
- 원격 알림 원장은 run ID·결과·대화별 전송 키, 장애 지문별 키, 부분 전송 진행 위치를 사용한다. 로컬 경로는 `tradingagents/notifications/local.py`의 outbox 및 전송 영수증과 `tools/local_automation_launcher_notifications.ps1`의 런처 실패 dispatch를 사용한다. 표본의 식별 가능한 로컬 dispatch 189건은 184개 이벤트에 해당했다. 중복 키 5개는 모두 실패 후 성공한 재시도였다. 식별자가 없는 시작 실패 3건은 원인을 판정할 수 없다. 실행 또는 전송 작업의 `cancel-in-progress`는 계속 `false`다.
- YouTube 로컬 복구는 `tradingagents/local_automation.py`의 유휴 tick에서 `tradingagents/local_advisory_recovery.py`를 호출해 `recovery_source=local_watchdog`로 dispatch한다. 클라우드 복구는 `.github/scripts/scheduled_actions_watchdog.py`에서 `cloud_watchdog`로 dispatch하며, `.github/scripts/recover_missing_followups.py`는 해당 생산자의 누락 후속 실행을 정확한 upstream ID/attempt로 별도 요청한다. Scheduled Actions Watchdog는 현재 수동 비활성 상태다. 남겨 둔 마지막 YouTube 예약은 두 watchdog 모두 실행할 수 없는 경우의 네이티브 백업이다.
- 수동 비활성 워크플로를 다시 켜면 실행 수가 증가할 수 있다. Daily Codex Analysis와 Intraday Overlay Refresh는 자체 평일 계열 cron과 알림 후속 실행을 추가한다. Hosted Runner Recovery는 두 워크플로와 알림 완료 이벤트에서, Publish AI Context Mirror는 생산자 완료 이벤트에서 실행을 추가할 수 있다. Scheduled Actions Watchdog의 15분 cron은 정상 30일에 최대 2,880회 규모이며 추가 복구 dispatch를 요청할 수 있다. Work Report Pages Refresh는 예약이 없고 명시적 dispatch와 그 후속 알림이 있을 때 증가한다. 로컬 소유권으로 job이 건너뛰어져도 트리거가 실행 기록을 만들 수 있다.

## 러너 시간과 과금

- CI에서 제외할 성공 push 3건의 생성부터 마지막 업데이트까지는 약 30.5·32.5·35.0분이었다. 사용자 제공 25–35분을 실행당 한 Windows 작업의 시간으로 두면 **Windows 러너 약 75–105분** 감소 규모다. 실제 과금은 병렬 `unit`·`browser` 및 필수 `test`의 작업별 실행 시간, 호스팅·과금 조건에 따라 달라진다. 세 작업과 테스트 명령은 동일하다.
- YouTube 예약 32건의 관측 경과 시간 합계는 약 7분, 연결된 알림 32건은 약 6.5분이다. CodeQL 문서 push 3건은 약 10.5분이었으며 기존 정기 실행은 건당 약 2.3–2.7분이었다. 모두 러너 과금 분과 별개의 생성–업데이트 시간이다.
- 실제 job별 분, 과금 환산과 저장소 보호 규칙은 미확인이다. 변경 적용 후에는 동일한 30일 창에서 run ID 및 실제 job 시간을 각각 비교할 수 있다.
