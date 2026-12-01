#!/usr/bin/env python3
"""Offline regressions for explicitly pinned global agent directory aliases."""
from argparse import Namespace
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".ai-suite/layer1-abstraction/runtime"
sys.path.insert(0, str(RUNTIME))
import managed_artifacts as artifacts


class AgentRootAliasTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="suite-agent-alias-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("AI_SUITE_", "AI_MEMORY_"))}
        self.env.update(HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")

    def alias(self, agent="codex", relative=False):
        target = self.root / (agent + "-physical")
        target.mkdir()
        link = self.home / ("." + agent)
        link.symlink_to(os.path.relpath(target, self.home) if relative else target,
                        target_is_directory=True)
        return link, target

    def cli(self, operation, agent="codex", alias=None, extra=()):
        args = ["bash", str(ROOT / "ai-suite"), operation, "--scope", "global",
                "--agent", agent]
        if alias is not None:
            args += ["--agent-root-alias", str(alias)]
        return subprocess.run(args + list(extra), cwd=ROOT, env=self.env,
                              text=True, capture_output=True, timeout=60)

    def options(self, physical):
        stage = self.root / "stage"
        (stage / ".codex/skills").mkdir(parents=True)
        (stage / ".codex/skills/managed").write_bytes(b"owned")
        block = self.root / "block"
        block.write_bytes(b"START\nmanaged\nEND\n")
        return Namespace(action="install", root=str(self.home),
                         manifest=".codex/.ai-suite-manifest.json", stage=str(stage),
                         instruction=".codex/AGENTS.md", block=str(block),
                         start="START", end="END", agent_root_alias=str(physical))

    def test_default_still_rejects_agent_directory_symlink(self):
        link, physical = self.alias()
        result = self.cli("enable")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("symlink", result.stderr)
        self.assertTrue(link.is_symlink())
        self.assertEqual(list(physical.iterdir()), [])

    def test_explicit_global_alias_installs_updates_and_removes_losslessly(self):
        for agent in ("cursor", "codex"):
            with self.subTest(agent=agent):
                link, physical = self.alias(agent, relative=agent == "codex")
                custom = physical / "custom.conf"
                custom.write_bytes(b"custom configuration")
                instruction = self.home / ".cursorrules" if agent == "cursor" else link / "AGENTS.md"
                instruction.write_bytes(b"user text without final newline")
                original_link = os.readlink(link)
                for operation in ("enable", "enable", "disable"):
                    result = self.cli(operation, agent, physical)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertTrue(link.is_symlink())
                    self.assertEqual(os.readlink(link), original_link)
                    self.assertEqual(custom.read_bytes(), b"custom configuration")
                self.assertEqual(instruction.read_bytes(), b"user text without final newline")
                self.assertFalse((physical / ".ai-suite-manifest.json").exists())

    def test_empty_alias_target_is_retained_after_removal(self):
        link, physical = self.alias()
        options = self.options(physical)
        with patch.dict(os.environ, self.env, clear=True):
            artifacts.process(options)
            options.action = "remove"
            artifacts.process(options)
        self.assertTrue(link.is_symlink())
        self.assertTrue(physical.is_dir())
        self.assertEqual(list(physical.iterdir()), [])

    def test_mismatched_and_nested_aliases_fail_before_mutation(self):
        link, physical = self.alias()
        options = self.options(physical)
        other = self.root / "other"
        other.mkdir()
        with patch.dict(os.environ, self.env, clear=True):
            options.agent_root_alias = str(other)
            with self.assertRaisesRegex(ValueError, "alias"):
                artifacts.process(options)
            options.agent_root_alias = str(physical)
            (physical / "skills").symlink_to(other, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                artifacts.process(options)
        self.assertTrue(link.is_symlink())
        self.assertEqual(list(other.iterdir()), [])
        self.assertFalse((physical / ".ai-suite-manifest.json").exists())

    def test_retarget_during_transaction_fails_and_retains_recovery_journal(self):
        link, physical = self.alias()
        options = self.options(physical)
        other = self.root / "other"
        other.mkdir()
        original = artifacts.apply_operation

        def retarget(path, value):
            original(path, value)
            link.unlink()
            link.symlink_to(other, target_is_directory=True)

        with patch.dict(os.environ, self.env, clear=True):
            with patch.object(artifacts, "apply_operation", side_effect=retarget):
                with self.assertRaisesRegex(ValueError, "alias"):
                    artifacts.process(options)
        self.assertEqual(list(other.iterdir()), [])
        self.assertTrue((physical / ".ai-suite-transaction.json").is_file())
        self.assertFalse((physical / ".ai-suite-lock").exists())
        link.unlink()
        link.symlink_to(physical, target_is_directory=True)
        with patch.dict(os.environ, self.env, clear=True):
            artifacts.process(options)
        self.assertEqual((physical / "skills/managed").read_bytes(), b"owned")
        self.assertFalse((physical / ".ai-suite-transaction.json").exists())

    def test_ordinary_failure_rolls_back_without_removing_alias(self):
        link, physical = self.alias()
        options = self.options(physical)
        options.post_command = ["bash", "-c", "exit 17"]
        with patch.dict(os.environ, self.env, clear=True):
            with self.assertRaisesRegex(ValueError, "initialization failed"):
                artifacts.process(options)
        self.assertTrue(link.is_symlink())
        self.assertEqual(list(physical.iterdir()), [])

    def test_pinned_checker_rejects_replacement_and_other_agent_symlinks(self):
        link, physical = self.alias()
        other_link, other = self.alias("cursor")
        options = self.options(physical)
        with patch.dict(os.environ, self.env, clear=True):
            check = artifacts.artifact_checker(self.home, options)
            with self.assertRaisesRegex(ValueError, "symlink"):
                check(self.home, ".cursor/skills/other")
            link.unlink()
            link.mkdir()
            with self.assertRaisesRegex(ValueError, "alias"):
                check(self.home, ".cursorrules")
        self.assertTrue(other_link.is_symlink())
        self.assertEqual(list(other.iterdir()), [])

    def test_invalid_physical_aliases_fail_without_changing_target(self):
        link, physical = self.alias()
        options = self.options(physical)
        for invalid in (self.root / "missing", self.home, link, Path("relative")):
            with self.subTest(alias=invalid):
                options.agent_root_alias = str(invalid)
                with patch.dict(os.environ, self.env, clear=True):
                    with self.assertRaisesRegex(ValueError, "alias"):
                        artifacts.process(options)
                self.assertEqual(list(physical.iterdir()), [])

    def test_opt_in_rejects_other_agents_and_non_global_scopes(self):
        for agent, extra in (("claude", ()), ("all", ()),
                             ("codex", ("--scope", "project")),
                             ("cursor", ("--scope", "remote", "--host", "dev@example.invalid",
                                         "--remote-scope", "project"))):
            with self.subTest(agent=agent, extra=extra):
                for operation in ("enable", "disable"):
                    result = self.cli(operation, agent, self.root, extra + ("--dry-run",))
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("alias", result.stderr)

    def test_remote_alias_is_forwarded_as_one_literal_argument(self):
        shims = self.root / "bin"
        shims.mkdir()
        record = self.root / "transport.jsonl"
        for name in ("ssh", "rsync"):
            script = ("#!/usr/bin/env python3\nimport json,sys\n"
                      f"with open({str(record)!r}, 'a') as handle:\n"
                      " handle.write(json.dumps(sys.argv)+'\\n')\n")
            (shims / name).write_text(script)
            (shims / name).chmod(0o700)
        self.env["PATH"] = str(shims) + os.pathsep + self.env["PATH"]
        alias = "/remote/path with'quote;$(touch SHOULD_NOT_EXIST)"
        extra = ("--scope", "remote", "--host", "dev@example.invalid")
        for operation in ("enable", "disable"):
            result = self.cli(operation, "codex", alias, extra)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        commands = [json.loads(line)[-1] for line in record.read_text().splitlines()
                    if Path(json.loads(line)[0]).name == "ssh"]
        installed = [shlex.split(command) for command in commands if command.startswith("bash ")]
        self.assertEqual(len(installed), len(("enable", "disable")))
        for argv in installed:
            self.assertEqual(argv[-2:], ["--agent-root-alias", alias])
        self.assertFalse((ROOT / "SHOULD_NOT_EXIST").exists())

    def test_remote_transport_helper_supports_alias_without_lifecycle_module(self):
        code = 'source "$1"; suite_remote_command "$2" enable global cursor "" "" "$3"'
        alias = "/remote/cursor physical"
        result = subprocess.run(["bash", "-c", code, "alias-test", str(RUNTIME / "transport.sh"),
                                 "$HOME/deploy", alias], env=self.env, text=True,
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(shlex.split(result.stdout)[-2:], ["--agent-root-alias", alias])


if __name__ == "__main__":
    unittest.main()
