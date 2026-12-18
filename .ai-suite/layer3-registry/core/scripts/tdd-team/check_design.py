"""Check that a design review records outcomes for the selected scopes."""
import argparse
import json
from pathlib import Path
import re


WORKFLOW = ("primary-flow", "recovery")
CHECKS = {
    "ui": ("hierarchy", "responsive", "keyboard", *WORKFLOW,
           "visual-direction", "visual-refinement", "art-direction", "aesthetic-review"),
    "workflow": WORKFLOW,
    "architecture": ("state-owner", "failure-boundary", "compatibility"),
    "sensory": ("art-direction", "aesthetic-review"),
}
VISUAL_EVIDENCE_FIELDS = {
    "visual-direction": ("concept", "basis"),
    "visual-refinement": (
        "before_render", "after_render", "viewport", "weakness",
        "revision", "observed_improvement",
    ),
}
ART_ROLE = "Art Director & Sensory Experience Designer"
ART_EVIDENCE_FIELDS = {
    "art-direction": (
        "design_role", "designer_participation", "concept", "basis", "medium",
        "alternative", "selection_reason",
    ),
    "aesthetic-review": (
        "reviewer_role", "reviewer_identity", "reviewer_mode", "artifact",
        "before_artifact", "review_context", "critique", "revision", "result",
    ),
}
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_RUN"}
PLACEHOLDERS = {"todo", "tbd", "pass", "passed", "ok", "na", "none", "done",
                "verified", "notapplicable"}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate report key: {key}")
        result[key] = value
    return result


def concrete(value):
    normalized = re.sub(r"[\W_]+", "", value.casefold()) if isinstance(value, str) else ""
    return bool(normalized) and normalized not in PLACEHOLDERS


def external_resource_error(resources):
    if not isinstance(resources, list):
        return "Record external_resources as a list."
    for index, resource in enumerate(resources, 1):
        if not isinstance(resource, dict):
            return f"Record external resource {index} as an object."
        license_id = resource.get("license")
        if license_id not in ("Apache-2.0", "CC0-1.0"):
            return f"Verify a supported catalog license for external resource {index}."
        fields = ("name", "license_evidence", "use")
        if license_id == "Apache-2.0":
            fields += ("notices",)
        for field in fields:
            if not concrete(resource.get(field)):
                return f"Record {field} for external resource {index}."
    return None


def check_row(check, row):
    if row is None:
        return "NOT_RUN", "Record the observed result for this required check."
    if not isinstance(row, dict):
        return "BLOCKED", "Use a check object with status and evidence."
    status = row.get("status")
    evidence = row.get("evidence")
    if not isinstance(status, str) or status not in STATUSES:
        return "BLOCKED", "Use PASS, FAIL, BLOCKED or NOT_RUN."
    if not concrete(evidence):
        return "BLOCKED", "Record what happened or why the check could not run."
    if status == "PASS":
        for field in (*VISUAL_EVIDENCE_FIELDS.get(check, ()),
                      *ART_EVIDENCE_FIELDS.get(check, ())):
            if not concrete(row.get(field)):
                return "BLOCKED", f"Record concrete {field} evidence for a passing design check."
        if check == "art-direction" and row.get("design_role") != ART_ROLE:
            return "BLOCKED", f"Assign the {ART_ROLE} perspective."
        if check == "art-direction" and "external_resources" in row:
            error = external_resource_error(row["external_resources"])
            if error:
                return "BLOCKED", error
        if check == "aesthetic-review":
            if row.get("reviewer_role") != ART_ROLE:
                return "BLOCKED", f"Record review by the {ART_ROLE} perspective."
            if row.get("reviewer_mode") not in {"human", "AI perspective"}:
                return "BLOCKED", "Identify the reviewer mode as human or AI perspective."
            if row["before_artifact"].strip() == row["artifact"].strip():
                return "BLOCKED", "Identify distinct before and revised artifact captures."
    return status, evidence.strip()


def review(report, scopes):
    if not isinstance(report, dict) or not isinstance(report.get("checks"), dict):
        raise ValueError("expected a checks object")
    required = dict.fromkeys(check for scope in scopes for check in CHECKS[scope])
    results = {}
    for check in required:
        status, evidence = check_row(check, report["checks"].get(check))
        results[check] = {"status": status, "evidence": evidence}
    statuses = {row["status"] for row in results.values()}
    status = "FAIL" if "FAIL" in statuses else "BLOCKED" if statuses - {"PASS"} else "PASS"
    return {"status": status, "checks": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--scope", choices=CHECKS, action="append", required=True)
    args = parser.parse_args()
    try:
        with args.report.open(encoding="utf-8") as stream:
            result = review(json.load(stream, object_pairs_hook=unique_keys), args.scope)
    except (OSError, ValueError, RecursionError) as error:
        result = {"status": "BLOCKED", "reason": str(error)}
    print(json.dumps(result))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
