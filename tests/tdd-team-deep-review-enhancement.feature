Feature: Review depth follows affected behavior
  Scenario: Applicable workflow contract
    Given the requirement, interface and implementation contracts
    When the TDD instruction contract is reviewed
    Then boundary, resource and error paths receive relevant checks

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When a claim has only a keyword or mocked check
    Then that evidence is distinguished from real system execution
