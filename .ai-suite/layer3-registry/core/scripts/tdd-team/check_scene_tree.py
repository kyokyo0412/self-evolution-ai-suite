"""Check a proposed one-parent expansion of a reviewed scene tree."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key: {key}")
        result[key] = value
    return result


def valid_style(style):
    if not isinstance(style, dict):
        return False
    light, palette = style.get("light_vector"), style.get("palette")
    return (isinstance(light, list) and len(light) == 3
            and all(type(axis) in (float, int) and -1 <= axis <= 1 for axis in light)
            and any(light) and isinstance(palette, list) and bool(palette)
            and all(isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color)
                    for color in palette))


def validate_node(name, node, style):
    require(name.strip() and isinstance(node, dict) and "parent" in node,
            "each node needs an ID, an object, and a parent field")
    size = node.get("size")
    require(isinstance(size, list) and len(size) == 2
            and all(type(pixels) is int and pixels > 0 for pixels in size),
            f"{name}: size must be two positive integer pixel dimensions")
    position = node.get("position")
    require(isinstance(position, list) and len(position) == 2
            and all(type(pixels) is int for pixels in position),
            f"{name}: position must be two integer canvas coordinates")
    require(node.get("priority") in ("hero", "supporting"), f"{name}: invalid priority")
    require(type(node.get("atomic")) is bool, f"{name}: atomic must be a boolean")
    require(valid_style(node.get("style")) and node["style"] == style,
            f"{name}: inherit global_style exactly")


def terminal(node, depth, limit):
    cap = min(limit, 2) if node["priority"] == "supporting" else limit
    return depth >= cap or node["atomic"] or min(node["size"]) < 24


def topology(nodes):
    children = {name: [] for name in nodes}
    roots = []
    for name, node in nodes.items():
        parent = node["parent"]
        if parent is None:
            roots.append(name)
        else:
            require(isinstance(parent, str) and parent in nodes, f"{name}: invalid parent")
            children[parent].append(name)
    require(len(roots) == 1, "expected exactly one root")
    root, = roots
    require(nodes[root]["priority"] == "hero", "root priority must be hero")
    depths = {root: 0}
    pending = [root]
    for name in pending:
        for child in children[name]:
            depths[child] = depths[name] + 1
            pending.append(child)
    require(len(depths) == len(nodes), "every node must connect to the root")
    return root, children, depths


def validate(tree):
    require(isinstance(tree, dict), "expected a scene tree object")
    style = tree.get("global_style")
    require(valid_style(style), "invalid global_style light vector or palette")
    limit = tree.get("max_depth", 3)
    require(type(limit) is int and limit >= 1, "max_depth must be a positive integer")
    nodes = tree.get("nodes")
    require(isinstance(nodes, dict) and nodes, "expected nodes with one root")
    for name, node in nodes.items():
        validate_node(name, node, style)
    root, children, depths = topology(nodes)
    for name, node in nodes.items():
        require(not children[name] or not terminal(node, depths[name], limit),
                f"{name}: terminal node cannot have children")
        parent = node["parent"]
        require(parent is None or nodes[parent]["priority"] == "hero"
                or node["priority"] == "supporting", f"{name}: cannot promote a supporting branch")
    return root, children, depths, limit


def next_parent(nodes, root, children, depths, limit):
    pending = [root]
    supporting = None
    while pending:
        name = pending.pop()
        if children[name]:
            order = sorted(children[name], key=lambda child: (nodes[child]["priority"], child))
            pending.extend(reversed(order))
        elif not terminal(nodes[name], depths[name], limit):
            if nodes[name]["priority"] == "hero":
                return name
            if supporting is None:
                supporting = name
    return supporting


def require_review(name, node, directory):
    review = node.get("review")
    require(isinstance(review, str) and bool(review.strip()), f"{name}: missing render review")
    path = Path(review)
    capture = (directory / path).resolve()
    require(not path.is_absolute() and capture.is_relative_to(directory)
            and capture.is_file() and capture.stat().st_size > 0,
            f"{name}: review must reference a nonempty local capture")
    return capture


class ScenePending(ValueError):
    """The controller can continue this art pass without new user input."""


def finish(path):
    if not path.exists():
        raise ScenePending("Create scene_tree.json and render the L0 stage")
    tree = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    root, children, depths, limit = validate(tree)
    nodes = tree["nodes"]
    pending = next_parent(nodes, root, children, depths, limit)
    if pending and nodes[pending]["priority"] == "hero":
        raise ScenePending(f"Expand {pending} by one layer after render review")
    captures = {name: require_review(name, node, path.parent.resolve())
                for name, node in nodes.items()}
    heroes = [name for name in nodes if depths[name] >= 2
              and nodes[name]["priority"] == "hero" and not children[name]]
    require(heroes, "Refine a hero beyond the whole-frame graybox")
    hashes = {}
    for name in heroes:
        region = name
        while depths[region] > 1:
            region = nodes[region]["parent"]
        for file in (captures[region], captures[name]):
            if file not in hashes:
                with file.open("rb") as stream:
                    digest = hashlib.sha256()
                    for block in iter(lambda: stream.read(65536), b""):
                        digest.update(block)
                    hashes[file] = digest.digest()
        require(hashes[captures[region]] != hashes[captures[name]],
                f"{name}: supply distinct graybox and refined captures")
    return "Reviewed hero branches complete. Resume engineering and verify the final output."


def check_expansion(before, proposal, directory):
    root, children, depths, limit = validate(before)
    validate(proposal)
    require({k: v for k, v in before.items() if k != "nodes"}
            == {k: v for k, v in proposal.items() if k != "nodes"},
            "preserve existing scene settings")
    old, new = before["nodes"], proposal["nodes"]
    require(all(new.get(name) == node for name, node in old.items()), "preserve existing nodes")
    added = new.keys() - old.keys()
    require(added, "propose at least one new child")
    parents = {new[name]["parent"] for name in added}
    require(len(parents) == 1 and next(iter(parents)) in old, "expand one parent by one layer")
    parent, = parents
    expected = next_parent(old, root, children, depths, limit)
    require(parent == expected, f"expand {expected} next in priority order")
    for name in dict.fromkeys([*children[root], parent]):
        require_review(name, old[name], directory)
    require(all("review" not in new[name] for name in added), "review each new child after rendering")
    return parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("proposal", type=Path, nargs="?")
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()
    try:
        require(args.finish == (args.proposal is None), "Supply a proposal or --finish")
        if args.finish:
            reason = finish(args.previous)
        else:
            before, proposal = (json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
                                for path in (args.previous, args.proposal))
            parent = check_expansion(before, proposal, args.previous.parent.resolve())
            reason = f"Expand {parent} by one layer."
    except (OSError, ValueError, RecursionError, RuntimeError) as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error)}))
        return 1
    print(json.dumps({"status": "PASS", "reason": reason}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
