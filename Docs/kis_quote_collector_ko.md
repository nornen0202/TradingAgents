# 실시간 시세 수집기

`kis_quote_collector`는 한국투자증권 실전 앱키로 WebSocket 시세 세션 하나를 계속 유지합니다. 실행 대상 종목의 체결가(KR `H0STCNT0`, US `HDFSCNT0`)를 받아 시장별 최신가 캐시 파일을 1초에 한 번 이하로 갱신합니다. 주문, 계좌 조회, 주문 경로는 다루지 않습니다.

## 왜 분리하나

2026-12-02~03 실측에서 매분 실행하는 오버레이 갱신은 중앙값 97초, 상위 10% 230초 이상 걸렸습니다. 완성된 1분봉은 받는 순간 이미 약 60초가 지난 데이터라 120초 실행 TTL을 자주 넘었습니다. 네트워크 왕복은 수 ms로 병목이 아니었습니다. 수집기는 체결 시각 기준으로 몇 초 된 가격을 캐시에 유지하므로, 무거운 보고서 파이프라인과 시세 신선도를 분리할 수 있습니다.

## 실행 (PowerShell)

`KIS_APP_KEY`와 `KIS_APP_SECRET`(실전 키)이 기존 설정과 같은 방식으로 잡혀 있어야 합니다. 한 앱키에는 WebSocket 세션이 하나만 허용되므로 같은 키로 수집기를 두 개 띄우지 않습니다. 캐시는 빠른 로컬 SSD에 둡니다.

```powershell
$cache = 'C:\TradingAgentsRuntime\quote-cache'
New-Item -ItemType Directory -Force $cache | Out-Null
@{ KR = @('005930', '000660'); US = @('NAS:AAPL', 'NYS:BRK.B') } | ConvertTo-Json | Set-Content "$cache\watchlist.json"

python -m tradingagents.execution.kis_quote_collector run --watchlist "$cache\watchlist.json" --cache-dir $cache
```

- 감시 목록은 KR 6자리 코드, US `거래소:심볼`(`NAS`, `NYS`, `AMS`) 형식이며 두 시장 합계 41종목 이하입니다.
- 연결이 끊기면 1, 2, 4초… 최대 60초 간격으로 다시 연결합니다. 시세를 받은 연결이 끊긴 경우는 바로 다시 연결합니다.
- 상태는 `collector-status.json`(연결·재연결 횟수, 수신 건수, 거부된 구독 수, 마지막 오류 종류)에 남습니다. 오류는 종류만 기록하고 내용은 남기지 않습니다.
- US 피드 키의 앞 글자는 기본 `D`이며 `--us-prefix R`로 바꿀 수 있습니다. 어느 쪽이 지연 없이 오는지는 아래 `status`의 나이로 확인합니다.

## 신선도 확인

```powershell
python -m tradingagents.execution.kis_quote_collector status --cache-dir $cache --market KR
```

종목별 `age_seconds`는 지금 시각에서 그 체결의 거래소 시각을 뺀 값입니다. 캐시 파일을 언제 썼는지가 아닙니다. 120초 미만이면 `fresh`이고, 전부 신선하면 `FRESH`, 일부면 `PARTIAL`, 하나도 없으면 `STALE`입니다. 캐시가 없으면 `NOT_AVAILABLE`, 형식이 다르면 `UNREADABLE`입니다.

## 기존 갱신과 나란히 측정 (옵트인)

환경 변수 `TRADINGAGENTS_QUOTE_CACHE_DIR`에 캐시 폴더를 지정하면, 매분 갱신 영수증(`execution-refresh/<시장>.json`과 `-history.jsonl`)에 같은 시각의 캐시 상태 `quote_cache_at_finish`(상태, 종목 수, 신선 종목 수, 가장 오래된·최신 나이)가 함께 기록됩니다. 기록만 하며 `evidence_usable_at_finish` 판정은 바뀌지 않습니다. 지정하지 않으면 동작은 이전과 같습니다.

## 다음 단계

1. PC에서 수집기를 장중 상시 실행하고 1주일 정도 `quote_cache_at_finish`를 쌓아 캐시가 120초 안에 머무는 비율을 확인합니다.
2. 확인되면 실행 판단이 신선도 기준으로 캐시 가격을 쓰도록 소비 쪽을 바꾸는 변경을 별도로 진행합니다. 이 변경은 실행 경로에 영향을 주므로 소유자 승인 후 진행합니다.
3. 상시 실행 등록(작업 스케줄러 등)은 운영자가 직접 합니다. 이 저장소의 예약 작업 설정은 바꾸지 않았습니다.
