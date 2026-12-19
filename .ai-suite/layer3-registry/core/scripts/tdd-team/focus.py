"""Resume one function from the current delivery record without mutating it."""
import argparse
import json
from pathlib import Path

from check_delivery import check, check_result, concrete, fields, read, require


def next_step(row, build):
    require(isinstance(row, dict), "Expected a result object")
    if row.get("build") != build:
        return "replay" if row else "implement"
    if row.get("status") == "FAIL":
        if "diagnosis" not in row:
            return "diagnose"
        diagnosis = row["diagnosis"]
        fields("diagnosis", diagnosis, "first alternative probe observation next_action")
        require(diagnosis["first"].strip().casefold() != diagnosis["alternative"].strip().casefold(),
                "Compare different explanations")
        return "repair"
    if row.get("status") != "PASS":
        return "replay"
    if "review" not in row:
        return "challenge"
    review = row["review"]
    fields("review", review, "fault check finding")
    if review.get("verdict") != "PASS":
        return "resolve-review"
    return None


def functions(node):
    if not node.get("children"):
        yield node
    for child in node.get("children", []):
        yield from functions(child)


def focus(directory, build, links=None):
    require(concrete(build), "Identify the current build")
    args = argparse.Namespace(requirements=directory / "requirements.json",
                              design=directory / "design.json", results=None, build=build)
    leaves = check(args, links)["leaves"]
    requirements = read(args.requirements)
    results = directory / "results.json"
    rows = read(results) if results.exists() else {}
    require(rows.keys() <= leaves.keys(), "Reconcile obsolete result IDs with the design")
    done, blocked = set(), []
    for key, root in read(args.design).items():
        for leaf in functions(root):
            name = leaf["id"]
            row = rows.get(name, {})
            step = next_step(row, build)
            deps = leaf.get("depends", [])
            require(isinstance(deps, list) and all(isinstance(dep, str) and dep in leaves for dep in deps),
                    f"{name}: invalid dependency list")
            if not done.issuperset(deps) or (row.get("build") == build and row.get("status") == "BLOCKED"):
                blocked.append(name)
                continue
            if step:
                return dict(status="NEXT", step=step, leaf=name, requirement=key,
                            selector=links[name]["test"] if links else None,
                            deferred=blocked,
                            owner=leaf["owner"], action=leaf["action"],
                            acceptance=requirements[key]["acceptance"],
                            counterexample=requirements[key]["counterexample"],
                            previous=row.get("observed"), previous_build=row.get("build"),
                            repair=row["diagnosis"]["next_action"] if step == "repair" else None)
            check_result(name, row, build, results.resolve().parent)
            done.add(name)
    require(not blocked, f"Resolve blockers or order prerequisites first: {blocked}")
    args.results = results
    delivery = check(args, links)
    return dict(status="READY", build=build, trace=delivery["trace"],
                next="Reconcile original scope and inspect actual runs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--build", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(focus(args.directory, args.build)))
    except (ValueError, OSError, RuntimeError) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
