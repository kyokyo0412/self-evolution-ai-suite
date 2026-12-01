Feature: Split local Git commits into a coherent series
  As an AI Suite user
  I want a local commit range reorganized on a separate branch
  So that each commit is cohesive, reviewable, and safe to publish manually

  Scenario: Analyze the input before choosing slices
    Given an explicit local input commit range ending at the original branch HEAD and its base
    When the split workflow inspects its combined diff and individual commits
    Then it maps changed functions, callers, tests, and behavior to features
    And it orders cohesive, low-coupling slices by their dependencies

  Scenario: Preserve the original branch and upstream
    Given the original checkout has a clean tracked index and worktree plus untracked user files
    When the workflow checks for checkout collisions and switches to a new local branch at the input base
    Then the original branch ref and untracked user files remain unchanged
    And it verifies backup refs at the original and reconstruction starting commits
    And it does not create a Git worktree
    And no fetch, push, or other remote write occurs

  Scenario: Reject a dirty checkout before switching branches
    Given the original checkout has staged or unstaged tracked changes
    When the workflow checks its branch-only preconditions
    Then it stops before changing branches and preserves all user work

  Scenario: Validate each candidate commit
    Given a coherent slice has been staged on the new branch
    When the workflow reviews its patch and runs its affected tests
    Then it prefers more than 250 changed lines only when cohesion allows
    And affected executable code has measured test coverage strictly above 90%
    And a missing coverage result or failed required check blocks completion

  Scenario: Apply the scoped local commit exception
    Given the user explicitly requested a split and active host policy permits local commits
    When a candidate slice passes review and verification
    Then the agent may create a local commit only on the new branch
    And it never pushes or rewrites the original branch

  Scenario: Reuse one request for the full local split
    Given the user requested the split and the input range is unambiguous
    When the workflow switches to the new branch, stages slices, tests, and makes permitted local commits
    Then it does not ask for approval before each operation or commit
    And it asks only for unresolved input, a required host-policy gate, or a scope change

  Scenario: Fall back when active host policy forbids commits
    Given active host policy forbids autonomous commits
    When a candidate slice is ready
    Then the staged patch and full commit message are handed to the user
    And dependent work waits until the user creates that commit

  Scenario: Prove the final series is complete
    Given the selected input changes have been split into serial commits
    When the workflow compares the new branch with the input HEAD
    Then the final tree matches the input HEAD
    And every input change is accounted for exactly once
    And the original branch and remote refs remain unchanged
