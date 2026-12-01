#!/usr/bin/env python3
"""Fault-injection tests for ownership transaction and instruction editing."""
from argparse import Namespace
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


sys.dont_write_bytecode = True
RUNTIME = Path(__file__).resolve().parents[1] / ".ai-suite/layer1-abstraction/runtime"
sys.path.insert(0, str(RUNTIME))
SPEC = importlib.util.spec_from_file_location("managed_artifacts", RUNTIME / "managed_artifacts.py")
ARTIFACTS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ARTIFACTS)


class ArtifactTransactions(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="suite-transaction-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.target = self.root / "project"
        self.target.mkdir()
        self.stage = self.root / "stage"
        (self.stage / ".codex/skills").mkdir(parents=True)
        (self.stage / ".codex/skills/first").write_bytes(b"one")
        (self.stage / ".codex/skills/second").write_bytes(b"two")
        self.block = self.root / "block"
        self.block.write_bytes(b"START\nmanaged\nEND\n")
        self.options = Namespace(action="install", root=str(self.target),
                                 manifest=".codex/.ai-suite-manifest.json", stage=str(self.stage),
                                 instruction="AGENTS.md", block=str(self.block), start="START", end="END")

    def test_failure_after_first_write_rolls_back_everything(self):
        original = ARTIFACTS.apply_operation
        failed = []

        def injected(path, value):
            if path.name == "second" and not failed:
                failed.append(True)
                raise OSError("injected promotion failure")
            original(path, value)

        with patch.object(ARTIFACTS, "apply_operation", side_effect=injected):
            with self.assertRaisesRegex(OSError, "injected"):
                ARTIFACTS.process(self.options)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_instruction_roundtrip_preserves_no_final_newline_and_permissions(self):
        instructions = self.target / "AGENTS.md"
        instructions.write_bytes(b"user text without final newline")
        instructions.chmod(0o640)
        ARTIFACTS.process(self.options)
        self.options.action = "remove"
        ARTIFACTS.process(self.options)
        self.assertEqual(instructions.read_bytes(), b"user text without final newline")
        self.assertEqual(instructions.stat().st_mode & 0o777, 0o640)

    def test_post_install_failure_rolls_back_promoted_configuration(self):
        self.options.post_command = ["bash", "-c", "exit 17"]
        with self.assertRaisesRegex(ValueError, "initialization failed"):
            ARTIFACTS.process(self.options)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_crlf_and_user_suffix_edits_survive(self):
        instructions = self.target / "AGENTS.md"
        instructions.write_bytes(b"user\r\n")
        ARTIFACTS.process(self.options)
        self.assertIn(b"START\r\nmanaged\r\nEND\r\n", instructions.read_bytes())
        with instructions.open("ab") as stream:
            stream.write(b"user suffix")
        ARTIFACTS.process(self.options)
        self.options.action = "remove"
        ARTIFACTS.process(self.options)
        self.assertEqual(instructions.read_bytes(), b"user\r\nuser suffix")

    def test_continue_native_preamble_is_owned_separately_from_block(self):
        self.options.instruction = ".continue/prompts/ai-suite.prompt"
        native = b"name: AI Suite\ndescription: AI Suite framework skills\n---\n"
        self.block.write_bytes(native + self.block.read_bytes())
        ARTIFACTS.process(self.options)
        ARTIFACTS.process(self.options)
        target = self.target / self.options.instruction
        self.assertTrue(target.read_bytes().startswith(native))
        self.options.action = "remove"
        ARTIFACTS.process(self.options)
        self.assertFalse(target.exists())

    def test_edited_separator_survives_reinstall_and_remove(self):
        target = self.target / self.options.instruction
        for original, edited in ((b"\r\n", b"\n"), (b"\n", b"\r\n")):
            with self.subTest(original=original):
                prefix = b"first" + original + b"last"
                target.write_bytes(prefix)
                self.options.action = "install"
                ARTIFACTS.process(self.options)
                target.write_bytes(target.read_bytes().replace(
                    b"last" + original + b"START", b"last" + edited + b"START"))
                ARTIFACTS.process(self.options)
                self.options.action = "remove"
                ARTIFACTS.process(self.options)
                self.assertEqual(target.read_bytes(), prefix + edited)

    def test_unknown_legacy_files_are_retained(self):
        custom = self.target / ".codex/skills/custom"
        custom.parent.mkdir(parents=True)
        custom.write_bytes(b"unknown legacy skill")
        self.options.action = "remove"
        ARTIFACTS.process(self.options)
        self.assertEqual(custom.read_bytes(), b"unknown legacy skill")

    def test_cursor_repairs_only_empty_instruction_directory(self):
        self.options.instruction = ".cursorrules"
        instruction = self.target / ".cursorrules"
        instruction.mkdir()
        ARTIFACTS.process(self.options)
        self.assertEqual(instruction.read_bytes(), self.block.read_bytes())
        self.options.action = "remove"
        ARTIFACTS.process(self.options)
        instruction.mkdir()
        (instruction / "user-file").write_bytes(b"user")
        self.options.action = "install"
        with self.assertRaises(OSError):
            ARTIFACTS.process(self.options)
        self.assertEqual((instruction / "user-file").read_bytes(), b"user")

    def test_symlink_parent_and_lock_are_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.target / ".codex").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symlink"):
            ARTIFACTS.process(self.options)
        self.assertEqual(list(outside.iterdir()), [])
        (self.target / ".codex").unlink()
        (self.target / ".codex").mkdir()
        (self.target / ".codex/.ai-suite-lock").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symlink"):
            ARTIFACTS.process(self.options)
        self.assertEqual(list(outside.iterdir()), [])

    def test_recovery_restores_pending_transaction_before_next_install(self):
        agent_dir = self.target / ".codex"
        agent_dir.mkdir()
        (agent_dir / "partial").write_bytes(b"half written")
        journal = {"version": 1, "before": {".codex/partial": None}}
        (agent_dir / ".ai-suite-transaction.json").write_text(json.dumps(journal))
        ARTIFACTS.process(self.options)
        self.assertFalse((agent_dir / "partial").exists())
        self.assertFalse((agent_dir / ".ai-suite-transaction.json").exists())

    def test_process_death_recovers_stale_lock_and_partial_promotion(self):
        code = (
            "import argparse,os,sys;sys.path.insert(0,sys.argv[1]);"
            "import managed_artifacts as m;"
            "original=m.apply_operation;"
            "m.apply_operation=lambda path,value:(original(path,value),os._exit(7));"
            "m.process(argparse.Namespace(**__import__('json').loads(sys.argv[2])))"
        )
        result = subprocess.run([sys.executable, "-B", "-c", code, str(RUNTIME),
                                 json.dumps(vars(self.options))], timeout=10, capture_output=True)
        self.assertEqual(result.returncode, 7, result.stderr.decode())
        self.assertTrue((self.target / ".codex/.ai-suite-lock").exists())
        ARTIFACTS.process(self.options)
        self.assertEqual((self.target / ".codex/skills/first").read_bytes(), b"one")
        self.assertFalse((self.target / ".codex/.ai-suite-lock").exists())

    def test_external_edit_during_failure_is_preserved_with_recovery_journal(self):
        original = ARTIFACTS.apply_operation
        first = self.target / ".codex/skills/first"

        def injected(path, value):
            if path.name == "second":
                first.write_bytes(b"concurrent user edit")
                raise OSError("injected failure after external edit")
            original(path, value)

        with patch.object(ARTIFACTS, "apply_operation", side_effect=injected):
            with self.assertRaisesRegex(ValueError, "concurrent artifact edit"):
                ARTIFACTS.process(self.options)
        self.assertEqual(first.read_bytes(), b"concurrent user edit")
        self.assertTrue((self.target / ".codex/.ai-suite-transaction.json").exists())

    def test_concurrent_identical_installs_serialize_successfully(self):
        command = [sys.executable, "-B", str(RUNTIME / "managed_artifacts.py"), "install"]
        for name in ("root", "manifest", "start", "end", "stage", "instruction", "block"):
            command.extend((f"--{name}", str(getattr(self.options, name))))
        children = []
        try:
            for _ in range(2):
                children.append(subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
            for child in children:
                _, errors = child.communicate(timeout=15)
                self.assertEqual(child.returncode, 0, errors.decode())
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                child.communicate()
        self.options.action = "remove"
        ARTIFACTS.process(self.options)
        self.assertEqual(list(self.target.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
