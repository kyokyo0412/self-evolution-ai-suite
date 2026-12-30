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

    def test_skill_index_reads_each_header_without_external_filters(self):
        renderer = ROOT / ".ai-suite/layer1-abstraction/runtime/rendering.sh"
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first skill.md"
            second = Path(tmp) / "second.md"
            first.write_text("---\ndescription:   Read: A & B\nname: alpha\n---\nname: hidden\n")
            second.write_text("name: beta\ndescription: Last entry")
            command = """
source "$1"
get_all_skill_files() { printf '%s\\n' "$first" "$second"; }
first=$2
second=$3
PATH=/nonexistent
_render_skill_index suite codex
"""
            result = subprocess.run(["bash", "-c", command, "test", renderer, first, second],
                                    check=True, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.stdout.splitlines()[-2:],
                             ["- **alpha** -- Read: A & B", "- **beta** -- Last entry"])
            self.assertEqual(result.stderr, "")

    def test_directive_references_use_builtin_path_conversion(self):
        renderer = ROOT / ".ai-suite/layer1-abstraction/runtime/rendering.sh"
        with tempfile.TemporaryDirectory() as tmp:
            rules = Path(tmp) / "layer3-registry/directives"
            rules.mkdir(parents=True)
            for name in ("quality.mdc", "shared.md"):
                (rules / name).touch()
            command = """
source "$1"
PATH=/nonexistent
_render_codex_directive_references "$2" "home folder"
"""
            result = subprocess.run(["bash", "-c", command, "test", renderer, tmp],
                                    check=True, capture_output=True, text=True, timeout=5)
            for name in ("quality.md", "shared.md"):
                self.assertIn("home folder/directives/" + name, result.stdout)
            self.assertIn("Read each additional applicable directive once", result.stdout)
            self.assertEqual(result.stderr, "")

    def test_compact_delivery_route_preserves_required_reviews(self):
        text = (CORE / "tdd-team.md").read_text()
        # A reading budget for the entry point, independent of reference growth.
        self.assertLessEqual(len(text.split()), 3500)
        for anchor in ("before-implementation", "domain-classification--risk-profiling",
                       "architecture-and-reliability", "principal-coding-engineer-review"):
            resource = re.search(r"\((references/[^)#]+)#" + anchor + r"\)", text)
            self.assertIsNotNone(resource, anchor)
            headings = re.findall(r"^## (.*)$", (CORE / resource[1]).read_text(), re.M)
            self.assertIn(anchor, [re.sub("[^a-z0-9 -]", "", h.lower()).replace(" ", "-")
                                   for h in headings])
        for name in ("tdd-team", "autonomous-team"):
            workflow = (CORE / (name + ".md")).read_text()
            self.assertIn("one delivery run", workflow)
            self.assertIn("mandatory final gates", workflow)

    def test_delivery_handoffs_use_one_evidence_record(self):
        for name in ("tdd-team", "autonomous-team"):
            workflow = (CORE / (name + ".md")).read_text()
            self.assertIn("design-review.md#reuse-delivery-evidence", workflow)
            self.assertIn("first unmet gate", workflow)
        guide = (CORE / "references/tdd-team/design-review.md").read_text()
        for phrase in ("### Reuse delivery evidence", "source or build identity",
                       "When identity is uncertain", "Never reuse RED as GREEN",
                       "original request before consulting the checklist",
                       "mandatory final gates"):
            self.assertIn(phrase, guide)

    def test_scene_design_preserves_product_review_in_both_workflows(self):
        for name in ("tdd-team", "autonomous-team"):
            with self.subTest(skill=name):
                workflow = (CORE / (name + ".md")).read_text()
                self.assertIn("principle 6", workflow)
                self.assertIn("unchanged inputs, build, scope and environment", workflow)
                self.assertIn("all mandatory final gates", workflow)
                self.assertLess(workflow.index("check_scene_tree.py"),
                                workflow.index("Automatic product iteration"))
                self.assertIn("art_plan.jsonl --art-brief art_brief.json", workflow)
                self.assertIn("verify behavior independently", workflow)
                self.assertNotIn("--mode bfs", workflow)

    def test_geometry_fidelity_and_binding_contracts_are_locked(self):
        guide = (CORE / "references/tdd-team/design-review.md").read_text()
        rsd = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        quality = (ROOT / ".ai-suite/layer3-registry/directives/code-quality.md").read_text()
        for phrase in ("Fidelity is not photometric alone",
                       "placement that no assertion binds has unverified fidelity",
                       "reserve full-resolution anti-aliased captures for final evidence",
                       "Cite binding self-check results for instantiated families"):
            with self.subTest(design_review=phrase):
                self.assertIn(phrase, guide)
        for phrase in ("each instantiated member asserts its planned family",
                       "declared counts are reconciled against instantiated counts"):
            with self.subTest(rsd=phrase):
                self.assertIn(phrase, rsd)
        for name in ("tdd-team", "autonomous-team"):
            workflow = (CORE / (name + ".md")).read_text()
            for phrase in ("geometric assertions plus photometrics where available",
                           "measurement regions reference the same constants as the scene",
                           "quantity-to-layout conversions clamp to container dimensions"):
                with self.subTest(skill=name, phrase=phrase):
                    self.assertIn(phrase, workflow)
        self.assertIn("a silent no-op or truncated patch is a failed edit", quality)

    def test_merged_caller_review_and_realization_audit_are_locked(self):
        rsd = (CORE / "references/tdd-team/recursive-scene-design.md").read_text()
        guide = (CORE / "references/tdd-team/design-review.md").read_text()
        team = (CORE / "tdd-team.md").read_text()
        for phrase in ("Photometric checks prove presence, not correctness",
                       "Without a usable visual channel these assertions replace silhouette judgment",
                       "A declared budget quantity must name its realization",
                       "the caller audits that every planned family maps to exactly one realization"):
            with self.subTest(rsd=phrase):
                self.assertIn(phrase, rsd)
        for phrase in ("Document any resolution fallback forced by a software rasterizer",
                       "one slow frame must not cost a session"):
            with self.subTest(design_review=phrase):
                self.assertIn(phrase, guide)
        for phrase in ("photometric targets alone do not verify them",
                       "Missing structural fidelity observations leave a depicted-scene review open"):
            with self.subTest(tdd_team=phrase):
                self.assertIn(phrase, team)

    def test_task_tiers_are_locked(self):
        team = (CORE / "tdd-team.md").read_text()
        for phrase in ("## Task tiers", "When in doubt, choose the higher tier",
                       "Escalation triggers", "--scope task", "Retrospective hook"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, team)
        autonomous = (CORE / "autonomous-team.md").read_text()
        self.assertIn("task tiers", autonomous)

    def test_inlined_directives_are_not_listed_for_rereading(self):
        renderer = ROOT / ".ai-suite/layer1-abstraction/runtime/rendering.sh"
        with tempfile.TemporaryDirectory() as tmp:
            rules = Path(tmp) / "layer3-registry/directives"
            rules.mkdir(parents=True)
            for name in ("agent-directives.md", "primary-rule.md",
                         "production-safety.md", "other.md"):
                (rules / name).touch()
            command = """
source "$1"
PATH=/nonexistent
_render_codex_directive_references "$2" "home folder"
"""
            result = subprocess.run(["bash", "-c", command, "test", renderer, tmp],
                                    check=True, capture_output=True, text=True, timeout=5)
            self.assertIn("home folder/directives/other.md", result.stdout)
            for inlined in ("agent-directives", "primary-rule", "production-safety"):
                self.assertNotIn(f"home folder/directives/{inlined}.md", result.stdout)
            self.assertIn("do not re-read", result.stdout)
            self.assertIn("Read each additional applicable directive once", result.stdout)
            self.assertEqual(result.stderr, "")

    def test_execution_cost_maps_references_by_phase(self):
        text = (CORE / "tdd-team.md").read_text()
        self.assertIn("Load references by phase", text)
        self.assertIn("Do not pre-load the chain", text)

    def test_evidence_tier_and_flow_consolidations_are_locked(self):
        guide = (CORE / "references/tdd-team/design-review.md").read_text()
        for phrase in ("Evidence tier", "Default to the full tier"):
            with self.subTest(guide=phrase):
                self.assertIn(phrase, guide)
        tier_rule = "Visual evidence follows the Render evidence tier rule"
        for name in ("tdd-team", "autonomous-team"):
            with self.subTest(skill=name):
                self.assertIn(tier_rule, (CORE / (name + ".md")).read_text())
        team = (CORE / "tdd-team.md").read_text()
        self.assertIn("the single task record of review.json plus the acceptance checklist", team)
        self.assertIn("inside the domain walkthrough, not as a separate pass", team)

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

    def test_scene_callers_require_treatments_and_render_review(self):
        for name in ("tdd-team.md", "autonomous-team.md"):
            with self.subTest(name=name):
                workflow = (CORE / name).read_text()
                self.assertIn("--require-scene", workflow)
                self.assertIn("--require-prototypes", workflow)
                self.assertIn("--scope rsd", workflow)
                self.assertIn("visual_targets", workflow)
                self.assertIn("caller capture review", workflow)
                self.assertIn("verify behavior independently", workflow)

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
