"""Plan and verify a software change against its original engineering contract."""
import argparse
from decimal import InvalidOperation
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from architecture import evaluate
from capture_run import check_run, locked, snapshot
from check_coverage import measure
from check_delivery import check, concrete, fields, read, require
from check_design import CHECKS, review, validate_controls
from focus import focus


def delivery_links(contract, required, baselines):
    if not required and "trace" not in contract:
        return None
    links = contract.get("trace")
    require(isinstance(links, dict) and links, "Map each design leaf in quality.json trace")
    for name, link in links.items():
        require(concrete(name), "Supply a design leaf ID")
        fields(name, link, "requirement acceptance test")
        require(link["test"] in baselines, f"{name}: choose a planned invariant selector")
    if contract["task"] != "refactor":
        require(any(baselines[link["test"]] == "failure" for link in links.values()),
                "Link a changed outcome to a failing baseline in the delivery trace")
    return links


def plan(contract, *, drafting=False):
    task = contract.get("task")
    risks = contract.get("risks")
    require(task in ("fix", "feature", "refactor"), "Select fix, feature or refactor")
    reviews = contract.get("reviews", [])
    require(isinstance(reviews, list) and all(map(concrete, reviews))
            and len(set(reviews)) == len(reviews), "Declare unique review perspectives")
    allowed = set(CHECKS) | {"persistence", "concurrency", "multi-part"}
    require(isinstance(risks, list) and all(isinstance(r, str) and r in allowed for r in risks),
            "Declare supported risks")
    scopes = set(risks).intersection(CHECKS)
    if "interactive" in scopes and "ui" not in scopes:
        scopes.add("sensory")
    rules = contract.get("invariants")
    require(isinstance(rules, dict) and rules, "Define at least one invariant")
    defaults = "pass" if task == "refactor" else "failure"
    baselines = {}
    for key, rule in rules.items():
        fields(key, rule, "statement test")
        expected = rule.get("baseline", defaults)
        require(expected in ("pass", "failure"), f"{key}: select pass or failure")
        require(rule["test"] not in baselines, f"{key}: use a distinct test selector")
        baselines[rule["test"]] = expected
    require(defaults in baselines.values(), f"Include a {defaults} baseline for {task}")
    skills = ["tdd-team"]
    if task == "fix":
        skills.append("general-debug")
    strategies = {"persistence": "restart-and-retry", "concurrency": "controlled-interleaving",
                  "multi-part": "integration", "interactive": "input-versus-autoplay",
                  "ui": "user-journey", "workflow": "recovery", "architecture": "lost-acknowledgement",
                  "sensory": "artifact-comparison", "scene": "recursive-scene-design"}
    techniques = ["differential" if task == "refactor" else "counterexample"]
    techniques.extend(strategies[risk] for risk in sorted(set(risks)))
    delivery = bool(set(risks) - set(CHECKS)) or task == "feature" or "trace" in contract
    links = delivery_links(contract, delivery and not drafting, baselines)
    return dict(status="PLAN", skills=skills, scopes=sorted(scopes), techniques=techniques,
                delivery=delivery, trace=links, reviews=reviews,
                tests={key: rule["test"] for key, rule in rules.items()},
                coverage="coverage" in contract, baselines=baselines,
                next="Capture baseline" if task == "refactor" else "Reproduce counterexamples")


def outcomes(path, final):
    root = ET.parse(path).getroot()
    require(root.tag in ("testsuites", "testsuite"), f"Expected JUnit XML in {path}")
    results = {}
    for case in root.iter("testcase"):
        name = ".".join(filter(None, [case.get("classname"), case.get("name")]))
        require(name and name not in results, f"Missing or duplicate selector {name}")
        results[name] = [item.tag for item in case if item.tag in ("failure", "error", "skipped")]
        status = case.get("status", "run").strip().lower()
        if status in ("failed", "failure") and results[name] == ["failure"]:
            continue
        if status in ("failed", "failure", "error", "errors"):
            require(not final, f"Resolve reported failure for {name}")
            results[name].append("error")
            continue
        if status not in ("run", "passed", "success", "completed"):
            results[name].append("unconfirmed")
    if final:
        require(root.find(".//failure") is None and root.find(".//error") is None,
                "Resolve failing tests in green.xml")
        for suite in [root, *root.iter("testsuite")]:
            require(all(int(suite.get(k, "0")) == 0 for k in ("errors", "failures")),
                    "Resolve reported suite failures")
    return results


def pending_reviews(record, route):
    rows = record.get("perspectives", {})
    require(isinstance(rows, dict), "Supply review perspectives by name")
    pending = []
    for name in dict.fromkeys([*route["reviews"], *rows]):
        row = rows.get(name)
        if (not isinstance(row, dict) or row.get("verdict") != "PASS"
                or not concrete(row.get("finding")) or not concrete(row.get("evidence"))):
            pending.append(name)
    return pending


def verify(directory, build, contract, route, *, queue=None):
    identity = locked(directory, contract)
    check_run(directory, contract, build, identity)
    if "architecture" in route["scopes"]:
        route["decision"] = evaluate(read(directory / "architecture.json"))
    fields("build", {"id": build}, "id")
    record = read(directory / "engineering_review.json")
    pending = pending_reviews(record, route)
    require(not pending, f"Resolve review perspectives {pending}")
    fields("review", record, "finding")
    require(record.get("build") == build and record.get("verdict") == "PASS",
            "Review the current build and resolve findings")
    baseline = outcomes(directory / "red.xml", False)
    final = outcomes(directory / "green.xml", True)
    for name, state in route["baselines"].items():
        expected = [] if state == "pass" else ["failure"]
        require(baseline.get(name) == expected, f"Check baseline assertion for {name}")
        require(final.get(name) == [], f"Run {name} successfully on the final build")
    if route["delivery"]:
        if queue is None:
            queue = focus(directory, build, route["trace"])
        require(queue["status"] == "READY", f"Resume delivery: {queue}")
        route["trace"] = queue["trace"]
    scene = directory / "scene_plan.json"
    if (route["scopes"] or scene.exists() or (directory / "scene_tree.json").exists()
            or (directory / "review.json").exists()):
        report = read(directory / "review.json")
        require(report.get("build", build) == build, "Refresh design review for the current build")
        design = review(report, route["scopes"], read(scene) if scene.exists() else None, directory)
        pending = [key for key, row in design["checks"].items() if row["status"] != "PASS"]
        require(not pending, f"Resolve design checks {pending}")
    if route["coverage"]:
        coverage = contract["coverage"]
        files = coverage.get("files") if isinstance(coverage, dict) else None
        require(isinstance(files, list) and files and all(map(concrete, files)), "Select coverage files")
        result = measure(directory / "coverage.json", set(files), str(coverage.get("above")))
        require(result["status"] == "PASS", f"Coverage below target: {result}")
        route["coverage"] = result
    return dict(route, status="PASS", build=build, next="Inspect observations against original scope")


def validate_design(directory, route):
    if "architecture" in route["scopes"]:
        evaluate(read(directory / "architecture.json"))
    if "interactive" in route["scopes"] or (directory / "scene_plan.json").exists():
        validate_controls(read(directory / "scene_plan.json"))
    if route["delivery"]:
        check(argparse.Namespace(requirements=directory / "requirements.json",
                                 design=directory / "design.json", results=None), route["trace"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--build")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    try:
        contract = read(args.directory / "quality.json")
        route = plan(contract)
        if args.freeze:
            validate_design(args.directory, route)
            frozen = snapshot(args.directory, contract)
            with (args.directory / "quality.lock.json").open("x", encoding="utf-8") as stream:
                json.dump(frozen, stream, indent=2)
            result = dict(route, status="FROZEN")
        else:
            result = route if args.plan else verify(args.directory, args.build, contract, route)
    except (OSError, ValueError, RuntimeError, ET.ParseError, InvalidOperation) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
