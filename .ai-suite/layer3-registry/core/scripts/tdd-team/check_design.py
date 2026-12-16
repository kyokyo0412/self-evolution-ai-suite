"""Check that a design review records outcomes for the selected scopes."""
import argparse
import json
from pathlib import Path
import re


WORKFLOW = ("primary-flow", "recovery")
RUBRIC_CHECK = "aesthetic-rubric"
INDEPENDENT_CHECK = "independent-review"
INDEPENDENT_REVIEWER_ROLE = "Independent Reviewer (fresh context)"
INDEPENDENT_VERDICTS = ("approve", "reject")
REFINEMENT_CHECK = "refinement-loop"
AESTHETIC_RUBRIC_DIMENSIONS = (
    "hierarchy", "contrast", "spacing_alignment", "typography",
    "brand_consistency", "primary_action_clarity",
)
CHECKS = {
    "ui": ("hierarchy", "responsive", "keyboard", *WORKFLOW,
           "visual-direction", "visual-refinement", "art-direction", "aesthetic-review",
           RUBRIC_CHECK, INDEPENDENT_CHECK, REFINEMENT_CHECK),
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
ARTIFACT_PATH_FIELDS = {
    "visual-refinement": ("before_render", "after_render"),
    "aesthetic-review": ("artifact",),
    RUBRIC_CHECK: ("final_inspection", "visual_metrics"),
    INDEPENDENT_CHECK: ("brief", "artifact"),
    REFINEMENT_CHECK: ("iteration_log",),
}
RUBRIC_EVIDENCE_FIELDS = {RUBRIC_CHECK: ("final_inspection", "visual_metrics")}
INDEPENDENT_EVIDENCE_FIELDS = {
    INDEPENDENT_CHECK: ("reviewer_role", "reviewer_mode", "verdict", "notes",
                        "brief", "artifact", "producer_family", "reviewer_family"),
}
REFINEMENT_EVIDENCE_FIELDS = {REFINEMENT_CHECK: ("iteration_log",)}
ART_ROLE = "Art Director & Sensory Experience Designer"
ART_EVIDENCE_FIELDS = {
    "art-direction": (
        "design_role", "designer_participation", "concept", "basis", "medium",
    ),
    "aesthetic-review": (
        "reviewer_role", "reviewer_identity", "reviewer_mode", "artifact",
        "critique", "revision", "result",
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


def resolve_artifact_path(base, value):
    candidate = Path(value.strip()).expanduser()
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate


def check_row(check, row, base, min_iterations):
    if row is None:
        return "NOT_RUN", "Record the observed result for this required check."
    if not isinstance(row, dict):
        return "BLOCKED", "Use a check object with status and evidence."
    status = row.get("status")
    evidence = row.get("evidence")
    if not isinstance(status, str) or status not in STATUSES:
        return "BLOCKED", "Use PASS, FAIL, BLOCKED or NOT_RUN."
    normalized = re.sub(r"[\W_]+", "", evidence.casefold()) if isinstance(evidence, str) else ""
    if not normalized or normalized in PLACEHOLDERS:
        return "BLOCKED", "Record what happened or why the check could not run."
    if status == "PASS":
        for field in (*VISUAL_EVIDENCE_FIELDS.get(check, ()),
                      *ART_EVIDENCE_FIELDS.get(check, ()),
                      *RUBRIC_EVIDENCE_FIELDS.get(check, ()),
                      *INDEPENDENT_EVIDENCE_FIELDS.get(check, ()),
                      *REFINEMENT_EVIDENCE_FIELDS.get(check, ())):
            value = row.get(field)
            normalized_value = (
                re.sub(r"[\W_]+", "", value.casefold())
                if isinstance(value, str) else ""
            )
            if not normalized_value or normalized_value in PLACEHOLDERS:
                return "BLOCKED", f"Record concrete {field} evidence for a passing design check."
        for field in ARTIFACT_PATH_FIELDS.get(check, ()):
            if not resolve_artifact_path(base, row[field]).is_file():
                return "BLOCKED", f"Record an existing file path for {field} in a passing check."
        if check == RUBRIC_CHECK:
            rubric = row.get("rubric")
            if not isinstance(rubric, dict):
                return "BLOCKED", "Record a rubric object with one verdict per dimension."
            for dimension in AESTHETIC_RUBRIC_DIMENSIONS:
                value = rubric.get(dimension)
                normalized_value = (
                    re.sub(r"[\W_]+", "", value.casefold())
                    if isinstance(value, str) else ""
                )
                if not normalized_value or normalized_value in PLACEHOLDERS:
                    return "BLOCKED", f"Record a concrete {dimension} verdict in the rubric."
            metrics_file = resolve_artifact_path(base, row["visual_metrics"])
            try:
                metrics = json.loads(metrics_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return "BLOCKED", "Record a parseable visual metrics report."
            if not isinstance(metrics, dict) or metrics.get("status") != "PASS":
                return "BLOCKED", "The visual metrics report must have status PASS."
        if check == REFINEMENT_CHECK:
            log_file = resolve_artifact_path(base, row["iteration_log"])
            try:
                log = json.loads(log_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return "BLOCKED", "Record a parseable iteration log."
            iterations = log.get("iterations") if isinstance(log, dict) else None
            if not isinstance(iterations, list) or len(iterations) < min_iterations:
                return "BLOCKED", f"Record at least {min_iterations} refinement iterations."
            for index, iteration in enumerate(iterations, 1):
                if not isinstance(iteration, dict):
                    return "BLOCKED", f"Record iteration {index} as an object."
                critique = iteration.get("critique")
                normalized_critique = (
                    re.sub(r"[\W_]+", "", critique.casefold())
                    if isinstance(critique, str) else ""
                )
                if not normalized_critique or normalized_critique in PLACEHOLDERS:
                    return "BLOCKED", f"Record a concrete critique for iteration {index}."
                for field in ("before", "after"):
                    value = iteration.get(field)
                    if not isinstance(value, str) or not resolve_artifact_path(base, value).is_file():
                        return "BLOCKED", f"Iteration {index} needs an existing {field} artifact."
        if check == INDEPENDENT_CHECK:
            if row.get("reviewer_role") != INDEPENDENT_REVIEWER_ROLE:
                return "BLOCKED", f"Record review by the {INDEPENDENT_REVIEWER_ROLE}."
            if row.get("reviewer_mode") not in {"human", "AI perspective"}:
                return "BLOCKED", "Identify the reviewer mode as human or AI perspective."
            verdict = row.get("verdict")
            if verdict not in INDEPENDENT_VERDICTS:
                return "BLOCKED", "Record the independent reviewer verdict as approve or reject."
            if row.get("reviewer_mode") != "human" and (
                    row.get("reviewer_family") == row.get("producer_family")):
                waiver = row.get("waiver_reason")
                normalized_waiver = (
                    re.sub(r"[\W_]+", "", waiver.casefold())
                    if isinstance(waiver, str) else ""
                )
                if not normalized_waiver or normalized_waiver in PLACEHOLDERS:
                    return "BLOCKED", ("Source the independent reviewer from a different model family, "
                                       "or record a concrete waiver reason.")
            if verdict == "reject" and status == "PASS":
                return "FAIL", ("The independent reviewer rejected the design; "
                                "revise, re-render, and re-review.")
        if check == "art-direction" and row.get("design_role") != ART_ROLE:
            return "BLOCKED", f"Assign the {ART_ROLE} perspective."
        if check == "aesthetic-review":
            if row.get("reviewer_role") != ART_ROLE:
                return "BLOCKED", f"Record review by the {ART_ROLE} perspective."
            if row.get("reviewer_mode") not in {"human", "AI perspective"}:
                return "BLOCKED", "Identify the reviewer mode as human or AI perspective."
    return status, evidence.strip()


def review(report, scopes, base, min_iterations):
    if not isinstance(report, dict) or not isinstance(report.get("checks"), dict):
        raise ValueError("expected a checks object")
    required = dict.fromkeys(check for scope in scopes for check in CHECKS[scope])
    results = {}
    for check in required:
        status, evidence = check_row(check, report["checks"].get(check), base,
                                     min_iterations)
        results[check] = {"status": status, "evidence": evidence}
    statuses = {row["status"] for row in results.values()}
    status = "FAIL" if "FAIL" in statuses else "BLOCKED" if statuses - {"PASS"} else "PASS"
    return {"status": status, "checks": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--scope", choices=CHECKS, action="append", required=True)
    parser.add_argument("--min-iterations", type=int, default=2,
                        help="minimum refinement rounds recorded in the iteration log")
    args = parser.parse_args()
    try:
        with args.report.open(encoding="utf-8") as stream:
            result = review(json.load(stream, object_pairs_hook=unique_keys), args.scope,
                            args.report.resolve().parent, args.min_iterations)
    except (OSError, ValueError, RecursionError) as error:
        result = {"status": "BLOCKED", "reason": str(error)}
    print(json.dumps(result))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
