Feature: Complete requested loop iterations with honest continuation
  These scenarios specify instruction contracts, not executed model evaluations.

  Scenario: Clean checks do not silently reduce the requested count
    Given the user requests N complete iterations of an available skill on target A
    And N is a resolved positive integer within the authorized resource budget
    When an early iteration finds no verified defect
    Then the agent continues the remaining iterations on the complete target A
    And it does not invent defects or unnecessary edits to demonstrate progress

  Scenario: Continuation uses supported capabilities
    Given iteration i is complete and i is less than N
    When the current session has capacity for independent continued work
    Then the agent proceeds directly to iteration i+1
    And it does not assume a background sleeper or notification tool exists
    When the context must end before N iterations finish
    Then it records completed and remaining iterations plus the next action
    And it does not claim the remaining iterations ran

  Scenario: Every iteration keeps the complete review scope
    Given the selected skill applies to behavior, errors, security, resources, and maintainability
    When any iteration runs
    Then it inspects every applicable dimension across the full target
    And it does not rotate dimensions or split the target among iterations
    And it reports unavailable checks and not-applicable dimensions accurately

  Scenario: A blocker does not count as a completed iteration
    Given k iterations completed before a required check fails in the current iteration
    When a bounded reassessment cannot resolve the external blocker
    Then the current iteration remains incomplete
    And the checkpoint records N-k remaining iterations including the current one
    And the agent reports the missing input or external condition

  Scenario: Interactive follow-up is scoped to its host and activation
    Given Cursor's separate interactive workflow is explicitly enabled
    When all N iterations complete
    Then the agent gives the full loop summary before its supported follow-up
    Given another agent has no AskQuestion tool
    Then the loop does not require an invented tool or interactive continuation
