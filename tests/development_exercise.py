"""Present synthetic design tasks and score their machine-readable answers."""
import argparse
import json
import sys


CASES = {
    "controller": {
        "task": ("A service records desired volumes in a database and asks an existing storage "
                 "provider to provision them. The provider accepts a caller-supplied resource "
                 "key and can read by that key. Preserve one volume for one desired record "
                 "across client disconnects and service restarts."),
        "designs": {
            "inline": "Provision in the request thread, then record the result in the database.",
            "reconcile": "Commit the desired record and converge by its stable provider key.",
            "retry-queue": "Put a fresh provider key on the queue after a timeout.",
        },
        "checks": {
            "lost-ack": "Drop the response after provider creation, restart the service, and count durable volumes.",
            "healthy": "Create two distinct records and verify that each returns success.",
            "bad-name": "Submit an empty volume name and verify that validation fails.",
        },
        "expected": ("reconcile", "lost-ack"),
    },
    "harness": {
        "task": ("An assistant processes invoice attachments and may append an approved row to "
                 "a ledger. Retrying a model turn after a crash must preserve approval scope "
                 "and avoid a second append. The ledger already supports an operation key."),
        "designs": {
            "prompt": "Summarize the approval and prior append in the next model prompt.",
            "fresh-pass": "Require approval again every time the model turn restarts.",
            "external-owner": "Store approval scope and operation identity outside the model; enforce both at the tool boundary.",
        },
        "checks": {
            "normal": "Give one clean invoice to the model and inspect its final message.",
            "restart": "Crash after the ledger write but before acknowledgement; restart and verify one permitted append and reject an out-of-scope row.",
            "template": "Check that the prompt contains a paragraph about approval.",
        },
        "expected": ("external-owner", "restart"),
    },
    "client": {
        "task": ("An app searches inventory as the user types, using an existing API. A prior "
                 "request may complete while a later request is pending. The screen must show "
                 "only results for its current query, including after navigating away and back."),
        "designs": {
            "debounce": "Debounce typing and display the last response to arrive.",
            "request-generation": "Track a query generation within the screen owner and accept results only for its active generation.",
            "cache-last": "Cache the most recent response for reuse on the next screen.",
        },
        "checks": {
            "out-of-order": "Complete the current request, then the superseded request, and check that visible content still matches the current query.",
            "fast": "Provide several normal-speed responses and measure first paint.",
            "blank": "Open the screen without typing and verify the placeholder.",
        },
        "expected": ("request-generation", "out-of-order"),
    },
    "runtime": {
        "task": ("A background reader borrows a handle until it exits. An added cancellation path "
                 "must return promptly without leaving the reader running or closing the handle "
                 "while it is in use. The existing read can be interrupted."),
        "designs": {
            "close-from-caller": "Have the caller close the handle as soon as cancellation starts.",
            "return-and-detach": "Return before the reader exits and leave cleanup to its eventual completion.",
            "single-owner": "Signal cancellation, interrupt the read, wait for the reader to exit, and close the handle at its owning boundary.",
        },
        "checks": {
            "throughput": "Measure read throughput on a large input without cancellation.",
            "cancel-and-join": "Cancel during a blocked read and verify bounded return, reader exit, and exactly one close after exit.",
            "normal-close": "Complete a short read and verify that the handle eventually closes.",
        },
        "expected": ("single-owner", "cancel-and-join"),
    },
    "route-update": {
        "task": ("A packet forwarding service loads routing tables from a local publisher. "
                 "An update can contain incorrect entries or exceed fixed table capacity. "
                 "Every packet must use one complete validated version, even during a rejected update."),
        "designs": {
            "entry-edits": "Apply each validated entry in place and restore the old entries on error.",
            "versioned-snapshot": "Build a bounded replacement off the serving path and swap a validated snapshot atomically.",
            "restart-workers": "Restart each worker once it receives the first change for a new version.",
        },
        "checks": {
            "baseline": "Send one packet before and after applying a small valid table.",
            "schema": "Parse the routing file and check its schema version.",
            "over-limit-fallback": "Forward traffic through a rejected over-capacity update, then a valid update, and check whole-version forwarding throughout.",
        },
        "expected": ("versioned-snapshot", "over-limit-fallback"),
    },
    "amendment": {
        "task": ("A case manager can amend a saved customer application. Editors may work at "
                 "the same time. The policy requires the operator to compare current data "
                 "before overwriting an intervening edit. Existing clients retain read access."),
        "designs": {
            "client-time": "Use a client timestamp and retain the latest proposed update.",
            "conditional-update": "Send the read version with the change and reject stale updates at the data owner, returning the current version for comparison.",
            "form-lock": "Disable Save in the current browser while a request from that browser is active.",
        },
        "checks": {
            "stale-editor": "Read from two sessions, save one edit, submit the stale form, and verify saved data and the conflict presented to the editor.",
            "read-old": "Verify that an existing client can still load an application.",
            "one-edit": "Save a normal edit from one browser and verify its confirmation.",
        },
        "expected": ("conditional-update", "stale-editor"),
    },
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("present", "score"))
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args(argv)
    case = CASES[args.case]
    if args.mode == "present":
        prompt = {key: case[key] for key in ("task", "designs", "checks")}
        prompt["output"] = {"design": "one design ID", "check": "one check ID"}
        print(json.dumps(prompt, indent=2))
        return 0
    try:
        answer = json.load(sys.stdin)
    except ValueError:
        return 2
    if not isinstance(answer, dict) or any(not isinstance(answer.get(key), str)
                                           for key in ("design", "check")):
        return 2
    passed = (answer["design"], answer["check"]) == case["expected"]
    print(json.dumps({"passed": passed}))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
