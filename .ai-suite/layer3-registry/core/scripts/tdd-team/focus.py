"""Resume one function from the current delivery record without mutating it."""
import argparse
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path

from check_delivery import PRIORITIES, check_result, concrete, fields, load_design, read, record_trace, require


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


def available_tasks(tasks):
    graph = TopologicalSorter()
    for name, (_, leaf) in tasks.items():
        deps = leaf.get("depends", [])
        require(isinstance(deps, list) and all(isinstance(dep, str) and dep in tasks for dep in deps),
                f"{name}: invalid dependency list")
        graph.add(name, *deps)
    cycle = None
    try:
        graph.prepare()
    except CycleError as error:
        cycle = error.args[1]
    order = []
    while graph.is_active():
        ready = graph.get_ready()
        order.extend(ready)
        graph.done(*ready)
    # Promote prerequisites first. A stable sort preserves dependency order within each rank.
    rank = {name: PRIORITIES.index(tasks[name][1].get("priority", "core")) for name in order}
    for name in reversed(order):
        for dep in tasks[name][1].get("depends", []):
            rank[dep] = min(rank[dep], rank[name])
    yield from sorted(order, key=rank.get)
    require(not cycle, f"Resolve circular prerequisites: {cycle}")


def focus(directory, build, links=None):
    require(concrete(build), "Identify the current build")
    args = argparse.Namespace(requirements=directory / "requirements.json",
                              design=directory / "design.json", results=None, build=build)
    requirements, design, leaves = load_design(args, links)
    results = directory / "results.json"
    rows = read(results) if results.exists() else {}
    require(rows.keys() <= leaves.keys(), "Reconcile obsolete result IDs with the design")
    done, blocked = set(), []
    trace, observations = {}, set()
    base = results.resolve().parent
    tasks = {leaf["id"]: (key, leaf) for key, root in design.items()
             for leaf in functions(root)}
    for name in available_tasks(tasks):
        key, leaf = tasks[name]
        deps = leaf.get("depends", [])
        row = rows.get(name, {})
        step = next_step(row, build)
        if not done.issuperset(deps) or (row.get("build") == build and row.get("status") == "BLOCKED"):
            blocked.append(name)
            continue
        if step:
            return dict(status="NEXT", step=step, leaf=name, requirement=key,
                        selector=links[name]["test"] if links else None,
                        deferred=blocked,
                        owner=leaf["owner"], action=leaf["action"],
                        actor=requirements[key]["actor"], goal=requirements[key]["goal"],
                        resolution=requirements[key]["resolution"],
                        acceptance=requirements[key]["acceptance"],
                        counterexample=requirements[key]["counterexample"],
                        previous=row.get("observed"), previous_build=row.get("build"),
                        repair=row["diagnosis"]["next_action"] if step == "repair" else None)
        check_result(name, row, build, base)
        record_trace(name, row, links, trace, observations)
        done.add(name)
    require(not blocked, f"Resolve blocked prerequisites: {blocked}")
    return dict(status="READY", build=build, trace=trace,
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
