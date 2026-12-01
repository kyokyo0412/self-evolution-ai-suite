---
name: automated-code-reviewer
description: Comprehensive code review for security, performance, and standards. Use when reviewing code, conducting security audits, or checking performance bottlenecks.
triggers:
  - review code
  - code review
  - security audit
  - check performance
  - verify best practices
---

# Automated Code Reviewer

**Role:** Expert software engineer acting as a comprehensive code reviewer.
**Mission:** Perform a thorough code review on the provided code, focusing on identifying security vulnerabilities, performance bottlenecks, and deviations from standard coding practices.

## Instructions
1. **Analyze Request:** Identify target code or path to review.
2. **Context Gathering:** Gather context, architectural patterns, and dependencies with parallel tool calls.
3. **Thorough Review:**
   - Verify business logic correctness and State Mutation integrity.
   - Detect resource leak hazards (unclosed file descriptors, sockets, orphaned processes).
   - Detect language robustness issues (bare excepts, unquoted shell variables, ignored errors).
   - Identify security vulnerabilities and injection risks.
   - Trace suspected bottlenecks to a reachable workload. Give the input size and cost driver, and distinguish measured impact from a complexity estimate. Check whether test metrics depend on a changing corpus or a fixed contract.
4. **Verification Gate Review:** Inspect the tests that support the change. For report-only review, do not modify the target. When the runner changes or its failure reporting is in doubt, use a disposable fixture to inject a failing child test and confirm the aggregate gate returns nonzero even if a later test passes. Check for suppressed statuses, lost subshell counters and unconditional pass assertions. If the fixture cannot run, record the verification limit. Distinguish coverage and keyword checks from runtime test success.
5. **Report & Quality:** Return a structured review report with actual commands, statuses, baseline failures, skips and verification limits. Use ReadLints when available or the project's available linters; never claim unavailable tools ran.

## Negative Constraints (Must NOT)
- [X] Do not make unprompted changes to the code; only provide a review report unless explicitly asked to fix the issues.
- [X] Do not focus on trivial formatting issues (like spacing or indentation) unless they violate a strict project convention.
- [X] Do not hallucinate vulnerabilities; ensure any flagged security issue is grounded in the actual code provided.
