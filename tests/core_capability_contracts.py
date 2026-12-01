"""Deterministic instruction contracts; these checks do not evaluate model behavior."""
from pathlib import Path
import re
import shlex


ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / ".ai-suite/layer3-registry/core"
COGNITIVE = ROOT / ".ai-suite/layer2-cognitive"


def require_patterns(content, requirements):
    return [name for name, pattern in requirements.items()
            if not re.search(pattern, content, re.I | re.S)]


def compiler_errors(content):
    errors = require_patterns(content, {
        "draft mode": r"draft.{0,100}(?:mode|prompt).{0,250}(?:do not execute|without execut)",
        "inline authorization": r"inline.{0,250}already.{0,100}authoriz.{0,200}(?:continue|execute)",
        "material unknowns": r"(?:missing|unknown).{0,150}(?:essential|material).{0,200}(?:ask|clarif)",
    })
    if re.search(r"execute the compiled prompt only if explicitly instructed|do not execute the output prompt unless", content, re.I):
        errors.append("unconditional execution reauthorization")
    return errors


def review_errors(content):
    errors = require_patterns(content, {
        "requested diff": r"(?:requested|user).{0,100}(?:diff|revision|target).{0,250}(?:precedence|select|honor|use)",
        "staged diff": r"staged.{0,100}git diff --cached",
        "read-only boundary": r"(?:read.only|report.only).{0,250}(?:disposable|do not modify|never modify)",
        "contextual finding": r"(?:reproducible|verified).{0,100}(?:impact|failure|finding)",
    })
    if re.search(r"skip lockfiles|mandatory lowercase normalization|50.char limit", content, re.I):
        errors.append("unconditional review heuristic")
    return errors


def lifecycle_commands(content):
    commands = {}
    for line in content.splitlines():
        match = re.match(r"\|\s*(Enable / Update|Disable / Remove|Collect Local)\s*\|\s*`([^`]+)`", line)
        if match:
            commands[match[1]] = shlex.split(match[2])
    return commands


def lifecycle_errors(content):
    commands = lifecycle_commands(content)
    errors = []
    for operation in ("Enable / Update", "Disable / Remove", "Collect Local"):
        command = commands.get(operation, [])
        if "--agent" not in command or "$agent" not in command:
            errors.append(f"{operation}: explicit agent selection")
    collect = commands.get("Collect Local", [])
    if collect[:5] != ["bash", "ai-suite", "evolve", "collect", "--local"]:
        errors.append("collection dispatch")
    errors.extend(require_patterns(content, {
        "scope resolution": r"(?:resolve|identify|confirm).{0,150}(?:scope|agent)",
        "dry-run": r"--dry-run",
        "remote ownership": r"(?:remote|host).{0,150}(?:evolve-collect|remote-suite)",
    }))
    return errors


def bounded_errors(content):
    errors = require_patterns(content, {
        "bounded recovery": r"(?:three|3).{0,100}fail.{0,200}(?:bounded|budget|blocker)",
        "honest closure": r"(?:failed|blocked).{0,200}(?:incomplete|unchecked|remaining|not complete)",
        "authority": r"(?:authorization|approval|user scope)",
        "dynamic tracking": r"update.{0,60}to.do list.{0,60}new issues",
        "scoped continuation": r"continue outstanding work within authorization",
    })
    if re.search(r"do not stop while any|all \[.?\] remains|zero user intervention", content, re.I):
        errors.append("unconditional completion loop")
    return errors


def template_errors(content):
    errors = []
    if re.search(r"`/document/|\[password|password OR|skill will cover all five|ls .*\| xargs", content, re.I):
        errors.append("unsafe or unverifiable template contract")
    if "ai-suite-architect" in content and not re.search(r"(?:available|installed|Cursor.only)", content, re.I):
        errors.append("unavailable specialist dependency")
    return errors


def documentation_scope_errors(content):
    errors = require_patterns(content, {
        "essential scope": r"(?:missing|clarif).{0,100}essential.{0,100}scope",
        "user output choice": r"(?:explicit|request).{0,150}(?:output|chat.only|location)",
        "unknown evidence": r"UNKNOWN",
        "source authority": r"(?:not source/configuration changes|not application code|not source.*changes|not application code or configuration|do not modify any code)",
        "actual validation": r"(?:actual|available|run relevant).{0,100}(?:checks|commands|test|build)",
    })
    if re.search(r"do not pause or prompt the user for missing details|do not pause for user inputs before", content, re.I):
        errors.append("essential clarification forbidden")
    return errors


def bazel_errors(content):
    errors = require_patterns(content, {
        "target identity": r"(?:target|label).{0,150}(?:release|distribution).{0,100}architecture",
        "runtime evidence": r"(?:ELF|NEEDED|readelf|linkage|interpreter)",
        "conditional libc": r"libc6[^\n]{0,150}(?:only|when|if)|(?:only|when|if)[^\n]{0,150}libc6",
        "unknown mapping": r"(?:unknown|unverified|unresolved)",
        "analysis authority": r"(?:do not install|not permission to install|installation requires)",
    })
    if re.search(r"do not omit libc6|always (?:include|add).*libc6", content, re.I):
        errors.append("invented unconditional runtime dependency")
    return errors
