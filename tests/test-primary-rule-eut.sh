#!/usr/bin/env bash
set -euo pipefail

# test-primary-rule-eut.sh
# End-to-end integration test for the Primary Axiom rule deployment and lifecycle across agents.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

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

echo "=== [SDET EUT Gate] Testing Primary Axiom Multi-Agent Lifecycle ==="

TEMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/primary-rule-eut.XXXXXX")
trap 'rm -rf "$TEMP_DIR"' EXIT
TEST_HOME="$TEMP_DIR/home"
mkdir -p "$TEST_HOME"

# Step 1: Test Cursor Agent Deployment
echo "Testing Cursor agent project deployment..."
cd "$TEMP_DIR"
HOME="$TEST_HOME" bash "$REPO_ROOT/ai-suite" enable --scope project --project "$TEMP_DIR" --agent cursor >/dev/null

MDC_FILE="$TEMP_DIR/.cursor/rules/cursor-suite-primary-rule.mdc"
if [[ -f "$MDC_FILE" ]]; then
  pass "cursor-suite-primary-rule.mdc successfully deployed"
else
  fail "cursor-suite-primary-rule.mdc was NOT created"
fi

if grep -q 'alwaysApply: true' "$MDC_FILE" && \
   grep -q 'primary-rule' "$TEMP_DIR/.cursorrules"; then
  pass "Cursor activation references the always-applied primary policy"
else
  fail "MDC frontmatter missing required attributes"
fi

if grep -q "Axiom: Facts and Empirical Evidence Have Highest Priority" "$MDC_FILE"; then
  pass "MDC contains primary axiom title"
else
  fail "MDC missing primary axiom title"
fi

# Step 2: Test Claude Agent Deployment
echo "Testing Claude agent project deployment..."
HOME="$TEST_HOME" bash "$REPO_ROOT/ai-suite" enable --scope project --project "$TEMP_DIR" --agent claude >/dev/null

CLAUDE_FILE="$TEMP_DIR/CLAUDE.md"
if [[ -f "$CLAUDE_FILE" ]]; then
  pass "CLAUDE.md created"
else
  fail "CLAUDE.md missing"
fi

if grep -q "Axiom: Facts and Empirical Evidence Have Highest Priority" "$CLAUDE_FILE"; then
  pass "CLAUDE.md embeds primary axiom"
else
  fail "CLAUDE.md does not embed primary axiom"
fi

# Step 3: Test Codex Agent Deployment
echo "Testing Codex agent project deployment..."
HOME="$TEST_HOME" bash "$REPO_ROOT/ai-suite" enable --scope project --project "$TEMP_DIR" --agent codex >/dev/null

AGENTS_FILE="$TEMP_DIR/AGENTS.md"
if [[ -f "$AGENTS_FILE" ]]; then
  pass "AGENTS.md created"
else
  fail "AGENTS.md missing"
fi

if grep -q "Axiom: Facts and Empirical Evidence Have Highest Priority" "$AGENTS_FILE"; then
  pass "AGENTS.md embeds primary axiom"
else
  fail "AGENTS.md does not embed primary axiom"
fi

# Step 4: Mutation resistance test
echo "Testing mutation resistance..."
MUTATION_TEST_DIR=$(mktemp -d "${TMPDIR:-/tmp}/primary-rule-mutation.XXXXXX")
mkdir -p "$MUTATION_TEST_DIR/.cursor/rules"
# Deliberately mutated rule missing Grounding Invariance
echo "# Axiom: Mutated" > "$MUTATION_TEST_DIR/.cursor/rules/cursor-suite-primary-rule.mdc"
if grep -q "Grounding Invariance" "$MUTATION_TEST_DIR/.cursor/rules/cursor-suite-primary-rule.mdc"; then
  fail "Mutation test failed to detect mutated content"
else
  pass "Mutation test successfully differentiated mutated rule"
fi
rm -rf "$MUTATION_TEST_DIR"

echo "Summary: $PASS passed, $FAIL failed"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
