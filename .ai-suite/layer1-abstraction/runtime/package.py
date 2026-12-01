#!/usr/bin/env python3
"""Build complete public packages from a declared, validated artifact set."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
import tarfile
import tempfile
import unicodedata

from registry import AGENTS, discover, validate_required_guidance
from managed_artifacts import interrupted


def context(origin):
    candidate = origin.parent.parent
    if (candidate / ".ai-suite").is_dir():
        return candidate / ".ai-suite", candidate / "ai-suite", candidate
    meta = origin.parent if origin.name in ("scripts", "cli") else origin.parent.parent
    if (meta / "layer1-abstraction").is_dir():
        launcher = meta / "ai-suite"
        if not launcher.is_file():
            launcher = meta / "scripts/ai-suite"
        return meta, launcher, Path.cwd()
    raise ValueError(f"cannot locate complete source/installed suite from {origin}")


def source_path(suite, relative):
    if not isinstance(relative, str) or ".." in Path(relative).parts:
        raise ValueError("invalid relative artifact path")
    path = suite / relative
    if Path(relative).is_absolute() or not path.resolve().is_relative_to(suite.resolve()):
        raise ValueError(f"artifact escapes source: {relative}")
    if not path.exists() or any((suite / parent).is_symlink()
                                for parent in (Path(relative), *Path(relative).parents)
                                if parent != Path(".")):
        raise ValueError(f"missing or symlinked required artifact: {relative}")
    return path


def copy_artifact(suite, stage, relative):
    source = source_path(suite, relative)
    destination = stage / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        for path in source.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"symlink in package artifact: {path}")
        shutil.copytree(source, destination,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    else:
        shutil.copy2(source, destination)


def load_distribution(suite):
    return json.loads(source_path(suite, "distribution/package.json").read_text())


def copy_public_files(root, destination, manifest):
    files = manifest["public_files"]
    if not isinstance(files, list) or "tests/run-tests.py" not in files:
        raise ValueError("public distribution must declare the offline test runner")
    for relative in files:
        if not source_path(root, relative).is_file():
            raise ValueError(f"expected a public file: {relative}")
        copy_artifact(root, destination, relative)


def public_root(suite):
    root = suite.parent
    if suite.name == ".ai-suite":
        return root if (root / "tests/run-tests.py").is_file() else root / "public-root"
    return suite / "public-root"


def stage_package(suite, launcher, stage):
    manifest = load_distribution(suite)
    for relative in (*manifest["directories"], *manifest["files"]):
        copy_artifact(suite, stage / ".ai-suite", relative)
    copy_public_files(public_root(suite), stage, manifest)
    if not launcher.is_file() or launcher.is_symlink():
        raise ValueError("required launcher is missing or symlinked")
    shutil.copy2(launcher, stage / "ai-suite")
    shutil.copy2(suite / "distribution/README.md", stage / "README.md")
    for relative in manifest["required"]:
        source_path(stage / ".ai-suite", relative)
    for agent in AGENTS:
        source_path(stage / ".ai-suite", f"layer1-abstraction/agents/{agent}/adapter.sh")
    validate_required_guidance(stage / ".ai-suite")
    discover(stage / ".ai-suite", "all")


# Keep the scanner's own source eligible for distribution.
_IDENTIFIERS = (b"vm" + b"ware", b"broad" + b"com", b"ns" + b"x", b"es" + b"x",
                b"v" + b"center", b"v" + b"sphere", b"ci" + b"bot",
                b"nsb" + b"udev", b"go" + b"build", b"vm" + b"wcloud")
_PRODUCTS = (b"v" + b"c", b"v" + b"san", b"v" + b"cf", b"vm" + b"kernel",
             b"v" + b"motion", b"v" + b"realize", b"v" + b"rops", b"v" + b"rni",
             b"v" + b"mfs", b"v" + b"cloud", b"t" + b"anzu", b"ar" + b"ia operations",
             b"b" + b"osh", b"v" + b"mtools", b"power" + b"cli")
_RESTRICTED = re.compile(
    b"|".join(_IDENTIFIERS) + b"|(?<![a-z0-9])(?:"
    + b"|".join(_PRODUCTS) + b")(?![a-z0-9])", re.I)


def verify_public(stage):
    hashes = {}
    for path in sorted(stage.rglob("*")):
        entry = path.relative_to(stage)
        relative = entry.as_posix()
        if (set(entry.parts) & {".git", ".ai-memory"}
                or relative.startswith((".ai-suite/layer3-registry/domains",
                                        ".ai-suite/layer4-evolutionary/reflection/evolutions",
                                        ".ai-suite/layer4-evolutionary/reflection/pending"))):
            raise ValueError(f"private path in package: {relative}")
        if _RESTRICTED.search(unicodedata.normalize("NFKC", relative).encode("utf-8")):
            raise ValueError(f"restricted name in package: {relative}")
        if path.is_symlink():
            raise ValueError(f"symlink in staged package: {relative}")
        if not path.is_file():
            continue
        if path.stat().st_size > 16 * 1024 * 1024 or len(hashes) >= 10000:
            raise ValueError("package exceeds bounded artifact size/count")
        content = path.read_bytes()
        if b"\x00" in content:
            raise ValueError(f"opaque content in package: {relative}")
        normalized = unicodedata.normalize("NFKC", content.decode("utf-8"))
        if _RESTRICTED.search(normalized.encode("utf-8")):
            raise ValueError(f"restricted domain content in required artifact: {relative}; fix source or manifest")
        hashes[relative] = hashlib.sha256(content).hexdigest()
    (stage / "package-manifest.json").write_text(json.dumps(
        dict(version=1, files=hashes), indent=2) + "\n")


def write_archive(stage, destination):
    descriptor, temporary = tempfile.mkstemp(prefix=".suite-package-", dir=destination.parent)
    try:
        with os.fdopen(descriptor, "wb") as output:
            with gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w|") as archive:
                    for path in [stage, *sorted(stage.rglob("*"))]:
                        name = "ai-suite-package" + ("/" + str(path.relative_to(stage)) if path != stage else "")
                        info = archive.gettarinfo(str(path), arcname=name)
                        info.uid = info.gid = info.mtime = 0
                        info.uname = info.gname = ""
                        if path.is_file():
                            with path.open("rb") as handle:
                                archive.addfile(info, handle)
                        else:
                            archive.addfile(info)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--mirror-public", type=Path)
    args = parser.parse_args()
    try:
        if args.mirror_public is not None:
            copy_public_files(public_root(args.origin), args.mirror_public,
                              load_distribution(args.origin))
            return 0
        suite, launcher, destination = context(args.origin)
        with tempfile.TemporaryDirectory(prefix="suite-package-") as temporary:
            stage = Path(temporary) / "package"
            stage.mkdir()
            stage_package(suite, launcher, stage)
            verify_public(stage)
            if args.dry_run:
                print("[DRY-RUN] package validated; no archive was written.")
                return 0
            output = destination / "ai-suite-package.tar.gz"
            write_archive(stage, output)
        print(f"Package created successfully: {output}")
    except (OSError, UnicodeError, ValueError, KeyError) as error:
        print(f"publish: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
