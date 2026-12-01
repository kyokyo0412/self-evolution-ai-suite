#!/usr/bin/env bash
# test-global-cursorrules-contracts.sh -- Phase 2 RED contract tests
# Verifies cursor/adapter.sh satisfies the global-cursorrules contracts.
# shellcheck disable=SC2030,SC2031 # HOME overrides intentionally stay in fixture subshells.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
ADAPTER="$PROJECT_ROOT/.ai-suite/layer1-abstraction/agents/cursor/adapter.sh"
SUITE_DIR="$PROJECT_ROOT/.ai-suite"

PASS=0; FAIL=0

pass() { printf '  \033[32mPASS\033[0m  %s\n' "$1"; PASS=$((PASS+1)); }
fail() { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAIL=$((FAIL+1)); }

# -- C1: Compatibility exports and global layout ------------------------------
echo ""
echo "=== C1: Compatibility exports and global layout ==="
# shellcheck source=/dev/null
source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
# shellcheck source=/dev/null
source "$ADAPTER"
for function in agent_install_global agent_uninstall_global agent_install_project \
  agent_uninstall_project _append_cursorrules_global_block _remove_cursorrules_block; do
  if declare -F "$function" >/dev/null; then
    pass "C1: compatibility facade exports $function"
  else
    fail "C1: compatibility facade lacks $function"
  fi
done
_suite_agent_layout cursor global
if [[ "$SUITE_INSTRUCTION" == .cursorrules && "$SUITE_AGENT_DIR" == .cursor ]]; then
  pass "C1: global layout separates activation from agent resources"
else
  fail "C1: incorrect global Cursor layout"
fi

# -- C2: Functional sandbox tests ---------------------------------------------
echo ""
echo "=== C2: Functional sandbox tests ==="

SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/global-cr-contracts.XXXXXX")
SANDBOX3=''
trap 'rm -rf "$SANDBOX"; [[ -z "$SANDBOX3" ]] || rm -rf "$SANDBOX3"' EXIT

(
  export HOME="$SANDBOX"
  # shellcheck source=/dev/null
  source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
  # shellcheck source=/dev/null
  source "$ADAPTER"
  agent_install_global "$SUITE_DIR"
)

CR="$SANDBOX/.cursorrules"

if [[ -f "$CR" ]]; then
  pass "C2a ~/.cursorrules created by agent_install_global"
else
  fail "C2a ~/.cursorrules created by agent_install_global"
fi

if grep -q '>>>>> cursor-ai-suite >>>>>' "$CR" 2>/dev/null; then
  pass "C2b AI Suite block start marker present in ~/.cursorrules"
else
  fail "C2b AI Suite block start marker present in ~/.cursorrules"
fi

if grep -q 'reflection-protocol.md' "$CR" 2>/dev/null; then
  pass "C2c reflection-protocol.md path referenced in ~/.cursorrules"
else
  fail "C2c reflection-protocol.md path referenced in ~/.cursorrules"
fi

if grep -q '\.cursor/skills\|cursor/skills' "$CR" 2>/dev/null; then
  pass "C2d skills location referenced in ~/.cursorrules"
else
  fail "C2d skills location referenced in ~/.cursorrules"
fi

# C2e: idempotency -- run again, count block starts
(
  export HOME="$SANDBOX"
  # shellcheck source=/dev/null
  source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
  # shellcheck source=/dev/null
  source "$ADAPTER"
  agent_install_global "$SUITE_DIR"
)
block_count=$(grep -c '>>>>> cursor-ai-suite >>>>>' "$CR" || true)
if [[ "$block_count" -eq 1 ]]; then
  pass "C2e idempotent: exactly 1 block after 2 installs"
else
  fail "C2e idempotent: expected 1, got $block_count block start(s)"
fi

# C2f: uninstall removes block
(
  export HOME="$SANDBOX"
  # shellcheck source=/dev/null
  source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
  # shellcheck source=/dev/null
  source "$ADAPTER"
  agent_uninstall_global "$SUITE_DIR"
)
if ! grep -q '>>>>> cursor-ai-suite >>>>>' "$CR" 2>/dev/null; then
  pass "C2f uninstall removes AI Suite block from ~/.cursorrules"
else
  fail "C2f uninstall removes AI Suite block from ~/.cursorrules"
fi

# C2g: non-suite content preserved after uninstall
(
  export HOME="$SANDBOX"
  printf '\n# my custom rule\nalias ll=ls\n' >> "$CR"
  cp "$CR" "$SANDBOX/user-original"
  # shellcheck source=/dev/null
  source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
  # shellcheck source=/dev/null
  source "$ADAPTER"
  agent_install_global "$SUITE_DIR"
  agent_uninstall_global "$SUITE_DIR"
)
if cmp -s "$CR" "$SANDBOX/user-original"; then
  pass "C2g non-suite content preserved after install+uninstall"
else
  fail "C2g non-suite content preserved after install+uninstall"
fi

# C2h: project install does NOT touch ~/.cursorrules
PROJ="$SANDBOX/myproject"
mkdir -p "$PROJ"
cp "$CR" "$SANDBOX/global-before-project"
(
  export HOME="$SANDBOX"
  # shellcheck source=/dev/null
  source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
  # shellcheck source=/dev/null
  source "$ADAPTER"
  agent_install_project "$SUITE_DIR" "$PROJ"
)
if cmp -s "$CR" "$SANDBOX/global-before-project"; then
  pass "C2h agent_install_project does NOT modify ~/.cursorrules"
else
  fail "C2h agent_install_project does NOT modify ~/.cursorrules"
fi


# C2j: no domain filter preserves the canonical default domain inclusion.
SANDBOX3=$(mktemp -d "${TMPDIR:-/tmp}/global-cr-contracts3.XXXXXX")
(
  export HOME="$SANDBOX3"
  unset AI_SUITE_DOMAIN 2>/dev/null || true
  # shellcheck source=/dev/null
  source "$SUITE_DIR/layer2-cognitive/memory/core.sh"
  # shellcheck source=/dev/null
  source "$ADAPTER"
  agent_install_global "$SUITE_DIR"
)
skill_count_no_domain=$(find "$SANDBOX3/.cursor/skills" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l | tr -d ' ')
expected_no_domain=$(AI_SUITE_DOMAIN='' python3 -B "$SUITE_DIR/layer1-abstraction/runtime/registry.py" \
  list "$SUITE_DIR" --agent cursor | wc -l | tr -d ' ')
if [[ "$skill_count_no_domain" -eq "$expected_no_domain" ]]; then
  pass "C2j without domain filter: $skill_count_no_domain/$expected_no_domain default skills"
else
  fail "C2j without domain: expected $expected_no_domain, got $skill_count_no_domain"
fi

echo ""
TOTAL=$((PASS+FAIL))
printf '=== %d passed, %d FAILED out of %d ===\n' "$PASS" "$FAIL" "$TOTAL"
echo ""
[[ $FAIL -eq 0 ]]
