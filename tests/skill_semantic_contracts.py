"""Semantic contracts for feature documentation and safe review-fix guidance."""
import argparse
import json
from pathlib import Path
import re
from capability_contracts import contradictory_authority_errors


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".ai-suite/layer3-registry/core"
FEATURE_SCHEMA = ROOT / ".ai-suite/tests/feature-doc/skill_schema.yaml"


def feature_errors(content):
    schema = json.loads(FEATURE_SCHEMA.read_text(encoding="utf-8"))
    required = [(field, rf"^{field}:") for field in schema["required_frontmatter"]]
    required.append(("skill ID", rf"^name:\s*{re.escape(schema['name'])}\s*$"))
    required.extend(schema["analysis_requirements"].items())
    required.extend((("output location", re.escape(schema["output_directory"])),
                     ("code evidence", r"verifying the underlying code|evidence from the code"),
                     ("bounded coverage", r"unavailable.*|uncovered.*|partial coverage"),
                     ("unknown behavior", r"UNKNOWN"),
                     ("user output choice", r"chat.only|explicit output")))
    return [label for label, pattern in required if not re.search(pattern, content, re.I | re.M)]


def review_errors(content):
    requirements = {
        "per-review processing": r"for each review url",
        "preserve user edits": r"preserve user edits",
        "isolation": r"isolated worktree|isolated workspace",
        "comment verification": r"verify each comment against the actual code",
        "false-positive evidence": r"false positives.*evidence",
        "test-first fix": r"tdd-team.*red.green.refactor",
        "backup and remote boundary": r"verify a local backup branch.*remote git access requires an explicit force request",
        "manual reply boundary": r"leave.*posting replies to the user",
        "configured credentials": r"explicitly configured credential provider",
        "resolution report": r"aigen_doc/ai-review-fix-report\.md",
        "patch evidence": r"patch or diff",
        "revision evidence": r"revision/hash",
        "validation evidence": r"validation evidence",
        "resource cleanup": r"clean resources and temporary fixtures",
    }
    errors = contradictory_authority_errors(content)
    errors.extend(label for label, pattern in requirements.items() if not re.search(pattern, content, re.I))
    if re.search(r"/Users/|/home/[^/]+/|\.ssh/log\.txt", content):
        errors.append("personal credential path")
    return errors


def documentation_errors(content, skill):
    if skill == "feature-doc":
        return feature_errors(content)
    requirements = {
        "output location": r"aigen_doc/",
        "verified source": r"actual repository paths|exact code references|verified codebase facts",
        "bounded coverage": r"unavailable|uncovered|partial coverage|remaining work",
        "no invented behavior": r"do not guess|do not invent",
        "user output choice": r"explicit.*(?:output|chat.only)|requested.*(?:output|location)",
        "verification": r"verification|check cited|check source",
        "unknown behavior": r"UNKNOWN",
    }
    if skill == "question-doc":
        requirements.update({
            "direct answers": r"direct answers backed by exact code references",
            "ingress": r"entry point discovery",
            "execution trace": r"call.chain tracing",
            "behavior details": r"state mutations.*concurrency boundaries",
            "read-only source": r"do not modify any code or configuration files",
        })
    else:
        requirements.update({
            "component inventory": r"00_component_inventory\.md",
            "architectural diagrams": r"mermaid",
            "component documentation": r"components/<name>/",
            "user guide": r"USER_GUIDE\.md",
            "test guide": r"TEST_GUIDE\.md",
            "developer guide": r"DEVELOPMENT_GUIDE\.md",
        })
    return [label for label, pattern in requirements.items() if not re.search(pattern, content, re.I)]


def verify_mutations(check, content, mutations):
    for label, pattern in mutations:
        mutated, changed = re.subn(pattern, "", content, flags=re.I | re.M)
        if not changed or not check(mutated):
            raise ValueError(f"contract failed to reject missing {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", choices=("feature-doc", "ai-review-fix", "question-doc", "codebase-deepdoc"))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    content = (SKILLS / f"{args.skill}.md").read_text(encoding="utf-8")
    check = review_errors if args.skill == "ai-review-fix" else lambda text: documentation_errors(text, args.skill)
    errors = check(content)
    if errors:
        raise ValueError("missing semantic obligations: " + ", ".join(errors))
    if args.self_test:
        mutations = [("observability", r"^.*Observability.*$"), ("output", r"aigen_doc/")]
        if args.skill == "ai-review-fix":
            mutations = [("backup and remote boundary", r"^.*Remote Git access requires an explicit force request.*$"),
                         ("per-review processing", r"For each review URL"),
                         ("verified findings", r"^.*Verify each comment.*$")]
        elif args.skill == "question-doc":
            mutations = [("direct source answers", r"^.*Synthesis.*$"),
                         ("read-only boundary", r"^.*Do not modify any code.*$")]
        elif args.skill == "codebase-deepdoc":
            mutations = [("component inventory", r"00_component_inventory\.md"),
                         ("output directory", r"aigen_doc/")]
        verify_mutations(check, content, mutations)
    print(f"PASS: {args.skill} semantic contracts" + (" and negative mutations" if args.self_test else ""))


if __name__ == "__main__":
    main()
