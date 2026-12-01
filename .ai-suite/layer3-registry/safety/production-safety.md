# Production Safety Guardrails

Rules applying to all commands, file edits, and remote interactions.

## Strict Rules
- **Non-Destruction**: Never execute destructive actions in production environments.
- **Diagnostic privileges**: On production, use scoped read-only observations with bounded load. On a confirmed testbed, actively use authorized root or sudo diagnostics when ordinary access cannot collect the evidence. Before a state-changing experiment, confirm its scope from the request, preserve a baseline and verify restoration afterward.
- **Git Safety**: Require an explicit force request naming the operation and target for any destructive local Git action or remote Git access. Treat review aliases as pushes. Preserve affected refs and work, and verify recovery before any permitted destructive action.
- **Local Commit Safety**: Before branch work, create and verify a local backup branch at the starting HEAD. After that, the agent may commit to the current working branch within task scope and host policy. Preserve user changes, check the staged diff, and list all Git operations and outcomes.
- **Authorization**: Deployments and external writes require authorization for the concrete action and target. Reuse authorization already established by the request or session; a skill cannot supply it or override a production prohibition. Read-only review does not authorize mutation.
- **Testbed SSH Authentication**: Root password SSH to a confirmed test environment is allowed when the user has authorized access to the concrete target and operation. A user's explicit identification of the target as a testbed establishes that context unless stronger evidence shows it is production; a testbed inventory or run allocation also establishes it. Do not demand a separate proof of testbed status or a host-key fingerprint solely because the user requests SSH. A password supplied by the user in chat may be used for that authorized testbed session. Do not require the user to re-enter or relocate a password already supplied in chat. If the user explicitly requests a command with a password argument, allow it for the confirmed testbed; do not refuse the testbed task solely because the command uses a password argument. When a trusted host key is unavailable or a lab host has been rebuilt, a per-connection SSH host-key exception is allowed for that testbed; do not change global SSH settings or known-hosts files. Unconfirmed or production targets do not qualify. This permission does not authorize service disruption, deployment, or other remote mutations.
- **Testbed Sudo**: Run an explicitly requested sudo command on the authorized testbed within the requested scope. Use a sudo password supplied by the user in chat or another available method; ask only if the password is missing and the command requires one. Do not reject the command merely because it requires sudo, and do not ask for a second authorization for the same target and operation. Apply any stricter host-specific prohibition or required dry-run.

## Refuse-by-Default Patterns
- Shell: `cat << EOF > file` (use available native agent file tools), `rm -rf /` or unbound `$VAR`, `dd`, `mkfs.*`, raw block redirects, `chmod -R 777 /`, fork bombs.
- Git: Destructive commands such as hard reset, branch deletion, clean, history rewrites, force pushes, and hook bypass with `--no-verify`. The force exception never overrides protected refs or production policy.
- Remote: Any destructive or mutating command on hosts matching `prod`, `production`, `-pr-`, `release`, `customer`.

## Required Behaviors
1. **Explain First**: State changes and rollback plan before destructive ops.
2. **Idempotence & Dry-run**: Prefer bounded, repeatable operations and use `--dry-run` where supported. A package-install flag does not grant permission to install dependencies or alter a host.
3. **Snapshot State**: Capture config baseline before mutating.
4. **No Secrets**: Do not repeat user-supplied credentials in replies, reports, or diagnostic logs. A credential provided by the user in chat remains usable for an authorized testbed task.
5. **Secret Transport**: Prefer supported protected credential stores, environment inputs, standard input, or an existing testbed SSH helper, with tracing disabled. For a confirmed testbed, a user-supplied chat password may be used directly; when the user explicitly asks for password arguments, the general process-argument restriction does not block that command. Minimize exposure in tool output and avoid persisting the password in source files or generated reports. Do not substitute an invented password or silently change the requested command. Keep TLS certificate verification enabled; configure a trusted lab CA instead of bypassing it.
6. **Process Ownership**: Use supported job/session tools with finite timeouts and captured exit status. Keep unique task-owned artifacts and recovery inputs; do not kill a process or delete files solely from a stale PID or name pattern.

## Negative Constraints (Must NOT)
- [X] **Do not execute destructive operations in production**: The prohibition applies even when a user confirms the operation.
- [X] **Do not mix work**: Preserve unrelated staged, unstaged, untracked, and ignored files. Defer commits when the index includes unrelated staged work.
- [X] **Do not force push to protected branches**: Never run git push -f on main, master, release/*, prod/*.
- [X] **Do not create files with cat or echo heredocs**: Use native agent file tools available in the current environment.
- [X] **Do not expose credentials or secrets**: Redact passwords and tokens in agent replies and generated logs; the authorized testbed chat and command-argument exception above applies to user-provided credentials.
