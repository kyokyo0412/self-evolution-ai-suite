#!/usr/bin/env bash
# Compatibility entry point: isolated tests with line-coverage diagnostics.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ "${1:-}" == "--reset" ]] && shift
if [[ "${1:-}" == "bash" || "${1:-}" == "python3" ]]; then
  shift
  [[ $# -eq 1 ]] || { printf 'Use run-tests.py selection flags for focused checks.\n' >&2; exit 2; }
  exec python3 "$SCRIPT_DIR/run-tests.py" --coverage --match "$1"
fi
exec python3 "$SCRIPT_DIR/run-tests.py" --coverage "$@"
