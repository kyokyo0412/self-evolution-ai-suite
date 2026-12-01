#!/usr/bin/env bash
# test-codex-full-install-contracts.sh - Phase 2 contract tests for Codex full installation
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

echo "=== Phase 2: Testing Codex Full Installation Contracts ==="

SUITE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLI="$SUITE_ROOT/ai-suite"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
export HOME="$TMP_DIR/home"
mkdir -p "$HOME"

assert_install() {
  local root="$1" instruction="$2" label="$3" directory
  if [[ -f "$instruction" ]] && grep -q "<!-- ai-suite:start -->" "$instruction"; then
    pass "$label instruction file contains the ai-suite block"
  else
    fail "$label instruction file missing or lacks the ai-suite block: $instruction"
  fi

  for directory in skills meta templates scripts directives; do
    if [[ -d "$root/.codex/$directory" ]] && [[ -n "$(find "$root/.codex/$directory" -type f -print -quit)" ]]; then
      pass "$label .codex/$directory contains installed files"
    else
      fail "$label .codex/$directory missing or empty"
    fi
  done

  for directory in core directives; do
    if [[ -d "$root/.codex/meta/layer3-registry/$directory" ]] && \
      [[ -n "$(find "$root/.codex/meta/layer3-registry/$directory" -type f -print -quit)" ]]; then
      pass "$label meta retains layer3-registry/$directory source files"
    else
      fail "$label meta is missing layer3-registry/$directory source files"
    fi
  done
  if [[ -s "$root/.codex/meta/layer3-registry/directives/primary-rule.md" ]]; then
    pass "$label meta retains the primary-rule source file"
  else
    fail "$label meta is missing the primary-rule source file"
  fi

  for file in "$root"/.codex/directives/*; do
    [[ -f "$file" ]] || continue
    if grep -Fq "/directives/$(basename "$file")" "$instruction"; then
      pass "$label instruction references $(basename "$file")"
    else
      fail "$label instruction does not reference installed directive $(basename "$file")"
    fi
  done
}

assert_uninstalled() {
  local root="$1" instruction="$2" label="$3" directory
  for directory in skills meta templates scripts directives; do
    if [[ -e "$root/.codex/$directory" ]]; then
      fail "$label .codex/$directory remains after uninstall"
    else
      pass "$label .codex/$directory removed after uninstall"
    fi
  done
  if grep -q "<!-- ai-suite:start -->" "$instruction" 2>/dev/null; then
    fail "$label instruction block remains after uninstall"
  else
    pass "$label instruction block removed after uninstall"
  fi
}

echo "Installing Codex in project scope..."
TEST_PROJ="$TMP_DIR/proj_test"
mkdir -p "$TEST_PROJ"
bash "$CLI" enable --agent codex --scope project --project "$TEST_PROJ" >/dev/null
assert_install "$TEST_PROJ" "$TEST_PROJ/AGENTS.md" project

# Rules directory remains reserved for native Codex execution rules.
MD_IN_RULES=0
if [[ -d "$TEST_PROJ/.codex/rules" ]]; then
  MD_IN_RULES=$(find "$TEST_PROJ/.codex/rules" -type f \( -name "*.md" -o -name "*.mdc" \) 2>/dev/null | wc -l | tr -d ' ')
fi
if [[ "$MD_IN_RULES" -eq 0 ]]; then
  pass ".codex/rules contains zero markdown files (reserved for Starlark execution rules)"
else
  fail ".codex/rules contains $MD_IN_RULES markdown files"
fi

# Essential boundaries stay inline; installed specialist policies resolve.
# shellcheck disable=SC1091
source "$SUITE_ROOT/tests/lib/policy-contracts.sh"
assert_scoped_codex_policies "$TEST_PROJ"

echo "Uninstalling Codex from project scope..."
bash "$CLI" disable --agent codex --scope project --project "$TEST_PROJ" >/dev/null
assert_uninstalled "$TEST_PROJ" "$TEST_PROJ/AGENTS.md" project

echo "Installing Codex in global scope..."
bash "$CLI" enable --agent codex --scope global >/dev/null
assert_install "$HOME" "$HOME/.codex/AGENTS.md" global

echo "Uninstalling Codex from global scope..."
bash "$CLI" disable --agent codex --scope global >/dev/null
assert_uninstalled "$HOME" "$HOME/.codex/AGENTS.md" global

printf '\nContract Tests Result: %d passed, %d failed\n' "$PASS" "$FAIL"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
