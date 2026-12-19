"""Check feasibility, then compare options in the declared priority order."""
import argparse
import json
from pathlib import Path

from check_delivery import concrete, fields, match, read, require


def criteria(record, key):
    names = record.get(key)
    require(isinstance(names, list) and names and all(map(concrete, names))
            and len(set(names)) == len(names), f"Declare unique {key}")
    return names


def evaluate(record):
    required = criteria(record, "required")
    priorities = criteria(record, "priorities")
    options = record.get("options")
    require(isinstance(options, dict) and len(options) >= 2 and all(map(concrete, options)),
            "Compare at least two named alternatives")
    eligible, rejected = {}, {}
    for name, row in options.items():
        fields(name, row, "evidence risk mitigation")
        constraints, scores = row.get("constraints"), row.get("scores")
        require(isinstance(constraints, dict) and isinstance(scores, dict), f"Complete {name}")
        match(set(required), constraints.keys())
        match(set(priorities), scores.keys())
        require(all(type(x) is bool for x in constraints.values()), "Use boolean constraints")
        require(all(type(x) is int and 1 <= x <= 5 for x in scores.values()), "Use scores 1 to 5")
        failed = [key for key in required if not constraints[key]]
        if failed:
            rejected[name] = failed
        else:
            eligible[name] = tuple(scores[key] for key in priorities)
    require(eligible, f"No feasible option: {rejected}")
    best = max(eligible.values())
    leaders = [name for name, score in eligible.items() if score == best]
    fields("decision", record, "selected reason reconsider")
    require(record["selected"] in leaders, f"Reconcile selection with {leaders}, rejected {rejected}")
    return dict(status="PASS", eligible=list(eligible), rejected=rejected, leaders=leaders,
                selected=record["selected"], reconsider=record["reconsider"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decision", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(read(args.decision))))
    except (OSError, ValueError, RuntimeError) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
