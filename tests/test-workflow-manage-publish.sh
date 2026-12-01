#!/usr/bin/env bash
# Compatibility gate: isolated fixture transports replace committing test repositories.
set -euo pipefail
SUITE_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_workflow_runtime.py"
