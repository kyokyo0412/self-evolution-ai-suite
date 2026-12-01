#!/usr/bin/env bash
set -euo pipefail

# test-prompt-compiler-code-quality-contracts.sh
# Validates that prompt-compiler and prompt-request-brief mandate
# deterministic resource lifecycles, language robustness, and dynamic test assertions.

PROMPT_COMPILER=".ai-suite/layer2-cognitive/meta-compiler/prompt-compiler.md"
PROMPT_BRIEF=".ai-suite/layer2-cognitive/templates/prompt-request-brief.md"

PASS=0
FAIL=0

pass() {
  PASS=$((PASS + 1))
  printf '  \033[32mPASS\033[0m %s\n' "$1"
}

fail() {
  FAIL=$((FAIL + 1))
  printf '  \033[31mFAIL\033[0m %s\n' "$1" >&2
}

echo "=== [SDET Contract Gate] Validating Prompt Compiler & Template Quality Contracts ==="

# 1. prompt-compiler.md mandates deterministic resource lifecycles and language robustness in generated prompts
if grep -qiE "resource (lifecycle|cleanup|management)|defer" "$PROMPT_COMPILER" && \
   grep -qiE "error wrapping|boundary validation|explicit errors" "$PROMPT_COMPILER" && \
   grep -qiE "(dynamically computed|anti-hardcoding)" "$PROMPT_COMPILER"; then
  pass "prompt-compiler.md embeds resource lifecycles, language robustness, and anti-hardcoding in prompt generation"
else
  fail "prompt-compiler.md missing resource lifecycles, language robustness, or anti-hardcoding instructions"
fi

# 2. prompt-request-brief.md provides guidance for resource lifecycles and anti-hardcoding
if grep -qiE "Specific Rules|Applicable rules" "$PROMPT_BRIEF" && \
   grep -qiE "Memory safety|resource cleanup" "$PROMPT_BRIEF" && \
   grep -qiE "(concrete tests|observable.*cases)" "$PROMPT_BRIEF"; then
  pass "prompt-request-brief.md supplies scoped safety constraints and concrete validation inputs"
else
  fail "prompt-request-brief.md missing resource lifecycle or dynamic assertion guidance"
fi

echo "Summary: $PASS passed, $FAIL failed"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
