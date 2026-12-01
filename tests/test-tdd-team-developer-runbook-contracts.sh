#!/usr/bin/env bash
# Keep detailed specialist workflows in their canonical skill, linked from concise user docs.
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 "$ROOT_DIR/tests/test_documentation_contracts.py"
