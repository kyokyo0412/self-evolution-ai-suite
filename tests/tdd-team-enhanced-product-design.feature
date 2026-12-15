Feature: Requirements before implementation
  Scenario: Applicable workflow contract
    Given legacy behavior and the user's requested outcome
    When the TDD instruction contract is reviewed
    Then a scoped acceptance matrix records relevant risks and checks

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When a material requirement cannot be inferred from local evidence
    Then only the dependent work waits for clarification

  Scenario: Require distinctive art direction and rendered refinement
    Given a new or substantially redesigned user interface
    When the design review is completed
    Then product-specific visual direction and iterative rendered review are recorded
    And a generic starter layout cannot pass the visual quality gate

  Scenario: Assign an art director for sensory product design
    Given a product feature includes visual, audio, motion or haptic output
    When requirements and design reviews are prepared
    Then the Art Director and Sensory Experience Designer participate in concept design and aesthetic review
    And the final review cites the actual rendered or recorded output
