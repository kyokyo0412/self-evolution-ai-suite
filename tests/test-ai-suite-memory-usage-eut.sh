#!/usr/bin/env bash
# Verify installed memory guidance and APIs through the public project lifecycle.
set -euo pipefail
MEMORY_USAGE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MEMORY_USAGE_SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/ai-memory-usage.XXXXXX")
trap 'rm -rf "$MEMORY_USAGE_SANDBOX"' EXIT
export AI_MEMORY_PROJECT_DIR="$MEMORY_USAGE_SANDBOX/project/.ai-memory"
export AI_MEMORY_GLOBAL_DIR="$MEMORY_USAGE_SANDBOX/global-memory"
mkdir -p "$MEMORY_USAGE_SANDBOX/project"

assert_guidance() {
    local instruction="$1" target="$2" agent="$3"
    grep -Fq '### Memory System' "$instruction"
    grep -Fq ".ai-memory/$agent/index/" "$instruction"
    # shellcheck disable=SC2088 # Assert the literal home-relative path in guidance.
    grep -Fq '~/.ai-suite/memory/'"$agent/tasks/" "$instruction"
    grep -Fq "$target/scripts/memory.sh" "$instruction"
    [[ -f "$target/scripts/memory.sh" ]]
}

for memory_usage_agent in codex cursor; do
    bash "$MEMORY_USAGE_ROOT/ai-suite" enable --scope project --agent "$memory_usage_agent" --project "$MEMORY_USAGE_SANDBOX/project"
    memory_usage_target="$MEMORY_USAGE_SANDBOX/project/.$memory_usage_agent"
    memory_usage_instruction="$MEMORY_USAGE_SANDBOX/project/AGENTS.md"
    [[ "$memory_usage_agent" != cursor ]] || memory_usage_instruction="$MEMORY_USAGE_SANDBOX/project/.cursorrules"
    assert_guidance "$memory_usage_instruction" "$memory_usage_target" "$memory_usage_agent"
    [[ -d "$AI_MEMORY_PROJECT_DIR/$memory_usage_agent/index" ]]
    [[ -d "$AI_MEMORY_GLOBAL_DIR/$memory_usage_agent/tasks" ]]
    bash -c '
        set -euo pipefail
        source "$1"
        ai_memory_save_index "$2" installed-api "installed helper persists"
        [[ "$(ai_memory_load_index "$2" installed-api)" == "installed helper persists" ]]
    ' memory-installed "$memory_usage_target/scripts/memory.sh" "$memory_usage_agent"
    bash "$MEMORY_USAGE_ROOT/ai-suite" disable --scope project --agent "$memory_usage_agent" --project "$MEMORY_USAGE_SANDBOX/project"
    [[ "$(cat "$AI_MEMORY_PROJECT_DIR/$memory_usage_agent/index/installed-api.md")" == 'installed helper persists' ]]
done
printf 'Installed memory guidance, initialization, persistence, and removal preservation passed.\n'
