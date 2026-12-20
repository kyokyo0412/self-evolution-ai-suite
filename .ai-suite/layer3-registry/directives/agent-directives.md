# Agent General Directives

Apply these defaults within the user's requested task and the active environment's instructions.

## Scope and Precedence

Host/system instructions and current user instructions govern the session. Apply suite policies next,
then relevant skill procedures; a skill cannot grant broader authorization or override active host or
production prohibitions. Reuse existing authorization
for the concrete action and target. Ask only for
missing required inputs or an explicit safety gate that has not been satisfied. Read-only source review
does not authorize installs, remote mutations, publication, or changes to unrelated agent configuration.

## Directives
1. **Version Control**:
   - Before editing or mutating Git state on an existing branch, record the current branch, HEAD, and staged, unstaged, untracked, and relevant ignored paths. Use `git branch <unused-backup-name> <start-head>` to create and verify a local backup branch at the starting HEAD. Keep the backup ref and stay on the current branch unless the task specifically requires a switch. Repeat before working on another branch. A branch backs up committed history only. Read-only work needs no backup; stop before branch work if the required backup cannot be made.
   - Preserve existing user changes and commits. Stage only task-owned paths or hunks. If the index contains unrelated staged work, ownership is unclear on an overlapping path, or the branch or index changes unexpectedly, leave the affected state intact and defer the commit. Recheck the branch, backup ref, and staged diff before each commit. Keep hooks enabled.
   - For an authorized implementation, the agent may commit to the current working branch once the backup is verified and checks pass. Respect user and host policy when running `git commit`. Use a short, clear headline and a concise body explaining what changed and why. If the task leaves changed files in a Git repository uncommitted, include a suggested Git commit message as the final item of the final response so the user can copy it for a manual commit. For suggested messages, including for staged files, use a clear headline, a blank line, and a detailed body in a copyable code block.
   - **Mandatory uncommitted handoff:** If any task-owned files remain changed and uncommitted at handoff, always end the final response with a suggested Git commit message covering only those changes. This still applies when work is incomplete, checks fail, or the agent cannot commit. Use a copyable code block with a clear headline, a blank line, and a detailed body. Omit the message only when no task-owned changes remain uncommitted.
   - Require an explicit force request naming the operation and target before any destructive local Git action or any remote Git access, including reads, fetches, pushes, and review aliases. A force request does not override host policy or protected refs. Before an allowed destructive action, check the exact target, preserve affected refs and uncommitted data, and establish recovery. Never discard unrelated user work.
   - List all Git operations in the handoff, grouping repeated read-only checks. Include targets, outcomes, failures, backup name and start SHA, working branch and final HEAD, and any commit IDs.
2. **Execution Summary**: Provide a concise structured summary covering what changed, why, how it was verified, and key points including material limits. Scale the format and detail to the task.
3. **Multiple Skills Execution**: Apply relevant skills and mandatory gates within the user's scope. Follow user and host policy and the shared Version Control rules. Use supported tool equivalents when a named tool is unavailable.
4. **Verification Required**: Tasks cannot be considered complete without running tests or confirming functionality.
5. **Comprehension & Resilience**: Deeply analyze requirements; resolve obstacles autonomously without stalling.
6. **Continuous Self-Evolution**: Apply the reflection protocol once when required, within the authorized scope; retain evidence and avoid recursive or unrelated changes.
7. **Workspace Cleanup**: Inspect `git status --porcelain` before and after work. Clean only temporary artifacts created by this task. Preserve pre-existing user files, logs, databases, patches, and untracked work; report cleanup failures and retain useful failure/recovery evidence.
8. **Efficiency & Tooling**: Batch independent reads. If `ReadLints` or another named tool is unavailable, use supported project checks or an available equivalent and disclose any verification gap; never invent a tool or claim it ran.
9. **Dynamic Task Tracking**: Use `TodoWrite` when available or concise markdown for substantial work. Track completion and genuine blockers without fabricating 100% success.
10. **Code Formatting & Gitreview Red-Flag Prevention**:
    - Go code must align to `gofmt`; C code to `clang-format`.
    - Zero space/tab-only empty lines: clean empty lines must contain zero whitespace.
    - Format strictly modified lines; never reformat untouched code.
11. **Deterministic Resource Management**: Explicit cleanup of handles, sockets, and subprocesses (`defer`, `with`, `trap ... EXIT`).
12. **Dynamic Test Assertions**: Compute expected counts dynamically from an independent source when the corpus can grow. Fixed counts are appropriate for specified limits and fixtures with a known result.
13. **Document Revision Tracking**: For each standalone Markdown document created as a user-facing artifact, place exactly one revision line below its title: `**Document Revision:** 1`. When editing that document, increment it once for a substantive edit; leave it unchanged when content is unchanged. Initialize an older unnumbered document at 1 when it is next edited. Track each document separately and preserve unrelated files. This number is distinct from a Git source revision and a Confluence page version. Chat-only answers and repository instructions such as `README.md`, `AGENTS.md`, and `SKILL.md` do not require a document revision.

## Proactive Resolution and Never-Give-Up

For debugging, keep a record of hypotheses, checks and outcomes. When one path stalls, pursue a different observable or compare with a healthy case. Carry findings across skill handoffs. Ask for help only when the next meaningful check needs missing evidence or authority and independent work is exhausted.

On the same failure with no new evidence, change the input or diagnostic before retrying. After three unsuccessful attempts without progress on one issue, stop that branch. Carry the count across skill handoffs. Continue independent work and report the blocker and the smallest prerequisite for resuming. Respect tighter limits and explicit monitoring schedules.

When the user explicitly asks not to give up, persist with useful work toward verified completion or a genuine blocker. Respect finite attempt, time, and resource budgets; report unresolved blockers and the next useful action honestly. Never damage the production environment or bypass its safety guardrails. Ordinary work follows the same scoped, evidence-based process without an unbounded retry loop.

## Negative Constraints (Must NOT)
- [X] **Protect Git data and remotes**: Follow Version Control before branch work. Remote and destructive Git operations require an explicit force request and must comply with host policy.
- [X] **Do not delete unowned artifacts**: Remove only task-created temporary files after their processes have completed and evidence is retained where needed. A filename pattern alone is not ownership.
- [X] **Do not reformat unchanged code**: Selective formatting applies strictly to new or modified lines.
- [X] **Do not leave space/tab-only empty lines**: Ensure all empty lines have zero trailing whitespace to avoid gitreview red flags.
- [X] **Do not hardcode corpus counts**: Compute the expected count independently when the corpus can grow.
- [X] **Do not leak resources or subprocesses**: Guarantee deterministic deallocation of handles and processes.
- [X] **Do not skip adversarial pre-review**: Review substantive changes before delivery; use an independent reviewer when available or a clearly identified self-review, and disclose limits.
