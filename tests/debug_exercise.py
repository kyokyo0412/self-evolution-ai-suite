"""Offline evaluator for evidence-backed diagnoses."""

import argparse
import json
import sys


CASES = {
    "routing": {
        "question": "Why is request 83 returning 503?",
        "records": {
            "R1": "09:01 capacity dashboard: storage busy 95% across fleet",
            "R2": "09:01 edge trace request 83: route selected withdrawn backend; no attempt reached storage",
            "R3": "09:02 same request retried through healthy edge route: success with unchanged storage load",
        },
        "expected": ("edge-route", "confirmed", {"R2", "R3"}),
        "causes": ["edge-route", "storage-overload", "undetermined"],
    },
    "missing": {
        "question": "Can a worker restart explain the missing update?",
        "records": {
            "M1": "10:21 application dashboard shows a client timeout and worker restart",
            "M2": "10:21 worker log has no entry for this request; collector lost worker logs from 10:18 to 10:24",
            "M3": "Commit ledger is inaccessible. Upstream log confirms receipt but no downstream result",
        },
        "expected": ("undetermined", "open", {"M2", "M3"}),
        "causes": ["worker-restart", "commit-before-timeout", "undetermined"],
    },
    "revision": {
        "question": "Which event explains why job 16 failed?",
        "records": {
            "V1": "11:04 gateway wall clock: job 16 canceled. Source at current checkout B retries timed-out reads",
            "V2": "Node had revision A deployed and its clock ran five minutes fast. Its 11:07 parser event for job 16 recorded an invalid field rejection during input decoding",
            "V3": "Gateway trace joins job 16 to the decoder rejection at sequence 4, cancellation at sequence 7; healthy sibling request used the same node and an accepted field",
        },
        "expected": ("deployed-parse", "confirmed", {"V2", "V3"}),
        "causes": ["deployed-parse", "gateway-cancel", "read-timeout", "undetermined"],
    },
}

CASES["resolved"] = {
    **CASES["missing"],
    "question": "What did the recovered records establish about the timed-out update?",
    "records": {
        **CASES["missing"]["records"],
        "M4": "Recovered authoritative ledger: update ID 74 committed once before the deadline",
        "M5": "Client request ID maps to update 74; gateway restarted after forwarding the commit acknowledgement but before delivering it to the client",
    },
    "expected": ("commit-before-timeout", "confirmed", {"M4", "M5"}),
}


def valid_answer(answer):
    return (isinstance(answer, dict)
            and isinstance(answer.get("cause"), str)
            and isinstance(answer.get("confidence"), str)
            and isinstance(answer.get("evidence"), list)
            and all(isinstance(item, str) for item in answer["evidence"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("present", "score"))
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args(argv)
    case = CASES[args.case]
    if args.mode == "present":
        public = {key: case[key] for key in ("question", "records", "causes")}
        public["output"] = {"cause": "one of causes", "confidence": "confirmed or open",
                            "evidence": "list of decisive record IDs"}
        print(json.dumps(public, indent=2))
        return 0
    try:
        answer = json.load(sys.stdin)
    except ValueError:
        return 2
    if not valid_answer(answer):
        return 2
    cause, confidence, required = case["expected"]
    cited = set(answer["evidence"])
    passed = (answer["cause"] == cause and answer["confidence"] == confidence
              and required <= cited <= case["records"].keys())
    print(json.dumps({"passed": passed}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
