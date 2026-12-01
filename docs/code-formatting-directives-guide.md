# Code Formatting & Style Directives Guide

## Overview
This document specifies the Code Formatting and Style directives established for the AI suite. When the AI suite generates or modifies source code, it enforces strict formatting standards aligned with industry norms and existing repository conventions while preserving concise git diffs.

---

## 1. Core Directives

### 1.1 Language Standards
- **Go (`gofmt`)**:
  - All Go code generated or modified MUST adhere strictly to the canonical `gofmt` standard.
  - Standard tab indentation, grouping of imports, and standard bracket placement.
- **C (`clang-format`)**:
  - All C code generated or modified MUST conform to standard `clang-format` conventions.
  - Consistent indentation, brace style, and operator spacing matching project style.

### 1.2 Project Style Harmony
- The AI suite automatically observes and respects the surrounding codebase's established style, including naming conventions, indentation width, and comment formatting.

### 1.3 Clean Empty Lines & Gitreview Red-Flag Prevention
- Code files generated or edited by the AI suite MUST NOT contain trivial empty lines consisting only of spaces or tabs.
- When generating code, lines that contain leading spaces or tabs in front of the line with no other real code in that line MUST have all spaces/tabs removed, preserving only a clean empty line (`\n`) for visual readability.
- Blank lines must contain zero characters (clean newline without trailing whitespace). This prevents red flags in gitreview, Gerrit, `git diff --check`, and CI linters while maintaining readable code layout.

### 1.4 Selective Formatting Scope
- **Scope Discipline**: Formatting is applied **strictly to new and modified code lines**.
- The AI suite MUST NOT reformat unchanged code or untouched lines in existing files unless explicitly instructed by the user. This ensures minimal, clean git diffs and prevents merge conflicts.

---

## 2. Integrated Layers

1. **`code-quality.md`** (`.cursor/rules/cursor-suite-code-quality.mdc`):
   - Enforces Code Formatting & Style Standards as rule #7 in master quality standards.
2. **`agent-directives.md`** (`.cursor/rules/cursor-suite-agent-directives.mdc`):
   - Enforces section 12 Code Formatting & Style Standards with matching negative constraints.
3. **Core Skills**:
   - `tdd-team`: Developer role, refactor step (3.4), and negative constraints enforce language standards, clean empty lines, and selective formatting.
   - `autonomous-team`: Developer role, peer polish phase, and negative constraints enforce formatting standards.
   - `ai-review-fix`: Constraints and negative constraints prevent reformatting of unchanged lines.
   - `prompt-compiler`: Automatically embeds formatting constraints in compiled prompts.
4. **Cross-Agent Adapters**:
   - All multi-agent rule distribution channels (Cursor, Codex, Claude, Roo-Code, OpenCode, Continue) inherit formatting standards via `generate_markdown_block`.

---

## 3. Verification & Testing

The directives are backed by automated tests:
- `tests/validate-code-formatting-requirements.sh` (BDD Gherkin requirement validation)
- `tests/test-code-formatting-contracts.sh` (Directive and skill contract checks)
- `tests/test-code-formatting-unit.sh` (Whitespace linter, markdown block generation, deployment tests)
- `tests/test-agent-directives.sh` (Agent directives deployment validation)
- `tests/test-ai-suite-quality-efficiency.sh` (Quality and efficiency checks)
- `validate-suite.sh` (Comprehensive AI suite validator)
