"""Rank bounded source and test candidates from an incremental lexical index."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from check_delivery import read, require


LANG = {suffix: lang for lang, suffixes in {
    "Python": ".py", "Go": ".go", "C": ".c .h", "C++": ".cc .cpp .hpp .cxx",
    "Java": ".java", "TypeScript": ".ts .tsx", "JavaScript": ".js .jsx",
    "Shell": ".sh .bash"}.items() for suffix in suffixes.split()}
SKIP = {"node_modules", "vendor", "target", "dist", "build", "__pycache__"}
DEFINITION = re.compile(
    r"(?:\b(?:class|interface|enum|struct|def|type|function|func)\s+(?:\([^)]*\)\s*)?"
    r"|\b(?:const|let|var)\s+)([A-Za-z_]\w*)"
    r"|(?:^|[;{}])\s*(?:[\w:*<>]+\s+)*([A-Za-z_]\w*)\s*\([^;{}]*\)\s*(?:const\s*)?\{")
IMPORT = re.compile(r'^\s*(?:from|import|#include|source|require)\s+(.{1,120})', re.M)
VERSION = "ai-suite-repo-map-v1"
BUILD_FILES = ("BUILD", "BUILD.bazel", "CMakeLists.txt", "Makefile", "go.mod",
               "pom.xml", "build.gradle", "package.json", "pyproject.toml")


def summarize(path, data):
    source = data.decode("utf-8", errors="replace")
    definitions = {a or b for line in source.splitlines() for a, b in DEFINITION.findall(line[:2000])}
    symbols = set(re.findall(r"\b[A-Za-z_]\w*\b", source))
    return dict(language=LANG[path.suffix], definitions=sorted(definitions),
                imports=IMPORT.findall(source)[:12], symbols=sorted(symbols))


def save(cache, doc):
    with tempfile.NamedTemporaryFile("w", dir=cache.parent, delete=False, encoding="utf-8") as stream:
        temp = Path(stream.name)
        try:
            json.dump(doc, stream)
            stream.close()
            temp.replace(cache)
        finally:
            temp.unlink(missing_ok=True)


def scan(root, cache):
    require(root.is_dir(), "Select a repository directory")
    old = {}
    if cache and (cache.exists() or cache.is_symlink()):
        require(not cache.is_symlink(), "Select a regular cache file")
        doc = read(cache)
        require(doc.get("format") == VERSION and doc.get("root") == str(root)
                and isinstance(doc.get("files"), dict), "Unowned or incompatible index")
        old = doc["files"]
    files, updated, skipped = {}, 0, 0
    for parent, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in SKIP]
        for name in names:
            file = Path(parent) / name
            if file.suffix not in LANG or file.is_symlink() or not file.is_file():
                continue
            if file.stat().st_size > 1_000_000:
                skipped += 1
                continue
            key = file.relative_to(root).as_posix()
            data = file.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            entry = old.get(key, {})
            if entry.get("digest") != digest:
                entry = dict(digest=digest, **summarize(file, data))
                updated += 1
            files[key] = entry
    if cache and old != files:
        save(cache, dict(format=VERSION, root=str(root), files=files))
    return files, updated, skipped


def locations(root, path, hits):
    file = root / path
    lines = []
    with file.open(encoding="utf-8", errors="replace") as stream:
        for number, line in enumerate(stream, 1):
            if hits.intersection(re.findall(r"\b[A-Za-z_]\w*\b", line)):
                lines.append(number)
                if len(lines) == 5:
                    break
    for parent in file.parents:
        builds = [str((parent / name).relative_to(root)) for name in BUILD_FILES
                  if (parent / name).is_file()]
        if builds or parent == root:
            return lines, builds


def lookup(args):
    require(1 <= args.limit <= 50, "Choose a limit from 1 to 50")
    files, updated, skipped = scan(args.root.resolve(), args.cache)
    terms = set(args.query.split())
    ranked = []
    for path, row in files.items():
        hits = terms.intersection(row["symbols"])
        if hits:
            definitions = terms.intersection(row["definitions"])
            test = bool(re.search(r"test|spec", path, re.I))
            priority = int(test) if args.phase == "test" else len(definitions)
            ranked.append((-priority, -len(hits), not test, path,
                           dict(path=path, language=row["language"], test=test,
                                definitions=sorted(definitions), matches=sorted(hits),
                                imports=row["imports"][:3])))
    selected = [item[-1] for item in sorted(ranked)[:args.limit]]
    for item in selected:
        item["lines"], item["build"] = locations(args.root.resolve(), item["path"], set(item["matches"]))
    return dict(status="CANDIDATES", indexed=len(files), updated=updated, oversized=skipped,
                matched=len(ranked), files=selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("query")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--phase", choices=["implementation", "test"], default="implementation")
    args = parser.parse_args()
    try:
        print(json.dumps(lookup(args)))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
