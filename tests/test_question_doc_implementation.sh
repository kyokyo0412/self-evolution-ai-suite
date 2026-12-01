#!/usr/bin/env bash
# Validate documentation behavior, source grounding, and completion boundaries.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 "$ROOT_DIR/tests/skill_semantic_contracts.py" question-doc --self-test
