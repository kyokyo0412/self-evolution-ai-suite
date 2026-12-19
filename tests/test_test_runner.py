#!/usr/bin/env python3
"""Behavior contracts for the isolated offline test entry point."""
import importlib.util
import json
import os
import pathlib
import shlex
import signal
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch


RUNNER = pathlib.Path(__file__).with_name("run-tests.py")


class RunnerTests(unittest.TestCase):
    def test_unittest_modules_execute_once_and_propagate_failures(self):
        runner = self.runner()
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = pathlib.Path("tests/test_probe.py")
            (root / test).parent.mkdir()
            module = """import unittest
class Probe(unittest.TestCase):
    def test_probe(self):
        print('ran-probe')
        self.fail('injected defect')
"""
            (root / test).write_text(module)
            result = runner.run_test(root, test, 5)
            self.assertEqual(result["status"], "FAIL", result)
            self.assertIn("injected defect", result["output"])
            self.assertEqual(runner.main(["--root", directory, "--match", "test_probe.py"]), 1)
            for suffix in ("", "\nif __name__ == '__main__': unittest.main()\n"):
                (root / test).write_text(module.replace("self.fail('injected defect')", "pass") + suffix)
                result = runner.run_test(root, test, 5)
                self.assertEqual(result["status"], "PASS", result)
                self.assertEqual(result["output"].count("ran-probe"), 1)
            for empty in ("import unittest", "raise SystemExit(0)"):
                (root / test).write_text(empty)
                self.assertEqual(runner.run_test(root, test, 5)["status"], "FAIL")

    def test_public_inventory_includes_tdd_modules(self):
        root = RUNNER.parents[1]
        manifest = json.loads((root / ".ai-suite/distribution/package.json").read_text())
        required = {p.relative_to(root).as_posix() for p in RUNNER.parent.glob("test_tdd_*.py")}
        self.assertTrue(required)
        self.assertFalse(required.difference(manifest["public_files"]))

    def test_staging_outside_checkout_when_tempdir_is_inside(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory) / "project"
            test = self.fixture(root, 'test -f task-temp/probe\n'
                                'test -z "$(find task-temp -name ai-suite-check-\\*)"\n')
            nested = root / "task-temp"
            nested.mkdir()
            (nested / "probe").touch()
            with patch.object(tempfile, "tempdir", str(nested)):
                result = self.runner().run_test(root, test, 5)
            self.assertEqual(result["status"], "PASS", result["output"])

    def runner(self):
        spec = importlib.util.spec_from_file_location("suite_test_runner", RUNNER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def fixture(self, root, content):
        test = root / "tests/test-fixture.sh"
        test.parent.mkdir(parents=True, exist_ok=True)
        test.write_text("#!/usr/bin/env bash\nset -eu\n" + content)
        return test.relative_to(root)

    def test_failure_propagates_with_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = self.fixture(root, "printf injected-failure >&2\nexit 7\n")
            result = self.runner().run_test(root, test, 5)
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["exit_code"], 7)
            self.assertIn("injected-failure", result["output"])
            self.assertEqual(self.runner().main(["--root", str(root), "--timeout", "5"]), 1)

    def test_real_tree_and_home_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            sentinel = root / "sentinel"
            sentinel.write_text("original")
            test = self.fixture(root, 'printf changed > sentinel\nprintf fake > "$HOME/probe"\n')
            result = self.runner().run_test(root, test, 5)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(sentinel.read_text(), "original")
            self.assertFalse((root / "probe").exists())

    def test_timeout_and_network_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = self.fixture(root, "sleep 30\n")
            self.assertEqual(self.runner().run_test(root, test, .1)["status"], "TIMEOUT")
            test = self.fixture(root, "ssh example.invalid\n")
            result = self.runner().run_test(root, test, 5)
            self.assertEqual(result["status"], "FAIL")
            self.assertIn("offline", result["output"])

    def test_inventory_is_dynamic_and_empty_selection_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = self.fixture(root, "exit 0\n")
            runner = self.runner()
            self.assertIn(test, runner.discover(root))
            self.assertEqual(runner.main(["--root", str(root), "--match", "missing"]), 2)
            self.assertEqual(runner.main(["--root", str(root), "--match", str(test),
                                          "--match", "missing"]), 2)
            args = runner.arguments(["--match", str(test), "--match", "*fixture.sh"])
            self.assertEqual(runner.select_tests([test], args), [test])
            args.category = ["python"]
            self.assertEqual(runner.select_tests([test], args), [])
            preflight = root / ".ai-suite/layer4-evolutionary/validation/testbed-setup-preflight.sh"
            preflight.parent.mkdir(parents=True)
            preflight.write_text("exit 0\n")
            self.assertNotIn(preflight.relative_to(root), runner.discover(root))
            nested = root / ".ai-suite/tests/fixture/validate_policy.sh"
            nested.parent.mkdir(parents=True)
            nested.write_text("exit 0\n")
            self.assertIn(nested.relative_to(root), runner.discover(root))

    def test_coverage_does_not_hide_test_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root, "printf required-failure\nexit 3\n")
            engine = root / "tests/ai-suite-coverage-engine.py"
            engine.write_text("print(\"coverage report\")\n")
            self.assertEqual(self.runner().main(["--root", str(root), "--coverage"]), 1)

    def test_coverage_trap_handles_nested_bash_without_source_stack(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root, "bash -c 'set -u; printf nested-shell\\n'\n")
            engine = root / "tests/ai-suite-coverage-engine.py"
            engine.write_text("print(\"coverage report\")\n")
            self.assertEqual(self.runner().main(["--root", str(root), "--coverage"]), 0)

    def test_exited_parent_cannot_leave_term_ignoring_child(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            marker = root / "orphan-wrote"
            child = ("import os,signal,time,pathlib; signal.signal(signal.SIGTERM,signal.SIG_IGN); "
                     "print(os.getpid(),flush=True); time.sleep(2); "
                     f"pathlib.Path({str(marker)!r}).write_text(\"orphan\"); time.sleep(30)")
            import shlex
            test = self.fixture(root, "python3 -c " + shlex.quote(child) + " &\nsleep .2\n")
            result = self.runner().run_test(root, test, 5)
            pid = int(result["output"].strip())
            try:
                time.sleep(2.1)
                self.assertFalse(marker.exists(), "child survived process-group cleanup")
            finally:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_parallel_failures_use_independent_workspaces(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root, "pwd\nexit 7\n")
            (root / "tests/test-other.sh").write_text("pwd\nexit 0\n")
            report = root / "results.json"
            runner = self.runner()
            code = runner.main(["--root", str(root), "--jobs", "2", "--json", str(report)])
            results = json.loads(report.read_text())
            self.assertEqual(code, 1)
            self.assertEqual(results["not_run"], 0)
            self.assertEqual({r["status"] for r in results["results"]}, {"PASS", "FAIL"})
            directories = {r["output"].strip() for r in results["results"]}
            self.assertEqual(len(directories), len(results["results"]))
            self.assertNotIn(str(root), directories)

    def test_global_budget_reports_unrun_work(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            self.fixture(root, "sleep 30\n")
            for name in ("second", "third"):
                (root / f"tests/test-{name}.sh").write_text("sleep 30\n")
            report = root / "results.json"
            code = self.runner().main(["--root", str(root), "--jobs", "2", "--budget", ".1",
                                       "--json", str(report)])
            self.assertEqual(code, 1)
            results = json.loads(report.read_text())
            self.assertGreater(results["not_run"], 0)
            self.assertTrue(all(r["status"] == "TIMEOUT" for r in results["results"]))

    def test_disposable_index_covers_source_without_copying_personal_configs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = self.fixture(root, 'test -f .cursor/tracked-rule\ntest ! -e .cursor/private-token\ngit ls-files dynamic-source.py\n')
            cursor = root / ".cursor"
            cursor.mkdir()
            (cursor / "tracked-rule").write_text("source rule")
            (cursor / "private-token").write_text("not-to-be-copied")
            subprocess.run(["git", "init", "-q", str(root)], check=True, timeout=5)
            subprocess.run(["git", "-C", str(root), "add", ".cursor/tracked-rule"], check=True, timeout=5)
            index = (root / ".git/index").read_bytes()
            (root / "dynamic-source.py").write_text("print(1)\n")
            result = self.runner().run_test(root, test, 5)
            self.assertEqual(result["status"], "PASS", result["output"])
            self.assertIn("dynamic-source.py", result["output"])
            self.assertEqual((root / ".git/index").read_bytes(), index)

    def test_inherited_credentials_and_path_overrides_are_not_forwarded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = self.fixture(root, 'test -z "${GIT_INDEX_FILE:-}"\n'
                                      'test -z "${AI_MEMORY_PROJECT_DIR:-}"\n'
                                      'test -z "${AI_SUITE_PUBLISH_ORIGIN_DIR:-}"\n'
                                      'test -z "${FIXTURE_API_TOKEN:-}"\n')
            overrides = dict(GIT_INDEX_FILE=str(root / "external-index"),
                             AI_MEMORY_PROJECT_DIR=str(root / "personal-memory"),
                             AI_SUITE_PUBLISH_ORIGIN_DIR=str(root / "personal-config"),
                             FIXTURE_API_TOKEN="synthetic-fixture-token")
            with patch.dict(os.environ, overrides):
                result = self.runner().run_test(root, test, 5)
            self.assertEqual(result["status"], "PASS", result["output"])
            self.assertFalse((root / "external-index").exists())

    def test_staging_deadline_is_reported_without_running_test(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            test = self.fixture(root, "exit 0\n")
            runner = self.runner()
            with patch.object(runner, "prepare_repository", side_effect=TimeoutError("deadline")):
                result = runner.run_test(root, test, 5)
            self.assertEqual(result["status"], "TIMEOUT")
            self.assertIn("staging", result["output"])

    def test_parent_exit_allows_child_handler_to_clean_detached_process(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            marker, ready = root / "cleaned", root / "ready"
            helper = ("import subprocess,sys,signal,time,pathlib\n"
                      "child=subprocess.Popen([sys.executable,\"-c\",\"import time;time.sleep(30)\"],start_new_session=True)\n"
                      "print(child.pid,flush=True)\n"
                      "def cleanup(*args):\n"
                      " time.sleep(.1)\n child.terminate()\n child.wait(timeout=1)\n"
                      f" pathlib.Path({str(marker)!r}).write_text(\"cleaned\")\n"
                      " raise SystemExit(0)\n"
                      "signal.signal(signal.SIGTERM,cleanup)\n"
                      f"pathlib.Path({str(ready)!r}).touch()\ntime.sleep(30)\n")
            script = "python3 -c " + shlex.quote(helper) + " &\n"
            script += "for attempt in {1..100}; do\n"
            script += " [[ -f " + shlex.quote(str(ready)) + " ]] && break\n sleep .02\ndone\n"
            result = self.runner().run_test(root, self.fixture(root, script), 5)
            pid = int(result["output"].strip().splitlines()[0])
            try:
                self.assertTrue(marker.exists(), "TERM handler was killed before detached child cleanup")
            finally:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


if __name__ == "__main__":
    unittest.main()
