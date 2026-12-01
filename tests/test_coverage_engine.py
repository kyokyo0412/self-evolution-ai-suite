#!/usr/bin/env python3
"""Coverage estimates must include new modules and avoid implicit artifacts."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ENGINE = Path(__file__).with_name("ai-suite-coverage-engine.py")


def module():
    spec = importlib.util.spec_from_file_location("coverage_engine", ENGINE)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class CoverageTests(unittest.TestCase):
    def test_heredoc_payload_and_syntax_are_not_statements(self):
        engine = module()
        heredoc, multiline, continuation = [], [], []
        lines = ("cat <<EOF", "payload", "EOF", "echo ready", "fi")
        actual = [engine.is_executable_bash_line(line, heredoc, multiline, continuation) for line in lines]
        self.assertEqual(actual, [True, False, False, True, False])

    def test_new_modules_discovered_and_summary_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / ".ai-suite/runtime/new.py"
            source.parent.mkdir(parents=True)
            source.write_text("value = 1\n")
            trace = root / "trace"
            trace.write_text(str(source) + ":1\n")
            result = subprocess.run(["python3", str(ENGINE), str(root), str(trace)],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(".ai-suite/runtime/new.py", result.stdout)
            self.assertFalse((root / ".coverage_summary.txt").exists())
            summary = root / "explicit-summary"
            subprocess.run(["python3", str(ENGINE), str(root), str(trace), str(summary)],
                           check=True, capture_output=True, timeout=10)
            self.assertIn("TOTAL_COVERED=1\n", summary.read_text())

    def test_invalid_python_is_not_reported_as_valid_bash_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.py"
            path.write_text("def invalid(\n")
            with self.assertRaises(ValueError):
                module().get_executable_lines_for_file(str(path))


if __name__ == "__main__":
    unittest.main()
