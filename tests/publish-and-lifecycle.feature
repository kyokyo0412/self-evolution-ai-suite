Feature: AI Suite Publish and Enable/Disable Lifecycle Verification
  As an AI suite maintainer and user
  I want ai-suite publish, enable, and disable operations to function flawlessly and symmetrically
  So that packaging excludes private domain artifacts while local, project, global, and multi-agent installs/uninstalls remain clean, robust, and idempotent

  Background:
    Given the ai-suite CLI exists and is executable

  Scenario: Publish packages the full framework with strict domain isolation
    When I run "ai-suite publish"
    Then an archive "ai-suite-package.tar.gz" MUST be generated
    And the package MUST contain the 4-layer architecture
    And the package MUST completely exclude "layer3-registry/domains"
    And the package MUST contain no restricted names in its paths or contents
    And the archive MUST include the offline runner, portable tests and their fixtures
    And the extracted package MUST be capable of installing agents independently

  Scenario: Project-level installation and isolation for all agents
    Given an empty project sandbox directory
    When I run "ai-suite enable --agent all --scope project --project <sandbox>"
    Then configuration files for cursor, claude, opencode, continue, roo-code, and codex MUST be created
    And skills, meta, templates, scripts, and directives MUST be mirrored
    And installing into the ai-suite source repo itself MUST be blocked

  Scenario: Project-level uninstallation symmetry for all agents
    Given a sandbox directory with ai-suite enabled for all agents
    When I run "ai-suite disable --agent all --scope project --project <sandbox>"
    Then all agent configuration blocks and mirrored directories MUST be cleanly removed
    And no residual empty directories or stray temporary files MUST remain

  Scenario: Global install and uninstall lifecycle
    Given a clean global environment sandbox
    When I run "ai-suite enable --scope global --agent all" in dry-run mode
    Then it MUST validate successfully without mutation
