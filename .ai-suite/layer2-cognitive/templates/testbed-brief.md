# Template: Testbed Brief

**Purpose:** Supply the `testbed-setup` skill with explicit scope and non-production authorization before real-host operations.

## Target, authority, and access

- **Host and expected identity:** `[hostname/IP and lab identity]`
- **Environment confirmation:** `[explicit authorized lab/dev/testbed confirmation]`
- **User and allowed privileges:** `[user; permitted sudo/root operations]`
- **Authentication method:** `[existing session credential, credential provider, or SSH key; record only the method in this brief]`
- **Rollback for changes:** `[state to capture before mutation and how to restore it; omit for read-only diagnostics]`

## Mission

- **Goal and acceptance:** `[desired service behavior and observable success/failure cases]`
- **Allowed changes and exclusions:** `[hosts, packages, services, files, and forbidden operations]`
- **Dependencies and limits:** `[trusted package sources, versions/hashes, timeouts, attempt budget]`
- **Diagnostic evidence, when available:** `[observed symptom, affected operation ID, timestamps and clock evidence, deployed revision, and any gaps in artifact coverage]`

Reuse explicit session authorization and ask only for missing required information. For read-only diagnostics, report observations and verification limits. For changes, follow Discovery -> Plan/dry-run -> Sequential execution -> Debug -> Functional verification. Report changed state and a rollback recipe tied to the baseline. Do not treat this blank template as authorization, expose credentials, or claim completion while required checks fail.
