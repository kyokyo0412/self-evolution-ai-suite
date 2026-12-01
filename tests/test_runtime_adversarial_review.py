"""Independent offline regressions for runtime containment and collection races."""
from concurrent.futures import ThreadPoolExecutor
from argparse import Namespace
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch


RUNTIME = Path(__file__).resolve().parents[1] / ".ai-suite/layer1-abstraction/runtime"
sys.path.insert(0, str(RUNTIME))
import domains
import evolution
import managed_artifacts


class RuntimeAdversarialReview(unittest.TestCase):
    def valid_skill(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\nname: adversarial\ndescription: Use when testing runtime safety.\n"
                        "triggers:\n  - adversarial\n---\n## Instructions\nVerify boundaries.\n"
                        "## Negative Constraints\nDo not contact external services.\n", encoding="utf-8")

    def test_domain_source_rejects_symlinked_ancestor_escape(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            repository, outside = root / "repository", root / "outside"
            repository.mkdir()
            self.valid_skill(outside / "layer3-registry/domains/lab/skills/adversarial.md")
            (repository / ".ai-suite").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                domains.domain_sources(repository, "lab")

    def test_concurrent_collect_is_idempotent_and_preserves_applied_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            suite, incoming = root / "suite", root / "incoming"
            suite.mkdir()
            self.valid_skill(incoming / "layer3-registry/core/adversarial.md")
            records = evolution.differences(suite, incoming)
            bundle = evolution.retain_bundle(suite, incoming, "fixture", records)
            barrier = threading.Barrier(2)
            original = evolution.validate_new

            def validation_window(*args):
                time.sleep(.05)
                return original(*args)

            def collect():
                barrier.wait(timeout=10)
                evolution.collect(suite, incoming, "fixture")

            with patch.object(evolution, "validate_new", side_effect=validation_window):
                with ThreadPoolExecutor(max_workers=2, thread_name_prefix="collection") as executor:
                    futures = [executor.submit(collect) for _ in range(2)]
                    errors = [future.exception(timeout=20) for future in futures]
            manifest = json.loads((bundle / "manifest.json").read_text())
            self.assertEqual(errors, [None for _ in futures])
            self.assertEqual(manifest["status"], "applied")
            self.assertTrue(all(record["state"] == "applied" for record in manifest["files"]))
            self.assertNotIn("validation_error", manifest)

    def test_recovery_preserves_user_edits_made_after_interruption(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            target, stage, block = root / "project", root / "stage", root / "block"
            target.mkdir()
            (stage / ".codex/skills").mkdir(parents=True)
            (stage / ".codex/skills/managed").write_bytes(b"managed content")
            (target / "AGENTS.md").write_bytes(b"user before\n")
            block.write_bytes(b"START\nmanaged\nEND\n")
            program = (
                "import os,sys\nfrom argparse import Namespace\n"
                "sys.path.insert(0,sys.argv[1])\nimport managed_artifacts as m\n"
                "original=m.apply_operation\n"
                "def interrupted(path,value):\n original(path,value)\n"
                " if path.name=='AGENTS.md': os._exit(75)\n"
                "m.apply_operation=interrupted\n"
                "m.process(Namespace(action='install',root=sys.argv[2],stage=sys.argv[3],"
                "manifest='.codex/.ai-suite-manifest.json',instruction='AGENTS.md',"
                "block=sys.argv[4],start='START',end='END'))\n"
            )
            crash = subprocess.run([sys.executable, "-c", program, str(RUNTIME), str(target), str(stage), str(block)],
                                   capture_output=True, text=True, timeout=10)
            self.assertEqual(crash.returncode, 75, crash.stderr)
            instruction = target / "AGENTS.md"
            instruction.write_bytes(instruction.read_bytes() + b"new user note after interruption\n")
            options = Namespace(action="install", root=str(target), stage=str(stage),
                                manifest=".codex/.ai-suite-manifest.json", instruction="AGENTS.md",
                                block=str(block), start="START", end="END")
            try:
                managed_artifacts.process(options)
            except ValueError:
                pass  # A conflict may stop recovery; user edits must survive either way.
            self.assertIn(b"new user note after interruption", instruction.read_bytes())


if __name__ == "__main__":
    unittest.main()
