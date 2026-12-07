#!/usr/bin/env python3
"""Offline CLI delegation and complete installed-agent package regressions."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import unittest

import test_refactor_runtime as runtime


class WorkflowRuntimeTests(unittest.TestCase):
    setUp = runtime.RuntimeTests.setUp
    shim = runtime.RuntimeTests.shim
    cli = runtime.RuntimeTests.cli

    def test_evolve_prints_an_invocation_accepted_by_the_protocol(self):
        result = self.cli("workflow", "evolve")
        self.assertEqual(result.returncode, 0, result.stderr)
        prompts = [line.strip()[2:] for line in result.stdout.splitlines()
                   if line.strip().startswith("> ")]
        self.assertEqual(len(prompts), 1)
        protocol = self.repo / ".ai-suite/layer4-evolutionary/reflection/reflection-protocol.md"
        triggers = protocol.read_text().split("## ABSOLUTE PRECONDITIONS", 1)[0].splitlines()
        self.assertIn(f"- `{prompts[0]}`", triggers)

    def test_source_cleanup_preserves_custom_files_and_reports_edited_artifacts(self):
        project = self.root / "future source checkout"
        project.mkdir()
        rules = project / ".cursorrules"
        rules.write_bytes(b"personal rules\n")
        result = self.cli("enable", "--agent", "cursor", "--project", str(project))
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("scripts", ".ai-suite", "ai-suite"):
            shutil.move(str(self.repo / name), project / name)
        helper = project / "scripts/clean_dev_env.sh"
        custom = project / ".cursor/personal.md"
        custom.write_bytes(b"keep me")
        managed = next((project / ".cursor/skills").rglob("SKILL.md"))
        original = managed.read_bytes()

        def cleanup(*args):
            return subprocess.run([str(helper), *args], cwd=self.root, env=self.env,
                                  capture_output=True, text=True, timeout=45)

        self.assertEqual(cleanup("--dry-run").returncode, 0)
        self.assertTrue(managed.is_file())
        managed.write_bytes(original + b"local edit")
        self.assertNotEqual(cleanup().returncode, 0)
        self.assertEqual(managed.read_bytes(), original + b"local edit")
        managed.write_bytes(original)
        for _ in range(2):
            result = cleanup()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(managed.exists())
            self.assertEqual(custom.read_bytes(), b"keep me")
            self.assertEqual(rules.read_bytes(), b"personal rules\n")

    def test_workflow_help_invalid_commands_and_safe_delegation(self):
        for arguments in (("workflow",), ("workflow", "--help"),
                          ("workflow", "absorb", "--dry-run"),
                          ("workflow", "integrate", "--dry-run"),
                          ("workflow", "evolve", "--dry-run"),
                          ("workflow", "develop"),
                          ("workflow", "enable", "--scope", "global", "--dry-run"),
                          ("workflow", "disable", "--dry-run")):
            with self.subTest(arguments=arguments):
                result = self.cli(*arguments)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout)
        self.assertNotEqual(self.cli("workflow", "unknown-command").returncode, 0)
        self.assertFalse((self.home / ".cursor").exists())

    def test_manage_argument_contracts_fail_before_network(self):
        for arguments in (("manage", "unknown"), ("manage", "domain"),
                          ("manage", "domain", "unknown"), ("manage", "domain", "install"),
                          ("manage", "domain", "install", "fixture", "--domain"),
                          ("manage", "domain", "install", "fixture", "--unknown")):
            with self.subTest(arguments=arguments):
                self.assertNotEqual(self.cli(*arguments).returncode, 0)

    def test_complete_installed_agent_context_can_republish(self):
        meta = self.root / "installed/.codex/meta"
        script = ('source "$1/layer2-cognitive/memory/core.sh"\n'
                  '_mirror_meta "$1" "$2"\n')
        mirrored = subprocess.run(["bash", "-c", script, "fixture",
                                   str(self.repo / ".ai-suite"), str(meta)],
                                  env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(mirrored.returncode, 0, mirrored.stderr)
        self.env["AI_SUITE_PUBLISH_ORIGIN_DIR"] = str(meta / "scripts")
        result = self.cli("publish")
        self.assertEqual(result.returncode, 0, result.stderr)
        with tarfile.open(self.repo / "ai-suite-package.tar.gz") as archive:
            names = archive.getnames()
            manifest = json.load(archive.extractfile("ai-suite-package/package-manifest.json"))
            prefix = "ai-suite-package/"
            actual = {member.name[len(prefix):] for member in archive if member.isfile()}
            self.assertEqual(actual, set(manifest["files"]) | {"package-manifest.json"})
            for name, checksum in manifest["files"].items():
                data = archive.extractfile("ai-suite-package/" + name).read()
                self.assertEqual(hashlib.sha256(data).hexdigest(), checksum)
            self.assertIn("ai-suite-package/.ai-suite/cli/enable.sh", names)
            self.assertIn("ai-suite-package/tests/run-tests.py", names)
            self.assertIn("ai-suite-package/tests/test_timeout_fixture.py", names)
            self.assertIn("ai-suite-package/tests/timeout_fixture.py", names)
            self.assertIn("ai-suite-package/.ai-suite/tests/feature-doc/skill_schema.yaml", names)
            self.assertFalse(any("/layer3-registry/domains/" in name for name in names))

    def test_incomplete_installed_context_fails_without_an_archive(self):
        meta = self.root / "incomplete/meta/scripts"
        meta.mkdir(parents=True)
        self.env["AI_SUITE_PUBLISH_ORIGIN_DIR"] = str(meta)
        result = self.cli("publish")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.repo / "ai-suite-package.tar.gz").exists())

    def test_remote_deploy_transfers_declared_tests(self):
        deployment = self.root / "deployed"
        deployment.mkdir()
        self.env["DEPLOYMENT"] = str(deployment)
        self.shim("rsync", "import os, sys, shutil\nfrom pathlib import Path\n"
                  "target = Path(os.environ['DEPLOYMENT'])\n"
                  "for arg in sys.argv[2:-1]:\n"
                  " p = Path(arg)\n"
                  " if p.is_dir(): shutil.copytree(p, target / p.name)\n"
                  " else: shutil.copy2(p, target / p.name)\n")
        result = self.cli("enable", "--scope", "remote", "--host", "dev@example.invalid",
                          "--agent", "codex", "--remote-scope", "global")
        self.assertEqual(result.returncode, 0, result.stderr)
        copied = deployment / "public-root/tests/run-tests.py"
        self.assertEqual(copied.read_bytes(), (self.repo / "tests/run-tests.py").read_bytes())
        result = subprocess.run(["bash", str(deployment / "ai-suite"), "publish", "--dry-run"],
                                cwd=deployment, env=self.env, capture_output=True, text=True,
                                timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_required_runtime_aborts_publication(self):
        (self.repo / ".ai-suite/layer1-abstraction/runtime/layout.sh").unlink()
        result = self.cli("publish")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.repo / "ai-suite-package.tar.gz").exists())

    def test_publication_rejects_product_names_in_paths_and_contents(self):
        launcher_test = self.repo / "tests/timeout_fixture.py"
        old = launcher_test.read_bytes()
        archive = self.repo / "ai-suite-package.tar.gz"
        archive.write_bytes(b"existing archive")
        for token in (b"nS" + b"xManager", b"eS" + b"xcli", b"v" + b"Center", b"V" + b"C"):
            with self.subTest(product=token):
                launcher_test.write_bytes(old + b"\n" + token)
                result = self.cli("publish")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("restricted domain content", result.stderr)
                self.assertEqual(archive.read_bytes(), b"existing archive")
        launcher_test.write_bytes(old)
        bad_directory = self.repo / ".ai-suite/layer3-registry/core" / ("eS" + "Xi")
        bad_directory.mkdir()
        result = self.cli("publish", "--dry-run")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("restricted name", result.stderr)

    def test_missing_public_fixture_aborts_publication(self):
        (self.repo / "tests/timeout_fixture.py").unlink()
        result = self.cli("publish")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("tests/timeout_fixture.py", result.stderr)
        self.assertFalse((self.repo / "ai-suite-package.tar.gz").exists())

    def test_public_archive_is_reproducible_for_identical_inputs(self):
        first = self.cli("publish")
        self.assertEqual(first.returncode, 0, first.stderr)
        archive = self.repo / "ai-suite-package.tar.gz"
        checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
        second = self.cli("publish")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), checksum)

    def test_publish_dry_run_preserves_an_existing_archive(self):
        archive = self.repo / "ai-suite-package.tar.gz"
        archive.write_bytes(b"existing archive")
        result = self.cli("workflow", "publish", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DRY-RUN", result.stdout)
        self.assertEqual(archive.read_bytes(), b"existing archive")

    def test_installed_launcher_and_workflow_resolve_complete_runtime(self):
        meta = self.root / "installed/.codex/meta"
        script = 'source "$1/layer2-cognitive/memory/core.sh"; _mirror_meta "$1" "$2"'
        mirrored = subprocess.run(["bash", "-c", script, "fixture", str(self.repo / ".ai-suite"), str(meta)],
                                  env=self.env, capture_output=True, text=True, timeout=20)
        self.assertEqual(mirrored.returncode, 0, mirrored.stderr)
        target = self.root / "project"
        target.mkdir()
        for launcher in (meta / "ai-suite", meta / "scripts/ai-suite"):
            for command in (("enable", "--agent", "codex", "--project", str(target), "--dry-run"),
                            ("workflow", "enable", "--agent", "codex", "--project", str(target), "--dry-run"),
                            ("workflow", "disable", "--agent", "codex", "--project", str(target), "--dry-run"),
                            ("workflow", "publish", "--dry-run")):
                result = subprocess.run(["bash", str(launcher), *command], cwd=target,
                                        env=self.env, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((target / "AGENTS.md").exists())


if __name__ == "__main__":
    unittest.main()
