#!/usr/bin/env bash
# Compatibility gate: isolated fixture transports replace committing test repositories.
set -euo pipefail
SUITE_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_refactor_runtime.py" RuntimeTests.test_domain_name_is_validated_before_git_runs RuntimeTests.test_invalid_new_domain_is_not_promoted_and_existing_domain_survives
