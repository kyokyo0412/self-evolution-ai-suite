"""Check pooled executable-line coverage of an explicit set of product files."""
import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from pathlib import Path


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def line_ids(values):
    if not isinstance(values, list) or any(type(n) is not int or n <= 0 for n in values):
        raise ValueError("line IDs must be a list of positive integers")
    lines = set(values)
    if len(lines) != len(values):
        raise ValueError("repeated line ID")
    return lines


def read_json(stream, targets):
    report = json.load(stream, object_pairs_hook=unique_keys)
    if not isinstance(report, dict) or not isinstance(report.get("files"), dict):
        raise ValueError("expected a coverage.py JSON files mapping")
    result = {}
    for path in targets.intersection(report["files"]):
        row = report["files"][path]
        if not isinstance(row, dict):
            raise ValueError(f"invalid coverage record: {path}")
        hit = line_ids(row.get("executed_lines"))
        missing = line_ids(row.get("missing_lines"))
        excluded = line_ids(row.get("excluded_lines", []))
        hit.difference_update(excluded)
        if hit & missing or missing & excluded:
            raise ValueError(f"contradictory line sets: {path}")
        summary = row.get("summary", {})
        expected = {"num_statements": len(hit) + len(missing), "covered_lines": len(hit),
                    "missing_lines": len(missing), "excluded_lines": len(excluded)}
        if not isinstance(summary, dict) or any(
                type(summary[key]) is not int or summary[key] != count
                for key, count in expected.items() if key in summary):
            raise ValueError(f"file summary disagrees with line sets: {path}")
        result[path] = hit, hit | missing
    return result


def finish_record(path, counts, summary, result):
    hit = {number for number, count in counts.items() if count}
    if summary.get("LF", len(counts)) != len(counts) or summary.get("LH", len(hit)) != len(hit):
        raise ValueError(f"LCOV summary disagrees with DA lines: {path}")
    if path in result:
        result[path][0].update(hit)
        result[path][1].update(counts)


def read_lcov(stream, targets):
    result, checksums = {}, {}
    path = None
    for raw in stream:
        line = raw.rstrip("\r\n")
        field, _, value = line.partition(":")
        if field == "SF":
            if path is not None or not value:
                raise ValueError("invalid LCOV source record")
            path, counts, summary = value, {}, {}
            if path in targets:
                result.setdefault(path, (set(), set()))
        elif field == "DA":
            fields = value.split(",")
            if path is None or len(fields) not in (2, 3):
                raise ValueError("invalid LCOV DA record")
            number, count = map(int, fields[:2])
            if number <= 0 or count < 0:
                raise ValueError("invalid LCOV line number or hit count")
            counts[number] = counts.get(number, 0) + count
            if path in targets and len(fields) == 3 and fields[2]:
                if checksums.setdefault((path, number), fields[2]) != fields[2]:
                    raise ValueError(f"conflicting LCOV checksum: {path} line {number}")
        elif field in {"LF", "LH"}:
            if path is None or field in summary:
                raise ValueError("invalid LCOV summary record")
            summary[field] = int(value)
        elif line == "end_of_record":
            if path is None:
                raise ValueError("LCOV terminator without source record")
            finish_record(path, counts, summary, result)
            path = None
    if path is not None:
        raise ValueError("unfinished LCOV source record")
    return result


def measure(path, targets, minimum):
    threshold = Decimal(minimum)
    if not threshold.is_finite() or not 0 <= threshold <= 100:
        raise ValueError("threshold must be between 0 and 100")
    reader = read_lcov if path.suffix.lower() in {".lcov", ".info"} else read_json
    with path.open(encoding="utf-8") as stream:
        records = reader(stream, targets)
    absent = sorted(targets - records.keys())
    if absent:
        raise ValueError("report lacks selected files: " + ", ".join(absent))
    covered = sum(len(hit) for hit, _ in records.values())
    total = sum(len(lines) for _, lines in records.values())
    if not total:
        raise ValueError("selected files contain no measured executable lines")
    passed = Fraction(covered * 100, total) > threshold
    return {"status": "PASS" if passed else "FAIL", "covered": covered, "total": total,
            "above": minimum, "percent": round(100 * covered / total, 4),
            "empty_files": sorted(name for name, (_, lines) in records.items() if not lines),
            "files": {name: {"covered": len(hit), "total": len(lines),
                             "missing_sample": sorted(lines - hit)[:8]}
                      for name, (hit, lines) in sorted(records.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="coverage.py JSON or LCOV .info/.lcov")
    parser.add_argument("--above", required=True, help="exclusive percentage threshold")
    parser.add_argument("--file", action="append", required=True, help="exact source path in report")
    args = parser.parse_args()
    try:
        result = measure(args.report, set(args.file), args.above)
    except (OSError, ValueError, InvalidOperation) as error:
        result = {"status": "BLOCKED", "reason": str(error)}
    print(json.dumps(result))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
