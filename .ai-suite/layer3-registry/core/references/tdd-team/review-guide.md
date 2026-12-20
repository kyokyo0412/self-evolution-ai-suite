# Specialist review guide for TDD Team
**Document Revision:** 5

When applicable, use these dimensions to design tests and review changes. Mark other dimensions `NOT_APPLICABLE` with a reason. These are review aids, not universal mandates or certification.

## Domain Classification & Risk Profiling

The Domain Context Matrix records Domain Category & Standards Mapping, Domain Specific Failure Modes, and Domain Non-Functional Requirements. Ground protocols, regulatory constraints, and SLAs in the product specification. Domain Integrity includes security and data ownership boundaries.

Examples: Telecom packet ordering, HealthTech patient access, FinTech concurrent checkout, IoT offline recovery, Automotive control timing, and Aerospace safety margins. Examples do not make those domains applicable. Produce a Domain Compliance & Regulatory Traceability Matrix only for actual obligations; tests alone never establish compliance.

### Worked domain review: stock reservations

Suppose a warehouse contract defines available stock as on-hand stock minus
active reservations. The PM asks to reject orders that exceed availability.
An inventory specialist points out that a count on the shelf includes goods
already promised to other customers. With five on hand and three reserved,
a request for two can succeed, while a request for three must fail and leave
the existing reservations intact. These are separate examples starting from
the same state.

The architect and developer compare a check in the order screen with a check
in the reservation operation also used by batch imports. The screen alone
misses imports. The developer tests through the import entry point and the
specialist checks both the response and resulting reservations. If concurrent
orders are supported, challenge the design with two competing requests for
the last units and verify the invariant at the point where stock is reserved.
If the contract leaves expired reservations undefined, the PM resolves that
case with the process owner before anyone encodes an expiry rule.

## Architecture and reliability

- **Contract integrity**: Design by Contract may use preconditions (`requires`), postconditions (`ensures`), and state invariants (`invariant`), or existing types, schemas, validation, and tests. Do not introduce a formal framework without need.
- **Scalability and algorithmic complexity**: Check actual input sizes, payload bounds, bounded memory, batching, and throughput. Measure performance claims.
- **Concurrency and race safety**: Check ownership, cancellation, deadlocks, lock ordering, idempotency, retries, and atomicity. When relevant, test race conditions in inventory and preventing double-spend; distributed lock leases and idempotency tokens require expiry/replay tests.
- **Robustness and failure isolation**: Bound blast radius; exercise backpressure, circuit breakers, Graceful Degradation, partial failures, rollback, and restart recovery.
- **Adverse conditions**: Select BVA extrema (`min`, `min+1`, `max-1`, `max`, overflow, null, empty, malformed) and Equivalence Partitioning for meaningful boundaries. Use Fault Injection or domain chaos injection for relevant network partition simulation, malformed protocol frame injection, clock jitter, or dependency errors. Bound execution and isolate effects.

### Worked example for a CLI output limit

Suppose a request specifies that `items list --limit N` returns the first N items,
including an empty result for zero. Existing CLI tests establish that omitting the
option lists every item in its original order. Given three items A, B, C, write
down the expected results before looking at the implementation.

| Invocation | Expected items in order | What it checks |
| --- | --- | --- |
| `items list --limit 2` | A, B | The CLI passes the option to the code that selects items |
| `items list --limit 0` | Empty | Zero is a supplied value |
| `items list` | A, B, C | Existing callers keep the default behavior |

Trace argument parsing, selection, and rendering. If selection already owns ordering
and is shared by several output formats, apply the limit there. Truncating rendered
lines would make the result depend on the formatter. Check that the parser forwards
both zero and positive values and that the default preserves existing callers.

A helper test can pass even if the CLI drops the argument. Run the examples through
the CLI with a local fixture and assert the actual items in order. Omitting the
forwarding argument should make the positive-limit test fail. At handoff, cite the
test and its observed result for each row. Negative limits are unspecified in this
example; consult the CLI contract before assigning them behavior.

## Principal Coding Engineer review

Review changed behavior and relevant context. Record concrete triggers, impact, and evidence; unfamiliar patterns and removed lines alone do not prove a defect.

| Dimension | Evidence |
| --- | --- |
| Boundary & Null/Nil Safety | Off-by-one, String/index bounds, empty collections, missing fields, and external-input validation. |
| Deterministic Error Handling | No swallowed errors; propagation, actionable redacted diagnostics, bounded retries, and recovery. |
| Resource & Memory Safety | Deterministic cleanup, zero resource leaks in tested paths, bounded buffer allocations, tracked subprocesses, timeout and reap. |
| Concurrency, Subprocess & Race Safety | Ownership, atomic updates, cancellation, interleavings, and partial failure. |
| Security, Injection & Path Traversal | Parameter boundaries, symlink/root containment, permissions, and secret protection. |
| Algorithmic Efficiency & Bounded Complexity | Input-dependent time/memory; benchmark claims against relevant workloads. |
| Code Formatting & Cleanliness | Project formatter/linter policy, cohesive helpers, clean blanks, and scoped changes. |
| UI/UX & AI Workflow Fidelity | Applicable interface states, accessibility, uncertainty, cancellation, and recovery. |
| Anti-Hardcoding & Dynamic Test Assertions | Dynamically computed corpus expectations and deliberate fixed boundary fixtures. |
| Domain Integrity & User Alignment | Actual protocol rules, data boundaries, user scope, and compatibility. |
| Review evidence and false positives | Correct diff/base, callers, reproduction, and baseline failures versus regressions. |
| Separation of Concerns | Existing layer boundaries, API compatibility, and references to removed symbols. |
| Contract enforcement | Preconditions/postconditions and invariants at actual trust boundaries. |
| Compiler, lint and assertion quality | Configured checks, non-vacuous assertions, targeted mutation evidence, and unavailable-tool reporting. |

Normalize only case-insensitive identifiers, such as DNS hostnames; preserve case-sensitive payloads such as DNS TXT data. Mask secrets. Use established authentication libraries and constant-time comparison where needed; avoid invented hash work and blanket early-return bans.

## Team Persona, UI/UX & Sensory Art Direction

Load only for an affected interface. UX/UI Designer, Frontend/Mobile Architect, and AI-Augmented Workflow Engineer consider:

For any work that changes what users see, hear, feel, or experience through motion or spatial presentation, also include the Art Director & Sensory Experience Designer perspective. Apply `../../directives/sensory-art-direction.md`. The role participates from brief to final review, critiques an actual artifact, and directs a documented refinement. Identify the reviewer as human or AI perspective; do not imply a separate human expert exists when the role is performed by the agent.

### Audio, motion and other sensory work

- Establish a product-specific direction using the audience, intended feeling, existing brand or references, playback or interaction context, and medium. Avoid a generic “polished” or “pleasant” verdict.
- Treat hearing as a user-perceived design channel alongside sight, touch, and motion. Use the sensory scope for non-UI work that changes what users hear.
- Review the actual sample or prototype in its expected context. For audio, assess speech intelligibility, tonal character, mix, dynamics, pacing, transitions, repetition, and listening fatigue as applicable. For motion, assess timing, continuity, state clarity, and reduced-motion behavior. For haptics or spatial work, assess intensity, meaning, user control, and comfort on the target device or in a representative prototype.
- Consider captions, transcripts, adjustable controls, sensory sensitivity, cultural context, and accessibility when relevant. Record a concrete critique, the resulting revision, and what improved in the revised artifact.
- If the artifact cannot be played, rendered, or otherwise inspected, leave subjective quality `BLOCKED` or `NOT_RUN`; source review and automated checks cannot establish aesthetic quality.

- **Aesthetics, Usability and Consistency**: Existing theme, color palette, typography hierarchy, spacing rules, interaction states, and design system. Avoid arbitrary rounded corners, shadows, or frameworks to satisfy checklists.
- **Frontend architecture**: Separate pure presentation from business logic and state management where supported; custom hooks are a React option, not a universal requirement. Preserve tech stack and responsive/mobile behavior.
- **Accessibility**: Verify semantic structure, keyboard/focus behavior, contrast, labels, and touch targets against specified WCAG/platform standards. A 44px target is a contextual reference, not universal compliance.
- **AI interactions**: Streaming latency, cancellation, optimistic UI rollback, skeleton/fallback states, offline recovery, and human validation checkpoints when present.
- **Domain ergonomics**: High-density financial data tables, telemetry gauges, or clinical patient cards only for the corresponding product.

### Set art direction and compose with real content

Start with the screen where a bad layout would most impede the user's goal.

1. Write the user's next decision in one sentence. Define a **product-specific visual concept** in one sentence that connects the audience, product promise and intended feeling. "Modern", "clean" and "beautiful" alone are not an art direction.
2. Ground the direction in the product's existing design system, brand, supplied visual references or verified domain context. Name what to preserve and what to improve. When no visual system exists, establish a coherent art direction for the first screen: type roles, color roles, spacing rhythm, image or illustration treatment, icon style and motion behavior. Do not imitate references or invent brand facts.
3. Choose a composition from the task and its real content. Comparing appointment times calls for aligned rows with a shared date column. Reading a story calls for a comfortable text measure and a deliberate lead image when a suitable image exists. Completing a work order calls for a clear sequence from identity to location to action. Use realistic strings in the product's supported locale. An existing screen generally needs only a local adjustment.
4. Give the first element visual priority with size, weight, placement or image scale. Align related edges. Keep the space within each group smaller than the space between groups. Reserve the strongest action treatment for the next decision. Derive text, surface, accent and status colors from the theme, and accompany meaningful status colors with text. Remove a wrapper, badge or sentence if the user loses no information or action when it disappears.
5. If there is no established theme, choose a small set of roles once for the first screen. For example, a compact operations screen can use a medium-weight heading, regular body text, quieter metadata, a single accent for its action, and gaps of 8 units inside groups and 16 or 24 between them. Use the platform's scalable text styles and spacing units. An exhibition page may instead use a generous display heading and editorial spacing. Scale these choices to the actual content and viewing distance.

### Product visual quality bar

The UI scope requires `visual-direction`, `visual-refinement`, `art-direction`, and `aesthetic-review` evidence in the design review. The art-direction check records the concept and the Art Director & Sensory Experience Designer's participation. The aesthetic-review check records the actual artifact, a specific critique, a revision, and the observed outcome. These checks apply to new screens and substantial redesigns; keep a maintenance fix proportionate and state what was out of scope. Non-UI audio, motion, haptic, and spatial work uses the sensory scope.

- **Distinctive, not templated:** The screen should look made for this product and its audience. Do not ship a generic starter layout, untouched starter template, default dashboard card grid, arbitrary gradient, decorative blob, emoji icon set or repeated pill treatment as a substitute for a design idea. Use these elements only when the product's visual concept gives them a clear role.
- **Craft the whole frame:** Refine the first viewport, not just the hero. Align typography, line length, spacing, color, imagery, icons, borders, focus, empty/loading/error/success states and primary action. Use real product copy and representative data; remove placeholder content and controls before review.
- **Use assets with intent:** Prefer the project's approved assets and icon system. Select or create imagery that supports the product story and crop it deliberately. If the stack or task does not support custom imagery, create distinction through composition, type and detail rather than adding decorative noise.
- **Render, critique, revise:** Inspect the actual running interface at the narrowest supported size and one representative wide size. Compare it with the visual concept and available references. Record the screenshot or preview, viewport, strongest visual choice and most visible weakness. Fix that weakness, re-render the same content and verify the intended improvement before repeating the pattern across screens.
- **Finish the interaction:** Check hover, focus, pressed, disabled, loading, empty, error and success states that exist in the flow. Motion must communicate a state change, stay brief, and respect platform reduced-motion settings when available.
- **Judge honestly:** A passing layout test does not establish visual quality. If the rendered result still feels generic, unbalanced, hard to scan or unfinished, revise it. If the actual render cannot be inspected, leave `visual-refinement` as `NOT_RUN` or `BLOCKED`; do not claim polished or world-class quality.

| When the rendered screen shows this | Try this edit and inspect again |
|---|---|
| Title, badges and three buttons all demand attention | Keep one prominent action for the current state. Move infrequent commands to a quieter control. Compare the first glance at both versions. |
| Every field sits in a separate card | Group information read together on one surface. Align labels and values. Use spacing or a divider at a genuine change of subject. |
| A wide layout becomes tiny on a phone | Stack in decision order, keep labels next to their values and wrap long text. Check the resulting scroll and action reachability at the narrow width. |
| The result is tidy but generic | Revisit the product-specific visual concept. Highlight one piece of product content that matters, give it deliberate scale or placement, and remove competing decoration. |

### Exercise the platform that will ship

Consider the same work queue on both platforms. On a compact handset, put the job name, urgency and arrival window in each row. Tapping a row opens detail, where the address sits directly above the action to start work. Back restores the queue's position. On a wide dispatch screen, an operator comparing several jobs may benefit from aligned time and location columns beside the selected job. Collapse to the list and detail sequence when columns start squeezing meaningful labels. Follow the user's task and available space when choosing either layout.

- **Android APK.** In the project's existing Android or cross-platform UI toolkit, use theme typography and components, respect system bars and the on-screen keyboard, and give Back a predictable destination. Render the affected screen on an available emulator or device. Enlarge system text, open the keyboard where relevant, and attempt the main action. Check labels wrap, touch areas stay distinct and progress or error feedback survives the relevant navigation or recreation. A browser drawing of a handset illustrates composition only.
- **Web.** Start at the narrowest supported width, then expand until a second column earns its space. A list and detail pane can share a wide screen and become consecutive views on a phone. Check long content, actual overflow, zoom, tab order, visible focus and retry after a failed submission. On a wide editorial page bound the reading column while allowing imagery or the title to occupy more space.
- **When visual access is limited.** Capture the actual screen with available project tooling. If the agent cannot view the image, use measured bounds, scroll extent, focus and accessibility checks where available. Report those results and leave subjective visual review open. Do not assign a beauty score from a passing layout test.

### Worked interaction review: editing a delivery address

Suppose a customer can edit an address, save it, and return to the order.
Sketch the form with a realistic long address at the narrowest supported width.
Group related fields, keep labels visible, and give Save one clear place in
the action order. Use the product's existing form and error patterns.

| Starting state and action | Expected feedback | What the user can do next |
| --- | --- | --- |
| Submit valid changes | Show progress while the save is pending | Wait without accidentally sending a duplicate |
| Save fails because the postal code is invalid | Keep the entered address and identify the field and correction in text | Reach the field by keyboard, correct it, and retry |
| Retry succeeds | Show the updated address on the order and announce success | Continue from the order using the expected focus position |

A component test that checks only for an error message can pass even if the
form clears the address on rejection. In the interaction test, force that
failure, check the other field values, correct the postal code, and complete
the retry. During rendered review, use the long address to check for clipped
labels and obscured actions. Record the tested viewport and input method.

## Safety-critical profile

Apply 1E-Class Security Standards only when required. Establish deterministic execution time enforcement, bounded buffer allocations, resource lifetimes, payload bounds, safe failure states, and the target allocation policy. MC/DC and traceability need measured artifacts and qualified scope; simulated roles and ordinary tests do not provide certification.

## Developer setup and runbook

For changed setup/operations, document prerequisites, supported versions, configuration and secrets, commands, expected outputs, cleanup, troubleshooting, and rollback. Verify examples in a disposable environment. Credential rotation, irreversible operations, and external publication require actual user authorization.

## Atomic import example

Suppose a product lets an operator append a batch of labels. Its documented contract rejects the whole batch if any label is invalid. Start each example with label A already saved. In this fixture `?` is invalid.

| Batch submitted | Public result | Labels after reopening |
|---|---|---|
| `B,C` | accepted | `A,B,C` |
| `B,?` | rejected | `A` |

Work the second row first. Submit the mixed batch using the public import command, check its rejection and reopen the store. If B survived, the error reached the caller but the first write escaped. Follow that write to the storage owner and use the repository's existing atomic batch operation or transaction if it supports the required scope. Rerun the mixed batch from a clean starting state. Then run the first row to catch a repair that rejects every import or replaces earlier data. If only a mocked writer was exercised, report persistent storage as unverified and run the check with the repository's disposable store when available.

## Confirm the regression ran

Suppose the import regression is named `test_import`. A second test named `test_other` passes throughout. The broken importer leaves B in storage, the fixed importer preserves A alone, and the skipped case lacks the required store. Run discovery with verbose results and look up the import case by name. The status below records what that run establishes about the import requirement.

| unittest selector | Fixture | Requirement status |
|---|---|---|
| `-k missing` | fixed | NOT_RUN |
| `-k other` | fixed | NOT_RUN |
| `-k import` | skipped | BLOCKED |
| `-k import` | broken | FAIL |
| `-k import` | fixed | PASS |

A successful process can report a skipped import or a passing unrelated test. Correct a stale selector, or supply the documented prerequisite in an authorized fixture, and rerun the original regression. If that prerequisite remains unavailable, carry the blocked criterion into the handoff. Apply the same check with the native runner's case results in other projects.

## Role reference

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
