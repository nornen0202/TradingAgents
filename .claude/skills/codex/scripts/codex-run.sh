#!/usr/bin/env bash
# codex-run.sh — Claude Code -> Codex CLI (ChatGPT OAuth) bridge.
# Claude receives only a short envelope + Codex's final message, never Codex's raw transcript.
#
# Usage:
#   codex-run.sh ask    [opts] "<prompt>"          # read-only: explore / analyze / read & summarize / second opinion
#   codex-run.sh review [opts] [--base REF|--uncommitted|--commit SHA] ["<focus>"]   # read-only code review
#   codex-run.sh impl   [opts] "<spec>"            # workspace-write implementation (needs clean tree or --worktree)
#   codex-run.sh resume [opts] "<follow-up>"       # continue the last Codex session in this dir
#   codex-run.sh whoami                            # which ChatGPT account this would use
# opts: --account NAME  -C DIR  --effort low|medium|high|xhigh  -m MODEL  --timeout SEC  --worktree  --max-lines N
#
# Env CODEX_RUN_SANDBOX overrides the sandbox (cloud VMs without a usable Linux sandbox).
# Account (ChatGPT login) resolution, first match wins:
#   --account NAME > $CODEX_ACCOUNT > $CODEX_HOME already set > ~/.claude/skills/codex/account file > "default"
#   NAME "default" = ~/.codex ; any other NAME = ~/.codex-accounts/NAME (its own auth.json, shared config).
set -uo pipefail

MODE="${1:-}"; shift || true
DIR="$PWD"; EFFORT=""; MODEL=""; TIMEOUT=900; WORKTREE=0; MAXL=150; ACCOUNT="${CODEX_ACCOUNT:-}"
REVIEW_ARGS=(); PROMPT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --account) ACCOUNT="$2"; shift 2;;
    -C) DIR="$2"; shift 2;;
    --effort) EFFORT="$2"; shift 2;;
    -m|--model) MODEL="$2"; shift 2;;
    --timeout) TIMEOUT="$2"; shift 2;;
    --worktree) WORKTREE=1; shift;;
    --max-lines) MAXL="$2"; shift 2;;
    --base|--commit) REVIEW_ARGS+=("$1" "$2"); shift 2;;
    --uncommitted) REVIEW_ARGS+=("$1"); shift;;
    *) PROMPT="${PROMPT:+$PROMPT }$1"; shift;;
  esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [ -z "$ACCOUNT" ] && [ -z "${CODEX_HOME:-}" ] && [ -s "$ROOT/account" ]; then
  ACCOUNT="$(tr -d ' \r\n' <"$ROOT/account")"
fi
if [ -n "$ACCOUNT" ]; then
  if [ "$ACCOUNT" = default ]; then unset CODEX_HOME; else export CODEX_HOME="$HOME/.codex-accounts/$ACCOUNT"; fi
fi
ACCT_LABEL="${ACCOUNT:-${CODEX_HOME:-default}}"

RUN_DIR="$ROOT/var/runs"; mkdir -p "$RUN_DIR"
find "$RUN_DIR" -type f -mtime +7 -delete 2>/dev/null  # transcripts may hold project data: keep 7 days
ID="$(date +%Y%m%d-%H%M%S)-$MODE-$$"
OUT="$RUN_DIR/$ID.md"; ERR="$RUN_DIR/$ID.err"

esc() { printf '%s' "$1" | tr '\n\r\t' '   ' | sed 's/\\/\\\\/g; s/"/\\"/g'; }
env_out() { # status reason
  local tok; tok="$(grep -A1 -i '^tokens used' "$ERR" 2>/dev/null | tail -1 | tr -dc '0-9')"
  printf '{"ts":"%s","mode":"%s","account":"%s","dir":"%s","status":"%s","reason":"%s","elapsed_s":%s,"codex_tokens":%s,"out":"%s"}\n' \
    "$(date -Is)" "$(esc "$MODE")" "$(esc "$ACCT_LABEL")" "$(esc "$DIR")" "$1" "$(esc "$2")" "${ELAPSED:-0}" "${tok:-null}" "$(esc "$OUT")" | tee -a "$ROOT/var/ledger.jsonl"
}

command -v codex >/dev/null || { env_out SKIPPED "codex CLI not installed"; exit 0; }
if [ "$MODE" = whoami ]; then
  echo "account=$ACCT_LABEL CODEX_HOME=${CODEX_HOME:-$HOME/.codex}"; codex login status 2>&1 | head -2; exit 0
fi
codex login status >/dev/null 2>&1 || { env_out SKIPPED "account $ACCT_LABEL not logged in (user runs: CODEX_HOME=${CODEX_HOME:-~/.codex} codex login)"; exit 0; }
[ -n "$MODE" ] || { sed -n 2,17p "$0"; exit 0; }

# Output contract appended to every prompt: keeps Codex's final message small for Claude.
CONTRACT=$'\n\n---\nOutput contract (for an orchestrating agent with a tight context budget):\n- Final message <= 60 lines, Korean or English, no preamble.\n- Cite evidence as path:line. Mark each claim VERIFIED (you ran/read it) or UNVERIFIED.\n- For findings use: [Critical|Warning|Suggestion] path:line — problem — concrete fix.\n- Do not paste whole files or long logs.'

COMMON=(-c approval_policy=never --skip-git-repo-check -o "$OUT")
[ -n "$EFFORT" ] && COMMON+=(-c "model_reasoning_effort=$EFFORT")
[ -n "$MODEL" ] && COMMON+=(-m "$MODEL")

case "$MODE" in
  ask)
    CMD=(codex exec -s "${CODEX_RUN_SANDBOX:-read-only}" "${COMMON[@]}" -C "$DIR" "$PROMPT$CONTRACT");;
  review)
    [ ${#REVIEW_ARGS[@]} -eq 0 ] && REVIEW_ARGS=(--uncommitted)
    if [ -z "$PROMPT" ]; then
      CMD=(codex exec review -c "sandbox_mode=${CODEX_RUN_SANDBOX:-read-only}" "${COMMON[@]}" "${REVIEW_ARGS[@]}")
    else  # codex exec review rejects a focus prompt together with a selector -> focused review via exec
      case "${REVIEW_ARGS[0]}" in
        --base) SEL="the changes of this branch against ${REVIEW_ARGS[1]} (git diff ${REVIEW_ARGS[1]}...HEAD)";;
        --commit) SEL="commit ${REVIEW_ARGS[1]} (git show ${REVIEW_ARGS[1]})";;
        *) SEL="the uncommitted changes (git diff HEAD, plus untracked files from git status)";;
      esac
      CMD=(codex exec -s "${CODEX_RUN_SANDBOX:-read-only}" "${COMMON[@]}" -C "$DIR" "Code review of $SEL. Read the diff and the surrounding code; report real defects only. Focus: $PROMPT$CONTRACT")
    fi;;
  impl)
    if [ $WORKTREE -eq 0 ] && [ -n "$(git -C "$DIR" status --porcelain 2>/dev/null)" ]; then
      env_out REFUSED "dirty tree: commit/stash first or pass --worktree"; exit 0
    fi
    CMD=(codex exec -s "${CODEX_RUN_SANDBOX:-workspace-write}" "${COMMON[@]}" -C "$DIR")
    [ $WORKTREE -eq 1 ] && CMD+=(--worktree)
    CMD+=("$PROMPT$CONTRACT"$'\n- End with: files changed, tests run + result, open risks.');;
  resume)
    CMD=(codex exec resume --last -c approval_policy=never --skip-git-repo-check -o "$OUT" "$PROMPT$CONTRACT");;
  *) env_out ERROR "unknown mode $MODE"; exit 0;;
esac

START=$(date +%s)
( cd "$DIR" && timeout "$TIMEOUT" "${CMD[@]}" </dev/null >/dev/null 2>"$ERR" ); RC=$?
ELAPSED=$(( $(date +%s) - START ))

if [ $RC -eq 124 ]; then env_out TIMEOUT "exceeded ${TIMEOUT}s"
elif [ $RC -ne 0 ] || [ ! -s "$OUT" ]; then env_out ERROR "rc=$RC: $(tail -2 "$ERR" | cut -c1-200)"; exit 0
else env_out OK ""
fi
[ -s "$OUT" ] || exit 0
L=$(awk 'END{print NR}' "$OUT")
echo "----- codex final message ($L lines) -----"
head -n "$MAXL" "$OUT"; echo
[ "$L" -gt "$MAXL" ] && echo "[truncated; full text: $OUT]"
exit 0
