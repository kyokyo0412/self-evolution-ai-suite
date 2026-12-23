"""Check breadth_batch and polish_pass proposals against a reviewed scene tree."""
import argparse
import json
from pathlib import Path
import re


DEFAULT_DEPTH = 4
MIN_PIXEL = 24
AREA_LIMIT = 1.25
OVERFLOW_LIMIT = 0.10
PROPOSAL_TYPES = ("breadth_batch", "polish_pass")
POLISH_PATCHES = ("style_patch", "material_patch", "light_patch", "edge_patch")
SEMANTIC_SCALES = ("macro", "meso", "micro")
DETAIL_BUCKETS = ("new_structures", "new_materials", "new_micro_elements")
SPATIAL_RELATIONS = frozenset({"inside", "on_top_of", "adjacent_to", "attached_to",
                               "background", "foreground"})
SCORE_DIMENSIONS = ("composition", "value_color", "light_material", "narrative",
                    "detail_hierarchy", "style_coherence")
NEXT_ACTIONS = ("continue", "polish", "blocked", "final")
REVIEW_TEXT_FIELDS = ("first_read", "focal_path", "value_structure",
                      "color_and_light", "material_and_detail", "narrative_and_mood")
IMAGE_SIGNATURES = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF8", b"BM")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key: {key}")
        result[key] = value
    return result


def load_tree(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def valid_style(style):
    if not isinstance(style, dict):
        return False
    light, palette = style.get("light_vector"), style.get("palette")
    if not (isinstance(light, list) and len(light) == 3
            and all(type(axis) in (float, int) and -1 <= axis <= 1 for axis in light)
            and any(light) and isinstance(palette, list) and bool(palette)
            and all(isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color)
                    for color in palette)):
        return False
    for field in ("value_key", "color_temperature", "material_language", "line_language"):
        value = style.get(field)
        if not (isinstance(value, str) and value.strip()):
            return False
    budget = style.get("detail_density_budget")
    if not isinstance(budget, dict) or not all(
            type(budget.get(key)) in (int, float) and budget.get(key) >= 0
            for key in ("hero", "supporting", "background")):
        return False
    focal = style.get("focal_priority")
    if isinstance(focal, str):
        return bool(focal.strip())
    return (isinstance(focal, list) and bool(focal)
            and all(isinstance(entry, str) and entry.strip() for entry in focal))


def validate_constraints(value, name):
    require(isinstance(value, dict), f"{name}: constraints must be an object")
    maximum = value.get("max_children")
    require(type(maximum) is int and maximum >= 1,
            f"{name}: max_children must be a positive integer")
    minimum = value.get("min_child_size")
    require(type(minimum) is int and minimum >= 1,
            f"{name}: min_child_size must be a positive integer")
    forbidden = value.get("forbidden_materials")
    require(isinstance(forbidden, list)
            and all(isinstance(item, str) and item.strip() for item in forbidden),
            f"{name}: forbidden_materials must be a list of strings")
    require(value.get("spatial_relation") in SPATIAL_RELATIONS,
            f"{name}: spatial_relation must be one of {sorted(SPATIAL_RELATIONS)}")
    budget = value.get("detail_budget")
    require(type(budget) in (int, float) and budget >= 0,
            f"{name}: detail_budget must be a nonnegative number")


def validate_node(name, item, style):
    require(name.strip() and isinstance(item, dict) and "parent" in item,
            "each node needs an ID, an object, and a parent field")
    require(isinstance(item.get("role"), str) and item["role"].strip(),
            f"{name}: role must be a nonempty string")
    size = item.get("size")
    require(isinstance(size, list) and len(size) == 2
            and all(type(pixels) is int and pixels > 0 for pixels in size),
            f"{name}: size must be two positive integer pixel dimensions")
    position = item.get("position")
    require(isinstance(position, list) and len(position) == 2
            and all(type(pixels) is int for pixels in position),
            f"{name}: position must be two integer canvas coordinates")
    require(item.get("priority") in ("hero", "supporting"), f"{name}: invalid priority")
    require(type(item.get("atomic")) is bool, f"{name}: atomic must be a boolean")
    require(item.get("semantic_scale") in SEMANTIC_SCALES,
            f"{name}: semantic_scale must be one of {SEMANTIC_SCALES}")
    if item["priority"] == "hero":
        require(isinstance(item.get("art_intent"), str) and item["art_intent"].strip(),
                f"{name}: hero nodes require a nonempty art_intent")
    node_style = item.get("style")
    require(isinstance(node_style, dict), f"{name}: style must be an object")
    for key, value in style.items():
        require(key in node_style and node_style[key] == value,
                f"{name}: style must carry global_style unchanged")
    require(all(isinstance(value, str) and value.strip()
                for key, value in node_style.items() if key not in style),
            f"{name}: node-local style notes must be nonempty strings")
    validate_constraints(item.get("constraints"), name)
    planned = item.get("planned_children")
    require(isinstance(planned, list)
            and all(isinstance(entry, str) and entry.strip() for entry in planned)
            and len(set(planned)) == len(planned),
            f"{name}: planned_children needs unique IDs on an expandable node")
    if item["atomic"]:
        require(not planned, f"{name}: atomic nodes cannot plan children")
    if min(size) < MIN_PIXEL and not item["atomic"]:
        require(False, f"{name}: dimensions below {MIN_PIXEL}px must be atomic "
                       "with empty planned_children")
    require(len(planned) <= item["constraints"]["max_children"],
            f"{name}: planned_children exceeds constraints.max_children")
    variation = item.get("variation_from_sibling")
    require(variation is None or (isinstance(variation, str) and variation.strip()),
            f"{name}: variation_from_sibling must be null or a nonempty string")


def validate_detail(item, name):
    detail = item.get("detail_contributed")
    require(isinstance(detail, dict),
            f"{name}: detail_contributed is required for non-root nodes")
    for bucket in DETAIL_BUCKETS:
        entries = detail.get(bucket, [])
        require(isinstance(entries, list)
                and all(isinstance(entry, str) and entry.strip() for entry in entries),
                f"{name}: detail_contributed.{bucket} must be a list of strings")


def new_detail_items(nodes, name):
    detail = nodes[name].get("detail_contributed") or {}
    fresh = []
    for bucket in DETAIL_BUCKETS:
        seen = set()
        current = nodes[name]["parent"]
        while current is not None:
            seen.update((nodes[current].get("detail_contributed") or {}).get(bucket, []))
            current = nodes[current]["parent"]
        fresh.extend(entry for entry in detail.get(bucket, []) if entry not in seen)
    return fresh


def topology(nodes):
    children = {name: [] for name in nodes}
    roots = []
    for name, item in nodes.items():
        parent = item["parent"]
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
    while pending:
        name = pending.pop()
        for child in children[name]:
            depths[child] = depths[name] + 1
            pending.append(child)
    require(len(depths) == len(nodes), "every node must connect to the root")
    return root, children, depths


def terminal(item, depth, limit):
    return depth >= limit or item["atomic"] or min(item["size"]) < MIN_PIXEL


def density_rules(nodes, children):
    for name, kids in children.items():
        if not kids:
            continue
        parent_budget = nodes[name]["constraints"]["detail_budget"]
        total = sum(nodes[kid]["constraints"]["detail_budget"] for kid in kids)
        require(round(total, 6) <= parent_budget,
                f"{name}: sum of child detail_budget values exceeds the parent budget")
        heroes = [nodes[kid]["constraints"]["detail_budget"] for kid in kids
                  if nodes[kid]["priority"] == "hero"]
        supporting = [nodes[kid]["constraints"]["detail_budget"] for kid in kids
                      if nodes[kid]["priority"] == "supporting"]
        if heroes and supporting:
            require(min(heroes) > max(supporting),
                    f"{name}: hero density must exceed supporting density in one region")


def validate(tree):
    require(isinstance(tree, dict), "expected a scene tree object")
    style = tree.get("global_style")
    require(valid_style(style), "invalid global_style light vector or palette")
    limit = tree.get("max_depth", DEFAULT_DEPTH)
    require(type(limit) is int and limit >= 1, "max_depth must be a positive integer")
    nodes = tree.get("nodes")
    require(isinstance(nodes, dict) and nodes, "expected nodes with one root")
    for name, item in nodes.items():
        validate_node(name, item, style)
    root, children, depths = topology(nodes)
    for name, item in nodes.items():
        depth = depths[name]
        planned = item.get("planned_children") or []
        if terminal(item, depth, limit):
            require(not children[name], f"{name}: terminal node cannot have children")
            require(not planned, f"{name}: terminal node cannot plan children")
        elif not item["atomic"]:
            reason = item.get("leaf_reason")
            require(planned or (isinstance(reason, str) and reason.strip()),
                    f"{name}: non-atomic nodes need planned_children or a leaf_reason")
        if children[name] and planned:
            missing = set(planned) - set(children[name])
            require(not missing, f"{name}: missing planned children {sorted(missing)}")
        parent = item["parent"]
        require(parent is None or nodes[parent]["priority"] == "hero"
                or item["priority"] == "supporting",
                f"{name}: cannot promote a supporting branch")
        if item["semantic_scale"] == "micro" and not item["atomic"]:
            require(all(nodes[kid]["atomic"] for kid in children[name]),
                    f"{name}: micro nodes must be atomic or have only atomic children")
    density_rules(nodes, children)
    for name, item in nodes.items():
        if item["parent"] is None:
            continue
        validate_detail(item, name)
        require(bool(new_detail_items(nodes, name)),
                f"{name}: detail_contributed repeats ancestor detail; record a new item")
    groups = {}
    for name, item in nodes.items():
        groups.setdefault((item["parent"], item["role"]), []).append(name)
    for (parent, role), members in groups.items():
        if len(members) < 2:
            continue
        seen = set()
        for member in members:
            variation = nodes[member].get("variation_from_sibling")
            require(isinstance(variation, str) and variation.strip()
                    and variation not in seen,
                    f"{member}: siblings sharing role {role!r} need distinct non-empty "
                    "variation_from_sibling")
            seen.add(variation)
    for name, item in nodes.items():
        parent = item["parent"]
        if parent is None:
            continue
        inherited = nodes[parent]["constraints"]
        local = item["constraints"]
        require(local["max_children"] <= inherited["max_children"],
                f"{name}: constraints must tighten parent max_children")
        require(local["min_child_size"] >= inherited["min_child_size"],
                f"{name}: constraints must tighten parent min_child_size")
        require(set(inherited["forbidden_materials"]) <= set(local["forbidden_materials"]),
                f"{name}: constraints must keep parent forbidden_materials")
        require(local["detail_budget"] <= inherited["detail_budget"],
                f"{name}: constraints must tighten parent detail_budget")
    return root, children, depths, limit


def next_eligible(nodes, root, children, depths, limit):
    candidates = []
    for name, item in nodes.items():
        if children[name] or terminal(item, depths[name], limit):
            continue
        reason = item.get("leaf_reason")
        if not (item.get("planned_children") or []) and isinstance(reason, str) \
                and reason.strip():
            continue
        candidates.append(name)
    if not candidates:
        return None
    return min(candidates, key=lambda name: (
        0 if nodes[name]["priority"] == "hero" else 1, depths[name], name))


def looks_like_image(path):
    blob = path.read_bytes()[:16]
    if any(blob.startswith(signature) for signature in IMAGE_SIGNATURES):
        return True
    return blob.startswith(b"RIFF") and len(blob) >= 12 and blob[8:12] == b"WEBP"


def review_capture(name, item, directory, missing_message):
    review = item.get("review")
    require(isinstance(review, str) and bool(review.strip()), missing_message)
    path = Path(review)
    capture = (directory / path).resolve()
    require(not path.is_absolute() and capture.is_relative_to(directory)
            and capture.is_file() and capture.stat().st_size > 0,
            f"{name}: review must reference a nonempty local capture")
    require(looks_like_image(capture), f"{name}: capture must be an image file")


def geometry_warnings(parent_name, parent, child_items):
    warnings = []
    x, y = parent["position"]
    width, height = parent["size"]
    parent_area = width * height
    total = sum(item["size"][0] * item["size"][1] for item in child_items)
    if total > AREA_LIMIT * parent_area:
        warnings.append(f"area: children cover {100 * total / parent_area:.0f}% of "
                        f"{parent_name} (limit {100 * AREA_LIMIT:.0f}%)")
    for item in child_items:
        cx, cy = item["position"]
        cw, ch = item["size"]
        spills = (x - cx > OVERFLOW_LIMIT * cw,
                  cx + cw - (x + width) > OVERFLOW_LIMIT * cw,
                  y - cy > OVERFLOW_LIMIT * ch,
                  cy + ch - (y + height) > OVERFLOW_LIMIT * ch)
        if any(spills):
            warnings.append(f"outside: a child extends beyond the {parent_name} box "
                            f"by more than {100 * OVERFLOW_LIMIT:.0f}%")
            break
    return warnings


def density_warnings(tree, parent_name, parent, count):
    maximum = tree.get("child_density_max")
    if maximum is None:
        return []
    require(type(maximum) in (int, float) and maximum > 0,
            "child_density_max must be a positive number")
    threshold = maximum * parent["size"][0] * parent["size"][1] / 10000
    if count > threshold:
        return [f"density: {parent_name} holds {count} children above the configured "
                "heuristic"]
    return []


def background_warnings(nodes, children):
    warnings = []
    for name, kids in children.items():
        backgrounds = [nodes[kid]["constraints"]["detail_budget"] for kid in kids
                       if nodes[kid]["constraints"]["spatial_relation"] == "background"]
        others = [nodes[kid]["constraints"]["detail_budget"] for kid in kids
                  if nodes[kid]["constraints"]["spatial_relation"] != "background"]
        if backgrounds and others and max(backgrounds) > min(others):
            warnings.append(f"background density is not lowest under {name}")
    return warnings


def scale_warnings(nodes, children):
    warnings = []
    for name, item in nodes.items():
        if item["semantic_scale"] == "macro" and any(
                nodes[kid]["semantic_scale"] == "micro" for kid in children[name]):
            warnings.append(f"macro contains micro children under {name}; confirm they "
                            "are the only visible content")
    return warnings


def enforce_strict(tree, warnings):
    if tree.get("strict_warnings") is True and warnings:
        raise ValueError(f"warning(s) treated as errors: {warnings[0]}")


def check_polish(before, proposal, directory):
    validate(before)
    node_id = proposal.get("node_id")
    require(isinstance(node_id, str) and node_id in before["nodes"],
            f"node {node_id!r} is not in the reviewed tree")
    target = before["nodes"][node_id]
    require("review" in target,
            f"{node_id}: polish requires an approved node with a review capture")
    review_capture(node_id, target, directory,
                   f"{node_id}: polish requires an approved node with a review capture")
    require(not proposal.get("children"), "polish pass cannot change structure")
    require(any(isinstance(proposal.get(field), str) and proposal[field].strip()
                for field in POLISH_PATCHES),
            "polish pass requires at least one patch")
    for field in ("before", "after"):
        value = proposal.get(field)
        require(isinstance(value, str) and value.strip(),
                "polish pass requires before and after captures")
        path = Path(value)
        capture = (directory / path).resolve()
        require(not path.is_absolute() and capture.is_relative_to(directory)
                and capture.is_file() and capture.stat().st_size > 0,
                "polish pass requires before and after captures")
        require(looks_like_image(capture), "polish capture must be an image file")
    require(isinstance(proposal.get("art_review"), str) and proposal["art_review"].strip(),
            "polish pass requires an art_review entry")
    return "polish", node_id, []


def check_expansion(before, proposal, directory, requested):
    root, children, depths, limit = validate(before)
    if requested is not None:
        require(before.get("max_depth", DEFAULT_DEPTH) == requested,
                f"max_depth must match requested L{requested}")
    require(isinstance(proposal, dict), "expected a proposal object")
    kind = proposal.get("proposal_type")
    require(kind in PROPOSAL_TYPES,
            f"proposal_type must be one of {', '.join(PROPOSAL_TYPES)}")
    if kind == "polish_pass":
        return check_polish(before, proposal, directory)
    parent = proposal.get("parent_id")
    require(isinstance(parent, str) and parent in before["nodes"],
            f"parent {parent!r} is not in the reviewed tree")
    parent_node = before["nodes"][parent]
    require(not children[parent],
            f"{parent}: planned children already exist; a parent is expanded exactly once")
    expected = next_eligible(before["nodes"], root, children, depths, limit)
    require(parent == expected, f"expand {expected} next in priority order")
    require("review" in parent_node,
            f"{parent}: parent must be approved with a review capture before expansion")
    review_capture(parent, parent_node, directory,
                   f"{parent}: parent must be approved with a review capture")
    entries = proposal.get("children")
    require(isinstance(entries, list) and entries, "expected children in the proposal")
    planned = parent_node.get("planned_children") or []
    ids = []
    new_nodes = {}
    for entry in entries:
        require(isinstance(entry, dict), "each child must be an object")
        cid = entry.get("id")
        require(isinstance(cid, str) and cid.strip(), "each child needs an id")
        require(cid not in ids, f"duplicate child id {cid}")
        ids.append(cid)
        payload = {key: value for key, value in entry.items() if key != "id"}
        require(payload.get("parent") == parent, f"{cid}: child parent must equal {parent}")
        require("review" not in payload, f"{cid}: review each new child after rendering")
        validate_node(cid, payload, before["global_style"])
        if parent_node["semantic_scale"] == "micro":
            require(payload["atomic"],
                    f"{cid}: micro nodes must be atomic or have only atomic children")
        depth = depths[parent] + 1
        if terminal(payload, depth, limit):
            require(not payload.get("planned_children"),
                    f"{cid}: terminal node cannot plan children")
        elif not payload["atomic"]:
            reason = payload.get("leaf_reason")
            require(payload.get("planned_children")
                    or (isinstance(reason, str) and reason.strip()),
                    f"{cid}: non-atomic nodes need planned_children or a leaf_reason")
        new_nodes[cid] = payload
    require(set(ids) == set(planned) and len(ids) == len(planned),
            f"{parent}: children must exactly match planned_children")
    combined = dict(before["nodes"])
    combined.update(new_nodes)
    for cid, payload in new_nodes.items():
        validate_detail(payload, cid)
        require(bool(new_detail_items(combined, cid)),
                f"{cid}: detail_contributed repeats ancestor detail; record a new item")
        inherited = parent_node["constraints"]
        local = payload["constraints"]
        require(local["max_children"] <= inherited["max_children"],
                f"{cid}: constraints must tighten parent max_children")
        require(local["min_child_size"] >= inherited["min_child_size"],
                f"{cid}: constraints must tighten parent min_child_size")
        require(set(inherited["forbidden_materials"]) <= set(local["forbidden_materials"]),
                f"{cid}: constraints must keep parent forbidden_materials")
        require(local["detail_budget"] <= inherited["detail_budget"],
                f"{cid}: constraints must tighten parent detail_budget")
    budgets = [new_nodes[cid]["constraints"]["detail_budget"] for cid in ids]
    require(round(sum(budgets), 6) <= parent_node["constraints"]["detail_budget"],
            f"{parent}: sum of child detail_budget values exceeds the parent budget")
    heroes = [new_nodes[cid]["constraints"]["detail_budget"] for cid in ids
              if new_nodes[cid]["priority"] == "hero"]
    supporting = [new_nodes[cid]["constraints"]["detail_budget"] for cid in ids
                  if new_nodes[cid]["priority"] == "supporting"]
    if heroes and supporting:
        require(min(heroes) > max(supporting),
                f"{parent}: hero density must exceed supporting density in one region")
    groups = {}
    for cid in ids:
        groups.setdefault(new_nodes[cid]["role"], []).append(cid)
    for role, members in groups.items():
        if len(members) < 2:
            continue
        seen = set()
        for member in members:
            variation = new_nodes[member].get("variation_from_sibling")
            require(isinstance(variation, str) and variation.strip()
                    and variation not in seen,
                    f"{member}: siblings sharing role {role!r} need distinct non-empty "
                    "variation_from_sibling")
            seen.add(variation)
    warnings = []
    for name, item in before["nodes"].items():
        if name == parent:
            continue
        if "review" not in item:
            warnings.append(f"{name}: missing render review")
        else:
            review_capture(name, item, directory, f"{name}: review is unreadable")
    if parent_node["semantic_scale"] == "macro" and any(
            new_nodes[cid]["semantic_scale"] == "micro" for cid in ids):
        warnings.append(f"macro contains micro children under {parent}; confirm they "
                        "are the only visible content")
    background_items = [new_nodes[cid] for cid in ids
                        if new_nodes[cid]["constraints"]["spatial_relation"] == "background"]
    others = [new_nodes[cid]["constraints"]["detail_budget"] for cid in ids
              if new_nodes[cid]["constraints"]["spatial_relation"] != "background"]
    if background_items and others and max(
            item["constraints"]["detail_budget"] for item in background_items) > min(others):
        warnings.append(f"background density is not lowest under {parent}")
    warnings.extend(geometry_warnings(parent, parent_node,
                                      [new_nodes[cid] for cid in ids]))
    warnings.extend(density_warnings(before, parent, parent_node, len(ids)))
    enforce_strict(before, warnings)
    return "batch", parent, warnings


def art_review_gates(tree, directory):
    warnings = []
    path = directory / "art_review.json"
    require(path.is_file(), "art_review.json is required for final acceptance")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"art_review.json is unreadable: {error}")
    require(isinstance(document, dict) and isinstance(document.get("reviews"), list),
            "art_review.json must contain a reviews list")
    nodes = tree["nodes"]
    heroes = {name for name, item in nodes.items() if item["priority"] == "hero"}
    covered = set()
    whole_frame = False
    for entry in document["reviews"]:
        require(isinstance(entry, dict), "each art review entry must be an object")
        target = entry.get("node_id")
        require(isinstance(target, str) and (target == "whole_frame" or target in nodes),
                f"art_review entry references unknown node {target!r}")
        if target == "whole_frame":
            whole_frame = True
        else:
            covered.add(target)
        review_capture(target, {"review": entry.get("capture")}, directory,
                       f"{target}: art review requires a capture")
        for field in REVIEW_TEXT_FIELDS:
            value = entry.get(field)
            require(isinstance(value, str) and value.strip(),
                    f"{target}: art review field {field} is required")
        issues = entry.get("issues")
        require(isinstance(issues, list) and all(
            isinstance(issue, str) and issue.strip() for issue in issues),
            f"{target}: art review issues must be a list of strings")
        scores = entry.get("scores")
        require(isinstance(scores, dict)
                and all(dim in scores and type(scores[dim]) is int
                        and scores[dim] in (0, 1, 2) for dim in SCORE_DIMENSIONS),
                f"{target}: scores must cover {', '.join(SCORE_DIMENSIONS)} with 0, 1 or 2")
        require(entry.get("next_action") in NEXT_ACTIONS,
                f"{target}: next_action must be one of {', '.join(NEXT_ACTIONS)}")
        if any(value == 2 for value in scores.values()):
            justification = entry.get("justification")
            if not (isinstance(justification, str) and justification.strip()):
                warnings.append(f"{target}: a score of 2 lacks a justification")
        if (target == "whole_frame" or target in heroes) and min(scores.values()) < 1:
            raise ValueError(f"{target}: score below 1 blocks final acceptance")
    require(whole_frame, "whole-frame art review is required")
    missing = sorted(heroes - covered)
    require(not missing, f"art review required for hero nodes: {missing}")
    for name, item in nodes.items():
        if item["priority"] == "supporting" and name not in covered:
            warnings.append(f"{name}: supporting node lacks an art review")
    return warnings


def check_completion(tree, directory, requested):
    root, children, depths, limit = validate(tree)
    require(limit == requested, f"max_depth must match requested L{requested}")
    reached = max(depths.values())
    require(reached == limit, f"Reached L{reached}, short of L{limit}")
    pending = next_eligible(tree["nodes"], root, children, depths, limit)
    require(pending is None, f"expand {pending} before completion")
    for name, item in tree["nodes"].items():
        if depths[name] <= 2 and children[name]:
            require(item.get("planned_children"), f"{name}: missing planned_children")
        review_capture(name, item, directory,
                       f"{name}: final tree requires a review capture for every node")
    warnings = []
    for name, item in tree["nodes"].items():
        if children[name]:
            warnings.extend(geometry_warnings(name, item,
                                              [tree["nodes"][c] for c in children[name]]))
            warnings.extend(density_warnings(tree, name, item, len(children[name])))
    warnings.extend(background_warnings(tree["nodes"], children))
    warnings.extend(scale_warnings(tree["nodes"], children))
    warnings.extend(art_review_gates(tree, directory))
    enforce_strict(tree, warnings)
    accepted = [name for name, item in tree["nodes"].items()
                if not children[name] and not terminal(item, depths[name], limit)
                and isinstance(item.get("leaf_reason"), str)
                and item["leaf_reason"].strip()]
    return reached, warnings, accepted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("proposal", type=Path, nargs="?")
    parser.add_argument("--depth", type=int,
                        help="Target from the original brief, root at L0")
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    try:
        before = load_tree(args.previous)
        directory = args.previous.parent.resolve()
        if args.final:
            require(args.proposal is None, "Final review takes only the reviewed tree")
            requested = DEFAULT_DEPTH if args.depth is None else args.depth
            reached, warnings, accepted = check_completion(before, directory, requested)
            result = {"status": "PASS",
                      "reason": f"Reached L{reached} with all branches reviewed.",
                      "warnings": warnings, "accepted_leaves": accepted}
        else:
            require(args.proposal is not None, "Supply a proposal or use --final")
            kind, target, warnings = check_expansion(before, load_tree(args.proposal),
                                                     directory, args.depth)
            reason = (f"Apply polish pass for {target}." if kind == "polish"
                      else f"Apply breadth batch for {target}.")
            result = {"status": "PASS", "reason": reason,
                      "warnings": warnings, "accepted_leaves": []}
    except (OSError, ValueError, RecursionError, RuntimeError) as error:
        print(json.dumps({"status": "BLOCKED", "reason": str(error), "warnings": []}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
