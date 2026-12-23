Feature: Scoped phase review and honest progress
  Scenario: Applicable workflow contract
    Given the five phases and applicable project instructions
    When the TDD instruction contract is reviewed
    Then material decisions and observed results are summarized

  Scenario: Boundaries and unavailable evidence
    Given the same scoped task
    When a phase is blocked by unavailable authority or environment
    Then the task remains incomplete and independent work continues

  Scenario: Directional-behavior contract
    Given a forward rolling bicycle with engaged pedals
    When the crank turns backward while the wheel rolls correctly
    Then the independent signed drivetrain check rejects the motion
    And rendered evidence distinguishes reversal, stall and displaced pivots
