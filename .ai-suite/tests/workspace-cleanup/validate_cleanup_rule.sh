#!/bin/bash
set -euo pipefail
set -e

DIRECTIVE_FILE=".ai-suite/layer3-registry/directives/agent-directives.md"

if [ ! -f "$DIRECTIVE_FILE" ]; then
  echo "Error: $DIRECTIVE_FILE not found."
  exit 1
fi

echo "Validating agent-directives.md for unused files cleanup rule..."

# Check for "Unused Files" in the Workspace Cleanup section
if ! grep -qiE "Workspace Cleanup" "$DIRECTIVE_FILE" || ! grep -qiE "temporary files" "$DIRECTIVE_FILE"; then
  echo "RED: Missing explicit workspace cleanup and temporary-file scope."
  exit 1
fi

echo "GREEN: Unused files cleanup rule is present."
exit 0
