#!/usr/bin/env bash
# Remove manifest-owned project installations from this suite checkout.
set -euo pipefail

case "$#:${1:-}" in
  0:|1:--dry-run) ;;
  *) printf 'Usage: %s [--dry-run]\n' "$0" >&2; exit 2 ;;
esac

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec "$root/ai-suite" disable --scope project --agent all --project "$root" "$@"
