# PC 정지 시 열린 포지션 처리

## PC가 꺼졌거나 자동매매가 멈췄을 때

1. 마지막 정상 실행 시각, 대상 시장, 가동 모드를 확인한다. PC가 꺼지면 같은 PC의 경보, 분봉 수집, 백업 예약 작업도 멈춘다. 경보 메시지가 없더라도 PC와 예약 작업의 상태를 직접 확인한다.
2. **Shadow**는 내부 모의 포지션이므로 실계좌 잔고와 실제 주문에 영향이 없다. 중단 구간에는 모의 손절·청산 판단과 체결 기록이 누락될 수 있다. 재가동 후 원장의 열린 포지션, 미결 주문 의도, 최신 시세 시각을 확인하고 중단 구간을 운영 기록에 남긴다.
3. **실계좌 단계**에서는 PC와 독립적으로 유지되는 증권사 서버 측 손절 주문을 병행한다. 실계좌 전환 전에 시장·종목별 지원 여부를 확인하고, 증권사 앱에서 각 포지션의 손절 주문 접수 상태, 수량, 유효기간을 확인한다. 지원이 확인되지 않은 포지션에는 PC가 꺼졌을 때 적용할 수동 청산 절차를 정한다.
4. 실계좌 장애 시 다른 기기의 증권사 앱이나 증권사 전화로 보유 수량, 미체결 주문, 당일 체결, 서버 측 손절 상태를 조회한다. 보호 주문이 없거나 수량이 부족하면 미체결 매도를 먼저 확인한 뒤 담당자가 보호 주문을 보완하거나 수동 청산한다. 접수 여부가 불명확한 주문은 증권사에서 결과를 확인한 뒤 조치한다.

## 재가동 전 확인

1. 실계좌에서는 장애 중 체결과 수동 조치를 원장의 열린 포지션 및 주문 의도와 대조한다. 수량 차이와 제출 결과가 불명확한 주문을 먼저 해소하고 신규 주문 재개 여부를 판단한다.
2. 워커 로그와 최근 시세 시각을 확인한다. 운영 설정에서 사용하던 경보가 멈췄다면 상태 파일이 갱신되지 않으므로, 작업 스케줄러에서 직접 등록과 실행 내역을 확인한다. 정상 `health` 점검 후 `<state-root>/health/status.json`의 `scheduled_tasks`에서 등록 여부, 활성 여부, 마지막 실행 시각(UTC)과 결과 코드를 확인한다. 등록 여부가 `null`이면 조회에 실패한 상태다. 실행 시각을 확인할 수 없으면 마지막 결과도 `null`이다.
3. 원장 복구가 필요하면 사용 가능한 날짜별 백업을 별도 검증 경로에 복사한다. SQLite 무결성, 정책 파일, 장애 이후 증권사 체결 내역을 확인한 뒤 복구본의 사용 여부를 결정한다.

## 원장 백업과 예약 작업

백업 대상은 `<archive-root>/paper/autotrader.sqlite`, `<state-root>/autotrader/enabled.json`, `<state-root>/autotrader/policy-history.json`이다. 있으면 VTS 전략 원장 `<state-root>/kis-strategy/kr-strategy.sqlite`, `us-strategy.sqlite`와 레인 원장 `<state-root>/autotrader/lanes/<레인>/<시장>/epoch-<n>/autotrader.sqlite`, 같은 폴더의 `policy.json`, `lanes/frozen-l0.json`, `lanes/window.json`, `lanes/policy-history.json`, 하위 폴더의 `window.json`도 같은 상대 경로로 담는다. `market-data.sqlite`, `*.lock`, 이름에 `token`이 들어간 파일(증권사 토큰)은 복사하지 않는다. `<state-root>`는 `local-automation` 상태 디렉터리다. `-BackupRoot`에는 운영 PC 장애 후에도 접근할 수 있고 접근 권한이 제한된 전용 폴더를 지정한다. `-PythonPath`에는 SQLite 모듈을 포함하는 설치된 Python 실행 파일 경로를 지정할 수 있다.

```powershell
& .\tools\backup_ledgers.ps1 -ArchiveRoot $archiveRoot -StateRoot $stateRoot `
    -BackupRoot $backupRoot -PythonPath $pythonPath
```

원장과 `enabled.json`을 백업하면 `ledgers-YYYY-MM-DD` 폴더가 만들어진다. 모든 SQLite 사본은 `PRAGMA integrity_check` 결과가 `ok`여야 하며 하나라도 실패하면 실행이 실패하고 기존 사본은 그대로 둔다. 사본의 `manifest.json`에는 파일별 상대 경로, 크기, SHA-256, SQLite 무결성 결과, 생성 시각과 원본 루트가 기록된다. `policy-history.json`처럼 선택 입력이 같은 날 뒤늦게 생기거나 매니페스트가 없는 이전 형식 사본이면 새 사본을 만들어 그날 사본과 교체한다. 날짜는 PC의 현지 시간 기준이다. 같은 날 다시 실행하면 처음 완성된 사본을 유지한다. 오늘을 포함한 최근 30일의 사본을 보관한다. 입력이 빠져 백업에 실패하면 기존 사본을 유지한다. SQLite 사본에는 백업 시점의 커밋된 데이터가 포함된다. 두 정책 파일은 각각 읽은 시점의 사본이므로 정책을 바꾸는 중에 실행하면 세 파일의 시점이 다를 수 있다.

운영 담당자가 Windows 작업 스케줄러의 `\TradingAgents\` 폴더에 작업을 등록한다. `health`는 `LocalAutomation-health`, `LocalAutomation-minute-collection-kr`, `LocalAutomation-minute-collection-us`, `LocalAutomation-backup-ledgers`를 확인한다. 백업 작업은 위 명령을 하루 한 번 실행하도록 설정한다. 미등록 경보는 `health`가 실행될 때 전송된다. `health` 자체가 미등록이면 수동 점검을 실행해 확인한다.
