#!/usr/bin/env bash
# Semantic safety gate with missing-rule and contradictory-instruction mutations.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$ROOT_DIR/tests/test_agent_guidance.py" AgentGuidanceTests.test_file_creation_safety_rejects_lost_rules_and_unsafe_alternatives
