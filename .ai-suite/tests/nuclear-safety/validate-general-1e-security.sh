#!/usr/bin/env bash
# Specialist profile checks: scoped evidence, not unsupported certification.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
python3 "$ROOT_DIR/tests/test_agent_guidance.py" AgentGuidanceTests.test_visibility_and_specialist_scope_are_honest
while IFS= read -r -d '' script; do
  bash -n "$script"
done < <(find "$ROOT_DIR/.ai-suite/cli" -type f -name '*.sh' -print0)
printf 'PASS: CLI syntax and scoped specialist policy\n'
