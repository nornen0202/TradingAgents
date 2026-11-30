# 자동매매 shadow 재가동과 멈춤 경보 (2026-11-30)

## 왜 바꿨나

2026-10-19 이후 모의매매에서 전략 매수 체결이 한 건도 없었습니다. 원인은 네 가지였습니다.

1. `autotrader/HALT` 파일(11-25 22:03 KST 생성)이 모든 실행을 `KILL_SWITCH_ACTIVE`로 막았습니다.
2. `kis_vts` 모드는 매매 루프에 들어가기 전에 반환합니다. 체결 기록이 생기는 것은 `shadow` 모드뿐입니다.
3. 미국 shadow 시세가 국내 전용 시세 함수로 조회돼 항상 실패했습니다.
4. 자동매매 텔레그램 알림은 DB에만 쌓이고 보내는 함수가 연결돼 있지 않았습니다.

멈춘 사실을 알려 주는 장치도 없어 HALT 5일, 워커 정지 3일이 조용히 지나갔습니다.

## 이번 변경

| 항목 | 위치 |
|---|---|
| 미국 시세를 KIS 해외 현재가(NAS→NYS→AMS)로 조회 | `tradingagents/execution/prism_autotrader.py` `_load_us_last_price` |
| 정책의 `telegram_enabled`가 켜져 있으면 텔레그램 전송 연결, 실패분 24시간 재시도 | 같은 파일 `_default_telegram_sender`, `_flush_notifications` |
| 대시보드에 정지·차단 사유 배너, 수익률 곡선, 기준가 0 대신 "개장 후 확인" | `tradingagents/execution/autotrader_dashboard.py` |
| 정지·멈춤 경보(HALT, kill switch, 장중 워커 15분 무기록, 7일 무매수) | `tradingagents/execution/automation_health.py`, 명령 `health` |
| 경보 예약 작업(10분 간격) | `tools/install_automation_health.ps1` |
| 과거 보고서를 실제 자동매매 규칙으로 재생하는 백테스트 | `tradingagents/execution/autotrader_replay.py` |

경보는 문제 하나당 한 번 보내고, 해소되면 "해소됨"을 한 번 보냅니다. 6시간 넘게 이어지면 다시 알립니다. 상태는 `<runtime>/local-automation/health/status.json`에 남습니다.

## PC에서 할 일 (main 반영 후)

```powershell
# 1. 스크립트 갱신과 경보 작업 등록
powershell -File tools\install_local_automation.ps1 -UpdateScriptsOnly
powershell -File tools\install_automation_health.ps1 -RuntimeRoot H:\TradingAgentsRuntime\runtime

# 2. HALT 제거, shadow 전환 (실계좌·VTS 주문은 나가지 않습니다)
Remove-Item H:\TradingAgentsRuntime\runtime\local-automation\autotrader\HALT
#    enabled.json: "mode": "shadow", "season_started_at": "<오늘 ISO 시각>"
```

## 백테스트 실행

```powershell
.venv\Scripts\python -m tradingagents.execution.autotrader_replay `
  --archive-dir G:\TradingAgentsData\archive --market KR --start 2026-09-01 --end 2026-11-28 `
  --state-dir H:\TradingAgentsRuntime\runtime\local-automation --out-dir G:\TradingAgentsData\archive\replay
```

일봉만 쓰므로 손절은 장중 저가에, 목표가는 시가·종가에서만 체결된 것으로 봅니다. 손실은 크게, 이익은 작게 잡히는 보수적 근사입니다. 비교 지수는 KODEX 200(069500)과 SPY입니다.
