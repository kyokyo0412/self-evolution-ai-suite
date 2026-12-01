#!/usr/bin/env bash
set -euo pipefail

echo "[TEST] Running Auto-Evolution EUT..."
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$PROJECT_ROOT/tests/lib/policy-contracts.sh"

export TEST_WS=$(mktemp -d)
export APP_WS=$(mktemp -d)
trap 'rm -rf "$TEST_WS" "$APP_WS"' EXIT

cd "$TEST_WS"
cp -R "$OLDPWD/.ai-suite" ./
cp "$OLDPWD/ai-suite" ./

./ai-suite enable --agent all --scope project --project "$APP_WS"

cd "$APP_WS"
for instruction in .cursorrules CLAUDE.md .roorules AGENTS.md .opencode/instructions.md .continue/prompts/ai-suite.prompt; do
  assert_automatic_reflection "$instruction"
done

echo "PASS: EUT Auto-Evolution validated."
