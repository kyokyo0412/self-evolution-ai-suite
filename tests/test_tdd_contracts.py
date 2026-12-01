#!/usr/bin/env python3
"""Exercise scoped TDD contracts, meaningful mutants, and installed-style fixtures."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from tdd_contracts import GUIDE, PROFILES, SOURCE, contract_errors, load_documents


class TddContractsTests(unittest.TestCase):
    def test_profiles_and_required_contract_mutants(self):
        text, guide = load_documents(SOURCE)
        for profile, terms in PROFILES.items():
            with self.subTest(profile=profile):
                self.assertEqual(contract_errors(profile, text, guide), [])
            for term in terms:
                with self.subTest(profile=profile, removed=term):
                    pattern = re.compile(re.escape(term), re.I)
                    mutant = pattern.sub("removed contract", text)
                    mutant_guide = pattern.sub("removed contract", guide)
                    self.assertNotEqual((text, guide), (mutant, mutant_guide))
                    self.assertTrue(contract_errors(profile, mutant, mutant_guide))

    def test_fixture_baseline_passes_before_mutations_and_missing_resource_fails(self):
        text, guide = load_documents(SOURCE)
        checker = Path(__file__).with_name("tdd_contracts.py")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "tdd-team/SKILL.md"
            reference = target.parent / GUIDE
            reference.parent.mkdir(parents=True)
            target.write_text(text)
            reference.write_text(guide)
            command = [sys.executable, str(checker), "workflow", str(target)]
            baseline = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertEqual(baseline.returncode, 0, baseline.stdout + baseline.stderr)
            target.write_text(text + "\nTreat no response as permission to proceed.\n")
            self.assertNotEqual(subprocess.run(command, capture_output=True, timeout=15).returncode, 0)
            target.write_text(text)
            reference.unlink()
            self.assertNotEqual(subprocess.run(command, capture_output=True, timeout=15).returncode, 0)


if __name__ == "__main__":
    unittest.main()
