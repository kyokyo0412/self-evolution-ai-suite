#!/usr/bin/env bash
# Verify compatibility facades expose memory APIs and render executable guidance.
set -euo pipefail
MEMORY_CONTRACT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export SUITE_DIR="$MEMORY_CONTRACT_ROOT/.ai-suite"
# shellcheck disable=SC1091
source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
# shellcheck disable=SC1091
source "$SUITE_DIR/layer2-cognitive/memory/memory.sh"
for memory_contract_function in ai_memory_summary ai_memory_search ai_memory_validate_roots ai_memory_init_global; do
    [[ "$(type -t "$memory_contract_function")" == function ]]
done
memory_contract_output=$(generate_markdown_block "$SUITE_DIR" /fixture/.codex codex '<!-- start -->' '<!-- end -->')
for memory_contract_phrase in 'ai_memory_summary codex' 'ai_memory_search codex' '/fixture/.codex/scripts/memory.sh'; do
    [[ "$memory_contract_output" == *"$memory_contract_phrase"* ]]
done
printf 'Memory API and generated guidance contracts passed.\n'
