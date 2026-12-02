---
name: codex
description: >-
  Run OpenAI Codex (local CLI, ChatGPT OAuth subscription — not API) as a second, different-model agent and get back only a short envelope + its final message. Use (1) for an independent cross-model review of a diff, plan or design before claiming work done or before commit/push; (2) to offload token-heavy, well-specified work — repo-wide exploration, root-cause hunts, test-fix loops, mechanical multi-file edits, boilerplate — so the raw transcript never enters Claude's context; (3) for a second opinion when stuck after 2 failed attempts. Also when the user says codex, GPT, 코덱스, 교차검증, cross-check.
allowed-tools: Bash(bash ~/.claude/skills/codex/scripts/codex-run.sh *) Bash(bash .claude/skills/codex/scripts/codex-run.sh *) Bash(git *) Read Grep
---

# codex — Claude orchestrates, Codex does the heavy lifting / cross-checks

Runner: `bash ~/.claude/skills/codex/scripts/codex-run.sh <mode> [opts] "<prompt>"` (in a repo that ships this skill and has no home copy: `bash .claude/skills/codex/scripts/codex-run.sh ...`)
It always exits 0 and prints one JSON envelope line (`status`: OK | SKIPPED | REFUSED | TIMEOUT | ERROR), then Codex's final message (capped). Full text and stderr stay in `~/.claude/skills/codex/var/runs/`; read them only if the capped message is insufficient. Every call is appended to `var/ledger.jsonl`.

| mode | sandbox | use for |
|---|---|---|
| `ask` | read-only | exploration, "where/why is X", root-cause analysis, plan critique, design second opinion |
| `review [--base REF \| --uncommitted \| --commit SHA] ["focus"]` | read-only | cross-model code review (default `--uncommitted`) |
| `impl [--worktree] "spec"` | workspace-write | implement a precise spec; refuses a dirty tree unless `--worktree` |
| `whoami` | — | show which ChatGPT account/CODEX_HOME is used |
| `resume "follow-up"` | as before | continue the last Codex session in this directory (keeps Codex's context, not Claude's) |

Opts: `--account NAME`, `-C DIR`, `--effort low|medium|high|xhigh` (default from `~/.codex/config.toml`), `-m MODEL`, `--timeout SEC` (default 900), `--max-lines N`.
Run long jobs with `run_in_background: true`; continue other work meanwhile.

## Routing (decide before doing the work yourself)
- **Codex**: codebase exploration, root-cause hunts, reading/summarizing big files and logs, precise implementation, test-fix loops, cross-model review. It runs on the ChatGPT subscription quota, so Claude tokens go only to the brief and the short result.
- **Claude itself**: ambiguous requirements, architecture decisions, talking with the user, final integration and verification.

## Account
`whoami` prints the ChatGPT account in use. Default comes from `~/.claude/skills/codex/account` (set by the kit installer; `CODEX_HOME` in Claude settings points the plugin at the same profile). Override per call with `--account NAME` (`default` = `~/.codex`). Never log in for the user; if `SKIPPED ... not logged in`, give them the printed `codex login` command.

## Rules
- Write the prompt as a self-contained brief: goal, exact files/area, constraints, what done looks like, test command. Codex also reads the repo's `AGENTS.md`.
- Codex output is advisory evidence, not truth: verify each Critical/Warning against the code (read the cited lines) before acting; discard what doesn't hold. Never report Codex's claim as verified unless you checked it.
- After `impl`: review `git diff --stat` and the diff of risky files yourself, run the project's tests, then optionally `review --uncommitted` for a cross-check.
- Never run two writers on the same files: `impl` either on a clean tree with Claude idle on those files, or with `--worktree`.
- Default gates (cheap, high value): `review` before any commit/PR of non-trivial changes; `ask` for a plan critique before multi-file refactors. Skip for trivial edits.
- Do not send secrets or data the project forbids sending to external models (check project `AGENTS.md`/`CLAUDE.md`).
- `SKIPPED` (not installed / logged out) or `ERROR`: tell the user once, continue without Codex. Re-login is the user's job (`codex login`).
- Don't enable the plugin's `/codex:setup --enable-review-gate` automatically: it can loop and drain both quotas.

## Interactive alternatives (user-facing)
- Plugin `codex@openai-codex`: `/codex:review`, `/codex:adversarial-review`, `/codex:rescue --background`, `/codex:status`, `/codex:result`, `/codex:transfer`.
- Orca workers (`orchestration` skill) for long-running Codex sessions in their own worktree with supervision.
