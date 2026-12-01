#!/usr/bin/env bash
# Compatibility entry point: semantic contracts replace historical persona/title wording.
set -euo pipefail
SUITE_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_evolution_guidance.py"
