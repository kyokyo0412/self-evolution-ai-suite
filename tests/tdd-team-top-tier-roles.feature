Feature: Applicable team responsibilities
  Scenario: Applicable workflow contract
    Given the task scope and available delegation tools
    When the TDD instruction contract is reviewed
    Then eleven review perspectives are available without claiming separate experts

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When the task has no UI or safety-critical requirements
    Then those specialist dimensions are recorded as not applicable

