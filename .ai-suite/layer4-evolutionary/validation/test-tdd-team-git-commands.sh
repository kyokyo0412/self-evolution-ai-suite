#!/usr/bin/env bash
set -euo pipefail

echo "Running TDD Team git commands test..."

TDD_SKILL=".ai-suite/layer3-registry/core/tdd-team.md"

if [[ ! -f "$TDD_SKILL" ]]; then
  echo "FAIL: $TDD_SKILL not found"
  exit 1
fi

if ! grep -iq 'a focused diff, and Git status' "$TDD_SKILL"; then
  echo "FAIL: $TDD_SKILL does not require a reviewable status and diff"
  exit 1
fi

if ! grep -iq 'create and verify a local backup branch' "$TDD_SKILL"; then
  echo "FAIL: $TDD_SKILL must require a verified backup branch"
  exit 1
fi

source .ai-suite/layer1-abstraction/runtime/mirroring.sh
source .ai-suite/layer1-abstraction/runtime/rendering.sh

get_all_skill_files() {
  printf '%s\n' "$TDD_SKILL"
}

rendered=$(generate_markdown_block .ai-suite /codex codex '<!-- start -->' '<!-- end -->')
required_rendered_text=(
  '### Required final response for uncommitted changes'
  'ALWAYS include a suggested Git commit message as the final item of the final response'
  'This applies even when work is incomplete'
  'Use a copyable code block with a clear headline, a blank line, and a detailed body.'
  'Omit the message only when no task-owned changes remain uncommitted.'
  'Mandatory uncommitted handoff:'
)
for text in "${required_rendered_text[@]}"; do
  if [[ "$rendered" != *"$text"* ]]; then
    echo "FAIL: generated Codex instructions omit mandatory uncommitted handoff text: $text"
    exit 1
  fi
done

if ! grep -Fq 'ALWAYS provide a suggested Git commit message as the final item of the final response' "$TDD_SKILL"; then
  echo "FAIL: TDD Team Phase 5 must preserve the mandatory uncommitted handoff"
  exit 1
fi

echo "PASS: TDD Team skill and generated Codex instructions require copyable messages for uncommitted changes"
exit 0
