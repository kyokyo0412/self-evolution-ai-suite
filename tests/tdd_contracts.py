"""Scoped instruction contracts shared by historical TDD test entry points.

These tests validate known document requirements and resource closure, not the
behavior or defect rate of an arbitrary language model.
"""
from pathlib import Path
import argparse
import json
import re
from guidance_contracts import quality_errors

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".ai-suite/layer3-registry/core/tdd-team.md"
GUIDE = "references/tdd-team/review-guide.md"

PROFILES = {
    "domain": ("Domain Classification & Risk Profiling", "Domain Context Matrix",
               "Domain Category & Standards Mapping", "Domain Specific Failure Modes",
               "Domain Non-Functional Requirements", "Domain Compliance & Regulatory Traceability Matrix",
               "authoritative standards", "only for actual obligations",
               "select domain specialists", "evidence of relevant experience",
               "PM and domain specialist", "counterexample",
               "specialist proposes a domain solution", "architect and developer",
               "resolve conflicting rules", "verify the domain invariant",
               "reopen the decision", "remaining domain uncertainty"),
    "roles": ("eleven-role", "Staff/Principal PM", "Principal Subject Matter Expert",
              "Distinguished AI Expert", "Principal Coding Engineer", "Principal Systems Architect",
              "Principal UX/UI Product Designer", "Art Director & Sensory Experience Designer",
              "Principal Frontend & Mobile Solutions Architect",
              "Principal AI-Augmented Workflow Engineer", "Senior Principal SDET",
              "Staff Systems Developer", "Senior Lead Technical Writer", "review perspectives"),
    "deep-review": ("acceptance matrix", "baseline", "callers", "concrete triggers",
                    "Scalability", "Robustness", "Algorithmic", "Boundary & Null/Nil Safety",
                    "Deterministic Error Handling", "Resource & Memory Safety"),
    "concurrency": ("Concurrency and race safety", "ownership", "cancellation", "deadlocks",
                    "atomicity", "idempotency", "expiry/replay tests", "partial failure"),
    "chaos": ("Fault Injection", "BVA extrema", "Equivalence Partitioning", "domain chaos injection",
              "network partition simulation", "malformed protocol frame injection", "clock jitter",
              "Bound execution and isolate effects"),
    "resources": ("Resource & Memory Safety", "No swallowed errors", "bounded retries",
                  "bounded buffer allocations", "timeout and reap", "payload bounds",
                  "Apply 1E-Class Security Standards only when required", "MC/DC"),
    "ui": ("only when the task includes a user interface", "Aesthetics, Usability and Consistency",
           "color palette", "typography hierarchy", "spacing rules", "interaction states",
           "WCAG/platform standards", "contextual reference", "Domain ergonomics",
           "interaction design lead", "user journey", "completion signal",
           "layout sketch", "visual hierarchy", "recovery path",
           "rendered interface", "keyboard-only", "preserved input",
           "product-specific visual concept", "art direction", "visual-direction",
           "visual-refinement", "render, critique, revise", "re-render the same content",
           "generic starter layout", "sensory-art-direction.md", "aesthetic-review",
           "hearing", "haptic", "sensory scope"),
    "frontend": ("Frontend architecture", "pure presentation", "business logic", "state management",
                 "React option, not a universal requirement", "tech stack", "responsive/mobile"),
    "ai": ("Streaming latency", "cancellation", "optimistic UI rollback", "skeleton/fallback",
           "offline recovery", "human validation checkpoints when present", "model uncertainty"),
    "principal": ("Principal Coding Engineer Adversarial Review", "concrete triggers",
                  "Security, Injection & Path Traversal", "Review evidence and false positives",
                  "DNS TXT data", "Mask secrets", "configured", "Separation of Concerns"),
    "contracts": ("preconditions", "postconditions", "invariants", "Non-Vacuous", "targeted mutation",
                  "relevant fault or mutation", "configured", "characterization tests",
                  "no universal per-assertion mutation requirement"),
    "product": ("Review legacy features and user intent", "acceptance matrix", "Clarify material ambiguity",
                "requirement correctness", "smallest compatible design", "preserve"),
    "workflow": ("Existing authorization persists", "when available", "Markdown checklist",
                 "configured linters", "three consecutive failures", "Blocked work remains incomplete",
                 "NOT_RUN", "NOT_APPLICABLE", "without private internal reasoning",
                 "parallel tool calls for independent reads", "dependent actions",
                 "Update the To-Do list as new issues", "continue outstanding work"),
}


DIRECTION = {
    "Phase 1": ("sign convention", "independent reference", "signed measurement",
                "expected direction", "rate or phase"),
    "design-review.md": ("sign reversal", "stalled motion", "wrong frame or anchor",
                         "executable check for each"),
    "product-design.md": ("two rendered frames", "expected direction", "static frame",
                          "contact point", "crank", "pedal"),
}


def direction_errors(path, text):
    phase = text.partition("### Phase 1 --")[2].partition("### Phase 2 --")[0]
    errors = []
    for name, terms in DIRECTION.items():
        section = phase
        if name != "Phase 1":
            resource = "references/tdd-team/" + name
            if resource not in json.loads(re.search(r"^references: (.+)$", text, re.M)[1]):
                errors.append("undeclared " + resource)
            section = (path.parent / resource).read_text()
        errors.extend(f"{name}: missing {term}" for term in terms if term not in section.lower())
    return errors


def load_documents(path):
    text = path.read_text()
    declared = re.search(r"^references: (.+)$", text, re.M)
    if declared is None or GUIDE not in json.loads(declared[1]):
        raise ValueError("specialist guide must be declared")
    reference = path.parent / GUIDE
    guide = reference.read_text()
    return text, guide


def contract_errors(profile, text, guide):
    errors = quality_errors(text)
    combined = (text + "\n" + guide).lower()
    errors.extend("missing " + term for term in PROFILES[profile] if term.lower() not in combined)
    if "when applicable" not in guide.lower() or "NOT_APPLICABLE" not in guide:
        errors.append("specialist guide lacks applicability gate")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=tuple(PROFILES))
    parser.add_argument("path", nargs="?", type=Path, default=SOURCE)
    args = parser.parse_args()
    try:
        text, guide = load_documents(args.path)
        errors = contract_errors(args.profile, text, guide)
        if args.profile == "workflow":
            errors.extend(direction_errors(args.path, text))
    except (OSError, ValueError) as error:
        errors = [str(error)]
    for error in errors:
        print("FAIL:", error)
    if not errors:
        print("PASS:", args.profile, "instruction and declared-resource contracts")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
