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

echo "PASS: TDD Team skill requires a backup branch and reviewable status"
exit 0
