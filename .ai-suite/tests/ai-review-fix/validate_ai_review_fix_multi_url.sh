#!/usr/bin/env bash
# Check semantic obligations and prove missing obligations fail validation.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../../.." && pwd)"
exec python3 "$ROOT_DIR/tests/skill_semantic_contracts.py" ai-review-fix --self-test
