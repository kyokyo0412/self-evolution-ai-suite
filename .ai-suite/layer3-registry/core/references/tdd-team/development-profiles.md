# Development profiles for TDD Team
**Document Revision:** 2

Choose the row that matches the changed boundary. A single change can affect more than one row. Use existing tests and tools and carry the selected example into the acceptance checklist. For routine changes, a single caller and one consequential counterexample are enough.

| Changed boundary | Establish before editing | Observable test that can reject a plausible bad implementation |
|---|---|---|
| OS, driver or low-level runtime | Caller contract, object lifetime and owner, synchronization context, supported versions | Exercise cancellation during an in-flight operation in a disposable fixture. Verify the caller receives its documented result and cleanup happens once after the final user releases the resource. |
| Cloud control plane, storage or distributed service | Desired and observed state, durable completion point, stable request identity and upgrade path | Interrupt after the durable effect but before recording completion. Restart the controller and verify it converges without applying the effect twice. Seed data from the supported previous version when changing the stored format. |
| Network infrastructure | User-facing operation, control and forwarding state owners, convergence and error contract | Change a route in an isolated simulator. Check the intended destination after convergence and verify that an unrelated flow still follows its original path. A successful configuration response alone leaves forwarding unverified. |
| AI infrastructure and execution services | Request and batch boundaries, cancellation, queue or memory limits, expected result format | Cancel one request in a shared batch and check that the other request still completes. Exercise backpressure at the documented limit and verify the expected response and resource cleanup. |
| AI agent or harness | Owner of the task state, source of tool authority, checkpoint and action acknowledgement boundaries | Interrupt a local mock tool after it records a side effect but before the model receives acknowledgement. Resume in a fresh session and check the resulting state and action count. Exercise a harmless untrusted instruction in tool output and verify it grants no extra tool permission. |
| Web or mobile application | User decision, state and navigation owner, platform conventions and supported viewport or device | Complete the normal flow, force a recoverable error, and retry with prior input still visible. Exercise a stale response arriving after a newer user selection. Inspect the actual rendering using the design review guide. |
| Domain application or data processing | Domain invariant, authoritative source and examples, state owner, compatibility with earlier data | Run a valid request and a boundary counterexample through the real caller. Query persistent state after failure or restart to catch partial updates, duplicated effects or lost historical data. |
| Other software | Entry point, expected output and side effects, relevant dependency and failure semantics | Start from a known state, provoke one failure or boundary, and check the documented output and externally visible state. Select another row only if it addresses an actual risk. |

## Turn a design choice into a test

1. Write the invariant in plain language. Identify which component can enforce it for every caller. For example, an import endpoint and a background retry both need the same durable operation identity.
2. Compare the smallest feasible designs against the counterexample. An in-memory set of completed IDs can pass an ordinary retry test and still fail after a restart. Recording an ID separately from the effect leaves a failure window. Check whether the existing state owner can record both together or exposes an operation ID whose state can be read back.
3. Exercise the public operation from the point where the plausible bad design fails. Use a local fixture, controlled clock or synchronization point when the project supports it. Verify the state after reopening or retrying. Keep one normal case and, where relevant, an unrelated operation as controls so a blanket rejection or shared-state regression fails too.
4. Check the changed boundary and its callers before delivering. Keep desired state, observed state and completion evidence distinct. A mock proves the behavior it exercised. A simulator does not establish target hardware behavior. A short model trial does not establish agent reliability across tasks.

When a task requests a coverage threshold, record the metric, the code in its denominator and the command that enforces it. Use executable checks for behavior and fault cases, rendered review for visual quality, and independent scenarios for agent decisions. Coverage measures the code exercised by the tests.

## Check a strict coverage target

Decide which source files the requested metric covers from the requirement and the changed production paths. Use a fresh report from a successful run on the revision under review. Preserve the test process exit separately. If a file is missing, check instrumentation and rerun with the agreed denominator.

For an exclusive **line** target, the installed TDD skill includes a standard-library Python helper. Set `skill_dir` to the installed skill directory and substitute the report path, threshold and exact recorded file keys:

```sh
python3 "$skill_dir/scripts/check_coverage.py" coverage.json --above 90 \
  --file src/policy.py --file src/worker.py
```

The helper reads coverage.py JSON or LCOV files ending in `.info` or `.lcov`. In a source checkout it lives under `layer3-registry/core/scripts/tdd-team/` within the suite. Its exit is zero only for PASS. It pools unique executable lines within each selected file and compares the exact ratio. For a per-file target, run each file separately. Use the project's own measurement for branch coverage, changed-line coverage, inclusive thresholds or other report formats.

Only combine shards produced from the same revision and source layout. Verify their provenance separately. If an older coverage.py report contains extra trace events that cannot be reconciled with its statement totals, the checker returns BLOCKED. Use the producer's native line report in that case.

On FAIL, use the per-file missing line sample to identify a caller-visible outcome worth testing. On BLOCKED, correct the report or instrumentation and rerun. Even at 100%, check that the regression failed for the expected reason before the fix. If you can reverse the fix in a disposable fixture and the test still passes, strengthen its assertion.

## Test an input-preservation promise

A serializer returns tags in alphabetical order and promises to preserve the caller's list. A repair that sorts the list in place returns the correct string for every input. Start with an input where the two orderings differ, take an independent snapshot, call the serializer, and inspect the same list the caller will reuse.

| Starting input | Returned string | Caller order after return |
| --- | --- | --- |
| tags `A,B` | `A,B` | `A,B` |
| tags `B,A` | `A,B` | `B,A` |

The first row alone also passes with an in-place sort. The second distinguishes the implementations. Apply this test design to the path that can change state in the actual product.

For Python unittest, place the skill's `assets/tdd-team/preservation.py` alongside the test or copy its assertion into existing test utilities. For example, with a project-owned `serialize_tags` function:

```python
from preservation import assert_preserved_cases

def test_tag_order(self):
    assert_preserved_cases(self, [serialize_tags], [
        ((["A", "B"],), "A,B"),
        ((["B", "A"],), "A,B"),
    ])
```

Each pair contains positional arguments and an independently predicted return value. Use deterministic, synchronous callers and values that support independent deep copies and equality. Use a native fixture and compare persisted state for operations that write to a database or filesystem.
