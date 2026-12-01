Feature: Loop-Work and Interactive Workflow Robustness

  As an AI developer using Cursor Agent
  I want loop-work and interactive-workflow to reliably cooperate
  So that authorized iterations finish before an optional follow-up
  And completed work and verification limits remain visible in chat

  Scenario: Loop-work completes all iterations and outputs full summary before AskQuestion
    Given interactive workflow is active in Cursor Agent
    When loop-work finishes all N requested iterations of a target skill such as tdd-team
    Then the agent MUST NOT treat the inner skill's sub-report or Phase 5 as the final conversation summary
    And the agent MUST explicitly write the complete loop-work execution summary in chat window text
    And the agent MUST NOT call AskQuestion until after the summary is rendered in chat
    And the agent uses AskQuestion only when it is available and permitted by the host
    And no dummy echo or rendering tool is required

  Scenario: Persistent interactive workflow after executing a task from the Other option
    Given the user explicitly opted into interactive follow-ups in Cursor
    And the user selects the "Other" option in AskQuestion with a custom task prompt
    When the agent receives the custom prompt
    Then the agent executes the complete new authorized task under current host permissions
    And after completing the task the agent inspects the file list and removes only task-created temporary files
    And the agent outputs the execution summary and verification limits in chat
    And the agent offers another follow-up through an available supported tool or ordinary chat
    And the user can end interactive mode at any time

  Scenario: Cursor isolation and honest continuation
    Given the interactive workflow is enabled in the workspace
    When inspecting configuration and adapter logic for Codex or non-Cursor agents
    Then the interactive workflow rule MUST NOT be deployed to or required for Codex
    And the interactive workflow makes no billing or request-count guarantees
    And follow-up tasks do not re-prompt activation while explicit opt-in remains active
    And elapsed time without an answer never grants approval

  Scenario: Explain option execution fidelity
    Given the user selects the "explain" option in AskQuestion
    When the agent processes the selection
    Then the agent MUST provide the detailed explanation in chat text
    And the agent offers another follow-up only while interactive mode remains active

  Scenario: Default completion without interactive opt-in
    Given the user has not requested interactive follow-ups
    When all requested loop iterations finish
    Then the agent reports results and verification limits
    And the agent ends the task without an activation question

  Scenario: A blocked iteration remains incomplete
    Given an iteration cannot finish because a required tool is unavailable
    When the agent records the blocked work
    Then it reports the completed count and remaining iterations
    And it does not claim all N iterations passed or enter a completion follow-up
