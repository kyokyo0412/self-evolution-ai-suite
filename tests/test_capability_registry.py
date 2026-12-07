#!/usr/bin/env python3
"""Exercise capability identity, routing metadata and standalone parity offline."""
import importlib.util
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
import test_managed_lifecycle as lifecycle_contracts


ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / ".ai-suite/layer1-abstraction/runtime/registry.py"
VALIDATOR = ROOT / ".ai-suite/layer4-evolutionary/validation/validate-suite.sh"
SPEC = importlib.util.spec_from_file_location("capability_registry", REGISTRY_PATH)
REGISTRY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = REGISTRY
SPEC.loader.exec_module(REGISTRY)


class CapabilityRegistryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="capability-registry-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def skill(self, triggers, installed=False):
        path = self.root / ("fixture/SKILL.md" if installed else "fixture.md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\nname: fixture\ndescription: Use when testing capabilities.\n"
                        + triggers + "\n---\n## Instructions\nVerify evidence.\n"
                        "## Negative Constraints\nDo not contact services.\n")
        return path

    def validate(self, path):
        return subprocess.run(["bash", str(VALIDATOR), str(path)],
                              capture_output=True, text=True, timeout=10)

    def test_nonempty_yaml_and_json_triggers_are_valid(self):
        for triggers in ('triggers:\n  - review evidence', 'triggers: ["review evidence"]',
                         'triggers:\n  - "true"', "triggers:\n  - '17'",
                         'triggers:\n  - "# comment only"',
                         "triggers:\n  - 'true # comment'",
                         'triggers:\n  - "0x10"', "triggers:\n  - '2026-01-01'"):
            with self.subTest(triggers=triggers):
                path = self.skill(triggers)
                self.assertEqual(REGISTRY.skill_record(self.root, path, "core", "", "").name,
                                 "fixture")
                self.assertEqual(self.validate(path).returncode, 0)

    def test_empty_scalar_and_nonstring_triggers_fail_both_entry_points(self):
        for value in ("", "[]", "true", "null", '"review"', "[1]", '[""]',
                      '["   "]', '\n  -', '\n  - true', '\n  - 17',
                      '\n  - {key: value}', '\n  - [nested]', '\n  - "unterminated',
                      '\n  - Null', '\n  - FALSE', '\n  - .5', '\n  - 007',
                      '\n  - # comment only', '\n  - true # comment',
                      '\n  - 0x10', '\n  - 2026-01-01'):
            with self.subTest(value=value):
                path = self.skill("triggers: " + value)
                with self.assertRaisesRegex(ValueError, "triggers"):
                    REGISTRY.skill_record(self.root, path, "core", "", "")
                self.assertNotEqual(self.validate(path).returncode, 0)

    def test_installed_skill_identity_uses_parent_directory(self):
        path = self.skill('triggers: ["review evidence"]', installed=True)
        self.assertEqual(REGISTRY.skill_record(self.root, path, "core", "", "").name,
                         "fixture")
        self.assertEqual(self.validate(path).returncode, 0)
        path.write_text(path.read_text().replace("name: fixture", "name: wrong"))
        self.assertNotEqual(self.validate(path).returncode, 0)

    def test_catalog_exposes_workflow_routing_phrases(self):
        catalog = subprocess.run([sys.executable, str(REGISTRY_PATH), "json",
                                  str(ROOT / ".ai-suite"), "--agent", "codex"],
                                 capture_output=True, text=True, timeout=10, check=True)
        skills = {record["name"]: record for record in json.loads(catalog.stdout)}
        self.assertIn("test-first", skills["tdd-team"]["triggers"])
        self.assertIn("find the root cause", skills["general-debug"]["triggers"])

    def test_comments_between_triggers_preserve_and_validate_following_items(self):
        triggers = "triggers:\n  - first phrase\n# routing notes\n  - "
        path = self.skill(triggers + "second phrase")
        fields, _ = REGISTRY.metadata(path)
        self.assertEqual(fields["triggers"], ("first phrase", "second phrase"))
        path = self.skill(triggers + "true")
        self.assertNotEqual(self.validate(path).returncode, 0)

    def test_standalone_validation_rejects_missing_declared_resources(self):
        path = self.skill('triggers: ["review evidence"]')
        path.write_text(path.read_text().replace("\n---\n", '\nassets: ["absent.sh"]\n---\n', 1))
        result = self.validate(path)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("absent.sh", result.stdout + result.stderr)

    def test_flat_installed_meta_validator_resolves_its_registry(self):
        meta = self.root / "meta"
        registry = meta / "layer1-abstraction/runtime/registry.py"
        registry.parent.mkdir(parents=True)
        shutil.copy2(REGISTRY_PATH, registry)
        validator = meta / "validate-suite.sh"
        shutil.copy2(VALIDATOR, validator)
        path = self.skill('triggers: ["installed validation"]', installed=True)
        result = subprocess.run(["bash", str(validator), str(path)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tdd_declared_guide_installs_and_validates_through_every_adapter(self):
        source = ROOT / ".ai-suite/layer3-registry/core/tdd-team.md"
        fields, _ = REGISTRY.metadata(source)
        references = REGISTRY.array_field(fields, "references", source)
        assets = REGISTRY.array_field(fields, "assets", source)
        self.assertTrue(references, "TDD specialist guide must remain a declared resource")
        checked = self.validate(source)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        fixture = lifecycle_contracts.ManagedLifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        report = fixture.project / "coverage report.json"
        report.write_text(json.dumps({"files": {"a.py": {"executed_lines": [1], "missing_lines": []}}}))
        design = fixture.project / "design review.json"
        design.write_text(json.dumps({"checks": {
            "primary-flow": {"status": "PASS", "evidence": "Order form submitted and receipt displayed."},
            "recovery": {"status": "PASS", "evidence": "Retry preserved the order after a disconnect."},
        }}))
        for agent in REGISTRY.AGENTS:
            with self.subTest(agent=agent):
                installed = fixture.lifecycle(agent, "install")
                self.assertEqual(installed.returncode, 0, installed.stderr.decode())
                directory = fixture.project / lifecycle_contracts.DIRS.get(agent, f".{agent}")
                main = directory / "skills/tdd-team/SKILL.md"
                self.assertEqual(main.read_bytes(), source.read_bytes())
                for relative in (*references, *assets):
                    self.assertEqual((main.parent / relative).read_bytes(),
                                     (source.parent / relative).read_bytes())
                result = fixture.run_shell('bash "$1" "$2"',
                                           directory / "meta/validate-suite.sh", main)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                helper = main.parent / "scripts/check_coverage.py"
                result = subprocess.run([sys.executable, str(helper), str(report),
                                         "--above", "90", "--file", "a.py"], cwd=fixture.project,
                                        env=fixture.env, capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], "PASS")
                design_check = subprocess.run(
                    [sys.executable, str(main.parent / "scripts/check_design.py"), str(design),
                     "--scope", "workflow"], cwd=fixture.project, env=fixture.env,
                    capture_output=True, text=True, timeout=10)
                self.assertEqual(design_check.returncode, 0, design_check.stdout + design_check.stderr)
                self.assertEqual(json.loads(design_check.stdout)["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
