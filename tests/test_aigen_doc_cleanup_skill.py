"""Semantic acceptance checks for the aigen_doc cleanup skill."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".ai-suite/layer3-registry/core/aigen-doc-cleanup.md"


def semantic_errors(content):
    requirements = {
        "markdown preservation": r"keep|preserve.{0,80}\.md",
        "reference preservation": r"referenc.{0,100}(?:keep|preserve|retain)",
        "future editing sources": r"(?:keep|preserve|retain).{0,100}(?:needed to edit|future edits|reusable inputs)",
        "uncertain files retained": r"(?:keep|preserve|retain).{0,100}(?:unclear|uncertain)",
        "git state inspection": r"git status",
        "dry run inventory": r"dry.run",
        "reference checks": r"(?:link|reference).{0,100}(?:scan|inspect|resolve|check)",
        "bounded deletion": r"(?:delete|remove).{0,140}(?:candidate|review|listed)",
        "no blanket deletion": r"(?:never|do not).{0,80}(?:blanket|all files|untracked files)",
        "aigen_doc scope": r"(?i)aigen_doc/",
        "repository root": r"(?i)(?:repository|project).{0,80}root",
    }
    missing = [name for name, pattern in requirements.items()
               if not re.search(pattern, content, re.I | re.S)]
    if re.search(r"(?i)delete every json file|delete all untracked files", content):
        missing.append("unsafe blanket deletion")
    return missing


class AigenDocCleanupSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = SKILL.read_text(encoding="utf-8")

    def test_cleanup_is_conservative_and_preserves_document_sources(self):
        self.assertEqual(semantic_errors(self.content), [])

    def test_skill_rejects_blanket_deletion_guidance(self):
        unsafe = self.content + "\nDelete every JSON file and every untracked file.\n"
        self.assertIn("unsafe blanket deletion", semantic_errors(unsafe))

    def test_scope_is_repository_aigen_doc_directory(self):
        self.assertNotIn("aigen_doc scope", semantic_errors(self.content))
        self.assertNotIn("repository root", semantic_errors(self.content))


if __name__ == "__main__":
    unittest.main()
