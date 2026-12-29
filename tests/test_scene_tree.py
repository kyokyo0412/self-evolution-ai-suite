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
            self.check_bfs(directory)
            self.check_composition(directory)
            self.check_art_plan(directory)
            with patch.object(Path, "stat", autospec=True) as stat:
                stat.return_value.st_size = 9 * 1024 * 1024
                self.check_art_plan(directory)
            self.assert_coverage(directory)

    def check_art_plan(self, directory):
        brief = directory / "brief.json"
        plan = directory / "art.jsonl"
        options = dict(size=[400, 300], max_depth=2, min_pixels=8, children=2,
                       kinds=2, objects=5)
        def item(name, parent, size, **extra):
            return dict(id=name, parent=parent, size=size, role=name, intent="Define the " + name, purpose="structure", **extra)
        rows = [
            item("street", None, [400, 300], focus_id="rider", focus="Rider", palette="Amber on slate",
                 light="Warm rim from left", composition="Road sweeps into the rider"),
            item("rider", "street", [90, 80], kind="cyclist", quantity=1),
            item("lights", "street", [8, 30], kind="lamp", quantity=4, peer="rider",
                 relation="Lead the eye to the rider", variation="Fade with distance"),
            item("cap", "rider", [20, 18]),
            item("coat", "rider", [44, 50], peer="cap", relation="Repeat amber trim"),
            dict(critique="Bright lamps compete with the cap", revision="Lower background contrast",
                 rationale="The rider reads first at thumbnail size"),
        ]
        def run(code, reason, *flags):
            brief.write_text(json.dumps(options))
            plan.write_text("".join(json.dumps(row) + "\n" for row in rows))
            with patch.object(sys, "argv", [str(HELPER), str(plan), "--art-brief", str(brief), *flags]):
                self.check_result(code, reason)

        run(0, "L2")
        run(1, "scene", "--require-scene")
        for record, key, value, reason in [
                (rows[0], "focus_id", "missing", "focus"),
                (rows[1], "purpose", "", "purpose"),
                (rows[4], "intent", " Define THE cap ", "repeat"),
                (rows[4], "relation", "Define the coat", "relation"),
                (options, "objects", 6, "objects"), (options, "kinds", 3, "kinds"),
                (options, "children", 3, "children"), (options, "max_depth", 1, "terminal"),
                (options, "min_pixels", 7, "unfinished"), (options, "children", False, "positive"),
                (rows[0], "size", [300, 400], "size"), (rows[4], "peer", "lights", "peer"),
                (rows[4], "parent", "lights", "terminal"), (rows[4], "id", "cap", "duplicate"),
                (rows[2], "variation", "", "variation"), (rows[-1], "critique", "", "critique")]:
            old = record[key]
            record[key] = value
            run(1, reason)
            record[key] = old
        options["inventory"] = {"lamp": 3}
        run(1, "lamp")
        options["inventory"] = {"Lamp": 4}
        run(0, "L2")
        options["per_node"] = {"rider": 3}
        run(1, "unfinished")
        options["per_node"] = {"missing": 2}
        run(1, "unknown")
        del options["per_node"]
        options.pop("children")
        rows[1]["children"] = 2
        run(0, "L2")
        rows[1]["children"] = 3
        run(1, "unfinished")
        rows[1]["children"] = 2
        rows.pop()
        run(1, "critique")
        guide = (HELPER.parents[2] / "references/tdd-team/recursive-scene-design.md").read_text()
        options = json.loads(guide.split("```json\n")[1].split("```")[0])
        rows = [json.loads(line) for line in guide.split("```jsonl\n")[1].split("```")[0].splitlines()]
        run(0, "L2")
        original = rows[5]["intent"]
        rows[5]["intent"] = rows[3]["intent"]
        run(1, "repeat")
        rows[5]["intent"] = original
        options.pop("max_depth")
        options.pop("min_pixels")
        rows[3:6] = [dict(row, atomic=True, why_atomic="Single mark") for row in rows[3:6]]
        run(1, "detail_id", "--require-scene")
        options.pop("scene")
        run(1, "requested L4")

        # A distant branch must not supply the missing detail on the car.
        options = dict(size=[400, 300], max_depth=3, depth_basis="Requested L3", children=1, per_node={"port": 3},
                       scene={"car": "subject", "goods": "group", "water": "surface"})
        rows = [
            item("port", None, [400, 300], focus_id="car", focus="Taxi", palette="Cool dusk",
                 light="Pier light", composition="Diagonal quay", foreground="Cut ropes",
                 middle="Taxi unloading", distance="Fog hides ships"),
            item("car", "port", [150, 80], silhouette="Sloping roof", construction="Inset doors",
                 material="Clear coat reflects pier", contact="Tire shadows", detail_id="wheel"),
            item("goods", "port", [120, 90], kind="cargo", quantity=20, variation="Hue",
                 peer="car", relation="Spills from trunk", placement="Clusters by loader",
                 profiles="Sacks and rigid bins", spacing="Gaps along path",
                 material="Diffuse canvas beside shiny tins", atomic=True,
                 why_atomic="Single painted decal"),
            item("water", "port", [300, 70], peer="goods", relation="Reflects bins",
                 broad="Wind lanes", fine="Broken ripples", mask="Shelter behind pier",
                 material="Grazing reflections"),
            item("wheel", "car", [28, 28], detail_id="rim"),
            item("wake", "water", [70, 32]),
            item("rim", "wheel", [20, 20]),
            item("foam", "wake", [12, 10]),
            dict(critique="Dense cargo", revision="Opened gaps", rationale="Expose wheels")]
        run(0, "L3", "--require-scene")
        options.pop("max_depth")
        rows[6]["detail_id"] = "bevel"
        rows[7]["size"] = [8, 10]
        rows.insert(-1, item("bevel", "rim", [9, 9]))
        run(0, "L4", "--require-scene")
        rows.pop(-2)
        options["max_depth"] = 3
        run(1, "terminal detail_id")
        rows[6].pop("detail_id")
        del options["scene"]["goods"]
        run(0, "L3")
        for index, key in [(0, "distance"), (1, "construction"), (1, "contact"),
                           (1, "material"), (2, "profiles"), (2, "spacing"),
                           (3, "mask"), (3, "fine"), (4, "detail_id")]:
            value = rows[index].pop(key)
            run(1, key)
            rows[index][key] = value
        rows[3]["fine"] = " wind LANES "
        run(1, "distinct")
        rows[3]["fine"] = "Ripples"
        rows[4]["detail_id"] = "foam"
        run(1, "direct child")
        rows[4]["detail_id"] = "lost"
        run(1, "lost")
        rows.pop(6)
        rows[4].pop("detail_id")
        rows[4].update(atomic=True, why_atomic="Round mark")
        run(1, "detail_id")
        rows[4]["size"] = [8, 28]
        run(0, "L3")
        options["scene"]["missing"] = "group"
        run(1, "missing")
        options["scene"]["missing"] = "invalid"
        run(1, "scene")
        options["scene"] = {"water": "surface"}
        run(1, "focus_id")

        options = dict(size=[400, 300], children=1, objects=10000,
                       scene={"stock": "group"}, prototypes={"bottle": {"owner": "stock"}})
        rows = [rows[0], item("aisle", "port", [300, 200]),
                item("rack", "aisle", [250, 160]),
                dict(rows[2], id="stock", parent="rack", kind="drink", quantity=10000),
                item("label", "stock", [30, 20]), rows[-1]]
        rows[0]["focus_id"] = "stock"
        for key in ("peer", "relation", "atomic", "why_atomic"):
            rows[3].pop(key)
        specs = options.pop("prototypes")
        run(1, "prototypes", "--require-prototypes")
        options["prototypes"] = specs
        run(1, "bottle")
        path = [dict(part=part, size=[s, s], intent="Shape " + part)
                for part, s in zip(("bottle", "cap", "seal", "band", "notch"), (90, 45, 30, 16, 8))]
        rows[3]["prototypes"] = {"bottle": path}
        run(1, "features", "--require-prototypes")
        path[0]["features"] = {"glass": "Tint the rim", "label": "Wrap around shoulder"}
        run(0, "L4", "--require-prototypes")
        options["prototypes"]["can"] = {"owner": "stock", "depth": 1}
        run(1, "depth_basis", "--require-prototypes")
        options["prototypes"]["can"]["depth_basis"] = "Requested O1"
        run(1, "can")
        rows[3]["prototypes"]["can"] = [dict(part="can", size=[8, 19], intent="Silver rim")]
        options["scene"]["rack"] = "subject"
        run(1, "rack", "--require-prototypes")
        del options["scene"]["rack"]
        run(0, "L4")
        # Stock at the scene limit still owns an independent O4 path.
        rows.pop(4)
        options["max_depth"] = 3
        run(1, "depth_basis", "--require-prototypes")
        options["depth_basis"] = "User requests three scene expansions"
        run(0, "L3", "--require-scene", "--require-prototypes")
        path.pop()
        run(1, "O4")
        options["min_pixels"] = 16
        run(0, "L3")
        options["min_pixels"] = 8
        spec = options["prototypes"]["bottle"]
        spec["depth"] = 3
        run(0, "L3")
        spec["depth"] = 2
        run(1, "terminal")
        spec["depth"] = 0
        run(1, "positive")
        spec["depth"] = 3
        path[2]["intent"] = path[1]["intent"]
        run(1, "repeated")
        path[2]["intent"] = "Breakaway tabs"
        spec["owner"] = "rack"
        run(1, "owner")

    def check_composition(self, directory):
        path = directory / "scene_tree.json"
        def part(parent, depth, role, x, y, w, h, **extra):
            return dict(node(parent, size=(w, h)), position=[x, y], role=role,
                        depth=depth, review="graybox.png", **extra)

        nodes = {
            "stage": part(None, 0, "Ride", 0, 0, 200, 200,
                          planned_children=["rider", "bike"],
                          parts={"rider": "Cyclist", "bike": "Vehicle"}),
            "rider": part("stage", 1, "Cyclist", 0, 0, 80, 80,
                          planned_children=["body", "foot"],
                          parts={"body": "Torso", "foot": "Driving foot"}),
            "bike": part("stage", 1, "Vehicle", 0, 80, 180, 100,
                         planned_children=["pedal", "wheel"],
                         parts={"pedal": "Foot support", "wheel": "Rear wheel"},
                         links=[["touches", "rider"]]),
            "body": part("rider", 2, "Torso", 0, 0, 40, 60),
            "foot": part("rider", 2, "Driving foot", 0, 60, 20, 20,
                         links=[["below", "body"], ["touches", "pedal"]]),
            "pedal": part("bike", 2, "Foot support", 0, 80, 20, 10),
            "wheel": part("bike", 2, "Rear wheel", 60, 90, 80, 80,
                          links=[["right_of", "pedal"]]),
        }
        def verify(code, reason, strict=False):
            path.write_text(json.dumps(dict(global_style=STYLE, nodes=nodes, max_depth=2)))
            args = [str(HELPER), str(path), "--final", "--depth", "2"]
            if strict:
                args.append("--coherence")
            with patch.object(sys, "argv", args):
                self.check_result(code, reason)

        verify(0, "L2")
        for key, field, bad, reason in [
                ("wheel", "role", "Beak", "role"),
                ("wheel", "position", [190, 90], "outside"),
                ("foot", "position", [0, 59], "below"),
                ("pedal", "position", [0, 84], "touches"),
                ("wheel", "links", [], "sibling"),
                ("wheel", "links", [["right_of", "bike"]], "level"),
                ("wheel", "links", [["right_of", "wheel"]], "self"),
                ("wheel", "links", [["unknown", "pedal"]], "relation"),
                ("wheel", "links", [None], "link"),
                ("bike", "parts", {}, "parts")]:
            old = nodes[key][field]
            nodes[key][field] = bad
            verify(1, reason)
            nodes[key][field] = old
        nodes["stage"]["links"] = [["above", "bike"]]
        verify(1, "root cannot")
        del nodes["stage"]["links"]
        verify(0, "L2", True)
        previous = directory / "approved.json"
        approved = {k: v for k, v in nodes.items() if v["depth"] < 2}
        previous.write_text(json.dumps(dict(global_style=STYLE, nodes=approved, max_depth=2)))
        for item in nodes.values():
            if item["depth"] == 2:
                del item["review"]
        path.write_text(json.dumps(dict(global_style=STYLE, nodes=nodes, max_depth=2)))
        with patch.object(sys, "argv", [str(HELPER), str(previous), str(path),
                                       "--level", "2", "--depth", "2", "--coherence"]):
            self.check_result(0, "L2")

    def test_streamed_art_inventory(self):
        check = runpy.run_path(str(HELPER))["art_plan"]
        with TemporaryDirectory() as tmp:
            plan = Path(tmp) / "art.jsonl"
            brief = dict(size=[1600, 900], objects=1000, max_depth=2, scene={"city-0": "subject"},
                         children=11, per_node={"city": 1000})
            with plan.open("w") as stream:
                def emit(name, parent, index, **extra):
                    row = dict(id=name, parent=parent, role=name, size=[20, 20],
                               intent=f"Offset {index} bays along the avenue", purpose="structure")
                    if index:
                        row.update(peer=f"{parent}-{index - 1}", relation="Repeat roof rhythm")
                    row.update(extra)
                    print(json.dumps(row), file=stream)
                emit("city", None, 0, size=brief["size"], focus_id="city-0", focus="Market", light="Sunset",
                     palette="Red sandstone", composition="Stepped skyline",
                     foreground="Gate", middle="Bazaar", distance="Citadel")
                for i in range(1000):
                    treatment = dict(silhouette="Stepped roof", construction="Arch",
                                     material="Rough brick", contact="Deep doorway shadow",
                                     detail_id="city-0-0") if i == 0 else {}
                    emit(f"city-{i}", "city", i, kind="house", quantity=1, **treatment)
                for i in range(1000):
                    for j in range(11):
                        emit(f"city-{i}-{j}", f"city-{i}", j)
                print(json.dumps(dict(critique="Dense skyline", revision="Open side streets",
                                      rationale="Preserve the vista")), file=stream)
            self.assertIn("L2", check(plan, brief))
            with patch.dict(check.__globals__, MEMORY_PLAN_BYTES=0):
                self.assertIn("L2", check(plan, brief))
                brief["children"] = 12
                with self.assertRaisesRegex(ValueError, "unfinished"):
                    check(plan, brief)

    def test_large_frontier_checks_local_plans(self):
        checker = runpy.run_path(str(HELPER))["check_layer"]
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "frame.png").write_bytes(b"fixture")
            shared = dict(review="frame.png")
            regions = [f"region{i}" for i in range(1000)]
            nodes = {"root": dict(node(None), depth=0, planned_children=regions, **shared)}
            for region in regions:
                children = [f"{region}-{i}" for i in range(11)]
                nodes[region] = dict(node("root"), depth=1, planned_children=children, **shared)
            nodes["root"]["role"] = "District"
            def connect(key, index, siblings):
                nodes[key]["role"] = key
                if index:
                    nodes[key]["links"] = [["align_top", siblings[index - 1]]]
            for index, region in enumerate(regions):
                connect(region, index, regions)
            for item in nodes.values():
                item["parts"] = {key: key for key in item["planned_children"]}
            before = dict(global_style=STYLE, max_depth=2, nodes=nodes.copy())
            for region in regions:
                for index, child in enumerate(nodes[region]["planned_children"]):
                    nodes[child] = dict(node(region), depth=2)
                    connect(child, index, nodes[region]["planned_children"])
            tree = dict(before, nodes=nodes)
            self.assertIn("L2", checker(tree, directory, 2, before, 2))
            del nodes[child]
            with self.assertRaisesRegex(ValueError, child):
                checker(tree, directory, 2, before, 2)

    def check_bfs(self, directory):
        previous = directory / "scene_tree.json"
        proposal = directory / "proposal.json"
        base = dict(review="graybox.png")
        root = dict(node(None), depth=0, planned_children=["a", "b"], **base)
        nodes = {"stage": root}
        tree = dict(global_style=STYLE, nodes=nodes, max_depth=2)
        for key, priority in (("a", "hero"), ("b", "supporting")):
            nodes[key] = dict(node("stage", priority, (8, 8)), depth=1,
                              planned_children=[key+"1", key+"2"], **base)
        previous.write_text(json.dumps(tree))
        for key in ("a", "b"):
            for child in nodes[key]["planned_children"]:
                nodes[child] = dict(node(key, nodes[key]["priority"]), depth=2)

        def run(code, reason, level="2", final=False, extra=()):
            proposal.write_text(json.dumps(tree))
            args = [str(proposal), "--final"] if final else [str(previous), str(proposal), "--level", level]
            with patch.object(sys, "argv", [str(HELPER), *args, "--mode", "bfs", "--depth", "2", *extra]):
                self.check_result(code, reason)

        run(0, "L2")
        run(1, "role", extra=("--coherence",))
        run(1, "terminal", extra=("--min-pixels", "9"))
        run(1, "level", "1")
        saved = nodes.pop("b2")
        run(1, "b2")
        nodes["b2"] = saved
        saved.update(interactive=True, size=[23, 24])
        run(1, "24")
        saved.update(hit_size=[24, 24])
        run(0, "L2")
        saved["depth"] = 1
        run(1, "depth")
        saved["depth"] = 2
        run(1, "review", final=True)
        for item in nodes.values():
            item.update(base)
        run(0, "L2", final=True)
        nodes["a"]["size"] = [7, 8]
        run(1, "terminal", final=True)
        run(0, "L2", final=True, extra=("--min-pixels", "7"))
        tree["min_pixels"] = 7
        run(0, "L2", final=True)
        run(1, "min_pixels", final=True, extra=("--min-pixels", "8"))
        for invalid in (0, -1, True, 1.5):
            tree["min_pixels"] = invalid
            run(1, "min_pixels", final=True)
        del tree["min_pixels"]
        nodes["a"]["size"] = [8, 8]
        nodes["a"]["planned_children"] = ["a1"]
        run(1, "two", final=True)
        nodes["a"]["focal_insert"] = True
        run(1, "unplanned", final=True)
        del nodes["a2"]
        run(0, "L2", final=True)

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
        for overrides in ({"size": [7, 8]}, {"size": [8, 7]}, {"atomic": True}):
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
        for level in range(1, 13):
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
        finish(["--depth", "12"], 1, "planned_children")
        tree["nodes"]["scene"]["planned_children"] = ["1", "wall"]
        tree["nodes"]["wall"] = node("scene", "supporting")
        finish(["--depth", "12"], 1, "wall")
        tree["nodes"]["wall"]["atomic"] = True
        finish(["--depth", "12"], 1, "review")
        tree["nodes"]["wall"]["review"] = "graybox.png"
        finish(["--depth", "12"], 0, "Reached")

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
