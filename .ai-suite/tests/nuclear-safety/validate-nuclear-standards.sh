#!/usr/bin/env bash
# Specialist profile checks: scoped evidence, not unsupported certification.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
python3 "$ROOT_DIR/tests/test_agent_guidance.py" AgentGuidanceTests.test_visibility_and_specialist_scope_are_honest
