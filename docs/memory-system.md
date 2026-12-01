# AI Suite Memory System

## Overview
The AI Suite Memory System is designed to solve the problem of context flushing during long agent sessions. It provides a persistent, file-based memory that agents can use to store project indexes, rules, tasks, and goals.

## Architecture & Contracts
- **Storage Location**: The memory system splits storage into two locations:
  - **Project Memory**: Stored in the project directory at `.ai-memory/<agent_name>/index/`. This isolates project-specific knowledge (like indexes) from other projects, and crucially isolates the memory from the ai-suite framework source code itself.
  - **Global Memory**: Stored in the user's home directory at `~/.ai-suite/memory/<agent_name>/tasks/`. This allows agents to maintain a global history of tasks across different projects.
- **Layered Index Memory**: Stored in `index/` (e.g., `high-level.md`, `low-level.md`). Agents can load high-level indexes first, then drill down to lower levels, avoiding context overload.
- **Time-Sorted Task Memory**: New task files use `YYYY-MM-DD_HH-MM-SS_<unique-suffix>_<task-id>.md`. Repeated task IDs and simultaneous saves create separate records. Existing timestamp-only task files remain readable without migration.
- **Auto-Initialization**: The memory system is automatically initialized for an agent when the adapter installs the suite for a project or globally.
- **Scope-specific Initialization**: `ai_memory_init <agent>` creates project indexes and global tasks; `ai_memory_init_global <agent>` creates only global tasks, allowing global installation without creating project memory in the suite checkout.
- **Read-only Preflight**: `ai_memory_validate_roots <agent> [project|global]` checks planned directory boundaries and lock availability without creating files or directories. Installers use it before changing managed artifacts; a later filesystem error still requires transaction rollback.
- **Evolution Integration**: `ai-suite evolve` supports an `--exclude-memory` flag. When provided, the memory directory is ignored during push and collect operations.

## Features
- **Discovery & Search**: Agents can use `ai_memory_summary <agent_name>` to view a summary of all stored knowledge, and `ai_memory_search <agent_name> <keyword>` to grep across all memory files.
- **Important Memory**: Agents can save and load "important things" that must be remembered across long sessions (`ai_memory_save_important`, `ai_memory_load_important`).
- **Layered Memory**: Agents can save and load structured memory layers to improve project understanding (`ai_memory_save_layer`, `ai_memory_load_layer`, `ai_memory_list_layers`).
- **Timeline Memory**: Agents can append events to a chronological timeline to understand project history like a human brain (`ai_memory_append_timeline`, `ai_memory_read_timeline`).
- **Isolation**: Memory is isolated per agent and from the project codebase.
- **Correction**: Agents can update and fix memory files when they discover incorrect facts.
- **Masking**: Users can temporarily mask memory using `ai_memory_mask <agent_name> on|off`. All loads, searches, lists, and summaries return no output when either scope's mask exists. Writes remain available. Invalid mask states fail without changing visibility. Masking controls the API; it does not encrypt files or restrict direct filesystem access.
- **Cleaning**: Users can clear both scopes for an agent using `ai_memory_clean <agent_name>`. Invalid identifiers, symlinks, and special files cause an error before any agent data is removed. Other agents' data remains untouched.

## Safety and concurrency contract

Source `memory.sh` to use its functions; it is a library, not a command dispatcher. Each public function validates its argument count. New agent names, index levels, layer names, and task IDs must be nonempty single filename components containing ASCII letters, digits, dots, underscores, and hyphens. `.` and `..` are rejected; the agent name `.locks` is reserved. New names are limited to 200 characters. Index, layer, and task loaders also accept existing safe filenames containing spaces or other printable characters, rejecting separators and control characters. Legacy filename limits are 251 characters for index/layer keys and 255 for task filenames. Content is written literally, including leading `-n`, backslashes, and embedded newlines.

Set `AI_MEMORY_PROJECT_DIR` and `AI_MEMORY_GLOBAL_DIR` before sourcing the library to use alternate storage. Explicit `AI_MEMORY_PROJECT_DIR` takes priority; an explicitly supplied `SUITE_DIR` retains its legacy default of `.ai-memory/` beside that suite, and `TEST_SUITE_DIR` selects that test project's `.ai-memory/`. Without overrides, a helper sourced from the source `.ai-suite/layer2-cognitive/memory/` uses its source project's `.ai-memory/`. A project-installed helper under an agent's `scripts/` or `meta/` remains anchored to that installation project. A globally installed helper under the current user's home uses the active Git project's root, falling back to the current working directory when Git or a Git project is unavailable. Source the global helper again after changing projects. Global task history defaults to `~/.ai-suite/memory/` in every layout.

The roots must be separate directories with no nesting. Configured root aliases are resolved physically, supporting macOS `/var` and `/tmp` aliases. Below each resolved root, agent directories must contain only regular files and directories: symlinks, including dangling ones, and special files are rejected. Roots are trusted configuration; this shell library is intended for cooperating processes under the same user, not for directories concurrently controlled by a hostile filesystem actor.

Mutating operations acquire a per-agent lock at `<global-root>/.locks/<agent>` using portable atomic `mkdir`. This serializes writes, appends, masking, and cleaning across projects that share global task history. Data updates use a private temporary file in the destination directory and an atomic rename, so a failed write leaves the previous file intact and readers see a complete file version. Appends copy the previous version while locked before adding the new record. Rename provides atomic visibility, not a guarantee against storage loss during power failure.

Loads, lists, search, and summaries are read-only: they never create directories, locks, or temporary files and work with read-only global storage. They validate the agent tree without following symlinks or special files; directory nesting beyond 32 levels is rejected. Each file read observes a complete published version, but a multi-file listing, summary, or search is not a transaction across all files. Readers check masks before accessing memory contents: a present mask suppresses contents and names. A read overlapping a newly created mask may finish its earlier snapshot. A read racing with clean can observe missing entries or return a filesystem error if a checked file disappears before opening; such errors remain visible rather than being reported as successful reads.

Lock acquisition makes at most 200 attempts with 0.05 seconds between attempts by default; `AI_MEMORY_LOCK_ATTEMPTS` accepts 1 through 400. Contention therefore fails within a bounded retry window, apart from underlying filesystem operation delays. Normal exits and handled signals release locks and temporary files. A process killed with `SIGKILL` can leave a stale lock: subsequent mutations report its path and fail rather than stealing it; reads remain available. Verify no operation is still running before manually removing that empty lock directory.

Search retains extended regular expression matching. A search with no matches succeeds; a malformed expression or read error returns nonzero instead of being hidden. Existing data files and public function names remain in place; no destructive migration runs on load.

Run the memory regressions without touching actual home configuration:

```bash
bash tests/test-memory-safety.sh
bash tests/test-memory-system-eut.sh
bash tests/test-ai-suite-memory-v2-eut.sh
bash tests/test-ai-suite-memory-isolation-eut.sh
python3 tests/run-tests.py --match test_installed_memory_defaults.py
```

## Implementation Rationale
The memory system uses a simple file-based approach to ensure compatibility across all bash environments without requiring complex databases. The separation into `important`, `layers`, `timeline`, `index` and `tasks` directories allows agents to distinguish between structural project knowledge and chronological task history.

## Developer Setup
1. Source the core library and memory library:
   ```bash
   source .ai-suite/layer2-cognitive/memory/core.sh
   source .ai-suite/layer2-cognitive/memory/memory.sh
   ```
2. Initialize memory for an agent:
   ```bash
   ai_memory_init "cursor"
   ```
3. Save/Load/Search memory:
   ```bash
   ai_memory_save_important "cursor" "Always check production safety"
   ai_memory_save_layer "cursor" "architecture" "System is microservices"
   ai_memory_append_timeline "cursor" "Started the task"
   
   ai_memory_summary "cursor"
   ai_memory_search "cursor" "microservices"
   ```
