#!/usr/bin/env bash
# Historical name retained; exercise contract mutants and real fixture exit codes.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/test_tdd_contracts.py"
python3 "$SCRIPT_DIR/test_tdd_capabilities.py"
