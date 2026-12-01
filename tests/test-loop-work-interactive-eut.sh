#!/usr/bin/env bash
# Mutation acceptance: every workflow invariant must fail when removed.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$ROOT_DIR/tests/test_workflow_policies.py"
