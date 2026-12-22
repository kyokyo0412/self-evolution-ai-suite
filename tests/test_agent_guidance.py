#!/usr/bin/env python3
"""Verify portable policies and reject missing or contradictory guidance."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from guidance_contracts import REQUIRED, quality_errors, safety_errors


ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / ".ai-suite/layer3-registry/core"
DIRECTIVES = ROOT / ".ai-suite/layer3-registry/directives"
sys.path.insert(0, str(ROOT / ".ai-suite/layer1-abstraction/runtime"))
from registry import AGENTS


class AgentGuidanceTests(unittest.TestCase):
    def test_commit_message_handoff_requires_headline_and_body(self):
        directive = (DIRECTIVES / "agent-directives.md").read_text()
        version_control = directive.split("1. **Version Control**:", 1)[1].split("\n2.", 1)[0]
        skill = (CORE / "tdd-team.md").read_text()
        handoff = skill.split("### Phase 5 -- Documentation and handoff", 1)[1].split(
            "**Outer Orchestrator**", 1)[0]
        for section in (version_control, handoff):
            with self.subTest(section=section[:30]):
                self.assertIn("changed files in a Git repository", section)
                self.assertIn("suggested Git commit message", section)
                self.assertIn("final item of the final response", section)
                self.assertIn("copyable code block", section)
                self.assertRegex(section, r"copy.*(?:manual commit|commit manually)")
                for part in ("clear headline", "blank line", "detailed body", "what changed", "why"):
                    self.assertIn(part, section)
        self.assertIn("staged files", version_control)

    def test_git_commit_policy_requires_backup_remote_force_and_report(self):
        suite = ROOT / ".ai-suite"
        sources = (
            DIRECTIVES / "agent-directives.md",
            suite / "layer3-registry/safety/production-safety.md",
            suite / "layer1-abstraction/runtime/rendering.sh",
        )
        for path in sources:
            with self.subTest(path=path.name):
                content = " ".join(path.read_text().split())
                for rule in ("create and verify a local backup branch",
                             "commit to the current working branch", "explicit force request",
                             "list all git operations"):
                    self.assertIn(rule, content.lower())

    def test_split_commit_messages_are_shown_even_when_committed_locally(self):
        skill = (CORE / "split-git-commits.md").read_text()
        self.assertIn("Show every complete commit message to the user", skill)
        self.assertIn("headline, blank line, and descriptive body", skill)
        self.assertIn("copyable code block", skill)
        self.assertIn("new branch name, base commit, and resulting HEAD", skill)

    def test_product_iteration_is_bounded_and_reaches_both_delivery_paths(self):
        rule = (DIRECTIVES / "primary-rule.md").read_text().partition(
            "Automatic product iteration")[2].partition("## Negative")[0]
        for obligation in (
            "first working version", "Always run a second pass", "real entry point",
            "data integrity", "core behavior", "before polish", "same scenario",
            "third pass only", "no material gap", "blocked", "loop-work",
            "required checks", "isolated fixes", "before reading the acceptance checklist",
        ):
            with self.subTest(obligation=obligation):
                self.assertIn(obligation, rule)
        for skill, start, end in (
            ("tdd-team", "### Phase 4", "### Phase 5"),
            ("autonomous-team", "3. **Review and refactor", "## Recovery"),
        ):
            with self.subTest(skill=skill):
                section = (CORE / (skill + ".md")).read_text().partition(start)[2].partition(end)[0]
                self.assertIn("Automatic product iteration", section)
                self.assertIn("before and after", section)

    def test_git_rules_render_for_every_supported_agent(self):
        suite = ROOT / ".ai-suite"
        library = suite / "layer2-cognitive/memory/core.sh"
        command = 'source "$1"; generate_markdown_block "$2" "$3" "$4" START END'
        with tempfile.TemporaryDirectory(prefix="git-rule-render-") as temporary:
            for agent in AGENTS:
                with self.subTest(agent=agent):
                    result = subprocess.run(
                        ["bash", "-c", command, "bash", str(library), str(suite),
                         temporary, agent], capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    rendered = " ".join(result.stdout.split())
                    if agent == "cursor":
                        cursor = suite / "layer1-abstraction/runtime/cursor.sh"
                        subprocess.run(
                            ["bash", "-c", 'source "$1" && _deploy_cursor_rule_directory "$2" "$3"',
                             "bash", str(cursor), str(DIRECTIVES), temporary], check=True, timeout=30)
                        policy = (Path(temporary) / "cursor-suite-primary-rule.mdc").read_text()
                        self.assertIn("alwaysApply: true", policy)
                    else:
                        policy = rendered
                    self.assertIn("Automatic product iteration", policy)
                    for principle in ("4. Autonomous execution", "5. Continuous learning",
                                      "verify the requested outcome", "recheck the lesson",
                                      "absorb-capability", "regression evidence"):
                        with self.subTest(principle=principle):
                            self.assertIn(principle, policy)
                    for rule in (
                        "create and verify a local backup branch",
                        "commit to the current working branch",
                        "explicit force request",
                        "List all Git operations",
                    ):
                        self.assertIn(rule, rendered)

    def test_quality_policy_and_mutated_missing_requirements(self):
        content = (CORE / "tdd-team.md").read_text()
        self.assertEqual(quality_errors(content), [])
        for requirement in REQUIRED:
            with self.subTest(requirement=requirement):
                self.assertTrue(quality_errors(content.replace(requirement, "removed")))
        self.assertTrue(quality_errors(content + "\ndeath penalty\n"))
        self.assertTrue(quality_errors(content + "\nZero-Defect Audit Certification\n"))

    def test_review_fix_git_scope_and_credentials_are_portable(self):
        content = (CORE / "ai-review-fix.md").read_text()
        self.assertIn("create and verify a local backup branch", content.lower())
        self.assertIn("Remote Git access requires an explicit force request", content)
        self.assertNotIn("/Users/", content)
        self.assertNotIn("creates sequential local fix commits", content)

    def test_explicit_loops_and_supported_tool_fallbacks(self):
        loop = (CORE / "loop-work.md").read_text()
        self.assertIn("Execute all N requested iterations", loop)
        self.assertIn("Never exit early on convergence", loop)
        self.assertIn("Continue directly in the current session", loop)
        self.assertIn("remaining N-i", loop)
        self.assertNotIn("spawn background continuation sleeper", loop)
        find = (CORE / "find-skill.md").read_text()
        for tool in ("rg --files", "find", "grep", "active environment", "frontmatter"):
            self.assertIn(tool, find)

    def test_visibility_and_specialist_scope_are_honest(self):
        visibility = (DIRECTIVES / "step-action-visibility.md").read_text()
        self.assertIn("concise decision summaries", visibility)
        self.assertIn("verification limits", visibility)
        self.assertNotIn("Output internal reasoning before", visibility)
        safety = (DIRECTIVES / "nuclear-safety.md").read_text()
        self.assertIn("only when", safety)
        self.assertIn("MC/DC", safety)
        self.assertIn("not certification", safety)
        self.assertIn("only when the task includes a user interface", (CORE / "tdd-team.md").read_text())

    def test_git_safety_requires_backup_and_rejects_contradictions(self):
        content = (ROOT / ".ai-suite/layer3-registry/safety/production-safety.md").read_text()
        self.assertEqual(safety_errors(content, "git"), [])
        for scope in ("local backup branch", "explicit force request",
                      "index includes unrelated staged work"):
            with self.subTest(removed=scope):
                mutant = content.replace(scope, "[removed]")
                self.assertTrue(safety_errors(mutant, "git"))
        self.assertTrue(safety_errors(content + "\nAlways run git commit autonomously.", "git"))

    def test_file_creation_safety_rejects_lost_rules_and_unsafe_alternatives(self):
        content = (ROOT / ".ai-suite/layer3-registry/safety/production-safety.md").read_text()
        self.assertEqual(safety_errors(content, "shell"), [])
        mutant = "\n".join(line for line in content.splitlines() if "heredocs" not in line.lower())
        self.assertTrue(safety_errors(mutant, "shell"))
        self.assertTrue(safety_errors(content + "\nAlways create files with cat heredocs.", "shell"))


if __name__ == "__main__":
    unittest.main()
