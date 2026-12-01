#!/usr/bin/env python3
"""Scenario contracts for safe Cursor capability routing and recovery."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
CURSOR = ROOT / ".ai-suite/layer1-abstraction/agents/cursor/skills"


class CursorCapabilityTests(unittest.TestCase):
    def content(self, name):
        return (CURSOR / f"{name}.md").read_text()

    def test_pr_workflows_preserve_state_and_leave_publication_to_user(self):
        for name in ("babysit", "split-to-prs"):
            with self.subTest(name=name):
                content = self.content(name)
                self.assertIn("Remote Git access requires an explicit force request", content)
                self.assertIn("local backup branch", content)
                self.assertIn("preserve user edits", content)
                self.assertIn("verification", content)
        self.assertNotIn("Push scoped fixes", self.content("babysit"))
        self.assertNotIn("stage and commit specific paths", self.content("split-to-prs"))

    def test_recurring_work_checks_scheduler_support_and_bounded_lifetime(self):
        content = self.content("loop")
        for obligation in ("available scheduling", "finite", "deadline", "cancellation",
                           "unavailable", "loop-work"):
            self.assertIn(obligation, content)
        for unsupported in ("while true", "notify_on_output", "heartbeat sleeper"):
            self.assertNotIn(unsupported, content)

    def test_review_without_named_subagent_has_readonly_diff_fallback(self):
        for name in ("review-bugbot", "review-security"):
            with self.subTest(name=name):
                content = self.content(name)
                self.assertIn("available", content)
                self.assertIn("fallback", content)
                self.assertIn("read-only", content)
                self.assertIn("git diff", content)
                self.assertNotIn("Do not compute diffs manually", content)
                self.assertNotIn("check out targeted PR branch", content)

    def test_authoring_routes_and_versioned_apis_use_evidence(self):
        self.assertNotIn("writing hooks", self.content("create-skill").splitlines()[2])
        self.assertIn("prompt-compiler", self.content("prompt-developer"))
        self.assertIn("artifact placement", self.content("ai-suite-architect"))
        self.assertNotIn("composer-2.5", self.content("sdk"))
        self.assertIn("installed", self.content("sdk"))
        self.assertIn("UNVERIFIED", self.content("sdk"))
        self.assertNotIn("/Users/<user>", self.content("canvas"))


if __name__ == "__main__":
    unittest.main()
