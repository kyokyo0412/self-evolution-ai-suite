"""Return one evidence-based next action. Only READY exits successfully."""
import argparse
from decimal import InvalidOperation
import hashlib
import json
from pathlib import Path
from xml.etree.ElementTree import ParseError

from check_delivery import check, concrete, read, require
from capture_run import check_baseline, check_run, locked
from focus import focus
from quality_gate import evaluate, outcomes, plan, verify


def action(step, **context):
    return dict(status="NEXT", step=step, **context)


def recovery(directory, build, failures, attempt):
    key = hashlib.sha256(json.dumps(failures).encode()).hexdigest()
    folder = directory / ".attempts" / key
    require(folder.resolve().is_relative_to(directory.resolve()), "Invalid history location")
    if attempt:
        folder.mkdir(parents=True, exist_ok=True)
        record = dict(build=build, failures=failures, attempt=attempt)
        target = folder / (hashlib.sha256(attempt.encode()).hexdigest() + ".json")
        try:
            with target.open("x", encoding="utf-8") as stream:
                json.dump(record, stream)
        except FileExistsError:
            require(read(target) == record, "Use a new attempt ID for this run")
    count = sum(1 for path in folder.glob("*.json") if path.is_file())
    steps = ["diagnose", "diagnose", "compare", "reassess", "isolate"]
    return action(steps[min(count, 4)], attempts=count, failures=failures[:5])


def preparation(directory, route):
    if route["delivery"]:
        req, design = directory / "requirements.json", directory / "design.json"
        if not req.exists():
            return action("requirements")
        check(argparse.Namespace(requirements=req, design=design if design.exists() else None,
                                 results=None), route["trace"])
        if not design.exists():
            return action("design")
    if "architecture" in route["scopes"]:
        decision = directory / "architecture.json"
        if not decision.exists():
            return action("architecture")
        evaluate(read(decision))
    red = directory / "red.xml"
    if not red.exists() or not (directory / "baseline_record.json").exists():
        return action("baseline", selectors=list(route["baselines"])[:5])
    check_baseline(directory, read(directory / "quality.json"))
    observed = outcomes(red, False)
    for name, baseline in route["baselines"].items():
        if observed.get(name) != ([] if baseline == "pass" else ["failure"]):
            return action("baseline", selector=name, expected=baseline)


def decide(directory, build, attempt):
    require(concrete(build), "Identify the current build")
    if not (directory / "quality.json").exists():
        return action("requirements", file="quality.json")
    contract = read(directory / "quality.json")
    route = plan(contract)
    if not (directory / "quality.lock.json").exists():
        if route["delivery"]:
            for stage in ("requirements", "design"):
                if not (directory / f"{stage}.json").exists():
                    return action(stage)
        return action("freeze")
    locked(directory, contract)
    pending = preparation(directory, route)
    if pending:
        return pending
    green = directory / "green.xml"
    if green.exists():
        run = directory / "run_record.json"
        if not run.exists() or read(run).get("build") != build:
            return action("capture", build=build)
        check_run(directory, contract, build, diagnostic=True)
        cases = outcomes(green, False)
        failures = [{"selector": name, "kind": tag}
                    for name, tags in sorted(cases.items())
                    for tag in sorted(set(tags) & {"failure", "error"})]
        if failures:
            return recovery(directory, build, failures, attempt)
        for name in route["baselines"]:
            if cases.get(name) != []:
                return action("execute", selector=name)
    if route["delivery"]:
        queue = focus(directory, build, route["trace"])
        if queue["status"] != "READY":
            return queue
    if not green.exists():
        return action("execute")
    review = directory / "engineering_review.json"
    if not review.exists() or read(review).get("build") != build:
        return action("review")
    if (route["scopes"] or (directory / "scene_plan.json").exists()) and not (directory / "review.json").exists():
        return action("design-review", scopes=route["scopes"])
    if route["coverage"] and not (directory / "coverage.json").exists():
        return action("coverage")
    verified = verify(directory, build, contract, route)
    return dict(status="READY", build=build, trace=verified["trace"],
                next="Inspect provenance and reconcile the user request")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--build", required=True)
    parser.add_argument("--attempt", help="Stable unique ID of an actual failed run")
    args = parser.parse_args()
    try:
        result = decide(args.directory, args.build, args.attempt)
    except (ValueError, OSError, RuntimeError, ParseError, InvalidOperation) as error:
        result = dict(status="BLOCKED", reason=str(error))
    print(json.dumps(result))
    return {"READY": 0, "NEXT": 2, "BLOCKED": 1}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
