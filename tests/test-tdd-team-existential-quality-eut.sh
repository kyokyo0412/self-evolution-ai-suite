#!/usr/bin/env bash
# Preserve the acceptance gate with policy mutation and negative-path checks.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/test-tdd-team-existential-quality-contracts.sh"
python3 "$SCRIPT_DIR/test_agent_guidance.py"
bash "$SCRIPT_DIR/../.ai-suite/layer4-evolutionary/validation/lint-feature.sh" "$SCRIPT_DIR/tdd-team-existential-quality.feature"
