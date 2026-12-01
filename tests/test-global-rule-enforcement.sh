#!/usr/bin/env bash
# Verify generated rule applicability rather than obsolete adapter source text.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/suite-rule-contract.XXXXXX")
trap 'rm -rf "$SANDBOX"' EXIT
source "$ROOT/.ai-suite/layer2-cognitive/memory/core.sh"
_deploy_registry_rules "$SANDBOX/rules" "$ROOT/.ai-suite"
for name in agent-directives primary-rule production-safety interactive-workflow; do
  grep -Fq 'alwaysApply: true' "$SANDBOX/rules/cursor-suite-$name.mdc"
done
for name in code-quality nuclear-safety step-action-visibility; do
  grep -Fq 'alwaysApply: false' "$SANDBOX/rules/cursor-suite-$name.mdc"
done
output=$(generate_markdown_block "$ROOT/.ai-suite" /example/.cursor cursor START END)
printf '%s' "$output" | grep -Fq '/rules/cursor-suite-{agent-directives,primary-rule,production-safety}.mdc'
if printf '%s' "$output" | grep -Fq '# Production Safety Guardrails'; then
  printf 'FAIL: Cursor activation duplicated an always-applied policy body\n' >&2
  exit 1
fi
printf 'PASS: Essential rules always apply; specialist policies are scoped without duplicated bodies.\n'
