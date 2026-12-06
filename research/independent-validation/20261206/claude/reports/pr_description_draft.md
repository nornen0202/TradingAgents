# (로컬 초안, 게시하지 않음) Independent evidence review 2026-12-06 — Claude

## 변경
- `research/independent-validation/20261206/claude/` 아래에만 추가했다. 검산 스크립트, 계약 테스트(xfail strict), 보고서 사본이다.
- 구현 코드와 운영 설정은 바꾸지 않았다.

## 검증
- `python -m pytest research/independent-validation/20261206/claude/tests -q -p no:cacheprovider` → 5 passed, 11 xfailed
- 원결과 해시 4종, 입력 동결 해시 4종, C5 NAV 21/21, 비용 21/21, 시점 출처 21/21이 모두 PASS이다.

## 판정
- Measurement: 산술 PASS, 증거 품질 FAIL/UNKNOWN. Economic: INCONCLUSIVE. Operational: NOT_AUTHORIZED.

## 주요 결함 (P1)
- Gate 0: 정책 해시 누락 시 PASS, 분봉 비율과 건수 불대조, 대사 키가 거칠고 상쇄됨.
- KR ETF에 주식 매도세 부과, ETF 중간 결측을 comparable로 처리.
- 분봉 trigger가 다단계 계획을 가격 접촉으로 축약함(003230 11-27 사례).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
