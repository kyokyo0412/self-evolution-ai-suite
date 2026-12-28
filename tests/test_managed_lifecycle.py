#!/usr/bin/env python3
"""Behavioral regressions for byte preservation and adapter ownership."""
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
CORE = REPO / ".ai-suite/layer2-cognitive/memory/core.sh"
AGENTS = ("cursor", "claude", "codex", "opencode", "continue", "roo-code", "deepseek")
DIRS = {"roo-code": ".roo", "deepseek": ".dsh"}


class ManagedLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="suite-managed-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.project = self.root / "project"
        self.project.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")

    def run_shell(self, code, *args):
        command = ["bash", "-c", code, "suite-test", *map(str, args)]
        with subprocess.Popen(command, env=self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, start_new_session=True) as process:
            try:
                stdout, stderr = process.communicate(timeout=90)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.communicate()
                raise
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)

    def lifecycle(self, agent, operation):
        adapter = REPO / f".ai-suite/layer1-abstraction/agents/{agent}/adapter.sh"
        code = 'source "$1"; source "$2"; "$3" "$4" "$5"'
        arguments = (REPO / ".ai-suite", self.project)
        if operation == "uninstall":
            arguments = (self.project, REPO / ".ai-suite")
        return self.run_shell(code, CORE, adapter, f"agent_{operation}_project", *arguments)

    def test_final_user_line_survives_block_removal(self):
        target = self.project / "instructions"
        target.write_bytes(b"before\nSTART\nowned\nEND\nafter")
        target.chmod(0o640)
        result = self.run_shell('source "$1"; remove_block_from_file "$2" START END',
                                CORE, target)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(target.read_bytes(), b"before\nafter")
        self.assertEqual(target.stat().st_mode & 0o777, 0o640)

    def test_malformed_or_duplicate_blocks_are_rejected_unchanged(self):
        cases = (b"before\nSTART\nafter", b"END\nSTART\n", b"START\nEND\nSTART\nEND\n")
        for content in cases:
            with self.subTest(content=content):
                target = self.project / "instructions"
                target.write_bytes(content)
                result = self.run_shell('source "$1"; remove_block_from_file "$2" START END',
                                        CORE, target)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(target.read_bytes(), content)

    def test_symlink_block_target_is_rejected(self):
        outside = self.root / "outside"
        outside.write_bytes(b"START\nowned\nEND\nuser")
        target = self.project / "instructions"
        target.symlink_to(outside)
        result = self.run_shell('source "$1"; remove_block_from_file "$2" START END',
                                CORE, target)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(target.is_symlink())
        self.assertEqual(outside.read_bytes(), b"START\nowned\nEND\nuser")

    def test_symlink_parent_of_block_target_is_rejected(self):
        outside = self.root / "outside-directory"
        outside.mkdir()
        (outside / "instructions").write_bytes(b"START\nowned\nEND\nuser")
        directory = self.project / "alias"
        directory.symlink_to(outside)
        result = self.run_shell('source "$1"; remove_block_from_file "$2" START END',
                                CORE, directory / "instructions")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((outside / "instructions").read_bytes(), b"START\nowned\nEND\nuser")

    def test_every_adapter_preserves_custom_artifacts_and_native_rules(self):
        for agent in AGENTS:
            with self.subTest(agent=agent):
                directory = self.project / DIRS.get(agent, f".{agent}")
                custom = directory / "skills/custom/SKILL.md"
                custom.parent.mkdir(parents=True)
                custom.write_bytes(b"custom")
                rule = directory / "rules/native.rules"
                rule.parent.mkdir(parents=True)
                rule.write_bytes(b"native")
                script = directory / "scripts/custom.sh"
                script.parent.mkdir(parents=True)
                script.write_bytes(b"custom-script")
                for action in ("install", "install", "uninstall"):
                    result = self.lifecycle(agent, action)
                    self.assertEqual(result.returncode, 0, result.stderr.decode())
                    self.assertEqual(custom.read_bytes(), b"custom")
                    self.assertEqual(rule.read_bytes(), b"native")
                    self.assertEqual(script.read_bytes(), b"custom-script")

    def test_deepseek_shares_project_instructions_without_owning_codex_block(self):
        instructions = self.project / "AGENTS.md"
        instructions.write_text("User guidance\n")
        for agent in ("codex", "deepseek"):
            result = self.lifecycle(agent, "install")
            self.assertEqual(result.returncode, 0, result.stderr)
        result = self.lifecycle("deepseek", "uninstall")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("<!-- ai-suite:start -->", instructions.read_text())
        self.assertNotIn("ai-suite:deepseek", instructions.read_text())
        result = self.lifecycle("codex", "uninstall")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(instructions.read_text(), "User guidance\n")

    def test_unmanaged_collision_fails_without_changing_user_files(self):
        custom = self.project / ".codex/skills/tdd-team/SKILL.md"
        custom.parent.mkdir(parents=True)
        custom.write_bytes(b"unmanaged collision")
        result = self.lifecycle("codex", "install")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(custom.read_bytes(), b"unmanaged collision")
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_edited_managed_file_blocks_update_and_disable(self):
        result = self.lifecycle("codex", "install")
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        managed = self.project / ".codex/skills/tdd-team/SKILL.md"
        managed.write_bytes(b"user edit")
        for operation in ("install", "uninstall"):
            result = self.lifecycle("codex", operation)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(managed.read_bytes(), b"user edit")
        self.assertTrue((self.project / "AGENTS.md").exists())

    def test_default_memory_symlink_and_invalid_override_fail_before_install(self):
        external = self.root / "outside"
        external.mkdir()
        (self.project / ".ai-memory").symlink_to(external)
        result = self.lifecycle("codex", "install")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(external.iterdir()), [])
        self.assertFalse((self.project / ".codex").exists())
        (self.project / ".ai-memory").unlink()
        self.env["AI_MEMORY_PROJECT_DIR"] = str(self.home / "same")
        self.env["AI_MEMORY_GLOBAL_DIR"] = str(self.home / "same")
        result = self.lifecycle("codex", "install")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.project / ".codex").exists())

    def test_declared_assets_and_references_install_at_declared_relative_paths(self):
        suite = self.root / "suite"
        core = suite / "layer3-registry/core"
        (core / "docs").mkdir(parents=True)
        (core / "docs/helper.md").write_bytes(b"asset")
        (core / "docs/reference.md").write_bytes(b"reference")
        (core / "custom.md").write_text(
            '---\nname: custom\ndescription: Custom. Use when testing.\ntriggers: ["custom fixture"]\n'
            'assets: ["docs/helper.md"]\nreferences: ["docs/reference.md"]\n---\n'
            '## Instructions\nUse the docs.\n## Safety\nPreserve data.\n')
        output = self.root / "installed"
        result = self.run_shell('source "$1"; _mirror_skills "$2" "$3" codex',
                                CORE, suite, output)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual((output / "custom/docs/helper.md").read_bytes(), b"asset")
        self.assertEqual((output / "custom/docs/reference.md").read_bytes(), b"reference")

    def test_same_basename_directive_collision_is_rejected_in_staging(self):
        suite = self.root / "suite"
        for kind in ("directives", "safety"):
            directory = suite / "layer3-registry" / kind
            directory.mkdir(parents=True)
            (directory / "collision.md").write_text(kind)
        result = self.run_shell('source "$1"; _mirror_directives "$2" "$3" codex',
                                CORE, suite, self.root / "staged-directives")
        self.assertNotEqual(result.returncode, 0)

    def test_sensory_art_direction_directive_is_mirrored_to_codex(self):
        directive = REPO / ".ai-suite/layer3-registry/directives/sensory-art-direction.md"
        output = self.root / "codex-directives"
        result = self.run_shell('source "$1"; _mirror_directives "$2" "$3" codex',
                                CORE, REPO / ".ai-suite", output)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        installed = output / directive.name
        self.assertTrue(installed.is_file(), "sensory art direction must reach Codex directives")
        self.assertEqual(installed.read_bytes(), directive.read_bytes())

    def test_flattened_rule_script_and_template_collisions_are_rejected(self):
        for resource in ("rules", "scripts", "templates"):
            with self.subTest(resource=resource):
                suite = self.root / resource
                for layer in ("layer3-registry", "layer2-cognitive"):
                    directory = suite / layer / resource
                    directory.mkdir(parents=True)
                    (directory / "collision.md").write_text(layer)
                result = self.run_shell('source "$1"; "$2" "$3" "$4" claude',
                                        CORE, f"_mirror_{resource}", suite,
                                        self.root / f"staged-{resource}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"collision", result.stderr)


if __name__ == "__main__":
    unittest.main()
