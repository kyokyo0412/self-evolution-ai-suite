#!/usr/bin/env bash
set -euo pipefail

# test-multi-agent-code-quality-harmony.sh
# Validate essential inline policies and resolvable scoped-policy references.

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUITE_DIR="$PROJECT_ROOT/.ai-suite"
CORE_LIB="$SUITE_DIR/layer2-cognitive/memory/core.sh"

# shellcheck source=/dev/null
source "$CORE_LIB"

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

echo "=== [SDET Contract Gate] Validating Multi-Agent Code Quality Directive Harmony ==="

AGENTS=("claude" "codex" "opencode" "continue" "roo-code")

for agent in "${AGENTS[@]}"; do
  TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/test-harmony-${agent}.XXXXXX")
  trap 'rm -rf "$TMP_DIR"' EXIT

  mkdir -p "$TMP_DIR/meta" "$TMP_DIR/skills"
  _mirror_meta "$SUITE_DIR" "$TMP_DIR/meta"

  OUTPUT=$(generate_markdown_block "$SUITE_DIR" "$TMP_DIR" "$agent" "<!-- start -->" "<!-- end -->")

  for directive in "$SUITE_DIR/layer3-registry/directives/"*.md; do
    CONTENT=$(cat "$directive")
    name=$(basename "$directive")
    case "$name" in
      agent-directives.md|primary-rule.md)
        if [[ -n "$CONTENT" && "$OUTPUT" == *"$CONTENT"* ]]; then
          pass "Agent $agent: essential $name preserved"
        else
          fail "Agent $agent: essential $name missing or changed"
        fi ;;
      *)
        reference="$TMP_DIR/meta/layer3-registry/directives/$name"
        if [[ "$OUTPUT" == *"$reference"* && "$OUTPUT" != *"$CONTENT"* ]] && cmp -s "$directive" "$reference"; then
          pass "Agent $agent: scoped $name reference resolves to canonical content"
        else
          fail "Agent $agent: scoped $name reference missing, eager, or unresolved"
        fi ;;
    esac
  done

  rm -rf "$TMP_DIR"
done

echo "Summary: $PASS passed, $FAIL failed"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
