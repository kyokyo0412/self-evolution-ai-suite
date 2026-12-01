#!/usr/bin/env bash
# clean_dev_env.sh - Remove mistakenly installed agent configs from the AI suite source repository.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "Cleaning up installed agent configs from AI suite source repository at $REPO_ROOT..."

# Run disable_suite.sh if it exists to cleanly remove rules and blocks
if [[ -x "$REPO_ROOT/disable_suite.sh" ]]; then
    echo "Running disable_suite.sh for all agents..."
    bash "$REPO_ROOT/disable_suite.sh" --scope project --agent all >/dev/null 2>&1 || true
fi

# Force remove any remaining directories
for dir in .cursor .claude .opencode .continue .roo; do
    if [[ -d "$REPO_ROOT/$dir" ]]; then
        echo "Removing $REPO_ROOT/$dir..."
        rm -rf "$REPO_ROOT/$dir"
    fi
done

# Remove any stray rules files
for file in .cursorrules CLAUDE.md .roorules; do
    if [[ -f "$REPO_ROOT/$file" ]]; then
        # Only remove if it contains the AI suite block, or just remove it if we want a clean slate?
        # Actually, CLAUDE.md and .cursorrules might be tracked in git for the repo itself!
        # Let's check if they are tracked. If not, remove them. If they are, just remove the block.
        if ! git -C "$REPO_ROOT" ls-files --error-unmatch "$file" >/dev/null 2>&1; then
            echo "Removing untracked $REPO_ROOT/$file..."
            rm -f "$REPO_ROOT/$file"
        else
            echo "Note: $file is tracked by git. Please review it manually for any remaining AI suite blocks."
        fi
    fi
done

echo "Cleanup complete."
