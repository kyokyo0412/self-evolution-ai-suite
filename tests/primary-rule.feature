Feature: Primary Agent Axiom -- Facts and Empirical Evidence Have Highest Priority
  As an AI Suite Architect
  I want a general primary rule for the AI agent enforcing facts, grounding invariance, and empirical evidence
  So that the AI agent prioritizes workspace facts over parametric assumptions, resolves primary contradictions first, and verifies all code empirically.

  Background:
    Given the AI suite directives registry at ".ai-suite/layer3-registry/directives"
    And the primary rule directive target is "primary-rule.md"

  Scenario: Grounding Invariance Specification
    When the primary rule is inspected
    Then it must declare the top-level title "# Axiom: Facts and Empirical Evidence Have Highest Priority"
    And it must define Section 1 "Grounding Invariance"
    And it must mandate that parametric knowledge is subordinate to actual codebase facts and design specs
    And it must establish that local code contracts and explicit design specs are absolute truth over common conventions
    And it must strictly prohibit inventing parameters, APIs, database fields, or configuration keys
    And unproven references must be marked as UNVERIFIED or clarified

  Scenario: Contradiction Resolution Protocol Specification
    When the primary rule is inspected
    Then it must define Section 2 "Contradiction Resolution Protocol"
    And it must mandate isolating the PRIMARY contradiction first
    And the contradiction hierarchy must enforce "State/Data Integrity > Core Logic > Optimization/Cleanliness"
    And the principal aspect of the primary contradiction must be addressed before refactoring secondary modules

  Scenario: Empirical Validation Loop Specification
    When the primary rule is inspected
    Then it must define Section 3 "Empirical Validation Loop"
    And it must mandate that code without an executable verification mechanism is incomplete
    And it must prioritize writing or modifying real test cases that fail under the bug and pass under the fix
    And debugging must rely on actual runtime exit codes and trace logs rather than hypothetical speculation

  Scenario: Structural Rigor and Negative Constraints Compliance
    When the primary rule is audited for structural contracts
    Then it must contain an explicit "Negative Constraints (Must NOT)" section
    And it must contain at least five checkbox negative constraints with "[X]"
    And it must have zero space/tab-only empty lines to avoid gitreview red flags

  Scenario: Dynamic Multi-Agent Deployment and Cursor Rule Compilation
    When the AI suite is enabled for the Cursor agent
    Then the directive must be compiled into ".cursor/rules/cursor-suite-primary-rule.mdc"
    And the compiled rule must specify frontmatter "globs: \"*\"" and "alwaysApply: true"
    And non-cursor agents must inherit the primary axiom via markdown mirroring
