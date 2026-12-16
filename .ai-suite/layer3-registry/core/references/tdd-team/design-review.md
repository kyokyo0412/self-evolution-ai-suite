# Design review for product changes
**Document Revision:** 8

## Decide before building

1. Name the user, the decision they need to make, and the outcome they can recognize. Pick one representative journey and the longest realistic content it needs to display. Use the product's components, layout and visual language where they fit.
2. Sketch the primary path and one consequential failure. For each transition, name the trigger, visible feedback, next action and focus or navigation destination. Identify who owns pending input and the authoritative result.
3. Trace the same journey through its public entry point to the state owner. Write down the invariant and the failure point that could break it. For a consequential design choice, compare two feasible approaches against the same failure and explain the choice using project evidence.
4. Before implementation, assign each required check an expected observation and a verification method. When the outcome is observed, write the actual result alongside the evidence. Keep the checks tied to the chosen scope as the design evolves.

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

Select `ui` for an affected interface, `sensory` for non-UI audio, motion, haptic, spatial, or other sensory work, `workflow` for a changed journey, and `architecture` for a consequential ownership or contract change. UI review includes the primary flow and recovery. UI and sensory scopes require the `Art Director & Sensory Experience Designer` perspective through the brief, actual artifact review, and evidence-based refinement. When several scopes apply, include their checks together. Load the active agent's installed `sensory-art-direction.md` directive. Use the sensory scope for hearing, touch, motion, and spatial work that has no interface. This is the sensory scope for audio or other auditory, touch, motion, and spatial experiences.

Record `PASS` after observing the expected behavior and `FAIL` after observing a discrepancy. Use `BLOCKED` for a missing prerequisite and `NOT_RUN` for an unexecuted check. Cite the artifact or command and include the concrete observation. For rendered review, record the screen, viewport or device, and state. Give visual hierarchy a considered human or model review of the actual render. If viewing is unavailable, report the layout and accessibility measurements you could obtain and leave the visual judgment open. The checker evaluates completeness and submitted verdicts. The reviewer remains responsible for the quality and accuracy of the evidence.

Store results under `checks`, keyed by check ID. Each row supplies `status` and an `evidence` string that identifies the source and records the observation. For a passing `visual-direction` check, also supply non-placeholder `concept` and `basis` strings. For a passing `visual-refinement` check, supply `before_render`, `after_render`, `viewport`, `weakness`, `revision` and `observed_improvement`. Both UI and sensory scopes require `art-direction` (`design_role`, `designer_participation`, `concept`, `basis`, `medium`) and `aesthetic-review` (`reviewer_role`, `reviewer_identity`, `reviewer_mode`, `artifact`, `critique`, `revision`, `result`). The `ui` scope additionally requires `aesthetic-rubric`: a `rubric` object with one concrete verdict per dimension (`hierarchy`, `contrast`, `spacing_alignment`, `typography`, `brand_consistency`, `primary_action_clarity`) and `final_inspection`, an existing file re-inspected after the last revision, plus `visual_metrics`, an existing `check_visual_metrics.py` report whose status is `PASS`. For web interfaces, run `check_visual_metrics.py` against the final HTML artifact; it measures palette, type scale, font families, spacing-grid discipline, and emoji usage over embedded CSS and visible text (external stylesheets and script-driven styling are out of scope). Work the loop until the rubric supports the result: critique the render, revise, re-render the same content, and re-inspect the final artifact against every dimension. The `ui` scope also requires `independent-review`: a fresh-context reviewer who has seen only the review bundle records an `approve` or `reject` verdict; a `reject` fails the gate even when the producing row claims `PASS`. The bundle contains the minimal brief (audience, intent, concept, rubric dimensions) and the final rendered artifacts — never critique history, producer notes, or test results. Run the review in a new agent session or with a human reviewer; disclose the reviewer mode honestly. Record `producer_family` and `reviewer_family`; an AI reviewer must come from a different model family, or a concrete `waiver_reason` must explain why no second family was available. The `ui` scope also requires `refinement-loop`: an `iteration_log` file holding at least two refinement rounds (configurable with `--min-iterations`), each recording existing `before` and `after` artifacts and a concrete critique. Use the exact role name `Art Director & Sensory Experience Designer` and identify reviewer mode as `human` or `AI perspective`. For a passing `visual-refinement` and `aesthetic-review`, `before_render`, `after_render`, and `artifact` must each name one existing file; relative paths resolve against the report file's directory, and absolute or `~`-prefixed paths resolve directly. The checker verifies evidence presence, role, mode, and artifact-path existence; it cannot judge the artifact's sensory quality. Example artifact paths must point to actual reviewed work in a real review. For example, an outstanding check could be recorded as follows.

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
      "medium": "Responsive web interface"
    },
    "aesthetic-review": {
      "status": "PASS",
      "evidence": "The revised screen makes urgency easier to scan.",
      "reviewer_role": "Art Director & Sensory Experience Designer",
      "reviewer_identity": "Assigned design practitioner",
      "reviewer_mode": "human",
      "artifact": "artifacts/dispatch-after.png",
      "critique": "Urgency and the service window competed with the job title.",
      "revision": "Made urgency legible beside the title and grouped schedule metadata.",
      "result": "The title reads first and urgency remains immediately scannable."
    },
    "aesthetic-rubric": {
      "status": "PASS",
      "evidence": "The final render was re-inspected against every rubric dimension.",
      "rubric": {
        "hierarchy": "The job title reads first; urgency is the second element.",
        "contrast": "Body text exceeds 4.5:1 contrast against its surface.",
        "spacing_alignment": "Cards share a 4pt grid aligned to the title column.",
        "typography": "Two type scales only; labels use the product medium weight.",
        "brand_consistency": "Colors and radii match the dispatch design system.",
        "primary_action_clarity": "The primary action is the only filled button."
      },
      "final_inspection": "artifacts/dispatch-after.png",
      "visual_metrics": "metrics-report.json"
    },
    "independent-review": {
      "status": "PASS",
      "evidence": "A fresh-context reviewer approved the final render against the brief.",
      "reviewer_role": "Independent Reviewer (fresh context)",
      "reviewer_mode": "AI perspective",
      "verdict": "approve",
      "notes": "Hierarchy, contrast, spacing, typography, brand, and primary action read cleanly.",
      "producer_family": "gpt",
      "reviewer_family": "claude",
      "brief": "brief.md",
      "artifact": "artifacts/dispatch-after.png"
    },
    "refinement-loop": {
      "status": "PASS",
      "evidence": "Two refinement rounds were recorded and re-inspected.",
      "iteration_log": "iteration-log.json"
    }
  }
}
```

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
