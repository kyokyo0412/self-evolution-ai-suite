Feature: Codex Rule-to-Prompt Mapping and Clean Markdown Transformation
  As an AI Suite engineer
  I want all rules and directives to be formatted as clean, structured Markdown prompt sections in AGENTS.md
  And I want every installed directive file to be referenced from AGENTS.md
  So that the Codex agent parses and executes all directives, quality standards, and safety guardrails accurately

  Scenario: AGENTS.md references every installed directive
    Given the AI Suite is enabled for Codex
    When "AGENTS.md" is generated
    Then every file in ".codex/directives" must be referenced by its installed path in "AGENTS.md"
    And the installed directive files must preserve their Markdown content without YAML frontmatter

  Scenario: Rules are available in the Codex instruction and source context
    Given the AI Suite is enabled for Codex
    When "AGENTS.md" is generated
    Then all applicable framework and domain rules must be inlined without YAML frontmatter
    And directive and core rule sources copied into ".codex/meta" must remain available
    And domain rule content must remain available in "AGENTS.md"
    And ".codex/rules" must not contain Markdown policy copies because it is reserved for Codex-native rules

  Scenario: Multi-agent prompt generation preserves clean formatting
    Given the AI Suite is enabled for any Markdown-based agent (Codex, Claude, OpenCode, Continue, Roo-Code)
    When the instructions file is generated
    Then all rules must be cleanly inlined without unparsed IDE frontmatter
