#!/usr/bin/env bash
# Shared behavioral assertion for essential inline and specialist scoped policies.
assert_scoped_codex_policies() {
  local project="$1" topic policy
  for topic in 'Agent General Directives' 'Production Safety Guardrails'; do
    if grep -Fq "$topic" "$project/AGENTS.md"; then
      pass "essential policy is inline: $topic"
    else
      fail "essential policy missing: $topic"
    fi
  done
  for policy in code-quality nuclear-safety step-action-visibility; do
    if [[ -s "$project/.codex/meta/layer3-registry/directives/$policy.md" ]] && \
      grep -Fq "/meta/layer3-registry/directives/$policy.md" "$project/AGENTS.md"; then
      pass "specialist policy is installed and referenced: $policy"
    else
      fail "specialist policy is unavailable: $policy"
    fi
  done
  if ! grep -Eq '^# (Master Code Quality|1E-Class Security Standards)' "$project/AGENTS.md"; then
    pass 'specialist policy bodies are loaded on demand'
  else
    fail 'specialist policy body was duplicated in the activation block'
  fi
}

assert_automatic_reflection() {
  local file="$1" expected
  for expected in '/meta/reflection-protocol.md' 'complex implementation' \
    'repeated failed attempts' 'apply that protocol once' 'authorized task scope'; do
    if ! grep -Fq "$expected" "$file"; then
      printf 'FAIL: %s lacks reflection contract: %s\n' "$file" "$expected" >&2
      return 1
    fi
  done
}
