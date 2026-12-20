# Engineering gate
**Document Revision:** 9

Set `skill_dir` to the installed TDD Team directory. Use one dedicated evidence directory per change. Keep the accepted contract through the final run. Reconcile it against the request and project rules before delivery.

## Plan before editing

Save `quality.json`. Use the exact JUnit classname and name joined with a dot. Choose one distinct selector per invariant. This example fixes a quantity limit while preserving the last valid quantity.

```json
{
  "task": "fix",
  "risks": [],
  "invariants": {
    "limit": {"statement":"Reject three when only two remain","test":"Cart.limit"},
    "valid": {"statement":"Allow two","test":"Cart.valid","baseline":"pass"}
  }
}
```

```sh
python3 "$skill_dir/scripts/quality_gate.py" . --plan
python3 "$skill_dir/scripts/quality_gate.py" . --freeze
```

Inspect the preview against the request before freezing. The second command creates `quality.lock.json` once. Keep it with the original contract. If requirements change, preserve prior evidence and start a new directory. Existing reviews without a snapshot need a fresh capture. Never regenerate the lock to silence a failed check.

- For a `fix`, reproduce the defect with general-debug. For a `feature`, test one user outcome through the full path. Both require at least one failing assertion before implementation. Mark existing compatibility cases with `"baseline":"pass"`.
- For a `refactor`, characterize existing behavior and compare outputs on the same inputs. Passing baselines are the default.
- Declare all applicable risks. A feature or `multi-part`, `persistence` or `concurrency` invokes the [delivery queue](development-profiles.md#resume-one-function). Probe restart and retry for storage. Use a controlled interleaving for competing writes. Assert the state after both operations.
- Add `ui`, `interactive`, `sensory`, `workflow` or `architecture` for [design review](design-review.md). An interactive scene without UI adds sensory checks. Preserve the separate control plan.
- Add `scene` for new composite visual work including passive animations. Keep
  the reviewed scene tree beside the report. Continue independent work during render delays.
- For an exclusive line coverage minimum, add `"coverage":{"above":95,"files":["cart.py"]}` only when required. Use the native gate for other metrics or inclusive thresholds.

Complete these decisions before freezing. Delivery traces bind `requirements.json`
and `design.json`. Architecture risk binds the evaluated `architecture.json`.
Interactive risk requires `scene_plan.json`. An existing control plan also binds
the run. The controller requests `controls` when that file is missing.
The lock records fingerprints of parsed inputs so formatting changes are harmless.
Keep the mutable scene tree, run results and reviews separate. Older plans with
these inputs need a fresh freeze and baseline. Basic plans keep the original format.

## Trace each delivery leaf

For a fix or feature, link at least one changed outcome to a test that fails
on the original build. Passing compatibility tests can cover preserved behavior.
For refactoring, keep characterization tests passing. If the controller returns
`trace` during drafting, use its selectors to complete the mapping before
freezing. Check each assertion against the original goal.

For example, a pause request may require the animation clock to stop even
though the user only mentions the button. Derive the state transition from
the playback contract. Compare angles before and after a tick and after
resume. A changed icon alone would pass a weaker test.

For a feature or a multi-part, persistence or concurrency risk, first complete
the [delivery record](development-profiles.md#delivery-record) through design.
Add a top-level `trace` object to `quality.json` before planning and freezing.
Use the design leaf ID as the key. Copy the requirement ID and exact acceptance
text. Pick a selector from the invariants. For the quantity example, a leaf
named `limit` under requirement `L` could use
`"trace":{"limit":{"requirement":"L","acceptance":"Reject three","test":"Cart.limit"}}`.

In the corresponding `results.json` row keep `test` as the source file and add
`"selector":"Cart.limit"`. If one integration test covers several leaves,
record a distinct observed effect per leaf and inspect each assertion.
Review the returned trace alongside the captured green.xml for the build.
The gate checks the named case ran successfully. It cannot establish that
the assertion exercises the stated behavior or discover a missing user story.
For older delivery plans without a trace, preserve the old evidence and capture
a new baseline in a fresh directory. Simple fixes without delivery risks
can continue using the original plan.

## Compare architecture options

For an architecture risk, record the hard constraints and order the remaining criteria before scoring. Keep them tied to the agreed requirements. Use one failure scenario and comparable evidence for every option. Score each criterion from 1 (least suitable) to 5 (most suitable). A higher cost score means greater affordability. Document the basis for the scores in the evidence. Leave unknown constraints unresolved until checked.

Save the following shape as `architecture.json` beside `quality.json`. Replace illustrative observations with project evidence.

```json
{
  "required": ["durability"],
  "priorities": ["recovery", "cost"],
  "options": {
    "memory": {
      "constraints": {"durability": false},
      "scores": {"recovery": 1, "cost": 5},
      "evidence": "Restart lost job 42 in the local queue",
      "risk": "Restart drops pending work",
      "mitigation": "Replay from a durable upstream log"
    },
    "database": {
      "constraints": {"durability": true},
      "scores": {"recovery": 4, "cost": 3},
      "evidence": "Restart recovered job 42 using the existing database",
      "risk": "Schema changes affect older readers",
      "mitigation": "Keep both formats readable during rollout"
    }
  },
  "selected": "database",
  "reason": "The only tested option that recovered accepted jobs",
  "reconsider": "An upstream log gains guaranteed replay"
}
```

Run `python3 "$skill_dir/scripts/architecture.py" architecture.json`. The tool excludes infeasible options and compares the rest in declared order. The first differing score decides. A tie permits either leader with a specific reason. Check the sources and reversal condition with the caller. The script cannot judge whether estimates are accurate. When results conflict, revisit the evidence before changing the choice. The controller checks the decision before baseline testing and the final gate still requires architectural review.

## Check impact and test effectiveness

For a large tree, select a source root and a dedicated local cache outside tracked source. Start with a few exact, case-sensitive symbols. The cache stores source identifiers and import hints. Keep it local.

```sh
python3 "$skill_dir/scripts/repo_map.py" src "Save FilterStore" --cache index.json --limit 3
python3 "$skill_dir/scripts/repo_map.py" src Save --cache index.json --phase test --limit 3
```

The map hashes selected files each run and reuses unchanged summaries. It reports candidate definitions, references, test paths and nearest build metadata for Python, Go, C/C++, Java, TypeScript, JavaScript and shell. Hidden directories, common dependency and output trees, source symlinks and files over one million bytes are skipped. Inspect the indexed and matched counts. A lexical match may occur in a comment or an unrelated module. Confirm actual bindings with the compiler, language server or build graph. Use a narrower root for large indexes. Increase the file limit only when callers are missing. In test mode, test filenames rank first.

Run from the source root with explicitly selected paths.

```sh
python3 "$skill_dir/scripts/impact.py" . cart.limit cart.py api.py test_api.py
```

Inspect the returned callers and test locations. Confirm upstream callers, downstream writes, error propagation and persisted state. The AST scan covers selected top-level Python functions, direct calls and simple absolute import aliases. Methods, relative imports, callbacks, shadowed names and runtime dispatch need manual or language-server verification. An empty list cannot establish absence of callers.

For a boolean predicate on an inclusive integer interval, put the independently specified bounds in `range.json`, for example `{"module":"cart","function":"fits","minimum":1,"maximum":2}`. Run `python3 "$skill_dir/scripts/generate_cases.py" range.json`. Review the returned source and place it in an owned test module. The test probes adjacent values, endpoints and midpoint. Use the actual runner's selector. Demonstrate failure on a wrong endpoint before accepting the result. For stateful contracts, use explicit transitions and failure injection through the public operation.

## Capture the baseline before implementation

After freezing the plan, run the selected tests against the original build. For a pytest project, adjust selectors to the actual failing case and compatibility checks.

```sh
python3 "$skill_dir/scripts/capture_run.py" --baseline --build A evidence -- python3 -m pytest --junitxml=evidence/red.xml
```

When a failing assertion is expected, the default runner exit is 1. Use `--failure-exit` before the directory only for a runner with a different documented assertion exit. A passing characterization baseline requires exit 0. Inspect the actual failure message. A rejected capture can leave XML for diagnosis. Archive that output before trying again.

Keep `baseline_record.json`, `red.xml` and the frozen plan together across retries. Legacy records without a baseline capture require a fresh directory and access to the original build. If that build is unavailable, report the missing baseline. Never label a repaired build as the original.

## Verify final evidence

Keep the original baseline in `red.xml`. Run the project's authorized final test command through `capture_run.py` from the usual working directory. The runner passes arguments directly and inherits the working directory. Configure the test tool to create fresh `green.xml` and, when selected, coverage.py `coverage.json` inside the evidence directory. For example, for a project already using pytest with an existing `evidence` directory and no coverage requirement, run:

```sh
python3 "$skill_dir/scripts/capture_run.py" --build B evidence -- python3 -m pytest --junitxml=evidence/green.xml
```

Use the actual build ID. Set `--timeout` before the directory when the default 300 seconds is insufficient. Archive the previous green report, selected coverage file and `run_record.json` together before another attempt. Keep the lock and baseline. An unsuccessful command cannot pass even when its XML shows success. Inspect stderr and the failed run before retrying. The gate verifies build, plan, exit code and report digests. Local snapshots detect accidental drift but cannot authenticate a caller who controls all the files.

Capture the project's baseline and final runs as `red.xml` and `green.xml` in the evidence directory. Use plain JUnit XML with unique selectors. Inspect failure messages to rule out setup failures. Keep the native runner exit status and verify that the reports belong to these runs. Any final failure or error blocks completion. Selected skipped, missing or ambiguous tests also block it.

Record the reviewed build and finding in `engineering_review.json`, for example `{"build":"B","verdict":"PASS","finding":"The old build accepted three and the new build accepts only two or fewer."}`. Use a real build identifier including local edits. Keep applicable delivery files, `review.json`, `scene_plan.json` and coverage.py `coverage.json` beside it.

```sh
python3 "$skill_dir/scripts/quality_gate.py" . --build B
```

BLOCKED exits nonzero. Correct the reported issue and rerun. PASS covers the supplied records. Verify the report provenance and actual behavior before handoff. The tool cannot infer missing risks or intercept an agent that skips it. For projects without compatible reports, keep the existing runner, inspect the same cases and disclose which checks were performed manually.

### Review competing risks

When distinct risks need separate review, add `"reviews":["product","engineering"]`
to the plan before freezing. Include the following kind of `perspectives`
object in the existing engineering review with the current build and overall verdict.

```json
{"perspectives":{
  "product":{"verdict":"PASS","finding":"Quantity stayed at two after retry","evidence":"Cart.limit playback"},
  "engineering":{"verdict":"PASS","finding":"Rejected write left stock unchanged","evidence":"Cart.retry store assertion"}
}}
```

Name applicable perspectives and disclose self-review. Resolve the controller's
`pending` list and any additional submitted finding before closure. Keep art
evidence in the design review. Include its build ID for comparison. A nonzero
runner exit triggers diagnosis even when no failing test case was reported.

## Resume the development cycle

Use a dedicated directory for one change. Keep the same requirements, design, quality and result files. Refresh reports when the code changes. Run the controller when evidence changes. For `scene-design`, follow the returned reason in the recursive art substep, finish the representative branch and resume the caller. A NEXT response is work to perform in this turn.

```sh
python3 "$skill_dir/scripts/agent_controller.py" . --build B
python3 "$skill_dir/scripts/agent_controller.py" . --build B --attempt run-17
```

Use the second form only to record a real failed green run. Reuse its ID for repeated observations. The controller groups failures by selector and failure kind in `.attempts` under this directory. Use fresh IDs for new attempts. Retain the observed failure and hypothesis in the delivery row. A new task needs a fresh directory.

| Result | Exit | Action |
|---|---|---|
| NEXT | 2 | Complete the named step and update the evidence. |
| BLOCKED | 1 | Inspect the reason and repair the record or obtain missing prerequisites. |
| READY | 0 | Inspect the final build, user requirements and actual logs before handoff. |

Follow the [work queue](development-profiles.md#resume-one-function) for implementation steps. For a repeated failure, diagnose the first discrepancy, compare a healthy case on the second attempt, reassess the contract on the third, then isolate the smallest reproducer. Change one condition before retrying. The controller reads records and chooses actions. The host runs commands, edits files and enforces budgets.

## Capture matched trials

Select two trusted Python adapter files outside the new output directory. Run once per suite revision with the same authorized model, case inputs, seed and per-case token budget. Each case has a fresh working directory. Python runs each adapter in isolated import mode. Adapters inherit host privileges and environment. Use the agent platform's sandbox for generated work.

```sh
python3 "$skill_dir/scripts/run_trials.py" baseline --agent agent.py --judge judge.py --model MODEL --suite OLD --seed trial-1 --budget 5000
python3 "$skill_dir/scripts/run_trials.py" candidate --agent agent.py --judge judge.py --model MODEL --suite NEW --seed trial-1 --budget 5000
python3 "$skill_dir/scripts/benchmark.py" baseline/run.json candidate/run.json
```

Each adapter receives one JSON object on stdin and emits one JSON object on stdout. The agent gets `case`, `prompt`, `model`, `suite`, `seed` and `budget`. It selects the real installation, enforces its spending limit, creates the product in the working directory and returns the actual model and integer token count as `model` and `tokens`. The runner checks usage afterward. Supply only authorized resources.

The judge gets `case`, `prompt` and the catalog's `checks` list. Run independent acceptance checks against the product. Return `checks` as an exact label-to-boolean map and `evidence` as a concrete observation with local artifact references. Preserve failures as false. Exit nonzero for unavailable evaluation. Use `--timeout` for the per-adapter time limit in seconds. A partial run retains its directory without a completed report. CAPTURED indicates a recorded trial, including any failed checks. Compare with the [benchmark protocol](development-profiles.md#compare-agent-runs).
