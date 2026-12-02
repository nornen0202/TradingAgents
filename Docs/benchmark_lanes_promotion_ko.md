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

기본 기준은 63거래일 이상, 자본의 1% 이상을 쓴 청산 20건 이상, 비용 차감 후 지수 ETF 초과, 최대 낙폭이 지수 ETF보다 얕을 것, 그리고 재현이 아닌 전진(shadow) 기록일 것입니다. 재현 리포트는 항상 `REPLAY_EVIDENCE_ONLY`로 미통과입니다.

전략에 맡길 비중과 코어 ETF를 둘 계좌는 투자자가 정합니다. 기본값은 비어 있고, 이때 결과는 `allocation.status = NOT_SET`입니다. 정하려면 JSON 파일을 만들어 `--criteria`로 넘깁니다.

```json
{
  "satellite_steps_pct": [10, 20, 30],
  "core_account": "ISA"
}
```

위 숫자는 예시일 뿐 권고값이 아닙니다.

## 후속 로드맵

외부 심층 검토(R01~R19)를 현재 코드에 다시 대조한 결과와 우선순위별 후속 계획은 [외부 심층 검토 검증과 후속 개선 로드맵](review_remediation_roadmap_20261202_ko.md)에 있습니다. 이 문서의 재현 비교 수치는 그 로드맵의 P0 항목(첫날 MDD, 체결 조건, 비교 기간)이 고쳐지기 전에는 검증된 성과로 인용하지 않습니다.
