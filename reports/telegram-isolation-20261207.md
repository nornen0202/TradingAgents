# TradingAgents Telegram 격리 및 운영 검증 — 2026-12-07

## 확인된 원인과 범위

Windows 공용 Telegram 환경을 읽는 경로가 GitHub 배포 알림 외에도 로컬 health, autotrader 알림 및 PRISM Bot API 수집에 존재했다. 다른 프로젝트가 이 환경을 상속할 수 있었다. TradingAgents 봇 자체는 정상이며 폐기·교체 대상이 아니다. 공식 표시명은 **TradingAgents Deploy**, 검증 봇 ID는 **8432004971**이다. 현재 username `tennis_yangjae_deploy_bot`만 보고 프로젝트를 판단하면 안 된다.

이 변경은 자격 증명 선택, 발송 확인·중복 억제, 읽기 전용 수신과 운영 경보에 한정한다. 주문 로직·계좌 권한·HALT·실행 일정은 변경하지 않는다. 다른 프로젝트 저장소와 Windows User/Machine 환경을 수정하지 않았다.

## 구현

- 프로젝트 프로세스에는 `TRADINGAGENTS_TELEGRAM_BOT_TOKEN` / `TRADINGAGENTS_TELEGRAM_NOTIFICATION_CHAT_ID`를 사용한다. GitHub workflow는 `DEPLOYMENT_TELEGRAM_*` secret을 같은 이름의 프로세스 변수로 전달하고 명시적 deployment scope를 선택한다.
- token의 봇 ID, 실제 `getMe` 결과, 개인 `getChat` 수신처와 전송 응답의 message/chat ID를 검증한다. 검증 실패·불확실한 접수는 성공 처리하지 않는다.
- generic fallback은 기본 거부한다. 임시 레거시 사용에는 명시적 opt-in과 별도 허용 수신처가 모두 필요하며, 같은 봇 검증을 통과해야 한다.
- 로컬 credential profile은 `C:\TradingAgentsMaintenance\tradingagents-telegram.credentials.xml`에 Windows DPAPI로 암호화한다. launcher는 자기 프로세스에만 주입한다. 파일이 있지만 잘못된 경우 generic fallback도 금지한다. 암호화 파일은 저장소에 포함하지 않는다.
- launcher 자식 프로세스의 generic Telegram 변수도 제거하므로 구버전/rollback snapshot은 공용 봇으로 발송하지 못한다. Windows User/Machine 변수는 보존한다.
- 429 재시도 시각을 보존하고, timeout 등으로 서버 접수가 불명확하면 재시작해도 자동 재전송하지 않는다. 운영 상태에 불확실한 delivery ID를 남긴다.
- PRISM의 현재 운영 모드는 `user_session`이다. Bot API 수집은 별도 PRISM token·봇 ID·owner·offset 저장소 및 명시적 활성화가 필요하며, 알림 봇 ID를 거부한다. 기존 user_session을 변경하거나 재시작하지 않는다.
- GitHub PRISM 실행 화면의 `bot_api` 선택지는 제거했다. 별도 PRISM 봇 secret과 owner가 배치되지 않은 workflow에서 사용 가능한 것처럼 표시하지 않는다. 로컬 명시적 설정 경로만 남긴다.
- 개인 명령 수신은 기본 비활성이고 `/help`, `/status`만 허용한다. 개인 chat과 from.user가 모두 허용된 동일 사용자여야 한다. 주문 명령은 없다. 상시 수신 작업을 등록하지 않는다.
- BUILDING 동일 장애는 기본 24시간 간격으로 재알림하며, 상태가 달라지면 새 경보를 보낸다. 장애 ID, 첫 발생·마지막 확인, 다음 조치와 복구 조건을 표시한다. 공개 배포 검증 전에는 복구 완료로 알리지 않는다. 접수 불명확 알림 때문에 별개의 신규 장애가 막히지 않는다.

## 실제 검증

2026-12-07 03:34 KST, 위 DPAPI profile과 새 project scope를 사용한 테스트 메시지 **1건**을 보냈다. 서버 접수 ID **1231**, 봇 ID **8432004971**. 과거 성공 발송 기록 436건과 동일한 개인 수신처임을 해시로 대조했다. 메인 채팅의 브라우저 조사에서도 같은 시간·내용의 메시지 도착을 확인했다. 기존 outbox 전체 replay는 하지 않았다.

비공개 실행 증거는 `C:\TradingAgentsMaintenance\reports\telegram-isolation-20261207\`의 `send-verification.json`, `test-ledger.json`, `protected-before.json`, `public-status.json`에 보관한다. 토큰 원문·인증 URL·개인 chat ID는 보고서에 기록하지 않는다.

## 게시 장애: 해결됐다고 보고할 수 없는 부분

실제 `publication.json`은 **2026-12-04 22:29:54 KST**부터 BUILDING이다. `LocalAutomation-publish`는 Disabled이고 마지막 실행 결과는 267014다. 공개 snapshot 생성 시각은 **12월 4일 21:21:50 KST**이다. 확인 시점에 활성 publisher가 없었으므로, 몇 시간째 진행 중인 정상 빌드를 단순 오인한 상황으로 볼 근거가 없다.

과거 운영 문서에는 KWater 학습 중 게시를 의도적으로 중지한 이력이 있다. 현재 작업지시서는 운영 일정 변경을 금지하므로 게시 작업을 켜거나 receipt를 성공으로 덮어쓰지 않았다. 반복 경보 완화는 게시 복구와 별개다.

공개 주소 점검 결과:

| 대상 | HTTP | 마지막 시각 |
|---|---:|---|
| KR Work report | 200 | 12월 4일 14:52 KST |
| US Work report | 200 | 12월 3일 01:23 KST |
| YouTube insights | 200 | 12월 4일 06:52 KST |
| YouTube Work report latest | 404 | 현재 없음 |
| PRISM Work report latest | 404 | 현재 없음 |
| YouTube / PRISM feed | 200 | 게시 snapshot과 함께 12월 4일 갱신 |

## 적용 및 후속 확인

운영 launcher는 checkout HEAD가 아니라 **fork/main immutable snapshot**을 실행한다. 따라서 별도 worktree에서 테스트한 것과 실제 운영 반영은 구분한다. 설치된 launcher와 전용 helper는 `-UpdateScriptsOnly -NoStart`로 교체하고 파일 해시 일치를 검증했다. Windows PowerShell 5.1에서도 실제 DPAPI profile을 읽어 project scope와 legacy fallback 비활성을 확인했다. 원격 DEPLOYMENT secret은 이름만 조회 가능하며, 이번 로컬 검증만으로 원격 값이 동일하다고 주장하지 않는다.

통합 알림 회귀 검사 **338개 + 하위 검사 11개**가 통과했다. 별도 검증에서 기존 local automation 95개, launcher 19개, autotrader runtime wiring 및 Work runtime guard/config isolation 63개가 통과했다(통합 검사와 일부 중복). health는 재시작·429 대기·불명확한 접수·잘못된 원장·가짜 복구 방지 21개가 통과했고 DPAPI 격리 검사 1개도 통과했다. merge commit/운영 snapshot은 같은 비공개 증거 폴더의 최종 적용 기록에 남긴다.

메인 브라우저가 03:46 KST에 입력한 `/status` 1건을 단일 수신 실행으로 처리했다. 03:47:07 KST 응답 **1233**, `updates=1/replies=1/delivery_unknown=0` 확인 후 프로세스가 종료됐다. 메인의 독립 브라우저 검토에서도 응답의 실제 대화 도착을 확인했다. 현재 `/status`는 봇의 수신 응답과 검증 ID만 알려준다. 전체 계정·큐·마지막 송수신 통합 상태 화면은 후속 P1이며, 이 변경에서 완성했다고 간주하지 않는다.

기존 hosted Actions 캐시 업로드 전에 VM 자체가 사라지면 전송 예약도 함께 유실될 수 있다. 지속 원장에 남은 불명확한 전송은 재시도하지 않지만, Telegram 서버 측의 중복 방지 키가 없는 상황에서 모든 외부 장애에 대한 exactly-once를 보장하지 않는다. 기존 원장의 lock 규약은 구버전과 신버전이 함께 실행되는 동안의 호환성을 위해 유지한다.

## 롤백 및 향후 봇 이전

수신 시험은 프로세스 단위 opt-in만 제거하면 종료된다. launcher 교체 전 원본을 별도 보관하고, 필요 시 해당 파일만 원복한다. 개인 profile은 보존하며 전역 환경·기존 정상 봇을 폐기하지 않는다. 코드 롤백은 해당 PR revert로 수행한다. 알림 수신 봇을 교체하려면 로컬 profile과 GitHub secrets, 검증 ID, owner/offset namespace를 한 전환 창에서 맞추고 신규 봇의 개인 수신처 확인·1회 시험을 먼저 끝낸 뒤 기존 발송을 중지해야 한다. username 변경만으로 bot ID가 바뀌었다고 간주하지 않는다.

구현 worker는 도구 호출에서 `gpt-6.2-sol / max`를 지정했다. 메인 모델·effort는 실행 중 전환하거나 검증하지 않았다.
