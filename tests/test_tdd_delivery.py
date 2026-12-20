"""Exercise the staged delivery checker with a saved-filter contract."""
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import trace
import unittest
from unittest.mock import patch


class Delivery(unittest.TestCase):
    def test_delivery(self):
        suite = Path(__file__).resolve().parents[1] / ".ai-suite"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run([sys.executable, str(suite / "layer1-abstraction/runtime/stage_assets.py"),
                            "--skills", str(suite), tmp, "codex"], check=True, timeout=30)
            script = root / "tdd-team/scripts/check_delivery.py"
            self.assertTrue(script.is_file(), "missing staged delivery checker")
            skill = script.parents[1]
            guide = (skill / "references/tdd-team/development-profiles.md").read_text()
            example = guide.split("## Delivery record", 1)[1].split("## Resume", 1)[0]
            self.assertIn("check_delivery.py", (skill / "SKILL.md").read_text())
            tracer = trace.Trace(trace=False)
            req = dict(kind="explicit", source="User story 4", actor="Operator",
                       goal="Clear saved filter", acceptance="Reload shows all records",
                       counterexample="Only the visible field clears", resolution="Reload after reset")
            leaf = dict(id="delete", owner="FilterStore", action="Delete saved key")
            design = dict(id="reset", owner="Toolbar", action="Reset saved filters",
                          children=[leaf], start="Saved red", input="Click reset",
                          success="Reload shows all records", failure="Delete refused",
                          recovery="Keep red and allow retry")
            result = dict(implementation="store.py", test="test_reset.py", evidence="run.log",
                          observed="Reload returned all rows", build="B", status="PASS")
            for name in ("store.py", "test_reset.py", "run.log"):
                (root / name).write_text(name)
            docs = [{"R1": req}, {"R1": design}, {"delete": result}]
            paths = [root / name for name in ("requirements.json", "design.json", "results.json")]

            def check(stage=3, ok=False, raw=None):
                for path, doc in zip(paths, docs):
                    path.write_text(json.dumps(doc))
                if raw:
                    paths[0].write_text(raw)
                args = [str(script), *map(str, paths[:stage])]
                if stage == 3:
                    args.extend(["--build", "B"])
                with patch.object(sys, "argv", args), redirect_stdout(StringIO()) as out:
                    with self.assertRaises(SystemExit) as code:
                        tracer.runfunc(runpy.run_path, str(script), run_name="__main__")
                self.assertEqual(code.exception.code, 0 if ok else 1, out.getvalue())
                self.assertEqual(json.loads(out.getvalue())["status"], "PASS" if ok else "BLOCKED")

            for stage in (1, 2, 3):
                check(stage, True)
            for raw in ('{"R":1,"R":2}', '{}', '[]', '{"R":null}', '{'):
                check(raw=raw)
            for obj, key, value in [
                (req, "kind", "optional"), (req, "counterexample", "TODO"),
                (req, "counterexample", "  Reload shows all records "),
                (req, "resolution", "NOT_RUN"), (req, "source", "---"),
                (design, "failure", design["success"]),
                (req, "resolution", "unresolved"), (design, "failure", ""),
                (design, "children", {}), (leaf, "id", "reset"),
                (result, "status", "FAIL"), (result, "build", "A"),
                (result, "implementation", "../store.py"), (result, "test", "missing"),
                (result, "evidence", "store.py"),
                (result, "observed", "PASS"), (result, "evidence", str(root / "run.log")),
            ]:
                with self.subTest(key=key):
                    with patch.dict(obj, {key: value}):
                        check()
            docs[0]["R2"] = req
            check()
            del docs[0]["R2"]
            design["children"].append(dict(leaf, id="refresh"))
            check()
            docs[2]["refresh"] = result
            check(ok=True)
            checker = runpy.run_path(str(script))["check"]
            args = Namespace(requirements=paths[0], design=paths[1], results=paths[2], build="B")
            link = dict(requirement="R1", acceptance=req["acceptance"], test="Filter.reset")
            links = dict.fromkeys(docs[2], link)
            with self.assertRaisesRegex(ValueError, "planned selector"):
                tracer.runfunc(checker, args, links)
            result["selector"] = "Filter.reset"
            check(ok=True)
            with self.assertRaisesRegex(ValueError, "distinct observation"):
                tracer.runfunc(checker, args, links)
            docs[2]["refresh"] = dict(result, observed="Toolbar repainted all rows")
            check(ok=True)
            report = tracer.runfunc(checker, args, links)
            self.assertEqual(report["trace"].keys(), docs[2].keys())
            with self.assertRaisesRegex(ValueError, "Missing IDs"):
                tracer.runfunc(checker, args, {"delete": link})
            with patch.dict(req, acceptance="Reset only the visible field"):
                check(ok=True)
                with self.assertRaisesRegex(ValueError, "reconcile R1"):
                    tracer.runfunc(checker, args, links)
            (root / "run.log").write_text("")
            check()
            docs[:] = [json.loads(block.split("```", 1)[0])
                       for block in example.split("```json\n")[1:]]
            self.assertEqual(len(docs), 3)
            (root / "toolbar.py").write_text("toolbar fixture")
            (root / "run.log").write_text("fixture run")
            check(ok=True)
            hits = {key: n for key, n in tracer.results().counts.items() if key[0] == str(script)}
            trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=tmp)
            listing, = root.glob("*.cover")
            lines = listing.read_text().splitlines()
            covered = sum(line.partition(":")[0].strip().isdigit() for line in lines)
            total = covered + sum(line.startswith(">>>>>>") for line in lines)
            print(f"Delivery checker executable lines: {covered}/{total}")
            self.assertGreater(100 * covered, 95 * total)


if __name__ == "__main__":
    unittest.main()
