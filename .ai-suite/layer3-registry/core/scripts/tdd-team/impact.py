"""Find candidate Python callers across explicitly selected source files."""
import argparse
import ast
from collections import defaultdict, deque
import json
from pathlib import Path

from check_delivery import require


def imports(tree):
    aliases = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and not node.level:
            for item in node.names:
                aliases[item.asname or item.name] = f"{node.module}.{item.name}"
        if isinstance(node, ast.Import):
            for item in node.names:
                aliases[item.asname or item.name.split(".")[0]] = (
                    item.name if item.asname else item.name.split(".")[0])
    return aliases


def index(root, files):
    callers = defaultdict(set)
    definitions = {}
    for file in files:
        path = (root / file).resolve()
        require(path.is_relative_to(root) and path.suffix == ".py", f"Select local Python files: {file}")
        module = ".".join(path.relative_to(root).with_suffix("").parts)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=file)
        aliases = imports(tree)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            owner = f"{module}.{node.name}"
            definitions[owner] = f"{file}:{node.lineno}"
            for call in ast.walk(node):
                if isinstance(call, ast.Call):
                    head, dot, tail = ast.unparse(call.func).partition(".")
                    target = aliases.get(head, f"{module}.{head}") + dot + tail
                    callers[target].add(owner)
    return callers, definitions


def impact(root, files, symbol):
    callers, definitions = index(root, files)
    require(symbol in definitions, f"Unknown top-level function {symbol}")
    pending, seen, found = deque([symbol]), {symbol}, []
    while pending:
        for name in sorted(callers[pending.popleft()] - seen):
            seen.add(name)
            pending.append(name)
            found.append(name)
    return dict(status="CANDIDATES", callers=found,
                tests=[name for name in found if name.split(".")[-1].startswith("test_")],
                locations={key: definitions[key] for key in sorted(seen)},
                limits="Selected files and top-level functions only. Verify dynamic dispatch separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("symbol")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    try:
        print(json.dumps(impact(args.root.resolve(), args.files, args.symbol)))
    except (OSError, ValueError, SyntaxError, RuntimeError) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
