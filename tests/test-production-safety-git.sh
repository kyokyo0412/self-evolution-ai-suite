#!/usr/bin/env bash
# Semantic safety gate with missing-rule and contradictory-instruction mutations.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$ROOT_DIR/tests/test_agent_guidance.py" AgentGuidanceTests.test_git_safety_requires_backup_and_rejects_contradictions
