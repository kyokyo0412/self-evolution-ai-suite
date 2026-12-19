# Offline verification

The runner loads each `tests/test_*.py` module with unittest in its own child
process. A missing main guard is fine. Zero executed cases, premature exit
during import, or a failed case fail the check. Other Python scripts retain
their script entry points. Include every `tests/test_tdd_*.py` module in the
public package so the same regressions can run from a staged release.

Run `python3 tests/run-tests.py` from any directory. It dynamically discovers root and `tests/` test scripts, `tests/test*.py`, root/`tests/` standalone `validate*.sh`, nested `.ai-suite/tests/` checks, domain `*/tests/` scripts, and evolutionary validators/acceptance checks. Categories are `python`, `contracts`, `e2e`, `shell`, and `validation`.

`lint-feature.sh` requires a feature argument, so the runner explicitly supplies `tests/test-unified-workflow.feature`. `testbed-setup-preflight.sh` requires an authorized remote host and is an operational tool, not an offline test. Run `--list-exclusions` to display this documented boundary; no failing offline tests are silently excluded.

Each explicit `--match` must select at least one file within the requested
categories. A missing selector returns exit 2 before any selected file runs.
Overlapping selectors run each file once.

Useful commands:

```sh
python3 tests/run-tests.py --list
python3 tests/run-tests.py --match test_test_runner.py --match test_agent_guidance.py
python3 tests/run-tests.py --category python
python3 tests/run-tests.py --jobs 4 --timeout 120 --budget 3600
python3 tests/run-tests.py --match test-all-agents-eut.sh --timeout 120
python3 tests/run-tests.py --budget 1800 --json /tmp/ai-suite-verification.json
bash tests/ai-suite-coverage-runner.sh --match test-ai-suite-cli.sh
```

Each test gets a disposable repository copy, an initialized local Git directory with a staged source index, a temporary HOME, and a temporary working directory. No commits are created. A fresh copy per test prevents tests that edit source files from contaminating later checks. Untracked developer agent settings, credential directories, personal instruction files, and memory data are omitted; tracked source under those paths remains available. The real checkout and index remain unchanged. Normal SSH, rsync, scp, curl, wget, sftp, remote Git, Git commits, and Python socket connections are rejected. Test-specific fake transports remain usable by prepending their own fixtures to PATH.

The runner is protection for trusted repository tests, not an operating-system security sandbox: an absolute executable path or another networking runtime can bypass its shims. Do not run untrusted test code. Tests must use explicit local fixtures, never personal absolute paths or real-service credentials.

Child environments omit inherited credential variables, Git index/worktree overrides, and suite/memory path overrides. Individual tests configure their own synthetic values and local fixtures explicitly. This prevents an exported source index, installed-agent path, or memory root from overriding the disposable workspace.

Every nonzero test result fails the aggregate. Per-test timeouts terminate the process group, temporary files are cleaned on normal completion or exceptions, and an exhausted total budget reports the remaining tests as not run. Up to four independent workers are available with `--jobs`; cancellation stops their process groups and waits for cleanup. Failed checks print the final 16 KB of diagnostics. Defaults are 90 seconds per test and 1,800 seconds overall; adjust explicitly when a documented integration suite needs more time. Explicit JSON reports are updated atomically after every completed test so partial progress survives cancellation.

Coverage is a traced-line estimate, not branch coverage or certification. Its source inventory includes extracted shell/Python modules dynamically. Coverage reporting preserves test failure status and leaves no implicit logs or summaries in the source checkout. `--json` is an explicit persistent evidence artifact.

Some historical tests assert old source layouts or prose rather than public behavior. A failing historical contract must be investigated and either fixed or replaced with a justified behavior/semantic contract; never suppress its exit code. Compatibility test filenames for former threat-based quality wording now verify evidence reporting, failed-check gating, and rejection of unsupported certification. Named loop and interactive-workflow validators use focused shared policy profiles; requirement-removal mutation tests reject lost invariants. Test-only state simulators and unsupported sleeper, billing, or internal-reasoning assertions were replaced, while generated/install isolation remains covered by lifecycle tests.

Capability review adds shared scoped TDD profiles in `tdd_contracts.py`, with
meaningful removal mutants and an installed-style fixture that passes before
faults are injected. Historical TDD entry points retain their names but use those
profiles against both the main skill and its declared guide. Gherkin describes
acceptance scenarios; syntax linting alone does not execute the described agent.
`test_capability_registry.py` exercises invalid metadata, unsafe resources, and
actual guide packaging/installed validation through every adapter. Core, Cursor,
policy, and TDD scenario-contract tests reject known contradictory instructions.
These deterministic checks do not establish language-model compliance. Independent
scenario assessment and real helper exit-status tests provide separate evidence;
live services and unsupported platforms remain explicit verification limits.
