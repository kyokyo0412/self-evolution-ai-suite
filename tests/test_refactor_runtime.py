#!/usr/bin/env python3
"""Offline behavioral regressions for collection, registry and packaging."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="suite-runtime-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        shutil.copytree(ROOT / ".ai-suite", self.repo / ".ai-suite")
        shutil.copy2(ROOT / "ai-suite", self.repo)
        shutil.copy2(ROOT / "README.md", self.repo)
        manifest = json.loads((ROOT / ".ai-suite/distribution/package.json").read_text())
        for relative in manifest["public_files"]:
            destination = self.repo / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, destination)
        self.home = self.root / "home"
        self.home.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.incoming = self.root / "incoming"
        self.incoming.mkdir()
        self.env = dict(os.environ, HOME=str(self.home),
                        PATH=str(self.bin) + os.pathsep + os.environ["PATH"],
                        PYTHONDONTWRITEBYTECODE="1", INCOMING=str(self.incoming))
        self.shim("rsync", "import os,shutil,sys\nfrom pathlib import Path\n"
                  "target=Path(sys.argv[-1])\n"
                  "if ':' not in str(target):\n"
                  " shutil.copytree(os.environ['INCOMING'],target,dirs_exist_ok=True)\n")
        self.shim("ssh", "import sys\n")

    def shim(self, name, body):
        path = self.bin / name
        path.write_text("#!/usr/bin/env python3\n" + body)
        path.chmod(0o755)

    def cli(self, *args):
        return subprocess.run(["bash", str(self.repo / "ai-suite"), *args],
                              cwd=self.repo, env=self.env, capture_output=True,
                              text=True, timeout=45)

    def valid_skill(self, path, name):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: Use when testing {name}.\n"
                        "triggers:\n  - runtime fixture\n---\n## Instructions\n"
                        "Verify fixture behavior.\n## Negative Constraints\nDo not contact services.\n")

    def test_collect_retains_conflicts_without_overwriting_local(self):
        relative = Path("layer3-registry/core/find-skill.md")
        local = self.repo / ".ai-suite" / relative
        remote = self.incoming / relative
        remote.parent.mkdir(parents=True)
        before = local.read_bytes()
        remote.write_bytes(before + b"\nIncoming example.\n")
        result = self.cli("evolve", "collect", "--host", "dev@example.invalid")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(local.read_bytes(), before)
        manifests = list((self.repo / ".ai-suite").rglob("manifest.json"))
        pending = [json.loads(p.read_text()) for p in manifests
                   if "pending" in p.parts]
        self.assertTrue(pending, result.stdout)
        self.assertEqual(pending[0]["files"][0]["state"], "pending")
        self.assertIsNone(pending[0]["files"][0]["base_hash"])

    def test_invalid_transport_inputs_rejected_during_dry_run(self):
        for flag, value in (("--agent", "codex;echo bad"),
                            ("--host", "-oProxyCommand=bad"),
                            ("--remote-scope", "global;echo bad"),
                            ("--remote-path", "/tmp/a\nb")):
            with self.subTest(flag=flag):
                args = ["evolve", "push", "--host", "dev@example.invalid",
                        flag, value, "--dry-run"]
                self.assertNotEqual(self.cli(*args).returncode, 0)

    def test_publish_fails_without_deleting_required_generic_content(self):
        generic = self.repo / ".ai-suite/layer3-registry/core/find-skill.md"
        generic.write_text(generic.read_text() + "\n" + "VM" + "ware incidental example.\n")
        archive = self.repo / "ai-suite-package.tar.gz"
        archive.write_bytes(b"previous artifact")
        result = self.cli("publish")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(archive.read_bytes(), b"previous artifact")

    def test_registry_validates_non_cursor_agent_metadata(self):
        skill = self.repo / ".ai-suite/layer1-abstraction/agents/codex/skills/bad.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        skill.write_text("missing frontmatter\n")
        result = self.cli("enable", "--verify")
        self.assertNotEqual(result.returncode, 0, result.stdout)

    def test_missing_required_guidance_blocks_verification_and_installation(self):
        policy = self.repo / ".ai-suite/layer3-registry/safety/production-safety.md"
        original = policy.read_text()
        policy.unlink()
        project = self.root / "project"
        project.mkdir()
        for args in (("--verify",), ("--agent", "codex", "--project", str(project))):
            with self.subTest(args=args):
                result = self.cli("enable", *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(policy.name, result.stderr)

        self.assertFalse((project / "AGENTS.md").exists())
        for content in (" \n\t\n", "---\ndescription: Safety\n---\n", "---\nunterminated\n"):
            with self.subTest(content=content):
                policy.write_text(content)
                result = self.cli("enable", "--verify")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(policy.name, result.stderr)

        policy.write_text("---\ndescription: Safety\n---\n" + original)
        result = self.cli("enable", "--verify")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_installed_shell_hook_activates_selected_agent_in_git_workspaces(self):
        setup = self.cli("enable", "--install-hook", "--shell", "bash", "--agent", "codex")
        self.assertEqual(setup.returncode, 0, setup.stderr)
        for layout in ("checkout", "worktree"):
            with self.subTest(layout=layout):
                project = self.root / layout
                project.mkdir()
                marker = project / ".git"
                if layout == "checkout":
                    marker.mkdir()
                else:
                    marker.write_text("gitdir: ../metadata/worktrees/example\n")
                result = subprocess.run(["bash", "-c", 'source "$HOME/.bashrc"; __ai_suite_chpwd'],
                                        cwd=project, env=self.env, timeout=45)
                self.assertEqual(result.returncode, 0)
                self.assertTrue((project / ".codex/.ai-suite-manifest.json").is_file())
                self.assertFalse((project / ".cursor").exists())

    def test_domain_name_is_validated_before_git_runs(self):
        marker = self.root / "git-called"
        self.shim("git", "from pathlib import Path\n"
                  f"Path({str(marker)!r}).write_text('called')\n")
        result = self.cli("manage", "domain", "install", "fixture", "--domain", "../escape")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(marker.exists())

    def test_domain_git_failure_does_not_echo_repository_credentials(self):
        marker = "synthetic-repository-secret"
        self.shim("git", f"import sys\nprint({marker!r},file=sys.stderr)\nsys.exit(9)\n")
        result = self.cli("manage", "domain", "install", "https://" + marker + "@example.invalid/repo")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(marker, result.stdout + result.stderr)

    def test_remote_shell_serialization_preserves_literal_metacharacters(self):
        transport = self.repo / ".ai-suite/layer1-abstraction/runtime/transport.sh"
        remote = "/tmp/path with'quote;$(touch NEVER_EXECUTE)"
        project = "/tmp/project with spaces"
        result = subprocess.run(["bash", "-c", 'source "$1"; suite_remote_command "$2" enable project codex "$3"',
                                 "fixture", str(transport), remote, project],
                                env=self.env, text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.shim("bash", "import json,sys\nprint(json.dumps(sys.argv[1:]))\n")
        executed = subprocess.run(["sh", "-c", result.stdout], cwd=self.root,
                                  env=self.env, capture_output=True, text=True, timeout=5)
        self.assertEqual(executed.returncode, 0, executed.stderr)
        self.assertEqual(json.loads(executed.stdout), [remote + "/ai-suite", "enable",
                         "--scope", "project", "--agent", "codex", "--project", project])
        self.assertFalse((self.root / "NEVER_EXECUTE").exists())

    def test_registry_rejects_missing_assets_and_dependency_cycles(self):
        skill = self.repo / ".ai-suite/layer3-registry/core/find-skill.md"
        original = skill.read_text()
        for field in ('assets: ["missing-file"]', 'dependencies: ["find-skill"]'):
            with self.subTest(field=field):
                skill.write_text(original.replace("\n---\n", "\n" + field + "\n---\n", 1))
                result = self.cli("enable", "--verify")
                self.assertNotEqual(result.returncode, 0)

    def test_dry_run_collection_does_not_create_state(self):
        before = sorted(str(path.relative_to(self.repo)) for path in self.repo.rglob("*"))
        result = self.cli("evolve", "collect", "--local", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        after = sorted(str(path.relative_to(self.repo)) for path in self.repo.rglob("*"))
        self.assertEqual(after, before)

    def test_local_divergence_retains_each_agent_origin(self):
        original = self.repo / ".ai-suite/layer3-registry/core/find-skill.md"
        for agent in ("cursor", "codex"):
            path = self.home / ("." + agent) / "skills/find-skill/SKILL.md"
            path.parent.mkdir(parents=True)
            path.write_text(original.read_text() + f"\n{agent} evolution.\n")
        before = original.read_bytes()
        installed_before = {str(p.relative_to(self.home)): p.read_bytes()
                            for p in self.home.rglob("*") if p.is_file()}
        result = self.cli("evolve", "collect", "--local")
        self.assertEqual(result.returncode, 0, result.stderr)
        manifests = (self.repo / ".ai-suite/layer4-evolutionary/reflection/pending").glob("*/manifest.json")
        origins = {json.loads(path.read_text())["origin"] for path in manifests}
        self.assertEqual(origins, {"local:cursor", "local:codex"})
        self.assertEqual(original.read_bytes(), before)
        installed_after = {str(p.relative_to(self.home)): p.read_bytes()
                           for p in self.home.rglob("*") if p.is_file()}
        self.assertEqual(installed_after, installed_before)

    def test_shell_hook_round_trip_preserves_user_bytes(self):
        rc = self.home / ".bashrc"
        original = b"export USER_SETTING=1"
        rc.write_bytes(original)
        rc.chmod(0o600)
        enabled = self.cli("enable", "--install-hook", "--shell", "bash")
        self.assertEqual(enabled.returncode, 0, enabled.stderr)
        removed = self.cli("disable", "--uninstall-hook", "--shell", "bash")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertEqual(rc.read_bytes(), original)
        self.assertEqual(rc.stat().st_mode & 0o777, 0o600)

    def test_valid_new_capability_promotes_but_invalid_input_is_retained(self):
        relative = Path("layer3-registry/core/runtime-fixture.md")
        self.valid_skill(self.incoming / relative, "runtime-fixture")
        good = self.cli("evolve", "collect", "--host", "dev@example.invalid")
        self.assertEqual(good.returncode, 0, good.stderr)
        target = self.repo / ".ai-suite" / relative
        self.assertEqual(target.read_bytes(), (self.incoming / relative).read_bytes())
        bad = self.incoming / "layer3-registry/core/broken-fixture.md"
        bad.write_text("invalid skill without frontmatter\n")
        rejected = self.cli("evolve", "collect", "--host", "dev@example.invalid")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse((self.repo / ".ai-suite" / bad.relative_to(self.incoming)).exists())
        pending = self.repo / ".ai-suite/layer4-evolutionary/reflection/pending"
        self.assertTrue(any("validation_error" in json.loads(p.read_text())
                            for p in pending.glob("*/manifest.json")))

    def test_push_preserves_all_and_partial_failure_exit_codes(self):
        self.shim("ssh", "import sys\nsys.exit(9 if 'bad@example.invalid' in sys.argv else 0)\n")
        failed = self.cli("evolve", "push", "--host", "bad@example.invalid")
        partial = self.cli("evolve", "push", "--host", "bad@example.invalid",
                           "--host", "good@example.invalid")
        self.assertEqual(failed.returncode, 3, failed.stderr)
        self.assertEqual(partial.returncode, 10, partial.stderr)

    def test_transport_timeout_cleans_term_ignoring_descendants(self):
        marker = self.root / "surviving-transport-child"
        child = self.root / "transport-child.py"
        child.write_text("import signal,time\nfrom pathlib import Path\n"
                         "signal.signal(signal.SIGTERM,signal.SIG_IGN)\ntime.sleep(2)\n"
                         f"Path({str(marker)!r}).write_text('unexpected survivor')\n")
        self.shim("ssh", "import subprocess,sys,time\n"
                  f"subprocess.Popen([sys.executable,{str(child)!r}],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n"
                  "time.sleep(30)\n")
        self.env["AI_SUITE_TRANSPORT_TIMEOUT"] = "1"
        result = self.cli("evolve", "push", "--host", "dev@example.invalid")
        self.assertEqual(result.returncode, 3, result.stderr)
        time.sleep(2.1)
        self.assertFalse(marker.exists(), "transport child outlived bounded cleanup")

    def test_excluding_memory_keeps_runtime_code_transferable(self):
        record = self.root / "rsync-args.jsonl"
        self.shim("rsync", "import json,sys\n"
                  f"with open({str(record)!r}, 'a') as handle: handle.write(json.dumps(sys.argv[1:])+'\\n')\n")
        result = self.cli("evolve", "push", "--host", "good@example.invalid", "--exclude-memory")
        self.assertEqual(result.returncode, 0, result.stderr)
        arguments = [arg for line in record.read_text().splitlines() for arg in json.loads(line)]
        self.assertIn("--exclude=/memory/", arguments)
        self.assertNotIn("--exclude=memory/", arguments)
        self.assertTrue(any(arg.endswith(".ai-suite/") for arg in arguments))

    def test_invalid_new_domain_is_not_promoted_and_existing_domain_survives(self):
        fixture = self.root / "domain-source"
        relative = Path(".ai-suite/layer3-registry/domains/fixture/skills/fixture-capability.md")
        self.valid_skill(fixture / relative, "fixture-capability")
        self.shim("git", "import shutil,sys\n"
                  f"if 'clone' in sys.argv: shutil.copytree({str(fixture)!r},sys.argv[-1])\n")
        args = ("manage", "domain", "install", "local-fixture", "--domain", "fixture")
        good = self.cli(*args)
        self.assertEqual(good.returncode, 0, good.stderr)
        target = self.repo / relative
        before = target.read_bytes()
        collision = self.cli(*args)
        self.assertNotEqual(collision.returncode, 0)
        self.assertEqual(target.read_bytes(), before)
        broken = fixture / ".ai-suite/layer3-registry/domains/invalid/skills/bad.md"
        broken.parent.mkdir(parents=True)
        broken.write_text("not a skill\n")
        rejected = self.cli("manage", "domain", "install", "local-fixture", "--domain", "invalid")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse((self.repo / ".ai-suite/layer3-registry/domains/invalid").exists())


if __name__ == "__main__":
    unittest.main()
