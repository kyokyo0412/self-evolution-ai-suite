# Development profiles for TDD Team
**Document Revision:** 10

## Delivery record

Use the existing checklist as the source of IDs. Set `skill_dir` to the installed TDD Team directory. Keep the three files together in a disposable workspace containing the relevant source, tests and run artifacts. Paths below are relative to the results file's directory. Use an existing project evidence directory or temporary copy when the repository excludes generated records. Never overwrite unrelated files.

### Discover and challenge

Walk one real task from the user's starting state to the result they can observe. Ask what must survive failure, repetition or restart. Classify each required outcome as `explicit` from the request, `implicit` when the goal cannot work without it, or `derived` from a verified interface or domain rule. Cite the source. Leave optional enhancements outside the required set. Resolve competing interpretations from the actual caller or ask when the decision changes the result and evidence is missing.

Take a second pass as a skeptical reviewer. Find the cheapest implementation that appears to work but violates the goal. Check for conflicts between outcomes, affected users and missing failure behavior. Resolve each challenge with a distinguishing observation. Leave unresolved decisions open. Save the accepted baseline as `requirements.json` and change it only when the contract changes.

```json
{"R1":{"kind":"explicit","source":"Story 4","actor":"Operator","goal":"Reset saved filters","acceptance":"Reload shows all records","counterexample":"Only the visible field clears","resolution":"Save red, reset, then reload in a fresh tab"}}
```

### Decompose and simulate

Set optional `priority` on leaves when work competes. The queue orders
`integrity` before `core` (default), then `refinement`. A prerequisite
inherits the urgency of its most urgent dependent. For example, prepare a
snapshot before testing rollback, then implement the ordinary save path,
then refine spacing. A required visual or interaction outcome belongs in
`core`. Ordering never removes a required check. NEXT includes the actor,
goal, acceptance, counterexample and resolution for the selected leaf.

In `design.json`, use one root per original ID. Sketch all roots before drilling into the riskiest branch. Split a function when it crosses ownership boundaries or has independently testable outcomes. Give each child a unique ID, owner and action. Stop at one observable behavior with one owner. Omit children at a leaf. Reuse shared implementation paths across distinct cases.

Before coding, trace a concrete input through the owner. Predict success, interrupt the operation at its failure boundary, then predict the next visible state and retry. If two paths conflict, revise the design and replay. Apply this to each consequential branch.

```json
{"R1":{"id":"reset","owner":"Toolbar","action":"Reset filters","start":"Saved red","input":"Click Reset","success":"Reload shows all records","failure":"Storage refuses deletion","recovery":"Retain red and allow retry","children":[{"id":"delete","owner":"FilterStore","action":"Remove saved key"},{"id":"refresh","owner":"Toolbar","action":"Refresh after acknowledgement"}]}}
```

### Trace delivery

For JUnit workflows, [map each leaf before freezing](engineering-gate.md#trace-each-delivery-leaf)
and include its planned `selector` in each result below. Use the controller or
quality gate for the final comparison with captured tests. The standalone
record check covers structure and files only.

Use the returned leaf map to resume one case at a time. In `results.json`, record actual observations and project-relative files under the results directory. Include the test selector and failure or recovery observation in the run log. Replace all illustrative data below with real results. A shared integration test may cover multiple leaves when its assertions distinguish them.

```json
{
  "delete":{"implementation":"store.py","test":"test_reset.py","evidence":"run.log","observed":"Fresh tab found no stored key","build":"B","status":"PASS"},
  "refresh":{"implementation":"toolbar.py","test":"test_reset.py","evidence":"run.log","observed":"Rejected delete retained red and retry restored all rows","build":"B","status":"PASS"}
}
```

Run one command at the corresponding stage. Supply an independently identified build including local edits. A blocked stage keeps dependent claims open. Continue independent work.

```sh
python3 "$skill_dir/scripts/check_delivery.py" requirements.json
python3 "$skill_dir/scripts/check_delivery.py" requirements.json design.json
python3 "$skill_dir/scripts/check_delivery.py" requirements.json design.json results.json --build B
```

Only a delivery-stage PASS covers the complete record. The checker validates structure, ID coverage, reported build and local files. It cannot detect an omitted initial requirement, judge the simulation, authenticate a log or run the product. Keep the original functional, design and regression checks.

## Resume an interrupted change

Read the current request and checklist. Keep this short handoff in the active row.

`Outcome ID | last observation and build | remaining uncertainty | next check`

Suppose saved filters must survive a reload and Reset must clear them permanently. A save test passed on build A. A styling change on build B replaced the toolbar. Reset clears the screen, but the stored value may still exist.

1. Reopen both rows because both actions use the replaced toolbar. Check the current diff and running build.
2. Save a distinctive value through the actual control. Reload and verify that value. A default value could hide a broken save.
3. Reset, reload again and verify that the value stays cleared. If it returns, inspect storage before reload to distinguish a failed delete from a stale read.
4. Record each result separately. If reload is unavailable, record the visible change and leave persistence unverified. Resume at the first unresolved dependency.

## Resume one function

Use the same directory and filenames as the delivery record. Add `"depends":["delete"]` to a leaf that needs the delete leaf. The queue resolves prerequisites across the record regardless of list order. Split circular responsibilities before coding. A small independent change needs no extra files.

```sh
python3 "$skill_dir/scripts/focus.py" . --build B
```

Use a build ID that changes with the code under review. The queue reads the three records without writing them. Keep results absent until the first observation. A partial results object can contain only attempted IDs. Preserve previous runs in the project's test history. Read the returned owner and acceptance condition, then load only the relevant caller, constraint and check.

| Step | Action |
|---|---|
| implement | Reproduce the counterexample and complete one end-to-end path. |
| replay | Check current state first, then rerun the original assertion on this build. Avoid repeating an unacknowledged write. |
| diagnose | Record the symptom, two explanations and an observation that would distinguish them. Run the probe. |
| repair | Apply the smallest supported fix. Rerun the failed case and its nearest valid neighbor. Replace stale diagnosis and review fields on the next attempt. |
| challenge | Test the implementation against a false positive. Record a review on this result only. |
| resolve-review | Reproduce and repair the finding or document decisive contrary evidence. Review again. |

For example, a failing result can carry the following `diagnosis` object. If the observation cannot distinguish the causes, keep the question open and select a different probe before recording a repair.

```json
{"first":"Cached view","alternative":"Failed deletion","probe":"Read storage before reload","observation":"Key remained after reset","next_action":"Inspect delete acknowledgement"}
```

On a passing row, add a `review` object. Challenge correctness, recovery and any applicable usability or design risk. Use a separate reviewer when available and authorized. Otherwise disclose self-review. Exercise a disposable fault or compare an actual known failing run with the repaired run.

```json
{"fault":"Only clear the displayed text","check":"Reload a fresh tab","finding":"The old build restored red. The repaired build returned all rows.","verdict":"PASS"}
```

An unavailable prerequisite gets a current `BLOCKED` row with its reason in `observed`. Work on independent rows, then resolve deferred IDs. A stale build reopens observations. Recheck dependencies after a correction. `NEXT` is work remaining, even though the query succeeded. Only `READY` includes the delivery record checks. Inspect the referenced files and actual output before closure.

## Retrieve engineering evidence

Inspect `conflicts` alongside `matches`. A literal sequence matching the entire
disqualifier moves a suggestion to conflicts. Check context and negation manually.
Equivalent rule, applicability and exception text occupy one result slot.
Search results cannot prove applicability. Verify a candidate with the current
caller and a counterexample before adding it to a delivery decision.

Start with `python3 "$skill_dir/scripts/recall.py" "retry timeout"` to search the installed examples. These are candidate rules. Read the cited file under the scripts directory and compare its assumptions with the current case. A benchmark scenario is a suggested probe, not measured performance.

Search the local caller and tests first. Use the installed memory search with the active agent and a narrow component or symptom when available. Treat results as leads. Compare the source revision, failure trigger and current contract. Reject a contradicted rule and record the counterexample. Skip unrelated history.

For recurring work, curate a project-local JSON object from verified observations within the allowed workspace. Each entry needs an applicability condition, a disqualifier and a nonempty local source below the bank directory. Keep private logs and credentials out of reusable notes.

```json
{"job-retry":{"rule":"Read job status before retry","applies":"Lost acknowledgement after submission","invalid_if":"Caller supplied a fresh request ID","source":"tests/retry.md"}}
```

Run `python3 "$skill_dir/scripts/recall.py" knowledge.json "job retry"`. Inspect up to three word matches. Read the original source before using a rule. Record the selected source and why it applies in the existing checklist. No match means return to direct investigation.

After a verified fix, review the rule with a counterexample and save a sanitized draft in the same directory as the proposed bank. Use the object shape above and a small independent evidence file. Run `python3 "$skill_dir/scripts/recall.py" knowledge-v2.json --capture draft.json`. Capture requires a new destination. It records a digest of each source. A changed or missing source suppresses that match until reviewed again. Revalidate retained entries when building a new version. Older unpinned banks remain searchable. Never promote a candidate automatically.

## Compare agent runs

Use `scripts/benchmark_cases.json` as a versioned set of prompts and observable checks. Give each fresh agent only the prompt and identical starting fixtures. Keep the evaluator's checks separate. Match the model, sampling settings, case inputs, seed or paired trial ID, tool access and per-case token budget. Compare the bare agent, baseline suite and candidate pairwise. Use independent authorized executions and fresh workspaces. Never manufacture a run from the examples.

```sh
python3 "$skill_dir/scripts/benchmark.py" --template
python3 "$skill_dir/scripts/benchmark.py" baseline.json candidate.json
```

Save the template's `run` object for each trial. Fill in model, seed and suite revision as strings, budget and actual per-case tokens as positive integers, and evidence paths under the run directory. Use separate captured logs for each side. Judge each boolean against the running result or test trace. Missing evidence stays unscored. Compare lost and gained checks, tokens and repeat variability. Any lost check takes precedence over gains. Unchanged scores do not establish an improvement. Repeat promising changes on independent paired trials and inspect failures before recommending adoption. This tool scores supplied observations. It does not invoke models or prove the accuracy of ratings.

## Choose a boundary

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
