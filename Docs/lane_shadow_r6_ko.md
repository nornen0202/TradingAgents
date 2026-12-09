# R6 다중 레인 섀도

운영 장부와 레인 장부는 별도 SQLite 파일을 사용합니다. 레인 장부 디렉터리는 아카이브 밖에 두어야 합니다. R6 명령은 운영 작업과 별도로 실행합니다. 아래 예시는 운영 런처의 기본 아카이브와 상태 경로를 사용합니다.

```powershell
$env:PYTHONUTF8 = '1'
Set-Location 'C:\Projects\TradingAgents'
$python = 'C:\Projects\TradingAgents\.venv\Scripts\python.exe'
$state = 'C:\Projects\TradingAgents\.runtime\local-automation'
$archive = 'C:\TradingAgentsData\archive'
$r6 = @('-m', 'tradingagents.execution.lane_shadow', '--archive-dir', $archive, '--state-dir', $state)

& $python @r6 init
& $python @r6 run --market KR
& $python @r6 run --market US
& $python @r6 record-preregistration --history "$state\autotrader\lanes\policy-history.json"
```

`run`은 해당 시장의 정규장 시간에 실행해야 하므로 위 명령을 한꺼번에 붙여넣지 않습니다. `record-preregistration`은 미국 정규장 중 `run --market US`가 성공한 뒤에 실행합니다. 한국 레인도 창에 포함하려면 그 전에 한국 정규장에서 `run --market KR`을 성공시켜야 합니다. R6 명령은 어느 예약 작업에도 연결되어 있지 않습니다.

각 시장 정규장 중에 `run`을 호출하면 진입과 청산을 평가합니다. 장 마감 뒤에는 레인별로 새 보고서의 진입 후보를 대기열에 넣은 뒤 일별 NAV를 기록합니다. 장 마감 뒤에는 체결하지 않으며, 대기열에 오른 후보는 유효 기간 안에 다음 개장 때 체결될 수 있습니다. 해당 거래일의 장중 패스에 성공한 레인만 숫자 NAV를 기록합니다. L4와 L5는 L1의 장중 성공 여부를 따릅니다. 장중 성공 기록이 없으면 `NO_INTRADAY_PASS` 사유와 함께 NAV를 `NULL`로 남깁니다. 장 마감 자료가 늦으면 같은 시장 날짜에 재실행해 누락된 종가를 채울 수 있습니다. `--lanes-dir`를 지정하는 경우 모든 R6 명령에 동일한 경로를 전달합니다.

L0는 `init` 당시 운영 설정과 그 해시를 보존합니다. 후보의 섹터도 운영 섀도와 동일하게 현재 비어 있는 보고서 값을 그대로 사용합니다. 운영 파일이 바뀌면 실행 결과에 드리프트가 표시됩니다. 레인 정책의 해시와 일별 NAV는 각 시장의 실행 구간 디렉터리에 저장합니다. L4는 ETF 소수점 수량으로 L1의 정확한 체결 금액을 맞춥니다. 장중에 지수 ETF 시세를 확보하지 못하면 `MIRROR_QUOTE_UNAVAILABLE`을 반환합니다. 그 패스에서는 모든 레인의 진입과 청산을 건너뛰고 장중 성공을 기록하지 않습니다. 다음 패스에서 다시 시도합니다.

국내 시세 조회는 KIS 어댑터에 시장 접미사가 붙은 종목 코드를 전달합니다. 시세의 유효성은 실제 조회 시각으로 확인하고, 장부의 체결 시각은 패스 시작 시각을 사용합니다. 두 시장의 KIS 클라이언트는 레인 루트의 토큰 캐시를 공유하며 요청 간격을 최소 1.05초로 유지합니다. 이전 거래일까지의 일봉 조회 결과가 비어 있으면 다음 패스에서 다시 조회합니다.

L1, L2, L3, L5 및 레짐 적용 레인은 KIS 업종명(국내 `bstp_kor_isnm`, 미국 `e_icod`)을 공통 섹터로 사용합니다. 동일 섹터 보유 상한 3종목과 L5의 동일 섹터 추첨에 이 분류를 적용합니다. 레인 스냅샷이 시세와 같은 KIS 클라이언트로 업종을 조회하고, 확인한 업종명은 `market-data.sqlite`에 보존합니다. 조회 결과가 비어 있거나 실패하면 보고서의 섹터를 사용하고 다음 거래일에 KIS 조회를 다시 시도합니다. 섹터가 비어 있는 ETF는 섹터 상한과 L5 추첨 대상에서 제외됩니다. 시장별 실행 결과의 `candidates_without_sector`는 최종 섹터가 비어 있거나 미확인인 후보 수입니다.

L5는 뽑힌 종목의 보고서 기준가에 L1과 동일한 매수 프리미엄 한도를 적용합니다. `matched_ratio`는 모든 시드의 누적 시도 중 체결된 비율이며 시도가 없으면 0입니다. 누적 체결이 있어야 마감 요약에 L1 백분위를 표시합니다.

첫 장중 패스에 모든 레인이 성공하면 `live_since`를 설정합니다. 주 가설은 사전등록을 기록한 뒤 첫 미국 거래일부터 집계합니다. `--history`로 지정하는 파일은 검증된 레인 루트 바로 아래에 있어야 합니다. 이력을 기록한 뒤 `window.json`을 만들기 전에 실행이 중단되면 같은 사전등록과 레인 정의로 재시도할 때 기존 시작일을 복구합니다. 사전등록의 레인 설명은 구현이 지원하는 문구와 일치해야 합니다. 해당 레인 정의에 `"sector_source": "kis_industry"`를 기록합니다. 선택한 보고서의 분석 모델 식별자, 사전등록 파일 또는 레인 정의가 바뀌면 검정 창을 무효화합니다. 새 실행 구간에서 레인을 다시 실행한 뒤 같은 기록 명령으로 새 창을 시작할 수 있습니다.

```powershell
& $python @r6 verdict
& $python @r6 performance --site-dir "$env:TEMP\r6-performance"
```

성과 페이지 내보내기는 지정한 디렉터리에 레인 비교 탭이 포함된 `paper/index.html`과 `paper/performance.json`을 생성합니다. 주 가설 판정과 탐색 비교는 서로 다른 영역에 표시합니다.

## 알려진 제한 사항

- 패스 도중 프로세스가 중단되면 L2, L3, L5에 적용된 입력이 L1에 적용된 입력과 달라질 수 있습니다. L4는 저장된 ETF 시세로 복구합니다. L5는 놓친 L1 진입을 `MISSED_L1_ENTRY`로 기록하고 해당 실행 구간의 NAV 통계와 백분위 공개를 중단합니다.
- 레인 루트 아래의 안전하지 않거나 쓸 수 없는 경로로 인해 루트 검증이나 공용 상태 기록에 실패하면 전체 레인 실행이 중단됩니다. 운영 섀도는 별도 장부와 상태를 사용해 계속 실행됩니다.
- L1과 L4는 각각 조회 시점 기준 120초 이내에 완료된 가장 최근 1분봉의 종가를 사용합니다. 두 가격의 기준 분봉 시각은 서로 다를 수 있습니다.
- 장중 패스 성공 기록이나 장 마감 뒤 실행 기록이 없는 거래일은 "빠진 거래일"입니다. 사전등록 v2(`Docs/prereg/lane_prereg_v2.json`)의 `missing_day_policy`에 따라 처리합니다.
  - 빠진 날은 모든 레인이 꺼져 있던 날로 봅니다. 가격으로 손절이나 진입을 사후 재구성하지 않으며, 보유 포지션은 다음에 기록된 거래일로 그대로 넘어갑니다. L1과 L4가 같은 방식으로 멈추므로 비교는 대칭입니다.
  - 일별 차이는 빠진 날에 0, 다음 기록일에 여러 날 치를 한꺼번에 둡니다. 누적 차이는 그대로이고 구간 하한은 넓어지는 쪽(보수적)입니다.
  - 빠진 날이 총 6일 이하이고 연속 3일 이하이면 63거래일 창 그대로 판정합니다. 한도를 넘은 일수만큼 창을 연장하고, 창은 기록된 거래일에서 끝나야 합니다. 연장이 10거래일을 넘어야 하면 `INCONCLUSIVE`(`TOO_MANY_MISSING_SESSIONS`)입니다. 거래 수 부족으로 126거래일로 연장된 경우 한도는 두 배입니다.
  - 판정 출력에 `missing_sessions`, `max_consecutive_missing`, `extended_for_missing`과, 빠진 날과 그 직후 기록일을 뺀 민감도 값(`sensitivity_without_missing`)을 함께 냅니다. 민감도 값은 판정에 쓰지 않습니다.
  - 창 시작 직전 거래일의 NAV(시작 기준값)는 여전히 필요합니다.

## 예약 작업과 고정 체크아웃 (2026-12-09 등록)

검증 창이 끝날 때까지 레인 코드와 사전등록 파일이 바뀌면 안 되므로, 레인은 메인 체크아웃과 분리된 **고정 체크아웃**에서 실행합니다.

- 고정 체크아웃: `C:\Projects\TradingAgents-lane`(`git worktree`, detached, 등록 시점 main `ecc1526b9`). **이 체크아웃은 `git pull`/`checkout`/`reset`을 하지 않고 파일도 수정하지 않습니다.** 창이 끝난 뒤에만 새 main으로 옮기며, 그때 창을 새로 시작합니다.
- 메인 체크아웃(`C:\Projects\TradingAgents`)은 분봉 수집 등 다른 작업이 계속 최신 main으로 갱신합니다. 레인은 이 갱신의 영향을 받지 않습니다.
- 예약 작업 `\TradingAgents\LocalAutomation-lane-shadow`: 5분 주기(운영 autotrader보다 2분 늦은 :x3/:x8), 로그온 3분 뒤에도 시작, `StartWhenAvailable`, `IgnoreNew`, 실행 제한 30분. 실행기는 `C:\TradingAgentsMaintenance\run_lane_shadow.ps1`(`tools/install_lane_shadow.ps1`의 사본)이며 `lane_shadow run --market ALL`을 한 번 실행합니다. KIS 키는 메인 체크아웃의 `config\api_keys.json`을 `TRADINGAGENTS_API_KEYS_PATH`로 읽고 복사하지 않습니다.
- 결과: `.runtime\local-automation\lane-shadow\last-run.json`(마지막 패스), 실패 시 `failures.log`.
- 설치/재등록: `powershell -File tools\install_lane_shadow.ps1 -Install` (기존 작업은 건드리지 않음, 관리자 권한 불필요). 중지: `Disable-ScheduledTask -TaskPath '\TradingAgents\' -TaskName 'LocalAutomation-lane-shadow'`.
- 사전등록 `Docs/prereg/lane_prereg_v2.json`의 sha256은 `ae219af6165d55e116fa222dfff10bbd5e4088eb0c5a6153105cdfed82c96ce9`입니다. 기록 명령(`record-preregistration`)은 고정 체크아웃의 python 경로(`PYTHONPATH=C:\Projects\TradingAgents-lane`)로 실행합니다.
