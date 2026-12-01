#!/usr/bin/env python3
"""A later passing check must not erase an earlier failed review gate."""
import json
from pathlib import Path
import tempfile
import unittest

import test_test_runner as runners


class ReviewGateTests(unittest.TestCase):
    def test_sequential_gate_retains_earlier_failure_after_later_success(self):
        with tempfile.TemporaryDirectory(prefix="review-gate-") as temporary:
            root = Path(temporary)
            (root / "tests").mkdir()
            (root / "tests/test-a-failure.sh").write_text("printf regression >&2\nexit 7\n")
            (root / "tests/test-z-success.sh").write_text("exit 0\n")
            report = root / "results.json"
            runner = runners.RunnerTests().runner()
            code = runner.main(["--root", str(root), "--jobs", "1", "--json", str(report)])
            records = json.loads(report.read_text())
            self.assertEqual(code, 1)
            self.assertEqual([r["status"] for r in records["results"]], ["FAIL", "PASS"])
            self.assertEqual(records["results"][0]["exit_code"], 7)
            self.assertIn("regression", records["results"][0]["output"])
            self.assertEqual(records["not_run"], 0)


if __name__ == "__main__":
    unittest.main()
