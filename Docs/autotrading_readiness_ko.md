# 자동매매 준비도 보고서

`autotrading_readiness`는 한국 또는 미국 시장의 준비도를 관문 0~4 순서로 보여 줍니다. 과거 재현이 실제 운영 중 쌓인 모의 운용(shadow) 기록과 얼마나 맞는지부터 실계좌 위험 한도 설정 여부까지 확인합니다. 이 명령의 권한은 입력을 읽고 보고서를 쓰는 데 한정됩니다. 주문 권한과 계정 모드는 운영 절차에서 관리합니다.

## PowerShell 실행

저장소 루트에서 실행합니다. `--as-of`에 분석 기준 시각을 입력하며 `Z` 또는 UTC 오프셋을 포함합니다. 예제의 날짜와 시각을 분석할 때의 값으로 바꿉니다. `G:\TradingAgentsData\archive`와 `H:\TradingAgentsRuntime\runtime\local-automation`은 읽기 전용 입력입니다. 결과는 날짜별 연구 폴더 아래 시장별 새 디렉터리에 저장됩니다. 같은 시장과 날짜로 다시 실행할 때는 새 출력 디렉터리를 지정합니다.

```powershell
$archive = 'G:\TradingAgentsData\archive'
$runtime = 'H:\TradingAgentsRuntime\runtime\local-automation'
$asOf = '2026-12-03T02:30:00+09:00'
$outputRoot = 'G:\TradingAgentsData\research\readiness-20261203'

foreach ($market in @('KR', 'US')) {
    python -m tradingagents.execution.autotrading_readiness `
        --market $market --archive $archive --runtime $runtime --as-of $asOf `
        --output-dir (Join-Path $outputRoot $market)
}
```

재현과 신호 감사 결과를 함께 평가하려면 다음 예제처럼 해당 시장의 기존 JSON 파일을 지정합니다. `$replay`와 `$signalAudit`는 실제 산출물 경로로 바꿉니다. 재현 결과가 여러 개면 `--replay`를 반복합니다. 별도 승격 기준은 `--criteria PATH`로 관문 2에 적용합니다. 소유자가 정한 실계좌 한도 파일은 `--live-limits PATH`로 넘깁니다.

```powershell
$replay = 'G:\TradingAgentsData\research\replay-20261203\kr-minute.json'
$signalAudit = 'G:\TradingAgentsData\research\signal-alpha-20261203\signal_alpha.json'

python -m tradingagents.execution.autotrading_readiness `
    --market KR --archive $archive --runtime $runtime --as-of $asOf `
    --replay $replay --signal-audit $signalAudit `
    --output-dir (Join-Path $outputRoot 'KR-with-evidence')
```

| 결과 파일 | 읽는 방법 |
| --- | --- |
| `readiness.ko.md` | 관문별 상태, 처음 막힌 관문, 다음에 확인할 근거를 한 쪽으로 확인합니다. |
| `readiness.json` | 관문별 실제값·기준값·차단 이유와 대사 미일치 목록을 확인합니다. `code_revision`의 Git HEAD와 작업 트리 변경 여부, 입력 근거 해시로 보고서의 출처를 확인할 수 있습니다. |

## 관문별 기준

| 관문 | 확인할 내용 | 기본 통과 기준 |
| --- | --- | --- |
| 0 측정 신뢰 | 재현의 `evidence_class`, 분봉 커버리지, shadow 원장과 재현 청산의 대사, `experiment_manifest` | 분봉 재현 커버리지 80% 이상, 대사 청산 20건 이상에서 일치율 90% 이상, 매월 손익 차이 절댓값 0.5%p 이하, 재현 코드 리비전 확인, 재현 정책 해시가 shadow 시즌 정책 해시와 같을 것. 분봉 재현이 없으면 분봉 근거는 `NOT_AVAILABLE`입니다. |
| 1 신호 우위 | 같은 시장의 C1 감사 JSON에 있는 `gate.verdict` | C1 판정 `PASS`. `FAIL`, `INCONCLUSIVE`도 원본 판정으로 표시하며 감사 파일이 없으면 `NOT_AVAILABLE`입니다. [신호 수준 알파 감사](signal_alpha_audit_ko.md) |
| 2 전진 shadow | 유효 시즌 이후 거래일 수, 청산 건수와 사유, 비용 차감 수익, 지수와 노출 보정 초과수익, 손익비(PF), 최대 낙폭(MDD) | 거래일 63일 이상, 초기 자본의 1% 이상을 사용한 청산 40건 이상과 전체 청산 기록, 순수익률 0% 초과, 지수 대비 초과수익 0%p 초과, 노출 보정 초과수익 1.5%p 초과, PF 1.15 이상, 지수 자체 및 노출을 맞춘 지수보다 MDD가 깊지 않을 것, 손절 청산 60% 이하, 신호 감사 `PASS`. [실계좌 전환 관문](benchmark_lanes_promotion_ko.md#실계좌-전환-관문-satellite_promotion) |
| 3 VTS | 같은 시장의 한국투자증권 모의투자 왕복 기록, 미해결 `UNKNOWN` 수와 대사 상태 | 같은 종목의 매수 1주와 후속 매도 1주를 확인하는 증권사 체결 근거가 있고 미해결 대사 이슈가 없을 것. VTS 기록 파일이 없으면 `NOT_STARTED`이고, 파일은 있으나 이 시장의 기록이 없으면 `UNKNOWN`입니다. |
| 4 실계좌 위험 한도 | `--live-limits`로 넘긴 시장별 한도 설정 | 해당 시장의 한도 설정 확인. 기본 상태는 `LIMITS_NOT_SET`입니다. [실계좌 위험 한도](live_guardrails_ko.md) |

상태가 `PASS`인 관문은 해당 보고서의 기준을 충족했습니다. `FAIL`은 확인된 기준 미달이고, `UNKNOWN`은 입력이 불완전하거나 판정이 아직 불확실한 상태입니다. `NOT_AVAILABLE`은 쓸 수 있는 증거가 없다는 뜻입니다. 뒤 관문의 수치와 개별 상태는 계속 계산합니다. 전체 `BLOCKED_BY_GATE_<n>`의 번호는 처음 `PASS`에 이르지 못한 관문입니다.

## 근거와 해석

- **재현 대사.** 지정한 재현 기간에 닫힌 거래를 종목과 시장 현지 진입 세션 날짜로 1대1 대사합니다. 같은 키로 여러 건이 닫히면 양쪽 건수만큼 짝을 제한합니다. 일치율의 분자는 일치 건수이고, 분모는 일치 건수와 양쪽 미일치 건수의 합입니다. 두 기록이 모두 비면 일치율은 미확정입니다. 월별 손익은 각 기록의 비교 기간 시작 평가액을 기준으로 비용 차감 청산 손익을 퍼센트로 나타냅니다. 두 기록의 차이는 퍼센트포인트(%p)로 비교합니다. 종목과 진입일이 같아도 체결 시각·수량·가격·청산 사유가 다를 수 있습니다. 월별 이익과 손실 합계에는 거래별 차이가 상쇄될 수 있습니다.
- **거래별 상세 대사.** `PASS`에는 shadow의 `reconcile_key`와 재현의 `intent_id`가 일치해야 합니다. 두 키는 시장, 종목, 원판단 ID, 시장 현지 진입일을 같은 방식으로 해시합니다. 중복 키는 보류하며 기존 주문 ID나 양쪽에 각각 한 건인 종목·진입일로도 차이를 진단할 수 있습니다. 양쪽의 `fill_price_evidence`에 진입·청산의 시세 출처와 관측 시각이 있어야 합니다. 관측은 해당 체결의 거래소 현지 날짜에 체결 시각까지 이루어져야 하며, 분봉 시가 재현은 봉 시작 시각과 체결 시각이 같아야 합니다. KIS shadow는 조회 응답 시각을 기록하며 같은 현지 날짜에 한해 원장 틱 시각 전후 2분을 허용합니다. 일봉 근사에서 장중 관측 시각을 확인할 수 없거나, 이전 원장이나 v1 재현에 상세 근거가 빠져 있으면 상세 대사는 `UNKNOWN`으로 남습니다.
- **거래 비용과 출력 필드.** 수수료·세금·슬리피지는 해당 시장 통화로 기록합니다. `fee + tax`와 `fee_and_tax`의 차이는 세 금액을 소수 넷째 자리로 반올림한 오차 범위인 0.00015까지 허용합니다. 슬리피지는 체결가에 반영돼 있습니다. 원장 SQLite의 `price_evidence` 열은 대사 입력에서 `fill_price_evidence` 객체로 읽습니다. 분봉 재현 v1의 `price_evidence` 문자열은 보유 중 일봉 대체 여부를 계속 표시합니다.
- **시즌 기준.** `--archive` 아래 `paper/autotrader.sqlite`의 shadow 거래와 자산 기록을 읽기 전용으로 조회합니다. `--runtime` 아래 `autotrader/enabled.json`의 `season_started_at`을 기준으로 삼으며, 기간 안에 적용 정책 해시가 바뀌었으면 마지막 변경 시각을 기준으로 다시 셉니다. 첫 세션은 적용 시각에 개장했거나 그 뒤에 처음 개장한 정규장입니다. 시작 평가액은 직전 거래 세션에 관측한 순자산을 사용하며 계좌의 첫 세션에서는 초기 자본을 사용합니다. 전진 성과의 비교 지수는 KR `069500`, US `SPY`입니다. 지수 수치는 외부에서 가져오지 않습니다. 유효 시즌 첫 세션부터 마지막 완료 세션(기준 시각까지 마감한 마지막 정규장)까지와 정확히 같은 기간을 다룬 해당 시장의 재현 JSON이 있으면 그 값을 씁니다. 없으면 재현이 읽는 것과 같은 로컬 일봉 패널(기본 `ARCHIVE\replay\daily-bars-<시장>.json`, `--daily-bars`로 변경)에서 같은 세션의 첫 시가부터 마지막 종가까지로 계산하고 `actual.benchmark_source`에 `DAILY_PANEL`과 가격 기준(`unadjusted`, 분배금 미반영)을 남깁니다. 패널에 첫 세션이나 마지막 세션 가격이 없으면 `BENCHMARK_PANEL_INCOMPLETE`, 두 근거가 모두 없으면 `BENCHMARK_UNAVAILABLE`이 되어 관문 2는 `UNKNOWN`입니다. 재현 값과 맞추려면 `readiness.json`의 관문 2 `actual.period` 두 날짜를 `autotrader_replay`([실행 방법](benchmark_lanes_promotion_ko.md))의 `--start`와 `--end`에 넣어 재현을 만든 뒤 `--replay`로 넘깁니다. 기준 시각 뒤의 관측은 평가에서 제외됩니다. 시작 평가액은 직전 거래 세션 날짜의 자산 행에서 고릅니다. 운영 원장은 틱마다 현지 날짜로 행을 쓰므로 주말·휴일 행이 있어도 영향을 주지 않습니다. 시즌 시작 직전 거래 세션의 자산 행이 없고 계좌의 첫 세션도 아니면(원장이 시즌 시작과 함께 기록을 시작한 경우), 시즌 시작 전에 진입한 shadow 거래·보유가 하나도 없고 그 전 자산 행이 모두 초기 자본과 같을 때만 초기 자본을 시작 평가액으로 씁니다. 출처는 `actual.starting_nav_source`(`EQUITY_AT_SEASON_START`, `EQUITY_AT_PRIOR_SESSION`, `INITIAL_CAPITAL_FIRST_SESSION`, `INITIAL_CAPITAL_NO_PRIOR_ACTIVITY`)에 남습니다. 그 외에는 추정하지 않고 `SHADOW_STARTING_NAV_UNVERIFIED`로 관문 2를 `UNKNOWN`으로 둡니다. 2026-12-03 시점의 실제 원장에서 US는 첫 행이 시즌 첫 세션이고 시즌 전 거래·보유가 0건이라 이제 초기 자본으로 확인됩니다.
- **원장 읽기.** 원장은 쓰지 않고 읽기 전용 불변 모드(`mode=ro&immutable=1`)로 엽니다. 이 방식은 WAL과 롤백 저널을 읽지 않으므로, 원장 옆에 비어 있지 않은 `-wal` 또는 `-journal` 파일이 있으면 아직 반영되지 않은 쓰기가 있을 수 있어 계산하지 않고 판정을 보류합니다(관문 0·2 `UNKNOWN`, 사유 `LEDGER_WRITE_PENDING`). 운영 쓰기가 끝나 두 파일이 비거나 없어진 뒤 다시 실행합니다. 읽는 동안 원장이나 WAL이 바뀐 경우도 `LEDGER_CHANGED_DURING_READ`로 보류합니다. 원장 파일의 해시는 `readiness.json`의 `input_hashes`에 남습니다.
- **정책 변경 근거.** `policy_history record`는 시즌 시작과 정책 변경 시점에 실행하는 이력 기록 명령입니다. 지정한 이력 파일의 `changes`에 시간대가 포함된 `effective_at`과 `policy_hash`를 마지막 해시가 달라졌을 때 추가합니다. 첫 기록의 적용 시각은 `season_started_at`, 이후는 실행 시각이며 `--effective-at`으로 지정할 수 있습니다. `market`을 지정하면 해당 시장에만 적용합니다. 시즌 시작 시각 또는 그 이전의 해시가 있어야 시작 정책을 확인할 수 있습니다. 보고서 기준 시각 이후의 변경은 평가에서 제외하고, 정책 연속성이 `UNKNOWN`이면 전진 수치를 잠정값으로 읽습니다.

모델을 포함해 기록하려면 해당 시장에 실제 적용한 `quick_model`, `deep_model`, `judge_model`, `writer_model`을 넘깁니다. 예시의 `$runJson`은 적용 모델을 확인한 해당 시장의 `run.json` 경로입니다. 모델 식별자는 `analysis_models`에 기록되며, 모델만 바뀌어도 `policy_hash`가 달라져 전진 시즌을 다시 셉니다. 기존 이력의 해시는 그대로 읽으며 `analysis_models`가 없거나 일부 항목이 빠진 경우 해당 모델은 미확인입니다. 시즌 도중 모델을 처음 기록하면 그 시점부터 증거 기간을 다시 셉니다. 모델 인자를 생략하고 실행했는데 실행 설정이 마지막 기록과 같으면 `UNCHANGED`이며 새 줄을 추가하지 않습니다.

```powershell
$models = (Get-Content -LiteralPath $runJson -Raw | ConvertFrom-Json).settings
python -m tradingagents.execution.policy_history record `
    --enabled-json "$runtime\autotrader\enabled.json" `
    --history "$runtime\autotrader\policy-history.json" --market KR `
    --quick-model $models.quick_model --deep-model $models.deep_model `
    --judge-model $models.judge_model --writer-model $models.writer_model
```

`execution_policy_hash`는 `enabled.json`의 정책 필드에서 `live_orders_confirmed`를 제외한 해시로, 재현의 `experiment_manifest.policy_sha256`과 대조합니다. 기준 시각까지 저장한 `enabled.json`의 실행 설정 해시가 이력과 다르면 보고서는 `POLICY_CHANGE_UNRECORDED`로 정책 연속성을 `UNKNOWN`으로 둡니다. 모델 변경 시점은 운영자가 입력한 이력을 근거로 확인합니다.

- **판단 일치율.** 분기마다 같은 시장·입력 묶음으로 시드를 바꿔 생성한 `run.json`을 `python -m tradingagents.eval.decision_consistency run-1.json run-2.json run-3.json`에 넘깁니다. 입력 묶음의 동일성은 실행자가 확인합니다. 명령은 저장된 JSON만 읽고 결과를 JSON으로 출력합니다. 모든 실행 쌍에서 종목별 `rating`과 `entry_action`을 비교합니다. 순위 상위 5개는 모든 후보의 `conviction_score`가 있는 실행 쌍에서 공통 종목 수를 비교합니다. 후보가 5개 미만이면 후보 수를 사용하고, 점수가 같으면 티커 순으로 정렬합니다. 일치율은 `matched / compared`이고, `possible`로 전체 비교 가능 건수의 상한을 확인할 수 있습니다. 누락 또는 중복으로 검증할 수 없는 값은 비교에서 제외하며 비교 건수가 0이면 일치율은 `null`입니다.
- **전진 성과.** 평균 투자 비중이 5%이고 지수 수익률이 -20%이면 같은 비중의 지수 수익률은 -1%입니다. 이때 shadow 순수익률이 -2%라면 노출 보정 초과수익률은 -1%p입니다. 단순 지수 대비 차이가 양수여도 이 기준에서는 미달입니다. 63세션 예상일은 거래소 달력과 현재 표본에 따른 추정치이며 앞으로 정규장 기록이 정상적으로 쌓이고 정책이 유지된다고 가정합니다.
- **신호 감사.** C1 파일의 시장과 분석 기준 시각(`parameters.as_of`)이 현재 보고서에서 쓸 수 있는 범위인지 확인합니다. C1의 `PASS`는 분석한 후보 안에서 측정한 비용 차감 성과에 대한 판정입니다. 표본 구성, 가격 가정, 보유 기간을 바꾼 성과는 별도의 검증이 필요합니다. [신호 수준 알파 감사](signal_alpha_audit_ko.md)
- **VTS 기록.** 아카이브의 `paper/kis-roundtrip-validation.json`과 런타임의 `kis-validation/roundtrip-status.json`에서 `checked_at`이 기준 시각까지인 같은 시장의 최신 기록을 읽습니다. VTS 왕복은 모의 주문과 대사의 증거이며 시장·전략의 운용 성과는 별도로 평가합니다.
- **실계좌 위험 한도 입력.** `--live-limits`는 F3의 `LiveRiskLimits` 필드를 최상위에 담은 JSON을 읽습니다. `effective_at`에는 시간대가 포함된 적용 시각을 지정합니다. 보고서 기준 시각까지 적용된 한도를 확인하며, 허용 시장과 해당 통화의 자본 상한이 필요합니다. 금액과 비율은 정수 또는 십진수 문자열로 지정합니다. 낙폭 한도 `max_drawdown_pct`는 음수이며 `max_daily_new_buys`는 0 이상의 정수입니다. 이 관문은 한도 설정을 확인하며 계좌 상태와 주문에 대한 한도 적용은 별도 평가입니다. [실계좌 위험 한도](live_guardrails_ko.md)

## 해석 한계

- 관문 0의 일치율은 대사 청산(일치와 양쪽 미일치의 합)이 20건 미만이면 `RECONCILIATION_SAMPLE_TOO_SMALL`로 `UNKNOWN`입니다(`--min-reconciled-trades`로 변경). 재현의 `policy_sha256`은 해당 shadow 시즌의 실행 설정 해시와 대조하며, 다르면 `REPLAY_POLICY_MISMATCH`로 `FAIL`입니다.
- 재현 JSON은 생성 시각을 확인할 수 없습니다(`experiment_manifest`에 `as_of`가 없습니다). 과거 기준 시각으로 실행할 때 그 시각 이후의 코드나 가격으로 만든 재현이 근거로 들어갈 수 있습니다.
- C3 분봉 재현(PR #613)의 출력 계약을 확인해 반영했습니다. `evidence_class`는 분봉 커버리지 비율이 80% 이상이면 `MINUTE_REPLAY_RESEARCH_ONLY`, 80% 미만이거나 점검 예정 횟수가 0이면 `MINUTE_PARTIAL_RESEARCH_ONLY`, 일봉 근사는 `DAILY_BAR_APPROXIMATION_RESEARCH_ONLY`입니다. 커버리지는 `minute_coverage.ratio`(0~1)이며 보고서가 퍼센트로 환산해 80%와 비교합니다. `PARTIAL`은 `FAIL`, 일봉 근사는 `NOT_AVAILABLE`, 비율이 없거나 범위를 벗어나면 `UNKNOWN`으로 표시합니다. 필드 이름이나 단위가 바뀌면 `UNKNOWN` 또는 `NOT_AVAILABLE`이 되고 `PASS`가 되지는 않습니다.
- 시각을 읽을 수 없는 거래 행이 하나라도 있으면 관문 0과 2는 `UNKNOWN`으로 남습니다(fail-closed).
- 이 보고서는 모두 읽기 전용 근거로 만든 점검표입니다. `PASS`는 해당 기준을 충족했다는 뜻이며 수익성이나 자동매매 허가를 뜻하지 않습니다.
