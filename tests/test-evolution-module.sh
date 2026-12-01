#!/usr/bin/env bash
# Compatibility EUT: replaces obsolete flat-path/overwrite/ignored-failure expectations.
# Canonical runtime regressions cover dry-run, local/remote origins, valid promotion,
# invalid input quarantine, quoting, host failures, memory exclusion and recovery input.
set -euo pipefail
SUITE_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_refactor_runtime.py"
