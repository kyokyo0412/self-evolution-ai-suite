"""Exercise worked TDD examples against actual test results and import outcomes."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import trace
import unittest


CORE = Path(__file__).resolve().parents[1] / ".ai-suite/layer3-registry/core"


def run_import(variant, batch):
    labels = ["A"]
    items = batch.split(",")
    if variant == "always_reject":
        return "rejected", labels
    if "?" in items:
        if variant == "partial":
            labels.extend(items[:items.index("?")])
        return "rejected", labels
    if variant == "drops_old":
        labels.clear()
    return "accepted", labels + items


class ImportExample(unittest.TestCase):
    def test_example_distinguishes_public_contract_failures(self):
        skill = (CORE / "tdd-team.md").read_text()
        link = re.search(r"\]\((references/[^)]+)#atomic-import-example\)", skill)
        self.assertIsNotNone(link, "the execution steps must lead to the worked example")
        guide = (CORE / link.group(1)).read_text().split("## Atomic import example\n", 1)[1]
        guide = guide.split("\n## ", 1)[0]
        rows = re.findall(r"^\| `([^|]+)` \| (accepted|rejected) \| `([^|]+)` \|$", guide, re.M)
        self.assertTrue(rows, "the example needs executable cases")
        for variant in ("atomic", "partial", "drops_old", "always_reject"):
            with self.subTest(variant=variant):
                accepted = all(run_import(variant, batch) == (status, final.split(","))
                               for batch, status, final in rows)
                self.assertEqual(accepted, variant == "atomic")


class PreservationExample(unittest.TestCase):
    def test_packaged_assertion_detects_side_effects_and_checks_every_caller(self):
        helper = CORE / "assets/tdd-team/preservation.py"
        self.assertTrue(helper.is_file(), "TDD preservation assertion must be available")
        tracer = trace.Trace(count=True, trace=False)
        check = tracer.runfunc(runpy.run_path, str(helper))["assert_preserved_cases"]
        observed = []

        def primary(options, fallback):
            observed.append(("primary", dict(options["saved"])))
            return options["saved"].get("route", fallback)

        def sticky(options, fallback):
            return options["saved"].setdefault("route", fallback)

        def ignores_saved(options, fallback):
            return fallback

        cases = [(({"saved": {}}, "direct"), "direct"),
                 (({"saved": {"route": "relay"}}, "direct"), "relay")]

        def exercise(callers, examples):
            class Consumer(unittest.TestCase):
                def runTest(self):
                    check(self, callers, examples)
            result = unittest.TestResult()
            tracer.runfunc(Consumer().run, result)
            return result

        self.assertTrue(exercise([primary], cases).wasSuccessful())
        observed.clear()
        result = exercise([sticky, primary], cases)
        self.assertEqual(len(result.failures), 1, result.errors)
        self.assertFalse(result.errors)
        self.assertEqual(observed, [("primary", {}), ("primary", {"route": "relay"})])
        self.assertEqual(cases[0][0][0], {"saved": {}})
        result = exercise([primary, ignores_saved], cases)
        self.assertEqual(len(result.failures), 1, result.errors)
        self.assertFalse(result.errors)
        for callers, examples in [([], cases), ([primary], [])]:
            self.assertFalse(exercise(callers, examples).wasSuccessful())
        self.check_helper_coverage(helper, tracer)

    def check_helper_coverage(self, helper, tracer):
        hits = {key: count for key, count in tracer.results().counts.items() if key[0] == str(helper)}
        self.assertTrue(hits, "the packaged helper must run under the tracer")
        with tempfile.TemporaryDirectory() as directory:
            trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=directory)
            listing, = Path(directory).glob("*.cover")
            lines = listing.read_text().splitlines()
        covered = sum(bool(re.match(r"^\s*\d+:", line)) for line in lines)
        missed = [n for n, line in enumerate(lines, 1) if line.startswith(">>>>>>")]
        total = covered + len(missed)
        print(f"Preservation helper executable lines: {covered}/{total} ({100 * covered / total:.2f}%)")
        self.assertGreater(100 * covered, 90 * total, missed)

    def test_preservation_example_detects_a_correct_return_with_a_side_effect(self):
        skill = (CORE / "tdd-team.md").read_text()
        link = re.search(r"\]\((references/[^)]+)#test-an-input-preservation-promise\)", skill)
        self.assertIsNotNone(link)
        guide = (CORE / link.group(1)).read_text().split("## Test an input-preservation promise\n", 1)[1]
        rows = re.findall(r"^\| tags `([A-Z,]+)` \| `([A-Z,]+)` \| `([A-Z,]+)` \|$", guide, re.M)
        self.assertTrue(rows, "the TDD example needs input, return and caller-owned state")
        for mutates in (False, True):
            results = []
            for original, expected, after in rows:
                tags = original.split(",")
                if mutates:
                    tags.sort()
                serialized = ",".join(sorted(tags))
                results.append((serialized, ",".join(tags)) == (expected, after))
            self.assertEqual(all(results), not mutates)


class RegressionSelectionExample(unittest.TestCase):
    def test_documented_verdicts_match_the_selected_case(self):
        skill = (CORE / "tdd-team.md").read_text()
        link = re.search(r"\]\((references/[^)]+)#confirm-the-regression-ran\)", skill)
        self.assertIsNotNone(link, "the workflow should link to its test selection example")
        guide = (CORE / link.group(1)).read_text().split("## Confirm the regression ran\n", 1)[1]
        rows = re.findall(r"^\| `(-k \w+)` \| (\w+) \| (\w+) \|$", guide, re.M)
        scenarios = {(arg, mode): verdict for arg, mode, verdict in rows}
        self.assertEqual(len(scenarios), len(rows), "duplicate example")
        self.assertEqual(set(scenarios), {("-k missing", "fixed"), ("-k other", "fixed"),
                                          ("-k import", "skipped"), ("-k import", "broken"),
                                          ("-k import", "fixed")})
        with tempfile.TemporaryDirectory() as directory:
            for (selector, mode), expected in scenarios.items():
                with self.subTest(selector=selector, mode=mode):
                    variant = "partial" if mode == "broken" else "atomic"
                    Path(directory, "test_store.py").write_text(
                        "import sys\nimport unittest\n"
                        f"sys.path.insert(0, {str(Path(__file__).resolve().parent)!r})\n"
                        "from test_tdd_execution_example import run_import\n"
                        "class Store(unittest.TestCase):\n"
                        f"    @unittest.skipIf({mode == 'skipped'}, 'store unavailable')\n"
                        "    def test_import(self):\n"
                        f"        self.assertEqual(run_import({variant!r}, 'B,?'), ('rejected', ['A']))\n"
                        "    def test_other(self): pass\n")
                    result = subprocess.run([sys.executable, "-m", "unittest", "discover",
                                             "-v", *selector.split()], cwd=directory,
                                            capture_output=True, text=True, timeout=15)
                    outcome = re.search(r"^test_import .* \.\.\. (ok|FAIL|skipped)", result.stderr, re.M)
                    if outcome is None:
                        self.assertIn("Ran 0 tests" if "missing" in selector else "test_other", result.stderr)
                        actual = "NOT_RUN"
                    elif outcome[1] == "skipped":
                        actual = "BLOCKED"
                    elif result.returncode == 0 and outcome[1] == "ok":
                        actual = "PASS"
                    else:
                        self.assertEqual(outcome[1], "FAIL")
                        self.assertNotEqual(result.returncode, 0)
                        actual = "FAIL"
                    self.assertEqual(actual, expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
