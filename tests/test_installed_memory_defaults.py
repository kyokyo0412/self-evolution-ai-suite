"""Read-only checks for standalone installed memory storage resolution."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MEMORY = ROOT / ".ai-suite/layer2-cognitive/memory/memory.sh"


class InstalledMemoryDefaults(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="installed-memory-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.home = self.root / "home"
        self.project = self.root / "project"
        self.home.mkdir()
        self.project.mkdir()

    def installed(self, base, agent=".codex", suffix="scripts"):
        helper = base / agent / suffix / "memory.sh"
        helper.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(MEMORY, helper)
        return helper

    def environment(self, **overrides):
        environment = os.environ.copy()
        for name in ("SUITE_DIR", "TEST_SUITE_DIR", "PROJECT_MEMORY_DIR", "GLOBAL_MEMORY_DIR",
                     "AI_MEMORY_PROJECT_DIR", "AI_MEMORY_GLOBAL_DIR"):
            environment.pop(name, None)
        environment.update(HOME=str(self.home), **overrides)
        return environment

    def resolve(self, helper, cwd, **overrides):
        result = subprocess.run(["bash", "-c", 'source "$1"; printf "%s\\n" "$PROJECT_MEMORY_DIR"',
                                 "memory-default", str(helper)], cwd=cwd, env=self.environment(**overrides),
                                text=True, capture_output=True, check=True, timeout=10)
        return Path(result.stdout.strip())

    def test_global_helper_uses_current_git_project_root(self):
        subprocess.run(["git", "init", "-q", str(self.project)], check=True, capture_output=True, timeout=10)
        nested = self.project / "nested"
        nested.mkdir()
        helper = self.installed(self.home)
        self.assertEqual(self.resolve(helper, nested), self.project / ".ai-memory")
        self.assertFalse((self.project / ".ai-memory").exists())

    def test_global_helper_falls_back_to_working_directory(self):
        helper = self.installed(self.home)
        self.assertEqual(self.resolve(helper, self.project), self.project / ".ai-memory")

    def test_rendered_memory_examples_run_from_another_shell(self):
        helper = self.installed(self.root / "developer's project with $ in its name")
        target = helper.parent.parent
        library = ROOT / ".ai-suite/layer1-abstraction/runtime/rendering.sh"
        result = subprocess.run(["bash", "-c", 'source "$1"; _render_base_guidance "$2" codex',
                                 "render", str(library), str(target)], env=self.environment(),
                                capture_output=True, text=True, check=True, timeout=10)
        commands = [line for line in result.stdout.splitlines() if line.startswith("bash -c ")]
        self.assertEqual(len(commands), 2, "summary and search need runnable examples")
        index = target.parent / ".ai-memory/codex/index"
        index.mkdir(parents=True)
        (index / "sample.md").write_text("keyword from project memory\n")
        for command, expected in zip(commands, ("sample.md", "keyword from project memory")):
            shell = shutil.which("zsh") or "sh"
            result = subprocess.run([shell, "-c", command], cwd=self.project, env=self.environment(),
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(expected, result.stdout)

    def test_global_helper_can_be_resourced_after_changing_projects(self):
        helper = self.installed(self.home)
        other = self.root / "other-project"
        other.mkdir()
        script = 'source "$1"; printf "%s\\n" "$PROJECT_MEMORY_DIR"; cd "$2"; source "$1"; printf "%s\\n" "$PROJECT_MEMORY_DIR"'
        result = subprocess.run(["bash", "-c", script, "memory-default", str(helper), str(other)],
                                cwd=self.project, env=self.environment(), check=True,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.stdout.splitlines(), [str(self.project / ".ai-memory"), str(other / ".ai-memory")])

    def test_project_helper_is_anchored_to_installation_project(self):
        other = self.root / "other-project"
        other.mkdir()
        for agent in (".codex", ".cursor", ".claude", ".continue", ".roo", ".opencode"):
            with self.subTest(agent=agent):
                helper = self.installed(self.project, agent)
                self.assertEqual(self.resolve(helper, other), self.project / ".ai-memory")

    def test_installed_meta_and_opencode_global_layouts(self):
        for agent, suffix in ((".codex", "meta/layer2-cognitive/memory"),
                              (".config/opencode", "scripts")):
            with self.subTest(agent=agent, suffix=suffix):
                helper = self.installed(self.home, agent, suffix)
                self.assertEqual(self.resolve(helper, self.project), self.project / ".ai-memory")

    def test_source_layout_stays_with_source_project(self):
        self.assertEqual(self.resolve(MEMORY, self.project), ROOT / ".ai-memory")

    def test_explicit_project_root_and_suite_overrides_win(self):
        helper = self.installed(self.home)
        override = self.root / "explicit-memory"
        self.assertEqual(self.resolve(helper, self.project, AI_MEMORY_PROJECT_DIR=str(override)), override)
        suite = self.root / "explicit-suite/.ai-suite"
        suite.mkdir(parents=True)
        self.assertEqual(self.resolve(helper, self.project, SUITE_DIR=str(suite)), suite.parent / ".ai-memory")


if __name__ == "__main__":
    unittest.main()
