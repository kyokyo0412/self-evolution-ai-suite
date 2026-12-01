#!/usr/bin/env bash
set -euo pipefail

echo "Running End-to-End System QA Gate for cleanup-redundant-agents..."

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FIXTURE=$(mktemp -d)
trap 'rm -rf "$FIXTURE"' EXIT
mkdir -p "$FIXTURE/project/.cursor" "$FIXTURE/home"
printf 'developer rule\n' > "$FIXTURE/project/.cursor/developer-rule"
printf 'developer instructions\n' > "$FIXTURE/project/.cursorrules"
HOME="$FIXTURE/home" bash "$ROOT_DIR/ai-suite" enable --scope project --project "$FIXTURE/project" --agent all >/dev/null
HOME="$FIXTURE/home" bash "$ROOT_DIR/ai-suite" disable --scope project --project "$FIXTURE/project" --agent all >/dev/null
cd "$FIXTURE/project"

FAIL=0

# Check if redundant directories exist
for dir in .roo .continue .opencode .claude; do
  if [[ -d "$dir" ]]; then
    echo "FAIL: Redundant directory $dir exists."
    FAIL=1
  fi
done

for file in CLAUDE.md .roorules; do
  if [[ -f "$file" ]]; then
    echo "FAIL: Redundant file $file exists."
    FAIL=1
  fi
done

if [[ ! -d ".cursor" ]]; then
  echo "FAIL: .cursor directory is missing."
  FAIL=1
fi

if [[ ! -f ".cursorrules" ]]; then
  echo "FAIL: .cursorrules file is missing."
  FAIL=1
fi

if [[ "$(cat .cursor/developer-rule)" != "developer rule" ]] ||
   [[ "$(cat .cursorrules)" != "developer instructions" ]]; then
  echo "FAIL: Cleanup modified developer-owned configuration."
  FAIL=1
fi

if [[ $FAIL -eq 1 ]]; then
  echo "FAIL: Redundant agents cleanup failed."
  exit 1
fi

echo "PASS: All cleanup tests passed."
exit 0
