"""Print a compact harness state summary for the recursive scene workflow."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_scene_tree as gate


def summarize(tree, brief, last_error):
    root, children, depths, limit = gate.validate(tree)
    reached = max(depths.values())
    lines = [f"depth: reached L{reached} of L{limit}"]
    nxt = gate.next_eligible(tree["nodes"], root, children, depths, limit)
    if nxt is None:
        lines.append("next parent: none (run --final)")
    else:
        planned = tree["nodes"][nxt].get("planned_children") or []
        lines.append(f"next parent: {nxt} planned={planned}")
    if brief:
        lines.append(f"first read: {brief.get('intended_first_read', '')}")
        lines.append("focal path: " + " -> ".join(brief.get("focal_path", [])))
        budget = brief.get("detail_density_budget", {})
        lines.append("density budget: hero={} supporting={} background={}".format(
            budget.get("hero"), budget.get("supporting"), budget.get("background")))
        lines.append(f"scale intent: {brief.get('scale_intent', '')}")
    if last_error:
        lines.append(f"last checker error: {last_error}")
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--last-error", default=None)
    args = parser.parse_args()
    tree = json.loads(args.tree.read_text(encoding="utf-8"))
    brief = None
    if args.brief is not None:
        brief = json.loads(args.brief.read_text(encoding="utf-8"))
    print("\n".join(summarize(tree, brief, args.last_error)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
