"""Review streamed art plans and support earlier scene tree formats."""
import argparse
from contextlib import closing
import sqlite3
import json
from pathlib import Path
import re


DEFAULT_DEPTH = 4
DEFAULT_MIN_PIXELS = 8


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
    require(type(node.get("interactive", False)) is bool, f"{name}: invalid interactive flag")
    if node.get("interactive") or "hit_size" in node:
        hit = node.get("hit_size", size)
        require(isinstance(hit, list) and len(hit) == 2
                and all(type(v) is int and v >= 24 for v in hit),
                f"{name}: interactive hit area must be at least 24 by 24 pixels")
    position = node.get("position")
    require(isinstance(position, list) and len(position) == 2
            and all(type(pixels) is int for pixels in position),
            f"{name}: position must be two integer canvas coordinates")
    require(node.get("priority") in ("hero", "supporting"), f"{name}: invalid priority")
    require(type(node.get("atomic")) is bool, f"{name}: atomic must be a boolean")
    require(valid_style(node.get("style")) and node["style"] == style,
            f"{name}: inherit global_style exactly")


def pixel_threshold(tree):
    value = tree.get("min_pixels", DEFAULT_MIN_PIXELS)
    require(type(value) is int and value > 0, "min_pixels must be a positive integer")
    return value


def terminal(node, depth, limit, threshold):
    return depth >= limit or node["atomic"] or min(node["size"]) < threshold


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
    threshold = pixel_threshold(tree)
    limit = tree.get("max_depth", DEFAULT_DEPTH)
    require(type(limit) is int and limit >= 1, "max_depth must be a positive integer")
    nodes = tree.get("nodes")
    require(isinstance(nodes, dict) and nodes, "expected nodes with one root")
    for name, node in nodes.items():
        validate_node(name, node, style)
    root, children, depths = topology(nodes)
    for name, node in nodes.items():
        if "planned_children" in node:
            planned = node["planned_children"]
            require(isinstance(planned, list) and planned
                    and all(isinstance(key, str) and key.strip() for key in planned)
                    and len(set(planned)) == len(planned)
                    and not terminal(node, depths[name], limit, threshold),
                    f"{name}: planned_children needs unique IDs on an expandable node")
            if children[name]:
                missing = set(planned) - set(children[name])
                require(not missing, f"{name}: missing planned children {sorted(missing)}")
        require(not children[name] or not terminal(node, depths[name], limit, threshold),
                f"{name}: terminal node cannot have children")
        parent = node["parent"]
        require(parent is None or nodes[parent]["priority"] == "hero"
                or node["priority"] == "supporting", f"{name}: cannot promote a supporting branch")
    return root, children, depths, limit


def next_parent(nodes, root, children, depths, limit, threshold):
    pending = [root]
    supporting = None
    while pending:
        name = pending.pop()
        if children[name]:
            order = sorted(children[name], key=lambda child: (nodes[child]["priority"], child))
            pending.extend(reversed(order))
        elif not terminal(nodes[name], depths[name], limit, threshold):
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
    expected = next_parent(old, root, children, depths, limit, pixel_threshold(before))
    require(parent == expected, f"expand {expected} next in priority order")
    for name in dict.fromkeys([*children[root], parent]):
        require_review(name, old[name], directory)
    require(all("review" not in new[name] for name in added), "review each new child after rendering")
    return parent


def check_completion(tree, directory, requested):
    root, children, depths, limit = validate(tree)
    require(limit == requested, f"max_depth must match requested L{requested}")
    reached = max(depths.values())
    require(reached == limit, f"Reached L{reached}, short of L{limit}")
    pending = next_parent(tree["nodes"], root, children, depths, limit, pixel_threshold(tree))
    require(pending is None, f"expand {pending} before completion")
    for name, node in tree["nodes"].items():
        if depths[name] <= 2 and children[name]:
            require("planned_children" in node, f"{name}: missing planned_children")
        require_review(name, node, directory)
    return f"Reached L{reached} with all branches reviewed."


def load_tree(path, min_pixels=None):
    tree = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if min_pixels is not None and isinstance(tree, dict):
        tree.setdefault("min_pixels", min_pixels)
        require(pixel_threshold(tree) == min_pixels, "min_pixels differs from the brief")
    return tree


def bounds(node):
    x, y = node["position"]
    w, h = node["size"]
    return x, y, x + w, y + h


def spatial_relation(kind, source, target):
    x, y, r, b = bounds(source)
    u, v, right, bottom = bounds(target)
    dx = min(r, right) - max(x, u)
    dy = min(b, bottom) - max(y, v)
    return {
        "left_of": r <= u, "right_of": x >= right,
        "above": b <= v, "below": y >= bottom,
        "touches": min(dx, dy) == 0 and max(dx, dy) > 0,
        "overlaps": min(dx, dy) > 0,
        "align_left": x == u, "align_top": y == v,
    }.get(kind, False)


def check_composition(nodes):
    # Each group starts with a reference part. Later parts link back to
    # already connected siblings, so disconnected cycles cannot pass.
    for name, node in nodes.items():
        require(node["parent"] is not None or not node.get("links"), "root cannot have peer links")
        role = node.get("role")
        require(isinstance(role, str) and role.strip(), f"{name}: missing role")
        planned = node.get("planned_children", [])
        parts = node.get("parts", {})
        require(isinstance(parts, dict) and parts.keys() == set(planned)
                and all(isinstance(v, str) and v.strip() for v in parts.values()),
                f"{name}: declare parts for exactly the planned children")
        if not planned or planned[0] not in nodes:
            continue
        x, y, right, bottom = bounds(node)
        connected = set()
        for key in planned:
            child = nodes[key]
            require(child.get("role") == parts[key], f"{key}: role differs from {name} plan")
            u, v, r, b = bounds(child)
            require(x <= u and y <= v and r <= right and b <= bottom,
                    f"{key}: outside {name} composition envelope")
            links = child.get("links", [])
            require(isinstance(links, list), f"{key}: expected links array")
            anchored = not connected
            for link in links:
                require(isinstance(link, list) and len(link) == 2
                        and all(isinstance(item, str) for item in link), f"{key}: invalid link")
                kind, peer = link
                require(peer != key, f"{key}: self link")
                require(peer in nodes and nodes[peer]["depth"] == child["depth"],
                        f"{key}: link must target same level")
                require(spatial_relation(kind, child, nodes[peer]),
                        f"{key}: invalid relation {kind} to {peer}")
                anchored |= peer in connected
            require(anchored, f"{key}: link to an earlier sibling in {name}")
            connected.add(key)


def check_layer(tree, directory, limit, previous=None, level=None, coherence=False):
    require(isinstance(tree, dict) and valid_style(tree.get("global_style")), "invalid global_style")
    threshold = pixel_threshold(tree)
    depth = tree.get("max_depth", DEFAULT_DEPTH)
    require(type(depth) is int and depth == limit and limit >= 1, "invalid requested depth")
    nodes = tree.get("nodes")
    require(isinstance(nodes, dict) and nodes, "expected nodes")
    final = previous is None
    if final:
        require(level is None, "omit --level for final review")
        level = limit
        old = nodes
    else:
        require(level is not None and 1 <= level <= limit, "invalid next level")
        require(isinstance(previous, dict) and previous.keys() == tree.keys()
                and all(previous[k] == tree[k] for k in tree if k != "nodes"), "preserve settings")
        old = previous.get("nodes")
        require(isinstance(old, dict) and old and all(nodes.get(k) == v for k, v in old.items()),
                "preserve existing nodes")
    root = None
    reached = False
    directory = directory.resolve()
    captures = set()
    remaining = {}
    for name, node in nodes.items():
        validate_node(name, node, tree["global_style"])
        d = node.get("depth")
        require(type(d) is int and 0 <= d <= limit, f"{name}: invalid depth")
        parent = node["parent"]
        if parent is None:
            require(root is None and d == 0 and node["priority"] == "hero", "invalid root")
            root = name
        else:
            owner = nodes.get(parent) if isinstance(parent, str) else None
            require(isinstance(owner, dict) and owner.get("depth") == d - 1 and d > 0,
                    f"{name}: inconsistent parent depth")
            remaining[parent] = remaining.get(parent, 0) - 1
            require(owner.get("priority") == "hero" or node["priority"] == "supporting",
                    f"{name}: cannot promote a supporting branch")
        require(d <= level and (final or (name in old) == (d < level)),
                f"{name}: expand only the next level L{level}")
        reached |= d == level
        if name in old:
            review = node.get("review")
            if not isinstance(review, str) or review not in captures:
                require_review(name, node, directory)
                captures.add(review)
        else:
            require("review" not in node, f"{name}: review after rendering")
        planned = node.get("planned_children")
        if terminal(node, d, limit, threshold):
            require("planned_children" not in node, f"{name}: terminal node cannot plan children")
        else:
            require(isinstance(planned, list) and planned
                    and all(isinstance(k, str) and k.strip() for k in planned)
                    and len(set(planned)) == len(planned), f"{name}: invalid planned_children")
            require(len(planned) >= 2 or node.get("focal_insert") is True,
                    f"{name}: plan two children or declare a focal insert")
            if d < level:
                remaining[name] = remaining.get(name, 0) + len(planned)
            for key in planned:
                child = nodes.get(key)
                if d < level:
                    require(isinstance(child, dict) and child.get("parent") == name,
                            f"{name}: missing planned child {key}")
                else:
                    require(key not in nodes, f"{name}: reused child ID")
    require(root is not None and reached, f"missing root or level L{level}")
    for parent, balance in remaining.items():
        require(balance == 0, f"{parent}: unplanned child")
    if coherence or any("parts" in n or "links" in n or "role" in n for n in nodes.values()):
        check_composition(nodes)
    return f"Reviewed L{level}" if final else f"Expand L{level}"


def words(row, *keys):
    for key in keys:
        require(isinstance(row.get(key), str) and row[key].strip(), f"Describe {key}")


def positive(value, label):
    require(type(value) is int and value > 0, f"{label} must be a positive integer")
    return value


MEMORY_PLAN_BYTES = 8 * 1024 * 1024


class PartIndex:
    """Keep compact plans in memory and index large streamed plans on disk."""

    def __init__(self, db, small):
        self.db = db
        self.rows = {} if small else None
        self.intents = set()
        if not small:
            db.execute("CREATE TABLE parts(id TEXT PRIMARY KEY, owner TEXT, depth INTEGER, "
                       "expected INTEGER, actual INTEGER, intent TEXT, UNIQUE(owner,intent))")

    def get(self, name):
        if self.rows is not None:
            return self.rows.get(name)
        return self.db.execute("SELECT owner,depth,expected,actual FROM parts WHERE id=?",
                               (name,)).fetchone()

    def add(self, name, parent, depth, count, intent):
        if self.rows is not None:
            require((parent, intent) not in self.intents, f"{name}: repeated sibling intent")
            self.intents.add((parent, intent))
            self.rows[name] = [parent, depth, count, 0]
        else:
            try:
                self.db.execute("INSERT INTO parts VALUES(?,?,?,?,0,?)",
                                (name, parent, depth, count, intent))
            except sqlite3.IntegrityError as error:
                raise ValueError(f"{name}: repeated sibling intent") from error

    def attach(self, parent):
        if self.rows is not None:
            self.rows[parent][3] += 1
        else:
            self.db.execute("UPDATE parts SET actual=actual+1 WHERE id=?", (parent,))

    def pending(self):
        if self.rows is not None:
            return next((key for key, (_, _, target, actual) in self.rows.items()
                         if actual < (2 if target is None else target)), None)
        row = self.db.execute("SELECT id FROM parts WHERE actual < COALESCE(expected,2) LIMIT 1").fetchone()
        return row[0] if row else None


def normalized(text):
    return " ".join(text.casefold().split())


SCENE_FIELDS = {
    "subject": ("silhouette", "construction", "material", "contact"),
    "group": ("placement", "profiles", "spacing", "material"),
    "surface": ("broad", "fine", "mask", "material"),
}


def scene_decision(row, role, depth, limit, pixels, pending):
    name = row["id"]
    if depth == 0:
        words(row, "foreground", "middle", "distance")
    treatments = [role] if role else []
    if row.get("quantity", 1) > 1 and role != "group":
        treatments.append("group")
    for treatment in treatments:
        keys = SCENE_FIELDS[treatment]
        words(row, *keys)
        require(len({normalized(row[k]) for k in keys}) == len(keys),
                f"{name}: describe distinct {treatment} decisions")
    owner = pending.pop(name, None)
    if owner is not None:
        require(owner == row["parent"], f"{name}: expected direct child of {owner}")
    if role == "subject" or owner is not None:
        if depth < limit and min(row["size"]) > pixels:
            words(row, "detail_id")
            child = row["detail_id"]
            require(child not in pending, f"{name}: shared detail_id {child}")
            pending[child] = name
        else:
            require("detail_id" not in row, f"{name}: terminal detail_id")


def prototype_targets(brief, scene):
    specs = brief.get("prototypes", {})
    require(isinstance(specs, dict), "expected prototypes map")
    targets = {}
    for key, spec in specs.items():
        require(key.strip() and isinstance(spec, dict), "invalid prototype")
        words(spec, "owner")
        owner = spec["owner"]
        require(scene and scene.get(owner) in ("subject", "group"), f"{key}: invalid owner")
        targets.setdefault(owner, {})[key] = positive(spec.get("depth", DEFAULT_DEPTH), key)
    return targets


def check_prototypes(row, expected, pixels, strict):
    paths = row.get("prototypes", {})
    require(isinstance(paths, dict) and paths.keys() == expected.keys(),
            f"{row['id']}: expected prototypes {list(expected)}")
    for key, limit in expected.items():
        path = paths[key]
        require(isinstance(path, list) and path, f"{key}: expected O0")
        intents = set()
        terminal = False
        for level, step in enumerate(path):
            require(not terminal, f"{key}: detail after terminal level")
            require(isinstance(step, dict), f"{key}: invalid O{level}")
            words(step, "part", "intent")
            intent = normalized(step["intent"])
            require(intent not in intents, f"{key}: repeated intent at O{level}")
            intents.add(intent)
            size = step.get("size")
            require(isinstance(size, list) and len(size) == 2
                    and all(type(n) is int and n > 0 for n in size), f"{key}: invalid O{level} size")
            terminal = level == limit or min(size) <= pixels
            if strict and level == 0 and not terminal:
                features = step.get("features")
                require(isinstance(features, dict) and len(features) >= 2 and all(
                    name.strip() and isinstance(cue, str) and cue.strip()
                    for name, cue in features.items()) and
                    len(set(map(normalized, features.values()))) == len(features),
                    f"{key}: describe distinct visible features at O0")
        require(terminal, f"{key}: requested O{limit}, reached O{len(path)-1}")


def art_plan(path, brief, strict=False):
    require(isinstance(brief, dict), "expected an art brief")
    limit = positive(brief.get("max_depth", DEFAULT_DEPTH), "max_depth")
    pixels = pixel_threshold(brief)
    for key in ("objects", "kinds", "children"):
        if key in brief:
            positive(brief[key], key)
    inventory = brief.get("inventory", {})
    require(isinstance(inventory, dict), "invalid inventory")
    outstanding = {}
    for label, quantity in inventory.items():
        key = label.strip().casefold()
        require(key and key not in outstanding, "invalid inventory category")
        outstanding[key] = positive(quantity, label)
    overrides = brief.get("per_node", {})
    require(isinstance(overrides, dict), "invalid per_node")
    scene = brief.get("scene")
    if "scene" in brief:
        require(isinstance(scene, dict) and scene and all(
            isinstance(role, str) and role in SCENE_FIELDS for role in scene.values()),
            "expected scene IDs mapped to subject, group or surface")
    targets = prototype_targets(brief, scene)
    if strict:
        for spec in brief["prototypes"].values():
            if spec.get("depth", DEFAULT_DEPTH) != DEFAULT_DEPTH:
                words(spec, "depth_basis")
        for name, role in scene.items():
            if role in ("subject", "group") and name not in targets:
                raise ValueError(f"{name}: missing representative prototype")
    details = {}
    # SQLite's empty filename creates a private temporary database, removed on close.
    with closing(sqlite3.connect("")) as db, path.open(encoding="utf-8") as stream:
        parts = PartIndex(db, path.stat().st_size <= MEMORY_PLAN_BYTES)
        if "kinds" in brief:
            db.execute("CREATE TABLE kinds(name TEXT PRIMARY KEY)")
        objects = 0
        last = -1
        reviewed = False
        for line in stream:
            row = json.loads(line, object_pairs_hook=unique_keys)
            require(isinstance(row, dict) and not reviewed, "expected one final critique")
            if "critique" in row:
                words(row, "critique", "revision", "rationale")
                reviewed = True
                continue
            words(row, "id", "role", "intent")
            name = row["id"]
            size = row.get("size")
            require(isinstance(size, list) and len(size) == 2
                    and all(type(n) is int and n > 0 for n in size), f"{name}: invalid size")
            require(not parts.get(name),
                    f"duplicate ID {name}")
            parent = row.get("parent")
            if last < 0:
                require(parent is None and size == brief.get("size"), "root must match brief size")
                words(row, "focus", "focus_id", "light", "palette", "composition")
                focus = row["focus_id"]
                require(not scene or focus in scene, "include focus_id in scene")
                depth = 0
            else:
                require(isinstance(parent, str), f"{name}: expected parent")
                owner = parts.get(parent)
                require(owner, f"{name}: unknown parent")
                words(row, "purpose")
                _, depth, target, actual = owner
                require(target != 0, f"{parent}: terminal node")
                require(target is None or actual < target, f"{parent}: too many children")
                depth += 1
                require(depth >= last, f"{name}: finish each level in order")
                if actual:
                    words(row, "peer", "relation")
                    peer = parts.get(row["peer"])
                    require(peer and peer[0] == parent, f"{name}: invalid peer")
                    require(normalized(row["relation"]) != normalized(row["intent"]),
                            f"{name}: explain the relation separately")
                else:
                    require("peer" not in row and "relation" not in row, f"{name}: invalid first peer")
                parts.attach(parent)
            last = depth
            if "kind" in row or "quantity" in row:
                words(row, "kind")
                quantity = positive(row.get("quantity"), "quantity")
                if quantity > 1:
                    words(row, "variation")
                objects += quantity
                category = row["kind"].strip().casefold()
                if category in outstanding:
                    outstanding[category] -= quantity
                if "kinds" in brief:
                    db.execute("INSERT OR IGNORE INTO kinds VALUES (?)", (category,))
            if scene and (depth == 0 or name in scene or name in details or row.get("quantity", 1) > 1):
                scene_decision(row, scene.get(name), depth, limit, pixels, details)
            if name in targets or "prototypes" in row:
                check_prototypes(row, targets.get(name, {}), pixels, strict)
            atomic = row.get("atomic", False)
            require(type(atomic) is bool, f"{name}: invalid atomic flag")
            if atomic:
                words(row, "why_atomic")
            count = overrides.get(name, brief.get("children"))
            if depth == limit or min(size) <= pixels or atomic:
                require("children" not in row and name not in overrides, f"{name}: terminal node")
                count = 0
            else:
                if count is not None:
                    positive(count, "children")
                if "children" in row:
                    require(count is None or count == row["children"], f"{name}: children mismatch")
                    count = positive(row["children"], "children")
            parts.add(name, parent, depth, count, normalized(row["intent"]))
        require(reviewed, "missing final critique")
        require(last >= 0 and parts.get(focus) and parts.get(focus)[1] > 0, "missing focus node")
        for name in overrides:
            require(parts.get(name), f"unknown per_node ID {name}")
        pending = parts.pending()
        require(not pending, f"unfinished children at {pending}")
        require(last == limit, f"Reached L{last}, requested L{limit}")
        if scene:
            for name in scene:
                require(parts.get(name), f"missing scene ID {name}")
            require(not details, f"unresolved detail_id {next(iter(details), '')}")
        for label, missing in outstanding.items():
            require(missing == 0, f"inventory differs for {label}")
        require(objects == brief.get("objects", objects), "objects differ from brief")
        if "kinds" in brief:
            require(db.execute("SELECT count(*) FROM kinds").fetchone()[0] == brief["kinds"],
                    "kinds differ from brief")
    return f"Art plan through L{last}. Artistic judgment and implementation remain separate."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("proposal", type=Path, nargs="?")
    parser.add_argument("--art-brief", type=Path)
    parser.add_argument("--require-scene", action="store_true", help="Require scene treatments in the brief")
    parser.add_argument("--require-prototypes", action="store_true", help="Require local object detail paths")
    parser.add_argument("--depth", type=int, help="Target from the original brief, root at L0")
    parser.add_argument("--min-pixels", type=int, help="Minimum visual dimension for subdivision")
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--mode", choices=["bfs"])
    parser.add_argument("--level", type=int)
    parser.add_argument("--coherence", action="store_true", help="Require part roles and spatial links")
    args = parser.parse_args()
    try:
        require(args.art_brief or not (args.require_scene or args.require_prototypes),
                "scene and prototype checks need --art-brief")
        if args.art_brief:
            require(not any(v is not None for v in (args.proposal, args.level, args.mode,
                    args.depth, args.min_pixels)) and not args.final and not args.coherence,
                    "Use only the plan and --art-brief")
            brief = load_tree(args.art_brief)
            require(not args.require_prototypes or isinstance(brief, dict) and brief.get("prototypes"),
                    "missing prototypes in art brief")
            require(not args.require_scene or isinstance(brief, dict) and "scene" in brief,
                    "missing scene treatments in art brief")
            if (args.require_scene or args.require_prototypes) and brief.get("max_depth", DEFAULT_DEPTH) != DEFAULT_DEPTH:
                words(brief, "depth_basis")
            reason = art_plan(args.previous, brief, args.require_prototypes)
        else:
            before = load_tree(args.previous, args.min_pixels)
            directory = args.previous.parent.resolve()
            if args.coherence or args.mode or args.level is not None or (
                    isinstance(before, dict) and isinstance(before.get("nodes"), dict)
                    and any(isinstance(n, dict) and "depth" in n for n in before["nodes"].values())):
                require(args.final == (args.proposal is None), "supply a proposal or --final")
                tree = before if args.final else load_tree(args.proposal, args.min_pixels)
                reason = check_layer(tree, directory, DEFAULT_DEPTH if args.depth is None else args.depth,
                                     None if args.final else before, args.level, args.coherence)
            elif args.final:
                require(args.proposal is None, "Final review takes only the reviewed tree")
                requested = DEFAULT_DEPTH if args.depth is None else args.depth
                reason = check_completion(before, directory, requested)
            else:
                require(args.proposal is not None, "Supply a proposal or use --final")
                parent = check_expansion(before, load_tree(args.proposal, args.min_pixels), directory)
                if args.depth is not None:
                    require(before.get("max_depth", DEFAULT_DEPTH) == args.depth,
                            f"max_depth must match requested L{args.depth}")
                reason = f"Expand {parent} by one layer."
    except (OSError, sqlite3.Error, OverflowError, ValueError, RecursionError, RuntimeError) as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error)}))
        return 1
    print(json.dumps({"status": "PASS", "reason": reason}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
