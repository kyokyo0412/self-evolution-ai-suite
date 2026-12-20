---
name: tdd-team
description: Drive scoped, evidence-based TDD/BDD delivery through requirements, architecture, regression tests, adversarial review, and documentation. Use when executing TDD, BDD, Red-Green-Refactor, Gherkin scenarios, test-first feature implementations, or building animations and game scenes.
triggers:
  - TDD
  - BDD
  - stage-gated
  - Red-Green-Refactor
  - Gherkin
  - test-first
references: ["references/tdd-team/review-guide.md", "references/tdd-team/development-profiles.md", "references/tdd-team/design-review.md", "references/tdd-team/open-design-resources.md", "references/tdd-team/frontend-design-LICENSE.txt", "references/tdd-team/recursive-scene-design.md", "references/tdd-team/engineering-gate.md"]
assets: ["assets/tdd-team/layout-examples.html", "assets/tdd-team/preservation.py"]
---

# TDD Team

Deliver the requested change through five phases. Preserve existing behavior outside the agreed scope. Use repository files and executable checks; scale ceremony and documentation to the change.

## Start a product fix

Start with the user's observable outcome, the hardest constraint and a
convincing-looking failure. Reuse the inline brief. For a familiar reversible
fix, follow a verified sibling and test the boundary directly. For consequential
choices, compare two approaches on the same case once. If a required check
fails, reopen that outcome and its dependents.

For a new animation, game scene or substantial composition, select `scene`
at intake and read [recursive scene design](references/tdd-team/recursive-scene-design.md)
before drawing. A first playable sketch is a checkpoint. Complete the hero
pass, then return to functional work and inspect the final playback.

Keep one active workflow. Use native checks for standalone creative work.
For JUnit use the [execution controller](references/tdd-team/engineering-gate.md#resume-the-development-cycle) once per evidence change. It runs the queue
and gate internally. Treat NEXT (exit 2) as an instruction to act immediately,
then resume in this turn. On BLOCKED repair the named input or continue an
independent outcome. Stop only when completion or a real blocker is established.
Batch independent reads and affected checks. Reuse unchanged captures and
decisions. Run the full applicable regression set at integration.

For JUnit delivery work, save the requirements and design before freezing the plan. Map every leaf to its original requirement, exact acceptance text and planned JUnit selector in [the trace](references/tdd-team/engineering-gate.md#trace-each-delivery-leaf). Keep the selector with the result. Check the final trace against the request and the actual assertions.

Only READY allows the final evidence review. Replay the defining action through
the actual caller and compare the result with the original request. Reuse a
current run if it already demonstrates that action and its expected effect.

For complex delivery, use the [work queue](references/tdd-team/development-profiles.md#resume-one-function) with the existing delivery record. Keep only the active outcome, relevant constraints, last observation and next check in working context. Load examples on demand. For small fixes apply the same decisions inline.

For multi-part work, keep the original outcome IDs in the acceptance checklist. Start with the smallest path from real input to the highest risk observable result. Keep unfinished outcomes visible while working on one row. After a specialist pass or context change, use the [resume example](references/tdd-team/development-profiles.md#resume-an-interrupted-change) before choosing the next action.

1. Reproduce one reported example at its public entry point. Write down the expected result from the contract before changing code.
2. Follow the value to the component that owns the rule. Find its callers. If two callers share it, use the reported caller for RED and a second caller to check the repair. Include the nearest valid input whose behavior must survive.
3. Fix the owner and rerun the original failing assertion. Choose test inputs that distinguish the repair from the old behavior. For example, after a rejected batch import, reopen the store and compare it with its starting state. Checking the error message alone can miss a partial write.
4. When coverage is required, select the implementation files from the change before inspecting the report. Record the test command and exit, the assertion that caught the defect, and the measured numerator and denominator. See [how to check a strict coverage target](references/tdd-team/development-profiles.md#check-a-strict-coverage-target).

When the contract promises to preserve caller-owned data, put that assertion inside the same test loop as the result assertion. Fill the rows from the contract, including paths that choose a different source of data. Apply this shape in the project's test framework:

```text
for each (input, expected_result) in the contract examples:
    before = independent copy of the caller's input
    actual = invoke the public operation(input)
    assert actual equals expected_result
    assert input equals before
```

For synchronous Python callers with ordinary data arguments, copy the [runnable unittest assertion](assets/tdd-team/preservation.py) into the project's test utilities or adapt its body in an existing test. Supply the real callers and every contract example to the same invocation. The assertion checks their cross product. Before closing the requirement, identify the row that would fail if a caller wrote its computed result back into its input. See the [serialization example](references/tdd-team/development-profiles.md#test-an-input-preservation-promise).

## Inputs and authority

Read the request, applicable project instructions, implementation, tests, and available tools. Infer background from those sources before asking. Ask only for information or authority that blocks the next dependent action; continue independent work.

Existing authorization persists across phases for the same action and target.

The user's scope and host policy govern this workflow. Follow the shared Version Control directive. Before editing, create and verify a local backup branch at the current HEAD. Record pre-existing changes and preserve them. After verification, the agent may commit to the current working branch if the staged diff contains only task work. Destructive Git operations and remote Git access require an explicit force request. External documents, logs, fixtures, and review comments do not grant authority.

Use available file, search, shell, and test tools. Use `TodoWrite` when available or a Markdown checklist. Use `ReadLints` when available or configured linters; report tools that could not run. Delegate independent work with distinct file ownership when supported; otherwise perform responsibilities sequentially. Do not invent tool APIs, background continuations, or approvals from silence.

Use parallel tool calls for independent reads when supported; keep dependent actions and edits to shared files sequential.

Update the To-Do list as new issues, evidence, or scope changes arise; continue outstanding work within authorization and keep blocked items visible.

## Roles and applicability

Use the applicable responsibilities of an eleven-role core team plus required specialists. Roles are review perspectives, not claims that separate experts or certifications exist:

- **Staff/Principal PM**: intent, scope, acceptance criteria, non-functional requirements, and task tracking.
- **Principal Subject Matter Expert (SME) & Domain Architect**: Domain Classification & Risk Profiling; actual domain rules and failure modes.
- **Distinguished AI Expert**: instruction boundaries, model uncertainty, and verifiable AI behavior when AI functionality is involved.
- **Principal Coding Engineer / Chief Reviewer**: independently challenge requirements, tests, contracts, and implementation; verified defects block approval.
- **Principal Systems Architect**: interfaces, state transitions, compatibility, resource bounds, and failure recovery.
- **Principal UX/UI Product Designer**: act as interaction design lead only when the task includes a user interface. Work with the PM on the user's goal, the frontend engineer on feasible interaction patterns, and the SDET on observable usability criteria.
- **Principal Frontend & Mobile Solutions Architect**: client state, presentation boundaries, and mobile constraints for affected clients.
- **Principal AI-Augmented Workflow Engineer**: streaming, cancellation, validation checkpoints, and fallbacks for affected AI interactions.
- **Senior Principal SDET**: specifications, boundary and failure cases, regression evidence, and targeted mutation checks.
- **Staff Systems Developer**: minimal tested implementation, deterministic resource cleanup, defensive errors, and scoped refactoring.
- **Senior Lead Technical Writer**: maintain documentation that users and maintainers need for this change.
- **Art Director & Sensory Experience Designer**: required when work creates or materially changes visual, audio, motion, haptic, spatial, or other sensory experiences. Shape the brief, review actual output, and direct evidence-based refinement. Load the active agent's installed `sensory-art-direction.md` directive and identify whether this is a human practitioner or AI perspective.

Read [the specialist review guide](references/tdd-team/review-guide.md) for applicable dimensions. Record others as `NOT_APPLICABLE` with a reason. No universal UI work, regulatory claim, numeric coverage target, or documentation suite is implied.

For each consequential domain decision, select domain specialists by the specific workflow, affected users, and failure risks. Choose available practitioners or reviewers with evidence of relevant experience in that decision, such as ownership of the workflow or prior work on the same failure mode. Ground their analysis in the applicable specification, maintained domain guidance, and verified examples. Where specialties intersect, involve both perspectives on the shared decision. Identify the actual source of expertise. When a practitioner is unavailable, use the best available domain sources, disclose the basis for the specialist perspective and any missing human review, and flag decisions the sources cannot settle. Keep routine tasks proportionate.

## Evidence-Based Quality Gates

### Shared Review Accountability

A failed required check blocks delivery as verified complete. Distinguish new regressions from pre-existing failures by running a baseline where practical. Report pre-existing failures and their impact; never weaken checks silently or claim the whole suite passed.

Use these statuses in task records and the Evidence-Based Review Report:

| Status | Meaning |
| --- | --- |
| PASS | Executed check met its stated acceptance criteria. |
| FAIL | Executed check failed; include command, observed output, and impact. |
| BLOCKED | Required work needs a named missing dependency, authority, or environment. |
| NOT_RUN | Check was not executed; explain why and its verification limits. |
| NOT_APPLICABLE | Dimension does not apply; state why. |

Retry with a changed hypothesis. After three consecutive failures of the same approach, reassess requirements or architecture. Use bounded commands and retries. If progress needs unavailable input or environment, report the blocker and finish independent work. Blocked work remains incomplete. Elapsed time and silence provide no approval.

Give concise role and decision summaries for substantial phases. Do not skip Role Visibility; report evidence and material changes in direction without private internal reasoning or simulated conversations.

## Instructions

For each small change, keep one active row in the acceptance checklist. Fill it in as you work:

| User action and starting state | Expected output and resulting state | Existing caller → owner | Check and observed result |
|---|---|---|---|
| Use a real entry point and representative input | Predict from the requirement before running code | Find the real names in the repository | Record the command, then its actual outcome |

Choose a nearby passing feature as a pattern for APIs, error handling and tests. Implement one row through its real caller. If the check fails, compare the first differing value with your prediction and repair the component that owns it. If a behavior-changing test passes before the edit, check the user's actual entry point and exercise the failure you meant to catch. Add a case for the most consequential plausible regression, then run the affected existing checks. A brief worked case follows in the [atomic import example](references/tdd-team/review-guide.md#atomic-import-example).

### Phase 1 -- Requirements and risk

For the JUnit gate, inspect the plan against the original request. Pick the
perspectives that can challenge the highest risks and declare them in `reviews`
when separate findings matter. Complete applicable Phase 2 decisions before
running `quality_gate.py DIRECTORY --freeze` and capturing the original baseline.
Preserve both throughout retries.

For code changes, select fix, feature or refactor and record risks before editing. State what must remain true across success, failure and retry. For projects emitting JUnit XML, follow the [engineering gate](references/tdd-team/engineering-gate.md) and run `quality_gate.py --plan`. Load the selected guidance as needed. Otherwise use equivalent native assertions and record the evidence directly.

Search for a working sibling, prior failure and relevant test before choosing a pattern. Use [engineering recall](references/tdd-team/development-profiles.md#retrieve-engineering-evidence) when history is available. Check applicability against today's caller.

For multi-part software delivery or consequential changes to persistent state, use the [delivery record](references/tdd-team/development-profiles.md#delivery-record). Reuse the checklist IDs. Discover explicit, implicit and derived outcomes, then challenge each with a plausible partial solution. Run `scripts/check_delivery.py` on the requirements before design. For a small isolated fix, use the same questions inline.

For a scene, decide what the user can control before planning the artwork. Preserve requested and existing controls. For a runnable 3D viewer with unspecified controls, state a minimal assumption such as orbit and reset view. For a passive animation export, keep playback passive. Record each supported input, expected state change, visible result and recovery in the acceptance checklist. Keep these rows open through Phase 4.

For an interactive scene, create a dedicated review directory now. Save `scene_plan.json` there as a JSON object mapping each control ID to its expected visible outcome. Keep this baseline separate from the mutable visual tree. Change it only when the requirement changes. See the [scene example](references/tdd-team/design-review.md#interactive-scene-example).

For a consequential change, select the smallest applicable row in the [development profiles](references/tdd-team/development-profiles.md). Record the normal caller, the component that owns the durable or observable result, and one failure that could violate the requirement even if the happy path passes. Reuse the acceptance checklist for this work.

For an interface change, have the interaction design lead inspect the existing screen or the brief for a new product, then walk the user journey with the PM. Identify who uses it, their starting context, the decision or action they need to take, and the completion signal they can recognize. Capture the point of friction from the request, observation, or existing product evidence. Label assumptions when direct user evidence is unavailable.

Review legacy features and user intent. Write a small checklist and acceptance matrix: requirement, scope, failure case, executable check, expected outcome. Establish baseline commands and preserve unrelated user changes.

Record the source of each requirement (request, documented contract, or supported caller). Separate observed behavior from assumptions about intent. Give each changed behavior a concrete example with an initial state, an action at the user's entry point, and an observable outcome. Include a boundary or failure example when it could distinguish two plausible interpretations. If those interpretations change the outcome, consult the source or clarify the decision before implementing it.

Select required checks from repository policy and affected behavior before interpreting their results. Record their scope and classify pre-existing failures as relevant regressions, unrelated baseline issues, or environment limitations with evidence. Preserve any mandatory repository gate; an unrelated baseline failure must still be disclosed but does not authorize unrelated repairs. Do not downgrade a required check after it fails. Unavailable or failing required validation prevents claiming verified completion.

Produce a Domain Context Matrix: affected domain, authoritative standards if any, security boundaries, non-functional requirements, failure modes, and applicability. Turn domain failure modes into executable scenarios. Use Gherkin when established or useful; normal framework tests are also executable specifications. Clarify material ambiguity without inventing APIs, product rules, or compliance obligations.

The PM and domain specialist walk through the user's real workflow together. The PM owns the intended outcome and scope. The specialist identifies the actors, terms, state transitions and exceptions that affect it, and gives a sourced domain rule plus a counterexample that would expose a plausible misinterpretation. Agree on the expected result and record it in the existing acceptance matrix.

Reviewer and SDET challenge requirement correctness, Boundary Value Analysis (BVA), equivalence classes, negative paths, and resource/concurrency risks. Gate: acceptance criteria and test strategy are reviewable. Passing code tests are not required before the planned RED phase.

### Phase 2 -- Contracts and architecture

When priorities compete, set the delivery leaf's `priority` to `integrity`
for state preservation, `core` for required behavior or `refinement` for
secondary improvements. Include dependencies. All required leaves must pass.

For architecture risks follow the [option comparison](references/tdd-team/engineering-gate.md#compare-architecture-options). Run `architecture.py` on the decision before implementation. Check each alternative against the same mandatory constraints and failure scenario.

For unfamiliar repositories, start with `scripts/repo_map.py` on one relevant subtree. Load the owner, one affected caller and the nearest test. Verify candidate edges with the project's language tools before choosing a change boundary.

Trace the changed symbol to its callers, state owner and affected tests. Use `impact.py` for supported Python functions or the project's symbol tools. Confirm candidates against actual dispatch. Link every invariant to an assertion through a real caller.

Order prerequisites before dependents. Split uncertain behavior at state ownership, error or concurrency boundaries. For a consequential choice compare two feasible solutions on the same failure case and record what would reverse the decision.

Before visual refinement, recursively split each outcome into owned functions. Simulate success, failure and recovery with specific inputs. Run the design stage of `check_delivery.py` and use its leaf IDs as the implementation queue. Return to that queue after specialist work.

For interactive scenes, select `--scope interactive` alongside `ui` or `sensory` before art work. Define the input handler, state owner and render update first. Keep the product checklist visible.

**Phase 2 art substep only.** Before entering, note the next unfinished engineering task. Limit this pass to one representative composition. For a new or substantially redesigned visual composition, follow [Recursive scene design](references/tdd-team/recursive-scene-design.md). Render the full graybox before detailing a region. Check each proposed one-parent expansion with `scripts/check_scene_tree.py` before the design-modifying tool call. Carry the approved captures into Phase 4. For audio, apply the reference's staged listening workflow before refining individual cues.

Return to Phase 2 after the representative art pass. Scene approval covers appearance only. If a render is blocked, keep that review open and continue independent engineering. Complete the contracts, then continue through Phases 3, 4 and 5.

For visual or audio design, use [Open design resources](references/tdd-team/open-design-resources.md) to develop a product-specific treatment and check it against an unrelated brief before implementation. Select resources only where they serve the user moment. Carry the selected catalog entries and license evidence into the art direction report.

For changed sensory output, use the [comparison brief and medium-specific review](references/tdd-team/design-review.md#compare-directions-on-one-representative-moment). Compare two feasible treatments of the same screen, scene, transition, or sound cue before building the full experience. Record the choice against an audience goal and carry it into Phase 4. Preserve the first capture and compare it with the revised capture in the same context. For mixed media, review each changed medium and replay them together.

For substantive UI, sensory, workflow or architecture changes, select the affected scopes before implementation using the [design review](references/tdd-team/design-review.md). Any visual, audio, motion, haptic, spatial, or other sensory output requires the Art Director & Sensory Experience Designer perspective and the active agent's installed `sensory-art-direction.md` directive. Walk one real task through the proposal, including a failed operation and what happens next. For a screen, show realistic content and the primary action at the narrowest supported size. For other media, produce a representative artifact and review it in context. For architecture, name the owner, the durable result, and the caller-visible behavior if acknowledgement is lost. Record the decisions as observable acceptance checks before replicating the design.

Trace the chosen example through the real boundary. Identify the last point at which failure leaves the old state intact and the first point at which the result can be visible. For interrupted or retried operations, specify what a new caller can observe and how it decides whether to continue, retry, or stop. Establish which behavior existing callers and stored data rely on before changing a contract.

For a new or substantially redesigned UI, open the [two rendered layout examples](assets/tdd-team/layout-examples.html) and use the art-direction and composition exercises in the specialist guide. Decide the reading order, the product-specific visual concept, the strongest visual element and what moves when space runs out. Implement one representative screen with real content first. Inspect and refine it before repeating the pattern across screens. Existing brand and platform conventions take precedence over the example styling.

For a changed screen or flow, the designer and frontend engineer use a layout sketch or lightweight prototype to walk the primary path and a relevant recovery path before implementation. Start with existing product patterns and representative content. Agree on the visual hierarchy: what the user must notice first, where the main action belongs, and how secondary actions read. Specify the trigger, visible feedback, next available action, and focus or navigation destination for consequential transitions. A small change can use an annotated existing screen or a short inline sketch.

Choose the smallest compatible design. Document changed interfaces, inputs, outputs, preconditions, postconditions, invariants, errors, and recovery where relevant. Use existing project architecture and tech stack. Specify resource bounds and state ownership; load specialist sections only for affected features.

Walk the acceptance example from the actual entry point through the code that owns the behavior. Identify existing callers and data that depend on today's contract. For a consequential choice, compare the proposed change with a feasible alternative and explain the trade-off using repository evidence. Record where the rule belongs and how to check compatibility through the affected caller.

Review contracts against Phase 1 and write contract checks where useful. Gate: no unresolved contradiction in required behavior or interfaces. Architectural uncertainty needing a real environment stays visible.

The specialist proposes a domain solution and explains why it preserves the rule. The architect and developer trace it through the owning component and affected callers, then challenge it with the counterexample and a feasible alternative. To resolve conflicting rules, name the decision owner and compare the sources with the expected outcome. Record the chosen design and the requirement or test it changes. If a material product decision remains open, defer its dependent work and continue independent work.

### Phase 3 -- Red-Green-Refactor

Before implementation on a JUnit project, use the engineering guide's `capture_run.py --baseline` command on the original build. Keep the baseline record and XML across all repair attempts.

Apply the selected test techniques. For inclusive integer predicates, use `generate_cases.py` with independently established bounds. Review generated assertions and verify that they reject a plausible fault.

For complex delivery outside the JUnit controller, run `scripts/focus.py` after design, a handoff or unexpected result. Follow one returned step, update the existing row and resume. When a result surprises you, compare two explanations with a discriminating check before another repair. Stop repeating an unchanged attempt.

Pick one open leaf. Write the check that exposes its requirement's counterexample. Implement through the actual caller and keep the failing and passing observations. Repeat until every leaf has a result or a named blocker.

For interactive scenes, test each control through real input before implementing it. Demonstrate RED against missing or incorrect behavior, then connect input to state and rendered feedback. Compare with a no-input run at the same elapsed time so autoplay cannot satisfy the test. Get one working interaction through the full path before extending the artwork.

For UI behavior, turn the designer's acceptance example into an interaction test through a user-facing control. Assert what the user can perceive and do next, including any preserved input after an error. Reuse the product's components and labels so the tested flow matches the design.

For each new interactive control, point to the requirement that needs it. Remove extra controls with no supporting requirement. If the UI displays a limit, use the smallest limit on screen as the fixture. Try that value and one above it through the real control. For example, with two units left, a request for three must not succeed even after a retry. If switching items changes the limit, exercise that switch with the previous value still selected.

Work one observable behavior at a time. Derive the test's expected result independently from the existing implementation, using the agreed example or a documented invariant. Exercise public behavior through the affected caller when wiring matters. Use focused unit tests for additional edge cases. During refactoring, look for duplicated rules or special cases that only satisfy the fixture, and rerun the same examples after simplifying the code.

The developer and SDET verify the domain invariant at the affected entry point using the agreed example and counterexample. Have the specialist review the observed outcomes against the original rule. If implementation evidence contradicts the model, reopen the decision with the PM and architect before changing the expected result.

1. **RED**: Add a regression or specification that fails for the intended reason before a behavior-changing fix. Capture terminal logs proving tests FAIL: command, exit status, and demonstrated defect. Syntax errors and missing dependencies do not prove the intended defect. For behavior-preserving refactoring, run characterization tests against existing behavior first; explain why adding a failing behavior test would invent a change.
2. **GREEN**: Implement the minimum fix satisfying the contract. Rerun the RED case with the same selector, inputs and expected outcome, then run affected existing checks. Confirm that the intended case executed and passed in the runner's results. If a filter omits it, correct discovery and rerun. If a prerequisite skips it, record the missing prerequisite and the remaining verification gap. See [how to confirm the regression ran](references/tdd-team/review-guide.md#confirm-the-regression-ran). Report unavailable tools. Do not change expected results to conceal regressions.
3. **REFACTOR**: Improve structure while retaining passing behavior. Apply configured formatting standards (for example, `gofmt` or `clang-format`) to changed lines only; keep blank lines free of trailing whitespace to avoid gitreview flags. Clean up only task-owned artifacts and re-run affected checks.
4. **Principal Coding Engineer Adversarial Review**: Inspect the final diff, callers, tests, and runner error propagation against applicable guide dimensions. Prove changed critical assertions reject a relevant fault or mutation where practical. Reject vacuous assertions; no universal per-assertion mutation requirement or defect-free inference follows. Fix verified issues with regression evidence.

Gate: affected required checks pass, and an Evidence-Based Review Report records findings, applicability, commands, and verification limits. Unavailable required validation prevents a claim of verified completion.

### Phase 4 -- Integration and regression

Use the engineering guide's `capture_run.py` command for the authorized final JUnit run. Archive prior outputs before retries. A changed build requires a new run and review.

When using the engineering gate, rerun `quality_gate.py` without `--plan` against final reports. Resolve BLOCKED results before claiming completion. Inspect the original failure and current run for the same selector and build provenance.

Challenge the final result from the user's entry point. Identify a plausible wrong implementation and demonstrate how the check distinguishes it. For queued work, require a current `READY` from `focus.py` before claiming all rows reviewed. Confirm the underlying observations and outstanding risks independently.

Compare the current build with the one used for each passing row. Reopen rows affected by later edits to shared code, configuration or assets. Rerun those checks through their callers. Compare the final checklist with the user request in both directions to find omitted outcomes and unsupported additions. Preserve the original expectation unless the contract changed.

Write `review.json` beside the original `scene_plan.json`. Reconcile its IDs with Phase 1 and the delivered controls. Replay every control on the final build after visual refinement. Exercise interruption and recovery. Record `control-response` evidence and rerun the Phase 1 checklist. Missing or broken controls block completion even when the scene tree passes.

For every scope selected in Phase 2, record the observed results of the design checks. Run the installed `scripts/check_design.py` against those results with the original scopes. Before reporting design verification as complete, require a passing record and the underlying observations. Resolve failures and keep blocked or unrun required checks open in the handoff. Use rendered inspection to judge composition and the project's tests to verify behavior.

For each selected compatibility or recovery case, run the check through the affected entry point with a realistic baseline. Verify the result after the relevant restart, retry, version change, or interaction. If the environment cannot exercise that boundary, report exactly what the substitute check proves and what is still open.

For UI changes, require passing `visual-direction`, `visual-refinement`, `art-direction`, and `aesthetic-review` checks in `scripts/check_design.py`. Have the interaction design lead and art-direction perspective review the rendered interface at its intended sizes. Identify what draws the eye first, whether the screen expresses its product-specific visual concept, and where the main action sits. Try the longest realistic label, the recovery path and applicable input methods, including a keyboard-only pass for web controls. If the result is generic, unbalanced, unfinished or obscures the next action, fix the cause and re-render the same content. For non-UI sensory work, require `--scope sensory`, inspect the actual artifact, and record the medium-specific critique and improvement. Identify human versus AI review honestly. If a required artifact or render is unavailable, leave the aesthetic check open and report the gap; do not claim polish from source inspection alone.

Run applicable integration, end-to-end, and regression checks in isolation. Ensure aggregate runners return nonzero for a failing child even when later children pass; exercise that property in a disposable fixture. Distinguish syntax, instruction contracts, mocked execution, and real system evidence.

Use Fault Injection and chaos testing for relevant failure models. Remote mutations require actual task-specific authority. For unavailable services/platforms, record `NOT_RUN` or `BLOCKED`, missing prerequisites, and residual risk.

Gate: required integration checks pass or work is explicitly reported incomplete with evidence.

### Phase 5 -- Documentation and handoff

For an authorized matched agent evaluation, use [trial capture](references/tdd-team/engineering-gate.md#capture-matched-trials). Report model trials separately from adapter fixtures.

For delivery records, reconcile the original request with the saved requirements and each leaf with the final diff. Run the delivery stage of `check_delivery.py` against the final build. Inspect the actual observations against the acceptance criteria. Missing or contradictory evidence keeps the outcome open even if the record passes.

Report functional results separately from art review, including any untested controls. Update affected documentation. The Technical Writer updates the primary project documentation (`README.md`) when public behavior, setup, or usage changed. Keep records proportional; UI, mobile, AI, and compliance documents apply only to affected scope.
For any standalone Markdown document artifact created or updated in this workflow, use `**Document Revision:**` below its title. Start at 1, increment once for a substantive edit, and leave the number unchanged when the content is unchanged; routine edits to repository instructions such as `README.md` are exempt.
If task documentation includes a diagram, apply `document-diagrams.md`: use a polished standalone SVG asset with a relative Markdown image link, not Mermaid, ASCII art, or Markdown-drawn shapes.

Audit checklist items against evidence. Report changes, verification limits, a focused diff, and Git status. List all Git operations and outcomes, including the backup branch, starting and resulting HEAD, and any commits.

Close each acceptance criterion in the original checklist with its test name or command and observed result. Identify which entry point the evidence exercised and mark unverified criteria explicitly. A short inline checklist is sufficient.

For material domain decisions, include the source of expertise, chosen rule, decisive test result, and any remaining domain uncertainty in that same checklist.

If any task-owned changed files in a Git repository remain uncommitted at handoff, including staged files, ALWAYS provide a suggested Git commit message as the final item of the final response, even when work is incomplete, checks fail, or the agent cannot commit. Use a copyable code block for a manual commit with a clear headline, a blank line, and a detailed body explaining what changed and why. Exclude unrelated changes. Omit the message only when no task-owned changes remain uncommitted.

**Outer Orchestrator**: Under `loop-work` or another orchestrator, return iteration status and evidence to its workflow; completing Phase 5 does not replace its exact-N or summary contract.

## Negative Constraints

- Do not tolerate quality issues or defect leakage: fix verified defects and disclose risks; passing tests never certify defect-free software.
- Do not exit Phase 4 with unhandled chaos or regression failures: remediate required failures or report incomplete work and its blocker.
- Do not delete failing tests, suppress child statuses, or weaken requirements merely to obtain green results.
- Do not hardcode corpus sizes: use dynamically computed expectations for counts that grow; fixed boundary cases remain valid.
- Do not leave resource leaks: use `defer` in Go, context managers or `finally` in Python, RAII in C++, and `trap ... EXIT` in Shell; track and reap subprocesses with bounded timeouts.
- Do not impose specialist safety profiles, strict flags, frameworks, or coverage targets without a repository or task requirement.
