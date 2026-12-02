#!/usr/bin/env bash
# Claude Code cloud session bootstrap for Codex (ChatGPT OAuth). Runs from the repo's SessionStart hook.
# Local machines: exits immediately. Cloud: installs Codex CLI if missing, seeds auth from the
# environment variable CODEX_AUTH_JSON_B64 (set in the claude.ai cloud environment), checks health,
# exports CODEX_HOME for later Bash calls, and prints ONE status line into Claude's context.
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
set -uo pipefail
say() { echo "[codex-cloud] $*"; }
CODEX_VERSION="${CODEX_VERSION:-0.167.2}"
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
mkdir -p "$CODEX_HOME"
envf() { [ -n "${CLAUDE_ENV_FILE:-}" ] && echo "export $1=\"$2\"" >> "$CLAUDE_ENV_FILE"; }

# 1) CLI (put `npm i -g @openai/codex@<ver>` in the environment setup script to get it cached)
if ! command -v codex >/dev/null 2>&1; then
  npm i -g "@openai/codex@$CODEX_VERSION" >/tmp/codex-npm.log 2>&1 || { say "SKIPPED: npm install failed (allow registry.npmjs.org): $(tail -1 /tmp/codex-npm.log)"; exit 0; }
fi

# 2) TLS: the cloud egress proxy may present its own CA; point Codex at the system bundle
for ca in /etc/ssl/certs/ca-certificates.crt /etc/pki/tls/certs/ca-bundle.crt; do
  [ -s "$ca" ] && { export CODEX_CA_CERTIFICATE="$ca"; envf CODEX_CA_CERTIFICATE "$ca"; break; }
done
envf CODEX_HOME "$CODEX_HOME"

# 3) auth: seed only if missing (never overwrite a refreshed file within the same VM)
if [ ! -s "$CODEX_HOME/auth.json" ]; then
  if [ -z "${CODEX_AUTH_JSON_B64:-}" ]; then say "SKIPPED: CODEX_AUTH_JSON_B64 not set in this cloud environment"; exit 0; fi
  TMP="$(mktemp "$CODEX_HOME/.seed.XXXXXX")"; chmod 600 "$TMP"
  if printf '%s' "$CODEX_AUTH_JSON_B64" | base64 -d > "$TMP" 2>/dev/null && \
     python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["tokens"]["refresh_token"]' "$TMP" 2>/dev/null; then
    mv "$TMP" "$CODEX_HOME/auth.json"
  else rm -f "$TMP"; say "ERROR: CODEX_AUTH_JSON_B64 is not a valid Codex auth.json (re-copy it with cloud-seed.sh)"; exit 0; fi
fi
chmod 600 "$CODEX_HOME/auth.json"
[ -s "$CODEX_HOME/config.toml" ] || cat > "$CODEX_HOME/config.toml" <<'EOF'
model_reasoning_effort = "high"
cli_auth_credentials_store = "file"
approval_policy = "never"
EOF

# 4) seed age: tokens live ~10 days and Codex refreshes after ~8; a refresh in a throwaway VM
#    is never saved back, so reseed from your PC before that (kit: cloud/cloud-seed.sh)
AGE=$(python3 -c 'import json,sys,datetime as D
t=json.load(open(sys.argv[1])).get("last_refresh","")
print((D.datetime.now(D.timezone.utc)-D.datetime.fromisoformat(t[:19]+"+00:00")).days if t else -1)' "$CODEX_HOME/auth.json" 2>/dev/null || echo -1)

# 5) sandbox: Codex's Linux sandbox may be unavailable inside the VM; the VM itself is disposable
if ! codex sandbox -- true >/dev/null 2>&1; then envf CODEX_RUN_SANDBOX danger-full-access; SB="vm-only"; else SB="codex"; fi

# 6) expose the repo-scoped skill at the path the docs use
if [ -d "${CLAUDE_PROJECT_DIR:-.}/.claude/skills/codex" ] && [ ! -e "$HOME/.claude/skills/codex" ]; then
  mkdir -p "$HOME/.claude/skills" && ln -s "${CLAUDE_PROJECT_DIR:-.}/.claude/skills/codex" "$HOME/.claude/skills/codex"
fi

if codex login status >/dev/null 2>&1; then
  W=""; [ "${AGE:--1}" -ge 7 ] && W=" WARNING: seed is ${AGE} days old; ask the user to reseed (cloud-seed.sh) — it stops working after ~8-10 days"
  say "OK: codex $(codex --version 2>/dev/null | awk '{print $NF}') logged in (seed age ${AGE}d, sandbox ${SB}). Use the codex skill.${W}"
else
  say "ERROR: codex not logged in with the seeded auth (expired or revoked?). Ask the user to run cloud-seed.sh and update CODEX_AUTH_JSON_B64."
fi
exit 0
