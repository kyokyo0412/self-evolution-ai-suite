#!/usr/bin/env bash
# validate-codex-rule-mapping.sh - Phase 1 requirements validation for Codex rule mapping
set -euo pipefail

PASS=0
FAIL=0

pass() {
  printf '  [PASS] %s\n' "$1"
  PASS=$((PASS + 1))
}

fail() {
  printf '  [FAIL] %s\n' "$1" >&2
  FAIL=$((FAIL + 1))
}

echo "=== Phase 1: Validating Requirements for Codex Rule Prompt Mapping ==="

FEATURE_FILE="tests/codex-rule-mapping.feature"

if [[ -f "$FEATURE_FILE" ]]; then
  pass "Feature file $FEATURE_FILE exists"
else
  fail "Feature file $FEATURE_FILE missing"
fi

for scenario in \
  "Scenario: AGENTS.md references every installed directive" \
  "Scenario: Rules are available in the Codex instruction and source context" \
  "Scenario: Multi-agent prompt generation preserves clean formatting"; do
  if grep -qF "$scenario" "$FEATURE_FILE"; then
    pass "Found scenario: $scenario"
  else
    fail "Missing scenario: $scenario"
  fi
done

for kw in "structured Markdown prompt sections" "without YAML frontmatter" ".codex/rules" "Codex-native rules" "Multi-agent prompt"; do
  if grep -qF "$kw" "$FEATURE_FILE"; then
    pass "Requirement keyword verified: $kw"
  else
    fail "Requirement keyword missing: $kw"
  fi
done

printf '\nRequirements Validation Result: %d passed, %d failed\n' "$PASS" "$FAIL"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
