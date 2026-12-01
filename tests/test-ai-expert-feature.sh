#!/bin/bash
set -e

FEATURE_FILE="tests/ai-expert.feature"

if [ ! -f "$FEATURE_FILE" ]; then
  echo "Error: $FEATURE_FILE does not exist"
  exit 1
fi

if ! grep -q "^Feature: Canonical compiler availability and mode selection$" "$FEATURE_FILE"; then
  echo "Error: Missing Feature definition"
  exit 1
fi

if ! grep -q "Scenario: Legacy phrases select the canonical capability" "$FEATURE_FILE"; then
  echo "Error: Missing Scenario definition"
  exit 1
fi

echo "Feature file validation passed."
exit 0
