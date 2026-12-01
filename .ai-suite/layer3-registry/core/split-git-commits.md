---
name: split-git-commits
description: Split an existing local commit range into cohesive commits on an isolated branch. Use when a user asks to split, reorganize, or clean up Git commit history.
triggers:
  - split git commits
  - split a large commit
  - reorganize commit history
---

# Split Git Commits

Rebuild a selected local commit range as a serial set of reviewable commits. Preserve the original branch and every user-owned working file. An explicit request to split commits authorizes only local work on the new branch; active host policy still controls whether the agent may run `git commit`.

## Authorization and interaction

The explicit split request authorizes the full local workflow within the selected range and active host policy. Reuse authorization across the complete series: inspect local refs and diffs, create the new branch in the current checkout, stage slices, run checks, and make permitted local commits without seeking permission again. Do not ask for approval before each command, slice, test, or local commit when that action is already authorized. Give concise progress updates and reserve the full commit messages and branch summary for the handoff.

Ask only when the input range cannot be resolved unambiguously, an active host policy requires a separate approval, or the next action would exceed the requested local scope. First finish independent analysis and make the proposed action concrete; then bundle required questions into one concise request. Never treat silence as approval. A host prohibition on autonomous commits still requires the manual-commit fallback below; do not repeatedly ask to bypass it.

## Workflow

1. **Resolve input and preserve state.** Resolve the input commit range and its base from local refs; the range must end at the original branch HEAD so the final tree comparison is unambiguous. Never assume `main` or fetch a remote ref. Record the original branch, HEAD, tracked worktree status, untracked paths, and remote-tracking ref IDs. Require a clean tracked index and worktree before switching branches; if staged or unstaged tracked changes exist, stop without switching, stashing, or discarding them. Preserve untracked files and reject checkout collisions with the base or planned slices before mutation. Reject ambiguous ranges and branch-name collisions. A single checkout cannot keep the original branch checked out during reconstruction; preserve its ref and report the checkout switch.
2. **Understand the change.** Inspect the combined diff and each commit, including added files, deletes, renames, binary files, and submodules. Map changed functions, callers, tests, and behavior; identify the function or feature each change implements and its dependencies. Use the actual repository design and test commands, not file names alone, to decide slice boundaries.
3. **Plan a series.** Group source, tests, and necessary documentation for one behavior in each slice. Seek high cohesion and low coupling; put shared prerequisites before dependent behavior and keep independently reviewable changes separate. Record a dependency order, file or hunk inventory, expected outcome, and validation for every slice. Preserve the input range's final behavior and tree unless the user explicitly requested a code change.
4. **Isolate the reconstruction.** Create and verify a local backup branch at the original HEAD before switching. Create a new local branch at the resolved base and switch the current checkout to it only after the clean-tracked-state and untracked-collision checks pass. Use an unused branch name. Do not run `git worktree add` or create another checkout. Never reset or rewrite the original branch. Do not fetch, push, or write to any remote. Record the new branch and original branch HEAD for recovery; on failure leave the new branch checked out for recovery and retain all user files. Do not use `cherry-pick`, `rebase`, or `git am` to import tangled commits without reviewing their effects.
5. **Build serial commits.** Create and verify a local backup branch at the reconstruction branch's starting HEAD before applying slices. Prepare one slice at a time in dependency order. Apply only its named files or hunks on the new branch, stage only that slice, inspect `git diff --cached --check` and its full staged patch, and verify the remaining input changes are accounted for. Aim for at least 251 changed lines when cohesion allows. Measure added and deleted text lines with `git diff --cached --numstat`, report binary changes separately, and explain smaller coherent slices; never pad a patch or combine unrelated behavior to reach the size preference.
6. **Validate each slice.** Run slice tests and coverage before presenting each commit, using the repository's actual tools and a baseline for pre-existing failures. Require measured test coverage strictly above 90% for affected executable code, both for each slice and for the final series. For documentation-only slices, mark code coverage not applicable; if measurement is unavailable or below the threshold, report the block and do not claim the gate passed. Run relevant lint and integration checks, and never weaken tests to raise the percentage.
7. **Create commits within authority.** After the slice passes review, create each local commit only on the new branch, with a clear headline and body describing the cohesive behavior and tests, when the explicit user request and active host policy permit it. If host policy forbids commits, prepare the staged slice and complete message for the user to commit manually; stop dependent work until that commit exists. Never bypass a prohibition with `commit-tree`, `git am`, or another commit-producing command. Show every complete commit message to the user in a copyable code block, including a headline, blank line, and descriptive body, even when a local commit was created.
8. **Prove completion.** Compare the final tree with input HEAD, using the resolved refs rather than assumed branch names. Check that every input change is present exactly once, the original branch ref and remote-tracking ref IDs are unchanged, all new commits are on the new branch, and pre-existing untracked files remain intact. List all Git operations and outcomes, including both backup refs. Report the new branch name, base commit, and resulting HEAD, plus each commit's purpose, changed-line count, coverage and test evidence, final comparison, current checkout path, and any manual step or recovery state. Do not claim a commit exists until its ID is observed.

## Negative Constraints

- Never push, open a PR, or mutate a public or remote upstream repository.
- Never rewrite or reset the original branch, or clean, auto-stash, or discard user changes. Switch the current checkout only after its tracked state is clean and untracked files are safe.
- Never make an unrelated or failing commit to meet the 251-line preference; cohesion, correctness, and measured coverage take priority.
- Never create local commits outside the explicit split request, the isolated branch, or active host authority.
- Never claim the series is complete when a required manual commit, coverage gate, or final tree comparison remains unresolved.
