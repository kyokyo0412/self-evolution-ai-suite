"""Verify the harness state summary helper and its executable-line coverage."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import trace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / ".ai-suite/layer3-registry/core/scripts/tdd-team/scene_state.py"
STYLE = {"light_vector": [1, -1, 0], "palette": ["#FCF2DB", "#2C403B"],
         "value_key": "high_key", "color_temperature": "warm",
         "material_language": "worn wood", "line_language": "clean silhouette",
         "detail_density_budget": {"hero": 0.8, "supporting": 0.4, "background": 0.2},
         "focal_priority": "hero_first"}


def constraints(**overrides):
    base = {"max_children": 8, "min_child_size": 24, "forbidden_materials": [],
            "spatial_relation": "inside", "detail_budget": 0.8}
    base.update(overrides)
    return deepcopy(base)


def node(parent, name, priority="hero", planned=(), atomic=False, size=(120, 80)):
    return {"parent": parent, "role": name, "priority": priority,
            "semantic_scale": "meso", "position": [0, 0], "size": list(size),
            "atomic": atomic, "style": deepcopy(STYLE),
            "constraints": constraints(),
            "detail_contributed": {"new_structures": [f"{name}-s"], "new_materials": [],
                                   "new_micro_elements": [f"{name}-m"]},
            "planned_children": list(planned), "variation_from_sibling": None,
            "art_intent": f"{name} carries the focal read"}


class SceneStateTests(unittest.TestCase):
    def check_result(self, expected_code):
        with redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit) as exit_:
            self.tracer.runfunc(runpy.run_path, str(HELPER), run_name="__main__")
        self.assertEqual(exit_.exception.code, expected_code)
        return output.getvalue()

    def test_summary_contract(self):
        self.assertTrue(HELPER.is_file(), "harness state helper must be available")
        self.tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            tree = {"global_style": deepcopy(STYLE), "max_depth": 2, "nodes": {
                "scene": node(None, "scene", planned=["wall"],
                              size=(400, 400)),
                "wall": node("scene", "wall", priority="supporting",
                             planned=["window"], size=(200, 200))}}
            tree_path = directory / "scene_tree.json"
            tree_path.write_text(json.dumps(tree), encoding="utf-8")
            brief_path = directory / "art_brief.json"
            brief_path.write_text(json.dumps({
                "intended_first_read": "the teacher at the board",
                "focal_path": ["scene", "wall", "window"],
                "scale_intent": "room",
                "detail_density_budget": {"hero": 0.8, "supporting": 0.4,
                                          "background": 0.2}}), encoding="utf-8")

            args = [str(HELPER), str(tree_path)]
            with patch.object(sys, "argv", args):
                text = self.check_result(0)
            self.assertIn("depth: reached L1 of L2", text)
            self.assertIn("next parent: wall", text)
            self.assertNotIn("first read", text)

            args = [str(HELPER), str(tree_path), "--brief", str(brief_path),
                    "--last-error", "expand teacher next in priority order"]
            with patch.object(sys, "argv", args):
                text = self.check_result(0)
            self.assertIn("first read: the teacher at the board", text)
            self.assertIn("focal path: scene -> wall -> window", text)
            self.assertIn("density budget: hero=0.8 supporting=0.4 background=0.2", text)
            self.assertIn("scale intent: room", text)
            self.assertIn("last checker error: expand teacher next", text)

            finished = deepcopy(tree)
            finished["nodes"]["wall"]["atomic"] = True
            finished["nodes"]["wall"]["planned_children"] = []
            finished["max_depth"] = 1
            finished_path = directory / "done.json"
            finished_path.write_text(json.dumps(finished), encoding="utf-8")
            with patch.object(sys, "argv", [str(HELPER), str(finished_path)]):
                text = self.check_result(0)
            self.assertIn("next parent: none (run --final)", text)

            missing = directory / "absent.json"
            with patch.object(sys, "argv", [str(HELPER), str(missing)]):
                with self.assertRaises(OSError):
                    self.tracer.runfunc(runpy.run_path, str(HELPER),
                                        run_name="__main__")

            self.assert_coverage(directory)

    def test_external_process(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            tree = {"global_style": deepcopy(STYLE), "max_depth": 1, "nodes": {
                "scene": node(None, "scene", planned=["wall"], size=(400, 400)),
                "wall": node("scene", "wall", priority="supporting", atomic=True,
                             size=(200, 200))}}
            tree_path = directory / "scene_tree.json"
            tree_path.write_text(json.dumps(tree), encoding="utf-8")
            result = subprocess.run([sys.executable, str(HELPER), str(tree_path)],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("next parent: none (run --final)", result.stdout)

    def assert_coverage(self, directory):
        hits = {key: count for key, count in self.tracer.results().counts.items()
                if key[0] == str(HELPER)}
        trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=directory)
        listing, = directory.glob("*.cover")
        lines = listing.read_text(encoding="utf-8").splitlines()
        covered = sum(bool(re.match(r"^\s*\d+:", line)) for line in lines)
        missed = [i for i, line in enumerate(lines, 1) if line.startswith(">>>>>>")]
        total = covered + len(missed)
        print(f"Scene state helper executable lines: {covered}/{total} ({covered / total:.2%})")
        self.assertGreater(covered * 100, total * 95, missed)


if __name__ == "__main__":
    unittest.main()
