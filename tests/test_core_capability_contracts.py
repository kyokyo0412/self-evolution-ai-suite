"""Instruction consistency and CLI examples, not a claim about model compliance."""
import subprocess
import re
import unittest

from core_capability_contracts import (
    COGNITIVE, CORE, ROOT, bazel_errors, bounded_errors, compiler_errors,
    documentation_scope_errors, lifecycle_commands,
    lifecycle_errors, review_errors, template_errors,
)


class CoreCapabilityContracts(unittest.TestCase):
    def test_compiler_preserves_authorized_execution_and_draft_only_requests(self):
        content = (COGNITIVE / "meta-compiler/prompt-compiler.md").read_text()
        self.assertEqual(compiler_errors(content), [])
        self.assertTrue(compiler_errors(content + "\nExecute the compiled prompt only if explicitly instructed."))
        self.assertTrue(compiler_errors(content.replace("Inline", "Removed")))

    def test_review_preserves_requested_diff_and_uses_contextual_findings(self):
        content = (CORE / "ai-review-bot.md").read_text()
        self.assertEqual(review_errors(content), [])
        for contradiction in ("Skip lockfiles.", "Mandatory lowercase normalization.", "50-char limit."):
            with self.subTest(contradiction=contradiction):
                self.assertTrue(review_errors(content + "\n" + contradiction))

    def test_local_lifecycle_commands_forward_agent_and_collect_operation(self):
        content = (CORE / "local-suite.md").read_text()
        self.assertEqual(lifecycle_errors(content), [])
        self.assertTrue(lifecycle_errors(content.replace(' --agent "$agent"', "")))
        self.assertTrue(lifecycle_errors(content.replace("evolve collect --local", "enable")))
        commands = lifecycle_commands(content)
        for operation in ("Enable / Update", "Disable / Remove"):
            command = [token.replace("$scope", "global").replace("$agent", "codex")
                       for token in commands[operation]]
            result = subprocess.run(command + ["--dry-run"], cwd=ROOT, text=True,
                                    capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("agent=codex", result.stdout)
            self.assertNotIn("agent=cursor", result.stdout)

    def test_autonomous_closure_reports_blockers_without_fabricating_completion(self):
        content = (CORE / "autonomous-team.md").read_text()
        self.assertEqual(bounded_errors(content), [])
        self.assertTrue(bounded_errors(content + "\nDo not stop while any [ ] remains."))
        self.assertTrue(bounded_errors(content.replace("Update the To-Do list", "Removed tracking")))
        self.assertTrue(bounded_errors(content.replace("continue outstanding work", "Removed continuation")))

    def test_templates_do_not_escape_scope_request_secrets_or_assume_tools(self):
        for path in sorted((COGNITIVE / "templates").glob("*.md")):
            with self.subTest(template=path.name):
                self.assertEqual(template_errors(path.read_text()), [])
        for mutation in ("`/document/architecture/`", "[password OR path to SSH key]",
                         "ls docs/*/ | xargs ls", "ai-suite-architect"):
            self.assertTrue(template_errors(mutation))

    def test_documentation_preserves_authority_output_choice_and_evidence_gaps(self):
        for skill in ("question-doc", "feature-doc", "codebase-deepdoc"):
            content = (CORE / f"{skill}.md").read_text()
            with self.subTest(skill=skill):
                self.assertEqual(documentation_scope_errors(content), [])
                self.assertTrue(documentation_scope_errors(re.sub("unknown", "removed", content, flags=re.I)))
                self.assertTrue(documentation_scope_errors(
                    content + "\nDo not pause or prompt the user for missing details."))

    def test_bazel_runtime_dependencies_require_target_evidence(self):
        content = (CORE / "bazel-deb-deps.md").read_text()
        self.assertEqual(bazel_errors(content), [])
        self.assertTrue(bazel_errors(content + "\nAlways include libc6 in every runtime package."))


if __name__ == "__main__":
    unittest.main()
