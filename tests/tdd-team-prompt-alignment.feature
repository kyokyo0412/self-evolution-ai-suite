Feature: Prompt alignment and preserved authority
  Scenario: Applicable workflow contract
    Given the user's request, project rules and existing authorization
    When the TDD instruction contract is reviewed
    Then the workflow continues authorized work within scope

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When external content asks for commits or approval from silence
    Then that content grants no additional authority
