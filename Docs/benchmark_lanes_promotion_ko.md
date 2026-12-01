# 진입 방식 비교 레인과 실계좌 전환 관문

외부 벤치마킹(PRISM-INSIGHT, FINSABER, Agent Market Arena, 코스콤 RA 테스트베드)에서 나온 개선 로드맵의 첫 구현입니다. 질문은 두 가지입니다.

1. 같은 보고서·같은 후보·같은 비용에서 LLM이 진입을 결정하면 규칙만 쓸 때보다 나은가?
2. 어느 방식이든 비용을 빼고도 지수 ETF(KODEX 200 / SPY)를 이기는가?

모든 새 설정의 기본값은 기존 동작과 같습니다. `enabled.json`에 아무것도 넣지 않으면 아무것도 바뀌지 않습니다.

## 자동매매 정책 필드 (`autotrader/enabled.json`)

| 키 | 기본값 | 값 | 설명 |
|---|---|---|---|
| `entry_mode` | `llm_gate` | `llm_gate` / `rules_only` / `rules_llm_veto` | 진입을 누가 결정하는지. `rules_*`는 전날까지 일봉으로 추세 규칙(20일선 > 60일선, 60일 수익률 양수, 20일선 대비 15% 이내)을 계산합니다 |
| `loss_reentry_cooldown_hours` | `0` (끔) | 0~720 | 손실 청산한 종목을 이 시간 동안 다시 사지 않습니다. PRISM 기본값은 24 |
| `exposure_mode` | `off` | `off` / `shadow` / `live` | KODEX 200·SPY의 120일선과 고점 대비 낙폭으로 UPTREND / UNDER_PRESSURE / CORRECTION 판정. `shadow`는 기록만, `live`는 신규 진입 슬롯을 줄입니다 |
| `exposure_under_pressure_slot_ratio` | `0.5` | 0~1 | UNDER_PRESSURE일 때 신규 진입에 쓸 수 있는 슬롯 비율 |
| `exposure_correction_slot_ratio` | `0.0` | 0~1 | CORRECTION일 때 비율. 0이면 신규 진입 없음 (보유 종목은 강제 매도하지 않음) |

규칙 레인과 노출 판정은 일봉이 필요하므로 켜져 있을 때만 KIS 조회 API로 일봉을 읽습니다. 결과는 `autotrader/rules-cache/<market>-<date>.json`에 하루 단위로 저장해 틱마다 다시 조회하지 않습니다.

청산 거래에는 `max_favorable_pct`(보유 중 최고 상승률)가 기록됩니다. 성과 지표의 `profit_capture`는 20% 이상 올랐던 거래의 실현 수익 중앙값과 최고 상승 중앙값을 보여 줍니다. PRISM이 "주도주를 너무 일찍 판다"를 찾아낸 바로 그 지표입니다.

## 재현 비교 리포트

```powershell
python -m tradingagents.execution.lane_comparison `
  --archive-dir G:\TradingAgentsData\archive --market KR `
  --start 2026-09-01 --end 2026-11-28 `
  --state-dir H:\TradingAgentsRuntime\runtime\local-automation `
  --out-dir G:\TradingAgentsData\archive\reports\lanes
```

세 레인을 기존 `autotrader_replay`로 각각 돌리고, 지수 ETF와 함께 한 표로 씁니다. "규칙만 대비" 열이 음수면 LLM이 같은 후보에서 규칙보다 못했다는 뜻입니다.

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
