"""Exercise staged orchestration, repository indexing and matched trial capture."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from test_tdd_agent_quality import StagedTools
from test_tdd_design_review import ARCHITECTURE, report_for


class ControllerTests(StagedTools):
    def test_controller(self):
        tool = "agent_controller.py"
        args = [str(self.root), "--build", "B"]

        def step(expected, *extra):
            if (self.root / "quality.json").exists():
                self.pin()
            result = self.invoke(tool, [*args, *extra], "NEXT")
            self.assertEqual(result["step"], expected, result)

        step("requirements")
        contract = dict(task="feature", risks=[], trace={"save": dict(
            requirement="R1", acceptance="Persist", test="Cart.save")}, invariants={
            "save": dict(statement="Persist", test="Cart.save")})
        self.write("quality.json", {k: v for k, v in contract.items() if k != "trace"})
        self.assertEqual(self.invoke(tool, args, "NEXT")["step"], "requirements")
        self.write("quality.json", contract)
        self.assertEqual(self.invoke(tool, args, "NEXT")["step"], "requirements")
        self.write("requirements.json", {"R1": dict(kind="explicit", source="Story 4",
                   actor="Buyer", goal="Save", acceptance="Persist", counterexample="Memory only",
                   resolution="Reload")})
        self.assertEqual(self.invoke(tool, args, "NEXT")["step"], "design")
        self.write("design.json", {"R1": dict(id="save", owner="Cart", action="Save",
                   start="Empty", input="Add", success="Persist", failure="Offline", recovery="Retry")})
        self.write("quality.json", {k: v for k, v in contract.items() if k != "trace"})
        pending = self.invoke(tool, args, "NEXT")
        self.assertEqual(pending["step"], "trace")
        self.assertEqual(pending["selectors"], {"save": "Cart.save"})
        self.invoke("quality_gate.py", [str(self.root), "--freeze"], "BLOCKED")
        self.write("quality.json", contract)
        self.assertEqual(self.invoke(tool, args, "NEXT")["step"], "freeze")
        step("baseline")
        xml = '<testsuite><testcase classname="Cart" name="save">{}</testcase></testsuite>'
        (self.root / "red.xml").write_text(xml.format("<failure/>"))
        step("implement")
        contract["task"] = "fix"
        del contract["trace"]
        self.write("quality.json", contract)
        step("execute")
        green = self.root / "green.xml"
        green.write_text(xml.format("<skipped/>"))
        step("execute")
        green.write_text(xml.format("").replace("<testcase ", '<testcase status="failed" '))
        step("diagnose")
        (self.root / "red.xml").write_text(xml.format(""))
        step("baseline")
        (self.root / "red.xml").write_text(xml.format("<failure/>"))
        green.write_text(xml.format("<failure/>"))
        step("diagnose")
        step("diagnose", "--attempt", "first")
        stale = self.invoke(tool, [str(self.root), "--build", "C", "--attempt", "stale"], "NEXT")
        self.assertEqual(stale["step"], "capture")
        green.write_text(xml.format('<failure message="unrecorded"/>'))
        self.invoke(tool, [*args, "--attempt", "tampered"], "BLOCKED")
        green.write_text(xml.format("<failure/>"))
        step("diagnose", "--attempt", "first")
        step("compare", "--attempt", "second")
        step("reassess", "--attempt", "third")
        step("isolate", "--attempt", "fourth")
        green.write_text(xml.format('<error type="ImportError"/>'))
        step("diagnose", "--attempt", "environment")
        green.write_text(xml.format(""))
        step("review")
        self.write("engineering_review.json", dict(build="B", finding="Reload verified", verdict="PASS"))
        self.invoke(tool, args, "READY")
        contract["risks"] = ["architecture"]
        self.write("quality.json", contract)
        (self.root / "quality.lock.json").unlink()
        self.assertEqual(self.invoke(tool, args, "NEXT")["step"], "architecture")
        guide = self.scripts.parent / "references/tdd-team/engineering-gate.md"
        example = guide.read_text().split("## Compare architecture options")[1]
        decision = json.loads(example.split("```json\n")[1].split("```", 1)[0])
        self.write("architecture.json", decision)
        step("design-review")
        self.write("review.json", report_for(ARCHITECTURE))
        self.invoke(tool, args, "READY")
        self.write("architecture.json", dict(decision, reason="Changed after review"))
        self.invoke(tool, args, "BLOCKED")
        (self.root / "review.json").unlink()
        decision["selected"] = "memory"
        self.write("architecture.json", decision)
        self.invoke(tool, args, "BLOCKED")
        contract["risks"] = ["ui"]
        self.write("quality.json", contract)
        step("design-review")
        contract["risks"] = []
        contract["coverage"] = dict(above=95, files=["cart.py"])
        self.write("quality.json", contract)
        step("coverage")
        self.write("coverage.json", dict(files={"cart.py": dict(executed_lines=[1], missing_lines=[2])}))
        self.pin()
        self.invoke(tool, args, "BLOCKED")
        self.coverage(tool)

    def test_map(self):
        tool = "repo_map.py"
        files = {"store.go": "func Save() {}",
                 "view.ts": "export function show() { Save(); }",
                 "ops.c": "int work(void) { return Save(); }",
                 "ops.hpp": "class Queue {};",
                 "TestApp.java": "class TestApp { void testSave() { Save(); } }",
                 "run.sh": "start() { Save; }",
                 "app.py": "from store import Save\ndef run(): return Save()"}
        for name, value in files.items():
            (self.root / name).write_text(value)
        (self.root / "link.py").symlink_to(self.root / "app.py")
        cache = str(self.root / "index.json")
        args = [str(self.root), "Save", "--cache", cache, "--limit", "2"]
        # Restrict the source root to the fixture, excluding staged skills.
        source = self.root / "sample"
        source.mkdir()
        for name in [*files, "link.py"]:
            (self.root / name).rename(source / name)
        args[0] = str(source)
        (source / "go.mod").write_text("module sample")
        (source / "run.sh").write_text("start() { Save; }\n" * 6)
        (source / "large.js").write_bytes(b"x" * 1000001)
        result = self.invoke(tool, args, "CANDIDATES")
        self.assertEqual(result["indexed"], len(files))
        self.assertEqual(len(result["files"]), 2)
        self.assertEqual(result["files"][0]["path"], "store.go")
        self.assertEqual(result["oversized"], 1)
        self.assertIn("go.mod", result["files"][0]["build"])
        testing = self.invoke(tool, args + ["--phase", "test"], "CANDIDATES")
        self.assertEqual(testing["files"][0]["path"], "TestApp.java")
        self.assertEqual(testing["files"][0]["lines"], [1])
        self.assertEqual(self.invoke(tool, args, "CANDIDATES")["updated"], 0)
        (source / "store.go").unlink()
        (source / "view.ts").write_text("export function Save() {}")
        result = self.invoke(tool, args[:-1] + ["10"], "CANDIDATES")
        self.assertEqual(result["updated"], 1)
        self.assertEqual({f["path"] for f in result["files"]}, set(files) - {"store.go", "ops.hpp"})
        self.assertIn("Queue", self.invoke(tool, [str(source), "Queue"], "CANDIDATES")["files"][0]["definitions"])
        self.write("index.json", {"user": "owned"})
        self.invoke(tool, args, "BLOCKED")
        self.coverage(tool)

    def test_trial(self):
        tool = "run_trials.py"
        agent = self.root / "agent.py"
        agent.write_text("import json,sys,pathlib\nq=json.load(sys.stdin)\n"
                         "assert 'checks' not in q\npathlib.Path('product').write_text(q['prompt'])\n"
                         "print(json.dumps(dict(tokens=7, model=q['model'])))")
        judge = self.root / "judge.py"
        judge.write_text("import json,sys,pathlib\nq=json.load(sys.stdin)\n"
                         "assert pathlib.Path('product').read_text()==q['prompt']\n"
                         "print(json.dumps(dict(checks=dict.fromkeys(q['checks'], True), evidence='fixture inspected')))")
        args = [str(self.root / "trial"), "--model", "fixture", "--seed", "one",
                "--suite", "candidate", "--budget", "10", "--agent", str(agent), "--judge", str(judge)]
        self.invoke(tool, args, "CAPTURED")
        self.invoke(tool, args, "BLOCKED")
        report = self.root / "trial/run.json"
        before = report.read_bytes()
        args[0] = str(self.root / "baseline")
        args[6] = "baseline"
        self.invoke(tool, args, "CAPTURED")
        result = subprocess.run([sys.executable, str(self.scripts / "benchmark.py"),
                                 str(self.root / "baseline/run.json"), str(report)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(report.read_bytes(), before)
        agent.write_text("raise SystemExit(3)")
        args[0] = str(self.root / "failed")
        self.invoke(tool, args, "BLOCKED")
        self.assertFalse((self.root / "failed/run.json").exists())
        agent.write_text("print('{ \"model\": \"fixture\", \"tokens\": 11 }')")
        args[0] = str(self.root / "over-budget")
        self.invoke(tool, args, "BLOCKED")
        self.assertFalse((self.root / "over-budget/run.json").exists())
        self.coverage(tool)


if __name__ == "__main__":
    unittest.main()
