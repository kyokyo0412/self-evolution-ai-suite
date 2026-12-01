#!/usr/bin/env bash
set -euo pipefail

# test-tdd-team-convergence.sh
# Integration of the TDD workflow's applicable regression gates.

echo "=================================================================="
echo " Starting TDD Workflow Regression Gates                         "
echo "=================================================================="

SUITE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SUITE_ROOT"

PASS_COUNT=0
FAIL_COUNT=0

check_step() {
  local desc="$1"
  shift
  echo -n "  [Order-N] $desc ... "
  if "$@" >/dev/null 2>&1; then
    echo "PASS"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "FAIL"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

# 1. Order-1 Primary Baseline
check_step "Order-1 Domain SME Contracts" bash tests/test-tdd-team-domain-sme-contracts.sh
check_step "Order-1 Domain SME EUT" bash tests/test-tdd-team-domain-sme-eut.sh

# 2. Order-2 Synergy & Multi-Domain Exemplar
check_step "Order-2 Top-Tier Roster Contracts" bash tests/test-tdd-team-top-tier-roles-contracts.sh
check_step "Order-2 Deep Review Contracts" bash tests/test-tdd-team-deep-review-contracts.sh

# 3. Order-3 Concurrency & Adversarial Chaos
check_step "Order-3 Concurrency & Race Safety" bash tests/test-tdd-team-concurrency-race-contracts.sh
check_step "Order-3 Adversarial Chaos & Fault Injection" bash tests/test-tdd-team-adverse-chaos-contracts.sh

# 4. Order-4 1E-Class Nuclear Safety & Domain Ergonomics
check_step "Order-4 1E-Class Safety & Deterministic Bounds" bash tests/test-tdd-team-resource-safety-contracts.sh
check_step "Order-4 Web/Mobile & Domain Ergonomics Contracts" bash tests/test-tdd-team-web-mobile-ai-contracts.sh
check_step "Order-4 Web/Mobile & Domain Ergonomics EUT" bash tests/test-tdd-team-web-mobile-ai-eut.sh

# 5. Order-5 Mutation Analysis & Developer Runbook
check_step "Targeted mutation contract checks" bash tests/test-tdd-team-mutation.sh
check_step "Order-5 Developer Runbook Contracts" bash tests/test-tdd-team-developer-runbook-contracts.sh
check_step "Order-5 Project Documentation Update Rule" bash tests/test-tdd-team-readme.sh

# 6. Triple-Copy Skill Synchronization Invariance
check_skill_sync() (
  local fixture
  fixture=$(mktemp -d)
  trap 'rm -rf "$fixture"' EXIT
  HOME="$fixture" bash "$SUITE_ROOT/ai-suite" enable --scope global --agent cursor >/dev/null
  HOME="$fixture" bash "$SUITE_ROOT/ai-suite" enable --scope global --agent codex >/dev/null
  local f1=".ai-suite/layer3-registry/core/tdd-team.md"
  local f2="$fixture/.cursor/skills/tdd-team/SKILL.md"
  local f3="$fixture/.codex/skills/tdd-team/SKILL.md"

  cmp -s "$f1" "$f2" || return 1
  cmp -s "$f1" "$f3" || return 1
  return 0
)
check_step "Triple-Copy Skill Synchronization Invariance" check_skill_sync

# 7. ASCII Cleanliness
check_step "Portable Shell ASCII Cleanliness" bash tests/test-ascii-codex-contracts.sh

# 8. Zero Whitespace-only Blank Lines across Modified/New Files
check_whitespace() {
  git diff --check
}
check_step "Clean whitespace in working changes" check_whitespace

# 9. Loop-Work & Interactive Workflow Contracts & EUT
check_step "Loop-Work & Interactive Workflow Contracts" bash tests/test-loop-work-interactive-contracts.sh
check_step "Loop-Work & Interactive Workflow EUT" bash tests/test-loop-work-interactive-eut.sh

# 10. Cursor Adapter Pruning & Zero Stale Artifact Invariance
check_step "Cursor Adapter Pruning Contracts" bash tests/test-cursor-adapter-enable-pruning-contracts.sh

# 11. Principal Coding Engineer & Adversarial AI-Review Contracts & EUT
check_step "Principal Coding Engineer Contracts" bash tests/test-tdd-team-principal-coding-review-contracts.sh
check_step "Principal Coding Engineer EUT" bash tests/test-tdd-team-principal-coding-review-eut.sh

# 12. Existential Zero-Defect Survival Mindset & Collective Liability Contracts & EUT
check_step "Evidence-based quality contracts" bash tests/test-tdd-team-existential-quality-contracts.sh
check_step "Evidence-based quality acceptance" bash tests/test-tdd-team-existential-quality-eut.sh

# 13. Zero-Defect Code Generation & Formal Invariants Contracts & EUT
check_step "Zero-Defect Code Generation Contracts" bash tests/test-tdd-team-zero-defect-codegen-contracts.sh
check_step "Zero-Defect Code Generation EUT" bash tests/test-tdd-team-zero-defect-codegen-eut.sh

echo "=================================================================="
echo " Regression Summary: $PASS_COUNT passed, $FAIL_COUNT failed"
echo "=================================================================="

if [ "$FAIL_COUNT" -gt 0 ]; then
  exit 1
fi
exit 0
