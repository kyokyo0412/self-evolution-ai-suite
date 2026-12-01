"""Exercise the public outcomes in the TDD guide against plausible faulty imports."""
from pathlib import Path
import re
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


if __name__ == "__main__":
    unittest.main()
