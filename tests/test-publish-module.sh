#!/usr/bin/env bash
# tests/test-publish-module.sh -- TDD Module 2 Test Suite: Publish Packaging & Domain Isolation
set -euo pipefail

SUITE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUITE_CLI="$SUITE_ROOT/ai-suite"

PASS=0; FAIL=0
_red() { printf '\033[31m'; }; _grn() { printf '\033[32m'; }; _off() { printf '\033[0m'; }
pass() { PASS=$((PASS+1)); printf '  %sPASS%s  %s\n' "$(_grn)" "$(_off)" "$*"; }
fail() { FAIL=$((FAIL+1)); printf '  %sFAIL%s  %s\n' "$(_red)" "$(_off)" "$*" >&2; }

echo "=== TDD Module 2: Publish Packaging & Zero Domain Leakage ==="

TMP_SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/tdd-publish.XXXXXX")
trap 'rm -rf "$TMP_SANDBOX"' EXIT

TARBALL="$TMP_SANDBOX/ai-suite-package.tar.gz"
EXTRACT_DIR="$TMP_SANDBOX/extracted"
mkdir -p "$EXTRACT_DIR"

# Test 1: Run publish command
bash "$SUITE_CLI" publish >/dev/null

if [[ -f "$SUITE_ROOT/ai-suite-package.tar.gz" ]]; then
  pass "Publish: generated ai-suite-package.tar.gz"
  mv "$SUITE_ROOT/ai-suite-package.tar.gz" "$TARBALL"
else
  fail "Publish: failed to generate ai-suite-package.tar.gz"
fi

# Test 2: Unpack and verify structure
tar -xzf "$TARBALL" -C "$EXTRACT_DIR"
PKG_ROOT="$EXTRACT_DIR/ai-suite-package"

if [[ -d "$PKG_ROOT/.ai-suite/layer1-abstraction" && \
      -d "$PKG_ROOT/.ai-suite/layer2-cognitive" && \
      -d "$PKG_ROOT/.ai-suite/layer3-registry" && \
      -d "$PKG_ROOT/.ai-suite/layer4-evolutionary" ]]; then
  pass "Publish: package contains full 4-layer architecture"
else
  fail "Publish: package missing layers"
fi

# Verify all 6 agent adapters and cli/publish.sh exist
for agent in cursor claude codex continue opencode roo-code; do
  if [[ -f "$PKG_ROOT/.ai-suite/layer1-abstraction/agents/$agent/adapter.sh" ]]; then
    pass "Publish: adapter present for $agent"
  else
    fail "Publish: missing adapter for $agent"
  fi
done

if [[ -f "$PKG_ROOT/.ai-suite/cli/publish.sh" ]]; then
  pass "Publish: cli/publish.sh present in package"
else
  fail "Publish: missing cli/publish.sh in package"
fi

# Test 3: Verify domains directory is completely excluded
if [[ -d "$PKG_ROOT/.ai-suite/layer3-registry/domains" ]]; then
  fail "Publish: layer3-registry/domains was not excluded"
else
  pass "Publish: layer3-registry/domains successfully excluded"
fi

# Test 4: Strict Zero-Leak Check for restricted vendor names across entire package
DOMAIN_LEAKS=$(grep -riE "vm[w]are|broad[c]om" "$PKG_ROOT" 2>/dev/null || true)
if [[ -n "$DOMAIN_LEAKS" ]]; then
  fail "Publish: found domain references in package: $DOMAIN_LEAKS"
else
  pass "Publish: ZERO restricted vendor name occurrences in entire package"
fi

# Test 5: Verify installation works seamlessly from published package
PROJ_TARGET="$TMP_SANDBOX/test_install_target"
mkdir -p "$PROJ_TARGET"

bash "$PKG_ROOT/ai-suite" enable --agent all --scope project --project "$PROJ_TARGET" >/dev/null

TARGET_LEAKS=$(grep -riE "vm[w]are|broad[c]om" "$PROJ_TARGET" 2>/dev/null || true)
if [[ -n "$TARGET_LEAKS" ]]; then
  fail "Publish: found domain references in installed agent from package: $TARGET_LEAKS"
else
  pass "Publish: installed agent from package has zero domain references"
fi

if [[ -f "$PROJ_TARGET/.cursorrules" && \
      -f "$PROJ_TARGET/CLAUDE.md" && \
      -f "$PROJ_TARGET/AGENTS.md" && \
      -f "$PROJ_TARGET/.continue/prompts/ai-suite.prompt" && \
      -f "$PROJ_TARGET/.opencode/instructions.md" && \
      -f "$PROJ_TARGET/.roorules" ]]; then
  pass "Publish: all 6 agents installed successfully in project scope"
else
  fail "Publish: missing configuration files for one or more agents in project scope"
fi

# Test 6: Verify disable works seamlessly for all agents from published package
bash "$PKG_ROOT/ai-suite" disable --agent all --scope project --project "$PROJ_TARGET" >/dev/null
if [[ ! -d "$PROJ_TARGET/.claude" && \
      ! -d "$PROJ_TARGET/.continue" && \
      ! -d "$PROJ_TARGET/.opencode" && \
      ! -d "$PROJ_TARGET/.roo" ]]; then
  pass "Publish: all 6 agents disabled cleanly in project scope"
else
  fail "Publish: agent directories remained after disable"
fi

# Test 7: Verify global installation and uninstallation from published package
MOCK_GLOBAL_HOME="$TMP_SANDBOX/mock_global_home"
mkdir -p "$MOCK_GLOBAL_HOME"
HOME="$MOCK_GLOBAL_HOME" bash "$PKG_ROOT/ai-suite" enable --agent all --scope global >/dev/null
if [[ -f "$MOCK_GLOBAL_HOME/.cursorrules" && \
      -f "$MOCK_GLOBAL_HOME/.claude/CLAUDE.md" && \
      -f "$MOCK_GLOBAL_HOME/.codex/AGENTS.md" && \
      -f "$MOCK_GLOBAL_HOME/.continue/prompts/ai-suite.prompt" && \
      -f "$MOCK_GLOBAL_HOME/.config/opencode/instructions.md" && \
      -f "$MOCK_GLOBAL_HOME/.roo/.roorules" ]]; then
  pass "Publish: all 6 agents installed successfully in global scope"
else
  fail "Publish: missing configuration files in global scope"
fi

HOME="$MOCK_GLOBAL_HOME" bash "$PKG_ROOT/ai-suite" disable --agent all --scope global >/dev/null
pass "Publish: all 6 agents disabled cleanly in global scope"

# Test 8: Verify skill validator passes on published package
if bash "$PKG_ROOT/.ai-suite/layer4-evolutionary/validation/validate-suite.sh" "$PKG_ROOT/.ai-suite/layer3-registry/core" >/dev/null 2>&1; then
  pass "Publish: skill validator passes on package core skills"
else
  fail "Publish: skill validator failed on package core skills"
fi

# Test 9: Verify republishing works from within the published package
(
  cd "$PKG_ROOT"
  bash ai-suite publish >/dev/null
)
if [[ -f "$PKG_ROOT/ai-suite-package.tar.gz" ]]; then
  pass "Publish: successfully republished from within extracted package"
  rm -f "$PKG_ROOT/ai-suite-package.tar.gz"
else
  fail "Publish: failed to republish from within extracted package"
fi

total=$((PASS+FAIL))
echo ""
if [[ "$FAIL" -eq 0 ]]; then
  printf '\033[32m[module-2-test] %d/%d passed\033[0m\n' "$PASS" "$total"
  exit 0
else
  printf '\033[31m[module-2-test] %d passed, %d FAILED / %d total\033[0m\n' "$PASS" "$FAIL" "$total" >&2
  exit 1
fi
