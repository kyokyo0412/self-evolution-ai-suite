"""Return one evidence-based next action. Only READY exits successfully."""
import argparse
from decimal import InvalidOperation
import hashlib
import json
from pathlib import Path
from xml.etree.ElementTree import ParseError

from check_delivery import check, concrete, read, require
from check_scene_tree import ScenePending
from capture_run import check_baseline, check_run, locked
from focus import focus
from quality_gate import evaluate, outcomes, pending_reviews, plan, verify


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


def delivery_step(directory, route):
    if route["delivery"]:
        req, design = directory / "requirements.json", directory / "design.json"
        if not req.exists():
            return action("requirements")
        check(argparse.Namespace(requirements=req, design=design if design.exists() else None,
                                 results=None), route["trace"])
        if not design.exists():
            return action("design")
        if route["trace"] is None:
            return action("trace", file="quality.json", selectors=route["tests"])


def preparation(directory, route, identity):
    if "architecture" in route["scopes"]:
        decision = directory / "architecture.json"
        if not decision.exists():
            return action("architecture")
        evaluate(read(decision))
    if "interactive" in route["scopes"] and not (directory / "scene_plan.json").exists():
        return action("controls", file="scene_plan.json")
    if identity is None:
        return action("freeze")
    red = directory / "red.xml"
    if not red.exists() or not (directory / "baseline_record.json").exists():
        return action("baseline", selectors=list(route["baselines"])[:5])
    check_baseline(directory, identity)
    observed = outcomes(red, False)
    for name, baseline in route["baselines"].items():
        if observed.get(name) != ([] if baseline == "pass" else ["failure"]):
            return action("baseline", selector=name, expected=baseline)


def decide(directory, build, attempt):
    require(concrete(build), "Identify the current build")
    if not (directory / "quality.json").exists():
        return action("requirements", file="quality.json")
    contract = read(directory / "quality.json")
    drafting = not (directory / "quality.lock.json").exists()
    route = plan(contract, drafting=drafting)
    identity = None if drafting else locked(directory, contract)
    pending = delivery_step(directory, route)
    if pending:
        return pending
    pending = preparation(directory, route, identity)
    if pending:
        return pending
    green = directory / "green.xml"
    run = directory / "run_record.json"
    if green.exists() or run.exists():
        if not run.exists() or read(run).get("build") != build:
            return action("capture", build=build)
        exit_code = check_run(directory, contract, build, identity, diagnostic=True)
        cases = outcomes(green, False) if green.exists() else {}
        failures = [{"selector": name, "kind": tag}
                    for name, tags in sorted(cases.items())
                    for tag in sorted(set(tags) & {"failure", "error"})]
        if exit_code and not failures:
            failures.append(dict(selector="runner", kind=f"exit {exit_code}"))
        if failures:
            return recovery(directory, build, failures, attempt)
        for name in route["baselines"]:
            if cases.get(name) != []:
                return action("execute", selector=name)
    queue = None
    if route["delivery"]:
        queue = focus(directory, build, route["trace"])
        if queue["status"] != "READY":
            return queue
    if not green.exists():
        return action("execute")
    return final_review(directory, build, contract, route, queue)


def final_review(directory, build, contract, route, queue):
    review = directory / "engineering_review.json"
    record = read(review) if review.exists() else {}
    if record.get("build") != build:
        return action("review", pending=route["reviews"])
    pending = pending_reviews(record, route)
    if pending or record.get("verdict") != "PASS":
        return action("review", pending=pending, finding=record.get("finding"))
    visual = any((directory / name).exists() for name in ("scene_plan.json", "scene_tree.json"))
    if (route["scopes"] or visual) and not (directory / "review.json").exists():
        return action("design-review", scopes=route["scopes"])
    if route["coverage"] and not (directory / "coverage.json").exists():
        return action("coverage")
    verified = verify(directory, build, contract, route, queue=queue)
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
    except ScenePending as error:
        result = action("scene-design", reason=str(error))
    except (ValueError, OSError, RuntimeError, ParseError, InvalidOperation) as error:
        result = dict(status="BLOCKED", reason=str(error))
    print(json.dumps(result))
    return {"READY": 0, "NEXT": 2, "BLOCKED": 1}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
