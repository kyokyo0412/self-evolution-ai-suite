"""Emit a unittest for an inclusive integer predicate without importing the target."""
import argparse
import json
import keyword
from pathlib import Path

from check_delivery import fields, read, require


def generate(spec):
    fields("range", spec, "module function")
    module, function = spec["module"], spec["function"]
    require(all(s.isidentifier() and not keyword.iskeyword(s)
                for s in [*module.split("."), function]), "Expected valid Python names")
    low, high = spec.get("minimum"), spec.get("maximum")
    require(type(low) is int and type(high) is int and low <= high, "Invalid integer bounds")
    inputs = sorted({low - 1, low, (low + high) // 2, high, high + 1})
    cases = [(n, low <= n <= high) for n in inputs]
    source = f"""import unittest
from {module} import {function} as accepts


class RangeContract(unittest.TestCase):
    def test_inclusive_bounds(self):
        for value, expected in {cases!r}:
            with self.subTest(value=value):
                self.assertIs(accepts(value), expected)
"""
    return dict(status="GENERATED", inputs=inputs, source=source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(generate(read(args.contract))))
    except (OSError, ValueError, RuntimeError) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
