# Migration and recovery

The CLI and four-layer source layout remain available. Bash 3.2 is supported;
Python 3.9 or newer is now required by the shared lifecycle, registry, and
packaging helpers. Required checks run before configuration promotion.

## Existing agent installations

New installations maintain an agent-local `.ai-suite-manifest.json` containing
owned artifact hashes and managed-instruction metadata. Enable stages the desired
files and updates only owned, unedited content. Disable removes only recorded
content. Custom skills, scripts, templates, rules, and text outside the managed
instruction block are retained.

Installs predating ownership manifests are ambiguous. The framework refuses to
overwrite or delete those files, even if their names resemble suite artifacts.
Do not remove an entire `.codex`, `.cursor`, or other agent directory to upgrade.

1. Back up the existing agent configuration and instruction files outside the
   installation target. Preserve project/global memory separately.
2. Generate a reference installation in an empty temporary project with an
   isolated child-process HOME. Compare its manifest and files with the old
   installation to identify suite artifacts and custom changes.
3. Move only artifacts you have verified belong to the old suite into the backup.
   For instruction files, remove only the complete known suite block after
   checking its boundaries. Keep all unrelated text and custom files.
4. Install the new suite, inspect the diff, and reapply intentional customizations
   as separate capabilities. If a collision remains, leave it in place and review
   the diagnostic; do not suppress it.

Edited managed files also stop updates/removal. Back up and review the edit, then
restore the recorded version or move the customized artifact aside deliberately.
There is no automatic adoption or forced overwrite option.

Global Cursor/Codex installations whose top-level agent directory is a symlink
can explicitly pin its existing physical directory with
`--agent-root-alias /absolute/physical/directory` on enable or disable. The same
option is forwarded for `--scope remote --remote-scope global`. Inspect the link
and resolved directory before selecting this option; it preserves the link and
keeps ownership paths relative to the user's home. The default still rejects
symlinks. Other agent aliases, nested symlinks, mismatched targets, and target
changes during an operation fail closed. A target change can retain a recovery
journal in the original physical directory; restore the verified original link
before retrying recovery. This option does not adopt legacy artifacts or bypass
ownership checks, and it must be supplied on later alias-backed lifecycle calls.

Codex native execution rules remain in their existing location. Cursor-specific
interactive behavior remains isolated to Cursor. Specialist policies are available
through referenced files/scoped rules; essential safety boundaries remain active.
Cursor follow-ups are now explicitly opt-in. The framework no longer asks an
activation question for every task or assumes unsupported tools or billing
guarantees. An opted-in workflow still requires task completion and a visible
summary before follow-up; reflection stops that loop, and all explicitly requested
iterations complete before wrap-up.

## Interrupted or failed lifecycle operations

The lifecycle stages complete artifacts before applying them and records an undo
journal next to its manifest. On an ordinary failure it restores the prior files;
on a subsequent operation it recovers an incomplete journal before continuing.
Atomic same-directory replacements preserve file permissions and non-managed
instruction bytes, including CRLF and an absent final newline.

A live process holds a bounded installation lock. A lock with a definitely dead
recorded owner can be recovered automatically. An ambiguous lock is retained and
reported. Inspect its path, recorded owner and journal before manual recovery.
Never remove a lock belonging to a live operation. Do not edit recovery journals
or ownership manifests to bypass a collision.

Shell hooks use the same owned transaction under
`~/.ai-suite/hooks/<shell>/manifest.json`. Legacy hooks without manifests require
the same manual review. Hook installation/removal preserves existing RC-file bytes
and permissions. No tests should operate on real shell RC files.

## Evolution collection

Existing differing capabilities are no longer overwritten. Collection retains
incoming data in `.ai-suite/layer4-evolutionary/reflection/pending/<id>/`, with
`manifest.json`, `incoming/`, and review instructions. Its comparison is two-way;
`base_hash` is null when no common base is known.

Each record identifies its origin, path, incoming/local hashes and state. New
validated files may be promoted; existing differences remain pending. Local
agent versions are collected as separate origins so divergent edits survive.

Resolve conflicts using the incoming and current local content, run the validator
and relevant tests, then record a resolved/discarded status in the retained
manifest. Only explicitly clean up a reviewed bundle after resolution. Collection
does not run a global enable operation. Applying a reviewed evolution to an
installed agent is an explicit lifecycle action.

`--exclude-memory` now excludes stored-memory roots instead of every directory
named `memory`. Runtime `layer2-cognitive/memory/` code remains transferable.
Failed collections report all-source/partial failure rather than returning a false
success. Push preserves its all-host failure (3) and partial failure (10) statuses.

## Registry and domains

Existing tier paths and frontmatter remain canonical. Universal skills belong
directly under `layer3-registry/core/`, not a nested `core/skills/` directory.
Optional `dependencies`, `references`, and `assets` fields use JSON string arrays.
References/assets resolve relative to the skill source directory. Bundled
`scripts/<skill-name>` and `templates/<skill-name>` directories are discovered
automatically. Duplicate names, unsafe paths, missing dependencies and cycles
fail before installation.

Default domain selection continues to include all available domain packs.
`--domain NAME` selects one; unknown names fail. Domain installation stages and
validates new packs and refuses existing-directory collisions. Review and back up
an existing pack before intentionally replacing it.

The removed `ai-expert` implementation is not restored. Generated instructions
select the existing `prompt-compiler`. No-commit user policy takes precedence
over individual review-fix workflow text; fixes remain uncommitted.

## Packages and memory

Public packaging uses `.ai-suite/distribution/package.json`, excludes domain packs
and private history structurally, and fails on unexpected restricted content.
Required generic files are preserved; a failed build preserves the prior archive.
Extracted packages and installed-agent metadata include the complete runtime and
can be republished. Source development tests remain in the source checkout.

Existing conventional memory files stay readable. Masking now hides both contents
and names from retrieval/search APIs. New identifiers use a portable safe format;
safe legacy leaf names containing spaces remain readable. See
[memory-system.md](memory-system.md) for lock behavior, bounds and migration limits.

## Verification

Use `python3 tests/run-tests.py --list` to inspect the current inventory. The
runner isolates each check, blocks default network transports, imposes bounds and
returns failure for a failing required check. See [the test guide](../tests/README.md).
Real remote/service operations require a separately authorized target and are
outside the offline regression suite.
