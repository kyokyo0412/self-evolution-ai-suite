#!/usr/bin/env bash
# Compatibility entry point: canonical semantic checks replace obsolete tool/prose assertions.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
python3 "$ROOT_DIR/tests/workflow_policies.py" cursor activation
python3 "$ROOT_DIR/tests/workflow_policies.py" cursor summary
python3 "$ROOT_DIR/tests/workflow_policies.py" cursor honesty
