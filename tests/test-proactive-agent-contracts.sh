#!/usr/bin/env bash
# Verify canonical guidance through the actual renderer and active Cursor policy.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUITE="$ROOT/.ai-suite"
SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/proactive-contract.XXXXXX")
trap 'rm -rf "$SANDBOX"' EXIT
# shellcheck source=/dev/null
source "$ROOT/tests/lib/proactive-contracts.sh"
# shellcheck source=/dev/null
source "$SUITE/layer2-cognitive/memory/core.sh"
assert_proactive_policy "$SUITE/layer3-registry/directives/agent-directives.md"
for agent in cursor claude opencode continue roo-code codex; do
  configuration="$SANDBOX/$agent.md"
  generate_markdown_block "$SUITE" "$SANDBOX/.$agent" "$agent" START END > "$configuration"
  if [[ "$agent" == cursor ]]; then
    _deploy_registry_rules "$SANDBOX/.cursor/rules" "$SUITE"
  fi
  assert_active_proactive_policy "$agent" "$configuration" "$SANDBOX"
  printf 'PASS: %s renderer exposes the canonical proactive policy.\n' "$agent"
done
