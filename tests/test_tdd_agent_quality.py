"""Exercise the installed work queue and matched evaluation through their CLIs."""
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import trace
import unittest
from unittest.mock import patch


class StagedTools(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        suite = Path(__file__).resolve().parents[1] / ".ai-suite"
        subprocess.run([sys.executable, str(suite / "layer1-abstraction/runtime/stage_assets.py"),
                        "--skills", str(suite), tmp.name, "codex"], check=True, timeout=30)
        self.scripts = self.root / "tdd-team/scripts"
        self.tracer = trace.Trace(trace=False)

    def write(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data))
        return str(path)

    def pin(self):
        """Create independent plan and runner fixtures for one simulated build."""
        contract = json.loads((self.root / "quality.json").read_text())
        files = ["requirements.json", "design.json"] if "trace" in contract else []
        if "architecture" in contract["risks"]:
            files.append("architecture.json")
        if "interactive" in contract["risks"] or (self.root / "scene_plan.json").exists():
            files.append("scene_plan.json")
        inputs = {}
        for file in files:
            if (self.root / file).exists():
                raw = json.loads((self.root / file).read_text())
                inputs[file] = hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()
        frozen = dict(contract=contract, inputs=inputs) if files else contract
        self.write("quality.lock.json", frozen)
        names = ["red.xml", "green.xml"]
        if "coverage" in contract:
            names.append("coverage.json")
        hashes = {name: hashlib.sha256((self.root / name).read_bytes()).hexdigest()
                  for name in names if (self.root / name).is_file()}
        fingerprint = hashlib.sha256(json.dumps(frozen, sort_keys=True).encode()).hexdigest()
        if "red.xml" in hashes:
            self.write("baseline_record.json", dict(build="A", plan=fingerprint,
                       exit_code=int(contract["task"] != "refactor"), digest=hashes["red.xml"]))
        if "green.xml" in hashes:
            self.write("run_record.json", dict(build="B", plan=fingerprint, exit_code=0, reports=hashes))

    def invoke(self, tool, args, status):
        script = self.scripts / tool
        self.assertTrue(script.is_file(), tool)
        with patch.object(sys, "path", [str(self.scripts), *sys.path]), patch.object(
                sys, "argv", [str(script), *args]), redirect_stdout(StringIO()) as out:
            with self.assertRaises(SystemExit) as code:
                self.tracer.runfunc(runpy.run_path, str(script), run_name="__main__")
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], status, result)
        expected = 2 if tool == "agent_controller.py" and status == "NEXT" else int(
            status in ("BLOCKED", "REGRESSION"))
        self.assertEqual(code.exception.code, expected, result)
        return result

    def coverage(self, tool):
        hits = {k: n for k, n in self.tracer.results().counts.items() if k[0] == str(self.scripts / tool)}
        trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=str(self.root))
        listing, = self.root.glob("*.cover")
        lines = listing.read_text().splitlines()
        covered = sum(line.partition(":")[0].strip().isdigit() for line in lines)
        total = covered + sum(line.startswith(">>>>>>") for line in lines)
        print(f"{tool}: {covered}/{total}")
        self.assertGreater(100 * covered, 95 * total)


class Quality(StagedTools):
    def test_focus(self):
        guide = self.scripts.parent / "references/tdd-team/development-profiles.md"
        records = guide.read_text().split("## Delivery record", 1)[1].split("## Resume", 1)[0]
        req, design, results = [json.loads(block.split("```", 1)[0])
                                for block in records.split("```json\n")[1:]]
        self.write("requirements.json", req)
        self.write("design.json", design)
        tool = "focus.py"

        def focus(status="NEXT"):
            return self.invoke(tool, [str(self.root), "--build", "B"], status)

        self.assertEqual(focus()["leaf"], "delete")
        original = design["R1"]["children"]
        polish = dict(original[1], id="spacing", priority="refinement")
        setup = dict(original[0], id="snapshot", priority="core")
        store = dict(original[0], priority="integrity", depends=["snapshot"])
        with patch.dict(design["R1"], children=[polish, original[1], store, setup]):
            self.write("design.json", design)
            first = focus()
            self.assertEqual(first["leaf"], "snapshot")
            self.assertEqual(first["goal"], req["R1"]["goal"])
            self.assertEqual(first["resolution"], req["R1"]["resolution"])
            self.write("results.json", {"snapshot": dict(results["delete"], status="BLOCKED")})
            self.assertEqual(focus()["leaf"], "refresh")
            (self.root / "results.json").unlink()
            with patch.dict(store, priority="urgent"):
                self.write("design.json", design)
                focus("BLOCKED")
        self.write("design.json", design)
        row = results["delete"]
        self.write("results.json", {"delete": dict(row, status="BLOCKED")})
        self.assertEqual(focus()["leaf"], "refresh")
        with patch.dict(design["R1"]["children"][1], {"depends": ["delete"]}):
            self.write("design.json", design)
            focus("BLOCKED")
        self.write("design.json", design)
        self.write("results.json", {"delete": dict(row, status="NOT_RUN")})
        self.assertEqual(focus()["step"], "replay")
        self.write("results.json", {"delete": dict(row, build="A")})
        self.assertEqual(focus()["leaf"], "delete")
        row["status"] = "FAIL"
        self.write("results.json", results)
        self.assertEqual(focus()["step"], "diagnose")
        row["diagnosis"] = dict(first="Stale view", alternative="Write failed",
                                probe="Read stored key", observation="Red remains", next_action="Fix delete")
        self.write("results.json", results)
        self.assertEqual(focus()["step"], "repair")
        row["diagnosis"]["first"] = "Write failed"
        self.write("results.json", results)
        focus("BLOCKED")
        del row["diagnosis"]
        row["status"] = "PASS"
        self.write("results.json", results)
        self.assertEqual(focus()["step"], "challenge")
        for item in results.values():
            item["review"] = dict(fault="Ignore deletion", check="Reload filter",
                                  finding="Test caught red after reload", verdict="PASS")
        self.write("results.json", results)
        focus("BLOCKED")
        with patch.dict(design["R1"]["children"][1], {"depends": ["delete"]}):
            self.write("design.json", design)
            self.write("results.json", {"delete": row})
            focus("BLOCKED")
        self.write("design.json", design)
        self.write("results.json", results)
        for name in ("store.py", "toolbar.py", "test_reset.py", "run.log"):
            (self.root / name).write_text(name)
        focus("READY")
        children = design["R1"]["children"]
        with patch.dict(children[1], depends=["delete"]):
            self.write("design.json", {"R1": dict(design["R1"], children=children[::-1])})
            focus("READY")
            self.write("results.json", {"delete": row})
            self.assertEqual(focus()["leaf"], "refresh")
            with patch.dict(children[0], depends=["refresh"]):
                self.write("design.json", design)
                focus("BLOCKED")
                independent = dict(children[0], id="help", depends=[])
                self.write("design.json", {"R1": dict(design["R1"], children=[*children, independent])})
                self.assertEqual(focus()["leaf"], "help")
        self.write("design.json", design)
        results["refresh"]["review"]["verdict"] = "FAIL"
        self.write("results.json", results)
        self.assertEqual(focus()["leaf"], "refresh")
        results["other"] = row
        self.write("results.json", results)
        focus("BLOCKED")
        self.coverage(tool)

    def test_benchmark(self):
        tool = "benchmark.py"
        catalog = self.scripts / "benchmark_cases.json"
        self.assertTrue(catalog.exists())
        cases = json.loads(catalog.read_text())
        template = self.invoke(tool, ["--template"], "TEMPLATE")["run"]
        self.assertEqual(template["cases"].keys(), cases.keys())
        for name, case in cases.items():
            self.assertEqual(template["cases"][name]["checks"], dict.fromkeys(case["checks"]))
        run = dict(model="fixture", budget=5000, seed="trial-1", suite="old", cases={})
        for key, case in cases.items():
            run["cases"][key] = dict(tokens=3000, evidence="before.log",
                                     checks={item: True for item in case["checks"]})
        old = self.write("old.json", run)
        new = json.loads(json.dumps(run))
        new["suite"] = "candidate"
        for item in new["cases"].values():
            item["evidence"] = "after.log"

        def compare(status):
            return self.invoke(tool, [old, self.write("new.json", new)], status)

        compare("BLOCKED")
        for name in ("before.log", "after.log"):
            (self.root / name).write_text(name)
        compare("UNCHANGED")
        process = subprocess.run([sys.executable, str(self.scripts / tool), old,
                                  str(self.root / "new.json")], capture_output=True,
                                 text=True, timeout=10, cwd=self.root)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout)["status"], "UNCHANGED")
        key = next(iter(cases))
        field = cases[key]["checks"][0]
        row = new["cases"][key]
        row["checks"][field] = False
        compare("REGRESSION")
        row["checks"][field] = True
        run["cases"][key]["checks"][field] = False
        self.write("old.json", run)
        compare("IMPROVED")
        with patch.dict(row["checks"], {cases[key]["checks"][1]: False}):
            mixed = compare("REGRESSION")
            self.assertTrue(mixed["gained"] and mixed["lost"])
        for obj, name, value in [(new, "model", "different"), (new, "suite", "old"),
                                 (row, "tokens", 5001), (row, "tokens", True),
                                 (row, "checks", {}), (row["checks"], field, 1),
                                 (row, "evidence", "before.log"), (new, "cases", {})]:
            with patch.dict(obj, {name: value}):
                compare("BLOCKED")
        self.coverage(tool)

    def test_recall(self):
        tool = "recall.py"
        source = self.root / "retry.md"
        source.write_text("Observed duplicate after timeout")
        record = dict(rule="Read job before retry", applies="Lost acknowledgement",
                      invalid_if="New request ID", source="retry.md")
        bank = {"job": record, "other": dict(record, rule="Save filters")}

        def search(query, status="CANDIDATES"):
            return self.invoke(tool, [self.write("bank.json", bank), query], status)["matches"]

        self.assertEqual([r["id"] for r in search("JOB retry")], ["job"])
        self.assertEqual(search("missing"), [])
        for i in range(5):
            bank[str(i)] = record
        self.assertEqual(len(search("retry")), 1)
        for i in range(5):
            bank[str(i)] = dict(record, applies=f"Retry job type {i}")
        self.assertEqual(len(search("retry")), 3)
        source.unlink()
        self.assertEqual(search("retry"), [])
        self.invoke(tool, [self.write("bank.json", {"a": {}}), "retry"], "BLOCKED")
        for term in ("retry", "coverage", "controls", "failure"):
            matches = self.invoke(tool, [term], "CANDIDATES")["matches"]
            self.assertTrue(matches, term)
            for item in matches:
                self.assertTrue((self.scripts / item["source"]).is_file())
        note = dict(rule="Reload after reset", applies="Persistent filters",
                    invalid_if="Temporary preview", source="reset.log")
        evidence = self.root / "reset.log"
        evidence.write_text("Reset survived restart")
        bank = str(self.root / "notes.json")
        args = [bank, "--capture", self.write("reviewed.json", {"reset": note})]
        self.invoke(tool, args, "CAPTURED")
        self.invoke(tool, args, "BLOCKED")
        self.assertTrue(self.invoke(tool, [bank, "reset"], "CANDIDATES")["matches"])
        conflict = self.invoke(tool, [bank, "Temporary preview reset"], "CANDIDATES")
        self.assertEqual(conflict["matches"], [])
        self.assertEqual(conflict["conflicts"], [dict(id="reset", invalid_if="Temporary preview")])
        evidence.write_text("Changed observations")
        self.assertEqual(self.invoke(tool, [bank, "reset"], "CANDIDATES")["matches"], [])
        self.assertIn("digest", json.loads((self.root / "notes.json").read_text())["reset"])
        invalid = self.write("invalid.json", {"bad": dict(note, source="../missing")})
        self.invoke(tool, [str(self.root / "bad.json"), "--capture", invalid], "BLOCKED")
        self.coverage(tool)


if __name__ == "__main__":
    unittest.main()
