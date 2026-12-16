"""Verify the visual metrics CLI contract and executable-line coverage."""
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
HELPER = ROOT / ".ai-suite/layer3-registry/core/scripts/tdd-team/check_visual_metrics.py"

CLEAN_HTML = """<!DOCTYPE html>
<html><head><style>
.card { padding: 16px 24px; margin: 8px; color: #1a1a2e; background: #ffffff;
        font-family: "Inter", sans-serif; font-size: 16px; }
.title { font-size: 24px; color: #1a1a2e; font-weight: 600; }
.accent { color: rgb(37, 99, 235); }
</style></head>
<body><div class="card" style="color: #1a1a2e;"><h1 class="title">Dispatch queue</h1>
<p class="accent">Next job at 14:00</p></div></body></html>
"""


class VisualMetricsTests(unittest.TestCase):
    def invoke(self, tracer, args, expected_status, expected_code):
        with patch.object(sys, "argv", [str(HELPER)] + args), redirect_stdout(StringIO()) as output:
            with self.assertRaises(SystemExit) as result:
                tracer.runfunc(runpy.run_path, str(HELPER), run_name="__main__")
        document = json.loads(output.getvalue())
        self.assertEqual(document["status"], expected_status, document)
        self.assertEqual(result.exception.code, expected_code, document)
        return document

    def write(self, directory, name, content):
        path = Path(directory) / name
        path.write_text(content, encoding="utf-8")
        return str(path)

    def test_cli_contract_and_coverage(self):
        self.assertTrue(HELPER.is_file(), "visual metrics CLI must be available")
        tracer = trace.Trace(count=True, trace=False)
        with TemporaryDirectory() as directory:
            clean = self.write(directory, "clean.html", CLEAN_HTML)
            document = self.invoke(tracer, [clean], "PASS", 0)
            self.assertEqual(set(document["metrics"]), {"colors", "font_sizes",
                                                        "font_families", "spacing_grid", "emoji"})
            for row in document["metrics"].values():
                self.assertIn(row["status"], {"PASS", "BLOCKED"})
                self.assertIn("value", row)
                self.assertIn("limit", row)

            many_colors = ("<style>" + "".join(
                f".c{i} {{ color: #{i:06x}; padding: 8px; font-size: 16px;"
                f" font-family: App; }}" for i in range(1, 20)) + "</style><body>x</body>")
            crowded = self.write(directory, "colors.html", many_colors)
            document = self.invoke(tracer, [crowded], "FAIL", 1)
            self.assertEqual(document["metrics"]["colors"]["status"], "FAIL")
            document = self.invoke(tracer, ["--max-colors", "40", crowded], "PASS", 0)

            many_sizes = ("<style>" + "".join(
                f".s{i} {{ font-size: {10 + i}px; color: #111111; padding: 8px;"
                f" font-family: App; }}" for i in range(9)) + "</style><body>x</body>")
            sizes = self.write(directory, "sizes.html", many_sizes)
            document = self.invoke(tracer, [sizes], "FAIL", 1)
            self.assertEqual(document["metrics"]["font_sizes"]["status"], "FAIL")
            document = self.invoke(tracer, ["--max-font-sizes", "12", sizes], "PASS", 0)

            families = ("<style>.a { font-family: Alpha, sans-serif; color: #111111;"
                        " padding: 8px; font-size: 16px; }"
                        ".b { font-family: 'Beta'; color: #111111; padding: 8px; font-size: 16px; }"
                        ".c { font-family: Gamma; color: #111111; padding: 8px; font-size: 16px; }"
                        ".d { font-family: Delta; color: #111111; padding: 8px; font-size: 16px; }"
                        "</style><body>x</body>")
            family_file = self.write(directory, "families.html", families)
            document = self.invoke(tracer, [family_file], "FAIL", 1)
            self.assertEqual(document["metrics"]["font_families"]["status"], "FAIL")

            off_grid = ("<style>.g { padding: 13px 7px; margin: 5px; color: #111111;"
                        " font-size: 16px; font-family: App; }</style><body>x</body>")
            bad_grid = self.write(directory, "grid.html", off_grid)
            document = self.invoke(tracer, [bad_grid], "FAIL", 1)
            self.assertEqual(document["metrics"]["spacing_grid"]["status"], "FAIL")
            document = self.invoke(tracer, ["--min-grid-ratio", "0", bad_grid], "PASS", 0)

            bare = self.write(directory, "bare.html", "<body><p>Plain text</p></body>")
            document = self.invoke(tracer, [bare], "BLOCKED", 2)
            self.assertEqual(document["metrics"]["colors"]["status"], "BLOCKED")
            self.assertIsNone(document["metrics"]["colors"]["value"])

            emoji_page = ("<style>.a { color: #111111; padding: 8px; font-size: 16px;"
                          " font-family: App; }</style><body><p>Ship it \U0001F680 now</p></body>")
            emoji_file = self.write(directory, "emoji.html", emoji_page)
            document = self.invoke(tracer, [emoji_file], "FAIL", 1)
            self.assertEqual(document["metrics"]["emoji"]["status"], "FAIL")
            document = self.invoke(tracer, ["--max-emoji", "1", emoji_file], "PASS", 0)

            hidden = ("<style>.a { color: #111111; padding: 8px; font-size: 16px;"
                      " font-family: App; } /* \U0001F680 */</style>"
                      "<script>const s = '\U0001F680';</script>"
                      "<body><p>Visible copy</p></body>")
            hidden_file = self.write(directory, "hidden.html", hidden)
            document = self.invoke(tracer, [hidden_file], "PASS", 0)
            self.assertEqual(document["metrics"]["emoji"]["value"], 0)

            normalized = ("<style>.n { font-size: 1rem; color: #111111; padding: 8px;"
                          " font-family: App; } .m { font-size: 16px; }"
                          ".o { font-size: 12pt; }</style><body>x</body>")
            norm_file = self.write(directory, "norm.html", normalized)
            document = self.invoke(tracer, [norm_file], "PASS", 0)
            self.assertEqual(document["metrics"]["font_sizes"]["value"], 1)

            second = self.write(directory, "second.html",
                "<style>.x { color: #0f0f1e; padding: 8px; font-size: 16px;"
                " font-family: App; }</style><body>x</body>")
            aggregate = self.invoke(tracer, [clean, second], "PASS", 0)
            self.assertEqual(aggregate["metrics"]["colors"]["value"], 4)

            missing = self.invoke(tracer, [str(Path(directory) / "absent.html")], "BLOCKED", 2)
            self.assertIn("reason", missing)

            self.assert_coverage(tracer, directory)

    def assert_coverage(self, tracer, directory):
        hits = {key: count for key, count in tracer.results().counts.items() if key[0] == str(HELPER)}
        self.assertTrue(hits, "the helper must execute under the tracer")
        trace.CoverageResults(counts=hits).write_results(show_missing=True, coverdir=directory)
        listing, = Path(directory).glob("*.cover")
        lines = listing.read_text(encoding="utf-8").splitlines()
        covered = sum(bool(re.match(r"^\s*\d+:", line)) for line in lines)
        missing = [number for number, line in enumerate(lines, 1) if line.startswith(">>>>>>")]
        total = covered + len(missing)
        print(f"Visual metrics executable lines: {covered}/{total} ({100 * covered / total:.2f}%)")
        self.assertGreater(100 * covered, 95 * total, f"uncovered executable lines: {missing}")

    def test_external_process(self):
        with TemporaryDirectory() as directory:
            page = Path(directory) / "clean.html"
            page.write_text(CLEAN_HTML, encoding="utf-8")
            result = subprocess.run([sys.executable, str(HELPER), str(page)],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
