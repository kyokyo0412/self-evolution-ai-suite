"""Contracts for the shared split-git-commits workflow and its installation."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / ".ai-suite"
SKILL = SUITE / "layer3-registry/core/split-git-commits.md"
sys.path.insert(0, str(SUITE / "layer1-abstraction/runtime"))
import registry


REQUIREMENTS = {
    "input range and base": r"input commit range.{0,80}base",
    "range ends at original HEAD": r"range must end at the original branch HEAD",
    "diff and functions": r"diff.{0,120}changed functions.{0,80}callers",
    "cohesive slices": r"high cohesion.{0,60}low coupling",
    "branch-only isolation": r"new local branch.{0,100}current checkout",
    "backup before switch": r"backup branch at the original HEAD before switching",
    "backup before slices": r"reconstruction branch.s starting HEAD before applying slices",
    "original preservation": r"never reset or rewrite the original branch",
    "remote isolation": r"do not fetch, push, or write to any remote",
    "scoped local commit": r"create each local commit only on the new branch",
    "host policy fallback": r"host policy forbids commits.{0,100}user",
    "serial dependency": r"one slice at a time.{0,100}dependency order",
    "size preference": r"at least 251 changed lines.{0,100}cohesion allows",
    "measured coverage": r"measured test coverage strictly above 90%",
    "slice validation": r"run slice tests and coverage.{0,80}each commit",
    "final equivalence": r"compare the final tree with input HEAD",
}


class SplitGitCommitsTests(unittest.TestCase):
    def test_branch_only_preconditions_and_no_worktree_creation(self):
        content = SKILL.read_text(encoding="utf-8")
        self.assertIn("Require a clean tracked index and worktree before switching branches", content)
        self.assertIn("Preserve untracked files and reject checkout collisions", content)
        self.assertIn("Do not run `git worktree add`", content)
        self.assertIn("leave the new branch checked out for recovery", content)
        self.assertNotIn("isolated worktree", content.lower())
        self.assertNotIn("create the worktree", content.lower())

    def test_one_request_covers_authorized_local_steps_without_repeated_approval(self):
        content = SKILL.read_text(encoding="utf-8")
        self.assertIn("## Authorization and interaction", content)
        interaction = content.split("## Authorization and interaction", 1)[1].split("\n## ", 1)[0]
        required = (
            "The explicit split request authorizes the full local workflow",
            "Do not ask for approval before each command, slice, test, or local commit",
            "Reuse authorization across the complete series",
            "Ask only when the input range cannot be resolved unambiguously",
            "an active host policy requires a separate approval",
            "the next action would exceed the requested local scope",
            "Never treat silence as approval",
            "bundle required questions into one concise request",
        )
        for phrase in required:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, interaction)
                self.assertNotIn(phrase, interaction.replace(phrase, "", 1))
        conflicting_gates = (
            (r"(?i)always ask .*(?:each|every) commit",
             "Always ask for approval before every commit."),
            (r"(?i)pause for approval after each (?:test|slice|commit)",
             "Pause for approval after each slice."),
        )
        for pattern, mutant in conflicting_gates:
            with self.subTest(mutant=mutant):
                self.assertNotRegex(interaction, pattern)
                self.assertRegex(interaction + "\n" + mutant, pattern)

    def test_workflow_contract_and_requirement_removal(self):
        content = SKILL.read_text(encoding="utf-8")
        for name, pattern in REQUIREMENTS.items():
            with self.subTest(requirement=name):
                match = re.search(pattern, content, re.I | re.S)
                self.assertIsNotNone(match)
                mutated = content[:match.start()] + content[match.end():]
                self.assertIsNone(re.search(pattern, mutated, re.I | re.S))

    def test_registry_discovers_skill_for_every_agent(self):
        for agent in registry.AGENTS:
            with self.subTest(agent=agent):
                skills = {item.name for item in registry.discover(SUITE, agent)}
                self.assertIn("split-git-commits", skills)

    def test_shared_guidance_requires_backup_and_scopes_local_commits(self):
        sources = (
            SUITE / "layer3-registry/directives/agent-directives.md",
            SUITE / "layer3-registry/safety/production-safety.md",
            SUITE / "layer1-abstraction/runtime/rendering.sh",
            SUITE / "layer3-registry/core/tdd-team.md",
        )
        for path in sources:
            with self.subTest(source=path.name):
                content = " ".join(path.read_text(encoding="utf-8").split())
                for rule in ("create and verify a local backup branch",
                             "commit to the current working branch", "host policy",
                             "explicit force request"):
                    self.assertIn(rule, content.lower())

    def test_skill_mirrors_to_every_agent(self):
        copier = SUITE / "layer1-abstraction/runtime/stage_assets.py"
        with tempfile.TemporaryDirectory(prefix="split-git-skill-") as temporary:
            for agent in registry.AGENTS:
                with self.subTest(agent=agent):
                    destination = Path(temporary) / agent
                    result = subprocess.run(
                        [sys.executable, "-B", str(copier), "--skills", str(SUITE),
                         str(destination), agent], capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    installed = destination / "split-git-commits/SKILL.md"
                    self.assertTrue(installed.is_file())
                    self.assertEqual(installed.read_bytes(), SKILL.read_bytes())


if __name__ == "__main__":
    unittest.main()
