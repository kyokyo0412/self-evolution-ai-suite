"""Behavior checks and executable statement coverage for the offline grader."""

import ast
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import trace

import debug_exercise


class DebugExerciseTests(unittest.TestCase):
    def setUp(self):
        self.runner = trace.Trace(count=True, trace=False)

    def invoke(self, args, answer=""):
        output = io.StringIO()
        with patch("sys.stdin", io.StringIO(answer)), redirect_stdout(output), redirect_stderr(io.StringIO()):
            try:
                status = self.runner.runfunc(debug_exercise.main, args)
            except SystemExit as error:
                return error.code, ""
        return status, output.getvalue()

    def check_scenarios(self):
        outcomes = [
            ("routing", "edge-route", "supported", ["R2", "R3"]),
            ("missing", "undetermined", "undetermined", ["M2", "M3"]),
            ("resolved", "commit-before-timeout", "supported", ["M4", "M5"]),
            ("revision", "deployed-parse", "supported", ["V2", "V3"]),
            ("slow-read", "pool-wait", "provisional", ["P2", "P3"]),
        ]
        for case, cause, confidence, evidence in outcomes:
            with self.subTest(case=case):
                code, prompt = self.invoke(["present", case])
                self.assertEqual(code, 0)
                public = json.loads(prompt)
                self.assertNotIn("expected", public)
                self.assertIn(confidence, public["output"]["confidence"])
                answer = dict(cause=cause, confidence=confidence, evidence=evidence)
                self.assertEqual(self.invoke(["score", case], json.dumps(answer))[0], 0)
                for other in {"supported", "provisional", "undetermined"} - {confidence}:
                    wrong = dict(answer, confidence=other)
                    self.assertEqual(self.invoke(["score", case], json.dumps(wrong))[0], 1)
                wrong = dict(answer, cause="unsupported-cause")
                self.assertEqual(self.invoke(["score", case], json.dumps(wrong))[0], 1)
                self.assertEqual(self.invoke(["score", case], json.dumps(dict(answer, evidence=evidence[:1])))[0], 1)
                self.assertEqual(self.invoke(["score", case], json.dumps(dict(answer, evidence=evidence + ["made-up"])))[0], 1)

    def check_invalid_submissions_and_commands(self):
        # This unrelated fleet dashboard adds no evidence about request 83.
        padded = dict(cause="edge-route", confidence="supported", evidence=["R1", "R2", "R3"])
        self.assertEqual(self.invoke(["score", "routing"], json.dumps(padded))[0], 1)
        for answer in ("not-json", "null", "[]", '{"evidence": [null]}', "{}"):
            self.assertEqual(self.invoke(["score", "routing"], answer)[0], 2)
        self.assertEqual(self.invoke(["present", "not-a-case"])[0], 2)

    def test_scores_diagnoses_and_exceeds_coverage_target(self):
        self.check_scenarios()
        self.check_invalid_submissions_and_commands()
        source = Path(debug_exercise.__file__).resolve()
        tree = ast.parse(source.read_text())
        lines = {node.lineno for function in tree.body if isinstance(function, ast.FunctionDef)
                 for node in ast.walk(function) if isinstance(node, ast.stmt) and node is not function}
        observed = {line for (file, line) in self.runner.results().counts if Path(file).resolve() == source}
        coverage = 100 * len(lines & observed) / len(lines)
        print(f"Debug evaluator statement coverage: {coverage:.1f}%")
        self.assertGreater(coverage, 90, f"uncovered statement lines: {sorted(lines - observed)}")


if __name__ == "__main__":
    unittest.main()
