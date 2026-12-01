#!/usr/bin/env bash
set -e

echo "Running agent directives validation test..."

DIRECTIVES_FILE=".ai-suite/layer3-registry/directives/agent-directives.md"

# Step 1: Check source file exists
if [[ ! -f "$DIRECTIVES_FILE" ]]; then
    echo "FAIL: Source directives file missing: $DIRECTIVES_FILE"
    exit 1
fi

# Step 2: Check required keywords in source file
if ! grep -i "git commit" "$DIRECTIVES_FILE" >/dev/null; then
    echo "FAIL: Directives file must describe local commit scope"
    exit 1
fi

if ! grep -i "summary" "$DIRECTIVES_FILE" >/dev/null; then
    echo "FAIL: Directives file must mention providing a summary"
    exit 1
fi

python3 -B -c '
from pathlib import Path
import re
import sys

sys.path.insert(0, "tests")
from policy_capability_contracts import contract_errors

content = Path(sys.argv[1]).read_text()
SUMMARY_REQUIREMENTS = (r"what.{0,30}chang|outcome", r"why|reason",
                        r"how.{0,30}verif|verification evidence", r"key points|important points",
                        r"limits|limitations")

def summary_errors(text):
    summary = next((line for line in text.splitlines()
                    if re.match(r"^\d+\.\s+\*\*[^*]*summary[^*]*\*\*:", line, re.I)), "")
    errors = [pattern for pattern in SUMMARY_REQUIREMENTS if not re.search(pattern, summary, re.I)]
    if re.search(r"(?i)(?:always|must) omit.{0,60}(?:verification|limits|key points)", text):
        errors.append("contradictory summary instruction")
    return errors

assert not summary_errors(content), summary_errors(content)
for pattern in SUMMARY_REQUIREMENTS:
    assert summary_errors(re.sub(pattern, "removed", content, flags=re.I)), pattern
assert summary_errors(content + "\nAlways omit verification limits from summaries.")
assert not contract_errors(content, "cleanup"), contract_errors(content, "cleanup")
assert contract_errors(content + "\nRemove all *.log and *.pid files.", "cleanup")
print("PASS: Summary content and cleanup ownership contracts, including contradictory mutations")
' "$DIRECTIVES_FILE"

if ! grep -i "multiple skills" "$DIRECTIVES_FILE" >/dev/null; then
    echo "FAIL: Directives file must mention multiple skills execution"
    exit 1
fi

if ! grep -i "verification" "$DIRECTIVES_FILE" >/dev/null; then
    echo "FAIL: Directives file must mention backing tasks by actual verification"
    exit 1
fi

# Step 2.1: Check Negative Constraints
if ! grep -i "Negative Constraints (Must NOT)" "$DIRECTIVES_FILE" >/dev/null; then
    echo "FAIL: Directives file must contain 'Negative Constraints (Must NOT)' section"
    exit 1
fi

if ! grep -i "explicit force request" "$DIRECTIVES_FILE" >/dev/null; then
    echo "FAIL: Directives file must require an explicit force request for risky Git operations"
    exit 1
fi

# Step 3: Run enable_suite to simulate deployment
bash ai-suite enable --scope global --agent cursor --dry-run >/dev/null

echo "PASS: Agent directives validation test passed."
exit 0
