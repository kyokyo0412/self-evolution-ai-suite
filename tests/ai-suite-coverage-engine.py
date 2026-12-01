#!/usr/bin/env python3
"""
AI Suite Coverage Engine
Estimates traced statement-line coverage for Bash/Python source files.
Bash parsing is heuristic; this report does not measure branch coverage or certification.
"""

import sys
import os
import re
import ast

TARGET_SOURCE_FILES = []

def is_executable_bash_line(line: str, in_heredoc: list, in_multiline: list, in_continuation: list) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    
    # Check heredoc transitions
    if in_heredoc:
        delimiter = in_heredoc[0]
        if stripped == delimiter:
            in_heredoc.pop()
        return False
    
    if in_continuation:
        if not stripped.endswith("\\"):
            in_continuation.pop()
        return False

    m = re.search(r'(?<!<)<<-?\s*[\'"]?([A-Za-z0-9_-]+)[\'"]?', stripped)
    if m and not (stripped.startswith('"') or stripped.startswith("'")):
        in_heredoc.append(m.group(1))
        return True
        
    # Check multi-line string / array transitions
    if in_multiline:
        mode = in_multiline[0]
        if mode == "quote" and "'" in stripped:
            in_multiline.pop()
        elif mode == "paren" and ")" in stripped:
            in_multiline.pop()
        return False
        
    if (re.search(r'=\(\s*$', stripped) or (re.search(r'=\(\s*"', stripped) and not stripped.endswith(')'))):
        if not re.search(r'<<\s*[\'"]?([A-Za-z0-9_-]+)[\'"]?', stripped):
            in_multiline.append("paren")
            return False
    if re.search(r'awk\s+\'', stripped) and stripped.count("'") % 2 != 0:
        in_multiline.append("quote")
        return True
    
    if stripped.startswith("#"):
        return False
    
    return is_bash_statement(stripped, in_continuation)


def is_bash_statement(stripped, in_continuation):
    # Pure syntax delimiters that do not represent independent statements.
    syntax_only = {
        "then", "else", "fi", "do", "done", "esac", "{", "}", ";;", "in",
    }
    if stripped in syntax_only:
        return False
    
    # Case pattern headers like 'enable)' or 'project|global|remote)' or 'all) ;;'
    if re.match(r'^[a-zA-Z0-9_\-*|\s\"\'\(\)]+\)\s*(;;)?$', stripped):
        return False
    
    # Function header declarations
    if re.match(r'^[a-zA-Z0-9_]+\s*\(\)\s*\{?$', stripped):
        return False

    if stripped.endswith("\\"):
        in_continuation.append(True)
        return True
        
    return True

def get_executable_lines_for_file(filepath: str) -> set:
    if not os.path.isfile(filepath):
        return set()
    
    executable = set()
    in_heredoc = []
    in_multiline = []
    in_continuation = []
    
    if filepath.endswith(".py"):
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            tree = ast.parse(content, filename=filepath)
            for node in ast.walk(tree):
                if isinstance(node, ast.stmt):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
                        continue
                    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        continue
                    executable.add(node.lineno)
            return executable
        except SyntaxError as error:
            raise ValueError(f"cannot estimate coverage for invalid Python: {filepath}") from error
            
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for idx, line in enumerate(f, start=1):
            if is_executable_bash_line(line, in_heredoc, in_multiline, in_continuation):
                executable.add(idx)
                    
    return executable

def parse_trace_log(trace_file: str, repo_root: str) -> dict:
    executed = {}
    if not os.path.isfile(trace_file):
        return executed

    repo_root_abs = os.path.abspath(repo_root)
    
    with open(trace_file, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            parts = line.strip().split(':')
            if len(parts) >= 2:
                raw_path = ':'.join(parts[:-1])
                raw_line = parts[-1]
                if not raw_line.isdigit():
                    continue
                lineno = int(raw_line)
                
                # Normalize path
                abs_path = os.path.abspath(raw_path)
                matched_target = None
                for target in TARGET_SOURCE_FILES:
                    norm_target = target.lstrip('./')
                    if abs_path.endswith(norm_target):
                        matched_target = target
                        break
                if matched_target:
                    rel_path = matched_target
                elif abs_path.startswith(repo_root_abs):
                    rel_path = os.path.relpath(abs_path, repo_root_abs)
                else:
                    rel_path = raw_path.lstrip("./")
                
                # Normalize leading dot-slash
                for target in TARGET_SOURCE_FILES:
                    if rel_path == target.lstrip('./') or rel_path == target:
                        rel_path = target
                        break

                if rel_path not in executed:
                    executed[rel_path] = set()
                executed[rel_path].add(lineno)
                
    return executed

def format_ranges(lines: set) -> str:
    if not lines:
        return "None"
    sorted_lines = sorted(list(lines))
    ranges = []
    start = sorted_lines[0]
    end = start
    for n in sorted_lines[1:]:
        if n == end + 1:
            end = n
        else:
            ranges.append(f"{start}-{end}" if start != end else f"{start}")
            start = end = n
    ranges.append(f"{start}-{end}" if start != end else f"{start}")
    return ", ".join(ranges[:15]) + ("..." if len(ranges) > 15 else "")

def source_inventory(repo_root):
    from pathlib import Path
    sources = Path(repo_root) / ".ai-suite"
    return ["ai-suite"] + sorted(
        str(path.relative_to(repo_root)) for path in sources.rglob("*")
        if path.suffix in (".sh", ".py") and path.is_file()
        and "tests" not in path.relative_to(sources).parts
        and not path.name.startswith("test"))


def print_totals(core, domain, summary_path=None):
    total = (core[0] + domain[0], core[1] + domain[1])
    rows = (("CORE FRAMEWORK (CLI + Layers 1, 2, 4)", "CORE", core),
            ("DOMAIN EXTENSIONS (Layer 3)", "DOMAIN", domain),
            ("TOTAL AGGREGATE", "TOTAL", total))
    metrics = []
    print("-" * 90)
    for label, key, (executed, covered) in rows:
        percent = covered / executed * 100 if executed else 0
        print(f"{label:<45} | {executed:<5} | {covered:<5} | {percent:>6.1f}% |")
        metrics.extend((f"{key}_EXEC={executed}", f"{key}_COVERED={covered}",
                        f"{key}_PERCENT={percent:.2f}"))
    print("=" * 90)
    if summary_path:
        with open(summary_path, "w") as summary:
            summary.write("\n".join(metrics) + "\n")


def main():
    repo_root = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    trace_file = sys.argv[2] if len(sys.argv) > 2 else os.path.join(repo_root, ".coverage_trace.log")
    global TARGET_SOURCE_FILES
    TARGET_SOURCE_FILES = source_inventory(repo_root)
    executed_map = parse_trace_log(trace_file, repo_root)
    core, domain = [0, 0], [0, 0]
    print("\n" + "=" * 90)
    print(f"{'Source File':<45} | {'Exec':<5} | {'Cov':<5} | {'% Cov':<7} | {'Missing Lines'}")
    print("-" * 90)
    for rel_file in TARGET_SOURCE_FILES:
        exec_lines = get_executable_lines_for_file(os.path.join(repo_root, rel_file))
        if not exec_lines:
            continue
        covered_lines = executed_map.get(rel_file, set()) & exec_lines
        n_exec, n_cov = len(exec_lines), len(covered_lines)
        counts = domain if "layer3-registry/domains" in rel_file else core
        counts[0] += n_exec
        counts[1] += n_cov
        percent = n_cov / n_exec * 100
        missing = format_ranges(exec_lines - covered_lines)
        print(f"{rel_file:<45} | {n_exec:<5} | {n_cov:<5} | {percent:>6.1f}% | {missing}")
    print_totals(core, domain, sys.argv[3] if len(sys.argv) > 3 else None)


if __name__ == "__main__":
    main()
