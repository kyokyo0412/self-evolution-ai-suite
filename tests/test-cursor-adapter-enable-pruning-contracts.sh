#!/usr/bin/env bash
# Prune proven owned obsolete artifacts; preserve unknown legacy and custom files.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUITE="$ROOT/.ai-suite"
SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/suite-owned-pruning.XXXXXX")
trap 'rm -rf "$SANDBOX"' EXIT
mkdir -p "$SANDBOX/home" "$SANDBOX/project"
run_cursor() {
  HOME="$SANDBOX/home" bash -c '
    source "$1/layer2-cognitive/memory/core.sh"
    source "$1/layer1-abstraction/agents/cursor/adapter.sh"
    if [[ "$2" == global ]]; then
      agent_install_global "$1"
    else
      agent_install_project "$1" "$3"
    fi
  ' suite-pruning "$SUITE" "$1" "${2:-}"
}
for scope in global project; do
  if [[ "$scope" == global ]]; then target="$SANDBOX/home"; else target="$SANDBOX/project"; fi
  custom="$target/.cursor/skills/custom-legacy/SKILL.md"
  mkdir -p "$(dirname "$custom")" "$target/.cursor/rules"
  printf 'unowned legacy skill' > "$custom"
  printf 'unowned legacy rule' > "$target/.cursor/rules/custom-rule.md"
  run_cursor "$scope" "$target"
  python3 - "$target" <<'PY'
import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1])
obsolete=root/".cursor/skills/removed-managed/SKILL.md"
obsolete.parent.mkdir(parents=True)
obsolete.write_bytes(b"previous version managed artifact")
manifest=root/".cursor/.ai-suite-manifest.json"
state=json.loads(manifest.read_text())
state["files"][str(obsolete.relative_to(root))]={"sha256":hashlib.sha256(obsolete.read_bytes()).hexdigest(),"mode":obsolete.stat().st_mode & 0o777}
manifest.write_text(json.dumps(state))
PY
  run_cursor "$scope" "$target"
  [[ ! -e "$target/.cursor/skills/removed-managed" ]]
  [[ "$(cat "$custom")" == 'unowned legacy skill' ]]
  [[ "$(cat "$target/.cursor/rules/custom-rule.md")" == 'unowned legacy rule' ]]
  expected=$(python3 -B "$SUITE/layer1-abstraction/runtime/registry.py" list "$SUITE" --agent cursor | wc -l | tr -d ' ')
  installed=$(python3 - "$target/.cursor/.ai-suite-manifest.json" <<'PY'
import json,sys
with open(sys.argv[1]) as stream:
    state=json.load(stream)
print(sum(path.startswith(".cursor/skills/") and path.endswith("/SKILL.md") for path in state["files"]))
PY
)
  [[ "$expected" -eq "$installed" ]]
  printf 'PASS: %s update prunes owned obsolete artifacts and preserves unowned files (%s discovered skills).\n' "$scope" "$expected"
done
