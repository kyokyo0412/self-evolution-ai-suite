#!/usr/bin/env bash
set -euo pipefail

# test-publish-lifecycle-contracts.sh
# End-to-end contract validation for ai-suite publish, enable, and disable.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CLI="$ROOT_DIR/ai-suite"

PASS=0; FAIL=0
pass() { PASS=$((PASS+1)); echo "  [PASS] $*"; }
fail() { FAIL=$((FAIL+1)); echo "  [FAIL] $*" >&2; }

echo "=== [SDET Contract Gate] Publish & Lifecycle Contract Suite ==="

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT
export HOME="$TMP_DIR/home"
mkdir -p "$HOME"

# --- 1. Publish Packaging Contract ---
echo "1. Testing Publish Packaging Contract..."
bash "$CLI" publish >/dev/null

if [[ -f "$ROOT_DIR/ai-suite-package.tar.gz" ]]; then
  pass "Publish: generated ai-suite-package.tar.gz"
  mv "$ROOT_DIR/ai-suite-package.tar.gz" "$TMP_DIR/ai-suite-package.tar.gz"
else
  fail "Publish: failed to generate package tarball"
fi

mkdir -p "$TMP_DIR/extracted"
tar -xzf "$TMP_DIR/ai-suite-package.tar.gz" -C "$TMP_DIR/extracted"
PKG="$TMP_DIR/extracted/ai-suite-package"

if [[ -d "$PKG/.ai-suite/layer1-abstraction" && \
      -d "$PKG/.ai-suite/layer2-cognitive" && \
      -d "$PKG/.ai-suite/layer3-registry" && \
      -d "$PKG/.ai-suite/layer4-evolutionary" ]]; then
  pass "Publish: all 4 architectural layers preserved in package"
else
  fail "Publish: missing architectural layers"
fi

if [[ -d "$PKG/.ai-suite/layer3-registry/domains" ]]; then
  fail "Publish: layer3-registry/domains found in package"
else
  pass "Publish: layer3-registry/domains excluded"
fi

LEAKS=$(grep -riE "vm[w]are|broad[c]om" "$PKG" 2>/dev/null || true)
if [[ -n "$LEAKS" ]]; then
  fail "Publish: domain leakage detected: $LEAKS"
else
  pass "Publish: zero domain leakage detected"
fi

# --- 2. Enable Lifecycle Contract ---
echo "2. Testing Enable Lifecycle Contract..."
SANDBOX="$TMP_DIR/sandbox_proj"
mkdir -p "$SANDBOX"

# Test isolation
if bash "$CLI" enable --agent cursor --scope project --project "$ROOT_DIR" >/dev/null 2>&1; then
  fail "Enable: failed to block project install into AI suite source repo"
else
  pass "Enable: successfully prevented project install into AI suite source repo"
fi

# Test all agents install
bash "$CLI" enable --agent all --scope project --project "$SANDBOX" >/dev/null

for agent_target in \
  "$SANDBOX/.cursorrules" \
  "$SANDBOX/CLAUDE.md" \
  "$SANDBOX/.opencode/instructions.md" \
  "$SANDBOX/.continue/prompts/ai-suite.prompt" \
  "$SANDBOX/.roorules" \
  "$SANDBOX/AGENTS.md"; do
  if [[ -f "$agent_target" ]]; then
    pass "Enable: generated $(basename "$agent_target")"
  else
    fail "Enable: missing $agent_target"
  fi
done

# Check Cursor rule format (.mdc only, no raw .md)
RAW_MD=$(find "$SANDBOX/.cursor/rules" -maxdepth 1 -name "*.md" 2>/dev/null || true)
if [[ -n "$RAW_MD" ]]; then
  fail "Enable: found raw .md in .cursor/rules: $RAW_MD"
else
  pass "Enable: .cursor/rules only contains .mdc rules"
fi

# --- 3. Disable Lifecycle Contract ---
echo "3. Testing Disable Lifecycle Contract..."
bash "$CLI" disable --agent all --scope project --project "$SANDBOX" >/dev/null

for agent_entry in \
  "$SANDBOX/.cursorrules" \
  "$SANDBOX/CLAUDE.md" \
  "$SANDBOX/.opencode/instructions.md" \
  "$SANDBOX/.continue/prompts/ai-suite.prompt" \
  "$SANDBOX/.roorules" \
  "$SANDBOX/AGENTS.md"; do
  if [[ -f "$agent_entry" ]]; then
    # Check if sentinel block was stripped
    if grep -qi "ai-suite" "$agent_entry" 2>/dev/null; then
      fail "Disable: leftover ai-suite content in $agent_entry"
    else
      pass "Disable: sentinel stripped from $agent_entry"
    fi
  else
    pass "Disable: cleaned up $agent_entry"
  fi
done

# Check directory cleanup
if [[ -d "$SANDBOX/.cursor/skills" || -d "$SANDBOX/.claude/skills" || -d "$SANDBOX/.opencode/skills" || -d "$SANDBOX/.continue/skills" || -d "$SANDBOX/.roo/skills" || -d "$SANDBOX/.codex/skills" ]]; then
  fail "Disable: mirrored skill directories still exist"
else
  pass "Disable: all mirrored directories cleaned up"
fi

# --- 4. Package Standalone Enable/Disable Test ---
echo "4. Testing Standalone Installation from Published Package..."
PKG_SANDBOX="$TMP_DIR/pkg_sandbox"
mkdir -p "$PKG_SANDBOX"

bash "$PKG/ai-suite" enable --agent cursor --scope project --project "$PKG_SANDBOX" >/dev/null
if [[ -f "$PKG_SANDBOX/.cursorrules" && -d "$PKG_SANDBOX/.cursor/skills" ]]; then
  pass "Standalone: installed cursor from published package"
else
  fail "Standalone: failed cursor install from package"
fi

bash "$PKG/ai-suite" disable --agent cursor --scope project --project "$PKG_SANDBOX" >/dev/null
if [[ -d "$PKG_SANDBOX/.cursor/skills" ]]; then
  fail "Standalone: failed cursor cleanup from package"
else
  pass "Standalone: cleaned cursor install from package"
fi

PKG_CODEX_SANDBOX="$TMP_DIR/pkg_codex_sandbox"
mkdir -p "$PKG_CODEX_SANDBOX"
bash "$PKG/ai-suite" enable --agent codex --scope project --project "$PKG_CODEX_SANDBOX" >/dev/null
if [[ -f "$PKG_CODEX_SANDBOX/AGENTS.md" ]] && \
    grep -q "<!-- ai-suite:start -->" "$PKG_CODEX_SANDBOX/AGENTS.md" && \
    [[ -d "$PKG_CODEX_SANDBOX/.codex/skills" && \
      -d "$PKG_CODEX_SANDBOX/.codex/meta" && \
      -d "$PKG_CODEX_SANDBOX/.codex/templates" && \
      -d "$PKG_CODEX_SANDBOX/.codex/scripts" && \
      -d "$PKG_CODEX_SANDBOX/.codex/directives" ]]; then
  pass "Standalone: installed all Codex components from the published package"
else
  fail "Standalone: Codex package installation omitted required components"
fi

LEAKS=$(grep -riE "vm[w]are|broad[c]om" "$PKG_CODEX_SANDBOX/AGENTS.md" \
  "$PKG_CODEX_SANDBOX/.codex" 2>/dev/null || true)
if [[ -n "$LEAKS" ]]; then
  fail "Standalone: Codex package installation contains domain leakage"
else
  pass "Standalone: Codex package installation contains no domain leakage"
fi

bash "$PKG/ai-suite" disable --agent codex --scope project --project "$PKG_CODEX_SANDBOX" >/dev/null
if [[ -d "$PKG_CODEX_SANDBOX/.codex/skills" ]]; then
  fail "Standalone: failed Codex cleanup from package"
else
  pass "Standalone: cleaned Codex install from package"
fi

echo "=== Summary ==="
if [[ "$FAIL" -gt 0 ]]; then
  echo "FAIL: $FAIL failure(s) in contract tests."
  exit 1
fi

echo "PASS: All $PASS contract checks passed successfully."
exit 0
