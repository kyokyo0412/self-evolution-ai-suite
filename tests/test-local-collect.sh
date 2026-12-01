#!/usr/bin/env bash
# Existing entry point now checks durable local sources and no implicit global activation.
set -euo pipefail
SUITE_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_refactor_runtime.py" RuntimeTests.test_local_divergence_retains_each_agent_origin RuntimeTests.test_dry_run_collection_does_not_create_state
