"""Compare externally observed task outcomes under matched conditions."""
import argparse
import json
from pathlib import Path

from check_delivery import fields, match, read, require


def observations(path, catalog):
    run = read(path)
    fields("run", run, "model seed suite")
    budget = run.get("budget")
    require(type(budget) is int and budget > 0, "Expected positive per-case token budget")
    cases = run.get("cases")
    require(isinstance(cases, dict), "Expected cases")
    match(catalog.keys(), cases.keys())
    passed, logs, tokens = set(), {}, 0
    base = path.resolve().parent
    for name, case in cases.items():
        fields(name, case, "evidence")
        count = case.get("tokens")
        require(type(count) is int and 0 < count <= budget, f"{name}: check token usage")
        tokens += count
        log = (base / case["evidence"]).resolve()
        require(log.is_relative_to(base) and log.is_file() and log.stat().st_size
                and not log.samefile(path), f"{name}: supply local run evidence")
        logs[name] = log
        checks = case.get("checks")
        require(isinstance(checks, dict), f"{name}: supply checks")
        match(set(catalog[name]["checks"]), checks.keys())
        for label, value in checks.items():
            require(type(value) is bool, f"{name}: expected a boolean for {label}")
            if value:
                passed.add(f"{name}/{label}")
    return run, passed, logs, tokens


def compare(before, after, catalog):
    old, left, previous, used = observations(before, catalog)
    new, right, current, spent = observations(after, catalog)
    for field in ("model", "seed", "budget"):
        require(old[field] == new[field], f"Match {field} across trials")
    require(old["suite"] != new["suite"], "Identify different suite revisions")
    require(all(not a.samefile(b) for a in current.values() for b in previous.values()),
            "Capture separate observations for both trials")
    lost, gained = sorted(left - right), sorted(right - left)
    status = "REGRESSION" if lost else "IMPROVED" if gained else "UNCHANGED"
    return dict(status=status, lost=lost, gained=gained, before=len(left), after=len(right),
                total=sum(len(case["checks"]) for case in catalog.values()),
                tokens_before=used, tokens_after=spent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", action="store_true")
    parser.add_argument("before", type=Path, nargs="?")
    parser.add_argument("after", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        catalog = read(Path(__file__).with_name("benchmark_cases.json"))
        if args.template:
            require(not args.before, "Use --template alone")
            cases = {key: dict(tokens=None, evidence="", checks=dict.fromkeys(case["checks"]))
                     for key, case in catalog.items()}
            result = dict(status="TEMPLATE", run=dict(model="", seed="", suite="", budget=None,
                                                      cases=cases))
        else:
            require(args.after, "Supply both run files")
            result = compare(args.before, args.after, catalog)
    except (ValueError, OSError, RuntimeError) as error:
        result = dict(status="BLOCKED", reason=str(error))
    print(json.dumps(result))
    return int(result["status"] in ("BLOCKED", "REGRESSION"))


if __name__ == "__main__":
    raise SystemExit(main())
