Feature: Canonical compiler availability and mode selection
  These are instruction requirements, not an executed model evaluation.

  Scenario: Legacy phrases select the canonical capability
    Given the active catalog contains prompt-compiler
    When the user invokes AI Expert or Prompt Architect
    Then the agent resolves the canonical prompt-compiler instructions
    And it does not require a missing ai-expert.md artifact

  Scenario: A prompt artifact request does not authorize implementation
    Given the user requests a reusable prompt
    When prompt-compiler selects Draft prompt mode
    Then it returns the requested prompt artifact
    And it does not implement the prompt's contents without authorization

  Scenario: Authorized implementation continues after analysis
    Given the user already authorized implementation
    When prompt-compiler supports that task in Inline analysis mode
    Then it records a scoped execution brief and continues the work
    And it does not add a second execution approval merely for compiling the brief
