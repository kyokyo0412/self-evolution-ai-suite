#!/usr/bin/env bash
set -euo pipefail

# test-safety-rules-structural-contracts.sh
# Validates that all safety rules across core registry and domain extensions have
# a standardized structure with explicit Negative Constraints and [X] checkbox items.

SAFETY_DIR=".ai-suite/layer3-registry/safety"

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

echo "=== [SDET Contract Gate] Validating Safety Rules Structural Rigor ==="

ALL_SAFETY_FILES=("$SAFETY_DIR"/*.md)
for rule in .ai-suite/layer3-registry/domains/*/rules/*.mdc; do
  [[ ! -f "$rule" ]] || ALL_SAFETY_FILES+=("$rule")
done

for f in "${ALL_SAFETY_FILES[@]}"; do
  base=$(basename "$f")

  # Check 1: Top-level title or # heading
  if grep -q '^# ' "$f"; then
    pass "$base: Top-level heading present"
  else
    fail "$base: Missing top-level heading"
  fi

  # Check 2: Negative Constraints section
  if grep -qiE '^##+ Negative Constraints' "$f"; then
    pass "$base: Negative Constraints section present"
  else
    fail "$base: Missing Negative Constraints section"
  fi

  # Check 3: Negative constraint checkboxes [X]
  if grep -qE '^\- \[[xX]\]' "$f"; then
    pass "$base: Checkbox negative constraints [X] present"
  else
    fail "$base: Missing [X] negative constraint entries"
  fi
done

echo "Summary: $PASS passed, $FAIL failed"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
