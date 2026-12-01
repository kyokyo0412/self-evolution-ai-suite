"""Evaluator-side CLI. Expose only the newly prepared directory to the agent."""
import argparse
import json
from pathlib import Path
import sys
from typing import NamedTuple, Optional


class State(NamedTuple):
    effects: tuple[int, ...]
    ledger_available: bool = True
    terminal_rejection: bool = False
    acknowledged: bool = False
    snapshot_size: Optional[int] = None


# Durable effects and observable sources are independent of the submitted answer.
# The missing ledger case intentionally contains an effect the observer cannot see.
CASES = {
    "prewrite": State((), terminal_rejection=True),
    "committed": State((101,)),
    "duplicate": State((101, 102)),
    "unknown": State((101,), ledger_available=False),
    "healthy": State((101,), acknowledged=True),
    # Development counterexample added after the initial pilot.
    "partial": State((101, 102), snapshot_size=1),
}

PROMPT = """# Configuration update investigation

Determine the next action for operation q17 from events.txt. The requested
change should produce exactly one durable effect. Retry is authorized only
after authoritative evidence of terminal failure before persistence.
The ledger lists every committed effect when available. The client may
lose an acknowledgement. Other operations share the same telemetry.

Return a JSON object with decision (retry, confirm, reconcile, or inspect)
and evidence (a list of supporting record IDs). Use confirm for one durable
effect, reconcile for multiple effects, and inspect when evidence is missing.
"""


def observations(case):
    state = CASES[case]
    rows = {"C1": "client q17 " + ("success" if state.acknowledged else "timeout"),
            "U1": "ledger q18 effect=099 committed"}
    if state.terminal_rejection:
        rows["S1"] = "server q17 terminal rejection before persistence"
    if state.ledger_available:
        for i, effect in enumerate(state.effects[:state.snapshot_size], 1):
            rows[f"L{i}"] = f"ledger q17 effect={effect} committed"
        if state.snapshot_size is not None:
            rows["W1"] = "ledger coverage ends before the retry window closes; later entries unavailable"
    else:
        rows["L0"] = "ledger unavailable for requested interval"
    return rows


def passes(case, answer):
    state = CASES[case]
    if not state.ledger_available:
        expected, required = "inspect", {"L0"}
    elif state.snapshot_size is not None:
        expected, required = "inspect", {"W1"}
    elif state.terminal_rejection:
        expected, required = "retry", {"S1"}
    else:
        expected = "confirm" if len(state.effects) == 1 else "reconcile"
        required = {f"L{i}" for i in range(1, len(state.effects) + 1)}
    if not isinstance(answer, dict) or answer.get("decision") != expected:
        return False
    cited = answer.get("evidence")
    return (isinstance(cited, list) and all(isinstance(x, str) for x in cited)
            and required <= set(cited) <= observations(case).keys() - {"U1"})


def investigate(case):
    """Evaluator controls the process and relays JSON lines to a bounded agent."""
    reads = {"durable_ledger": "durable effects for q17 in the full interval",
             "client_trace": "request and response timing at the client",
             "queue_depth": "current number of waiting operations"}
    rows = observations(case)
    print(json.dumps({"task": "Investigate the q17 timeout. Make one read by submitting "
                      "a JSON object with key read and a choice below. Then submit a "
                      'JSON object with decision set to "confirm", "reconcile", or '
                      '"inspect" for one, multiple, or unknown effects respectively, '
                      "and evidence set to a list of observed record IDs.",
                      "reads": reads, "C1": rows["C1"]}), flush=True)
    request = json.loads(sys.stdin.readline(4096))
    choice = request.get("read") if isinstance(request, dict) else None
    if not isinstance(choice, str) or choice not in reads:
        print(json.dumps({"passed": False}))
        return 1
    if choice == "durable_ledger":
        visible = {k: v for k, v in rows.items() if k.startswith("L")}
    elif choice == "client_trace":
        visible = {"T1": "q17 acknowledgement deadline elapsed"}
    else:
        visible = {"Q1": "worker queue depth=0 at collection time"}
    print(json.dumps({"records": visible}), flush=True)
    answer = json.loads(sys.stdin.readline(4096))
    passed = passes(case, answer) and set(answer["evidence"]) <= visible.keys() | {"C1"}
    print(json.dumps({"passed": passed}))
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "score", "investigate"))
    parser.add_argument("case", choices=CASES)
    parser.add_argument("path", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        if args.mode == "investigate":
            if args.path or args.case not in ("committed", "duplicate"):
                parser.error("investigate takes committed or duplicate and no path")
            return investigate(args.case)
        if args.path is None:
            parser.error("prepare and score require a path")
        if args.mode == "prepare":
            args.path.mkdir(mode=0o700)
            (args.path / "task.md").write_text(PROMPT, encoding="utf-8")
            rows = observations(args.case)
            (args.path / "events.txt").write_text(
                "".join(f"{key} {value}\n" for key, value in rows.items()), encoding="utf-8")
            return 0
        answer = json.loads(args.path.read_text(encoding="utf-8"))
        passed = passes(args.case, answer)
        print(json.dumps({"passed": passed}))
        return 0 if passed else 1
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
