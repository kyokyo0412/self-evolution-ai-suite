#!/usr/bin/env bash
# Existing entry point now checks durable local sources and no implicit global activation.
set -euo pipefail
SUITE_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_refactor_runtime.py" RuntimeTests.test_local_divergence_retains_each_agent_origin RuntimeTests.test_dry_run_collection_does_not_create_state
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_workflow_runtime.py" WorkflowRuntimeTests.test_complete_installed_agent_context_can_republish
PYTHONDONTWRITEBYTECODE=1 python3 "$SUITE_TEST_ROOT/tests/test_evolution_guidance.py"
