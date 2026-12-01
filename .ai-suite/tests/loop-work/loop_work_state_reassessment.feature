Feature: Iterative reassessment and truthful state logging
  These scenarios specify instruction contracts, not executed model evaluations.

  Scenario: Goal and full target remain stable
    Given the user requests N iterations of task X on target A
    When each iteration begins
    Then its goal remains the original goal for X
    And its target remains the complete target A
    And its plan reflects current evidence and prior outcomes

  Scenario: State records observed work
    Given an iteration has executed its required work and checks
    When the agent appends to .loop_state.md
    Then the entry identifies the iteration and original goal
    And it records the plan and actual changes
    And it records commands, outcomes, applicability, and unresolved items
    And a pass without new findings does not require manufactured changes

  Scenario: Completion is measured by executed iterations
    Given all N iterations have actually completed
    When the final summary is assembled
    Then it reports goal progress and the observed validation evidence
    And it discloses unresolved risks and unavailable verification
    And it does not certify defect freedom or treat self-evaluation as a test result

  Scenario: Explicit reflection preserves unfinished loop work
    Given k of N iterations are complete
    When the user explicitly requests Run Reflection
    Then the agent handles that request and preserves the loop checkpoint
    And it does not count the remaining N-k iterations as executed
