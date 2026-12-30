# Design review for product changes
**Document Revision:** 15

## Directional counterexamples

For a directional rule, put three failure families in the existing counterexample and test plan. Provide an executable check for each, then verify the checks reject the corresponding faulty traces or test doubles.

- **Sign reversal.** Compare signed displacement or angular change with the predicted direction. Reverse the input where supported and check the response.
- **Stalled motion or wrong rate.** Use a nonzero expected interval and bound the signed change over known elapsed time. Reject zero and incorrect speed even when the sign agrees.
- **Wrong frame or anchor.** Transform independent landmarks into one declared frame. Check the pivot, contact or attachment residual while the parent moves. Perturb the anchor to prove sensitivity.

For phase relationships, compare named landmarks at multiple non-symmetric times. A correct speed can hide a phase offset. Preserve the actual trace and reference with the existing acceptance evidence. A missing observation leaves the check open.

## Before implementation

Keep one task-local `review.json` outside the installed skill. Put each row below under its top-level `checks` object. Each row needs `status`, concrete `evidence` of the review and the listed text fields. Use PASS only after reviewing the substance. Report gaps as BLOCKED. The example later in this guide illustrates final sensory checks only.

| Row | Required contents |
|---|---|
| requirements | `goal` identifies users, explicit goals and essential journeys. `constraints` covers implicit and derived needs, boundaries and assumptions. `risk` covers nonfunctional limits and failure modes. `acceptance` gives expected results and executable checks. |
| domain | `source` cites a contract or request. `rule` explains the domain and invariant. `standards` records obligations and evidence for exclusions. `counterexample` gives a plausible violation and its expected result. |
| design | `owner` maps domain objects, state and responsibilities. `flow` traces requirements through interfaces, algorithms and data to checks. `recovery` explains failure behavior. `decision` compares significant alternatives. `review` records how the specialist and architect challenged the design using the counterexample and resolved conflicts. |

Run the installed checker on the same path at each boundary. Capture the result before proceeding.

```sh
python3 "$skill_dir/scripts/check_design.py" "$report" --scope requirements
# Complete and review the design before the next command.
python3 "$skill_dir/scripts/check_design.py" "$report" --scope design
```

The design scope includes both earlier rows. Planning checks defer control replay until the build exists. At integration retain these rows and combine `--scope design` with every affected delivery scope. A structural pass cannot establish that a source is authoritative or that a decision is correct.

## Decide before building

1. Name the user, the decision they need to make, and the outcome they can recognize. Pick one representative journey and the longest realistic content it needs to display. Use the product's components, layout and visual language where they fit.
2. Sketch the primary path and one consequential failure. For each transition, name the trigger, visible feedback, next action and focus or navigation destination. Identify who owns pending input and the authoritative result.
3. Trace the same journey through its public entry point to the state owner. Write down the invariant and the failure point that could break it. For a consequential design choice, compare two feasible approaches against the same failure and explain the choice using project evidence.
4. Before implementation, assign each required check an expected observation and a verification method. When the outcome is observed, write the actual result alongside the evidence. Keep the checks tied to the chosen scope as the design evolves.

## Compare directions on one representative moment

Use [Open design resources](open-design-resources.md) when planning visual or audio treatment. Apply its substitution check before implementation and use the catalog when the project needs a suitable resource.

Use this brief before scaling the design. Fill it with product content and the intended device or playback conditions.

> When [user] encounters [moment], they should notice [signal] first, feel [specific tone], and understand [action or meaning]. Direction A uses [concrete choices]. Direction B changes [one meaningful choice]. Choose [direction] because [tradeoff against the user's goal, brand, or constraints]. Compare the same moment before and after correcting [observed weakness].

Study what a suitable reference does with attention, rhythm, or texture. Translate that principle into original work for this product. Use suitable project assets or original assets where they contribute to the design. Keep a deliberate focal point and give supporting elements space. Remove competing treatments that obscure it.

| Medium | Make one concrete design choice | Inspect the experience and refine it |
| --- | --- | --- |
| Web and application UI | Choose the first read and the next action. Set type roles, spacing rhythm, color roles, and an image or illustration treatment appropriate to the content. | Inspect real content at narrow and wide sizes. Compare the first glance and the action path in the initial, busy, and relevant error states. Reduce competing emphasis before adding decoration. |
| Animation | Storyboard the anticipation, main beat, and settling pose or state. Choose the timing and easing that express intent. | Play the transition at normal speed and inspect the exact moment clarity breaks. Check rapid repeats or interruptions and the reduced motion behavior where applicable. Preserve a clear resting state. |
| Games | Choose a visual hierarchy for playable elements, hazards, background, and HUD. Design shape, value, and motion cues so the player can distinguish them during play. | Capture the same action in ordinary and crowded gameplay. Check silhouette readability and feedback timing while playing. Reduce background contrast or effects where they mask the next decision. |
| Audio and voice | Give speech, music, ambience, and effects separate jobs. Decide where silence helps, and whether a cue should repeat. | Listen to the same time range at comparable volume on representative playback equipment. Check intelligibility, transitions, and repeat fatigue. Test muted use or an equivalent cue when sound conveys essential information. |
| Haptic and spatial | Define what the cue communicates, its intensity, and how the user can adjust it. | Experience the cue on the intended hardware when available. Check that it is distinct from other cues and comfortable when repeated. |

For work that combines media, replay them together and inspect each changed medium. For example, compare a game pickup with sound on and muted. A quieter cue can improve the mix while worsening feedback if the animation gives no confirmation. Keep a check open when the required playback or inspection is unavailable.

When a representative user or design reviewer is available, show the alternatives under the same conditions. Ask what they noticed first, what they thought happened, or which cue was distracting. Record the observation separately from the designer's interpretation. Keep the choice tied to the audience and use context.

## Review the actual experience

| Check ID | Evidence to collect |
| --- | --- |
| `hierarchy` | Inspect the rendered screen with realistic content. Identify the first thing the user notices, the information needed to decide, and the placement of the primary action. Check type scale, alignment, spacing and contrast against the product's design system and applicable accessibility requirements. Remove competing decoration and controls without a user need. |
| `responsive` | Inspect the narrow and wide sizes that the product supports, or the platform's relevant size and text settings. Use long labels and realistic data. Check for clipping, overflow, reading order and the reachability of important actions. |
| `keyboard` | Use the platform's applicable keyboard and focus path. On the web, start from the keyboard, reach the primary control, observe visible focus, and verify focus after an error or a transition. On other targets, exercise applicable focus and navigation behavior using the actual platform. |
| `primary-flow` | Exercise the real public entry point. Observe the result and its completion signal from the user's starting state. |
| `recovery` | Force a credible failure or ambiguous outcome. Observe feedback, retained input, the next action and what happens after retry or resume. |
| `state-owner` | Trace the decision from its public entry point to the implementation that owns the rule or durable result. Inspect another affected caller when it shares that rule. |
| `failure-boundary` | Inject the relevant failure at the boundary and compare observable state before and after. For a retried write, distinguish a lost reply after commit from a rejected write. |
| `compatibility` | Exercise an existing caller or representative earlier data that depends on the affected contract. Record the observed behavior. |

Select `ui` for an affected interface, `sensory` for sensory work without an affected interface, `workflow` for a changed journey, and `architecture` for a consequential ownership or contract change. UI review includes the primary flow and recovery. UI and sensory scopes require the `Art Director & Sensory Experience Designer` perspective through the brief, artifact review, and refinement. Load the active agent's installed `sensory-art-direction.md` directive.

Record `PASS` after observing the expected behavior and `FAIL` after observing a discrepancy. Use `BLOCKED` for a missing prerequisite and `NOT_RUN` for an unexecuted check. Cite the artifact or command and include the concrete observation. For rendered review, record the screen, viewport or device, and state. Give visual hierarchy a considered human or model review of the actual render. If viewing is unavailable, report the layout and accessibility measurements you could obtain and leave the visual judgment open. The checker evaluates completeness and submitted verdicts. The reviewer remains responsible for the quality and accuracy of the evidence.

For interactive scenes add `--scope interactive` to the visual scope, including when controls use direct manipulation. This requires `primary-flow`, `recovery` and `control-response`. In the latter row include `status`, `evidence` (test and build), `action`, `expected`, `observed` and `recovery`. Cite the full control checklist. Any failed control fails the row. Missing observations leave it open. The checker validates the record. Run the actual product to judge correctness.

For example, in a pelican cycling viewer with Pause and Resume, pause mid-ride and compare wheel angles across frames while the unpaused baseline advances. Resume and confirm motion continues without a jump. A changing button label alone misses a disconnected animation clock.

Store results under `checks`, keyed by check ID. Each row supplies `status` and an `evidence` string that identifies the source and records the observation. For passing rows, supply the additional fields shown below. Use the exact role name `Art Director & Sensory Experience Designer` and reviewer mode `human` or `AI perspective`. In `art-direction`, describe the other feasible direction in `alternative` and give the tradeoff in `selection_reason`. In `aesthetic-review`, cite the initial capture in `before_artifact` and the revised capture in `artifact`. Include the device, state, scene, or playback settings in `review_context`, with observations for every changed medium. Earlier UI and sensory reports need these additional fields to pass. The checker validates the record, including distinct capture references. A real review requires inspection of the referenced artifacts.

When the product uses catalog resources, add an `external_resources` list to the `art-direction` row. Each entry needs `name`, `license` (`Apache-2.0` or `CC0-1.0`), `license_evidence` (the specific upstream license or local evidence), and `use`. Apache entries also need `notices`, a reference to where the applicable license and notices are retained. The checker validates declared evidence fields. Verify the exact asset and its terms separately. Reports with no catalog resources can omit the list.

```json
{
  "checks": {
    "hierarchy": {
      "status": "NOT_RUN",
      "evidence": "The dispatch fixture is ready. The rendered narrow queue still needs review."
    },
    "visual-direction": {
      "status": "PASS",
      "evidence": "The queue follows the existing product's editorial visual language.",
      "concept": "Quiet editorial hierarchy for dispatching urgent work.",
      "basis": "Existing product typography and supplied dispatch reference."
    },
    "visual-refinement": {
      "status": "PASS",
      "evidence": "The selected job is easier to identify after the revision.",
      "before_render": "artifacts/dispatch-before.png",
      "after_render": "artifacts/dispatch-after.png",
      "viewport": "390x844 and 1440x900",
      "weakness": "Urgency and the service window competed with the job title.",
      "revision": "Made the job title the focal point and grouped schedule metadata.",
      "observed_improvement": "The title reads first and the time window remains immediately scannable."
    },
    "art-direction": {
      "status": "PASS",
      "evidence": "The art-direction perspective shaped the brief and reviewed the prototype.",
      "design_role": "Art Director & Sensory Experience Designer",
      "designer_participation": "Defined the visual concept and reviewed the first render.",
      "concept": "Quiet editorial hierarchy for dispatching urgent work.",
      "basis": "Existing product typography and supplied dispatch reference.",
      "medium": "Responsive web interface",
      "alternative": "Sort jobs into separate urgency cards with the time in each card.",
      "selection_reason": "Aligned rows let dispatchers compare time windows across jobs without scanning repeated cards."
    },
    "aesthetic-review": {
      "status": "PASS",
      "evidence": "The revised screen makes urgency easier to scan.",
      "reviewer_role": "Art Director & Sensory Experience Designer",
      "reviewer_identity": "Assigned design practitioner",
      "reviewer_mode": "human",
      "before_artifact": "artifacts/dispatch-before.png",
      "artifact": "artifacts/dispatch-after.png",
      "review_context": "390x844 and 1440x900, same urgent job selected in a populated queue.",
      "critique": "Urgency and the service window competed with the job title.",
      "revision": "Made urgency legible beside the title and grouped schedule metadata.",
      "result": "The title reads first and urgency remains immediately scannable."
    }
  }
}
```

### Reuse delivery evidence

Use the selected delivery workflow's existing checklist and review.json. Copy only missing facts from inline prompt compilation. On a handoff, carry the original request, applicable scopes, first unmet gate, evidence references and the next unresolved question. Resume there. Open the domain, architecture and specialist headings that apply. For example a local logic fix needs concise planning and executable regression evidence. Add sensory review for changed sensory output and compatibility checks for changed shared contracts. Missing tools or time never make a triggered check inapplicable.

For an observation, record the check, command or inspection, outcome, source or build identity, relevant inputs and environment, and evidence location in the existing record. One execution may support multiple checks when it exercised each claim. Reuse it only if those facts still match. For browser captures include viewport, scene state and camera where relevant. When identity is uncertain or a dependency changes, rerun affected checks. Never reuse RED as GREEN. Run all mandatory final gates on the delivered candidate.

For substantial work derive the independent scenario from the original request before consulting the checklist. Run that scenario and recovery at the real entry point. Use the resulting observations for matching integration checks and run any remaining checks. Record the observed cause before retrying. Carry the latest evidence into reflection and verify any change reflection makes.

### Render evidence

For a depicted scene put art_brief.json, art_plan.jsonl and review.json together. Add `--scope rsd` to the final UI or sensory command. A neighboring scene brief also activates the evidence check. Keep interactive checks. Design-only requests end with the plan.

**Evidence tier.** New or substantially redesigned compositions use the full protocol below. An incremental change inside an already-approved direction - a tweak, fix or restyle that changes no target's expected result and no composition claim - may use the light tier: before-and-after captures of the same moment at delivery size recorded as visual-refinement evidence, the approved scene map and prototype paths reused unchanged, and one line naming what changed and why it is safe. Record the tier decision in one line. Default to the full tier; choose the full tier whenever the change touches a target's expected result, the scene map, or the composition's claims. A blocked or disputed tier escalates.

1. Before implementation add `moving_view` (boolean) and `visual_targets` to the brief. Use unique IDs for every scene selection and prototype, plus any other critical promise. Give each an observable result label or metric with bounds agreed for the chosen view. For example use `"sun":{"expected":"Left third","metric":"normalized_x","min":0.25,"max":0.4}` and `"orbits":{"expected":"Inner brighter","metric":"inner_minus_outer","min":0.05,"max":1}` for a composition that calls for these differences. Measure against the scene viewport and nearby background at a fixed time. Choose bounds for the actual design.
2. Retain two same-size direction PNGs of the same moment. Put their relative paths in top-level `directions` as a two-element array. Record the choice under art-direction. Save the original before editing. Set aesthetic-review's before_artifact and artifact to local PNG paths for matched before and final captures with identical viewport, camera, time and state recorded in review_context. Reuse the chosen direction as baseline only if it is the real initial build. Match UI refinement references to those files.
3. Before browser execution choose the states needed by control replay and visual review. Keep iteration captures bounded and cheap: reduced scale, bounded evaluation timeouts, no startup auto-render and no fixed debug ports; reserve full-resolution anti-aliased captures for final evidence. Document any resolution fallback forced by a software rasterizer; one slow frame must not cost a session. Capture each required state once per build when it serves both. Inspect the final frame. Record top-level `grayscale` with observed value hierarchy. For moving views include `second_view` (different PNG at the same dimensions) and `view_observation` describing the change. Reuse existing control captures. Compare material response and occlusion. Check small screens and fallback renderers separately when promised.
4. In top-level `visual_results` give each target one row. For example `"sun":{"implementation":"camera.js:42","observed":"Left third","metric":"normalized_x","value":0.32,"crop":[180,90,410,340],"evidence":"Center at x=320 in the 1000 px viewport"}`. Use actual measurements. For labels omit metric and value and record the observed label exactly. Crop bounds are left, top, exclusive right and bottom in final PNG pixels. Inspect prototype regions at native size and describe each defining feature. Reuse coordinates without saving crop files. Cite implementation and observations even for discrepancies. Cite binding self-check results for instantiated families beside them.
5. A mismatch fails fidelity. Missing evidence blocks a pass. Repair and recapture affected views or report the deviation. The checker compares reported outcomes, crop bounds, PNG chunk checksums, dimensions and compressed image bytes. It cannot see the composition, authenticate a screenshot, confirm equal camera state or independently measure reported values. Identify AI self-review accurately.
6. Fidelity is not photometric alone. When no inspectable visual channel is available, machine-verifiable geometric assertions carry fidelity for a depicted scene: every instance rests on its declared support, orientation constraints hold within stated tolerance, and containment and clearance bounds hold. Record geometric results beside visual_results; placement that no assertion binds has unverified fidelity.

### Interactive scene example

Use one directory per scenario. Before drawing, save `scene_plan.json` beside the eventual `review.json`. For example, use `{"pause":"Wheel stops","resume":"Wheel turns"}`. Keep the plan with the report when copying evidence. Passive exports use a separate directory without this file.

Interactive reports require the original plan, including when upgrading an older summary-only report. Keep the summary checks above. Add a top-level `controls` object to the report with exactly the planned IDs. For each ID, use a row like this and copy the original expected result verbatim.

```json
{"status":"PASS","action":"Press Pause while moving","expected":"Wheel stops","observed":"Wheel stops","no_input":"Wheel turns","recovery":"Resume restarted rotation","evidence":"ride.spec build 12 held the angle for ten frames while the baseline advanced"}
```

For each control, derive `observed` from a real test using the plan's exact outcome vocabulary. Put measurement details in `evidence`. Replay from the same start without input for the same duration and record `no_input`. Choose a start where doing nothing misses the target. Replay older prose-only records. Never copy the expectation as evidence.

For measurable behavior use a named metric with inclusive bounds in the plan, for example `{"pitch":{"expected":"Side view","metric":"elevation_deg","min":-5,"max":5}}`. In the row above use the corresponding action, outcome labels, recovery and evidence, plus `"metric":"elevation_deg","value":2,"no_input":75`. Measure relative to the orbital plane with simulation time fixed. A locked camera at 75 degrees must fail. Test framing separately. The checker compares reported data and cannot authenticate a capture or discover abilities omitted from the plan.

Run `python3 "$skill_dir/scripts/check_design.py" review.json --scope sensory --scope interactive` for a scene without a UI. Use `ui` in place of `sensory` for a viewer with controls on screen. The adjacent plan activates interaction checks even if the interactive flag is omitted. Compare the observed behavior with the expectation before assigning status. The script cannot infer missing requirements from an unmarked art report.

### Run the review

Run the checker with the affected scopes chosen before implementation. Set `skill_dir` to the installed TDD Team directory.

```sh
python3 "$skill_dir/scripts/check_design.py" review.json --scope ui --scope architecture
# For sensory work without an interface, use: --scope sensory
```

Exit zero means the submitted record has a passing result for each required check. Exit one keeps the gate open. Use the checker's result to find what needs repair or verification before calling the design verified.

## Worked example for a dispatch queue

A dispatcher needs to assign the oldest urgent job and continue from the same queue position. In the wide view, the queue and selected job share the screen. In the narrow view, show the queue first and open the selected job as its own view. Put urgency and the job's time window near its name. Keep the main assignment action prominent and leave secondary details below it. Render a long job name on the narrow view and try the full path with the keyboard. Returning to the queue should restore scroll position and focus to the originating row.

| Starting point and action | Expected visible result | Expected durable state |
| --- | --- | --- |
| Ready job, confirm assignment | Show pending feedback, then show the assigned worker and return to the queue | One assignment is committed |
| Validation rejects the worker | Keep the selected job and attempted worker, explain the correction, and move focus to the affected control | The job is still unassigned |
| Response disappears after the write commits, then the user retries | Keep the context while reconciling the assignment and surface the confirmed worker | The retry resolves to the existing assignment |

Compare sending a new assignment on every retry with reusing a stable operation identity. If the service already owns assignment state and supports operation identities, resolve retries there so a second caller gets the same result. Test the dropped response against the real write boundary and count the saved assignments. Separately check that an existing assignment caller still receives its documented response. Use screenshots or rendered observations to assess composition and focus, and use interaction and integration tests to check outcomes and stored state.
