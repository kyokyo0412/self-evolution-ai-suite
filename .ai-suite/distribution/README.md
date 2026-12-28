# AI Suite distribution
**Document Revision:** 1

Portable skills, memory, reflection, and lifecycle tooling for six coding agents.

Requires Bash 3.2 or newer, Python 3.9 or newer, and standard macOS/Linux tools.
Remote operations additionally require SSH and rsync or scp. Domain packs and
private task/evolution history are excluded from this distribution.

```bash
./ai-suite enable --agent codex --scope project --project /path/to/project --dry-run
./ai-suite enable --agent codex --scope project --project /path/to/project
./ai-suite disable --agent codex --scope project --project /path/to/project
bash .ai-suite/layer4-evolutionary/validation/validate-suite.sh
./ai-suite publish
python3 tests/run-tests.py --jobs 4 --timeout 120
```

Other agents: cursor, claude, opencode, continue, roo-code, deepseek, or all. Use `--help`
on each command for supported flags. Installs track owned files and preserve
custom artifacts. Edited managed files or ambiguous collisions stop updates
with diagnostics; review and back them up before resolving the conflict. See the
[migration guide](docs/refactor-migration.md) for existing installations.

The `prompt-compiler` turns a request into a scoped brief. Use TDD/BDD for
test-first development. Specialist checks apply to the affected behavior.
Destructive Git operations or remote Git access require an explicit force request.

## Memory and reflection

Evolution collection retains pending two-way merge bundles under
`.ai-suite/layer4-evolutionary/reflection/pending/`. Existing differing files
are preserved. Review incoming changes, validate the resulting suite, and mark
the bundle resolved or discarded before explicitly cleaning it up. Collection
does not update any global agent installation automatically.

Project memory is stored in `.ai-memory/<agent>/`; task history is stored in
`~/.ai-suite/memory/<agent>/tasks/`. Memory APIs are available by sourcing
`.ai-suite/layer2-cognitive/memory/memory.sh`. Masking hides memory contents
from reading and search APIs. Default domain selection retains all available
packs for compatibility; this public distribution has no domain packs.

## Testing and rebuilding the archive

Run the [offline tests](tests/README.md) after extraction. The distribution
inventory declares the portable tests and their fixture files explicitly.
When adding a portable test, add its helpers and fixtures to the inventory
and run it against an extracted archive.

`./ai-suite publish --dry-run` validates the staging tree. A real publish builds
the archive locally and embeds SHA-256 checksums for the packaged files. The
builder rejects restricted product references in both paths and UTF-8 file
contents. Keep domain packs, domain tests and private artifacts in the source
checkout. Refresh older installed suites from the checkout before republishing
so their installed metadata includes the public test files.
