"""Check requirements, then design, then build-specific delivery evidence."""
import argparse
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def read(path):
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(isinstance(obj, dict) and obj, f"{path}: expected a nonempty object")
    return obj


def concrete(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        "", "todo", "tbd", "pass", "unknown", "unresolved", "n/a", "none", "blocked"}


def fields(key, row, names):
    require(isinstance(row, dict), f"{key}: expected an object")
    for name in names.split():
        require(concrete(row.get(name)), f"{key}: supply {name}")


def match(expected, actual):
    require(expected == actual,
            f"Missing IDs {sorted(expected - actual)}, unexpected IDs {sorted(actual - expected)}")


def decompose(key, node, seen, leaves):
    fields(key, node, "id owner action")
    name = node["id"]
    require(name not in seen, f"{key}: repeated function ID {name}")
    seen.add(name)
    children = node.get("children", [])
    require(isinstance(children, list), f"{name}: expected a children list")
    if not children:
        leaves[name] = key
    for child in children:
        decompose(key, child, seen, leaves)


def check_results(args, leaves, links):
    require(concrete(args.build), "Supply --build for final results")
    results = read(args.results)
    match(leaves.keys(), results.keys())
    base = args.results.resolve().parent
    trace, observations = {}, set()
    for name, row in results.items():
        check_result(name, row, args.build, base)
        if links is not None:
            require(row.get("selector") == links[name]["test"],
                    f"{name}: supply the planned selector {links[name]['test']}")
            observation = (row["selector"], " ".join(row["observed"].casefold().split()))
            require(observation not in observations, f"{name}: record a distinct observation")
            observations.add(observation)
            trace[name] = dict(links[name], implementation=row["implementation"],
                               evidence=row["evidence"], observed=row["observed"], test_file=row["test"])
    return trace


def check_result(name, row, build, base):
    fields(name, row, "implementation test evidence observed")
    require(row.get("status") == "PASS" and row.get("build") == build,
            f"{name}: run the check successfully on {build}")
    for field in ("implementation", "test", "evidence"):
        path = Path(row[field])
        target = (base / path).resolve()
        require(not path.is_absolute() and target.is_relative_to(base)
                and target.is_file() and target.stat().st_size,
                f"{name}: missing or invalid {field} file")
    log = base / row["evidence"]
    require(not any(log.samefile(base / row[key]) for key in ("implementation", "test")),
            f"{name}: provide a separate run artifact")


def check(args, links=None):
    requirements = read(args.requirements)
    for key, row in requirements.items():
        require(concrete(key), "Supply a requirement ID")
        fields(key, row, "source actor goal acceptance counterexample resolution")
        require(row.get("kind") in ("explicit", "implicit", "derived"),
                f"{key}: classify the required outcome or move it to optional ideas")
    if not args.design:
        return {"stage": "requirements", "next": "Simulate each design"}
    design = read(args.design)
    match(requirements.keys(), design.keys())
    seen, leaves = set(), {}
    for key, node in design.items():
        fields(key, node, "start input success failure recovery")
        decompose(key, node, seen, leaves)
    if links is not None:
        match(leaves.keys(), links.keys())
        for name, key in leaves.items():
            link = links[name]
            require(link["requirement"] == key and link["acceptance"] == requirements[key]["acceptance"],
                    f"{name}: reconcile {key} and its acceptance with the frozen plan")
    if not args.results:
        return {"stage": "design", "leaves": leaves, "next": "Write failing behavior tests"}
    trace = check_results(args, leaves, links)
    return {"stage": "delivery", "build": args.build, "leaves": leaves, "trace": trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirements", type=Path)
    parser.add_argument("design", type=Path, nargs="?")
    parser.add_argument("results", type=Path, nargs="?")
    parser.add_argument("--build")
    args = parser.parse_args()
    try:
        require(not args.build or args.results, "--build requires results")
        result = check(args)
    except (ValueError, OSError, RuntimeError) as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error)}))
        return 1
    print(json.dumps({"status": "PASS", **result}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
