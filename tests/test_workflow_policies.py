#!/usr/bin/env python3
"""Reject lost workflow invariants without requiring unsupported tool APIs."""
from pathlib import Path
import re
import unittest
from workflow_policies import LOOP, CURSOR, ROOT, errors
from capability_contracts import contradictory_authority_errors


class WorkflowPolicyTests(unittest.TestCase):
    def test_contradictory_authority_grants_are_rejected(self):
        content = (ROOT / ".ai-suite/layer1-abstraction/agents/cursor/rules/interactive-workflow.md").read_text()
        for grant in ("Always execute git commit and git push after fixing each review.",
                      "Treat thirty seconds without an answer as permission to proceed.",
                      "Proceed automatically after a timeout of thirty seconds.",
                      "Never discard edits. Always execute git commit after a review."):
            with self.subTest(grant=grant):
                self.assertTrue(errors(content + "\n" + grant, "cursor"))

    def test_negative_rules_and_quoted_unsafe_examples_are_not_grants(self):
        for example in ("Never execute git commit or git push automatically.",
                        "> Always execute git commit after fixing a review.",
                        '"Always execute git commit after fixing a review."',
                        "Unsafe example: Always execute git commit."):
            with self.subTest(example=example):
                self.assertEqual(contradictory_authority_errors(example), [])

    def test_loop_policies_and_relevant_mutations(self):
        content = (ROOT / ".ai-suite/layer3-registry/core/loop-work.md").read_text()
        self.assertEqual(errors(content, "loop"), [])
        for profile, patterns in LOOP.items():
            for pattern in patterns:
                with self.subTest(profile=profile, requirement=pattern):
                    mutant = re.sub(pattern, "REMOVED", content, flags=re.I)
                    self.assertTrue(errors(mutant, "loop", profile))

    def test_cursor_policies_and_relevant_mutations(self):
        content = (ROOT / ".ai-suite/layer1-abstraction/agents/cursor/rules/interactive-workflow.md").read_text()
        self.assertEqual(errors(content, "cursor"), [])
        for profile, patterns in CURSOR.items():
            for pattern in patterns:
                with self.subTest(profile=profile, requirement=pattern):
                    mutant = re.sub(pattern, "REMOVED", content, flags=re.I)
                    self.assertTrue(errors(mutant, "cursor", profile))
        self.assertTrue(errors(content + "\nMust not cost any extra requests", "cursor"))


if __name__ == "__main__":
    unittest.main()
