"""Exercise the recursive scene gate through its CLI."""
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


def node(parent, priority="hero", size=(120, 80), atomic=False):
    return {"parent": parent, "priority": priority, "position": [0, 0], "size": list(size),
            "atomic": atomic, "style": deepcopy(STYLE)}


class SceneTreeTests(unittest.TestCase):
    def invoke(self, directory, before, after, expected, message):
        previous, proposal = (directory / name for name in ("scene_tree.json", "proposal.json"))
        previous.write_text(json.dumps(before), encoding="utf-8")
        proposal.write_text(json.dumps(after), encoding="utf-8")
        with patch.object(sys, "argv", [str(HELPER), str(previous), str(proposal)]):
            self.check_result(expected, message)

    def check_result(self, expected, message):
        with redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as exit_:
            self.tracer.runfunc(runpy.run_path, str(HELPER), run_name="__main__")
        result = json.loads(output.getvalue())
        self.assertEqual(exit_.exception.code, expected, result)
        self.assertIn(message, result["reason"])

    def test_protocol(self):
        self.tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "graybox.png").write_bytes(b"fixture capture")
            root = {"global_style": STYLE, "nodes": {"scene": node(None)}}
            root["nodes"]["scene"]["review"] = "graybox.png"
            layout = deepcopy(root)
            layout["nodes"].update({"wall": node("scene", "supporting"),
                                    "teacher": node("scene")})
            self.invoke(directory, root, layout, 0, "scene")
            approved = deepcopy(layout)
            for item in approved["nodes"].values():
                item["review"] = "graybox.png"
            details = deepcopy(approved)
            details["nodes"]["face"] = node("teacher", size=(24, 24))
            self.invoke(directory, approved, details, 0, "teacher")
            self.check_rejections(directory, root, layout, approved, details)
            self.check_stops(directory, details)
            self.check_priority(directory, details)
            self.check_invalid_inputs(directory, root, layout)
            self.check_completion(directory, root)
            root["nodes"]["scene"]["planned_children"] = ["wall", "teacher", "desk"]
            layout["nodes"]["scene"] = deepcopy(root["nodes"]["scene"])
            self.invoke(directory, root, layout, 1, "desk")
            layout["nodes"]["desk"] = node("scene", "supporting")
            self.invoke(directory, root, layout, 0, "scene")
            with patch.object(sys, "argv", [str(HELPER), str(directory / "scene_tree.json"),
                                           str(directory / "proposal.json"), "--depth", "6"]):
                self.check_result(1, "requested")
            root["nodes"]["scene"]["planned_children"] = ["desk", "desk"]
            self.invoke(directory, root, layout, 1, "planned_children")
            self.assert_coverage(directory)

    def check_rejections(self, directory, root, layout, approved, details):
        skipped = deepcopy(layout)
        skipped["nodes"]["face"] = node("teacher")
        self.invoke(directory, root, skipped, 1, "one parent")
        self.invoke(directory, layout, skipped, 1, "review")
        only_hero_reviewed = deepcopy(layout)
        only_hero_reviewed["nodes"]["teacher"]["review"] = "graybox.png"
        candidate = deepcopy(only_hero_reviewed)
        candidate["nodes"]["face"] = node("teacher")
        self.invoke(directory, only_hero_reviewed, candidate, 1, "wall")
        wrong_branch = deepcopy(approved)
        wrong_branch["nodes"]["trim"] = node("wall", "supporting")
        self.invoke(directory, approved, wrong_branch, 1, "teacher")
        two_parents = deepcopy(details)
        two_parents["nodes"]["trim"] = node("wall", "supporting")
        self.invoke(directory, approved, two_parents, 1, "one parent")
        no_change = deepcopy(approved)
        self.invoke(directory, approved, no_change, 1, "new child")
        for field, value, reason in (
            ("style", {"light_vector": [-1, 1, 0], "palette": STYLE["palette"]}, "global_style"),
            ("style", {"light_vector": STYLE["light_vector"], "palette": ["#000000"]}, "global_style"),
            ("review", "graybox.png", "new child"),
        ):
            changed = deepcopy(details)
            changed["nodes"]["face"][field] = value
            self.invoke(directory, approved, changed, 1, reason)
        revised = deepcopy(details)
        revised["nodes"]["teacher"]["size"] = [500, 500]
        self.invoke(directory, approved, revised, 1, "existing")

    def check_stops(self, directory, details):
        for overrides in ({"size": [23, 24]}, {"size": [24, 23]}, {"atomic": True}):
            before = deepcopy(details)
            before["nodes"]["face"].update(overrides, review="graybox.png")
            after = deepcopy(before)
            after["nodes"]["eye"] = node("face")
            self.invoke(directory, before, after, 1, "terminal")
        before = deepcopy(details)
        before["nodes"]["face"]["review"] = "graybox.png"
        after = deepcopy(before)
        after["nodes"]["eye"] = node("face")
        self.invoke(directory, before, after, 0, "face")
        after["nodes"]["eye"]["review"] = "graybox.png"
        final = deepcopy(after)
        final["nodes"]["highlight"] = node("eye")
        self.invoke(directory, after, final, 0, "eye")
        after["max_depth"] = final["max_depth"] = 3
        self.invoke(directory, after, final, 1, "terminal")
        after["max_depth"] = final["max_depth"] = 4
        self.invoke(directory, after, final, 0, "eye")
        after["nodes"]["wall"]["priority"] = final["nodes"]["wall"]["priority"] = "supporting"
        after["nodes"]["trim"] = final["nodes"]["trim"] = node("wall", "supporting")
        final = deepcopy(after)
        final["nodes"]["bolt"] = node("trim", "supporting")
        self.invoke(directory, after, final, 1, "priority")

    def check_completion(self, directory, root):
        tree = deepcopy(root)
        path = directory / "scene_tree.json"

        def finish(args, code, reason):
            path.write_text(json.dumps(tree))
            with patch.object(sys, "argv", [str(HELPER), str(path), "--final", *args]):
                self.check_result(code, reason)

        parent = "scene"
        for level in range(1, 7):
            name = str(level)
            tree["nodes"][name] = dict(node(parent), review="graybox.png")
            if level <= 3:
                tree["nodes"][parent]["planned_children"] = [name]
            parent = name
            tree["max_depth"] = level
            finish(["--depth", name], 0, "Reached")
            if level == 3:
                finish([], 1, "requested")
                del tree["max_depth"]
                finish([], 1, "short")
            if level == 4:
                finish([], 0, "Reached")
        del tree["nodes"]["scene"]["planned_children"]
        finish(["--depth", "6"], 1, "planned_children")
        tree["nodes"]["scene"]["planned_children"] = ["1", "wall"]
        tree["nodes"]["wall"] = node("scene", "supporting")
        finish(["--depth", "6"], 1, "wall")
        tree["nodes"]["wall"]["atomic"] = True
        finish(["--depth", "6"], 1, "review")
        tree["nodes"]["wall"]["review"] = "graybox.png"
        finish(["--depth", "6"], 0, "Reached")

    def check_priority(self, directory, details):
        before = deepcopy(details)
        before["nodes"]["face"]["atomic"] = True
        after = deepcopy(before)
        after["nodes"]["trim"] = node("wall", "supporting")
        self.invoke(directory, before, after, 0, "wall")
        done = deepcopy(after)
        done["nodes"]["trim"]["review"] = "graybox.png"
        self.invoke(directory, done, done, 1, "new child")
        before["nodes"]["z-hero"] = dict(node("scene"), review="graybox.png")
        # A supporting branch can be expanded later even if its ID sorts earlier.
        candidate = deepcopy(before)
        candidate["nodes"]["frame"] = node("wall", "supporting")
        self.invoke(directory, before, candidate, 1, "z-hero")

    def check_invalid_inputs(self, directory, root, layout):
        for previous, reason in (([], "object"), ({}, "global_style"),
                                 (dict(root, max_depth=True), "max_depth"),
                                 (dict(root, nodes={}), "root")):
            self.invoke(directory, previous, layout, 1, reason)
        for field, value, reason in (("parent", "missing", "parent"),
                                     ("size", [True, 80], "size"),
                                     ("position", ["left", 0], "position"),
                                     ("priority", "background", "priority"),
                                     ("atomic", 1, "atomic")):
            invalid = deepcopy(layout)
            invalid["nodes"]["teacher"][field] = value
            self.invoke(directory, root, invalid, 1, reason)
        missing = deepcopy(root)
        for capture in ("missing.png", "../outside.png"):
            missing["nodes"]["scene"]["review"] = capture
            proposal = deepcopy(layout)
            proposal["nodes"]["scene"]["review"] = capture
            self.invoke(directory, missing, proposal, 1, "review")
        previous = directory / "malformed.json"
        previous.write_text('{"nodes": {}, "nodes": {}}', encoding="utf-8")
        with patch.object(sys, "argv", [str(HELPER), str(previous), str(previous)]):
            self.check_result(1, "duplicate")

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
