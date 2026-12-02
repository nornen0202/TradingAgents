@AGENTS.md

<!-- codex-collab:begin -->
## Claude ↔ Codex 분담 (이 저장소)
- 공통 규칙은 `AGENTS.md`(있을 때) 하나로 유지한다(Codex도 같은 파일을 읽는다). 이 블록에는 Claude 전용 분담만 둔다.
- Claude: 요구사항·설계 결정, 결과 해석, 최종 검증과 커밋. Codex(`codex` 스킬): 탐색, 명세된 구현, 테스트-수정 루프, 커밋 전 교차 리뷰(`review --uncommitted`).
- TradingAgents: 원격·PR 규칙은 `AGENTS.md`(fork 우선)를 따른다. Codex `impl`도 같은 규칙을 따르며 push/PR은 Claude가 확인 후 수행한다. API 키·계좌 정보는 Codex 프롬프트에 넣지 않는다.
- 클라우드 세션(claude.ai/code): 시작 훅 `.claude/codex/cloud-setup.sh`가 Codex를 준비하고 `[codex-cloud]` 상태 한 줄을 남긴다. OK면 이 저장소의 `codex` 스킬을 로컬과 같이 쓴다. SKIPPED/ERROR면 사용자에게 한 번 알리고(재시드: 키트 `cloud/cloud-seed.sh`) Claude 단독으로 진행한다.
<!-- codex-collab:end -->
