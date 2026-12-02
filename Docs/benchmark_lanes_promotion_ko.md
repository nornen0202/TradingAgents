# 진입 방식 비교 레인과 실계좌 전환 관문

기본 비교는 같은 LLM 보고서 후보에서 진입 정책을 바꿨을 때 비용 차감 수익률이 어떻게 달라지는지 봅니다. 비교 지수는 KODEX 200 또는 SPY입니다. C4의 `pure_rules`를 켜면 고정 유니버스의 일봉으로만 거래하는 연구용 대조군을 추가합니다.

## 자동매매 정책 필드 (`autotrader/enabled.json`)

| 키 | 기본값 | 값 | 설명 |
|---|---|---|---|
| `entry_mode` | `llm_gate` | `llm_gate` / `rules_only` / `rules_llm_veto` | 진입을 누가 결정하는지. `rules_*`는 전날까지 일봉으로 추세 규칙(20일선 > 60일선, 60일 수익률 양수, 20일선 대비 15% 이내)을 계산합니다 |
| `loss_reentry_cooldown_hours` | `0` (끔) | 0~720 | 손실 청산한 종목을 이 시간 동안 다시 사지 않습니다. PRISM 기본값은 24 |
| `exposure_mode` | `off` | `off` / `shadow` / `live` | KODEX 200·SPY의 120일선과 고점 대비 낙폭으로 UPTREND / UNDER_PRESSURE / CORRECTION 판정. `shadow`는 기록만, `live`는 신규 진입 슬롯을 줄입니다 |
| `exposure_under_pressure_slot_ratio` | `0.5` | 0~1 | UNDER_PRESSURE일 때 신규 진입에 쓸 수 있는 슬롯 비율 |
| `exposure_correction_slot_ratio` | `0.0` | 0~1 | CORRECTION일 때 비율. 0이면 신규 진입 없음 (보유 종목은 강제 매도하지 않음) |

규칙 레인과 노출 판정은 일봉이 필요하므로 켜져 있을 때만 KIS 조회 API로 일봉을 읽습니다. 결과는 `autotrader/rules-cache/<market>-<date>.json`에 하루 단위로 저장해 틱마다 다시 조회하지 않습니다.

청산 거래의 `max_favorable_pct`는 보유 중 관측한 최대 유리 변동(MFE)입니다. `profit_capture`는 20% 이상 올랐던 거래의 실현 수익과 MFE의 중앙값을 보여 줍니다.

## 재현 비교 리포트

```powershell
python -m tradingagents.execution.lane_comparison `
  --archive-dir G:\TradingAgentsData\archive --market KR `
  --start 2026-09-01 --end 2026-11-28 `
  --state-dir H:\TradingAgentsRuntime\runtime\local-automation `
  --out-dir .runtime\lane-comparison
```

기본 세 레인은 기존 보고서 재현의 체결 시점을 따릅니다. `llm_gate`는 보고서의 진입 판단과 손절·목표를 사용합니다. `rules_only`와 `rules_llm_veto`는 추세로 진입을 판단하면서 보고서가 고른 후보, 조건부 진입 계획, 보유 중 위험 청산 신호를 공유합니다. 표의 `규칙만 대비`는 각 레인의 기간 수익률에서 `rules_only`의 기간 수익률을 뺀 값입니다.

### 순수 규칙 대조군 켜기

```powershell
python -m tradingagents.execution.lane_comparison `
  --archive-dir G:\TradingAgentsData\archive --market KR `
  --start 2026-09-01 --end 2026-11-28 `
  --include-pure-rules --daily-bars .runtime\research-inputs\kr-daily-bars.json `
  --out-dir .runtime\lane-comparison-c4
```

`--daily-bars`에는 비수정 일봉을 저장한 로컬 JSON을 넘깁니다. 생략하면 아카이브의 `replay/daily-bars-kr.json` 또는 `replay/daily-bars-us.json`을 읽습니다. 가격 파일에는 시작일 전 추세 계산용 일봉과 비교 종료일까지의 OHLC를 담습니다. 지수 비교에 필요한 `069500` 또는 `SPY`도 같은 형식으로 넣습니다. 이 명령에서 지수는 파일의 비수정 가격 기준으로 표시됩니다. 재현 결과는 `--out-dir`에 저장됩니다.

```json
{
  "market": "KR",
  "price_basis": "unadjusted",
  "rows": [{"ticker": "005930", "date": "2026-08-31", "open": 100, "high": 103, "low": 99, "close": 102}]
}
```

`--universe`로 `["005930", "000660"]`과 같은 JSON 종목 목록을 지정할 수 있습니다. 순수 규칙만 재현하려면 `autotrader_replay`에서 `--entry-mode pure_rules`와 같은 가격·유니버스 옵션을 사용합니다.

기본 목록은 저장소의 2019년 ETF 공시 기반 연구에서 사용한 시장 대표주입니다. 시작일 전 유효한 가격이 있던 종목만 한 번 선택해 끝까지 고정합니다.

| 시장 | 기본 후보 |
|---|---|
| KR | `000660`, `005380`, `005930`, `035420`, `055550` |
| US | `AAPL`, `AMZN`, `BRK-B`, `META`, `MSFT` |

- 신호는 직전 정규장 종가까지 유효한 일봉으로 계산합니다. 직전 거래일 가격이나 최근 220일 안의 유효 일봉 61개가 없으면 새로 진입하지 않습니다. 체결은 다음 정규장 시가에서만 시도합니다. 옆에 표시하는 보고서 레인은 각 정규장 개장 전에 완료된 보고서만 사용합니다. 개장 시각에 완료되거나 장중에 나온 보고서는 이후 세션에서 유효기간 조건을 충족할 때부터 사용합니다.
- 손절 폭은 `rules_signal.py`의 추세 손절 폭, 14거래일 ATR의 2배와 정책상 최소 폭 중 큰 값이며 최대 7%입니다. ATR은 최근 14개 진폭의 단순 평균이며 진폭은 고가와 저가 차이, 고가와 전일 종가 차이의 절댓값, 저가와 전일 종가 차이의 절댓값 중 가장 큰 값입니다. 목표 거리는 손절 폭의 2배입니다. 슬롯당 손실 예산은 슬롯 평가액의 2%이며 이를 계획 손절 폭으로 나눠 투자 비중을 정합니다. 실제 수량은 시가·비용·현금 한도로 정수 주를 내림합니다.
- 대기열·체결·비용·청산은 공통 모의 재현을 사용합니다. 순수 규칙은 가격 기반 청산 규칙을 사용하며 보고서의 후보·진입·손절·목표·위험 필드 접근 없이 실행됩니다. 시가 갭과 일봉 저가 체결로 실제 모의 손실은 계획한 손실 예산을 넘을 수 있습니다.
- 고정 종목 목록, 티커 변경, 상장폐지 또는 가격 파일에 누락된 종목 때문에 생존 편향이 남을 수 있습니다. 모집단과 청산·수량 규칙도 함께 바뀌므로 순수 규칙 대비 수익 차이에는 이 효과가 섞입니다.

### 일별 수익률 차이와 재현 기록

- 같은 거래일의 종가 평가 수익률을 레인별로 빼서 일별 차이(%p)를 계산합니다. 첫날 수익률의 분모는 초기자본입니다. 짝지은 차이에서 겹치는 20거래일 구간을 복원추출해 표본 길이만큼 이어 붙이고 마지막 블록의 초과 부분을 자릅니다. 시드 `20261203`으로 5,000회 재표집한 평균의 2.5·97.5 백분위수를 표시합니다. 짝지은 거래일이 40일 미만이거나 일별 자료가 빠지면 구간은 비어 있습니다. 여러 레인 쌍의 구간은 각각 계산합니다.
- 평균 투자 비중은 매 거래일 종가의 보유 평가액을 순자산으로 나눠 평균합니다. 노출 보정 수익률은 평가 기준 기간 수익률을 이 비중으로 나눈 값입니다. 평균 투자 비중이 0이면 비어 있습니다. 이 값은 종가 노출 기준이며 장중에만 보유한 거래와 기말 예상 청산 비용은 분모와 분자에 각각 반영되지 않습니다.
- JSON의 `experiment_manifest`는 `code_revision`, `code_revision_dirty`, 정책·세션·가격·보고서 해시와 실행 파라미터를 보관합니다. `TRADINGAGENTS_SOURCE_SHA`가 비어 있으면 Git HEAD를 사용합니다. HEAD를 확인할 수 없으면 `unknown`과 이유를 기록합니다. 비교 JSON에는 각 레인의 manifest와 재표집 파라미터가 들어갑니다.
- `mfe_measurement`는 일봉 근사 보유 구간의 시가·저가·도달한 목표가·종가에서 관측된 MFE 하한임을 표시합니다. 일봉의 고가와 저가 중 어느 것이 매수·청산 전후에 나왔는지는 분봉으로 검증해야 합니다.

## 실계좌 전환 관문 (`satellite_promotion`)

관문은 같은 시장의 전진(shadow) 성과와 신호 감사 자료를 바탕으로 `eligible`을 보고합니다. `eligible`과 `allocation`은 검토용 결과입니다. 재현 레인에는 항상 `REPLAY_EVIDENCE_ONLY`가 붙으며, 과거 기준 파일의 `require_forward_record` 값과 관계없이 전진 기록이 필요합니다.

| 항목 | 기본 통과 기준 |
|---|---|
| 전진 표본 | 거래일 63일 이상, 초기 자본의 1% 이상을 쓴 청산 거래 40건 이상, 전체 청산 기록 |
| 비용 차감 수익 | 절대 수익률 0% 초과, 지수 ETF 대비 초과수익 0%p 초과 |
| 노출 보정 초과수익 | 레인 순수익률 − (평균 투자 비중 ÷ 100 × 지수 수익률)이 `min_exposure_adjusted_excess_pct`(1.5%p)를 엄격히 초과 |
| 손익비 | 전체 청산 거래의 이익 합계 ÷ 손실 절댓값 합계가 1.15 이상 |
| 최대 낙폭 | 지수 ETF 자체의 낙폭과 평균 투자 비중만큼 보유한 지수 ETF의 낙폭 각각보다 깊지 않을 것 |
| 손절 청산 비율 | 전체 청산 거래 중 손절 청산이 `max_stop_exit_share_pct`(60.0%) 이하 |
| 신호 감사 | 레인과 동일한 시장의 C1 판정이 `required_signal_verdict`(`PASS`)와 일치 |

예를 들어 지수 -20%, 평균 투자 비중 5%, 레인 순수익률 -2%이면 같은 비중으로 지수를 보유했을 때의 수익률은 -1%입니다. 레인의 노출 보정 초과수익은 -1%p이므로 `EXPOSURE_ADJUSTED_EXCESS_TOO_LOW`가 기록됩니다.

기본값은 2026-12-03 소유자 결정에 따라 +1.5%p입니다. 기준이 0.0%p이면 이 조건이 추가로 막는 레인이 없습니다. 레인 순수익률을 R, 지수 수익률을 B, 평균 투자 비중을 e(0~1)라 하면, 기본 기준이 R > 0과 R > B를 이미 요구하므로 B ≤ 0일 때 e·B ≤ 0 < R이고 B > 0일 때 R > B ≥ e·B이기 때문입니다. +1.5%p는 63거래일 전진 표본에서 일봉 근사 편향과 비용 추정 오차를 넘는 여유로 잡은 첫 단계 기준입니다. 예를 들어 지수 +5%, 평균 투자 비중 100%일 때 레인 순수익률이 +6.5%면 차단되고 +6.6%면 이 조건을 통과합니다.

위성 비중을 단계적으로 늘릴 때는 다음 단계마다 기준을 올립니다. 권장 순서는 첫 단계 +1.5%p, 두 번째 단계 +2.0%p, 세 번째 단계 +2.5%p입니다. 단계별 값은 `PromotionCriteria(min_exposure_adjusted_excess_pct=...)` 또는 기준 파일에 명시합니다.

손절 비율은 전체 청산 거래 중 손절 청산의 비중입니다. 청산 사유는 운영이 실제로 만드는 문자열(`prism_autotrader.py`의 `risk_exit_reason`)과 정형 코드로 분류합니다. 비율이 상한을 초과하면 `STOP_EXIT_SHARE_TOO_HIGH`가 기록됩니다.

| 분류 | 인식하는 사유 |
|---|---|
| 손절로 셈 | 정형 코드 `STOP_LOSS`·`STOP`(대소문자 무시), `AI 리스크 청산 (STOP_LOSS)`, 접두어 `손절가 도달 (`, `절대 손절 한도 도달 (` |
| 손절이 아님 | 정형 코드 `TARGET`, `AI 리스크 청산 (EXIT)`, `주도주 본전 보호선 이탈`, 접두어 `목표가 달성 (`, `주도주 고점 대비 -`(트레일링 청산), `N일 보유 손실 시간청산 (` 형태 |
| 그 밖 | 모르는 사유가 한 건이라도 있거나 거래·사유가 없거나 전체 청산 기록이 아니면 비율을 계산하지 않고 `STOP_EXIT_SHARE_UNAVAILABLE`(`UNKNOWN`)로 차단합니다(fail-closed). |

운영이 새 청산 사유를 만들면 `satellite_promotion.py`의 `_STOP_EXIT_*`, `_NON_STOP_EXIT_*` 상수에 분류를 추가해야 합니다. 본전 보호·트레일링·시간 청산을 손절로 셀지는 소유자가 정할 수 있는 해석 문제이며, 현재는 이름에 손절이 들어간 사유만 손절로 셉니다.

Python 호출에서 `evaluate_satellite_promotion(record, criteria, signal_audit_path=path)`로 C1 신호 감사에서 생성한 `signal_alpha.json`을 넘깁니다. 시장은 JSON의 `parameters.market`, 판정은 `gate.verdict`에서 읽습니다. 호출자는 평가에 사용할 기간과 기준일에 맞는 감사 파일을 선택합니다. 직접 만든 `LaneRecord`에는 `market`과 거래별 `trade_exit_reasons`를 채웁니다. `lane_comparison` 명령은 각 재현 레인의 관문 결과를 감사 파일 없이 보고합니다. 감사 파일의 `schema`, `parameters.as_of`, `start`, `end`는 판정에 쓰지 않고 `measured.signal_audit`에 기록만 하므로 기간 불일치를 나중에 추적할 수 있습니다. [C1 신호 감사](signal_alpha_audit_ko.md)

`lane_record_from_metrics`는 넘긴 거래 목록의 길이가 `metrics["closed_trades"]`와 같을 때만 전체 청산 기록(`trades_complete`)으로 봅니다. 시즌처럼 범위로 거른 거래를 넘길 때는 `closed_trades`도 같은 범위의 개수로 맞춰야 합니다. 전체 원장의 개수와 다르면 `TRADE_HISTORY_INCOMPLETE`와 `STOP_EXIT_SHARE_UNAVAILABLE`로 차단됩니다. 이전에는 목록을 직접 넘기면 개수를 비교하지 않았습니다. `compute_performance_metrics`의 결과에는 `market`이 없으므로 `LaneRecord.market`은 호출자가 채웁니다.

| 신호 감사 상태 | 차단 코드 |
|---|---|
| 경로 생략 또는 파일 부재 | `SIGNAL_AUDIT_NOT_AVAILABLE` |
| 파일 읽기 실패, JSON 오류, 계약 필드 누락 또는 잘못된 값 | `SIGNAL_AUDIT_UNREADABLE` |
| 레인 시장 미확인 | `SIGNAL_AUDIT_MARKET_UNKNOWN` |
| 감사와 레인 시장 불일치 | `SIGNAL_AUDIT_MARKET_MISMATCH` |
| 감사 판정과 요구값 불일치 | `SIGNAL_AUDIT_VERDICT_MISMATCH` |

평균 투자 비중을 알 수 없으면 기존 `EXPOSURE_UNAVAILABLE`로, 비교 지수의 수익률이 없으면 `BENCHMARK_UNAVAILABLE`로 차단합니다. 비유한 지표는 기존 `NON_FINITE_METRICS`로 차단합니다. 각 차단 사유는 `code`, `message`, 실제값 `actual`, 기준값 `threshold`, 상태 `status`를 기록합니다. 자료가 불충분한 조건은 `UNKNOWN`, 감사 파일 부재는 `NOT_AVAILABLE`, 확인한 값이 기준에 미달하면 `FAIL`입니다.

보고서 스키마 라벨은 `tradingagents.satellite-promotion/v1`을 유지합니다. 새 보고서와 옛 보고서는 `criteria`에 새 키(`require_exposure_adjusted_excess` 등)가 있는지로 구분합니다. 라벨은 같지만 변화가 추가만 있는 것은 아닙니다. (1) 비유한 입력이 있으면 `measured`의 `sessions`, `total_return_pct` 등이 NaN이 아니라 `null`이 되고 `sized_closed_trades`도 `null`일 수 있습니다. (2) `EXPOSURE_UNAVAILABLE`과 `BENCHMARK_DRAWDOWN_UNAVAILABLE`이 나오는 조건이 넓어졌습니다(더 엄격한 방향). (3) 기본 기준(청산 40건, 손절 비율, 신호 감사 PASS 필수)이 바뀌어 같은 라벨 아래에서 `eligible`의 의미가 달라졌습니다. 이 보고서를 읽는 코드는 `lane_comparison.py` 하나뿐이고 `eligible`, `blockers[].code`·`message`, `measured.excess_return_pct`만 사용하므로 호환됩니다. `code_revision`에는 평가 코드의 Git HEAD(`head`), 변경 여부(`dirty`), 확인하지 못한 이유(`reason`)가 들어갑니다. `.git`이 없거나 확인에 실패하면 `head`와 `dirty`는 `null`이고, 환경 변수 `TRADINGAGENTS_SOURCE_SHA`가 있으면 그 값을 `head`로 쓰며 체크아웃 HEAD와 다르면 `dirty`는 `null`입니다. 프로세스마다 한 번만 계산합니다. `input_hashes`에는 레인 기록과 적용된 기준을 정렬된 JSON으로 직렬화한 SHA-256, 읽은 감사 파일 원본의 SHA-256을 기록합니다. 확인할 수 없는 리비전이나 파일 해시는 `null`입니다.

기존의 평면 criteria JSON을 그대로 읽으며 저장된 값은 유지합니다. 예를 들어 `min_closed_trades: 20`이 명시되어 있으면 20건을 적용합니다. 생략한 항목에는 현재 기본값을 적용하고 생소한 키는 건너뜁니다. `require_exposure_adjusted_excess: false`, `max_stop_exit_share_pct: null`, `required_signal_verdict: null`은 각각 해당 보고서 조건을 끕니다.

전략에 맡길 비중과 코어 ETF를 둘 계좌는 투자자가 정합니다. 기본값은 비어 있고, 이때 결과는 `allocation.status = NOT_SET`입니다. 정하려면 아래와 같이 criteria JSON을 만들고 `--criteria`로 넘깁니다. 이 비중은 형식을 보이는 예시입니다.

```json
{
  "satellite_steps_pct": [10, 20, 30],
  "core_account": "ISA"
}
```

## 후속 로드맵

외부 심층 검토(R01~R19)를 현재 코드에 다시 대조한 결과와 우선순위별 후속 계획은 [외부 심층 검토 검증과 후속 개선 로드맵](review_remediation_roadmap_20261202_ko.md)에 있습니다. 이 문서의 재현 비교 수치는 그 로드맵의 P0 항목(첫날 MDD, 체결 조건, 비교 기간)이 고쳐지기 전에는 검증된 성과로 인용하지 않습니다.
