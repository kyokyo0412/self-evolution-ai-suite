#!/usr/bin/env bash
# Verify bounded persistence in the native policy read by Cursor and Claude.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/never-give-up.XXXXXX")
trap 'rm -rf "$SANDBOX"' EXIT
mkdir -p "$SANDBOX/home" "$SANDBOX/project"
PROJECT="$SANDBOX/project"
# shellcheck source=/dev/null
source "$ROOT/tests/lib/proactive-contracts.sh"
for agent in cursor claude; do
  HOME="$SANDBOX/home" AI_MEMORY_PROJECT_DIR="$PROJECT/.ai-memory" \
    AI_MEMORY_GLOBAL_DIR="$SANDBOX/home/.ai-suite/memory" \
    bash "$ROOT/ai-suite" enable --scope project --project "$PROJECT" --agent "$agent" >/dev/null
  if [[ "$agent" == cursor ]]; then
    configuration="$PROJECT/.cursorrules"
  else
    configuration="$PROJECT/CLAUDE.md"
  fi
  assert_active_proactive_policy "$agent" "$configuration" "$PROJECT"
done
printf 'PASS: explicit persistence remains bounded by authorization, budgets and production safety.\n'
