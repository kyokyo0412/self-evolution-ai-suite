#!/usr/bin/env bash
# Exercise isolated multi-review patch fixes while leaving commits to the user.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../../.." && pwd)"
exec python3 "$ROOT_DIR/tests/test_review_fix_workspace.py"
