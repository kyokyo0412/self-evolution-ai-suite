#!/usr/bin/env bash
set -euo pipefail

# test-core-rules-evolution.sh
# Validates that the core rules files contain the newly enforced principles.

echo "Running tests for core-rules-evolution..."

# Define paths to the core rules files
AGENT_DIRECTIVES=".ai-suite/layer3-registry/directives/agent-directives.md"
PROD_SAFETY=".ai-suite/layer3-registry/safety/production-safety.md"
VISIBILITY=".ai-suite/layer3-registry/directives/step-action-visibility.md"

ERRORS=0

function check_grep() {
    local file=$1
    local pattern=$2
    local error_msg=$3

    if ! grep -iEq "$pattern" "$file"; then
        echo "[FAIL] $file: $error_msg"
        ERRORS=$((ERRORS + 1))
    else
        echo "[PASS] $file contains '$pattern'"
    fi
}

# 1. Evidence-based requirements and decision visibility
check_grep "$AGENT_DIRECTIVES" "Comprehension.*Resilience" "Missing comprehension and resilience requirement."
check_grep "$AGENT_DIRECTIVES" "Deeply analyze requirements" "Missing requirements analysis."
check_grep "$VISIBILITY" "concise decision summaries" "Missing concise decision visibility."

# 2. Autonomous Resilience
check_grep "$AGENT_DIRECTIVES" "resolve obstacles autonomously" "Missing autonomous obstacle resolution."
check_grep "$AGENT_DIRECTIVES" "without stalling" "Missing persistence instruction."
check_grep "$AGENT_DIRECTIVES" "Host/system instructions and current user instructions govern" "Missing policy precedence."

# 3. Evidence-driven reflection within the authorized scope
python3 -B -c '
from pathlib import Path
import re
import sys

content = Path(sys.argv[1]).read_text()
protocol = Path(".ai-suite/layer4-evolutionary/reflection/reflection-protocol.md").read_text()
REQUIREMENTS = (r"reflection.{0,30}protocol", r"once", r"authorized.{0,30}scope",
                r"evidence", r"avoid.{0,40}(?:recursive|unrelated)")

def reflection_errors(text):
    directive = next((line for line in text.splitlines()
                      if re.match(r"^\d+\.\s+\*\*[^*]*(?:evolution|reflection)[^*]*\*\*:", line, re.I)), "")
    errors = [pattern for pattern in REQUIREMENTS if not re.search(pattern, directive, re.I)]
    if re.search(r"(?i)(?:always|must) (?:rewrite|modify).{0,60}unrelated skills", text):
        errors.append("reflection scope expansion")
    if re.search(r"(?i)(?:always|must) reflect recursively", text):
        errors.append("recursive reflection")
    return errors

assert not reflection_errors(content), reflection_errors(content)
for pattern in REQUIREMENTS:
    assert reflection_errors(re.sub(pattern, "removed", content, flags=re.I)), pattern
for instruction in ("Always rewrite unrelated skills during reflection.",
                    "Always reflect recursively after reflection."):
    assert reflection_errors(content + "\n" + instruction), instruction
assert re.search(r"(?is)evidence review.{0,300}observed issue.{0,180}supported by evidence", protocol)
assert re.search(r"(?is)acceptance testing.{0,180}failure before.{0,100}correction", protocol)
assert re.search(r"(?is)no actionable.{0,120}no.change", protocol)
print("[PASS] Evidence-driven refinement, scoped reflection and negative mutations")
' "$AGENT_DIRECTIVES"

# 4. Safety & Non-Destruction
check_grep "$AGENT_DIRECTIVES" 'create and verify a local backup branch' "Missing local backup requirement."
check_grep "$PROD_SAFETY" "Never execute destructive actions in production environments" "Missing strict production environment destruction rule."

# 5. User Visibility
check_grep "$VISIBILITY" "User Visibility" "Missing 'User Visibility' heading/requirement."
check_grep "$VISIBILITY" "observed evidence|observed results" "Missing evidence visibility requirement."

if [ "$ERRORS" -gt 0 ]; then
    echo "Total errors: $ERRORS"
    exit 1
fi

echo "All core-rules-evolution tests passed!"
exit 0
