#!/usr/bin/env python3
"""Compatibility contracts for guided semantic integration and source isolation."""
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
MERGING = ROOT / ".ai-suite/layer4-evolutionary/merging"


def integration_contract(text, name):
    required = (r"\.ai-suite/", r"(?i)semantic", r"(?i)validat", r"(?i)staging|staged|stage",
                r"(?i)preserv|retain", r"(?i)scope|authoriz", r"(?i)uncommitted|auto.commit|autonomously")
    missing = [pattern for pattern in required if not re.search(pattern, text)]
    if missing or "|| true" in text:
        raise ValueError(f"{name}: missing integration invariants {missing} or suppressed fetch failure")


class IntegrationGuidanceTests(unittest.TestCase):
    def test_absorb_preserves_source_and_stages_semantic_changes(self):
        text = (MERGING / "absorb-capability.md").read_text()
        integration_contract(text, "absorb")
        self.assertRegex(text, r"(?i)stop on fetch failure")
        self.assertRegex(text, r"(?i)original source")
        self.assertRegex(text, r"(?i)core, agent, or domain")

    def test_integrate_rejects_failed_baselines_and_protects_target(self):
        text = (MERGING / "integrate-capability.md").read_text()
        integration_contract(text, "integrate")
        self.assertRegex(text, r"(?i)stop and report a fetch failure")
        self.assertRegex(text, r"(?i)preserve custom files")
        self.assertRegex(text, r"(?i)remote writes require authorization")

    def test_contract_rejects_suppressed_fetch_and_missing_validation(self):
        original = (MERGING / "integrate-capability.md").read_text()
        for broken in (original + "\nfetch || true\n",
                       re.sub(r"(?i)validat", "removed", original)):
            with self.assertRaises(ValueError):
                integration_contract(broken, "mutated")

    def test_guided_cli_commands_return_success_without_installation(self):
        for command in ("absorb", "integrate"):
            result = subprocess.run(["bash", str(ROOT / "ai-suite"), "workflow", command, "--dry-run"],
                                    cwd=ROOT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                    text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(command, result.stdout.lower())


if __name__ == "__main__":
    unittest.main()
