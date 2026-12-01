Feature: Agent Directives
  In order to enforce general rules for the AI suite
  As a PM
  I want the AI agent to adhere to specific general directives and have them deployed

  Background:
    Given the AI suite is enabled
    And the configuration deploys rules to ".cursor/rules"

  Scenario: Deploying Agent Directives
    When the suite is installed
    Then the agent directives MUST be deployed as ".cursor/rules/cursor-suite-agent-directives.mdc"
    And the agent directives MUST include rules for a verified backup branch, scoped local commits, and an explicit force request for remote Git access
    And the agent directives MUST include a rule to provide a summary upon completing any task
    And the agent directives MUST include a rule that the summary report follows the normal report specified by the skills
    And the agent directives MUST include a rule that multiple skills can be invoked together without skipping steps
    And the agent directives MUST include a rule that every task must be backed by actual verification

  Scenario: Changed Git files receive a manual commit suggestion
    Given the agent leaves changed files in a Git repository
    When the agent reports the task
    Then the final response ends with a suggested Git commit message based on the task changes
    And the message has a clear headline, a blank line, and a detailed body explaining what changed and why
    And the user can copy the message to commit manually

  Scenario: Requested commit message for staged files is descriptive
    Given the user asks for a commit message for staged files
    When the agent suggests the message
    Then it has a clear headline followed by a blank line and a detailed body
    And the body explains what changed and why
