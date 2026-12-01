#!/usr/bin/env bash
# Check the canonical compiler reference at the generated integration boundary.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/.ai-suite/layer2-cognitive/memory/core.sh"
BLOCK="$(generate_markdown_block "$ROOT_DIR/.ai-suite" /tmp/suite-fixture codex START END)"
printf '%s\n' "$BLOCK" | python3 "$ROOT_DIR/tests/compiler_security_contracts.py" integration --self-test
[[ -f "$ROOT_DIR/.ai-suite/layer2-cognitive/meta-compiler/prompt-compiler.md" ]]
printf 'PASS: canonical prompt compiler resolves from generated guidance\n'
