#!/usr/bin/env python3
"""User documentation must describe supported commands and link real guidance."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DocumentationTests(unittest.TestCase):
    def test_runbook_covers_supported_workflows_and_scope(self):
        readme = (ROOT / "README.md").read_text()
        for term in ("TDD/BDD", "Specialist checks", "prompt-compiler", "--dry-run", "run-tests.py",
                     "Memory and reflection", "migration", "explicit force request"):
            with self.subTest(requirement=term):
                self.assertIn(term.lower(), readme.lower())
        skill = (ROOT / ".ai-suite/layer3-registry/core/tdd-team.md").read_text()
        guide = (ROOT / ".ai-suite/layer3-registry/core/references/tdd-team/review-guide.md").read_text()
        for term in ("Domain Classification & Risk Profiling", "Domain Context Matrix",
                     "executable specifications", "Domain Compliance & Regulatory Traceability Matrix"):
            with self.subTest(requirement=term):
                self.assertIn(term.lower(), (skill + guide).lower())

    def test_local_markdown_links_resolve(self):
        content = (ROOT / "README.md").read_text()
        links = [target.split("#", 1)[0] for target in re.findall(r"\]\(([^)]+)\)", content)
                 if "://" not in target and target.split("#", 1)[0].endswith(".md")]
        self.assertTrue(links, "README must link to its detailed runbooks")
        for target in links:
            with self.subTest(target=target):
                self.assertTrue((ROOT / target).is_file(), target)


if __name__ == "__main__":
    unittest.main()
