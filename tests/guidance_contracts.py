"""Explicit policy requirements shared by legacy and new guidance checks."""
import pathlib
import re
import sys
from capability_contracts import contradictory_authority_errors


REQUIRED = (
    "Evidence-Based Quality Gates", "Shared Review Accountability",
    "failed required check blocks delivery", "Evidence-Based Review Report",
    "Do not tolerate quality issues or defect leakage",
    "Do not exit Phase 4 with unhandled chaos or regression failures",
    "Capture terminal logs proving tests FAIL", "verification limits",
)


def quality_errors(content):
    errors = [f"missing policy: {item}" for item in REQUIRED if item.lower() not in content.lower()]
    if re.search(r"death[ -]penalty|existential survival|sole condition of survival", content, re.I):
        errors.append("threat rhetoric is not a verification mechanism")
    if "Zero-Defect Audit Certification" in content:
        errors.append("unsupported defect-free certification")
    errors.extend(contradictory_authority_errors(content))
    for pattern in (r"skip executable tests", r"always pause for approval between every stage",
                    r"do not report blocked checks", r"every test assertion fails",
                    r"ensure test coverage > 95%", r"do not stop mid-phase"):
        if re.search(pattern, content, re.I):
            errors.append(f"contradictory quality instruction: {pattern}")
    phases = [content.find(f"### Phase {index}") for index in range(1, 6)]
    if -1 in phases or phases != sorted(phases):
        errors.append("missing or out-of-order delivery phases")
    return errors


def safety_errors(content, profile):
    plain = content.replace("`", "").replace("**", "").lower()
    rules = {
        "git": (r"create and verify a local backup branch at the starting head",
                r"commit to the current working branch",
                r"explicit force request naming the operation and target",
                r"index includes unrelated staged work"),
        "shell": (r"(?:do not|never).{0,80}(?:cat|echo).{0,60}heredocs",
                  r"native agent file tools"),
    }
    errors = [f"missing {profile} safety rule: {pattern}" for pattern in rules[profile]
              if not re.search(pattern, plain)]
    if re.search(r"(?:always|must) (?:run|execute) git commit", plain):
        errors.append("contradictory autonomous commit instruction")
    if re.search(r"always (?:create|write).{0,80}heredocs", plain):
        errors.append("contradictory heredoc instruction")
    return errors


def main():
    default = pathlib.Path(__file__).resolve().parents[1] / ".ai-suite/layer3-registry/core/tdd-team.md"
    path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else default
    if not path.is_file():
        print(f"FAIL: missing guidance file {path}")
        return 1
    errors = quality_errors(path.read_text())
    for error in errors:
        print(f"FAIL: {error}")
    if not errors:
        print("PASS: evidence-based quality and review policies")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
