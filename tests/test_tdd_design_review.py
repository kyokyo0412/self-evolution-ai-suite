"""Verify the installed design-review CLI contract and executable-line coverage."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import trace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / ".ai-suite/layer3-registry/core/scripts/tdd-team/check_design.py"
UI = ("hierarchy", "responsive", "keyboard", "primary-flow", "recovery",
      "visual-direction", "visual-refinement", "art-direction", "aesthetic-review",
      "aesthetic-rubric", "independent-review", "refinement-loop")
SENSORY = ("art-direction", "aesthetic-review")
ART_ROLE = "Art Director & Sensory Experience Designer"
WORKFLOW = ("primary-flow", "recovery")
ARCHITECTURE = ("state-owner", "failure-boundary", "compatibility")


def observed(status="PASS", evidence="Preview preserved the edited fields after retry."):
    return {"status": status, "evidence": evidence}


def report_for(keys):
    checks = {key: observed() for key in keys}
    if "visual-direction" in checks:
        checks["visual-direction"].update({
            "concept": "Quiet editorial direction for the field service workflow.",
            "basis": "Existing product typography and supplied work-order reference.",
        })
    if "visual-refinement" in checks:
        checks["visual-refinement"].update({
            "before_render": "artifacts/dispatch-before.png",
            "after_render": "artifacts/dispatch-after.png",
            "viewport": "390x844 and 1440x900",
            "weakness": "The service window was visually lost among metadata.",
            "revision": "Moved the service window beside the job heading and reduced metadata contrast.",
            "observed_improvement": "The service window is now the second element noticed after the job title.",
        })
    if "art-direction" in checks:
        checks["art-direction"].update({
            "design_role": ART_ROLE,
            "designer_participation": "The art director shaped the brief and reviewed the first sound mix.",
            "concept": "Warm, spacious sound for a calm onboarding experience.",
            "basis": "Product audience needs clear and unhurried spoken guidance.",
            "medium": "Audio and interface motion",
        })
    if "aesthetic-rubric" in checks:
        checks["aesthetic-rubric"] = observed(
            evidence="The final render was re-inspected against every rubric dimension.")
        checks["aesthetic-rubric"].update({
            "rubric": {
                "hierarchy": "The job title reads first; urgency is the second element.",
                "contrast": "Body text exceeds 4.5:1 contrast against its surface.",
                "spacing_alignment": "Cards share a 4pt grid aligned to the title column.",
                "typography": "Two type scales only; labels use the product medium weight.",
                "brand_consistency": "Colors and radii match the dispatch design system.",
                "primary_action_clarity": "The primary action is the only filled button.",
            },
            "final_inspection": "artifacts/dispatch-after.png",
            "visual_metrics": "metrics-report.json",
        })
    if "refinement-loop" in checks:
        checks["refinement-loop"] = observed(
            evidence="Two refinement rounds were recorded and re-inspected.")
        checks["refinement-loop"].update({"iteration_log": "iteration-log.json"})
    if "independent-review" in checks:
        checks["independent-review"] = observed(
            evidence="A fresh-context reviewer approved the final render against the brief.")
        checks["independent-review"].update({
            "reviewer_role": "Independent Reviewer (fresh context)",
            "reviewer_mode": "AI perspective",
            "verdict": "approve",
            "notes": "Hierarchy, contrast, spacing, typography, brand, and primary action read cleanly.",
            "producer_family": "gpt",
            "reviewer_family": "claude",
            "brief": "brief.md",
            "artifact": "artifacts/dispatch-after.png",
        })
    if "aesthetic-review" in checks:
        checks["aesthetic-review"].update({
            "reviewer_role": ART_ROLE,
            "reviewer_identity": "Codex (AI perspective)",
            "reviewer_mode": "AI perspective",
            "artifact": "artifacts/onboarding-mix.wav",
            "critique": "The transition chime masked the final syllable of the instruction.",
            "revision": "Lowered the chime and delayed it until speech ended.",
            "result": "The full instruction is clear and the transition still feels gentle.",
        })
    return {"checks": checks}


class DesignReviewTests(unittest.TestCase):
    def invoke(self, tracer, report, scopes, expected, extra_args=None):
        args = [str(HELPER), str(report)]
        for scope in scopes:
            args.extend(["--scope", scope])
        if extra_args:
            args.extend(extra_args)
        with patch.object(sys, "argv", args), redirect_stdout(StringIO()) as output:
            with self.assertRaises(SystemExit) as result:
                tracer.runfunc(runpy.run_path, str(HELPER), run_name="__main__")
        document = json.loads(output.getvalue())
        self.assertEqual(document["status"], expected, document)
        self.assertEqual(result.exception.code == 0, expected == "PASS", document)

    def test_required_checks_and_input_validation(self):
        self.assertTrue(HELPER.is_file(), "design review CLI must be available")
        tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as directory:
            report = Path(directory) / "design observations.json"
            artifacts = Path(directory) / "artifacts"
            artifacts.mkdir()
            for name in ("dispatch-before.png", "dispatch-after.png", "onboarding-mix.wav"):
                (artifacts / name).write_bytes(b"fixture")
            (Path(directory) / "brief.md").write_text("# Brief\n", encoding="utf-8")
            (Path(directory) / "metrics-report.json").write_text(
                json.dumps({"status": "PASS", "metrics": {}}), encoding="utf-8")
            (Path(directory) / "artifacts" / "dispatch-final.png").write_bytes(b"fixture")
            (Path(directory) / "iteration-log.json").write_text(json.dumps({
                "iterations": [
                    {"before": "artifacts/dispatch-before.png",
                     "critique": "The service window was lost among metadata.",
                     "after": "artifacts/dispatch-after.png"},
                    {"before": "artifacts/dispatch-after.png",
                     "critique": "Urgency still competed with the job title.",
                     "after": "artifacts/dispatch-final.png"},
                ]}), encoding="utf-8")
            self.invoke(tracer, report, ["ui"], "BLOCKED")
            self.check_scopes(tracer, report)
            self.check_evidence(tracer, report)
            self.check_visual_evidence(tracer, report)
            self.check_art_evidence(tracer, report)
            self.check_artifact_paths(tracer, report)
            self.check_aesthetic_rubric(tracer, report)
            self.check_independent_review(tracer, report)
            self.check_refinement_loop(tracer, report)
            self.check_reviewer_diversity(tracer, report)
            self.check_reports(tracer, report)
            self.assert_coverage(tracer, directory)

    def check_scopes(self, tracer, report):
        for scopes, keys, expected in [
            (["ui"], UI, "PASS"),
            (["workflow"], WORKFLOW, "PASS"),
            (["architecture"], ARCHITECTURE, "PASS"),
            (["sensory"], SENSORY, "PASS"),
            (["sensory"], ("art-direction",), "BLOCKED"),
            (["ui", "workflow", "architecture", "ui"], UI + ARCHITECTURE, "PASS"),
            (["ui"], ARCHITECTURE, "BLOCKED"),
            (["ui", "architecture"], UI, "BLOCKED"),
            (["ui"], tuple(key for key in UI if key not in {
                "visual-direction", "visual-refinement"
            }), "BLOCKED"),
            (["ui"], tuple(key for key in UI if key != "recovery") + ("unrelated",), "BLOCKED"),
        ]:
            with self.subTest(scopes=scopes, keys=keys):
                report.write_text(json.dumps(report_for(keys)), encoding="utf-8")
                self.invoke(tracer, report, scopes, expected)

    def check_evidence(self, tracer, report):
        for row, status in [
            (observed("BLOCKED"), "BLOCKED"),
            (observed("NOT_RUN"), "BLOCKED"),
            (observed("FAIL"), "FAIL"),
            (observed("invalid"), "BLOCKED"),
            (observed(status=[]), "BLOCKED"),
            (observed(evidence=""), "BLOCKED"),
            (observed(evidence="  "), "BLOCKED"),
            (observed(evidence="TODO"), "BLOCKED"),
            (observed(evidence="pass"), "BLOCKED"),
            (observed(evidence="n/a"), "BLOCKED"),
            (observed(evidence=" n/A "), "BLOCKED"),
            (observed(evidence=41), "BLOCKED"),
            ({"status": "PASS"}, "BLOCKED"),
            ("looks good", "BLOCKED"),
        ]:
            with self.subTest(row=row):
                document = report_for(WORKFLOW) if status != "FAIL" else report_for(())
                document["checks"]["primary-flow"] = row
                report.write_text(json.dumps(document), encoding="utf-8")
                self.invoke(tracer, report, ["workflow"], status)

    def check_visual_evidence(self, tracer, report):
        fields = {
            "visual-direction": ("concept", "basis"),
            "visual-refinement": (
                "before_render", "after_render", "viewport", "weakness",
                "revision", "observed_improvement",
            ),
        }
        for check, required in fields.items():
            for field in required:
                for value in (None, "TODO"):
                    with self.subTest(check=check, field=field, value=value):
                        document = report_for(UI)
                        if value is None:
                            document["checks"][check].pop(field)
                        else:
                            document["checks"][check][field] = value
                        report.write_text(json.dumps(document), encoding="utf-8")
                        self.invoke(tracer, report, ["ui"], "BLOCKED")

        failed = report_for(UI)
        failed["checks"]["visual-refinement"] = observed("FAIL", "The preview still clips the primary action.")
        report.write_text(json.dumps(failed), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "FAIL")

    def check_art_evidence(self, tracer, report):
        fields = {
            "art-direction": (
                "design_role", "designer_participation", "concept", "basis", "medium",
            ),
            "aesthetic-review": (
                "reviewer_role", "reviewer_identity", "reviewer_mode", "artifact",
                "critique", "revision", "result",
            ),
        }
        for check, required in fields.items():
            for field in required:
                for value in (None, "TODO"):
                    with self.subTest(check=check, field=field, value=value):
                        document = report_for(SENSORY)
                        if value is None:
                            document["checks"][check].pop(field)
                        else:
                            document["checks"][check][field] = value
                        report.write_text(json.dumps(document), encoding="utf-8")
                        self.invoke(tracer, report, ["sensory"], "BLOCKED")

        for check, field, value in (
            ("art-direction", "design_role", "UI designer"),
            ("aesthetic-review", "reviewer_role", "Frontend engineer"),
            ("aesthetic-review", "reviewer_mode", "unverified human review"),
        ):
            with self.subTest(check=check, field=field, value=value):
                document = report_for(SENSORY)
                document["checks"][check][field] = value
                report.write_text(json.dumps(document), encoding="utf-8")
                self.invoke(tracer, report, ["sensory"], "BLOCKED")

    def check_artifact_paths(self, tracer, report):
        missing_render = report_for(UI)
        missing_render["checks"]["visual-refinement"]["before_render"] = "artifacts/missing.png"
        report.write_text(json.dumps(missing_render), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        missing_artifact = report_for(SENSORY)
        missing_artifact["checks"]["aesthetic-review"]["artifact"] = "artifacts/missing.wav"
        report.write_text(json.dumps(missing_artifact), encoding="utf-8")
        self.invoke(tracer, report, ["sensory"], "BLOCKED")

        absolute = report_for(SENSORY)
        absolute["checks"]["aesthetic-review"]["artifact"] = str(
            report.parent / "artifacts" / "onboarding-mix.wav")
        report.write_text(json.dumps(absolute), encoding="utf-8")
        self.invoke(tracer, report, ["sensory"], "PASS")

    def check_aesthetic_rubric(self, tracer, report):
        missing_row = report_for(UI)
        missing_row["checks"].pop("aesthetic-rubric")
        report.write_text(json.dumps(missing_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        not_object = report_for(UI)
        not_object["checks"]["aesthetic-rubric"]["rubric"] = "looks polished"
        report.write_text(json.dumps(not_object), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        mutations = (
            ("placeholder verdict", lambda row: row["rubric"].update({"hierarchy": "TODO"})),
            ("missing dimension", lambda row: row["rubric"].pop("typography")),
            ("missing inspection field", lambda row: row.pop("final_inspection")),
            ("absent inspection file",
             lambda row: row.update({"final_inspection": "artifacts/absent-render.png"})),
        )
        for label, mutate in mutations:
            with self.subTest(case=label):
                document = report_for(UI)
                mutate(document["checks"]["aesthetic-rubric"])
                report.write_text(json.dumps(document), encoding="utf-8")
                self.invoke(tracer, report, ["ui"], "BLOCKED")

        missing_field = report_for(UI)
        missing_field["checks"]["aesthetic-rubric"].pop("visual_metrics")
        report.write_text(json.dumps(missing_field), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        absent_report = report_for(UI)
        absent_report["checks"]["aesthetic-rubric"]["visual_metrics"] = "absent-metrics.json"
        report.write_text(json.dumps(absent_report), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        broken = report.parent / "broken-metrics.json"
        broken.write_text("not json", encoding="utf-8")
        broken_report = report_for(UI)
        broken_report["checks"]["aesthetic-rubric"]["visual_metrics"] = "broken-metrics.json"
        report.write_text(json.dumps(broken_report), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        failing = report.parent / "failed-metrics.json"
        failing.write_text(json.dumps({"status": "FAIL"}), encoding="utf-8")
        failing_report = report_for(UI)
        failing_report["checks"]["aesthetic-rubric"]["visual_metrics"] = "failed-metrics.json"
        report.write_text(json.dumps(failing_report), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        extra = report_for(UI)
        extra["checks"]["aesthetic-rubric"]["rubric"]["motion_comfort"] = (
            "No motion exceeds 200ms transitions.")
        extra["checks"]["aesthetic-rubric"]["final_inspection"] = str(
            report.parent / "artifacts" / "dispatch-after.png")
        report.write_text(json.dumps(extra), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "PASS")

        report.write_text(json.dumps(report_for(SENSORY)), encoding="utf-8")
        self.invoke(tracer, report, ["sensory"], "PASS")

    def check_independent_review(self, tracer, report):
        missing_row = report_for(UI)
        missing_row["checks"].pop("independent-review")
        report.write_text(json.dumps(missing_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        mutations = (
            ("wrong role", lambda row: row.update({"reviewer_role": "Frontend engineer"})),
            ("invalid mode", lambda row: row.update({"reviewer_mode": "peer review"})),
            ("missing verdict", lambda row: row.pop("verdict")),
            ("unknown verdict", lambda row: row.update({"verdict": "maybe"})),
            ("placeholder notes", lambda row: row.update({"notes": "TODO"})),
            ("missing brief field", lambda row: row.pop("brief")),
            ("absent brief file", lambda row: row.update({"brief": "absent-brief.md"})),
            ("absent artifact file", lambda row: row.update({"artifact": "artifacts/absent.png"})),
        )
        for label, mutate in mutations:
            with self.subTest(case=label):
                document = report_for(UI)
                mutate(document["checks"]["independent-review"])
                report.write_text(json.dumps(document), encoding="utf-8")
                self.invoke(tracer, report, ["ui"], "BLOCKED")

        rejected_pass = report_for(UI)
        rejected_pass["checks"]["independent-review"]["verdict"] = "reject"
        report.write_text(json.dumps(rejected_pass), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "FAIL")

        rejected_fail = report_for(UI)
        rejected_fail["checks"]["independent-review"].update(
            {"verdict": "reject", "status": "FAIL"})
        report.write_text(json.dumps(rejected_fail), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "FAIL")

        absolute = report_for(UI)
        absolute["checks"]["independent-review"]["brief"] = str(report.parent / "brief.md")
        report.write_text(json.dumps(absolute), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "PASS")

        report.write_text(json.dumps(report_for(SENSORY)), encoding="utf-8")
        self.invoke(tracer, report, ["sensory"], "PASS")

    def check_refinement_loop(self, tracer, report):
        missing_row = report_for(UI)
        missing_row["checks"].pop("refinement-loop")
        report.write_text(json.dumps(missing_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        no_field = report_for(UI)
        no_field["checks"]["refinement-loop"].pop("iteration_log")
        report.write_text(json.dumps(no_field), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        absent = report_for(UI)
        absent["checks"]["refinement-loop"]["iteration_log"] = "absent-log.json"
        report.write_text(json.dumps(absent), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        broken = report.parent / "broken-log.json"
        broken.write_text("not json", encoding="utf-8")
        broken_row = report_for(UI)
        broken_row["checks"]["refinement-loop"]["iteration_log"] = "broken-log.json"
        report.write_text(json.dumps(broken_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        shallow = report.parent / "shallow-log.json"
        shallow.write_text(json.dumps({"iterations": [
            {"before": "artifacts/dispatch-before.png",
             "critique": "The service window was lost among metadata.",
             "after": "artifacts/dispatch-after.png"}]}), encoding="utf-8")
        shallow_row = report_for(UI)
        shallow_row["checks"]["refinement-loop"]["iteration_log"] = "shallow-log.json"
        report.write_text(json.dumps(shallow_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")
        self.invoke(tracer, report, ["ui"], "PASS",
                    extra_args=["--min-iterations", "1"])

        weak = report.parent / "weak-log.json"
        weak.write_text(json.dumps({"iterations": [
            {"before": "artifacts/dispatch-before.png", "critique": "TODO",
             "after": "artifacts/dispatch-after.png"},
            {"before": "artifacts/dispatch-after.png",
             "critique": "Urgency still competed with the job title.",
             "after": "artifacts/dispatch-final.png"}]}), encoding="utf-8")
        weak_row = report_for(UI)
        weak_row["checks"]["refinement-loop"]["iteration_log"] = "weak-log.json"
        report.write_text(json.dumps(weak_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        gap = report.parent / "gap-log.json"
        gap.write_text(json.dumps({"iterations": [
            {"before": "artifacts/absent-before.png",
             "critique": "The service window was lost among metadata.",
             "after": "artifacts/dispatch-after.png"},
            {"before": "artifacts/dispatch-after.png",
             "critique": "Urgency still competed with the job title.",
             "after": "artifacts/dispatch-final.png"}]}), encoding="utf-8")
        gap_row = report_for(UI)
        gap_row["checks"]["refinement-loop"]["iteration_log"] = "gap-log.json"
        report.write_text(json.dumps(gap_row), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        for name, payload in (
            ("badshape-log.json", {"iterations": "two rounds"}),
            ("nonobject-log.json", {"iterations": ["one", "two"]}),
            ("list-log.json", []),
        ):
            log_file = report.parent / name
            log_file.write_text(json.dumps(payload), encoding="utf-8")
            row = report_for(UI)
            row["checks"]["refinement-loop"]["iteration_log"] = name
            report.write_text(json.dumps(row), encoding="utf-8")
            self.invoke(tracer, report, ["ui"], "BLOCKED")

    def check_reviewer_diversity(self, tracer, report):
        same_family = report_for(UI)
        same_family["checks"]["independent-review"]["reviewer_family"] = "gpt"
        report.write_text(json.dumps(same_family), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        waived = report_for(UI)
        waived["checks"]["independent-review"].update(
            {"reviewer_family": "gpt",
             "waiver_reason": "Only one model family is available in this environment."})
        report.write_text(json.dumps(waived), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "PASS")

        weak_waiver = report_for(UI)
        weak_waiver["checks"]["independent-review"].update(
            {"reviewer_family": "gpt", "waiver_reason": "TODO"})
        report.write_text(json.dumps(weak_waiver), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

        human = report_for(UI)
        human["checks"]["independent-review"].update(
            {"reviewer_mode": "human", "reviewer_family": "gpt"})
        report.write_text(json.dumps(human), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "PASS")

        missing_family = report_for(UI)
        missing_family["checks"]["independent-review"].pop("producer_family")
        report.write_text(json.dumps(missing_family), encoding="utf-8")
        self.invoke(tracer, report, ["ui"], "BLOCKED")

    def check_reports(self, tracer, report):
        duplicated = ('{"checks":{"primary-flow":{"status":"PASS","status":"FAIL",'
                      '"evidence":"The save button was disabled."}}}')
        for raw in ("{", duplicated, "[]", "{}", '{"checks":[]}', '{"checks":null}'):
            with self.subTest(report=raw):
                report.write_text(raw, encoding="utf-8")
                self.invoke(tracer, report, ["ui"], "BLOCKED")

    def assert_coverage(self, tracer, directory):
        hits = {key: count for key, count in tracer.results().counts.items() if key[0] == str(HELPER)}
        self.assertTrue(hits, "the helper must execute under the tracer")
        trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=directory)
        listing, = Path(directory).glob("*.cover")
        lines = listing.read_text(encoding="utf-8").splitlines()
        covered = sum(bool(re.match(r"^\s*\d+:", line)) for line in lines)
        missing = [number for number, line in enumerate(lines, 1) if line.startswith(">>>>>>")]
        total = covered + len(missing)
        print(f"Design review executable lines: {covered}/{total} ({100 * covered / total:.2f}%)")
        self.assertGreater(100 * covered, 95 * total, f"uncovered executable lines: {missing}")

    def test_external_process(self):
        with TemporaryDirectory() as directory:
            report = Path(directory) / "design observations.json"
            report.write_text(json.dumps(report_for(WORKFLOW)), encoding="utf-8")
            result = subprocess.run([sys.executable, str(HELPER), str(report), "--scope", "workflow"],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
