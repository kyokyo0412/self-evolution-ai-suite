"""Measure computable style-discipline signals in rendered HTML artifacts.

Analyzes embedded CSS (style blocks and style attributes) and visible text of
one or more HTML files. External stylesheets, JavaScript-driven styling, and
rendered-pixel analysis are out of scope; treat results as heuristics over the
markup that is present. Exit codes: 0 PASS, 1 FAIL, 2 BLOCKED.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

COLOR_PATTERN = re.compile(
    r"#[0-9a-fA-F]{3}\b|#[0-9a-fA-F]{4}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{8}\b"
    r"|(?:rgba?|hsla?)\([^)]*\)", re.IGNORECASE)
FONT_SIZE_DECLARATION = re.compile(r"font-size\s*:\s*([^;}]+)", re.IGNORECASE)
FONT_FAMILY_DECLARATION = re.compile(r"font-family\s*:\s*([^;}]+)", re.IGNORECASE)
SPACING_DECLARATION = re.compile(
    r"(?:padding|margin|gap|row-gap|column-gap)"
    r"(?:-(?:top|right|bottom|left))?"
    r"\s*:\s*([^;}]+)", re.IGNORECASE)
SIZE_TOKEN = re.compile(r"([0-9]*\.?[0-9]+)(px|rem|em|pt)?")
PX_TOKEN = re.compile(r"([0-9]+(?:\.[0-9]+)?)px", re.IGNORECASE)
EMOJI_RANGES = ((0x1F300, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF))
UNIT_FACTORS = {"px": 1.0, "rem": 16.0, "em": 16.0, "pt": 4.0 / 3.0}
GRID_STEP = 4


class ArtifactParser(HTMLParser):
    """Collect embedded CSS and visible text separately."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.css_parts = []
        self.text_parts = []
        self.skip_tag = None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip_tag = tag
        for name, value in attrs:
            if name == "style" and value:
                self.css_parts.append(value)

    def handle_endtag(self, tag):
        if tag == self.skip_tag:
            self.skip_tag = None

    def handle_data(self, data):
        if self.skip_tag == "style":
            self.css_parts.append(data)
        elif self.skip_tag is None:
            self.text_parts.append(data)


def extract_colors(css_text):
    return sorted({match.group(0).lower() for match in COLOR_PATTERN.finditer(css_text)})


def extract_font_sizes(css_text):
    sizes = set()
    for declaration in FONT_SIZE_DECLARATION.findall(css_text):
        for value, unit in SIZE_TOKEN.findall(declaration):
            sizes.add(round(float(value) * UNIT_FACTORS.get(unit or "px", 1.0), 2))
    return sorted(sizes)


def extract_font_families(css_text):
    families = set()
    for declaration in FONT_FAMILY_DECLARATION.findall(css_text):
        first = declaration.split(",")[0].strip().strip("\"'").strip().lower()
        if first:
            families.add(first)
    return sorted(families)


def extract_spacing_values(css_text):
    values = []
    for declaration in SPACING_DECLARATION.findall(css_text):
        values.extend(int(float(number)) for number in PX_TOKEN.findall(declaration))
    return values


def count_emoji(text):
    return sum(1 for char in text
               if any(start <= ord(char) <= end for start, end in EMOJI_RANGES))


def metric_status(value, limit, mode):
    passed = value <= limit if mode == "max" else value >= limit
    return "PASS" if passed else "FAIL"


def resolve_metrics_source(files):
    css_text = []
    text_parts = []
    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as error:
            return None, f"Cannot read {path}: {error}"
        parser = ArtifactParser()
        parser.feed(content)
        parser.close()
        css_text.extend(parser.css_parts)
        text_parts.extend(parser.text_parts)
    return "\n".join(css_text), "\n".join(text_parts)


def evaluate(files, options):
    css_text, visible_text = resolve_metrics_source(files)
    if css_text is None:
        return {"status": "BLOCKED", "reason": visible_text}
    colors = extract_colors(css_text)
    font_sizes = extract_font_sizes(css_text)
    font_families = extract_font_families(css_text)
    spacing = extract_spacing_values(css_text)
    emoji = count_emoji(visible_text)

    metrics = {}

    def record(name, value, limit, mode, samples):
        if not samples and name != "emoji":
            metrics[name] = {"value": None, "limit": limit, "status": "BLOCKED"}
        else:
            metrics[name] = {"value": value, "limit": limit,
                             "status": metric_status(value, limit, mode)}

    record("colors", len(colors), options.max_colors, "max", colors)
    record("font_sizes", len(font_sizes), options.max_font_sizes, "max", font_sizes)
    record("font_families", len(font_families), options.max_font_families,
           "max", font_families)
    if spacing:
        ratio = round(sum(1 for value in spacing if value % GRID_STEP == 0)
                      / len(spacing), 3)
        record("spacing_grid", ratio, options.min_grid_ratio, "min", spacing)
    else:
        metrics["spacing_grid"] = {"value": None, "limit": options.min_grid_ratio,
                                   "status": "BLOCKED"}
    record("emoji", emoji, options.max_emoji, "max", [emoji])

    statuses = {row["status"] for row in metrics.values()}
    status = ("FAIL" if "FAIL" in statuses
              else "BLOCKED" if "BLOCKED" in statuses else "PASS")
    return {"status": status, "metrics": metrics}


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--max-colors", type=int, default=12)
    parser.add_argument("--max-font-sizes", type=int, default=6)
    parser.add_argument("--max-font-families", type=int, default=3)
    parser.add_argument("--min-grid-ratio", type=float, default=0.8)
    parser.add_argument("--max-emoji", type=int, default=0)
    return parser.parse_args(argv)


def main(argv=None):
    options = parse_args(sys.argv[1:] if argv is None else argv)
    report = evaluate(options.files, options)
    print(json.dumps(report))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
