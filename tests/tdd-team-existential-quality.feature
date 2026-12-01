Feature: Evidence-based quality gates
  Scenario: Quality claims require observable evidence
    Given the TDD workflow describes its verification requirements
    When its quality contract is checked
    Then failed required checks block delivery
    And limitations are reported without unsupported certification

  Scenario: Missing quality requirements are rejected
    Given a valid TDD workflow
    When a required evidence or failure-reporting policy is removed
    Then the quality contract fails
