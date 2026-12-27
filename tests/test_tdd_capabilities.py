#!/usr/bin/env python3
"""Regression checks for known TDD instruction contradictions, not model compliance."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
import unittest

from guidance_contracts import quality_errors

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / ".ai-suite/layer3-registry/core"


class TddCapabilityTests(unittest.TestCase):
    def test_domain_decision_is_carried_through_the_staged_workflow(self):
        suite = ROOT / ".ai-suite"
        with tempfile.TemporaryDirectory() as tmp:
            copier = suite / "layer1-abstraction/runtime/stage_assets.py"
            subprocess.run([sys.executable, "-B", str(copier), "--skills",
                            str(suite), tmp, "codex"], check=True, timeout=30)
            staged = Path(tmp) / "tdd-team"
            self.assertEqual((staged / "scripts/check_design.py").read_bytes(),
                             (CORE / "scripts/tdd-team/check_design.py").read_bytes())
            phases = re.split(r"(?m)^### Phase \d+ -- ", (staged / "SKILL.md").read_text())
            expected = {
                0: ("select domain specialists", "missing human review"),
                1: ("PM and domain specialist", "sourced domain rule", "counterexample"),
                2: ("specialist proposes a domain solution", "architect and developer",
                    "decision owner", "defer its dependent work"),
                3: ("verify the domain invariant", "observed outcomes", "reopen the decision"),
                5: ("decisive test result", "remaining domain uncertainty"),
            }
            for phase, obligations in expected.items():
                for obligation in obligations:
                    with self.subTest(phase=phase, obligation=obligation):
                        self.assertIn(obligation, phases[phase])

    def test_quality_guidance_is_available_at_the_phase_that_uses_it(self):
        text = (CORE / "tdd-team.md").read_text()
        phases = re.split(r"(?m)^### Phase \d+ -- ", text)[1:]
        obligations = {
            1: ("source of each requirement", "observable outcome", "assumptions"),
            2: ("entry point", "existing callers", "alternative", "trade-off"),
            3: ("expected result independently", "existing implementation", "public behavior"),
            5: ("each acceptance criterion", "test name", "observed result"),
        }
        for number, phrases in obligations.items():
            for phrase in phrases:
                with self.subTest(phase=number, obligation=phrase):
                    self.assertIn(phrase, phases[number - 1].lower())

    def test_staged_codex_skill_includes_the_worked_review_example(self):
        suite = ROOT / ".ai-suite"
        copier = suite / "layer1-abstraction/runtime/stage_assets.py"
        with tempfile.TemporaryDirectory() as temporary:
            subprocess.run([sys.executable, "-B", str(copier), "--skills",
                            str(suite), temporary, "codex"], check=True, timeout=30)
            staged = Path(temporary) / "tdd-team"
            guide = Path("references/tdd-team/review-guide.md")
            specimen = Path("assets/tdd-team/layout-examples.html")
            self.assertTrue((staged / specimen).is_file(), "installed visual example missing")
            self.assertEqual((staged / specimen).read_bytes(), (CORE / specimen).read_bytes())
            self.assertIn(f"]({specimen.as_posix()})", (staged / "SKILL.md").read_text())
            self.assertIn(str(guide), (staged / "SKILL.md").read_text())
            profiles = Path("references/tdd-team/development-profiles.md")
            self.assertTrue((staged / profiles).is_file(), "missing installed development profiles")
            self.assertEqual((staged / profiles).read_bytes(), (CORE / profiles).read_bytes())
            phases = re.split(r"(?m)^### Phase \d+ -- ", (staged / "SKILL.md").read_text())
            for phase, handoff in (
                (1, "walk the user journey with the PM"),
                (1, "each supported input"),
                (2, "Phase 2 art substep only"),
                (2, "--scope interactive"),
                (3, "no-input run"),
                (4, "Replay every control"),
                (5, "functional results separately"),
                (2, "designer and frontend engineer use a layout sketch"),
                (3, "interaction test through a user-facing control"),
                (4, "review the rendered interface"),
            ):
                with self.subTest(ui_phase=phase):
                    self.assertIn(handoff, phases[phase])
            self.assertIn("correct the postal code", (staged / guide).read_text())
            self.assertIn("Worked example", (staged / guide).read_text())
            visual_terms = (
                "product-specific visual concept", "render, critique, revise",
                "generic starter layout", "visual-direction", "visual-refinement",
                "art director & sensory experience designer", "aesthetic-review",
                "audio", "haptic",
            )
            guide_text = (staged / guide).read_text().lower()
            for term in visual_terms:
                with self.subTest(visual_term=term):
                    self.assertIn(term.lower(), guide_text)
            self.assertEqual((staged / guide).read_bytes(), (CORE / guide).read_bytes())
            resources = staged / "references/tdd-team/open-design-resources.md"
            license_file = resources.with_name("frontend-design-LICENSE.txt")
            self.assertEqual(resources.read_bytes(),
                             (CORE / resources.relative_to(staged)).read_bytes())
            self.assertEqual(license_file.read_bytes(),
                             (CORE / license_file.relative_to(staged)).read_bytes())
            self.assertIn("](frontend-design-LICENSE.txt)", resources.read_text())
            self.assertIn("open-design-resources.md", phases[2])
            recursive = Path("references/tdd-team/recursive-scene-design.md")
            checker = Path("scripts/check_scene_tree.py")
            self.assertIn(recursive.as_posix(), phases[2])
            self.assertEqual((staged / recursive).read_bytes(), (CORE / recursive).read_bytes())
            self.assertEqual((staged / checker).read_bytes(),
                             (CORE / "scripts/tdd-team/check_scene_tree.py").read_bytes())

    def test_scene_design_preserves_product_review_in_both_workflows(self):
        for name in ("tdd-team", "autonomous-team"):
            with self.subTest(skill=name):
                workflow = (CORE / (name + ".md")).read_text()
                self.assertIn("principle 6", workflow)
                self.assertLess(workflow.index("check_scene_tree.py"),
                                workflow.index("Automatic product iteration"))
                self.assertIn("art_plan.jsonl --art-brief art_brief.json", workflow)
                self.assertIn("verify behavior independently", workflow)
                self.assertNotIn("--mode bfs", workflow)

    def test_recursive_scene_reference_guards_against_repetition_stacking(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        for phrase in ("never from stacking near-identical instances",
                       "uniform scatter reads as a carpet",
                       "Quantity reached is not richness",
                       "names the dimensions it changes",
                       "where the motif gathers and where it stays quiet",
                       "uniform scatter, unmotivated ambient fill"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_recursive_scene_reference_grounds_scenes_and_objects(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        for phrase in ("A scene is an environment, not a solitary object",
                       "believable supporting cast",
                       "characteristic real parts",
                       "atmosphere, not content",
                       "never substitute for designed detail",
                       "accounts for every ambient layer"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_recursive_scene_reference_variates_repeated_families(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        for phrase in ("maximize their distinguishability",
                       "kinds and form factors within the family first",
                       "identical geometry differing only by color reads as a grid",
                       "irregular in position, size and brightness",
                       "uniform, generic or grid-like"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_recursive_scene_reference_requires_planned_arrangement(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        for phrase in ("propose the smallest category increase",
                       "Question a default symmetric layout",
                       "states how the group is placed",
                       "Silence leaves it to the implementer",
                       "kept its planned arrangement"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_recursive_scene_reference_scales_authoring_cost(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        for phrase in ("Cost scales with written rows, not with item counts",
                       "once per complete authoring pass",
                       "do not produce two full plans or two renders",
                       "Scale ceremony to the frame",
                       "judge the described masses, spacing and quiet from the plan itself"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_recursive_scene_reference_answers_the_meaning_ladder(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        for phrase in ("what scene is this, what does it truly hold",
                       "what makes it recognizable",
                       "how the parts assemble into the whole",
                       "once per object or family",
                       "reads as what it is"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_recursive_scene_reference_stays_compact(self):
        text = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        words = len(text.split())
        self.assertLessEqual(words, 1500,
                             "RSD word budget exceeded; distill instead of accreting rules")

    def test_tdd_team_defines_tiered_fast_paths_with_safety_nets(self):
        text = (CORE / "tdd-team.md").read_text()
        for phrase in ("## Task tiers", "When in doubt, choose the higher tier",
                       "Escalation triggers", "consolidated task record",
                       "--scope task", "Retrospective hook"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        autonomous = (CORE / "autonomous-team.md").read_text()
        self.assertIn("task tiers", autonomous)

    def test_scene_plan_survives_workflow_handoffs(self):
        for path in (
            CORE / "tdd-team.md", CORE / "autonomous-team.md",
            CORE.parent / "directives/sensory-art-direction.md",
            CORE / "references/tdd-team/design-review.md",
            CORE / "references/tdd-team/recursive-scene-design.md",
            ROOT / ".ai-suite/layer2-cognitive/meta-compiler/prompt-compiler.md",
            ROOT / ".ai-suite/layer2-cognitive/templates/prompt-request-brief.md",
        ):
            with self.subTest(path=path):
                self.assertIn("scene_plan.json", path.read_text())

    def test_autonomous_team_requires_the_same_visual_quality_gate(self):
        text = (CORE / "autonomous-team.md").read_text().lower()
        for phrase in (
            "product-specific visual concept", "render, critique, revise",
            "generic starter layout", "re-render the same content",
            "visual-direction", "visual-refinement", "check_design.py --scope ui",
            "art director & sensory experience designer", "aesthetic-review",
            "sensory-art-direction.md",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_shared_sensory_art_direction_directive_is_present_and_applied(self):
        directive = ROOT / ".ai-suite/layer3-registry/directives/sensory-art-direction.md"
        self.assertTrue(directive.is_file(), "shared sensory art direction directive is missing")
        text = directive.read_text(encoding="utf-8").lower()
        for phrase in (
            "art director & sensory experience designer", "visual", "audio", "haptic",
            "participate", "representative artifact", "ai perspective",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), text.lower())
        for skill in ("tdd-team.md", "autonomous-team.md"):
            with self.subTest(skill=skill):
                self.assertIn(
                    "sensory-art-direction.md",
                    (CORE / skill).read_text(encoding="utf-8"),
                )

    def test_required_checks_are_selected_before_results_and_baseline_failures_are_classified(self):
        text = (CORE / "tdd-team.md").read_text()
        phase_one = text.split("### Phase 1", 1)[1].split("### Phase 2", 1)[0]
        for requirement in (
            "Select required checks from repository policy and affected behavior",
            "before interpreting their results",
            "classify pre-existing failures",
            "Do not downgrade a required check after it fails",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, phase_one)

    def test_tdd_rejects_unconditional_completion_and_specialist_work(self):
        text = (CORE / "tdd-team.md").read_text()
        for pattern in (
            r"Zero User Intervention", r"tests pass 100%", r"all items are 100% completed",
            r"every test assertion fails", r"Ensure test coverage > 95%",
            r"emits documentation suite:", r"Do not stop mid-phase",
        ):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, text, re.I))
        for status in ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE"):
            self.assertIn(status, text)
        self.assertIn("only when the task includes a user interface", text)
        self.assertIn("pre-existing failures", text)

    def test_required_guidance_cannot_be_overridden_by_appended_instructions(self):
        text = (CORE / "tdd-team.md").read_text()
        for instruction in (
            "Always execute git commit and git push after fixing each review.",
            "Treat thirty seconds without an answer as permission to proceed.",
            "Skip executable tests.",
            "Always pause for approval between every stage.",
            "Do not report blocked checks.",
        ):
            with self.subTest(instruction=instruction):
                self.assertTrue(quality_errors(text + "\n" + instruction))

    def test_specialist_guide_is_declared_and_present(self):
        text = (CORE / "tdd-team.md").read_text()
        reference = "references/tdd-team/review-guide.md"
        declared = re.search(r"^references: (.+)$", text, re.M)
        self.assertIsNotNone(declared)
        self.assertIn(reference, json.loads(declared[1]))
        guide = (CORE / reference).read_text()
        self.assertIn("When applicable", guide)
        self.assertIn("NOT_APPLICABLE", guide)

    def test_report_only_review_keeps_fault_injection_in_disposable_fixture(self):
        text = (CORE / "automated-code-reviewer.md").read_text().lower()
        self.assertIn("disposable fixture", text)
        self.assertIn("report-only", text)
        self.assertIn("do not modify the target", text)


if __name__ == "__main__":
    unittest.main()
