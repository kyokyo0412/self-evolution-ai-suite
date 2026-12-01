#!/usr/bin/env bash
# Semantic contracts for the canonical always-available autonomy policy.
assert_proactive_policy() {
  local policy="$1" required
  for required in 'Proactive Resolution' 'alternative approaches' 'evolution system' \
    'authorized task scope' 'Never-Give-Up' 'verified completion' 'budgets' \
    'production environment'; do
    if ! grep -Fqi "$required" "$policy"; then
      printf 'FAIL: %s lacks proactive policy requirement: %s\n' "$policy" "$required" >&2
      return 1
    fi
  done
}

assert_active_proactive_policy() {
  local agent="$1" configuration="$2" target="$3" policy="$2"
  [[ -s "$configuration" ]] || { printf 'FAIL: missing %s\n' "$configuration" >&2; return 1; }
  if [[ "$agent" == cursor ]]; then
    policy="$target/.cursor/rules/cursor-suite-agent-directives.mdc"
    grep -Fq 'alwaysApply: true' "$policy" || return
    grep -Fq 'agent-directives' "$configuration" || return
  fi
  assert_proactive_policy "$policy" || return
  grep -Fq '/meta/reflection-protocol.md' "$configuration"
}
