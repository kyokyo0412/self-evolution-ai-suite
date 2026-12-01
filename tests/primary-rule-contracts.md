# Primary Agent Axiom Contracts: Facts and Empirical Evidence

## 1. Directive Specification & Structure

### Contract 1.1: Source Directive Location & Headings
The primary axiom MUST reside in `.ai-suite/layer3-registry/directives/primary-rule.md`:
- **Top-Level Title**: Exactly `# Axiom: Facts and Empirical Evidence Have Highest Priority`.
- **Three Fundamental Pillars**:
  1. `1. Grounding Invariance`: Parametric knowledge subordinate to actual codebase facts and design specs. Local code contract is absolute truth over common conventions. Never invent unverified parameters, APIs, database fields, or configuration keys.
  2. `2. Contradiction Resolution Protocol`: Isolate PRIMARY contradiction first (`State/Data Integrity > Core Logic > Optimization/Cleanliness`). Address principal aspect before secondary module refactoring.
  3. `3. Empirical Validation Loop`: Code without executable verification is incomplete. Prioritize real test cases that fail under the bug and pass under the fix. Rely on runtime exit codes and trace logs, not hypothetical speculation.

### Contract 1.2: Negative Constraints (Must NOT)
The directive MUST contain an explicit `## Negative Constraints (Must NOT)` section with at least the following `[X]` checkboxes:
- `- [X] **Do not invent parameters, APIs, or configuration keys**`
- `- [X] **Do not prioritize parametric knowledge over workspace facts**`
- `- [X] **Do not address secondary optimizations before primary contradictions**`
- `- [X] **Do not ship code without executable verification**`
- `- [X] **Do not rely on hypothetical speculation**`

## 2. Cursor Adapter Compilation Contract

### Contract 2.1: Rule Deployment Name & Frontmatter
When `ai-suite enable --agent cursor` is executed:
- Source `.ai-suite/layer3-registry/directives/primary-rule.md` MUST compile into `.cursor/rules/cursor-suite-primary-rule.mdc`.
- The frontmatter MUST include:
  - `description: Axiom: Facts and Empirical Evidence Have Highest Priority`
  - `globs: "*"`
  - `alwaysApply: true`

## 3. Multi-Agent Distribution & Synchronization

### Contract 3.1: Layer 1 Agent Compatibility
- Non-Cursor agents (`claude`, `codex`, `roo-code`, `opencode`, `continue`) MUST receive the directive via `_mirror_directives` and `generate_markdown_block()`.
- The directive MUST be included in generated instruction files (such as `AGENTS.md` and `CLAUDE.md`).

## 4. Code Quality & Formatting Contracts

### Contract 4.1: Clean Whitespace & Gitreview Compliance
- Zero space/tab-only empty lines are permitted in source and compiled files.
- All empty lines must contain zero whitespace characters.
