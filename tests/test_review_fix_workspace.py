"""Exercise multi-review patches without commits or changes to user work."""
import difflib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class ReviewFixWorkspace(unittest.TestCase):
    def git(self, directory, *arguments):
        self.assertFalse(set(arguments) & {"commit", "push", "stash", "cherry-pick"})
        return subprocess.run(["git", "-C", str(directory), *arguments], check=True,
                              capture_output=True, text=True, timeout=10).stdout

    def initialize(self, directory):
        directory.mkdir()
        self.git(directory, "init", "-q")
        (directory / "user-draft.txt").write_text("Unrelated user work\n", encoding="utf-8")
        for name in ("module1.py", "module2.py"):
            (directory / name).write_text("def first(value):\n    return value[0]\n", encoding="utf-8")

    def apply_verified_fix(self, scratch, name):
        path = scratch / name
        before = path.read_text(encoding="utf-8")
        namespace = {}
        exec(compile(before, name, "exec"), namespace)
        with self.assertRaises(IndexError):
            namespace["first"]("")
        after = "def first(value):\n    return value[0] if value else None\n"
        patch = scratch / f"{name}.patch"
        patch.write_text("".join(difflib.unified_diff(
            before.splitlines(True), after.splitlines(True), fromfile=f"a/{name}", tofile=f"b/{name}")), encoding="utf-8")
        self.git(scratch, "apply", "--check", str(patch))
        self.git(scratch, "apply", str(patch))
        exec(compile(path.read_text(), name, "exec"), namespace)
        self.assertIsNone(namespace["first"](""))
        self.assertEqual(namespace["first"]("abc"), "a")
        return self.git(scratch, "diff", "--", name)

    def test_multiple_review_patches_leave_user_workspace_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            user, scratch = (Path(temporary) / name for name in ("user", "review"))
            self.initialize(user)
            before_files = {path.name: path.read_bytes() for path in user.glob("*.py")}
            before_status = self.git(user, "status", "--porcelain")
            before_head = (user / ".git/HEAD").read_bytes()
            shutil.copytree(user, scratch, ignore=shutil.ignore_patterns(".git"))
            self.git(scratch, "init", "-q")
            self.git(scratch, "add", "module1.py", "module2.py")
            records = []
            for index, name in enumerate(sorted(before_files), 1):
                diff = self.apply_verified_fix(scratch, name)
                self.assertIn("if value else None", diff)
                records.append(dict(url=f"https://review.example.test/{index}", file=name,
                                    patch=diff, validation="RED empty input; GREEN empty and nominal"))
            report = scratch / "aigen_doc/ai-review-fix-report.md"
            report.parent.mkdir()
            report.write_text(json.dumps(records, indent=2), encoding="utf-8")
            self.assertEqual(len(json.loads(report.read_text())), len(before_files))
            self.assertEqual(self.git(user, "status", "--porcelain"), before_status)
            self.assertEqual((user / ".git/HEAD").read_bytes(), before_head)
            self.assertEqual((user / "user-draft.txt").read_text(), "Unrelated user work\n")
            self.assertEqual({path.name: path.read_bytes() for path in user.glob("*.py")}, before_files)
            self.assertTrue(self.git(scratch, "diff", "--name-only"))


if __name__ == "__main__":
    unittest.main()
