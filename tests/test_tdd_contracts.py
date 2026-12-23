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

    def test_directional_behavior_contract(self):
        """Synthetic side view, 0.5 m wheel, two wheel turns per crank turn."""
        def failures(wheel, crank, foot_offset=0, phase_gap=180):
            # Over the sample interval the hub moves pi/4 metres to the right.
            from math import isclose, pi, radians
            checks = {
                "rolling": isclose(pi / 4 + 0.5 * radians(wheel), 0, abs_tol=1e-9),
                "drive": isclose(2 * crank, wheel),
                "attachment": abs(foot_offset) < 0.001,
                "phase": isclose(phase_gap % 360, 180),
            }
            return {name for name, passed in checks.items() if not passed}

        self.assertEqual(failures(-90, -45), set())
        self.assertEqual(failures(90, 45), {"rolling"})
        for faulty in (45, 0, -20):
            self.assertEqual(failures(-90, faulty), {"drive"})
        self.assertEqual(failures(-90, -45, foot_offset=0.02), {"attachment"})
        self.assertEqual(failures(-90, -45, phase_gap=0), {"phase"})

    def test_fixture_baseline_passes_before_mutations_and_missing_resource_fails(self):
        text, guide = load_documents(SOURCE)
        checker = Path(__file__).with_name("tdd_contracts.py")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "tdd-team/SKILL.md"
            reference = target.parent / GUIDE
            reference.parent.mkdir(parents=True)
            target.write_text(text)
            reference.write_text(guide)
            from tdd_contracts import DIRECTION, direction_errors
            for name in list(DIRECTION)[1:]:
                (reference.parent / name).write_text((SOURCE.parent / GUIDE).with_name(name).read_text())
            self.assertEqual(direction_errors(target, text), [])
            for name, terms in DIRECTION.items():
                file = target if name == "Phase 1" else reference.parent / name
                original = file.read_text()
                for term in terms:
                    file.write_text(re.sub(re.escape(term), "removed", original, flags=re.I))
                    self.assertTrue(direction_errors(target, target.read_text()), term)
                    file.write_text(original)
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
