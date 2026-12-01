Feature: Requirements before implementation
  Scenario: Applicable workflow contract
    Given legacy behavior and the user's requested outcome
    When the TDD instruction contract is reviewed
    Then a scoped acceptance matrix records relevant risks and checks

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When a material requirement cannot be inferred from local evidence
    Then only the dependent work waits for clarification
