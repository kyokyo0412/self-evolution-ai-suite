Feature: Adversarial review grounded in evidence
  Scenario: Applicable workflow contract
    Given the final diff, relevant callers, tests and test runner
    When the TDD instruction contract is reviewed
    Then verified findings include concrete triggers, impact and evidence

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When a required regression fails or a service is unavailable
    Then the workflow reports failure or incomplete validation
