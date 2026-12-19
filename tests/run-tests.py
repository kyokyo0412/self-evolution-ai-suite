#!/usr/bin/env python3
"""Discover and run repository checks in disposable offline workspaces."""
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import fnmatch
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

COVERAGE_LOCK = threading.Lock()
ARGUMENTS = {".ai-suite/layer4-evolutionary/validation/lint-feature.sh":
             ["tests/test-unified-workflow.feature"]}
EXCLUSIONS = {".ai-suite/layer4-evolutionary/validation/testbed-setup-preflight.sh":
              "Operational preflight requires an explicitly authorized host; not an offline test."}
DEVELOPER_DIRS = {".cursor", ".kilo", ".codex", ".aws", ".ssh", ".claude", ".continue",
                  ".roo", ".opencode", ".agents", ".ai-memory"}
INSTRUCTION_FILES = {"AGENTS.md", "CLAUDE.md", ".cursorrules", ".roorules", ".codexrules"}


def discover(root):
    candidates = set(root.glob("tests/test[-_]*.sh")) | set(root.glob("tests/test*.py"))
    candidates.update(root.glob("tests/validate[-_]*.sh"))
    candidates.update(root.glob("test[-_]*.sh"))
    candidates.update(root.glob("validate*.sh"))
    for path in (root / ".ai-suite/tests").rglob("*"):
        if path.name.startswith(("test_", "test-", "validate_", "validate-")) and path.suffix in (".sh", ".py"):
            candidates.add(path)
    for path in (root / ".ai-suite/layer3-registry/domains").rglob("test*"):
        if "tests" in path.parts and path.suffix in (".sh", ".py"):
            candidates.add(path)
    validation = root / ".ai-suite/layer4-evolutionary/validation"
    candidates.update(validation.glob("test[-_]*.sh"))
    candidates.update(validation.glob("validate-suite.sh"))
    candidates.update(validation.glob("validate-requirements.sh"))
    candidates.update(validation.glob("run-acceptance-tests.sh"))
    candidates.update(root / path for path in ARGUMENTS)
    return sorted(path.relative_to(root) for path in candidates if path.is_file())


def category(path):
    if path.suffix == ".py":
        return "python"
    if "contract" in path.name:
        return "contracts"
    if "eut" in path.name or "e2e" in path.name or "acceptance" in path.name:
        return "e2e"
    return "validation" if "validation" in path.parts or path.name.startswith("validate") else "shell"


def write_executable(path, content):
    path.write_text(content, encoding="utf-8")
    path.chmod(0o700)


def clean_environment():
    excluded = {"BASH_ENV", "ENV", "COV_LOG", "PYTHONPATH", "SUITE_DIR", "SUITE_ROOT",
                "CURSOR_SUITE_PORTABLE_LOADED", "SSH_AUTH_SOCK", "SSH_AGENT_PID", "SSH_ASKPASS"}
    prefixes = ("GIT_", "AI_MEMORY_", "AI_SUITE_")
    credentials = re.compile(r"TOKEN|PASSWORD|SECRET|CREDENTIAL|API_KEY|ACCESS_KEY|PRIVATE_KEY", re.I)
    return {name: value for name, value in os.environ.items()
            if name not in excluded and not name.startswith(prefixes)
            and not credentials.search(name)}


def offline_environment(base):
    home, shims, hooks = (base / name for name in ("home", "bin", "hooks"))
    for directory in (home, shims, hooks):
        directory.mkdir()
    blocked = '#!/bin/sh\nprintf "offline test runner: blocked %s\\n" "$0" >&2\nexit 97\n'
    for command in ("ssh", "scp", "rsync", "curl", "wget", "sftp"):
        write_executable(shims / command, blocked)
    real_git = shutil.which("git")
    if real_git:
        guard = ('#!/bin/sh\nfor arg do\ncase "$arg" in\n'
                 'push|fetch|pull|ls-remote|commit) printf "offline test runner: blocked git %s\\n" "$arg" >&2; exit 97;;\n'
                 'https://*|http://*|ssh://*|git://*|*@*:*) printf "offline test runner: blocked remote git\\n" >&2; exit 97;;\n'
                 'esac\ndone\nexec ' + shlex.quote(real_git) + ' "$@"\n')
        write_executable(shims / "git", guard)
    (hooks / "sitecustomize.py").write_text(
        'import socket\ndef blocked(*args, **kwargs):\n'
        '    raise OSError("offline test runner: socket connection blocked")\n'
        'socket.socket.connect = blocked\nsocket.socket.connect_ex = blocked\n'
        'socket.create_connection = blocked\n', encoding="utf-8")
    env = clean_environment()
    env.update(HOME=str(home), TMPDIR=str(base), PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=str(hooks), PATH=str(shims) + os.pathsep + env.get("PATH", ""),
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               AI_SUITE_TEST_OFFLINE="1")
    return env


def stop_group(process):
    deadline = time.monotonic() + 1
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=max(.01, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        pass
    while time.monotonic() < deadline:
        try:
            os.killpg(process.pid, 0)
        except ProcessLookupError:
            break
        time.sleep(.02)
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=3)


def setup_timeout(deadline):
    remaining = deadline - time.monotonic() if deadline is not None else 30
    if remaining <= 0:
        raise TimeoutError("global execution deadline exceeded during staging")
    return min(30, remaining)


def source_ignore(root, deadline=None):
    tracked = set()
    if (root / ".git").exists() and shutil.which("git"):
        listing = subprocess.run(["git", "-C", str(root), "ls-files", "-z"],
                                 env=clean_environment(), capture_output=True, check=True,
                                 timeout=setup_timeout(deadline))
        tracked = set(listing.stdout.decode("utf-8").rstrip("\0").split("\0"))
    ordinary = shutil.ignore_patterns(".git", "__pycache__", ".coverage*", ".cov_init.sh",
                                     "ai-suite-package.tar.gz", ".test-report-*")

    def ignore(directory, names):
        ignored = set(ordinary(directory, names))
        for name in names:
            path = Path(directory, name).relative_to(root)
            if path.parts[0] in DEVELOPER_DIRS or str(path) in INSTRUCTION_FILES:
                if not any(item == str(path) or item.startswith(str(path) + "/") for item in tracked):
                    ignored.add(name)
        return ignored
    return ignore


def prepare_repository(root, copy, env, deadline=None):
    shutil.copytree(root, copy, ignore=source_ignore(root, deadline))
    if shutil.which("git"):
        subprocess.run(["git", "init", "-q", str(copy)], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=setup_timeout(deadline))
        subprocess.run(["git", "-C", str(copy), "add", "--all"], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=setup_timeout(deadline))


def wait_for_test(process, timeout, cancelled, deadline):
    end = min(time.monotonic() + timeout, deadline or float("inf"))
    while process.poll() is None:
        remaining = end - time.monotonic()
        if remaining <= 0:
            return "TIMEOUT", None
        if cancelled is not None and cancelled.is_set():
            return "INTERRUPTED", None
        try:
            process.wait(timeout=min(.2, remaining))
        except subprocess.TimeoutExpired:
            continue
    return ("PASS" if process.returncode == 0 else "FAIL"), process.returncode


# Load only the selected module in the isolated child. A successful import
# alone is insufficient, even when the module exits early with status zero.
UNITTEST_CHILD = """
import importlib.util
from pathlib import Path
import sys
import unittest

path = Path(sys.argv.pop(1))
sys.argv[0] = str(path)
sys.path.insert(0, str(path.parent))
spec = importlib.util.spec_from_file_location(path.stem, path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
try:
    spec.loader.exec_module(module)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    result = unittest.TextTestRunner().run(suite)
except SystemExit as exc:
    raise RuntimeError("Unexpected exit during unittest execution") from exc
if not result.testsRun:
    raise SystemExit("No unittest cases ran")
raise SystemExit(0 if result.wasSuccessful() else 1)
"""


def run_test(root, test, timeout, coverage=None, cancelled=None, deadline=None):
    started = time.monotonic()
    staging_parent = Path(tempfile.gettempdir()).resolve()
    source = root.resolve()
    if staging_parent == source or source in staging_parent.parents:
        staging_parent = source.parent
    with tempfile.TemporaryDirectory(prefix="ai-suite-check-", dir=staging_parent) as directory:
        base = Path(directory)
        copy = base / "repo"
        env = offline_environment(base)
        try:
            prepare_repository(root, copy, env, deadline)
        except (TimeoutError, subprocess.TimeoutExpired):
            return dict(test=str(test), category=category(test), status="TIMEOUT", exit_code=None,
                        seconds=round(time.monotonic() - started, 3),
                        output="execution deadline exceeded during workspace staging")
        if coverage is not None:
            trace = base / "trace"
            trace.touch()
            hook = base / "coverage.sh"
            hook.write_text('set -T\ntrap \'printf "%s:%s\\n" "${BASH_SOURCE[0]-$0}" "$LINENO" >> "$COV_LOG"\' DEBUG\n')
            env.update(COV_LOG=str(trace), BASH_ENV=str(hook))
        interpreter = [sys.executable] if test.suffix == ".py" else ["bash"]
        if test.parent == Path("tests") and test.match("test_*.py"):
            interpreter.extend(["-c", UNITTEST_CHILD])
        with tempfile.TemporaryFile() as output:
            command = [*interpreter, str(copy / test), *ARGUMENTS.get(str(test), [])]
            process = subprocess.Popen(command, cwd=copy, env=env,
                                       stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                status, code = wait_for_test(process, timeout, cancelled, deadline)
            finally:
                stop_group(process)
            output.seek(0, os.SEEK_END)
            length = output.tell()
            output.seek(max(0, length - 16000))
            diagnostic = output.read().decode("utf-8", errors="replace")
        if coverage is not None:
            with COVERAGE_LOCK, coverage.open("a", encoding="utf-8") as aggregate:
                aggregate.write(trace.read_text(errors="replace").replace(str(copy), str(root)))
    return dict(test=str(test), category=category(test), status=status, exit_code=code,
                seconds=round(time.monotonic() - started, 3), output=diagnostic)


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--list-exclusions", action="store_true")
    parser.add_argument("--match", action="append", default=[], help="glob or substring; repeat to select a union")
    parser.add_argument("--category", action="append", choices=("python", "contracts", "e2e", "shell", "validation"))
    parser.add_argument("--timeout", type=float, default=90, help="seconds per test")
    parser.add_argument("--budget", type=float, default=1800, help="overall execution seconds")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1, help="independent workers (1-4)")
    parser.add_argument("--json", type=Path, help="write an explicit verification artifact")
    parser.add_argument("--coverage", action="store_true", help="report traced line coverage after tests")
    args = parser.parse_args(argv)
    if args.timeout <= 0 or args.budget <= 0:
        parser.error("timeouts and budget must be positive")
    return args


def select_tests(candidates, args):
    eligible = [test for test in candidates if not args.category or category(test) in args.category]
    if not args.match:
        return eligible
    selected = set()
    for pattern in args.match:
        matches = [test for test in eligible if fnmatch.fnmatch(str(test), pattern) or pattern in str(test)]
        if not matches:
            print(f"ERROR: no eligible tests matched {pattern!r}", file=sys.stderr)
            return []
        selected.update(matches)
    return sorted(selected)


def completed_result(future, test):
    try:
        return future.result()
    except Exception as error:
        return dict(test=str(test), category=category(test), status="ERROR", exit_code=1,
                    seconds=0, output=f"{type(error).__name__}: {error}")


def parallel_results(root, tests, args, coverage):
    deadline, cancelled = time.monotonic() + args.budget, threading.Event()
    executor = ThreadPoolExecutor(max_workers=args.jobs)
    remaining, pending = iter(tests), {}

    def submit():
        if cancelled.is_set() or time.monotonic() >= deadline:
            return
        test = next(remaining, None)
        if test is not None:
            future = executor.submit(run_test, root, test, args.timeout, coverage, cancelled, deadline)
            pending[future] = test

    for _ in range(args.jobs):
        submit()
    try:
        while pending:
            if time.monotonic() >= deadline:
                cancelled.set()
            done, _ = wait(pending, timeout=.2, return_when=FIRST_COMPLETED)
            for future in done:
                test = pending.pop(future)
                yield completed_result(future, test)
                submit()
    except KeyboardInterrupt:
        cancelled.set()
    finally:
        cancelled.set()
        executor.shutdown(wait=True, cancel_futures=True)
    for future, test in pending.items():
        if not future.cancelled():
            yield completed_result(future, test)


def save_report(path, results, not_run):
    if path is None:
        return
    descriptor, temporary = tempfile.mkstemp(prefix=".test-report-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as output:
            json.dump(dict(results=results, not_run=not_run), output, indent=2)
            output.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def execute(root, tests, args, coverage):
    results, interrupted = [], False
    execution = parallel_results(root, tests, args, coverage)
    try:
        for result in execution:
            results.append(result)
            print(f'{result["status"]}: {result["test"]} ({result["seconds"]}s)', flush=True)
            if result["status"] != "PASS":
                print(result["output"], flush=True)
            save_report(args.json, results, len(tests) - len(results))
    except KeyboardInterrupt:
        interrupted = True
    finally:
        execution.close()
    failed = [result for result in results if result["status"] != "PASS"]
    unrun = len(tests) - len(results)
    print(f"Summary: {len(results) - len(failed)} passed, {len(failed)} failed, {unrun} not run")
    save_report(args.json, results, unrun)
    interrupted = interrupted or any(result["status"] == "INTERRUPTED" for result in results)
    code = 130 if interrupted else (1 if failed or unrun else 0)
    if coverage is not None:
        engine = root / "tests/ai-suite-coverage-engine.py"
        report = subprocess.run([sys.executable, str(engine), str(root), str(coverage)],
                                check=False, timeout=30)
        code = code or report.returncode
    return code


def main(argv=None):
    args = arguments(argv)
    root = args.root.resolve()
    if args.list_exclusions:
        for path, reason in EXCLUSIONS.items():
            print(f"{path}: {reason}")
        return 0
    tests = select_tests(discover(root), args)
    if not tests:
        print("ERROR: no tests selected", file=sys.stderr)
        return 2
    if args.list:
        for test in tests:
            print(f"{category(test):10} {test}")
        return 0
    with tempfile.TemporaryDirectory(prefix="ai-suite-coverage-") as directory:
        coverage = Path(directory) / "trace" if args.coverage else None
        return execute(root, tests, args, coverage)


if __name__ == "__main__":
    raise SystemExit(main())
