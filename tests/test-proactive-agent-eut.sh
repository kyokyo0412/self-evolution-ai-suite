#!/usr/bin/env bash
# Exercise real all-agent installation; no fake suite or disabled copy helpers.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/proactive-eut.XXXXXX")
trap 'rm -rf "$SANDBOX"' EXIT
mkdir -p "$SANDBOX/home" "$SANDBOX/project"
PROJECT="$SANDBOX/project"
# shellcheck source=/dev/null
source "$ROOT/tests/lib/proactive-contracts.sh"
HOME="$SANDBOX/home" AI_MEMORY_PROJECT_DIR="$PROJECT/.ai-memory" \
  AI_MEMORY_GLOBAL_DIR="$SANDBOX/home/.ai-suite/memory" \
  bash "$ROOT/ai-suite" enable --scope project --project "$PROJECT" --agent all >/dev/null
for agent in cursor claude opencode continue roo-code codex; do
  case "$agent" in
    cursor) configuration="$PROJECT/.cursorrules" ;;
    claude) configuration="$PROJECT/CLAUDE.md" ;;
    opencode) configuration="$PROJECT/.opencode/instructions.md" ;;
    continue) configuration="$PROJECT/.continue/prompts/ai-suite.prompt" ;;
    roo-code) configuration="$PROJECT/.roorules" ;;
    codex) configuration="$PROJECT/AGENTS.md" ;;
  esac
  assert_active_proactive_policy "$agent" "$configuration" "$PROJECT"
  printf 'PASS: %s installed policy preserves proactive authorized execution.\n' "$agent"
done
