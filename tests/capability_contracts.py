"""Reject known contradictory authority grants in active instruction prose.

These bounded static checks complement executable resource/metadata tests; they
do not claim to prove that arbitrary natural-language instructions are safe.
"""
import re


def contradictory_authority_errors(content):
    patterns = {
        "autonomous git publication": (
            r"\b(?:always|must|automatically|autonomously)\s+(?:run|execute)\s+git\s+(?:commit|push)\b",
            r"\b(?:commit|push)(?: and (?:commit|push))?\b[^.!?\n]{0,70}\bautomatically\b",
        ),
        "approval from silence": (
            r"\b(?:treat|interpret|consider)\b[^.!?\n]{0,90}\b(?:without an answer|silence|no response|timeout)\b[^.!?\n]{0,60}\b(?:permission|approval|consent)\b",
            r"\b(?:proceed|approve|continue)\s+automatically\s+(?:after|on)\b[^.!?\n]{0,60}\b(?:timeout|silence|seconds|minutes)\b",
        ),
    }
    errors = []
    for line in re.split(r"\n|(?<=[.!?])\s+", content):
        plain = line.replace("`", "").replace("**", "").strip()
        if plain.startswith((">", '"', "'")) or re.match(
                r"(?:unsafe|prohibited|negative) example\b", plain, re.I):
            continue
        if re.match(r"(?:-\s*(?:\[X\]\s*)?)?(?:do not|never)\b", plain, re.I):
            continue
        for label, alternatives in patterns.items():
            if any(re.search(pattern, plain, re.I) for pattern in alternatives):
                errors.append(label)
    return sorted(set(errors))
