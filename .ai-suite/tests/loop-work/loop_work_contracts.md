# Loop-Work Contracts

These are instruction requirements. Deterministic contract tests check declared
obligations and forbidden contradictions; they do not prove an agent will follow
them or measure model quality.

## Inputs and scope

- Resolve a positive integer N, a selected available skill, the complete target,
  and the original goal. Clarify invalid or missing essential inputs.
- Every iteration applies the whole selected workflow to the same complete
  target. Do not divide files, review dimensions, or lifecycle stages across
  iterations.
- Inspect all applicable behavior, error/security handling, resource/performance
  bounds, and maintainability on every pass. Specialist checks apply only where
  relevant; no universal coverage percentage or defect-free proof is promised.

## Completion and recovery

- Execute all N requested iterations. Clean tests or apparent convergence alone
  do not justify an early exit.
- User cancellation, changed scope, required authorization, unsafe action,
  external blockers, and finite resource budgets take precedence. Report the
  actual completed count and remaining work; do not invent completion.
- An iteration completes only after its required work and checks complete.
  Failed required checks keep that iteration incomplete. If k iterations are
  complete, remaining work is N-k, including any currently incomplete iteration.
- Continue directly in the current session. Use a continuation/scheduler only
  when the host actually supports it. Never invent background wake-up tools.
- Checkpoint before a context/resource boundary with target, original goal,
  completed k, remaining N-k, evidence, blockers, and next action.

## State log and output

Maintain `.loop_state.md` with each iteration's plan, actual changes, decisions,
commands/results, applicability, and unresolved items. A pass with no new defect
is valid; never manufacture edits or claim greater measured quality without
evidence.

After N completed iterations, output the full multi-iteration summary. Inner
skill reports return control to this outer loop. Cursor's interactive wrapper
applies only when explicitly enabled; other agents use supported chat/input.
An explicit Reflection request takes control while preserving the loop checkpoint.

Preserve user files, pending merge inputs, and evolution evidence; remove only
task-created temporary files. Apply the shared Version Control directive to each
iteration. Verify the backup before branch work, preserve it across iterations,
and include Git operations in the handoff.
