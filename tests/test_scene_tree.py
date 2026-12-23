"""Exercise the recursive scene gate (rev 5 breadth_batch contract) through its CLI."""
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
STYLE = {"light_vector": [1, -1, 0], "palette": ["#FCF2DB", "#2C403B"]}


def constraints(**overrides):
    base = {"max_children": 8, "min_child_size": 24,
            "forbidden_materials": [], "spatial_relation": "inside"}
    base.update(overrides)
    return deepcopy(base)


def detail(seed):
    return {"new_structures": [f"{seed}-structure"], "new_materials": [],
            "new_micro_elements": [f"{seed}-micro"]}


def node(parent, name, role=None, priority="hero", size=(120, 80), atomic=False,
         planned=(), variation=None, limits=None, review=None, **extra):
    item = {
        "parent": parent,
        "role": role or name,
        "priority": priority,
        "position": [0, 0],
        "size": list(size),
        "atomic": atomic,
        "style": deepcopy(STYLE),
        "constraints": constraints() if limits is None else deepcopy(limits),
        "detail_contributed": detail(name),
        "planned_children": list(planned),
        "variation_from_sibling": variation,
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
                                   review="graybox.png", size=(800, 600))})

    def l1_children(self):
        return [child("scene", "wall", priority="supporting", size=(200, 300),
                      planned=["window"]),
                child("scene", "teacher", size=(120, 160), planned=["face", "hand"])]

    def test_protocol(self):
        self.tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "graybox.png").write_bytes(b"fixture capture")
            root = self.base_root()
            proposal = batch("scene", self.l1_children())
            result = self.invoke(directory, root, proposal, 0, "batch")
            self.assertEqual(result["warnings"], [])
            layout = reviewed(apply_batch(root, proposal))
            self.invoke(directory, layout, batch("teacher", [
                child("teacher", "face", size=(40, 40), planned=["eye"]),
                child("teacher", "hand", priority="supporting", size=(30, 30), atomic=True),
            ]), 0, "teacher")
            mid = reviewed(apply_batch(layout, batch("teacher", [
                child("teacher", "face", size=(40, 40), planned=["eye"]),
                child("teacher", "hand", priority="supporting", size=(30, 30), atomic=True),
            ])))
            self.invoke(directory, mid, batch("face", [
                child("face", "eye", size=(20, 20), atomic=True),
            ]), 0, "face")
            self.check_rejections(directory, root, layout)
            self.check_warnings(directory, root)
            self.check_strict(directory, root)
            self.check_priority(directory, layout)
            self.check_invalid_inputs(directory, root)
            self.check_completion(directory)
            self.invoke(directory, root, proposal, 0, "batch", ["--depth", "4"])
            self.invoke(directory, root, proposal, 1, "requested", ["--depth", "6"])
            self.assert_coverage(directory)

    def check_rejections(self, directory, root, layout):
        wrong_type = batch("scene", self.l1_children())
        wrong_type["proposal_type"] = "single"
        self.invoke(directory, root, wrong_type, 1, "breadth_batch")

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
        restyled["children"][0]["style"] = {"light_vector": [-1, 1, 0],
                                            "palette": STYLE["palette"]}
        self.invoke(directory, root, restyled, 1, "global_style")

        for label, limits, reason in (
            ("loose max", constraints(max_children=12), "max_children"),
            ("loose size", constraints(min_child_size=20), "min_child_size"),
            ("loose forbidden", constraints(forbidden_materials=[]), "forbidden"),
            ("bad spatial", constraints(spatial_relation="hover"), "spatial_relation"),
        ):
            loosened = batch("scene", self.l1_children())
            loosened["children"][0]["constraints"] = limits
            if label == "loose forbidden":
                rooted = self.base_root()
                rooted["nodes"]["scene"]["constraints"]["forbidden_materials"] = ["wood"]
                loosened = batch("scene", self.l1_children())
                loosened["children"][0]["constraints"] = constraints(forbidden_materials=[])
                self.invoke(directory, rooted, loosened, 1, reason)
                continue
            self.invoke(directory, root, loosened, 1, reason)

        no_detail = batch("scene", self.l1_children())
        del no_detail["children"][0]["detail_contributed"]
        self.invoke(directory, root, no_detail, 1, "detail_contributed")

        copied_detail = batch("scene", self.l1_children())
        copied_detail["children"][0]["detail_contributed"] = detail("scene")
        self.invoke(directory, root, copied_detail, 1, "detail_contributed")

        empty_detail = batch("scene", self.l1_children())
        empty_detail["children"][0]["detail_contributed"] = {
            "new_structures": [], "new_materials": [], "new_micro_elements": []}
        self.invoke(directory, root, empty_detail, 1, "detail_contributed")

        desk_root = tree({"scene": node(None, "scene", planned=["desk_a", "desk_b"],
                                        review="graybox.png", size=(800, 600))})
        twins = batch("scene", [child("scene", "desk_a", role="desk", atomic=True),
                                child("scene", "desk_b", role="desk", atomic=True)])
        self.invoke(directory, desk_root, twins, 1, "variation_from_sibling")
        varied = batch("scene", [child("scene", "desk_a", role="desk", atomic=True,
                                       variation="rotation: 15deg"),
                                 child("scene", "desk_b", role="desk", atomic=True,
                                       variation="rotation: 15deg")])
        self.invoke(directory, desk_root, varied, 1, "variation_from_sibling")
        distinct = batch("scene", [child("scene", "desk_a", role="desk", atomic=True,
                                         variation="rotation: 15deg"),
                                   child("scene", "desk_b", role="desk", atomic=True,
                                         variation="color: palette[0]")])
        self.invoke(directory, desk_root, distinct, 0, "batch")

        tiny = batch("scene", [child("scene", "speck", size=(20, 60))])
        rooted = self.base_root(planned=("speck",))
        self.invoke(directory, rooted, tiny, 1, "atomic")

        blob_root = self.base_root(planned=("blob",))
        unplanned = batch("scene", [child("scene", "blob", size=(120, 80))])
        self.invoke(directory, blob_root, unplanned, 1, "planned_children")

        atomic_planned = batch("scene", [child("scene", "seed", atomic=True,
                                               planned=["sprout"])])
        rooted = self.base_root(planned=("seed",))
        self.invoke(directory, rooted, atomic_planned, 1, "atomic")

        over_max = batch("scene", [child("scene", "crowd", size=(60, 60),
                                         planned=[f"kid{i}" for i in range(10)],
                                         limits=constraints(max_children=9))])
        rooted = self.base_root(planned=("crowd",))
        self.invoke(directory, rooted, over_max, 1, "max_children")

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

        escaped = batch("scene", self.l1_children())
        escaped["children"][0]["review"] = "../outside.png"
        self.invoke(directory, root, escaped, 1, "review")

        absolute = batch("scene", self.l1_children())
        absolute["children"][0]["review"] = str(directory / "graybox.png")
        self.invoke(directory, root, absolute, 1, "review")

        malformed = directory / "malformed.json"
        malformed.write_text('{"nodes": {}, "nodes": {}}', encoding="utf-8")
        with patch.object(sys, "argv", [str(HELPER), str(malformed), str(malformed)]):
            self.check_result(1, "duplicate")

    def check_warnings(self, directory, root):
        crowded = self.base_root(planned=("a", "b"))
        crowded["nodes"]["scene"]["size"] = (120, 80)
        proposal = batch("scene", [child("scene", "a", size=(80, 80), atomic=True),
                                   child("scene", "b", size=(80, 80), atomic=True)])
        result = self.invoke(directory, crowded, proposal, 0, "batch")
        self.assertTrue(any("area" in warning for warning in result["warnings"]), result)

        spilled = self.base_root(planned=("solo",))
        spilled["nodes"]["scene"]["size"] = (120, 80)
        spacer = child("scene", "solo", size=(40, 40), atomic=True)
        spacer["position"] = [110, 0]
        result = self.invoke(directory, spilled, batch("scene", [spacer]), 0, "batch")
        self.assertTrue(any("outside" in warning for warning in result["warnings"]), result)

        dense = tree({"scene": node(None, "scene", planned=["a"], review="graybox.png",
                                    size=(120, 80))}, child_density_max=0.5)
        result = self.invoke(directory, dense, batch("scene", [
            child("scene", "a", size=(40, 40), atomic=True)]), 0, "batch")
        self.assertTrue(any("density" in warning for warning in result["warnings"]), result)

    def check_strict(self, directory, root):
        strict = tree({"scene": node(None, "scene", planned=("a", "b"),
                                     review="graybox.png", size=(120, 80))},
                      strict_warnings=True)
        proposal = batch("scene", [child("scene", "a", size=(80, 80), atomic=True),
                                   child("scene", "b", size=(80, 80), atomic=True)])
        self.invoke(directory, strict, proposal, 1, "warning")

    def check_priority(self, directory, layout):
        wall_target = batch("wall", [child("wall", "window", size=(60, 60), atomic=True)])
        # Hero branch unfinished: the supporting region must wait.
        self.invoke(directory, layout, wall_target, 1, "teacher")
        teacher_batch = batch("teacher", [
            child("teacher", "face", size=(40, 40), planned=["eye"]),
            child("teacher", "hand", priority="supporting", size=(30, 30), atomic=True),
        ])
        advanced = reviewed(apply_batch(layout, teacher_batch))
        self.invoke(directory, advanced, wall_target, 1, "face")
        done = reviewed(apply_batch(advanced, batch("face", [
            child("face", "eye", size=(20, 20), atomic=True)])))
        self.invoke(directory, done, wall_target, 0, "wall")

    def check_invalid_inputs(self, directory, root):
        for previous, reason in (([], "object"), ({}, "global_style"),
                                 (dict(root, max_depth=True), "max_depth"),
                                 (dict(root, nodes={}), "root")):
            self.invoke(directory, previous, batch("scene", self.l1_children()), 1, reason)

    def chain(self, depth=4):
        nodes = {"scene": node(None, "scene", planned=["l1"], review="graybox.png",
                               role="scene")}
        parent = "scene"
        for level in range(1, depth + 1):
            name = f"l{level}"
            nxt = f"l{level + 1}" if level < depth else None
            nodes[name] = node(parent, name, role=f"level{level}",
                               size=(100, 100), atomic=nxt is None,
                               planned=[nxt] if nxt else [], review="graybox.png")
            parent = name
        return tree(nodes)

    def check_completion(self, directory):
        complete = self.chain()
        self.final(directory, complete, 0, "Reached L4", ["--depth", "4"])

        pending = tree({"scene": node(None, "scene", planned=["x", "y"],
                                      review="graybox.png", role="scene"),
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
        self.final(directory, pending, 1, "expand y", ["--depth", "4"])

        branched = tree({
            "scene": node(None, "scene", planned=["a1", "b1"], review="graybox.png",
                          role="scene"),
            "a1": node("scene", "a1", role="branchA", size=(100, 100), planned=["a2"],
                       review="graybox.png"),
            "a2": node("a1", "a2", role="branchA2", size=(100, 100), planned=["a3"],
                       review="graybox.png"),
            "a3": node("a2", "a3", role="branchA3", size=(100, 100), planned=["a4"],
                       review="graybox.png"),
            "a4": node("a3", "a4", role="branchA4", size=(100, 100), atomic=True,
                       review="graybox.png"),
            "b1": node("scene", "b1", role="quietBackdrop", size=(100, 100), atomic=False,
                       planned=[], review="graybox.png",
                       leaf_reason="One quiet background element is sufficient here.",
                       ),
        })
        self.final(directory, branched, 0, "Reached L4", ["--depth", "4"])

        short = self.chain(depth=2)
        self.final(directory, short, 1, "short", ["--depth", "4"])

        mismatch = self.chain(depth=3)
        mismatch["max_depth"] = 3
        self.final(directory, mismatch, 1, "requested", ["--depth", "4"])
        self.final(directory, mismatch, 1, "requested")
        self.final(directory, mismatch, 0, "Reached L3", ["--depth", "3"])

        no_review = self.chain()
        del no_review["nodes"]["l2"]["review"]
        self.final(directory, no_review, 1, "review", ["--depth", "4"])

        unplanned = self.chain()
        del unplanned["nodes"]["scene"]["planned_children"]
        self.final(directory, unplanned, 1, "planned_children", ["--depth", "4"])

        copied = self.chain()
        copied["nodes"]["l2"]["detail_contributed"] = detail("scene")
        self.final(directory, copied, 1, "detail_contributed", ["--depth", "4"])

        twins = tree({"scene": node(None, "scene", planned=["s1", "s2"],
                                    review="graybox.png", role="scene")})
        for sibling in ("s1", "s2"):
            twins["nodes"][sibling] = node("scene", sibling, role="twin", atomic=True,
                                           review="graybox.png")
        self.final(directory, twins, 1, "variation_from_sibling", ["--depth", "4"])

        loosened = self.chain()
        loosened["nodes"]["l1"]["constraints"] = constraints(max_children=9)
        self.final(directory, loosened, 1, "max_children", ["--depth", "4"])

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
