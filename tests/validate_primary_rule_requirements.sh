#!/usr/bin/env bash
set -euo pipefail

# validate_primary_rule_requirements.sh
# Validates Gherkin specification completeness for the Primary Axiom rule.

FEATURE_FILE="tests/primary-rule.feature"

echo "=== [SDET Gate] Validating Primary Axiom Requirements Specification ==="

if [[ ! -f "$FEATURE_FILE" ]]; then
    echo "FAIL: Feature file missing: $FEATURE_FILE"
    exit 1
fi

echo "Checking Gherkin scenarios for Primary Axiom..."

grep -qi "Scenario: Grounding Invariance Specification" "$FEATURE_FILE" || { echo "FAIL: Missing Grounding Invariance scenario"; exit 1; }
grep -qi "Scenario: Contradiction Resolution Protocol Specification" "$FEATURE_FILE" || { echo "FAIL: Missing Contradiction Resolution Protocol scenario"; exit 1; }
grep -qi "Scenario: Empirical Validation Loop Specification" "$FEATURE_FILE" || { echo "FAIL: Missing Empirical Validation Loop scenario"; exit 1; }
grep -qi "Scenario: Structural Rigor and Negative Constraints Compliance" "$FEATURE_FILE" || { echo "FAIL: Missing Negative Constraints scenario"; exit 1; }
grep -qi "Scenario: Dynamic Multi-Agent Deployment and Cursor Rule Compilation" "$FEATURE_FILE" || { echo "FAIL: Missing Multi-Agent Deployment scenario"; exit 1; }

# Validate key architectural requirements
grep -qi "Parametric knowledge is subordinate" "$FEATURE_FILE" || { echo "FAIL: Missing parametric subordination requirement"; exit 1; }
grep -qi "State/Data Integrity > Core Logic > Optimization/Cleanliness" "$FEATURE_FILE" || { echo "FAIL: Missing contradiction priority requirement"; exit 1; }
grep -qi "runtime exit codes and trace logs" "$FEATURE_FILE" || { echo "FAIL: Missing runtime verification requirement"; exit 1; }
grep -qi "cursor-suite-primary-rule.mdc" "$FEATURE_FILE" || { echo "FAIL: Missing Cursor rule target in spec"; exit 1; }

echo "PASS: Primary Axiom requirements and Gherkin feature specification verified."
exit 0
