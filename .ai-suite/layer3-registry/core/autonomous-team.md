---
name: autonomous-team
description: Deliver a scoped feature through planning, implementation, review, and executable verification. Use when requesting autonomous team workflow, full feature delivery, or end-to-end integration testing.
triggers:
  - autonomous team
  - end-to-end delivery
  - PM Architect Developer SDET
  - feature build with tests
  - complete development cycle
---

# Autonomous Software Team

## Inputs and authority

Establish the requested outcome, repository, acceptance cases, compatibility constraints, and available environments. Infer routine choices from project evidence; ask early for missing essential information or required authorization while continuing independent work. Work within user scope and host policies. Use supported tools; role names describe responsibilities, not proof that separate agents ran.

## Team responsibilities

- **PM:** Requirements, scope, acceptance evidence, and dynamic Master To-Do list.
- **Architect:** Interfaces, state integrity, failure recovery, and affected resource bounds.
- **Developer:** Minimal maintainable implementation and deterministic cleanup.
- **SDET / QA Lead:** Meaningful assertions, boundaries, failure paths, regression checks, and recorded test results.
- **Technical Writer:** Update relevant existing documentation and explain operational changes. For a standalone Markdown document artifact, use `**Document Revision:**` below its title and increment it once for a substantive edit; leave unchanged documents at their current number. If a diagram helps explain the result, follow `document-diagrams.md` and create a polished standalone SVG asset linked from the Markdown.

Instantiate UI, mobile, regulatory, or other specialists only for affected concerns. Any work creating or materially changing a visual, audio, motion, haptic, spatial, or other sensory experience must include the **Art Director & Sensory Experience Designer** perspective from brief through final aesthetic review. Load the active agent's installed `sensory-art-direction.md` directive; identify whether the perspective is a human practitioner or AI perspective and do not claim human review when none occurred. Review a representative rendered, played, or otherwise inspectable artifact, record a specific critique and evidence-based refinement, then inspect the revised artifact. Use `check_design.py --scope ui` for interfaces and `--scope sensory` for non-UI sensory work. Both scopes require passing `art-direction` and `aesthetic-review` checks; a missing artifact inspection leaves aesthetic quality unverified. Use `tdd-team` when test-first or BDD stages are requested; preserve its RED/GREEN and review gates rather than running conflicting parallel workflows.

For every new or substantially changed user interface, agree on a product-specific visual concept before implementation. Ground it in the existing brand, design system, user context or supplied references; use real content and a deliberate composition instead of shipping a generic starter layout. Follow the `render, critique, revise` loop: inspect the actual screen at the narrowest supported size and a representative wide size, critique hierarchy, typography, spacing, color, imagery and interaction states, fix the most visible weakness, then re-render the same content. Require the `visual-direction` and `visual-refinement` outcomes from the TDD Team UI design review; use its `check_design.py --scope ui` gate when available. Keep the design distinctive and coherent without adding decoration that does not serve the product. A missing render keeps visual quality unverified.

For visual or audio changes, load TDD Team's installed `open-design-resources.md` and design review reference. Use the substitution check and compare two feasible treatments of one representative moment once across planning and RSD. Record the tradeoff for the intended audience and the license evidence for catalog resources used in the product. Preserve a first capture and compare it with the revised capture in the same context. For mixed media, review each changed medium and replay them together. When the checker or required inspection is unavailable, report the corresponding verification gap.

For a consequential change to state or interfaces, carry the actual caller, state owner, failure point and observable recovery check into the delivery checklist. When TDD is active, reuse its selected development profile and acceptance cases.

For a shared product rule, reproduce the reported caller and verify the repair through another existing caller of the same owner. If coverage is requested, select the implementation scope before reading the report. Use the TDD Team coverage helper when its line metric and input format match the project's requirement.

## Execution Protocol

Use one delivery run across roles. When TDD Team owns a phase, consume its record and continue at the first unmet gate. Share one checklist. Reuse a passing observation only for unchanged inputs, build, scope and environment. Rerun affected checks and all mandatory final gates. During Plan, run only the outstanding work from TDD Team Phases 1 and 2 using its installed design review guide and checker. Require `--scope requirements` before design and `--scope design` after domain and architecture review before implementation. Carry review.json across handoffs. Apply TDD Team's task tiers: T0 and T1 use its consolidated task-record fast path; T2 and T3 keep the full ceremony. Keep dependent work blocked on missing required evidence. Follow [the shared checklist and evidence rules](references/tdd-team/design-review.md#reuse-delivery-evidence) in TDD Team’s installed reference.

Apply principle 6 in `primary-rule.md` during planning. Derive essential tasks from the original user goal, then trace each action through the owning state to its result and recovery check. For examples, consult TDD Team's installed product design reference when available.

For interactive scenes, save the control checklist as `scene_plan.json` beside the final review before art work begins. Follow the TDD Team design review format for each control and add `--scope interactive` to the visual review. Return from the art substep to implementation and replay each input and recovery on the final build. For new or substantially redesigned visual compositions, load TDD Team's installed `recursive-scene-design.md`. Use the original art brief and return only the Art Director's reviewed art plan from RSD. Check its written constraints with `check_scene_tree.py art_plan.jsonl --art-brief art_brief.json`. Resume the caller's design and engineering steps. For depicted scenes and objects include the `scene` map and append `--require-scene` to that check. For visible composite objects including natural bodies and merchandise also append `--require-prototypes` and plan local O0–O4 detail per distinct family unless another local depth is requested. Before implementation freeze visual_targets in art_brief.json beside review.json. During implementation render the full graybox before refinement. Compare real captures with the plan and verify behavior independently. Apply the RSD caller capture review to full views and crops after refinement. For depicted scenes add `--scope rsd` to the final UI or sensory check. Visual evidence follows the Render evidence tier rule. Report plan status, observed fidelity - geometric assertions plus photometrics where available - and functional results separately. Reject unfinished primitives, color-only clones, tiled glints and ungrounded materials unless explicitly intended. Derive placement, region and offset constants from one shared source; measurement regions reference the same constants as the scene instead of hand-copied coordinates, and quantity-to-layout conversions clamp to container dimensions. For audio, listen to the complete rough mix before refining the focal cue, then replay the combined experience.

1. **Plan:** Use the current source and rule findings from the handoff. Inspect missing or changed evidence. Record requirements, risks, intended edits, and acceptance commands in the shared checklist. Include one observable quality criterion for the user's main goal and revisit it at closure. Capture baseline failures separately.
2. **Implement and verify:** Choose the smallest behavior increment. SDET audits tests against the requirement before execution; use existing regressions or add meaningful failing cases for behavior defects. Developer implements and runs affected checks. Use parallel tool calls for independent reads/checks; keep dependent edits sequential.
3. **Review and refactor:** Challenge assumptions and verified failure paths before delivery. Apply SOLID/DRY where it improves the change. Use deterministic resource cleanup (`defer`, context managers, `finally`, `trap ... EXIT`). Apply `gofmt` for Go, `clang-format` for C, and project language standards to modified code only; never reformat unchanged lines. Clean whitespace-only blank lines to avoid gitreview red flags. Run ReadLints when available or the project's equivalent linter checks.
4. **Closure:** Run relevant integration/end-to-end checks only in authorized environments. Update documentation proportionate to changed behavior. Reconcile every To-Do item with evidence; report passed, failed, blocked, and not-applicable checks separately. Failed or blocked work remains incomplete and unchecked; never manufacture a fully checked list.

Before closing the checklist, apply **Automatic product iteration** from `primary-rule.md`. Exercise the delivered workflow as the user, compare before and after against the same expected outcome and record any remaining gap. Reuse a second pass already performed by TDD Team on this build.

## Recovery and output

Update the To-Do list as new issues, evidence, or scope changes arise; continue outstanding work within authorization and keep blocked items visible.

After three consecutive failures, reassess the cause and try a bounded alternative within the task's time and attempt budget. If an essential external blocker remains, preserve the current patch, completed work, failing evidence, and next action; request only the missing input or authorization. Do not loop indefinitely or bypass a required gate.

Report what changed, why, how it was verified, remaining risks, and focused workspace status. A failed required check prevents a completion claim. Apply the shared Version Control directive. Verify a local backup branch before edits, preserve user changes, and list Git operations at handoff.

## Negative Constraints (Must NOT)

- [X] Do not stop useful authorized work merely to request approval between routine phases.
- [X] Do not hide failures, replace tests with placeholders, or delete meaningful failing tests to obtain green.
- [X] Do not modify unrelated files, reformat unchanged code, expose secrets, or leak subprocesses/resources.
- [X] Do not run destructive remote operations or bypass required authorization.
- [X] Do not stage unrelated user changes or bypass the shared Version Control directive.
