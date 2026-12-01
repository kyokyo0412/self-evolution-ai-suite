"""Test the development evaluator and its executable statement coverage."""
import ast
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import trace
import unittest
from unittest.mock import patch

import development_exercise as exercise


class DevelopmentExerciseTests(unittest.TestCase):
    def invoke(self, argv, answer=""):
        output = io.StringIO()
        with patch.object(sys, "stdin", io.StringIO(answer)), redirect_stdout(output), redirect_stderr(io.StringIO()):
            try:
                status = self.tracer.runfunc(exercise.main, argv)
            except SystemExit as error:
                status = error.code
        return status, output.getvalue()

    def test_public_cases_and_coverage(self):
        self.tracer = trace.Trace(count=True, trace=False)
        answers = {
            "controller": ("reconcile", "lost-ack"),
            "harness": ("external-owner", "restart"),
            "client": ("request-generation", "out-of-order"),
            "runtime": ("single-owner", "cancel-and-join"),
            "route-update": ("versioned-snapshot", "over-limit-fallback"),
            "amendment": ("conditional-update", "stale-editor"),
        }
        self.assertEqual(set(answers), set(exercise.CASES))
        for case, (design, check) in answers.items():
            with self.subTest(case=case):
                status, output = self.invoke(["present", case])
                self.assertEqual(status, 0)
                prompt = json.loads(output)
                self.assertNotIn("expected", prompt)
                self.assertIn(design, prompt["designs"])
                self.assertIn(check, prompt["checks"])
                good = dict(design=design, check=check)
                self.assertEqual(self.invoke(["score", case], json.dumps(good)), (0, '{"passed": true}\n'))
                for key, choices in (("design", "designs"), ("check", "checks")):
                    alternatives = set(prompt[choices]) - {good[key]}
                    self.assertTrue(alternatives, f"{case} lacks a plausible alternative")
                    for wrong in alternatives | {"invented"}:
                        changed = dict(good, **{key: wrong})
                        self.assertEqual(self.invoke(["score", case], json.dumps(changed))[0], 1)
        for bad in ("", "null", "[]", "{}", '{"design": 7, "check": "x"}', '{"design": "x", "check": ["y"]}'):
            self.assertEqual(self.invoke(["score", "client"], bad)[0], 2)
        self.assertEqual(self.invoke(["present", "not-a-case"])[0], 2)
        source = Path(exercise.__file__).resolve()
        tree = ast.parse(source.read_text())
        lines = {
            node.lineno for function in tree.body if isinstance(function, ast.FunctionDef)
            for node in ast.walk(function) if isinstance(node, ast.stmt) and node is not function
        }
        observed = {
            line for (file, line) in self.tracer.results().counts if Path(file).resolve() == source
        }
        coverage = 100 * len(lines & observed) / len(lines)
        print(f"Development evaluator function-body statement coverage: {coverage:.1f}%")
        self.assertGreater(coverage, 90, sorted(lines - observed))


if __name__ == "__main__":
    unittest.main()
