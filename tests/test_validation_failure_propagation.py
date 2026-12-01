#!/usr/bin/env python3
"""Fault injection for validation gates that previously reported false success."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ValidationFailureTests(unittest.TestCase):
    def test_portable_helper_failure_reaches_acceptance_status(self):
        source = (ROOT / ".ai-suite/layer4-evolutionary/validation/run-acceptance-tests.sh").read_text()
        prefix = source[:source.index("# Test 1 --")]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / ".ai-suite/layer4-evolutionary/validation/run-acceptance-tests.sh"
            script.parent.mkdir(parents=True)
            portable = root / ".ai-suite/layer1-abstraction/_portable.sh"
            portable.parent.mkdir(parents=True)
            content = (ROOT / ".ai-suite/layer1-abstraction/_portable.sh").read_text()
            portable.write_text(content + "\nsed_inplace() { :; }\n")
            script.write_text(prefix + '\n[[ "$FAIL" -eq 0 ]]\n')
            env = os.environ.copy()
            env["TMPDIR"] = str(root)
            result = subprocess.run(["bash", str(script)], env=env,
                                    capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("sed_inplace did not replace", result.stderr)
            self.assertFalse(list(root.glob("ai-suite-test.*")))

    def test_publish_help_failure_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = root / "tests"
            tests.mkdir()
            shutil.copy2(ROOT / "tests/test-ai-suite-cli.sh", tests)
            launcher = root / "ai-suite"
            launcher.write_text('#!/bin/bash\nif [[ "${1:-}" == publish ]]; then exit 7; fi\n'
                                'if [[ "${1:-}" == unknown_cmd_xyz ]]; then echo "Unknown command: $1"; exit 1; fi\n'
                                'printf "USAGE: COMMANDS: ai-suite %s\\n" "${1:-}"\n')
            launcher.chmod(0o700)
            result = subprocess.run(["bash", str(tests / "test-ai-suite-cli.sh")],
                                    capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("publish help failed (code: 7)", result.stderr)


if __name__ == "__main__":
    unittest.main()
