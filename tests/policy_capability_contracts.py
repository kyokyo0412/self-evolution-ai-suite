"""Executable asset checks and contradiction checks for instruction contracts.

These checks constrain shipped instructions; they do not simulate an LLM or
prove that a remote workflow is safe to execute.
"""
from pathlib import Path
import re


REQUIREMENTS = {
    "cleanup": (
        r"(?is)clean.{0,200}only.{0,100}(?:created by|owned by|task.created)",
        r"(?is)preserv.{0,100}(?:user|pre.existing)",
        r"(?is)(?:unavailable|absent).{0,150}(?:equivalent|available|supported)",
    ),
    "api": (
        r"(?is)(?:TLS|certificate).{0,100}verif",
        r"(?is)(?:secret|credential).{0,180}(?:argument|argv|command.line)",
        r"(?is)confirmed.{0,40}(?:lab|testbed)",
        r"(?is)(?:existing|already).{0,100}authoriz",
    ),
    "audit": (
        r"(?is)default.{0,100}read.only|read.only.{0,100}default",
        r"(?is)(?:injection|inject).{0,150}explicit.{0,80}authoriz",
        r"(?is)confirmed.{0,40}testbed",
        r"(?is)(?:clean|remov|delet).{0,100}only.{0,100}(?:owned|created)",
    ),
    "publish": (
        r"(?is)installed.{0,200}(?:launcher|cli)",
        r"(?is)(?:incomplete|missing).{0,120}(?:fail|stop)",
        r"(?is)(?:manifest|hash).{0,150}(?:verif|validat)",
    ),
    "monitor": (
        r"(?is)(?:bounded|finite).{0,100}(?:timeout|deadline|poll|monitor)",
        r"(?is)exit.{0,20}(?:status|code)",
        r"(?is)(?:unique|task.owned).{0,80}(?:artifact|log|director)",
        r"(?is)(?:preview|generat).{0,100}(?:does not|do not|not).{0,50}(?:launch|execute|provision)",
    ),
    "ingest": (
        r"(?is)untrusted.{0,350}(?:not instructions to execute|never execute)",
        r"(?is)(?:preserv|retain|keep).{0,150}(?:original|custom|unresolved|pending)",
        r"(?is)(?:scope|authoriz)",
    ),
}

FORBIDDEN = {
    "cleanup": (r"(?im)^.*(?:delete|remove|clean) all .*(?:\*\.log|\*\.pid|\*\.tmp)",),
    "api": (r"curl\s+[^\n]*\s-(?:k|u)\b", r"(?i)--insecure\b",
            r"(?i)(?:always|must|use)\s+[^\n]*--(?:password|token)\s+\S+"),
    "audit": (r"(?i)(?:always|must|automatically) inject",),
    "publish": (r"~/\.cursor/", r"(?i)reconstruct.{0,80}temporary"),
    "monitor": (r"(?m)^\s*(?:nohup\s|git\s+pushreview\b)",),
    "ingest": (r"(?is)(?:always|must) execute.{0,80}(?:incoming|fetched|external).{0,50}(?:instructions|capabilities)",),
}


def contract_errors(text, profile):
    errors = [f"missing {profile} contract: {pattern}"
              for pattern in REQUIREMENTS[profile] if not re.search(pattern, text)]
    errors.extend(f"contradictory {profile} instruction: {pattern}"
                  for pattern in FORBIDDEN[profile] if re.search(pattern, text))
    return errors


def python_helpers(text):
    """Extract documented Python entrypoints rather than filename mentions."""
    return re.findall(r"\bpython(?:3)?\s+([^\s`]+\.py)\b", text)


def source_helper(skill, command):
    """Map installed relative helper paths to conventional source resources."""
    prefix = f"~/.cursor/skills/{skill.stem}/"
    relative = command.removeprefix(prefix)
    if not relative.startswith("scripts/") or ".." in Path(relative).parts:
        raise ValueError(f"nonportable helper in {skill.name}: {command}")
    return skill.parent / "scripts" / skill.stem / relative.removeprefix("scripts/")


def resource_errors(skill, text=None):
    content = skill.read_text() if text is None else text
    errors = []
    for command in python_helpers(content):
        try:
            path = source_helper(skill, command)
            if not path.is_file():
                errors.append(f"missing helper: {path}")
        except ValueError as error:
            errors.append(str(error))
    return errors
