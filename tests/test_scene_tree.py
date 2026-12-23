"""Exercise the recursive scene gate (rev 6 art contract) through its CLI."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
import trace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / ".ai-suite/layer3-registry/core/scripts/tdd-team/check_scene_tree.py"
PNG = b"\x89PNG\r\n\x1a\n" + b"fixture-payload"
STYLE = {"light_vector": [1, -1, 0], "palette": ["#FCF2DB", "#2C403B"],
         "value_key": "high_key",
         "color_temperature": "warm_interior_cool_exterior",
         "material_language": "worn wood, painted metal",
         "line_language": "clean silhouette, restrained edge",
         "detail_density_budget": {"hero": 0.8, "supporting": 0.4, "background": 0.2},
         "focal_priority": "hero_first"}


def constraints(**overrides):
    base = {"max_children": 8, "min_child_size": 24, "forbidden_materials": [],
            "spatial_relation": "inside", "detail_budget": 0.8}
    base.update(overrides)
    return deepcopy(base)


def node(parent, name, role=None, priority="hero", size=(120, 80), atomic=False,
         planned=(), variation=None, limits=None, review=None, scale="meso",
         art_intent=None, **extra):
    item = {
        "parent": parent,
        "role": role or name,
        "priority": priority,
        "semantic_scale": scale,
        "position": [0, 0],
        "size": list(size),
        "atomic": atomic,
        "style": deepcopy(STYLE),
        "constraints": constraints() if limits is None else deepcopy(limits),
        "detail_contributed": {"new_structures": [f"{name}-s"], "new_materials": [],
                               "new_micro_elements": [f"{name}-m"]},
        "planned_children": list(planned),
        "variation_from_sibling": variation,
        "art_intent": art_intent if art_intent is not None
        else f"{name} carries the focal read",
    }
    item.update(deepcopy(extra))
    if review:
        item["review"] = review
    return item


def child(parent_id, cid, **kwargs):
    item = node(parent_id, kwargs.pop("name", cid), **kwargs)
    ordered = {"id": cid}
    ordered.update(item)
    return ordered


def tree(nodes, max_depth=4, **extra):
    result = {"global_style": deepcopy(STYLE), "max_depth": max_depth, "nodes": nodes}
    result.update(extra)
    return result


def batch(parent_id, children):
    return {"proposal_type": "breadth_batch", "parent_id": parent_id,
            "children": deepcopy(children)}


def polish(node_id, before="before.png", after="after.png", **patches):
    entry = {"proposal_type": "polish_pass", "node_id": node_id,
             "before": before, "after": after, "art_review": "polish entry 1"}
    entry.update(deepcopy(patches))
    return entry


def apply_batch(before, proposal):
    merged = deepcopy(before)
    for entry in proposal["children"]:
        merged["nodes"][entry["id"]] = {k: v for k, v in entry.items() if k != "id"}
    return merged


def reviewed(merged, capture="graybox.png"):
    for item in merged["nodes"].values():
        item.setdefault("review", capture)
    return merged


class SceneTreeTests(unittest.TestCase):
    def check_result(self, expected, message):
        with redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as exit_:
            self.tracer.runfunc(runpy.run_path, str(HELPER), run_name="__main__")
        result = json.loads(output.getvalue())
        self.assertEqual(exit_.exception.code, expected, result)
        self.assertIn(message, result["reason"], result)
        return result

    def invoke(self, directory, before, proposal, expected, message, extra_args=()):
        previous, target = (directory / name for name in ("scene_tree.json", "proposal.json"))
        previous.write_text(json.dumps(before), encoding="utf-8")
        target.write_text(json.dumps(proposal), encoding="utf-8")
        args = [str(HELPER), str(previous), str(target), *extra_args]
        with patch.object(sys, "argv", args):
            return self.check_result(expected, message)

    def final(self, directory, reviewed_tree, expected, message, extra_args=()):
        path = directory / "scene_tree.json"
        path.write_text(json.dumps(reviewed_tree), encoding="utf-8")
        args = [str(HELPER), str(path), "--final", *extra_args]
        with patch.object(sys, "argv", args):
            return self.check_result(expected, message)

    def base_root(self, planned=("wall", "teacher")):
        return tree({"scene": node(None, "scene", planned=list(planned),
                                   review="graybox.png", size=(800, 600),
                                   limits=constraints(detail_budget=2.0))})

    def l1_children(self):
        return [child("scene", "wall", priority="supporting", size=(200, 300),
                      planned=["window"], limits=constraints(detail_budget=0.4)),
                child("scene", "teacher", size=(120, 160), planned=["face", "hand"],
                      limits=constraints(detail_budget=1.5))]

    def teacher_batch(self):
        return batch("teacher", [
            child("teacher", "face", size=(40, 40), planned=["eye"]),
            child("teacher", "hand", priority="supporting", size=(30, 30),
                  atomic=True, limits=constraints(detail_budget=0.4)),
        ])

    def face_batch(self):
        return batch("face", [child("face", "eye", size=(20, 20), atomic=True)])

    def art_entries(self, tree_obj, scores=None, justification=True):
        scores = scores or {dim: 1 for dim in
                            ("composition", "value_color", "light_material",
                             "narrative", "detail_hierarchy", "style_coherence")}
        entries = []
        heroes = [name for name, item in tree_obj["nodes"].items()
                  if item["priority"] == "hero"]
        for target in [*heroes, "whole_frame"]:
            entry = {"capture": "graybox.png", "node_id": target,
                     "first_read": f"{target} reads first", "focal_path": "scene -> focus",
                     "value_structure": "dark mass anchors the lower third",
                     "color_and_light": "warm key light follows the global vector",
                     "material_and_detail": "hero surfaces carry visible wear",
                     "narrative_and_mood": "a lived-in classroom at morning",
                     "issues": [], "scores": dict(scores), "next_action": "final"}
            if any(value == 2 for value in scores.values()) and justification:
                entry["justification"] = "The capture shows the claimed evidence."
            entries.append(entry)
        return {"reviews": entries}

    def test_protocol(self):
        self.tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "graybox.png").write_bytes(PNG)
            (directory / "before.png").write_bytes(PNG)
            (directory / "after.png").write_bytes(PNG)
            root = self.base_root()
            proposal = batch("scene", self.l1_children())
            result = self.invoke(directory, root, proposal, 0, "batch")
            self.assertEqual(result["warnings"], [])
            layout = reviewed(apply_batch(root, proposal))
            self.invoke(directory, layout, self.teacher_batch(), 0, "teacher")
            mid = reviewed(apply_batch(layout, self.teacher_batch()))
            self.invoke(directory, mid, self.face_batch(), 0, "face")
            done = reviewed(apply_batch(mid, self.face_batch()))
            # polish pass on an approved node
            self.invoke(directory, done, polish("scene", style_patch=" warmer rim light"),
                        0, "polish")
            self.check_rejections(directory, root, layout)
            self.check_scale_density(directory, root)
            self.check_polish(directory, done)
            self.check_warnings(directory, root)
            self.check_strict(directory, root)
            self.check_priority(directory, layout)
            self.check_invalid_inputs(directory, root)
            self.check_completion(directory, done)
            self.invoke(directory, root, proposal, 0, "batch", ["--depth", "4"])
            self.invoke(directory, root, proposal, 1, "requested", ["--depth", "6"])
            self.assert_coverage(directory)

    def check_rejections(self, directory, root, layout):
        wrong_type = batch("scene", self.l1_children())
        wrong_type["proposal_type"] = "single"
        self.invoke(directory, root, wrong_type, 1, "proposal_type")

        missing_parent = batch("ghost", self.l1_children())
        self.invoke(directory, root, missing_parent, 1, "parent")

        unapproved = self.base_root()
        del unapproved["nodes"]["scene"]["review"]
        self.invoke(directory, unapproved, batch("scene", self.l1_children()), 1, "review")

        missing_id = batch("scene", self.l1_children()[:1])
        self.invoke(directory, root, missing_id, 1, "planned")

        extra_id = batch("scene", self.l1_children() + [child("scene", "extra", atomic=True)])
        self.invoke(directory, root, extra_id, 1, "planned")

        duplicated = batch("scene", self.l1_children()[:1] * 2)
        self.invoke(directory, root, duplicated, 1, "duplicate")

        foreign = batch("scene", self.l1_children())
        foreign["children"][0]["parent"] = "teacher"
        self.invoke(directory, root, foreign, 1, "parent")

        pre_reviewed = batch("scene", self.l1_children())
        pre_reviewed["children"][0]["review"] = "graybox.png"
        self.invoke(directory, root, pre_reviewed, 1, "review")

        restyled = batch("scene", self.l1_children())
        del restyled["children"][0]["style"]["value_key"]
        self.invoke(directory, root, restyled, 1, "global_style")

        noted = batch("scene", self.l1_children())
        noted["children"][0]["style"]["node_material_note"] = "extra chalk dust"
        self.invoke(directory, root, noted, 0, "batch")

        for limits, reason in (
            (constraints(max_children=12), "max_children"),
            (constraints(min_child_size=20), "min_child_size"),
            (constraints(detail_budget=2.0), "detail_budget"),
            (constraints(spatial_relation="hover"), "spatial_relation"),
        ):
            loosened = batch("scene", self.l1_children())
            loosened["children"][0]["constraints"] = limits
            self.invoke(directory, root, loosened, 1, reason)

        rooted_forbidden = self.base_root()
        rooted_forbidden["nodes"]["scene"]["constraints"]["forbidden_materials"] = ["wood"]
        loosened = batch("scene", self.l1_children())
        loosened["children"][0]["constraints"] = constraints()
        self.invoke(directory, rooted_forbidden, loosened, 1, "forbidden")

        no_intent = batch("scene", self.l1_children())
        del no_intent["children"][1]["art_intent"]
        self.invoke(directory, root, no_intent, 1, "art_intent")

        no_scale = batch("scene", self.l1_children())
        del no_scale["children"][0]["semantic_scale"]
        self.invoke(directory, root, no_scale, 1, "semantic_scale")

        no_detail = batch("scene", self.l1_children())
        del no_detail["children"][0]["detail_contributed"]
        self.invoke(directory, root, no_detail, 1, "detail_contributed")

        copied_detail = batch("scene", self.l1_children())
        copied_detail["children"][0]["detail_contributed"] = {
            "new_structures": ["scene-s"], "new_materials": [],
            "new_micro_elements": ["scene-m"]}
        self.invoke(directory, root, copied_detail, 1, "detail_contributed")

        desk_root = tree({"scene": node(None, "scene", planned=["desk_a", "desk_b"],
                                        review="graybox.png", size=(800, 600),
                                        limits=constraints(detail_budget=2.0))})
        twins = batch("scene", [child("scene", "desk_a", role="desk", atomic=True,
                                      limits=constraints(detail_budget=0.4)),
                                child("scene", "desk_b", role="desk", atomic=True,
                                      limits=constraints(detail_budget=0.4))])
        self.invoke(directory, desk_root, twins, 1, "variation_from_sibling")
        varied = batch("scene", [child("scene", "desk_a", role="desk", atomic=True,
                                       variation="rotation: 15deg",
                                       limits=constraints(detail_budget=0.4)),
                                 child("scene", "desk_b", role="desk", atomic=True,
                                       variation="rotation: 15deg",
                                       limits=constraints(detail_budget=0.4))])
        self.invoke(directory, desk_root, varied, 1, "variation_from_sibling")
        distinct = batch("scene", [child("scene", "desk_a", role="desk", atomic=True,
                                         variation="rotation: 15deg",
                                         limits=constraints(detail_budget=0.4)),
                                   child("scene", "desk_b", role="desk", atomic=True,
                                         variation="color: palette[0]",
                                         limits=constraints(detail_budget=0.4))])
        self.invoke(directory, desk_root, distinct, 0, "batch")

        tiny = batch("scene", [child("scene", "speck", size=(20, 60))])
        speck_root = self.base_root(planned=("speck",))
        self.invoke(directory, speck_root, tiny, 1, "atomic")

        blob_root = self.base_root(planned=("blob",))
        unplanned = batch("scene", [child("scene", "blob", size=(120, 80))])
        self.invoke(directory, blob_root, unplanned, 1, "planned_children")

        seed_root = self.base_root(planned=("seed",))
        atomic_planned = batch("scene", [child("scene", "seed", atomic=True,
                                               planned=["sprout"])])
        self.invoke(directory, seed_root, atomic_planned, 1, "atomic")

        crowd_root = self.base_root(planned=("crowd",))
        over_max = batch("scene", [child("scene", "crowd", size=(60, 60),
                                         planned=[f"kid{i}" for i in range(10)],
                                         limits=constraints(max_children=9,
                                                            detail_budget=0.8))])
        self.invoke(directory, crowd_root, over_max, 1, "max_children")

        rich_root = self.base_root(planned=("solo",))
        over_budget = batch("scene", [child("scene", "solo", size=(60, 60), atomic=True,
                                            limits=constraints(detail_budget=2.5))])
        self.invoke(directory, rich_root, over_budget, 1, "detail_budget")

        uneven = batch("scene", [
            child("scene", "wall", priority="supporting", size=(200, 300),
                  planned=["window"], limits=constraints(detail_budget=0.6)),
            child("scene", "teacher", size=(120, 160), planned=["face", "hand"],
                  limits=constraints(detail_budget=0.5))])
        self.invoke(directory, self.base_root(), uneven, 1, "hero density")

        already = apply_batch(root, batch("scene", self.l1_children()))
        self.invoke(directory, already, batch("scene", self.l1_children()), 1, "planned")

        for field, value, reason in (
            ("size", [True, 80], "size"),
            ("position", ["left", 0], "position"),
            ("priority", "background", "priority"),
            ("atomic", 1, "atomic"),
            ("role", "", "role"),
        ):
            broken = batch("scene", self.l1_children())
            broken["children"][0][field] = value
            self.invoke(directory, root, broken, 1, reason)

        missing_review = batch("scene", self.l1_children())
        missing_review["children"][0]["review"] = "missing.png"
        self.invoke(directory, root, missing_review, 1, "review")

        (directory / "notes.png").write_text("not an image", encoding="utf-8")
        text_root = self.base_root()
        text_root["nodes"]["scene"]["review"] = "notes.png"
        self.invoke(directory, text_root, batch("scene", self.l1_children()), 1, "image")

        escaped = batch("scene", self.l1_children())
        escaped["children"][0]["review"] = "../outside.png"
        self.invoke(directory, root, escaped, 1, "review")

        malformed = directory / "malformed.json"
        malformed.write_text('{"nodes": {}, "nodes": {}}', encoding="utf-8")
        with patch.object(sys, "argv", [str(HELPER), str(malformed), str(malformed)]):
            self.check_result(1, "duplicate")

    def check_scale_density(self, directory, root):
        micro_parent = tree({"scene": node(None, "scene", planned=["drawer"],
                                           review="graybox.png", scale="micro",
                                           atomic=False, size=(60, 60),
                                           limits=constraints(detail_budget=1.0))})
        big_child = batch("scene", [child("scene", "drawer", size=(40, 40),
                                          scale="meso")])
        self.invoke(directory, micro_parent, big_child, 1, "micro")

        macro_root = tree({"scene": node(None, "scene", planned=["bolt"],
                                         review="graybox.png", scale="macro",
                                         size=(800, 600),
                                         limits=constraints(detail_budget=1.0))})
        micro_child = batch("scene", [child("scene", "bolt", size=(20, 20), atomic=True,
                                            scale="micro")])
        result = self.invoke(directory, macro_root, micro_child, 0, "batch")
        self.assertTrue(any("macro" in warning for warning in result["warnings"]), result)

        over_sum = batch("scene", [
            child("scene", "wall", priority="supporting", size=(200, 300),
                  planned=["window"], limits=constraints(detail_budget=0.4)),
            child("scene", "teacher", size=(120, 160), planned=["face"],
                  limits=constraints(detail_budget=1.5))])
        small_root = self.base_root()
        small_root["nodes"]["scene"]["constraints"]["detail_budget"] = 1.0
        self.invoke(directory, small_root, over_sum, 1, "detail_budget")

    def check_polish(self, directory, done):
        (directory / "before.png").write_bytes(PNG)
        (directory / "after.png").write_bytes(PNG)
        no_captures = polish("scene", style_patch=" rim light")
        no_captures["after"] = "absent.png"
        self.invoke(directory, done, no_captures, 1, "before and after")

        structural = polish("scene", style_patch=" rim light")
        structural["children"] = [child("scene", "extra")]
        self.invoke(directory, done, structural, 1, "structure")

        unapproved = deepcopy(done)
        del unapproved["nodes"]["scene"]["review"]
        self.invoke(directory, unapproved,
                    polish("scene", style_patch=" rim light"), 1, "review")

        patchless = polish("scene")
        patchless.pop("style_patch", None)
        self.invoke(directory, done, patchless, 1, "patch")

        no_review = polish("scene", style_patch=" rim light")
        no_review.pop("art_review")
        self.invoke(directory, done, no_review, 1, "art_review")

    def check_warnings(self, directory, root):
        crowded = self.base_root(planned=("a", "b"))
        crowded["nodes"]["scene"]["size"] = (120, 80)
        proposal = batch("scene", [child("scene", "a", size=(80, 80), atomic=True),
                                   child("scene", "b", size=(80, 80), atomic=True)])
        result = self.invoke(directory, crowded, proposal, 0, "batch")
        self.assertTrue(any("area" in warning for warning in result["warnings"]), result)

        spilled = self.base_root(planned=("solo",))
        spilled["nodes"]["scene"]["size"] = (120, 80)
        spilled["nodes"]["scene"]["constraints"]["detail_budget"] = 1.0
        spacer = child("scene", "solo", size=(40, 40), atomic=True)
        spacer["position"] = [110, 0]
        result = self.invoke(directory, spilled, batch("scene", [spacer]), 0, "batch")
        self.assertTrue(any("outside" in warning for warning in result["warnings"]), result)

        dense = tree({"scene": node(None, "scene", planned=["a"], review="graybox.png",
                                    size=(120, 80),
                                    limits=constraints(detail_budget=1.0))},
                     child_density_max=0.5)
        result = self.invoke(directory, dense, batch("scene", [
            child("scene", "a", size=(40, 40), atomic=True)]), 0, "batch")
        self.assertTrue(any("density" in warning for warning in result["warnings"]), result)

        backdrop = tree({"scene": node(None, "scene", planned=["front", "back"],
                                       review="graybox.png", size=(800, 600),
                                       limits=constraints(detail_budget=2.0))})
        proposal = batch("scene", [
            child("scene", "front", size=(100, 100), atomic=True,
                  limits=constraints(detail_budget=0.3)),
            child("scene", "back", size=(100, 100), atomic=True,
                  limits=constraints(detail_budget=0.6, spatial_relation="background"))])
        result = self.invoke(directory, backdrop, proposal, 0, "batch")
        self.assertTrue(any("background density" in warning for warning in result["warnings"]),
                        result)

    def check_strict(self, directory, root):
        strict = tree({"scene": node(None, "scene", planned=("a", "b"),
                                     review="graybox.png", size=(120, 80),
                                     limits=constraints(detail_budget=2.0))},
                      strict_warnings=True)
        proposal = batch("scene", [child("scene", "a", size=(80, 80), atomic=True),
                                   child("scene", "b", size=(80, 80), atomic=True)])
        self.invoke(directory, strict, proposal, 1, "warning")

    def check_priority(self, directory, layout):
        wall_target = batch("wall", [child("wall", "window", priority="supporting",
                                           size=(60, 60), atomic=True,
                                           limits=constraints(detail_budget=0.4))])
        self.invoke(directory, layout, wall_target, 1, "teacher")
        advanced = reviewed(apply_batch(layout, self.teacher_batch()))
        self.invoke(directory, advanced, wall_target, 1, "face")
        done = reviewed(apply_batch(advanced, self.face_batch()))
        self.invoke(directory, done, wall_target, 0, "wall")

    def check_invalid_inputs(self, directory, root):
        for previous, reason in (([], "object"), ({}, "global_style"),
                                 (dict(root, max_depth=True), "max_depth"),
                                 (dict(root, nodes={}), "root")):
            self.invoke(directory, previous, batch("scene", self.l1_children()), 1, reason)

        thin_style = deepcopy(root)
        del thin_style["global_style"]["focal_priority"]
        self.invoke(directory, thin_style, batch("scene", self.l1_children()),
                    1, "global_style")

        broken = deepcopy(root)
        broken["nodes"]["scene"]["planned_children"] = ["wall", "wall"]
        self.invoke(directory, broken, batch("scene", self.l1_children()),
                    1, "planned_children")

        capped = tree({"scene": node(None, "scene", planned=["l1"],
                                     review="graybox.png", size=(400, 400),
                                     limits=constraints(detail_budget=2.0)),
                       "l1": node("scene", "l1", planned=["l2"], size=(100, 100),
                                  limits=constraints(detail_budget=1.0))},
                      max_depth=1)
        self.invoke(directory, capped, batch("scene", [
            child("scene", "l1", planned=["l2"], size=(100, 100),
                  limits=constraints(detail_budget=1.0))]), 1, "terminal")

    def chain(self, depth=4):
        nodes = {"scene": node(None, "scene", planned=["l1"], review="graybox.png",
                               role="scene")}
        parent = "scene"
        for level in range(1, depth + 1):
            name = f"l{level}"
            nxt = f"l{level + 1}" if level < depth else None
            nodes[name] = node(parent, name, role=f"level{level}", size=(100, 100),
                               atomic=nxt is None, planned=[nxt] if nxt else [],
                               review="graybox.png")
            parent = name
        return tree(nodes)

    def check_completion(self, directory, done):
        complete = self.chain()
        complete["nodes"]["scene"]["constraints"]["detail_budget"] = 2.0
        for level in range(1, 5):
            complete["nodes"][f"l{level}"]["constraints"]["detail_budget"] = 0.8
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(complete)), encoding="utf-8")
        self.final(directory, complete, 0, "Reached L4", ["--depth", "4"])

        missing_reviews = deepcopy(complete)
        (directory / "art_review.json").unlink()
        self.final(directory, missing_reviews, 1, "art_review", ["--depth", "4"])
        scored = {dim: 1 for dim in ("composition", "value_color", "light_material",
                                     "narrative", "detail_hierarchy", "style_coherence")}
        scored["composition"] = 2
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(missing_reviews, scores=scored,
                                        justification=False)), encoding="utf-8")
        result = self.final(directory, missing_reviews, 0, "Reached L4", ["--depth", "4"])
        self.assertTrue(any("justification" in warning for warning in result["warnings"]),
                        result)

        low_score = self.art_entries(complete)
        low_score["reviews"][0]["scores"]["composition"] = 0
        (directory / "art_review.json").write_text(json.dumps(low_score), encoding="utf-8")
        self.final(directory, complete, 1, "score below 1", ["--depth", "4"])

        hero_missing = self.art_entries(complete)
        hero_missing["reviews"] = [entry for entry in hero_missing["reviews"]
                                   if entry["node_id"] != "whole_frame"]
        (directory / "art_review.json").write_text(json.dumps(hero_missing), encoding="utf-8")
        self.final(directory, complete, 1, "art review", ["--depth", "4"])

        quiet = tree({"scene": node(None, "scene", planned=["w"], review="graybox.png",
                                    limits=constraints(detail_budget=2.0)),
                      "w": node("scene", "w", priority="supporting", atomic=True,
                                review="graybox.png")}, max_depth=1)
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(quiet)), encoding="utf-8")
        result = self.final(directory, quiet, 0, "Reached L1", ["--depth", "1"])
        self.assertTrue(any("supporting" in warning for warning in result["warnings"]),
                        result)

        pending = tree({"scene": node(None, "scene", planned=["x", "y"],
                                      review="graybox.png", role="scene",
                                      limits=constraints(detail_budget=2.0)),
                        "x": node("scene", "x", role="cx", size=(100, 100),
                                  planned=["x1"], review="graybox.png"),
                        "x1": node("x", "x1", role="cx1", size=(100, 100),
                                   planned=["x2"], review="graybox.png"),
                        "x2": node("x1", "x2", role="cx2", size=(100, 100),
                                   planned=["x3"], review="graybox.png"),
                        "x3": node("x2", "x3", role="cx3", size=(100, 100),
                                   atomic=True, review="graybox.png"),
                        "y": node("scene", "y", role="cy", size=(100, 100),
                                  planned=["y1"], review="graybox.png")})
        (directory / "art_review.json").write_text(json.dumps({"reviews": []}),
                                                   encoding="utf-8")
        self.final(directory, pending, 1, "expand y", ["--depth", "4"])

        branched = tree({
            "scene": node(None, "scene", planned=["a1", "b1"], review="graybox.png",
                          role="scene", limits=constraints(detail_budget=2.0)),
            "a1": node("scene", "a1", role="branchA", size=(100, 100), planned=["a2"],
                       review="graybox.png"),
            "a2": node("a1", "a2", role="branchA2", size=(100, 100), planned=["a3"],
                       review="graybox.png"),
            "a3": node("a2", "a3", role="branchA3", size=(100, 100), planned=["a4"],
                       review="graybox.png"),
            "a4": node("a3", "a4", role="branchA4", size=(100, 100), atomic=True,
                       review="graybox.png"),
            "b1": node("scene", "b1", role="quietBackdrop", size=(100, 100),
                       planned=[], review="graybox.png",
                       leaf_reason="One quiet background element is sufficient here.")})
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(branched)), encoding="utf-8")
        self.final(directory, branched, 0, "Reached L4", ["--depth", "4"])

        short = self.chain(depth=2)
        short["nodes"]["scene"]["constraints"]["detail_budget"] = 2.0
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(short)), encoding="utf-8")
        self.final(directory, short, 1, "short", ["--depth", "4"])

        mismatch = self.chain(depth=3)
        mismatch["max_depth"] = 3
        self.final(directory, mismatch, 1, "requested", ["--depth", "4"])
        self.final(directory, mismatch, 1, "requested")
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(mismatch)), encoding="utf-8")
        self.final(directory, mismatch, 0, "Reached L3", ["--depth", "3"])

        no_review = self.chain()
        del no_review["nodes"]["l2"]["review"]
        self.final(directory, no_review, 1, "review", ["--depth", "4"])

        unplanned = self.chain()
        del unplanned["nodes"]["scene"]["planned_children"]
        self.final(directory, unplanned, 1, "planned_children", ["--depth", "4"])

        copied = self.chain()
        copied["nodes"]["l2"]["detail_contributed"] = {
            "new_structures": ["scene-s"], "new_materials": [],
            "new_micro_elements": ["scene-m"]}
        self.final(directory, copied, 1, "detail_contributed", ["--depth", "4"])

        twins = tree({"scene": node(None, "scene", planned=["s1", "s2"],
                                    review="graybox.png", role="scene",
                                    limits=constraints(detail_budget=2.0))})
        for sibling in ("s1", "s2"):
            twins["nodes"][sibling] = node("scene", sibling, role="twin", atomic=True,
                                           review="graybox.png")
        (directory / "art_review.json").write_text(
            json.dumps(self.art_entries(twins)), encoding="utf-8")
        self.final(directory, twins, 1, "variation_from_sibling", ["--depth", "4"])

    def assert_coverage(self, directory):
        hits = {key: count for key, count in self.tracer.results().counts.items()
                if key[0] == str(HELPER)}
        trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=directory)
        listing, = directory.glob("*.cover")
        lines = listing.read_text(encoding="utf-8").splitlines()
        covered = sum(bool(re.match(r"^\s*\d+:", line)) for line in lines)
        missed = [i for i, line in enumerate(lines, 1) if line.startswith(">>>>>>")]
        total = covered + len(missed)
        print(f"Scene gate executable lines: {covered}/{total} ({covered / total:.2%})")
        self.assertGreater(covered * 100, total * 95, missed)


if __name__ == "__main__":
    unittest.main()
