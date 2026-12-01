"""Semantic contracts for portable loops and optional Cursor continuation."""
import argparse
from pathlib import Path
import re
from capability_contracts import contradictory_authority_errors

ROOT = Path(__file__).resolve().parents[1]
LOOP = {
    "structure": (r"name: loop-work", r"triggers:", r"## Execution Protocol", r"## Negative Constraints"),
    "goal": (r"same goal and complete target", r"do not partition", r"all applicable hardening dimensions"),
    "iterations": (r"Execute all N requested iterations", r"Never exit early on convergence", r"remaining N-i"),
    "continuation": (r"Continue directly in the current session", r"supported continuation", r"Do not invent unavailable tools"),
    "state": (r"\.loop_state\.md", r"iteration plan", r"actual changes", r"commands, outcomes", r"unresolved items"),
    "hardening": (r"In every iteration inspect applicable behavior", r"failure handling", r"security", r"resource/performance bounds", r"maintainability"),
    "isolation": (r"Do not alter the goal", r"split the target", r"rotate review dimensions", r"shared Version Control rules"),
}
CURSOR = {
    "activation": (r"strictly and ONLY for the Cursor Agent", r"Activate only when the user explicitly requests", r"without an activation question", r"Never infer opt-in or approval from elapsed time"),
    "summary": (r"full execution summary in chat text before AskQuestion", r"Do not bundle a follow-up question", r"verification limits"),
    "cleanup": (r"inspect the file list", r"git status --porcelain", r"Remove only task-created temporary files", r"preserve user files", r"Report cleanup failures"),
    "completion": (r"Confirm completion against the current To-Do list", r"executed verification", r"Disclose blocked work or failed checks"),
    "followup": (r"Custom text \(Other\)", r"complete new authorized task", r"Skip Step 0", r"use AskQuestion when available"),
    "reflection": (r"EXCEPTION for Reflection Protocol", r"break the interactive workflow loop", r"without calling AskQuestion"),
    "loop": (r"all N requested iterations form the main task", r"Wait until all N iterations complete", r"inner skill report returns control to the outer loop"),
    "honesty": (r"makes no billing or request-count guarantees", r"If AskQuestion is unavailable", r"Do not require a dummy echo"),
}


def errors(content, family, profile="all"):
    definitions = LOOP if family == "loop" else CURSOR
    keys = definitions if profile == "all" else (profile,)
    result = contradictory_authority_errors(content)
    for key in keys:
        for pattern in definitions[key]:
            if not re.search(pattern, content, re.I):
                result.append(f"missing {family}/{key}: {pattern}")
    if family == "loop" and re.search(r"spawn background continuation sleeper|notify_on_output|block_until_ms", content):
        result.append("unavailable continuation machinery must not be mandatory")
    if family == "cursor":
        if re.search(r"zero-cost|Must not cost any extra|default to.*timeout", content, re.I):
            result.append("unsupported billing or timeout claim")
        indices = [content.find(f"### Step {index}: State {index}") for index in range(4)]
        if -1 in indices or indices != sorted(indices):
            result.append("missing or unordered interactive workflow states")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("loop", "cursor"))
    parser.add_argument("profile", nargs="?", default="all")
    args = parser.parse_args()
    relative = (".ai-suite/layer3-registry/core/loop-work.md" if args.family == "loop"
                else ".ai-suite/layer1-abstraction/agents/cursor/rules/interactive-workflow.md")
    result = errors((ROOT / relative).read_text(), args.family, args.profile)
    for item in result:
        print("FAIL: " + item)
    if not result:
        print(f"PASS: {args.family}/{args.profile} semantic policy")
    return bool(result)


if __name__ == "__main__":
    raise SystemExit(main())
