#!/usr/bin/env bash
set -euo pipefail

# test-validate-suite-duplicates.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VALIDATOR="$PROJECT_ROOT/.ai-suite/layer4-evolutionary/validation/validate-suite.sh"

# Create a temporary sandbox with fake skills
SANDBOX=$(mktemp -d)
trap 'rm -rf "$SANDBOX"' EXIT

# Mock suite root
mkdir -p "$SANDBOX/.ai-suite/layer3-registry/core"
mkdir -p "$SANDBOX/.ai-suite/layer1-abstraction/agents/cursor/skills"

cat << 'EOF' > "$SANDBOX/.ai-suite/layer3-registry/core/my-duplicate-skill.md"
---
name: my-duplicate-skill
description: A duplicate skill test. Use when testing duplicates.
triggers:
  - test duplicate
---
## Instructions
Do something.
## Negative Constraints
Must not fail.
EOF

cat << 'EOF' > "$SANDBOX/.ai-suite/layer1-abstraction/agents/cursor/skills/my-duplicate-skill.md"
---
name: my-duplicate-skill
description: A duplicate skill test for cursor. Use when testing duplicates.
triggers:
  - test duplicate cursor
---
## Instructions
Do something.
## Negative Constraints
Must not fail.
EOF

# Run the actual wrapper and canonical registry against the isolated suite.
mkdir -p "$SANDBOX/.ai-suite/layer4-evolutionary/validation"
cp "$VALIDATOR" "$SANDBOX/.ai-suite/layer4-evolutionary/validation/"
mkdir -p "$SANDBOX/.ai-suite/layer1-abstraction/runtime"
cp "$PROJECT_ROOT/.ai-suite/layer1-abstraction/runtime/registry.py" "$SANDBOX/.ai-suite/layer1-abstraction/runtime/"
for tier in directives safety; do
  cp -R "$PROJECT_ROOT/.ai-suite/layer3-registry/$tier" "$SANDBOX/.ai-suite/layer3-registry/"
done

# Run the validator
set +e
output=$(bash "$SANDBOX/.ai-suite/layer4-evolutionary/validation/validate-suite.sh" 2>&1)
validation_status=$?
set -e

if [[ $validation_status -ne 0 && "$output" == *"Duplicate skill name"*"my-duplicate-skill"* ]]; then
  echo "PASS: Validator correctly identified duplicate skill 'my-duplicate-skill'."
  exit 0
else
  echo "FAIL: Validator missed the duplicate skill."
  echo "Output was:"
  echo "$output"
  exit 1
fi
