#!/usr/bin/env bash
# Unknown legacy blocks require explicit migration; current owned files still uninstall.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/legacy-cleanup.XXXXXX")
trap 'rm -rf "$SANDBOX"' EXIT
mkdir -p "$SANDBOX/home" "$SANDBOX/project/.opencode/skills/custom"
PROJECT="$SANDBOX/project"
printf 'user custom skill' > "$PROJECT/.opencode/skills/custom/SKILL.md"
printf 'Some user content\n<!-- ai-suite:start -->\nLegacy config\n<!-- ai-suite:end -->\nMore user content' > "$PROJECT/.opencode.md"
cp "$PROJECT/.opencode.md" "$SANDBOX/legacy-original"
HOME="$SANDBOX/home" AI_MEMORY_PROJECT_DIR="$PROJECT/.ai-memory" \
  AI_MEMORY_GLOBAL_DIR="$SANDBOX/home/.ai-suite/memory" \
  bash "$ROOT/ai-suite" enable --scope project --project "$PROJECT" --agent opencode >/dev/null
HOME="$SANDBOX/home" bash "$ROOT/ai-suite" disable --scope project --project "$PROJECT" --agent opencode > "$SANDBOX/result" 2>&1
cmp -s "$PROJECT/.opencode.md" "$SANDBOX/legacy-original"
[[ "$(cat "$PROJECT/.opencode/skills/custom/SKILL.md")" == 'user custom skill' ]]
[[ ! -e "$PROJECT/.opencode/instructions.md" ]]
grep -Fq 'retaining unowned legacy instructions' "$SANDBOX/result"
printf 'PASS: current owned artifacts removed; unknown legacy instructions and custom skills preserved.\n'
