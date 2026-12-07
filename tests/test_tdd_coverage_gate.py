"""Exercise the TDD coverage gate and measure the complete helper with the standard library."""
from contextlib import redirect_stdout
from io import StringIO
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
HELPER = ROOT / ".ai-suite/layer3-registry/core/scripts/tdd-team/check_coverage.py"
OWNER = "lib/owner.py"
CLIENT = "ui/client.py"


def measured(executed, missing):
    return {"executed_lines": list(executed), "missing_lines": list(missing)}


class CoverageGateTests(unittest.TestCase):
    def run_gate(self, tracer, report, paths, above="90"):
        args = [str(HELPER), str(report), "--above", above]
        for path in paths:
            args.extend(["--file", path])
        with patch.object(sys, "argv", args), redirect_stdout(StringIO()) as output:
            try:
                tracer.runfunc(runpy.run_path, str(HELPER), run_name="__main__")
                code = 0
            except SystemExit as result:
                code = result.code
        return code, json.loads(output.getvalue())

    def assert_result(self, expected, tracer, report, paths, above="90"):
        code, payload = self.run_gate(tracer, report, paths, above)
        self.assertEqual(payload["status"], expected, payload)
        self.assertEqual(code == 0, expected == "PASS", payload)
        return payload

    def check_scope_and_arithmetic(self, tracer, report):
        # Repeating OWNER would turn 9/10 into 18/19 and falsely pass.
        exact = {OWNER: measured(range(1, 10), []), CLIENT: measured([], [1])}
        almost = {OWNER: measured(range(1, 902), range(902, 1002))}
        third = {OWNER: measured([1], [2, 3])}
        weighted = {OWNER: measured(range(1, 100), []), CLIENT: measured([], [1])}
        branch_report = {OWNER: dict(measured([1, 5], []), excluded_lines=[6],
                                     summary={"num_statements": 2, "covered_lines": 2,
                                              "missing_lines": 0, "percent_covered": 75})}
        empty = {OWNER: measured([1], []), CLIENT: measured([], [])}
        legacy = {OWNER: dict(measured([1, 2], [3]), excluded_lines=[2],
                              summary={"num_statements": 2, "covered_lines": 1, "missing_lines": 1})}
        for label, files, paths, threshold, expected in [
            ("strict equality", exact, [OWNER, CLIENT], "90", "FAIL"),
            ("duplicate selection", exact, [OWNER, CLIENT, OWNER], "90", "FAIL"),
            ("above threshold despite rounded 90.0", almost, [OWNER], "90", "PASS"),
            ("below fractional threshold", almost, [OWNER], "90.02", "FAIL"),
            ("exact decimal comparison", third, [OWNER], "33.3333333333333333333333333333", "PASS"),
            ("pooled rather than per-file mean", weighted, [OWNER, CLIENT], "90", "PASS"),
            ("valid line summary with different combined branch metric", branch_report, [OWNER], "90", "PASS"),
            ("missing file among passing ones", weighted, [OWNER, "new.py"], "90", "BLOCKED"),
            ("basename is not a selector", weighted, ["owner.py"], "90", "BLOCKED"),
            ("zero denominator", empty, [CLIENT], "90", "BLOCKED"),
            ("selected files only", weighted, [CLIENT], "90", "FAIL"),
            ("mixed empty and measured", empty, [OWNER, CLIENT], "90", "PASS"),
            ("executed excluded statement", legacy, [OWNER], "49", "PASS"),
            ("zero is exclusive", exact, [CLIENT], "0", "FAIL"),
            ("one hundred is exclusive", exact, [OWNER], "100", "FAIL"),
        ]:
            with self.subTest(case=label):
                report.write_text(json.dumps({"files": files, "totals": {"percent_covered": 100}}))
                payload = self.assert_result(expected, tracer, report, paths, threshold)
                if label == "mixed empty and measured":
                    self.assertIn(CLIENT, payload["empty_files"])
                if label == "duplicate selection":
                    self.assertEqual((payload["covered"], payload["total"]), (9, 10))

    def check_unusable_evidence(self, tracer, report):
        self.assert_result("BLOCKED", tracer, report, [OWNER])
        report.write_text(json.dumps({"files": {OWNER: measured([1], [])}}))
        for invalid_threshold in ["-1", "100.1", "NaN", "Infinity", "not-a-number"]:
            self.assert_result("BLOCKED", tracer, report, [OWNER], invalid_threshold)
        report.write_text("{broken json")
        self.assert_result("BLOCKED", tracer, report, [OWNER])
        report.write_text('{"files": {}, "files": {"lib/owner.py": '
                          '{"executed_lines": [1], "missing_lines": []}}}')
        self.assert_result("BLOCKED", tracer, report, [OWNER])
        for document in [None, {}, {"files": []}, {"files": {OWNER: None}}]:
            with self.subTest(document=document):
                report.write_text(json.dumps(document))
                self.assert_result("BLOCKED", tracer, report, [OWNER])
        for data in [{}, {"executed_lines": []}, {"executed_lines": 3, "missing_lines": []},
                     measured([1, 1], []), measured([1], [1]), measured([], [2, 2]),
                     measured([True], []), measured([], [0]), measured([-1], []),
                     measured([1.5], []), measured([], ["2"]),
                     dict(measured([1], []), excluded_lines=[1]),
                     dict(measured([], [2]), excluded_lines=[2]),
                     dict(measured([1], []), summary={"num_statements": 10}),
                     dict(measured([1], []), summary={"covered_lines": 0}),
                     dict(measured([1], []), summary={"missing_lines": 1})]:
            with self.subTest(data=data):
                report.write_text(json.dumps({"files": {OWNER: data}}))
                self.assert_result("BLOCKED", tracer, report, [OWNER])

    def check_lcov(self, tracer, directory):
        for suffix in (".lcov", ".info"):
            report = Path(directory) / ("report" + suffix)
            report.write_text(f"TN:worker-a\nSF:{OWNER}\nFN:1,foo\nDA:1,0\nDA:2,1,checksum\nLF:2\nLH:1\n"
                              f"end_of_record\nTN:worker-b\nSF:{OWNER}\nDA:1,9\nDA:2,0\n"
                              f"DA:3,0\nLF:3\nLH:1\nend_of_record\nSF:{CLIENT}\nDA:1,1\nend_of_record\n")
            payload = self.assert_result("PASS", tracer, report, [OWNER, CLIENT], "74.99")
            self.assertEqual((payload["covered"], payload["total"]), (3, 4))
            self.assert_result("FAIL", tracer, report, [OWNER, CLIENT], "75")
            self.assert_result("BLOCKED", tracer, report, ["owner.py"])
        for content in [f"SF:{OWNER}\nDA:1,1\n", f"SF:{OWNER}\nDA:bad\nend_of_record\n",
                        f"SF:{OWNER}\nDA:0,1\nend_of_record\n", "DA:1,1\nend_of_record\n",
                        f"SF:{OWNER}\nSF:{CLIENT}\nend_of_record\n", "SF:\nend_of_record\n",
                        f"SF:{OWNER}\nDA:1,1\nend_of_record\nend_of_record\n",
                        f"SF:{OWNER}\nDA:1,1\nLF:100\nLH:1\nend_of_record\n",
                        f"SF:{OWNER}\nDA:1,1\nLF:1\nLH:0\nend_of_record\n",
                        f"SF:{OWNER}\nDA:1,1\nLF:1\nLF:1\nend_of_record\n",
                        (f"SF:{OWNER}\nDA:1,0,first\nend_of_record\n"
                         f"SF:{OWNER}\nDA:1,1,second\nend_of_record\n")]:
            with self.subTest(lcov=content):
                report.write_text(content)
                self.assert_result("BLOCKED", tracer, report, [OWNER])

    def test_behavior_and_executable_line_coverage(self):
        self.assertTrue(HELPER.is_file(), f"missing coverage gate: {HELPER}")
        tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as directory:
            report = Path(directory) / "coverage report.json"
            self.check_unusable_evidence(tracer, report)
            self.check_scope_and_arithmetic(tracer, report)
            self.check_lcov(tracer, directory)
            hits = {key: count for key, count in tracer.results().counts.items()
                    if key[0] == str(HELPER)}
            self.assertTrue(hits, "the helper must execute under the tracer")
            trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=directory)
            listing, = Path(directory).glob("*.cover")
            lines = listing.read_text().splitlines()
            covered = sum(bool(re.match(r"^\s*\d+:", line)) for line in lines)
            missing = [number for number, line in enumerate(lines, 1) if line.startswith(">>>>>>")]
            total = covered + len(missing)
            print(f"Coverage gate executable lines: {covered}/{total} ({100 * covered / total:.2f}%)")
            self.assertGreater(100 * covered, 90 * total, f"uncovered executable lines: {missing}")

    def test_real_cli_with_path_containing_spaces(self):
        with TemporaryDirectory() as directory:
            report = Path(directory) / "my coverage.json"
            report.write_text(json.dumps({"files": {OWNER: measured([2], [])}}))
            result = subprocess.run([sys.executable, str(HELPER), str(report), "--above", "90",
                                     "--file", OWNER], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
