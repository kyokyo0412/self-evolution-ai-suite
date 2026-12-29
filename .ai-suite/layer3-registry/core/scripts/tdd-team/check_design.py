"""Check that a design review records outcomes for the selected scopes."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import zlib


WORKFLOW = ("primary-flow", "recovery")
REQUIREMENTS = ("requirements", "domain")
CHECKS = {
    "rsd": ("art-direction", "aesthetic-review"),
    "task": ("task-record",),
    "requirements": REQUIREMENTS,
    "design": (*REQUIREMENTS, "design"),
    "ui": ("hierarchy", "responsive", "keyboard", *WORKFLOW,
           "visual-direction", "visual-refinement", "art-direction", "aesthetic-review"),
    "workflow": WORKFLOW,
    "interactive": (*WORKFLOW, "control-response"),
    "architecture": ("state-owner", "failure-boundary", "compatibility"),
    "sensory": ("art-direction", "aesthetic-review"),
}
DESIGN_EVIDENCE_FIELDS = {
    "requirements": ("goal", "constraints", "risk", "acceptance"),
    "domain": ("source", "rule", "standards", "counterexample"),
    "design": ("owner", "flow", "recovery", "decision", "review"),
    "task-record": ("change", "defect_evidence", "verification", "limits", "tier"),
    "control-response": ("action", "expected", "observed", "recovery"),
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
        for field in (*DESIGN_EVIDENCE_FIELDS.get(check, ()),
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


def finite(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def expectation(spec):
    if concrete(spec):
        return spec
    if (isinstance(spec, dict) and set(spec) == {"expected", "metric", "min", "max"}
            and concrete(spec["expected"]) and concrete(spec["metric"])
            and finite(spec["min"]) and finite(spec["max"]) and spec["min"] <= spec["max"]):
        return spec["expected"]
    raise ValueError("Plan a result label or a named metric with finite ordered bounds.")


def compare_control(spec, row):
    if row["expected"] != expectation(spec):
        return "BLOCKED", "Restore the original expected result."
    if row["observed"] != row["expected"]:
        return "FAIL", "Observed outcome differs from the planned label."
    baseline = row.get("no_input")
    if isinstance(spec, str):
        if not concrete(baseline):
            return "BLOCKED", "Record the no-input outcome label."
        unchanged = baseline.strip().casefold() == spec.strip().casefold()
    else:
        value = row.get("value")
        if row.get("metric") != spec["metric"] or not finite(value) or not finite(baseline):
            return "BLOCKED", "Record the planned metric and both finite measurements."
        if not spec["min"] <= value <= spec["max"]:
            return "FAIL", "Input measurement outside planned bounds."
        unchanged = spec["min"] <= baseline <= spec["max"]
    if unchanged:
        return "FAIL", "No-input run also satisfies the target. Use a discriminating start state."
    return "PASS", row["evidence"].strip()


def validate_plan(plan):
    if not isinstance(plan, dict) or not plan or not all(map(concrete, plan)):
        raise ValueError("Use a nonempty scene_plan.json mapping control IDs to expected results.")
    for spec in plan.values():
        expectation(spec)


def check_controls(plan, controls):
    validate_plan(plan)
    if not isinstance(controls, dict) or controls.keys() != plan.keys():
        raise ValueError("Record one controls row for every original scene_plan.json ID.")
    results = {}
    for key, spec in plan.items():
        row = controls[key]
        status, evidence = check_row("control-response", row)
        if status == "PASS":
            status, evidence = compare_control(spec, row)
        results[f"control/{key}"] = {"status": status, "evidence": evidence}
    return results


def review(report, scopes, plan=None):
    if not isinstance(report, dict) or not isinstance(report.get("checks"), dict):
        raise ValueError("expected a checks object")
    planning = set(scopes) <= {"requirements", "design", "task"}
    if planning and plan is not None:
        validate_plan(plan)
    if not planning and (plan is not None or "controls" in report or "control-response" in report["checks"]):
        scopes = [*scopes, "interactive"]
    if "interactive" in scopes and not {"ui", "sensory"}.intersection(scopes):
        raise ValueError("Include ui or sensory for an interactive scene.")
    required = dict.fromkeys(check for scope in scopes for check in CHECKS[scope])
    results = {}
    for check in required:
        status, evidence = check_row(check, report["checks"].get(check))
        results[check] = {"status": status, "evidence": evidence}
    if not planning and (plan is not None or "controls" in report):
        results.update(check_controls(plan, report.get("controls")))
    elif "interactive" in scopes:
        results["scene-plan"] = {"status": "BLOCKED", "evidence": "Supply the original scene_plan.json."}
    statuses = {row["status"] for row in results.values()}
    status = "FAIL" if "FAIL" in statuses else "BLOCKED" if statuses - {"PASS"} else "PASS"
    return {"status": status, "checks": results}


def capture(directory, name):
    path = (directory / name).resolve()
    if directory.resolve() not in path.parents or not path.is_file():
        raise ValueError(f"Expected a local scene capture: {name}")
    digest = hashlib.sha256()
    size = None
    with path.open("rb") as stream:
        if stream.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Expected PNG: {name}")
        while True:
            header = stream.read(8)
            length = int.from_bytes(header[:4], "big")
            kind = header[4:]
            if len(header) != 8 or length > 64 * 1024 * 1024:
                raise ValueError(f"Invalid PNG chunk: {name}")
            chunk = stream.read(length)
            if len(chunk) != length or stream.read(4) != zlib.crc32(kind + chunk).to_bytes(4, "big"):
                raise ValueError(f"Damaged PNG: {name}")
            if kind == b"IHDR" and length == 13:
                size = (int.from_bytes(chunk[:4], "big"), int.from_bytes(chunk[4:8], "big"))
            if kind == b"IDAT":
                digest.update(chunk)
            if kind == b"IEND":
                break
    if not size or not min(size) or digest.digest() == hashlib.sha256().digest():
        raise ValueError(f"Incomplete PNG: {name}")
    return size, digest.digest()


def scene_evidence(directory, brief, report):
    plan = directory / "art_plan.jsonl"
    if not plan.is_file() or not plan.stat().st_size:
        raise ValueError("Keep the checked art_plan.jsonl beside the review.")
    targets = brief.get("visual_targets")
    rows = report.get("visual_results")
    scene, prototypes = brief.get("scene"), brief.get("prototypes", {})
    if not isinstance(scene, dict) or not scene or not isinstance(prototypes, dict):
        raise ValueError("Supply scene IDs and a valid prototype map.")
    required = set(scene) | set(prototypes)
    if len(required) != len(scene) + len(prototypes):
        raise ValueError("Use distinct scene and prototype IDs.")
    if not isinstance(targets, dict) or not targets or not required.issubset(targets):
        raise ValueError("Plan visual_targets for every scene and prototype ID.")
    if not isinstance(rows, dict) or rows.keys() != targets.keys():
        raise ValueError("Supply visual_results for all planned targets.")
    art = report["checks"]["aesthetic-review"]
    if not concrete(report.get("grayscale")) or type(brief.get("moving_view")) is not bool:
        raise ValueError("Record grayscale hierarchy and declare moving_view.")
    directions = report.get("directions")
    if not isinstance(directions, list) or len(directions) != 2:
        raise ValueError("Supply two direction captures.")
    pair = [art["before_artifact"], art["artifact"]]
    ui = report["checks"].get("visual-refinement")
    if ui is not None and (not isinstance(ui, dict) or
                           [ui.get("before_render"), ui.get("after_render")] != pair):
        raise ValueError("Match UI and art review captures.")
    pairs = [directions, pair]
    if brief["moving_view"]:
        if not concrete(report.get("view_observation")):
            raise ValueError("Describe what changed in the second view.")
        pairs.append([pair[1], report.get("second_view")])
    captures = {}
    for left, right in pairs:
        for name in (left, right):
            if not concrete(name):
                raise ValueError("Invalid scene capture name.")
            if name not in captures:
                captures[name] = capture(directory, name)
        a, b = captures[left], captures[right]
        if a[0] != b[0] or a[1] == b[1]:
            raise ValueError("Compare different images at the same dimensions.")
    width, height = captures[pair[1]][0]
    failures = []
    for key, spec in targets.items():
        row = rows[key]
        if not isinstance(row, dict) or not all(concrete(row.get(k)) for k in
                                                 ("implementation", "observed", "evidence")):
            raise ValueError(f"{key}: missing implementation or observation.")
        box = row.get("crop")
        if not (isinstance(box, list) and len(box) == 4 and all(type(n) is int for n in box)
                and 0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height
                and (key not in prototypes or box != [0, 0, width, height])):
            raise ValueError(f"{key}: invalid final capture crop.")
        expected = expectation(spec)
        if isinstance(spec, dict):
            if row.get("metric") != spec["metric"] or not finite(row.get("value")):
                raise ValueError(f"{key}: missing measurement.")
            if not spec["min"] <= row["value"] <= spec["max"]:
                failures.append(key)
        elif row["observed"] != expected:
            failures.append(key)
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--scope", choices=CHECKS, action="append", required=True)
    args = parser.parse_args()
    try:
        plan_path = args.report.with_name("scene_plan.json")
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        except FileNotFoundError:
            plan = None
        else:
            if plan is None:
                raise ValueError("Expected a scene plan object.")
        with args.report.open(encoding="utf-8") as stream:
            report = json.load(stream, object_pairs_hook=unique_keys)
        result = review(report, args.scope, plan)
        brief_path = args.report.with_name("art_brief.json")
        if result["status"] == "PASS" and {"ui", "sensory", "rsd"}.intersection(args.scope) and (
                brief_path.exists() or "rsd" in args.scope or "visual_results" in report):
            brief = json.loads(brief_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            if not isinstance(brief, dict):
                raise ValueError("Invalid art brief.")
            if "scene" in brief or "rsd" in args.scope or "visual_results" in report:
                failed = scene_evidence(args.report.parent, brief, report)
                if failed:
                    result.update(status="FAIL", reason=f"Visual mismatch: {failed}")
    except (OSError, ValueError, RecursionError) as error:
        result = {"status": "BLOCKED", "reason": str(error)}
    print(json.dumps(result))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
