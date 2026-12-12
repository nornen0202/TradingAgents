# Codex 인계 문서: 전체 검수·리뷰와 수정·보완 (2026-12-13)

이 문서는 Codex가 이 저장소를 처음부터 검수하고, 발견한 문제를 수정·보완할 수 있도록 만든 인계 문서입니다. 작업을 지시할 때는 [9절의 프롬프트](#9-codex-작업-지시-프롬프트)를 그대로 붙여 넣으면 됩니다.

- 기준 코드: `fork/main` `c03d0d200` (PR #662 병합)
- 운영 상태 확인 시각: 2026-12-13 03:58 KST
- 여기 적은 상태는 그 시점의 관측입니다. 작업 전에 다시 확인하십시오.

## 1. 저장소와 규칙

| 항목 | 값 |
|---|---|
| 작업 저장소 | `https://github.com/nornen0202/TradingAgents` (리모트 `fork`). **공개 저장소**입니다. |
| 참조 저장소 | `origin` = `TauricResearch/TradingAgents`. 읽기 참조만 하고 PR을 보내지 않습니다. |
| 공통 규칙 | [AGENTS.md](../AGENTS.md). Codex와 Claude가 같이 읽습니다. |
| PR 대상 | `nornen0202/TradingAgents`의 `main`. CI가 통과하면 바로 머지합니다. |
| 언어 | 사용자와의 소통과 `Docs/` 문서는 한국어 |

**AGENTS.md의 핵심 규칙 (위반은 결함으로 봅니다)**

- 데이터 수집 함수와 Tool은 분석 기준일을 명시적으로 적용하고, 반환 직전에 날짜를 로컬에서 검증합니다. 미래 데이터와 날짜를 확인할 수 없는 기록은 근거에서 뺍니다.
- 과거 재무제표는 회계기간 종료일과 실제 공시일을 구분합니다.
- 회고 메모리는 성과 확인일·정산일 기준으로도 거릅니다.
- LLM은 `create_llm_client` 팩토리로만 만듭니다.
- 새 데이터 Tool·시점 필터는 외부 API 없는 픽스처 테스트로 정상, 빈 응답, 미래·누락·잘못된 날짜를 검증합니다.
- 리스크 제어는 결정론적으로 검증하고, 위험 축소 매도를 신규 매수와 구분합니다.

**절대 바꾸지 않을 것 (소유자 승인 없이)**

- 실계좌·VTS 주문 경로의 안전장치. `kis_live`는 `LIVE_PROMOTION_GATE_BLOCKED`로 막혀 있고, 막혀 있는 상태가 정상입니다.
- 운영 설정 `autotrader/enabled.json`, HALT 파일, 운영 원장 SQLite, 아카이브 데이터
- Windows 예약 작업의 등록·활성 상태, GitHub Actions 일정
- 레인 검증용 고정 체크아웃 `C:\Projects\TradingAgents-lane` (pull·checkout·reset·파일 수정 금지)
- 사전등록 파일 `Docs/prereg/lane_prereg_v2.json` (바꾸면 63거래일 검정을 처음부터 다시 셉니다)

**공개 저장소에 올리면 안 되는 것:** `.env`, `config/api_keys.json`, `Docs/list_api_keys.md`, `.codex*`·`.runtime*` 폴더, 계좌 스냅샷, 실계좌 한도 파일, 텔레그램 세션 문자열.

## 2. 구조

### 2.1 데이터 흐름

```
데이터 공급자(dataflows) → 분석 에이전트(agents, graph) → 구조화 판단(schemas)
  → 예약 실행(scheduled/runner.py) → 아카이브 run.json
  → 포트폴리오 후보·계좌 평가(portfolio) → ChatGPT Work 보고서(work)
  → 정적 사이트(scheduled/site.py, mobile_site.py, account_site.py) → GitHub Pages
  → 실행 레인(execution): shadow 자동 모의, 다중 레인 shadow, VTS 모의투자, 연구 재현
```

### 2.2 주요 디렉터리

| 경로 | 내용 |
|---|---|
| `tradingagents/agents`, `graph` | 분석가·연구원·리스크·포트폴리오 매니저 에이전트와 LangGraph 구성 |
| `tradingagents/llm_clients` | `create_llm_client` 팩토리, Codex app-server 클라이언트 |
| `tradingagents/dataflows` | 시세·재무·뉴스·매크로 공급자, 분봉 저장소(`minute_store`) |
| `tradingagents/schemas` | 구조화 판단 스키마(`entry_conditions`, `conviction_score` 포함) |
| `tradingagents/scheduled` | 예약 분석, 정적 사이트, 주문 카드, 계좌 첫 화면, 매매 일지 |
| `tradingagents/portfolio` | KIS 계좌 어댑터, 후보 생성, 배분, 성과 엔진 |
| `tradingagents/execution` | shadow·VTS 실행, 재현, 레인, 준비도 관문, 한도 평가(모듈 80여 개) |
| `tradingagents/eval` | 신호 알파 감사, 순위 점수 감사, 판단 일치율 |
| `tradingagents/youtube`, `prism_telegram`, `notifications`, `work` | 외부 자료 요약, 알림, Work 패킷·보고서 |
| `tradingagents/local_automation.py` | PC 예약 작업 진입점. 하위 명령: `run-due`, `publish`, `paper`, `autotrader`, `review`, `validate-kis`, `strategy-kis`, `research-kis`, `refresh-kis`, `health` |
| `cli/` | 대화형 CLI (`tradingagents`) |
| `tools/` | 예약 작업 설치 스크립트, 점검·백업·재현 도구 |
| `config/` | 예약 분석 설정(`scheduled_analysis*.toml`), 주문 카드·계좌 규칙 |
| `.github/workflows` | CI, CodeQL, 예약 분석·보고서 워크플로 |
| `tests/` | pytest 파일 약 400개. 외부 API 없이 실행합니다. |

### 2.3 실행 레인

| 레인 | 핵심 파일 | 실제 주문 |
|---|---|---|
| 운영 shadow 자동 모의 | `execution/prism_autotrader.py` | 없음 (가상 장부) |
| 다중 레인 shadow L0~L5 | `execution/lane_shadow*.py`, `lane_options.py`, `lane_prereg.py` | 없음 |
| VTS 전략 주문 | `execution/demo_runtime.py`, `kis_strategy_v2.py`, `prism_candidate_runtime.py` | KIS **모의투자** 계좌에 주문 |
| 실계좌 한도 관찰기 | `execution/live_limit_observer.py`, `live_guardrails.py` | 없음 (기록만) |
| 연구 재현 | `execution/autotrader_replay.py`, `minute_replay.py`, `lane_comparison.py` | 없음 |

### 2.4 PC 운영 환경

| 항목 | 경로·값 |
|---|---|
| 메인 체크아웃 | `C:\Projects\TradingAgents` (분봉 수집 예약 작업이 **이 체크아웃의 코드**로 실행됩니다) |
| 레인 고정 체크아웃 | `C:\Projects\TradingAgents-lane` (`ecc1526b9`) |
| 로컬 상태 | `C:\Projects\TradingAgents\.runtime\local-automation` (health, autotrader, lane-shadow) |
| 아카이브·연구 산출물 | `G:\TradingAgentsData\archive`, `G:\TradingAgentsData\research` |
| 예약 작업 | `\TradingAgents\LocalAutomation-*` |
| 원장 백업 | 매일 06:30, `tools/backup_ledgers.ps1` |

## 3. 현재 상태

### 3.1 운영

- `health` 점검: `OK`, 이슈 0건, autotrader 모드 `shadow`.
- shadow 시즌: 2026-12-08 10:17 KST에 재시작했습니다. 정책이 바뀌면 63거래일을 다시 셉니다.
- 레인 검정(H1, 미국 L1 대 L4): 2026-12-11 시작, 1/63거래일, 청산 0건, 진행 중.
- 사전등록 sha256 `ae219af6165d55e116fa222dfff10bbd5e4088eb0c5a6153105cdfed82c96ce9`.
- 비활성 예약 작업: `LocalAutomation-review`, `LocalAutomation-validate-kis`, `IntradayOverlay-*`, 2026-10-23 아카이브 임시 작업. 의도한 중지인지는 미확인입니다.
- 분봉 수집: 12-07~12-11 국내는 모두 성공, 미국은 12-07(AMT, EQIX, URI, WELL)과 12-11(AES)에 일부 종목이 실패했습니다.

### 3.2 최근 병합 (로드맵 R0~R12)

| 범위 | 내용 |
|---|---|
| R0~R4, R11, R12 | 원장 거래 필드, 분봉 수집, 진입 조건 구조화, 순위 점수·IC 집계, 백업, 모델 식별자 |
| R5, R6 | 위험 기준 수량·ATR 손절·추적 청산 옵션, 다중 레인 shadow와 판정기 |
| R7~R10 | 주문 카드, 계좌 첫 화면·매매 일지, VTS 왕복 집계·정지 훈련, 실계좌 한도 관찰기 |
| VTS 레인 | 검증된 부분 성공 사용, 시세 신선도 120초→240초(VTS 전용), PRISM 후보 추종 |
| 운영 | Actions 실행량 절감(#658), 실계좌 체결 비공개 보관, YouTube·PRISM 보고서 고정 게시(#662) |

### 3.3 테스트

- CI(`ci.yml`, windows-latest, Python 3.13): 최근 PR #662, #663과 2026-12-11 예약 실행이 모두 성공했습니다. 전체 실행에 최대 40분 정도 걸립니다.
- 이 PC의 `.venv`(Python 3.14.3), 2026-12-13 `c03d0d200` 코드 전체 실행: **9,339 통과, 14 실패, 5 건너뜀** (약 27분). 14건은 아래 파일에서만 실패하며 다시 실행해도 같았습니다. CI에서는 통과합니다.

| 로컬에서 실패하는 파일 | 비고 |
|---|---|
| `tests/test_actions_runner_keepalive.py` (4건) | `Runner.Worker.*` 누락 검사 |
| `tests/test_self_hosted_workflow_storage.py` (2건) | 최종 정리 스크립트 |
| `tests/test_storage_maintenance.py` (8건) | 러너 정리 보호 검사(pwsh, Windows PowerShell) |

실패 로그에 `UnicodeDecodeError`(UTF-8로 읽을 수 없는 바이트)와 그 뒤의 `TypeError: ... 'NoneType'`이 있습니다. 한국어 Windows의 PowerShell 출력(CP949)을 테스트가 UTF-8로 읽는 것이 원인으로 **추정**되며, `PYTHONUTF8=1`로도 바뀌지 않았습니다. 이 14건은 새 회귀로 보지 말고, 9.3절 방식의 첫 수정 후보로 삼을 수 있습니다.

## 4. 로드맵과 보고서 요약

읽는 순서대로 적었습니다.

| 문서 | 요점 |
|---|---|
| [실전 활용성·준비도 검토 (12-07)](practical_trading_readiness_review_20261207_ko.md) | 측정·안전 수준은 높지만 수익 우위는 입증되지 않았습니다. 두 시장 모두 `BLOCKED_BY_GATE_0`. 3개월 원판단 2,097건 중 BUY·OVERWEIGHT 0건. |
| [수익·안정성 로드맵 (12-08)](profit_stability_roadmap_20261208_ko.md) | 우위는 규칙(노출 관리, 추세, 위험 크기)이 공급하고 LLM은 실행·설명·거부를 맡는 구조로 전환. 작업 패키지 R0~R12. |
| [실행 계획과 모델 분담 (12-08)](roadmap_execution_model_plan_20261208_ko.md) | 패키지별 구현·검수 배정과 1차 지시서. KST 03:50~07:35에는 새 Codex 작업을 시작하지 않습니다(예약 분석과 사용 한도 공유). |
| [레인 사전등록과 R5·R6 명세](lane_preregistration_and_r5_r6_spec_20261208_ko.md), [R6 운영](lane_shadow_r6_ko.md) | 주 가설 H1: 미국 L1이 L4(SPY)를 63거래일 동안 +1.5%p 이상 앞서고 부트스트랩 하한이 0 이상. |
| [준비도 관문 0~4](autotrading_readiness_ko.md) | 관문 판정 명령과 통과 기준. |
| [독립 검토 12-06](TradingAgents_review_20261206.md), [증거 부록](TradingAgents_evidence_20261206.md) | 매수 조건 완화보다 측정 정리와 공정한 대조군 비교가 먼저라는 판단. |
| [12-06 Codex 지시문](TradingAgents_Codex_instructions_20261206.md), [Claude 지시문](TradingAgents_ClaudeCode_instructions_20261206.md) | 당시 검증 작업의 지시문. 기록용이며 지금 그대로 실행하지 않습니다. |
| [Gemini 전체 검수 (12-01)](gemini_full_review_20261201_ko.md), [요청 프롬프트](prompts_gemini_full_review_20261201_ko.md) | 기준 커밋 `ab75ae697`의 외부 모델 검수. 상당수가 이후 수정됐습니다(5.2절). |
| [R01~R19 후속 로드맵 (12-02)](review_remediation_roadmap_20261202_ko.md) | 이전 외부 검토의 검증 결과와 수정 내역. |

**중단 기준:** 2027-04 판정에서 LLM을 쓰는 레인이 노출을 맞춘 지수를 이기지 못하면 LLM 종목 선택 기반 자동매매 개발을 멈춥니다(로드맵 5절).

## 5. 알려진 이슈

### 5.1 구조·운영

1. **관문 0 미통과.** 12-07 기준 분봉 커버리지 2.3%와 거래 단위 대사 불가가 원인이었습니다. R1·R2 이후 실데이터로 다시 판정한 기록은 없습니다.
2. **진입 조건 구조화가 shadow에만 적용됩니다.** `entry_conditions`는 `prism_autotrader.py`에서 참조하고 `demo_runtime.py`·`kis_strategy_v2.py`에는 참조가 없습니다. VTS에 적용할지는 소유자 결정 사항입니다.
3. **분봉을 늦게 다시 수집하면 개장 후 30분이 빠질 수 있습니다.** 원인 미확인.
4. **공개 Pages에 계좌 현황이 게시됩니다.** `publish_account_snapshot = true`라서 보유 종목·수량·평가액·현금 요약이 공개됩니다([문서화된 설정](public_account_snapshot.md)). `robots.txt`는 `Allow: /`입니다. 유지할지는 소유자 결정 사항입니다.
5. **대형 파일.** `scheduled/runner.py` 7,096줄, `scheduled/site.py` 5,760줄, `portfolio/performance/engine.py` 3,839줄, `scheduled/mobile_site.py` 3,257줄, `execution/prism_autotrader.py` 2,558줄.
6. **ECOS 매크로 어댑터는 미구현**이며, 정상 응답처럼 보이지 않도록 설정 오류를 냅니다.

### 5.2 Gemini 검수(12-01) 주요 항목의 현재 상태

코드 위치를 검색해 확인한 수준입니다. 동작을 검증한 것은 아니므로 Codex가 다시 확인하십시오.

| 항목 | 12-01 지적 | 현재 코드 |
|---|---|---|
| P0-01 | 매수용 제한이 손절 매도까지 차단 | 매도 전용 스프레드 상한과 "일일 주문 예산은 진입에만" 처리가 있음 |
| P0-02 | 시세 없을 때 묵은 가격으로 청산 | `EXIT_DEFERRED` 처리가 있음 |
| P0-03 | `overlay_only` 실행을 신규 분석으로 오인 | 원 분석 계보를 추적하는 처리(`_REPUBLISHING_RUN_MODES`)가 있음 |
| P0-04 | 미국 시세 시각 미검증 | 당일 완료 1분봉만 사용 |
| P0-05 | 손실 전략이 승격 관문 통과 가능 | 절대수익 > 0, PF 1.15 조건이 있음 |
| P2-01 | ECOS 스텁이 정상 응답 위장 | 설정 오류를 냄. FRED·뉴스 시간대 항목은 재확인 필요 |
| P2-02 | Codex 하위 프로세스에 전체 환경변수 전달 | 허용 목록만 전달 |
| P2-03 | 공개 페이지 노출 | 5.1의 4번처럼 계좌 페이지 공개는 남아 있음 |
| P1 전체, P2-04~06, P3 | — | 이 문서에서 확인하지 않음 |

## 6. 실행과 테스트

모든 명령은 PowerShell이며 저장소 루트에서 실행합니다.

### 6.1 작업 트리 만들기

메인 체크아웃은 운영 작업이 쓰므로 Codex는 별도 worktree에서 작업합니다.

```powershell
git -C C:\Projects\TradingAgents fetch fork main
```

```powershell
git -C C:\Projects\TradingAgents worktree add C:\Projects\TradingAgents-review -b codex/full-review fork/main
```

### 6.2 설치

`C:\Projects\TradingAgents\.venv`(Python 3.14.3)가 이미 있습니다. CI와 같은 환경을 새로 만들려면 Python 3.13에서 다음을 실행합니다.

```powershell
python -m pip install "uv==0.11.28"
```

```powershell
uv export --frozen --no-dev --all-extras --no-hashes --no-emit-project --output-file constraints.txt
```

```powershell
python -m pip install -e ".[telegram]" -c constraints.txt "pytest>=8.4,<10" "ruff>=0.15,<0.16"
```

`constraints.txt`는 커밋하지 않습니다.

### 6.3 검사

```powershell
python -m ruff check . --select E9,F63,F7,F82
```

```powershell
python -m pytest -q --durations=25
```

영역만 먼저 돌릴 때는 `python -m pytest -q tests/execution`처럼 디렉터리를 지정합니다. 브라우저 회귀는 `.github/scripts/*_regression.py` 네 개를 실행합니다(`ci.yml`의 `browser` 작업).

Codex의 Windows 샌드박스는 사용자 프로필의 Python을 읽지 못할 수 있습니다. 그때는 `C:\Projects\_external\py314\python.exe`를 쓰고 `-p no:cacheprovider --basetemp .tmp_codex\<이름>`을 붙입니다.

### 6.4 읽기 전용 점검

- 준비도 관문: [autotrading_readiness_ko.md](autotrading_readiness_ko.md)의 명령
- 레인 판정: [lane_shadow_r6_ko.md](lane_shadow_r6_ko.md)의 `verdict` (`init`·`run`·`record-preregistration`은 실행하지 않습니다)
- VTS 왕복 집계: [vts_roundtrips_ko.md](vts_roundtrips_ko.md)

## 7. 검수 원칙

- **먼저 읽기 전용으로 검수하고, 수정은 지적별로 나눕니다.** 지적 하나(또는 같은 원인 묶음)에 PR 하나.
- 지적마다 `파일:줄`, 재현 입력, 기대 결과, 실제 결과를 적습니다. 재현하지 못한 것은 "추정"으로 표시합니다.
- 수정은 실패하는 테스트를 먼저 추가하고 고칩니다. 외부 API·실계좌·VTS를 호출하지 않습니다.
- 진입·청산·수량 계산을 바꾸면 PR 본문에 "정책 변경, 머지 후 시즌 재시작 필요"를 적고 **머지 전에 소유자에게 묻습니다.** 일반 수정은 CI 통과 후 바로 머지합니다.
- 레인 코드의 결함은 main에서 고칠 수 있지만 고정 체크아웃에는 반영하지 않습니다. 검정에 영향이 있으면 보고합니다.

## 8. 우선 검토 항목

| 순위 | 영역 | 볼 것 | 이유 |
|---|---|---|---|
| 1 | VTS 전략 주문 레인 | `demo_runtime.py`, `kis_strategy_v2.py`, `prism_candidate_runtime.py`, `verified_partial.py`: 부분 성공 허용, 240초 신선도, 후보 추종, 손절 매도 경로, 중복 주문, 재시작 복구 | 실제 주문(모의 계좌)이 나가고, 최근에 입력 조건을 완화했습니다. |
| 2 | 레인 검정 무결성 | `lane_shadow*.py`, `lane_prereg.py`: 사전등록과의 일치, 미래 정보 누출, 빠진 날 처리, L4·L5 대조 공정성 | 결함이 있으면 63거래일 결과를 쓸 수 없습니다. 지금 1/63이라 고치기에 가장 쌉니다. |
| 3 | 원장·대사(관문 0) | R1 필드가 실데이터에서 `PASS`/`FAIL`을 내는지, 비용·세금·슬리피지 | 실계좌로 가는 첫 관문입니다. |
| 4 | 시점 무결성 | `dataflows/` 전체를 AGENTS.md 규칙으로 점검 | 누출이 있으면 모든 검증이 무효입니다. |
| 5 | 공개 경계·비밀 | `account_site.py`, `mobile_site.py`, `public.json` 산출물, 로그와 하위 프로세스 환경변수 | 공개 저장소와 공개 Pages입니다. |
| 6 | 운영 복원력 | `local_automation.py`, `automation_health`, 분봉 수집 실패, 비활성 작업의 경보 여부 | 조용한 정지를 막습니다. |
| 7 | 유지보수성 | 5.1의 대형 파일, 중복 실행 경로 | 급하지 않습니다. 동작 변경 없는 분리만 제안합니다. |

## 9. Codex 작업 지시 프롬프트

### 9.1 전체 검수 (읽기 전용)

```powershell
codex -C C:\Projects\TradingAgents-review -s read-only
```

```text
Docs/codex_handoff_review_20261213_ko.md와 AGENTS.md를 먼저 읽어라.
목표: 저장소 전체를 검수하고 결함과 보완점을 우선순위로 보고한다. 이번에는 코드를 고치지 않는다.
범위: 인계 문서 8절의 순위 1→7. 5.2절의 Gemini 지적은 현재 코드에서 다시 확인한다.
금지: 주문 실행, 외부 API 호출, 운영 설정·원장·예약 작업 변경, C:\Projects\TradingAgents-lane 접근, 비밀 파일 열람(.env, config/api_keys.json).
출력(한국어): 지적마다 심각도(P0~P3), 파일:줄, 재현 입력, 기대·실제 결과, 수정 방향, 필요한 테스트, 정책 변경 여부. 확인하지 못한 것은 "미확인"이라고 적는다. 마지막에 읽지 않은 영역을 적는다.
```

### 9.2 영역별 집중 검수

```text
Docs/codex_handoff_review_20261213_ko.md를 읽고 8절 순위 1(VTS 전략 주문 레인)만 검수하라.
손절·위험 축소 매도가 어떤 조건에서 막히는지, 같은 판단이 두 번 주문될 수 있는지, 중단 뒤 재시작에서 주문 상태가 어긋나는지를 외부 호출 없는 픽스처 테스트로 재현하라.
```

```text
Docs/codex_handoff_review_20261213_ko.md를 읽고 8절 순위 2(레인 검정 무결성)만 검수하라.
Docs/prereg/lane_prereg_v2.json과 구현의 불일치, 미래 정보 누출, L1과 L4의 비대칭을 찾아라. 사전등록 파일은 수정하지 않는다.
```

### 9.3 수정·보완

```powershell
codex -C C:\Projects\TradingAgents-review -s workspace-write
```

```text
Docs/codex_handoff_review_20261213_ko.md와 AGENTS.md를 따른다.
대상 지적: <검수 보고서의 지적 번호를 적는다>
절차: 실패하는 테스트 추가 → 최소 수정 → 관련 테스트와 ruff 통과 → 전체 pytest → 지적별 커밋.
진입·청산·수량 계산이 바뀌면 그 사실을 명시하고 머지하지 않는다.
운영 설정·원장·예약 작업·레인 고정 체크아웃·사전등록 파일은 건드리지 않는다.
push와 PR은 내 확인을 받은 뒤 nornen0202/TradingAgents main 대상으로 한다.
보고 형식: Changed / Tested(실행한 명령과 결과) / Risk / Next.
```

## 10. 2026-12-13 커밋 정리 내역

### 10.1 올린 것

- main에 없던 문서 6개(`TradingAgents_*_20261206.md` 4개, Gemini 검수 보고서와 프롬프트)와 `Docs/ops/profile_overlay_bootstrap.py`(미국 오버레이 시세 전 단계의 프로파일 도구. 아카이브에 씁니다. **운영 아카이브에 실행하지 말고 버려도 되는 사본에만** 실행합니다).
- 워크트리에 남아 있던 미커밋 변경을 보존 커밋으로 올렸습니다. **테스트하지 않았고 main에 병합하지 않습니다.**

| 브랜치 | 파일 수 |
|---|---|
| `codex/paper-research-decision-schema` | 3 (같은 기능이 main에 발전된 형태로 있음) |
| `codex/preserved-local-20260926` | 17 |
| `codex/restore-advisory-pages` | 3 |

- 원격에 없던 작업 브랜치 11개: `codex/fix-strategy-and-youtube-synthesis`, `codex/isolated-kis-standard-replay`, `codex/pre-report-freshness-20261017`, `codex/tradingagents-isolated-paper-pipeline`, `codex/tradingagents-top5-followups`, `codex/upstream-v060-improvements`, `codex/verify-observer-backtest-8715e89d`(원격과 갈라져 `archive/verify-observer-backtest-8715e89d-local-20261213`로 올림), `feat/prism-autotrader-live-pipeline`, `fix/codex-timeout-diagnostics-20261007`, `fix/stalled-automation-20261007`, `review/claude-evidence-20261206`. 오래된 브랜치이므로 그대로 병합하지 마십시오.

### 10.2 올리지 않은 것

| 항목 | 이유 |
|---|---|
| `.env`, `config/api_keys.json` | 비밀정보 |
| API 키가 커밋에 들어 있는 로컬 전용 브랜치 1개 | 비밀정보 |
| `.codex-smoke/`(인증 파일 포함), `.test-focused*/` | 비밀정보·임시 산출물 |
| 공유 폴더의 `ops/live-limits.json` | 실계좌 위험 한도. 공개 저장소에 두지 않습니다. |
| git stash 4개 | 임시 작업본. 개인 첨부 파일·실행 산출물·API 키 문서 수정이 섞여 있습니다. |
| `.codex-remote-attachments/` 사진 | 개인 첨부 파일 |
| `*-pr-body.*` 임시 파일 7개 | PR 본문 초안 |
| 내용이 이미 원격에 반영됐다고 판단한 로컬 브랜치 57개 | 같은 제목의 커밋이 원격에 있거나 내용이 main에 있음. 로컬에는 그대로 있습니다. |
