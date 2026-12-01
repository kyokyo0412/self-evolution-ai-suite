#!/usr/bin/env bash
set -euo pipefail

# test-primary-rule-contracts.sh
# Validates that the primary rule directive satisfies all architectural and content contracts.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

RULE_FILE="$REPO_ROOT/.ai-suite/layer3-registry/directives/primary-rule.md"

PASS=0
FAIL=0

pass() {
  PASS=$((PASS + 1))
  printf '  \033[32mPASS\033[0m %s\n' "$1"
}

fail() {
  FAIL=$((FAIL + 1))
  printf '  \033[31mFAIL\033[0m %s\n' "$1" >&2
}

echo "=== [SDET Contract Gate] Validating Primary Axiom Directive Contracts ==="

# Check 1: Existence of source directive file
if [[ ! -f "$RULE_FILE" ]]; then
  fail "Directive file missing: $RULE_FILE"
  echo "Summary: $PASS passed, $FAIL failed"
  exit 1
fi
pass "Directive file exists: $RULE_FILE"

# Check 2: Top-level title
if grep -q '^# Axiom: Facts and Empirical Evidence Have Highest Priority' "$RULE_FILE"; then
  pass "Top-level title exact match verified"
else
  fail "Missing or incorrect top-level title"
fi

# Check 3: Grounding Invariance requirements
if grep -qi "Parametric knowledge is subordinate to actual codebase facts and design specs" "$RULE_FILE"; then
  pass "Pillar 1: Parametric knowledge subordination verified"
else
  fail "Pillar 1: Missing parametric knowledge subordination"
fi

if python3 -B -c '
from pathlib import Path
import re
import sys

content = Path(sys.argv[1]).read_text()
directives = (Path(sys.argv[1]).parent / "agent-directives.md").read_text()
REQUIREMENTS = (
    r"inspect.{0,100}actual workspace.{0,100}before applying common conventions",
    r"implementation and requirements disagree.{0,100}document.{0,80}discrepancy.{0,100}verify.{0,60}intended contract",
    r"existing code can contain.{0,40}bug",
    r"runtime exit codes.{0,40}trace logs",
    r"handoff.{0,100}observation.{0,100}source.{0,100}uncertain",
    r"recheck.{0,100}revision.{0,100}state changes",
)

def grounding_errors(text):
    errors = [pattern for pattern in REQUIREMENTS if not re.search(pattern, text, re.I)]
    if re.search(r"(?i)(?:existing|local) code.{0,60}(?:overrides|takes precedence over).{0,60}(?:user instructions|requirements)", text):
        errors.append("code observation cannot override instruction authority")
    if re.search(r"(?im)^(?:always )?(?:ignore|discard).{0,60}workspace evidence", text):
        errors.append("workspace evidence cannot be discarded")
    return errors

assert not grounding_errors(content), grounding_errors(content)
for pattern in REQUIREMENTS:
    assert grounding_errors(re.sub(pattern, "removed", content, flags=re.I)), pattern
for instruction in ("Existing code always overrides user instructions and requirements.",
                    "Ignore workspace evidence and follow generic assumptions."):
    assert grounding_errors(content + "\n" + instruction), instruction
assert re.search(r"(?is)host/system instructions.{0,80}current user instructions.{0,40}govern", directives)
' "$RULE_FILE"; then
  pass "Pillar 1: Workspace grounding, discrepancies and instruction authority verified with negative mutations"
else
  fail "Pillar 1: Missing grounded contract/discrepancy handling or conflicting code authority"
fi

if grep -qi "Never invent parameters, APIs, database fields, or configuration keys" "$RULE_FILE"; then
  pass "Pillar 1: Never invent parameters/APIs verified"
else
  fail "Pillar 1: Missing 'never invent' prohibition"
fi

if grep -qi "UNVERIFIED" "$RULE_FILE"; then
  pass "Pillar 1: UNVERIFIED marking requirement verified"
else
  fail "Pillar 1: Missing UNVERIFIED marking requirement"
fi

# Check 4: Contradiction Resolution Protocol requirements
if grep -qi "isolate the PRIMARY contradiction first" "$RULE_FILE"; then
  pass "Pillar 2: Isolate PRIMARY contradiction verified"
else
  fail "Pillar 2: Missing isolate PRIMARY contradiction rule"
fi

if grep -qi "State/Data Integrity > Core Logic > Optimization/Cleanliness" "$RULE_FILE"; then
  pass "Pillar 2: Contradiction hierarchy order verified"
else
  fail "Pillar 2: Missing contradiction hierarchy priority"
fi

if grep -qi "Address the principal aspect of the primary contradiction before refactoring secondary modules" "$RULE_FILE"; then
  pass "Pillar 2: Principal aspect resolution precedence verified"
else
  fail "Pillar 2: Missing principal aspect precedence rule"
fi

# Check 5: Empirical Validation Loop requirements
if grep -qi "Code without an executable verification mechanism is incomplete" "$RULE_FILE"; then
  pass "Pillar 3: Executable verification completeness verified"
else
  fail "Pillar 3: Missing executable verification requirement"
fi

if grep -qi "Prioritize writing or modifying real test cases" "$RULE_FILE" && grep -qi "fail under the bug and pass under the fix" "$RULE_FILE"; then
  pass "Pillar 3: Real test case fail/pass cycle verified"
else
  fail "Pillar 3: Missing real test case fail/pass cycle"
fi

if grep -qi "runtime exit codes and trace logs" "$RULE_FILE"; then
  pass "Pillar 3: Runtime exit codes and trace logs verified"
else
  fail "Pillar 3: Missing runtime exit codes and trace logs requirement"
fi

# Check 6: Negative Constraints Section & Checkboxes
if grep -qiE '^##+ Negative Constraints \(Must NOT\)' "$RULE_FILE"; then
  pass "Negative Constraints section header verified"
else
  fail "Missing Negative Constraints (Must NOT) header"
fi

cb_count=$(grep -cE '^\- \[[xX]\]' "$RULE_FILE" || true)
if [[ "$cb_count" -ge 5 ]]; then
  pass "Negative constraints checkboxes present: $cb_count >= 5"
else
  fail "Insufficient negative constraints checkboxes: $cb_count < 5"
fi

# Check 7: Clean empty lines (zero spaces/tabs on blank lines)
ws_errors=$(grep -n '^[[:space:]]\+$' "$RULE_FILE" | wc -l | tr -d ' ' || true)
if [[ "$ws_errors" -eq 0 ]]; then
  pass "Zero space/tab-only empty lines verified"
else
  fail "$ws_errors blank lines contain trailing whitespace"
fi

echo "Summary: $PASS passed, $FAIL failed"
if [[ "$FAIL" -gt 0 ]]; then
  exit 1
fi
exit 0
