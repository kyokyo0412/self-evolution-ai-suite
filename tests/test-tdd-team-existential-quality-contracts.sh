#!/usr/bin/env bash
# Compatibility name: evidence-based quality replaces threat rhetoric.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/guidance_contracts.py" "$@"
