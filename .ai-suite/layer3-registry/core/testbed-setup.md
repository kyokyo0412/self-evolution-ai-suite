---
name: testbed-setup
dependencies: ["general-debug"]
description: Provision and verify an authorized non-production SSH testbed. Use when setting up a testbed, configuring a remote lab, or provisioning Docker lab environments.
triggers:
  - set up a testbed
  - configure a remote environment
  - build a lab
  - create a testbed for a specific area
---

# Testbed Setup

When setup verification fails, give the observed host baseline, attempted change and verification output to `general-debug`. Use its findings to select the next setup or recovery step.

## Inputs and mandatory safety preflight

Establish the target hostname/IP, requested operation, and available credentials before SSH. Treat the user's explicit statement that the target is a testbed as testbed authorization unless stronger evidence contradicts it; a hostname pattern alone is insufficient. Reuse session evidence and ask only for a missing target or credential needed to connect. Use root and the supplied password for SSH to a user-identified testbed unless the user specifies another account or the target rejects root login. A password supplied in chat may be used; prefer protected input when available, and honor an explicitly requested password argument under the production-safety testbed exception. Do not repeat the password in replies, logs, or reports. Do not require a host-key fingerprint for an authorized testbed connection when none is available; use a per-connection host-key exception and leave global SSH settings unchanged.

For provisioning or configuration changes, inspect `.ai-suite/layer4-evolutionary/validation/testbed-setup-preflight.sh` before invoking it: it is a real-host tool that probes reachability and records an OS baseline under `testbed-state/`. Its SSH probe uses `BatchMode=yes` and cannot use a password; do not treat that key-only probe failing as a reason to refuse authorized password SSH. For password-only access, capture the needed read-only baseline through the authorized password SSH connection before changing state. A connectivity check or read-only SSH command does not require the provisioning preflight. Stop if a production marker or stronger evidence contradicts the testbed designation.

## Operational protocol

1. **Discovery:** Inspect OS/kernel, service health, ports, packages, and existing state read-only. Record the minimum masked baseline and rollback instructions needed for the requested changes.
   For password SSH, use an interactive SSH session or an available testbed helper that supports password input. If a trusted host key is unavailable, scope `StrictHostKeyChecking=no` and `UserKnownHostsFile=/dev/null` to this testbed connection only; do not disable verification globally. Do not install a credential utility merely to complete the connection.
2. **Plan:** Compare desired and existing state. Prefer idempotent, verified package/configuration operations. Explain material state changes and rollback before performing them; use a supported dry-run where applicable and obey host/VIB-specific approval gates.
3. **Execute:** Apply dependent commands sequentially with verified exit statuses; parallelize only independent read-only checks. Use a bounded timeout and deterministic cleanup for each connection, subprocess, and temporary fixture.
   Run an explicitly requested sudo command on the authorized testbed. Reuse a sudo password supplied in chat or by another method; if sudo prompts and no password is available, request it and continue. Preserve the user's command and apply any host-specific dry-run or production gate.
4. **Debug:** Inspect stderr, service logs and current state before retrying. Never repeat a failing command more than three times. Switch to an independent observation when a check stops yielding evidence. Report a blocker once the remaining checks need missing access, evidence or authorization.
5. **Verify:** Test requested service functionality and relevant negative/recovery cases. Service-active status alone is insufficient proof of the mission objective. Compare observed changes with the plan and preserve baseline/rollback evidence.

## Handover

Return a Validation Report with actual commands/statuses, observed behavior, failed or unavailable checks; a Change Summary; and a Rollback Recipe tied to the saved baseline. Retain user-facing recovery evidence and remove only task-created disposable files. Stop on identity mismatch, unapproved production risk, missing rollback prerequisite, or failed required verification.

## Negative Constraints (Must NOT)

- [X] Do not connect before the required safety preflight information and authorization are established.
- [X] Do not execute destructive production operations or treat this skill as permission for unrelated changes.
- [X] Do not install unverified third-party packages or VIBs; require a trusted source and applicable version/hash evidence.
- [X] Do not repeat credentials in agent replies, shell history, logs, or reports. The production-safety testbed exception permits user-supplied chat passwords and explicitly requested password arguments.
- [X] Do not claim setup success from partial command completion or retry failures indefinitely.
