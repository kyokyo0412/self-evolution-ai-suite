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
      "visual-direction", "visual-refinement", "art-direction", "aesthetic-review")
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
            "alternative": "Use a short percussive cue to punctuate each step.",
            "selection_reason": "A soft cue at completion gives speech more room between steps.",
        })
    if "aesthetic-review" in checks:
        checks["aesthetic-review"].update({
            "reviewer_role": ART_ROLE,
            "reviewer_identity": "Codex (AI perspective)",
            "reviewer_mode": "AI perspective",
            "artifact": "artifacts/onboarding-mix.wav and onboarding-preview.png",
            "before_artifact": "artifacts/onboarding-before.wav and onboarding-before.png",
            "review_context": "Onboarding completion on a laptop with its built-in speakers.",
            "critique": "The transition chime masked the final syllable of the instruction.",
            "revision": "Lowered the chime and delayed it until speech ended.",
            "result": "The full instruction is clear and the transition still feels gentle.",
        })
    if "task-record" in checks:
        checks["task-record"].update({
            "change": "Fix the retry path that wrote a duplicate saved-order row.",
            "defect_evidence": "The new regression test fails with two rows written before the fix.",
            "verification": "Affected checks pass and the save entry point was replayed after retry.",
            "limits": "Persistent storage unverified; the disposable store stands in.",
            "tier": "T1 - known root cause with a natural regression test; no escalation trigger applies.",
        })
    return {"checks": checks}


class DesignReviewTests(unittest.TestCase):
    def invoke(self, tracer, report, scopes, expected):
        args = [str(HELPER), str(report)]
        for scope in scopes:
            args.extend(["--scope", scope])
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
            self.invoke(tracer, report, ["ui"], "BLOCKED")
            self.check_scopes(tracer, report)
            self.check_task_scope(tracer, report)
            self.check_phase_gates(tracer, report)
            self.check_interactive_scene(tracer, report)
            self.check_scene_plan(tracer, report)
            self.check_evidence(tracer, report)
            self.check_visual_evidence(tracer, report)
            self.check_art_evidence(tracer, report)
            self.check_external_resources(tracer, report)
            self.check_comparative_review(tracer, report)
            self.check_reports(tracer, report)
            self.check_scene_evidence(tracer, report)
            self.assert_coverage(tracer, directory)

    def check_scene_evidence(self, tracer, report):
        brief = report.with_name("art_brief.json")
        goal = dict(expected="Left third", metric="center_x", min=0.2, max=0.4)
        spec = dict(size=[400, 300], children=1, scene={"sun": "subject"},
                    prototypes={"star": {"owner": "sun"}}, moving_view=False,
                    visual_targets={"sun": goal, "star": "Broken rim"})
        brief.write_text(json.dumps(spec))
        data = report_for(SENSORY)
        def run(status, scopes=("sensory",)):
            report.write_text(json.dumps(data))
            self.invoke(tracer, report, scopes, status)
        run("BLOCKED")
        plan = report.with_name("art_plan.jsonl")
        nodes = [
            dict(id="sky", parent=None, size=spec["size"], focus="Corona", focus_id="sun",
                 light="Emissive core", palette="Gold and ink", composition="Left third",
                 foreground="Dust", middle="Sun", distance="Stars"),
            dict(id="sun", parent="sky", detail_id="disk", silhouette="Circle",
                 construction="Shells", material="Plasma", contact="Glow on dust",
                 prototypes={"star": [
                     dict(part="sun", intent="Gold core", size=[80, 80],
                          features={"disk": "Mottled", "corona": "Fading rim"}),
                     dict(part="filament", intent="Fine bright arc", size=[8, 20])]}),
            dict(id="disk", parent="sun", detail_id="spot"),
            dict(id="spot", parent="disk", detail_id="edge"),
            dict(id="edge", parent="spot")]
        for node in nodes:
            node.setdefault("size", [40, 40])
            node.update(role=node["id"], purpose="solar detail", intent=node["id"])
        nodes.append(dict(critique="Centered disk", revision="Shift left", rationale="Open orbit space"))
        plan.write_text("".join(json.dumps(node) + "\n" for node in nodes))
        checker = HELPER.with_name("check_scene_tree.py")
        checked = subprocess.run([sys.executable, str(checker), str(plan), "--art-brief", str(brief),
                                  "--require-scene", "--require-prototypes"], capture_output=True, timeout=10)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        import struct
        import zlib
        def chunk(kind, content):
            return (struct.pack(">I", len(content)) + kind + content +
                    struct.pack(">I", zlib.crc32(kind + content)))
        def png(name, tone, width=4):
            raw = (b"\0" + bytes([tone]) * width) * 4
            report.with_name(name).write_bytes(
                b"\x89PNG\r\n\x1a\n" +
                chunk(b"IHDR", struct.pack(">IIBBBBB", width, 4, 8, 0, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
        data["checks"]["aesthetic-review"].update(before_artifact="first.png", artifact="last.png")
        sun = dict(implementation="camera.py:18", observed="Left third", metric="center_x",
                   value=0.3, crop=[0, 0, 4, 4], evidence="Projected center in frozen frame")
        star = dict(implementation="star.frag:21", observed="Broken rim", crop=[0, 0, 2, 3],
                    evidence="Dark breaks visible on upper edge")
        data["visual_results"] = dict(sun=sun, star=star)
        run("BLOCKED")
        data["grayscale"] = "Inner tracks remain brighter than the outer arcs"
        run("BLOCKED")
        data["directions"] = ["first.png", "alt.png"]
        run("BLOCKED")
        png("first.png", 20)
        png("alt.png", 50)
        png("last.png", 20)
        run("BLOCKED")
        png("last.png", 90, 5)
        run("BLOCKED")
        png("last.png", 90)
        run("PASS", ("sensory", "rsd"))
        data["checks"].update({k: v for k, v in report_for(UI)["checks"].items() if k not in SENSORY})
        run("BLOCKED", ("ui", "rsd"))
        data["checks"]["visual-refinement"].update(before_render="first.png", after_render="last.png")
        run("PASS", ("ui", "rsd"))
        spec["moving_view"] = True
        brief.write_text(json.dumps(spec))
        run("BLOCKED")
        data.update(second_view="side.png", view_observation="Rim stays attached after orbit")
        png("side.png", 100)
        run("PASS")
        for row, key, value, status in [
                (sun, "value", 0.5, "FAIL"), (sun, "metric", "radius", "BLOCKED"),
                (star, "observed", "Solid rim", "FAIL"), (star, "evidence", "", "BLOCKED"),
                (star, "crop", [0, 0, 4, 4], "BLOCKED"), (star, "crop", [0, 0, 2, 5], "BLOCKED")]:
            old = row[key]
            row[key] = value
            run(status)
            row[key] = old
        report.with_name("last.png").write_bytes(b"not an image")
        run("BLOCKED")
        del spec["visual_targets"]["star"]
        brief.write_text(json.dumps(spec))
        run("BLOCKED")

    def check_phase_gates(self, tracer, report):
        rows = {
            "requirements": dict(goal="Reserve available units", constraints="Respect holds",
                                 risk="Concurrent orders", acceptance="Only one order succeeds"),
            "domain": dict(source="Inventory contract section 2", rule="Subtract holds",
                           standards="Internal stock policy applies", counterexample="Five held, reject one"),
            "design": dict(owner="Stock ledger", flow="Order calls reserve", recovery="Roll back",
                           decision="Atomic update prevents oversell", review="Reject stale count reads"),
        }
        data = {"checks": {key: dict(observed(), **fields) for key, fields in rows.items()}}
        plan = report.with_name("scene_plan.json")
        plan.write_text('{"zoom":"Inspect item"}')
        try:
            for phase in ("requirements", "design"):
                report.write_text(json.dumps(data))
                self.invoke(tracer, report, [phase], "PASS")
            self.invoke(tracer, report, ["design", "sensory"], "BLOCKED")
            for status in ("NOT_APPLICABLE", "NOT_RUN", "BLOCKED", "FAIL"):
                data["checks"]["domain"]["status"] = status
                report.write_text(json.dumps(data))
                self.invoke(tracer, report, ["design"], "FAIL" if status == "FAIL" else "BLOCKED")
            data["checks"]["domain"]["status"] = "PASS"
            for name, fields in rows.items():
                row = data["checks"][name]
                for field, value in fields.items():
                    row[field] = "NOT_APPLICABLE"
                    report.write_text(json.dumps(data))
                    self.invoke(tracer, report, ["design"], "BLOCKED")
                    row[field] = value
            plan.write_text('{"zoom":{"expected":"Close","metric":"distance","min":2,"max":1}}')
            report.write_text(json.dumps(data))
            self.invoke(tracer, report, ["design"], "BLOCKED")
            plan.write_text('{"zoom":"Inspect item"}')
            del data["checks"]["domain"]
            report.write_text(json.dumps(data))
            self.invoke(tracer, report, ["requirements"], "BLOCKED")
            self.invoke(tracer, report, ["design"], "BLOCKED")
        finally:
            plan.unlink()

    def check_interactive_scene(self, tracer, report):
        data = report_for(SENSORY)
        checks = data["checks"]

        def verify(expected, scopes=("sensory", "interactive")):
            report.write_text(json.dumps(data))
            self.invoke(tracer, report, scopes, expected)

        verify("PASS", ("sensory",))
        verify("BLOCKED")
        checks.update(report_for(WORKFLOW)["checks"])
        verify("BLOCKED")
        row = checks["control-response"] = observed(evidence="ride.spec recorded wheel angles")
        verify("BLOCKED")
        row.update(action="Press Pause during the ride", expected="Wheel stops",
                   observed="Wheel keeps spinning", recovery="Resume restarts pedaling")
        row["status"] = "FAIL"
        verify("FAIL")
        row.update(status="PASS", observed="Wheel angle stayed fixed over ten frames")
        verify("BLOCKED")  # A summary alone cannot certify every planned control.
        del checks["recovery"]
        verify("BLOCKED")

    def check_scene_plan(self, tracer, report):
        plan = report.with_name("scene_plan.json")
        data = report_for(SENSORY)
        checks = data["checks"]

        def verify(expected, scope="sensory"):
            report.write_text(json.dumps(data))
            self.invoke(tracer, report, [scope], expected)

        plan.write_text('{"pause":"Wheel stops","resume":"Wheel turns"}')
        verify("BLOCKED")
        checks.update(report_for(WORKFLOW)["checks"])
        row = checks["control-response"] = observed(evidence="ride.spec build 12")
        row.update(action="Pause", expected="Wheel stops", observed="Angle held",
                   recovery="Resume restores motion")
        verify("BLOCKED")
        data["controls"] = {"pause": dict(row, observed="Wheel stops", no_input="Wheel turns")}
        verify("BLOCKED")
        resume = data["controls"]["resume"] = dict(row, action="Resume")
        verify("BLOCKED")
        resume.update(expected="Wheel turns", observed="Angle advanced", status="FAIL")
        verify("FAIL")
        resume.update(status="PASS", observed="Wheel stops", no_input="Wheel stops")
        verify("FAIL")
        del resume["no_input"]
        resume.update(observed="Wheel turns")
        verify("BLOCKED")
        resume.update(no_input="Wheel turns")
        verify("FAIL")
        resume.update(no_input="Wheel stops")
        verify("PASS")
        verify("BLOCKED", "workflow")
        plan.write_text('{"orbit":"Side view"}')
        data["controls"] = {"orbit": dict(row, action="Drag right", expected="Side view",
                                          observed="Azimuth changed, still overhead")}
        verify("FAIL")
        axis = {"expected": "Side view", "metric": "elevation_deg", "min": -5, "max": 5}
        plan.write_text(json.dumps({"yaw": "Turned", "pitch": axis}))
        pitch = dict(row, action="Drag vertically", expected="Side view", observed="Side view",
                     metric="elevation_deg", value=75, no_input=75)
        data["controls"] = {"yaw": dict(row, action="Drag right", expected="Turned",
                                        observed="Turned", no_input="Front")}
        verify("BLOCKED")
        data["controls"]["pitch"] = pitch
        verify("FAIL")  # Locked elevation despite a claimed side view.
        pitch.update(value=5, no_input=0)
        verify("FAIL")
        pitch.update(no_input=75)
        verify("PASS")
        pitch.update(value=-5)
        report.write_text(json.dumps(data))
        self.invoke(tracer, report, ["interactive", "sensory"], "PASS")
        for change in (dict(value=True), dict(value=float("nan")), dict(metric="yaw"),
                       dict(no_input=None)):
            data["controls"]["pitch"] = dict(pitch, **change)
            verify("BLOCKED")
        data["controls"]["pitch"] = pitch
        for bad in (dict(min=6), dict(max=None), dict(metric=""), dict(expected="")):
            plan.write_text(json.dumps({"yaw": "Turned", "pitch": dict(axis, **bad)}))
            verify("BLOCKED")
        for invalid in ("null", "{}", "[]", '{"pause":"TODO"}', '{"":"Wheel stops"}'):
            plan.write_text(invalid)
            verify("BLOCKED")
        plan.unlink()
        verify("BLOCKED")
        del data["controls"]
        row["status"] = "FAIL"
        verify("FAIL")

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
            (["task"], ("task-record",), "PASS"),
            (["task"], ("design",), "BLOCKED"),
        ]:
            with self.subTest(scopes=scopes, keys=keys):
                report.write_text(json.dumps(report_for(keys)), encoding="utf-8")
                self.invoke(tracer, report, scopes, expected)

    def check_task_scope(self, tracer, report):
        report.write_text(json.dumps({"checks": {"task-record": observed()}}), encoding="utf-8")
        self.invoke(tracer, report, ["task"], "BLOCKED")
        document = json.loads(report.read_text())
        document["checks"]["task-record"]["tier"] = "todo"
        report.write_text(json.dumps(document), encoding="utf-8")
        self.invoke(tracer, report, ["task"], "BLOCKED")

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

    def check_comparative_review(self, tracer, report):
        for scope, keys in (("ui", UI), ("sensory", SENSORY)):
            for check, field, value in (
                ("art-direction", "alternative", None),
                ("art-direction", "selection_reason", "TODO"),
                ("aesthetic-review", "before_artifact", None),
                ("aesthetic-review", "review_context", "TBD"),
                ("aesthetic-review", "before_artifact",
                 "  artifacts/onboarding-mix.wav and onboarding-preview.png  "),
            ):
                with self.subTest(scope=scope, field=field, value=value):
                    document = report_for(keys)
                    row = document["checks"][check]
                    if value is None:
                        row.pop(field)
                    else:
                        row[field] = value
                    report.write_text(json.dumps(document), encoding="utf-8")
                    self.invoke(tracer, report, [scope], "BLOCKED")

    def check_external_resources(self, tracer, report):
        source = {
            "name": "Kenney Interface Sounds, confirmation cue",
            "license": "CC0-1.0",
            "license_evidence": "https://kenney.nl/assets/interface-sounds",
            "use": "Short completion cue after spoken guidance ends.",
        }
        apache = {
            "name": "IBM Carbon Motion",
            "license": "Apache-2.0",
            "license_evidence": "https://github.com/carbon-design-system/carbon/blob/main/LICENSE",
            "use": "Entrance easing for the unlocked door indicator.",
        }
        for scope, keys in (("ui", UI), ("sensory", SENSORY)):
            for resources, expected in (
                ([source], "PASS"), ([], "PASS"), (None, "BLOCKED"),
                ([False], "BLOCKED"),
                ([dict(source, license="CC-BY-NC-4.0")], "BLOCKED"),
                ([dict(source, license=[])], "BLOCKED"),
                ([dict(source, license_evidence="TODO")], "BLOCKED"),
                ([apache], "BLOCKED"),
                ([source, dict(apache, notices="licenses/third-party.txt")], "PASS"),
            ):
                with self.subTest(scope=scope, resources=resources):
                    document = report_for(keys)
                    document["checks"]["art-direction"]["external_resources"] = resources
                    report.write_text(json.dumps(document), encoding="utf-8")
                    self.invoke(tracer, report, [scope], expected)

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

    def test_published_example_uses_current_review_schema(self):
        guide = HELPER.parents[2] / "references/tdd-team/design-review.md"
        example = guide.read_text(encoding="utf-8").split("```json\n", 1)[1].split("```", 1)[0]
        with TemporaryDirectory() as directory:
            report = Path(directory) / "example.json"
            report.write_text(example, encoding="utf-8")
            tracer = trace.Trace(count=True, trace=False)
            self.invoke(tracer, report, ["sensory"], "PASS")
            self.invoke(tracer, report, ["ui"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
