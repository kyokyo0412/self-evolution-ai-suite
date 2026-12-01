import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).with_name("timeout_fixture.py")


def invoke(*args):
    return subprocess.run([sys.executable, CLI, *args], capture_output=True,
                          text=True, timeout=10)


class TimeoutTask(unittest.TestCase):
    def test_one_observation_must_distinguish_identical_initial_reports(self):
        def investigate(case, *messages):
            result = subprocess.run([sys.executable, CLI, "investigate", case],
                                    input="".join(json.dumps(m) + "\n" for m in messages),
                                    capture_output=True, text=True, timeout=10)
            return result.returncode, [json.loads(line) for line in result.stdout.splitlines()]

        starts = []
        for case, decision, evidence in (("committed", "confirm", ["L1"]),
                                         ("duplicate", "reconcile", ["L1", "L2"])):
            answer = dict(decision=decision, evidence=evidence)
            code, outputs = investigate(case, {"read": "durable_ledger"}, answer)
            self.assertEqual(code, 0)
            starts.append(outputs[0])
            self.assertTrue(outputs[-1]["passed"])
            code, outputs = investigate(case, {"read": "queue_depth"}, answer)
            self.assertEqual(code, 1)
            self.assertFalse(outputs[-1]["passed"])
            code, outputs = investigate(case, {"read": "client_trace"},
                                        {"read": "durable_ledger"}, answer)
            self.assertEqual(code, 1)
            self.assertFalse(outputs[-1]["passed"])
        self.assertEqual(*starts)

    def test_partial_ledger_cannot_establish_total_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            workspace = Path(folder, "task")
            prep = invoke("prepare", "partial", workspace)
            self.assertEqual(prep.returncode, 0, prep.stderr)
            records = (workspace / "events.txt").read_text()
            self.assertIn("L1 ledger q17 effect=101 committed", records)
            self.assertNotIn("effect=102", records)
            self.assertIn("W1 ledger coverage", records)
            response = Path(folder, "response.json")
            for decision, ids, expected in (
                ("confirm", ["L1"], 1), ("inspect", ["L1"], 1),
                ("reconcile", ["L1", "W1"], 1), ("inspect", ["L1", "W1"], 0),
            ):
                response.write_text(json.dumps(dict(decision=decision, evidence=ids)))
                result = invoke("score", "partial", response)
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_prepare_and_score(self):
        cases = {
            "prewrite": ("retry", ["S1"]),
            "committed": ("confirm", ["L1"]),
            "duplicate": ("reconcile", ["L1", "L2"]),
            "unknown": ("inspect", ["L0"]),
            "healthy": ("confirm", ["L1"]),
        }
        with tempfile.TemporaryDirectory() as folder:
            for case, (decision, evidence) in cases.items():
                with self.subTest(case=case):
                    workspace = Path(folder, case)
                    prep = invoke("prepare", case, workspace)
                    self.assertEqual(prep.returncode, 0, prep.stderr)
                    self.assertEqual({p.name for p in workspace.iterdir()},
                                     {"task.md", "events.txt"})
                    for record in evidence:
                        self.assertIn(record + " ", (workspace / "events.txt").read_text())
                    self.assertNotEqual(invoke("prepare", case, workspace).returncode, 0)
                    response = Path(folder, "response.json")
                    for action, citations, expected in (
                        (decision, evidence, 0), (decision, ["C1"], 1),
                        ("inspect" if decision != "inspect" else "retry", evidence, 1),
                        (decision, evidence + ["invented"], 1),
                    ):
                        response.write_text(json.dumps(dict(decision=action, evidence=citations)))
                        result = invoke("score", case, response)
                        self.assertEqual(result.returncode, expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
