"""Exercise installed engineering tools against real files and failing behavior."""
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_tdd_agent_quality import StagedTools
from test_tdd_design_review import report_for, SENSORY, WORKFLOW


class Engineering(StagedTools):
    def test_preimplementation_decisions(self):
        gate = "quality_gate.py"
        controller = "agent_controller.py"
        args = [str(self.root), "--build", "B"]
        freeze = [str(self.root), "--freeze"]
        plan = dict(task="fix", risks=["architecture", "interactive"],
                    invariants={"save": dict(statement="Persist", test="Cart.save")})
        self.write("quality.json", plan)
        self.assertEqual(self.invoke(controller, args, "NEXT")["step"], "architecture")
        self.invoke(gate, freeze, "BLOCKED")
        guide = self.scripts.parent / "references/tdd-team/engineering-gate.md"
        section = guide.read_text().split("## Compare architecture options")[1]
        decision = json.loads(section.split("```json\n")[1].split("```", 1)[0])
        self.write("architecture.json", decision)
        self.assertEqual(self.invoke(controller, args, "NEXT")["step"], "controls")
        self.write("scene_plan.json", {"save": "TODO"})
        self.invoke(gate, freeze, "BLOCKED")
        self.assertFalse((self.root / "quality.lock.json").exists())
        self.write("scene_plan.json", {"save": "Saved after reload"})
        self.invoke(gate, freeze, "FROZEN")
        self.assertEqual(self.invoke(controller, args, "NEXT")["step"], "baseline")
        self.write("architecture.json", dict(decision, reason="Different rationale"))
        self.assertIn("architecture.json", self.invoke(controller, args, "BLOCKED")["reason"])

    def test_frozen_feature_trace(self):
        def run(tool, *args, expected=0):
            proc = subprocess.run([sys.executable, str(self.scripts / tool), *args], cwd=self.root,
                                  capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
            return json.loads(proc.stdout)

        goal = "Pause stops motion"
        self.write("quality.json", dict(task="feature", risks=[], invariants={
            "pause": dict(statement=goal, test="Ride.pause")},
            trace={"stop": dict(requirement="R", acceptance=goal, test="Ride.pause")}))
        req = dict(kind="explicit", actor="Rider", source="Story 1", goal="Pause", acceptance=goal,
                   counterexample="Animation continues", resolution="Compare wheel angles")
        self.write("requirements.json", {"R": req})
        self.write("design.json", {"R": dict(id="stop", owner="Ride", action="Pause", start="Moving",
                   input="Click", success=goal, failure="Still moving", recovery="Retry")})
        self.assertEqual(run("quality_gate.py", ".", "--freeze")["status"], "FROZEN")
        runner = self.root / "test_ride.py"
        runner.write_text("""from pathlib import Path
from ride import advance
failed = advance(3, paused=True) != 3
tag = '<failure/>' if failed else ''
Path('red.xml' if failed else 'green.xml').write_text(
    f'<testsuite><testcase classname="Ride" name="pause">{tag}</testcase></testsuite>')
raise SystemExit(int(failed))
""")
        for build, flags, expr in (("A", ["--baseline"], "x + 1"), ("B", [], "x if paused else x + 1")):
            (self.root / "ride.py").write_text(f"def advance(x, paused): return {expr}\n")
            run("capture_run.py", *flags, "--build", build, ".", "--", sys.executable, "-B", runner.name)
        review = dict(verdict="PASS", fault="Ignored pause", check="Advance", finding="Angle held")
        self.write("engineering_review.json", dict(review, build="B"))
        self.write("results.json", {"stop": dict(build="B", status="PASS", review=review,
                   implementation="ride.py", test=runner.name, selector="Ride.pause",
                   evidence="green.xml", observed="Angle held at 3")})
        args = (".", "--build", "B")
        self.assertEqual(run("agent_controller.py", *args)["trace"]["stop"]["requirement"], "R")
        for filename, field, changed in (("requirements.json", "counterexample", "Missing icon"),
                                         ("design.json", "recovery", "Ignore input")):
            path = self.root / filename
            original = json.loads(path.read_text())
            self.write(filename, {"R": dict(original["R"], **{field: changed})})
            for tool in ("agent_controller.py", "quality_gate.py"):
                self.assertIn(filename, run(tool, *args, expected=1)["reason"])
            path.write_text(json.dumps(original, indent=2, sort_keys=True))
            run("agent_controller.py", *args)
        self.write("requirements.json", {"R": dict(req, acceptance="Show pause icon")})
        for tool in ("agent_controller.py", "quality_gate.py"):
            self.assertIn("requirements.json", run(tool, *args, expected=1)["reason"])
        self.write("requirements.json", {"R": dict(req, goal="Replace goal")})
        (self.root / "quality.lock.json").rename(self.root / "original.lock")
        run("quality_gate.py", ".", "--freeze")
        self.assertIn("Baseline", run("quality_gate.py", *args, expected=1)["reason"])

    def test_isolated_refactor_capture(self):
        self.write("quality.json", dict(task="refactor", risks=[], invariants={
            "load": dict(statement="Keep saved data", test="Store.load")}))
        self.write("engineering_review.json", dict(build="B", finding="Read preserved", verdict="PASS"))

        def cli(name, *args):
            result = subprocess.run([sys.executable, str(self.scripts / name), *args],
                                    cwd=self.root, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            return json.loads(result.stdout)["status"]

        self.assertEqual(cli("quality_gate.py", ".", "--freeze"), "FROZEN")
        xml = '<testsuite><testcase classname="Store" name="load"/></testsuite>'
        for name, build, flags in (("red.xml", "A", ["--baseline"]), ("green.xml", "B", [])):
            self.assertEqual(cli("capture_run.py", *flags, "--build", build, ".", "--",
                                 sys.executable, "-c", "import pathlib,sys; pathlib.Path(sys.argv[1]).write_text(sys.argv[2])",
                                 name, xml), "CAPTURED")
        self.assertEqual(cli("agent_controller.py", ".", "--build", "B"), "READY")

    def test_capture_runner(self):
        tool = "capture_run.py"
        gate = "quality_gate.py"
        args = [str(self.root), "--build", "B"]
        contract = dict(task="fix", risks=[], invariants={
            "limit": dict(statement="Reject three", test="Cart.limit")})
        self.write("quality.json", contract)
        self.assertEqual(self.invoke("agent_controller.py", args, "NEXT")["step"], "freeze")
        self.invoke(gate, [str(self.root), "--freeze"], "FROZEN")
        self.invoke(gate, [str(self.root), "--freeze"], "BLOCKED")
        xml = '<testsuite><testcase classname="Cart" name="limit">{}</testcase></testsuite>'
        red = self.root / "red.xml"
        self.write("engineering_review.json", dict(build="B", finding="Observed rejection", verdict="PASS"))
        green = self.root / "green.xml"
        record = self.root / "run_record.json"
        command = ["--build", "B", str(self.root), "--", sys.executable, "-c",
                   "import sys,pathlib; pathlib.Path(sys.argv[1]).write_text(sys.argv[2]); sys.exit(int(sys.argv[3]))",
                   str(green), xml.format("")]
        with patch.dict(sys.modules):
            sys.modules.pop("capture_run", None)
            baseline = ["--baseline", "--build", "A", *command[2:-2], str(red)]
            for outcome, code in (("<error/>", "1"), ("<failure/>", "2"), ("", "1")):
                self.invoke(tool, [*baseline, xml.format(outcome), code], "BLOCKED")
                self.assertFalse((self.root / "baseline_record.json").exists())
                red.unlink()
            self.invoke(tool, [*baseline, xml.format("<failure/>"), "1"], "CAPTURED")
            self.invoke(tool, [*baseline, xml.format("<failure/>"), "1"], "BLOCKED")
            self.invoke(tool, [*command[:6], "raise SystemExit(6)"], "BLOCKED")
            self.assertFalse(green.exists())
            failed = self.invoke("agent_controller.py", args, "NEXT")
            self.assertEqual(failed["step"], "diagnose")
            self.assertEqual(failed["failures"][0]["kind"], "exit 6")
            self.invoke(gate, args, "BLOCKED")
            record.unlink()
            self.invoke(tool, [*command, "7"], "BLOCKED")
            self.assertEqual(json.loads(record.read_text())["exit_code"], 7)
            self.invoke(gate, args, "BLOCKED")
            failed = self.invoke("agent_controller.py", args, "NEXT")
            self.assertEqual(failed["step"], "diagnose")
            self.assertEqual(failed["failures"][0]["kind"], "exit 7")
            self.invoke(tool, [*command, "0"], "BLOCKED")
            record.unlink()
            green.unlink()
            original = red.read_bytes()
            red.write_text(xml.format('<failure message="different failure"/>'))
            self.invoke(tool, [*command, "0"], "BLOCKED")
            self.assertFalse(green.exists())
            red.write_bytes(original)
            self.invoke(tool, [*command, "0"], "CAPTURED")
            self.invoke(gate, args, "PASS")
            self.invoke("agent_controller.py", args, "READY")
            stale = self.invoke("agent_controller.py", [str(self.root), "--build", "C"], "NEXT")
            self.assertEqual(stale["step"], "capture")
            green.write_text(xml.format("") + "\n")
            self.invoke(gate, args, "BLOCKED")
            contract["risks"] = ["interactive"]
            self.write("quality.json", contract)
            self.write("scene_plan.json", {"pause": "Wheel stops"})
            self.pin()
            self.write("scene_plan.json", {"pause": "Icon changes"})
            self.assertIn("scene_plan.json", self.invoke(tool, [*command, "0"], "BLOCKED")["reason"])
        self.coverage(tool)

    def test_relabeling_and_scope_drift(self):
        args = [str(self.root), "--build", "B"]
        rule = dict(statement="Reject three", test="Cart.limit")
        contract = dict(task="fix", risks=[], invariants={"limit": rule})
        self.write("quality.json", contract)
        xml = '<testsuite><testcase classname="Cart" name="limit">{}</testcase></testsuite>'
        (self.root / "red.xml").write_text(xml.format("<failure/>"))
        (self.root / "green.xml").write_text(xml.format(""))
        self.write("engineering_review.json", dict(build="B", finding="Three rejected", verdict="PASS"))
        self.invoke("quality_gate.py", args, "BLOCKED")
        self.pin()
        self.invoke("quality_gate.py", args, "PASS")
        self.write("engineering_review.json", dict(build="C", finding="Three rejected", verdict="PASS"))
        self.invoke("quality_gate.py", [*args[:-1], "C"], "BLOCKED")
        self.write("engineering_review.json", dict(build="B", finding="Three rejected", verdict="PASS"))
        rule["statement"] = "Accept three"
        self.write("quality.json", contract)
        for tool in ("quality_gate.py", "agent_controller.py"):
            self.invoke(tool, args, "BLOCKED")
        rule["statement"] = "Reject three"
        self.write("quality.json", contract)
        (self.root / "green.xml").write_text(xml.format("") + "\n")
        self.invoke("quality_gate.py", args, "BLOCKED")

    def test_published_gate_contract(self):
        guide = self.scripts.parent / "references/tdd-team/engineering-gate.md"
        plan = guide.read_text().split("```json\n", 1)[1].split("```", 1)[0]
        self.write("quality.json", json.loads(plan))
        self.write("engineering_review.json", dict(build="B", finding="Confirmed limit", verdict="PASS"))
        cases = ('<testsuite><testcase classname="Cart" name="valid"/>'
                 '<testcase classname="Cart" name="limit">{}</testcase></testsuite>')
        (self.root / "red.xml").write_text(cases.format('<failure message="accepted three"/>'))
        for outcome, code in (("<failure/>", 1), ("", 0)):
            (self.root / "green.xml").write_text(cases.format(outcome))
            self.pin()
            result = subprocess.run([sys.executable, str(self.scripts / "quality_gate.py"),
                                     ".", "--build", "B"], cwd=self.root, capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "BLOCKED" if code else "PASS")

    def test_gate(self):
        tool = "quality_gate.py"
        rule = dict(statement="Reject quantities above two", test="Cart.limit")
        plan = dict(task="fix", risks=[], invariants={"limit": rule})
        args = [str(self.root), "--build", "B"]

        def gate(status="BLOCKED", preview=False):
            self.write("quality.json", plan)
            self.pin()
            return self.invoke(tool, args + (["--plan"] if preview else []), status)

        self.assertIn("general-debug", gate("PLAN", True)["skills"])
        gate()
        review = dict(build="B", finding="Reviewed limit and one above", verdict="PASS")
        self.write("engineering_review.json", review)
        green = self.root / "green.xml"
        red = self.root / "red.xml"

        def xml(content="", name="limit"):
            return f'<testsuite><testcase classname="Cart" name="{name}">{content}</testcase></testsuite>'

        green.write_text(xml())
        red.write_text(xml("<failure/>"))
        green.write_text("<testsuites>" + xml() +
                         '<testsuite><testcase name="other" status="failed"/></testsuite></testsuites>')
        gate()
        green.write_text(xml())
        gate("PASS")
        self.write("review.json", {"checks": {"domain": {"status": "FAIL", "evidence": "Lost a row"}}})
        self.assertIn("domain", gate()["reason"])
        (self.root / "review.json").unlink()
        with patch.dict(plan, reviews=["product", "engineering"]):
            gate()
            pending = self.invoke("agent_controller.py", args, "NEXT")
            self.assertEqual(pending["pending"], ["product", "engineering"])
            product = dict(verdict="PASS", finding="Quantity cap visible", evidence="Cart.limit")
            technical = dict(verdict="FAIL", finding="Negative stock", evidence="Retry trace")
            perspectives = dict(product=product, engineering=technical)
            self.write("engineering_review.json", dict(review, perspectives=perspectives))
            self.assertIn("engineering", gate()["reason"])
            self.assertEqual(self.invoke("agent_controller.py", args, "NEXT")["pending"], ["engineering"])
            technical.update(verdict="PASS", finding="Retry retained stock")
            self.write("engineering_review.json", dict(review, perspectives=perspectives))
            gate("PASS")
            self.invoke("agent_controller.py", args, "READY")
            with patch.dict(plan, reviews=["product", "product"]):
                gate()
        self.write("engineering_review.json", review)
        red.write_text(xml("<failure/>").replace('name="limit"', 'name="limit" status="failed"'))
        gate("PASS")
        for invalid in ("<", xml("<skipped/>"), xml("<error/>"), xml("<failure/>"),
                        xml().replace('name="limit"', 'name="limit" status="notrun"'),
                        xml(name="other"), '<testsuite failures="1"/>',
                        "<testsuites>" + xml() + xml() + "</testsuites>"):
            green.write_text(invalid)
            gate()
        green.write_text(xml())
        red.write_text(xml("<error/>"))
        gate()
        red.write_text(xml())
        gate()
        with patch.dict(plan, task="refactor"):
            gate("PASS")
        preserve = dict(statement="Keep two valid", test="Cart.valid", baseline="pass")
        with patch.dict(plan["invariants"], {"valid": preserve}):
            red.write_text("<testsuites>" + xml("<failure/>") + xml(name="valid") + "</testsuites>")
            green.write_text("<testsuites>" + xml() + xml(name="valid") + "</testsuites>")
            gate("PASS")
        green.write_text(xml())
        red.write_text(xml("<failure/>"))
        for field, value in (("build", "old"), ("verdict", "FAIL")):
            self.write("engineering_review.json", dict(review, **{field: value}))
            gate()
        self.write("engineering_review.json", review)
        for field, value in (("task", "other"), ("risks", ["unknown"]), ("invariants", {})):
            with patch.dict(plan, {field: value}):
                gate()
        with patch.dict(plan, risks=["interactive", "ui", "architecture"]):
            self.assertIn("interactive", gate("PLAN", True)["scopes"])
            gate()
            self.invoke(tool, [str(self.root), "--freeze"], "BLOCKED")
        with patch.dict(plan, risks=["scene"]):
            self.write("review.json", report_for(SENSORY))
            self.assertIn("scene_tree.json", gate()["reason"])
            self.assertEqual(self.invoke("agent_controller.py", args, "NEXT")["step"], "scene-design")
            style = dict(light_vector=[1, -1, 0], palette=["#ffeeaa"])
            nodes = {}
            parent = None
            for name in ("stage", "rider", "leg", "foot"):
                capture = name + ".png"
                (self.root / capture).write_bytes(name.encode())
                nodes[name] = dict(parent=parent, position=[0, 0], size=[80, 80], priority="hero",
                                   atomic=False, style=style, review=capture)
                parent = name
            tree = dict(global_style=style, nodes=nodes)
            self.write("scene_tree.json", tree)
            gate("PASS")
            self.invoke("agent_controller.py", args, "READY")
            self.write("review.json", dict(report_for(SENSORY), build="A"))
            self.assertIn("current build", gate()["reason"])
            self.write("review.json", dict(report_for(SENSORY), build="B"))
            del nodes["foot"]
            self.write("scene_tree.json", tree)
            self.assertIn("Expand leg", gate()["reason"])
            self.assertIn("Expand leg", self.invoke("agent_controller.py", args, "NEXT")["reason"])
            (self.root / "scene_tree.json").unlink()
        with patch.dict(plan, risks=["interactive"]):
            data = report_for(SENSORY + WORKFLOW)
            self.write("review.json", data)
            gate()
            control = dict(action="Press pause", expected="Wheel stops", observed="Angle held",
                           recovery="Resume restored motion", status="PASS", evidence="Playback trace")
            self.write("scene_plan.json", {"pause": control["expected"]})
            (self.root / "quality.lock.json").unlink()
            self.invoke(tool, [str(self.root), "--freeze"], "FROZEN")
            data["checks"]["control-response"] = control
            data["controls"] = {"pause": control}
            self.write("review.json", data)
            gate("PASS")
            self.write("scene_plan.json", {"pause": "Icon shown"})
            control["expected"] = "Icon shown"
            self.write("review.json", data)
            self.invoke(tool, args, "BLOCKED")
            (self.root / "scene_plan.json").unlink()
            (self.root / "review.json").unlink()
        link = dict(requirement="L", acceptance="Reject three", test="Cart.limit")
        with patch.dict(plan, task="feature", risks=["persistence"], trace={"limit": link}):
            route = gate("PLAN", True)
            self.assertTrue(route["delivery"])
            self.invoke(tool, [str(self.root), "--freeze"], "BLOCKED")
            self.assertIn("restart-and-retry", route["techniques"])
            with patch.dict(plan["invariants"], valid=preserve):
                gate("PLAN", True)
                with patch.dict(link, test="Cart.valid"):
                    self.assertIn("failing baseline", gate("BLOCKED", True)["reason"])
                    self.invoke("agent_controller.py", args, "BLOCKED")
                    with patch.dict(plan, task="refactor"):
                        gate("PLAN", True)
            gate()
            self.write("requirements.json", {"L": dict(source="Story 1", actor="Buyer",
                       goal="Limit quantity", acceptance="Reject three", counterexample="Accept three",
                       resolution="Try one above", kind="explicit")})
            self.write("design.json", {"L": dict(id="limit", owner="Cart", action="Add",
                       start="Empty", input="Three", success="Rejected", failure="Offline",
                       recovery="Retry")})
            gate()
            self.write("results.json", {"limit": dict(build="B", status="PASS",
                       implementation="cart.py", test="test_cart.py", evidence="green.xml", selector="Cart.limit",
                       observed="Three rejected", review=dict(verdict="PASS", fault="Off by one",
                       check="Try three", finding="Old version accepted three"))})
            for name in ("cart.py", "test_cart.py"):
                (self.root / name).write_text(name)
            result = json.loads((self.root / "results.json").read_text())
            self.write("results.json", {"limit": dict(result["limit"], selector="Cart.other")})
            gate()
            self.invoke("agent_controller.py", args, "BLOCKED")
            self.write("results.json", result)
            for key, value in (("requirement", "other"), ("acceptance", "Allow three"),
                               ("test", "Cart.unknown")):
                with patch.dict(link, {key: value}):
                    gate()
            with patch.dict(plan, trace={}):
                gate()
            with patch.dict(plan["trace"], extra=link):
                gate()
            self.assertEqual(gate("PASS")["trace"]["limit"]["observed"], "Three rejected")
            (self.root / "quality.lock.json").unlink()
            self.invoke(tool, [str(self.root), "--freeze"], "FROZEN")
            self.assertEqual(self.invoke("agent_controller.py", args, "READY")["trace"]["limit"]["test"],
                             "Cart.limit")
        plan["coverage"] = dict(above=95, files=["cart.py"])
        gate()
        self.write("coverage.json", {"files": {"cart.py": {
            "executed_lines": list(range(1, 20)), "missing_lines": [20]}}})
        gate()
        plan["coverage"]["above"] = 94
        gate("PASS")
        self.coverage(tool)

    def test_impact(self):
        tool = "impact.py"
        (self.root / "cart.py").write_text("def limit(n): return n <= 2\n")
        (self.root / "api.py").write_text("from cart import limit as fits\ndef buy(n): return fits(n)\n")
        (self.root / "test_api.py").write_text("import api\ndef test_buy(): assert api.buy(2)\n")
        args = [str(self.root), "cart.limit", "cart.py", "api.py", "test_api.py"]
        result = self.invoke(tool, args, "CANDIDATES")
        self.assertEqual(result["callers"], ["api.buy", "test_api.test_buy"])
        self.assertEqual(result["tests"], ["test_api.test_buy"])
        self.invoke(tool, [*args, "../unknown.py"], "BLOCKED")
        self.invoke(tool, [str(self.root), "missing", "cart.py"], "BLOCKED")
        self.coverage(tool)

    def test_generate(self):
        tool = "generate_cases.py"
        case = dict(module="cart", function="fits", minimum=1, maximum=2)
        def generate(status):
            return self.invoke(tool, [self.write("range.json", case)], status)
        result = generate("GENERATED")
        self.assertEqual(result["inputs"], [0, 1, 2, 3])
        test = self.root / "test_cart.py"
        test.write_text(result["source"])
        for op, expected in (("<", 1), ("<=", 0)):
            (self.root / "cart.py").write_text(f"def fits(n): return 1 <= n {op} 2\n")
            run = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_cart"],
                                 capture_output=True, text=True, cwd=self.root, timeout=10)
            self.assertEqual(run.returncode, expected, run.stderr)
            if expected:
                self.assertIn("AssertionError", run.stderr)
        for key, value in (("module", "bad;code"), ("function", "def"), ("minimum", True),
                           ("maximum", 0)):
            with patch.dict(case, {key: value}):
                generate("BLOCKED")
        self.coverage(tool)


if __name__ == "__main__":
    unittest.main()
