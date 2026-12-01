#!/usr/bin/env bash
# Behavioral regressions for memory containment, privacy, and durable updates.
# Scoped root overrides below intentionally do not propagate to other tests.
# shellcheck disable=SC2030,SC2031
set -euo pipefail

MEMORY_TEST_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MEMORY_TEST_SANDBOX=$(mktemp -d "${TMPDIR:-/tmp}/ai-memory-safety.XXXXXX")
trap 'rm -rf "$MEMORY_TEST_SANDBOX"' EXIT
export SUITE_DIR="$MEMORY_TEST_ROOT/.ai-suite"
export AI_MEMORY_PROJECT_DIR="$MEMORY_TEST_SANDBOX/project"
export AI_MEMORY_GLOBAL_DIR="$MEMORY_TEST_SANDBOX/global"
# shellcheck disable=SC1091
source "$SUITE_DIR/layer2-cognitive/memory/memory.sh"

reject() {
    if "$@" >/dev/null 2>&1; then
        printf 'Expected rejection: %s\n' "$*" >&2
        return 1
    fi
}

test_arguments() {
    local bad
    for bad in '' '.' '..' '.locks' '../outside' '/absolute' 'agent/name'; do
        reject ai_memory_init "$bad" || return
        reject ai_memory_clean "$bad" || return
    done
    reject ai_memory_save_index safe '../escape' content || return
    reject ai_memory_save_layer safe '/escape' content || return
    reject ai_memory_save_task safe '../escape' content || return
    reject ai_memory_load_task safe '../escape.md' || return
    reject ai_memory_save_index || return
    reject ai_memory_save_important safe || return
    reject ai_memory_init safe extra || return
    reject ai_memory_mask safe typo || return
}

test_symlink_containment() {
    local outside="$MEMORY_TEST_SANDBOX/outside"
    mkdir -p "$outside" "$PROJECT_MEMORY_DIR" "$GLOBAL_MEMORY_DIR"
    printf 'untouched\n' > "$outside/important.md"
    ln -s "$outside" "$PROJECT_MEMORY_DIR/linked"
    reject ai_memory_save_important linked changed || return
    reject ai_memory_load_important linked || return
    reject ai_memory_clean linked || return
    [[ "$(cat "$outside/important.md")" == untouched ]] || return
    ai_memory_init nested || return
    ln -s "$outside/important.md" "$PROJECT_MEMORY_DIR/nested/index/linked.md"
    reject ai_memory_save_index nested linked changed || return
    reject ai_memory_search nested untouched || return
    reject ai_memory_clean nested || return
    [[ "$(cat "$outside/important.md")" == untouched ]] || return
    [[ -L "$PROJECT_MEMORY_DIR/linked" ]] || return
    rm "$PROJECT_MEMORY_DIR/nested/index/linked.md" "$PROJECT_MEMORY_DIR/linked"
}

test_masking() {
    local operation result task
    ai_memory_save_index private secret-index confidential || return
    ai_memory_save_layer private secret-layer confidential || return
    ai_memory_save_task private secret-task confidential || return
    task=$(ai_memory_list_tasks private) || return
    ai_memory_save_important private confidential || return
    ai_memory_append_timeline private confidential || return
    ai_memory_mask private on || return
    for operation in ai_memory_summary ai_memory_list_tasks ai_memory_list_layers; do
        result=$("$operation" private) || return
        [[ -z "$result" ]] || return 1
    done
    [[ -z "$(ai_memory_search private confidential)" ]] || return
    [[ -z "$(ai_memory_load_index private secret-index)" ]] || return
    [[ -z "$(ai_memory_load_layer private secret-layer)" ]] || return
    [[ -z "$(ai_memory_load_task private "$task")" ]] || return
    [[ -z "$(ai_memory_load_important private)" ]] || return
    [[ -z "$(ai_memory_read_timeline private)" ]] || return
    reject ai_memory_mask private invalid || return
    [[ -z "$(ai_memory_summary private)" ]] || return
    ai_memory_mask private off || return
    [[ "$(ai_memory_load_important private)" == confidential ]] || return
    ai_memory_clean private
}

test_invalid_file_types() {
    ai_memory_init invalid-type || return
    mkdir "$PROJECT_MEMORY_DIR/invalid-type/important.md"
    reject ai_memory_save_important invalid-type content || return
    reject ai_memory_append_important invalid-type content || return
    reject ai_memory_load_important invalid-type || return
    [[ -z "$(find "$PROJECT_MEMORY_DIR/invalid-type/important.md" -type f -print)" ]] || return
    mkfifo "$PROJECT_MEMORY_DIR/invalid-type/fifo"
    reject ai_memory_summary invalid-type || return
    reject ai_memory_clean invalid-type || return
    rm "$PROJECT_MEMORY_DIR/invalid-type/fifo"
    ai_memory_clean invalid-type
}

test_global_initialization() {
    ai_memory_init_global global-only || return
    [[ -d "$GLOBAL_MEMORY_DIR/global-only/tasks" ]] || return
    [[ ! -e "$PROJECT_MEMORY_DIR/global-only" ]] || return
    reject ai_memory_init_global '../outside'
}

test_read_operations_require_no_directory_writes() (
    local task result operation
    ai_memory_save_index read-only system 'read-only content' || return
    ai_memory_save_layer read-only architecture 'read-only content' || return
    ai_memory_save_task read-only task 'read-only content' || return
    ai_memory_save_important read-only 'read-only content' || return
    ai_memory_append_timeline read-only 'read-only event' || return
    task=$(ai_memory_list_tasks read-only) || return
    mkdir -p "$GLOBAL_MEMORY_DIR/.locks/read-only"
    # shellcheck disable=SC2329 # Public readers must never invoke this write guard.
    mkdir() { printf 'Pure memory read attempted mkdir\n' >&2; return 73; }
    result=$(ai_memory_load_index read-only system) || return
    [[ "$result" == 'read-only content' ]] || return
    result=$(ai_memory_load_layer read-only architecture) || return
    [[ "$result" == 'read-only content' ]] || return
    result=$(ai_memory_load_task read-only "$task") || return
    [[ "$result" == 'read-only content' ]] || return
    result=$(ai_memory_load_important read-only) || return
    [[ "$result" == 'read-only content' ]] || return
    [[ "$(ai_memory_read_timeline read-only)" == *'read-only event'* ]] || return
    for operation in ai_memory_list_tasks ai_memory_list_layers ai_memory_summary; do
        result=$("$operation" read-only) || return
        [[ -n "$result" ]] || return
    done
    result=$(ai_memory_search read-only 'read-only') || return
    [[ "$result" == *'read-only content'* ]] || return
    rmdir "$GLOBAL_MEMORY_DIR/.locks/read-only"
)

test_read_only_preflight() (
    local PROJECT_MEMORY_DIR="$MEMORY_TEST_SANDBOX/preflight-project"
    local GLOBAL_MEMORY_DIR="$MEMORY_TEST_SANDBOX/preflight-global"
    ai_memory_validate_roots preflight || return
    [[ ! -e "$PROJECT_MEMORY_DIR" && ! -e "$GLOBAL_MEMORY_DIR" ]] || return
    mkdir -p "$PROJECT_MEMORY_DIR/preflight" "$GLOBAL_MEMORY_DIR"
    printf 'user file\n' > "$PROJECT_MEMORY_DIR/preflight/index"
    reject ai_memory_validate_roots preflight || return
    ai_memory_validate_roots preflight global || return
    mkdir -p "$GLOBAL_MEMORY_DIR/.locks/preflight"
    reject ai_memory_validate_roots preflight global
)

test_repeated_tasks() {
    local count=12 i files
    for ((i=0; i<count; i++)); do
        ai_memory_save_task repeated same-id "record-$i" || return
    done
    files=$(ai_memory_list_tasks repeated) || return
    [[ "$(printf '%s\n' "$files" | wc -l | tr -d ' ')" -eq "$count" ]] || return
    while IFS= read -r i; do
        ai_memory_load_task repeated "$i" || return
    done <<< "$files" | LC_ALL=C sort > "$MEMORY_TEST_SANDBOX/tasks-actual"
    for ((i=0; i<count; i++)); do printf 'record-%s\n' "$i"; done |
        LC_ALL=C sort > "$MEMORY_TEST_SANDBOX/tasks-expected"
    cmp "$MEMORY_TEST_SANDBOX/tasks-expected" "$MEMORY_TEST_SANDBOX/tasks-actual"
}

test_concurrent_updates() {
    local count=12 i pid contents task_count
    local workers=()
    ai_memory_init concurrent || return
    for ((i=0; i<count; i++)); do
        (
            ai_memory_append_timeline concurrent "begin-$i
end-$i" && ai_memory_save_task concurrent shared-id "task-$i"
        ) &
        workers+=("$!")
    done
    for pid in "${workers[@]}"; do wait "$pid" || return; done
    contents=$(ai_memory_read_timeline concurrent) || return
    for ((i=0; i<count; i++)); do
        [[ "$(printf '%s\n' "$contents" | grep -c "begin-$i$")" -eq 1 ]] || return
        [[ "$(printf '%s\n' "$contents" | grep -c "^end-$i$")" -eq 1 ]] || return
    done
    task_count=$(ai_memory_list_tasks concurrent | wc -l | tr -d ' ') || return
    [[ "$task_count" -eq "$count" ]]
}

test_atomic_failure() (
    ai_memory_save_important failure original || return
    # shellcheck disable=SC2329 # Invoked through the memory library for fault injection.
    mv() { return 23; }
    reject ai_memory_save_important failure replacement || return
    reject ai_memory_append_important failure replacement || return
    [[ "$(ai_memory_load_important failure)" == original ]] || return
    [[ -z "$(find "$PROJECT_MEMORY_DIR/failure" -name '.memory-*' -print)" ]] || return
    [[ ! -d "$GLOBAL_MEMORY_DIR/.locks/failure" ]]
)

test_configured_roots() (
    local alias_root="$MEMORY_TEST_SANDBOX/root-alias"
    local real_root="$MEMORY_TEST_SANDBOX/real-root"
    local PROJECT_MEMORY_DIR GLOBAL_MEMORY_DIR
    mkdir -p "$real_root"
    ln -s "$real_root" "$alias_root"
    PROJECT_MEMORY_DIR="$alias_root/project"
    GLOBAL_MEMORY_DIR="$alias_root/global"
    ai_memory_save_important roots original || return
    [[ "$(cat "$real_root/project/roots/important.md")" == original ]] || return
    mv "$real_root/global/.locks" "$real_root/global/saved-locks"
    ln -s "$real_root/global/saved-locks" "$real_root/global/.locks"
    reject ai_memory_save_important roots replacement || return
    [[ "$(cat "$real_root/project/roots/important.md")" == original ]] || return
    GLOBAL_MEMORY_DIR=/
    reject ai_memory_clean roots || return
    GLOBAL_MEMORY_DIR="$PROJECT_MEMORY_DIR/roots/global"
    reject ai_memory_clean roots || return
    [[ "$(cat "$real_root/project/roots/important.md")" == original ]]
)

test_cross_project_tasks() {
    local count=8 i pid files
    local workers=()
    for ((i=0; i<count; i++)); do
        (
            local PROJECT_MEMORY_DIR="$MEMORY_TEST_SANDBOX/independent-project-$i"
            ai_memory_save_task cross-project shared-id "project-$i"
        ) &
        workers+=("$!")
    done
    for pid in "${workers[@]}"; do wait "$pid" || return; done
    files=$(ai_memory_list_tasks cross-project | wc -l | tr -d ' ') || return
    [[ "$files" -eq "$count" ]]
}

test_legacy_and_search() {
    ai_memory_init legacy || return
    printf 'legacy task\n' > "$GLOBAL_MEMORY_DIR/legacy/tasks/2020-01-01_00-00-00_task.md"
    [[ "$(ai_memory_load_task legacy 2020-01-01_00-00-00_task.md)" == 'legacy task' ]] || return
    mkdir -p "$PROJECT_MEMORY_DIR/legacy/layers"
    printf 'legacy spaces\n' > "$GLOBAL_MEMORY_DIR/legacy/tasks/legacy task.md"
    printf 'legacy spaces\n' > "$PROJECT_MEMORY_DIR/legacy/index/old index.md"
    printf 'legacy spaces\n' > "$PROJECT_MEMORY_DIR/legacy/layers/old layer.md"
    [[ "$(ai_memory_load_task legacy 'legacy task.md')" == 'legacy spaces' ]] || return
    [[ "$(ai_memory_load_index legacy 'old index')" == 'legacy spaces' ]] || return
    [[ "$(ai_memory_load_layer legacy 'old layer')" == 'legacy spaces' ]] || return
    ai_memory_save_important legacy '-n literal\backslash' || return
    [[ "$(ai_memory_load_important legacy)" == '-n literal\backslash' ]] || return
    [[ -n "$(ai_memory_search legacy 'legacy|literal')" ]] || return
    ai_memory_search legacy no-such-match >/dev/null || return
    reject ai_memory_search legacy '[' || return
    reject ai_memory_search no-memory '[' || return
    ai_memory_clean legacy || return
    [[ ! -e "$PROJECT_MEMORY_DIR/legacy" && ! -e "$GLOBAL_MEMORY_DIR/legacy" ]]
}

test_bounded_lock() {
    mkdir -p "$GLOBAL_MEMORY_DIR/.locks/locked"
    AI_MEMORY_LOCK_ATTEMPTS=2 reject ai_memory_save_important locked content || return
    [[ ! -e "$PROJECT_MEMORY_DIR/locked/important.md" ]] || return
    rmdir "$GLOBAL_MEMORY_DIR/.locks/locked"
}

test_atomic_readers() {
    local left right i result writer
    left=$(printf '%8192s' '' | tr ' ' A)
    right=$(printf '%8192s' '' | tr ' ' B)
    ai_memory_save_important readers "$left" || return
    (
        for ((i=0; i<12; i++)); do
            ai_memory_save_important readers "$right" || exit
            ai_memory_save_important readers "$left" || exit
        done
    ) &
    writer=$!
    for ((i=0; i<24; i++)); do
        result=$(ai_memory_load_important readers) || { wait "$writer"; return 1; }
        if [[ "$result" != "$left" && "$result" != "$right" ]]; then
            wait "$writer"
            return 1
        fi
    done
    wait "$writer"
}

memory_test_failures=0
for memory_test in test_arguments test_symlink_containment test_invalid_file_types test_global_initialization \
    test_read_only_preflight test_read_operations_require_no_directory_writes test_masking test_repeated_tasks \
    test_concurrent_updates test_atomic_failure test_configured_roots test_cross_project_tasks \
    test_legacy_and_search test_bounded_lock test_atomic_readers; do
    if "$memory_test"; then
        printf 'PASS %s\n' "$memory_test"
    else
        printf 'FAIL %s\n' "$memory_test" >&2
        memory_test_failures=$((memory_test_failures + 1))
    fi
done
[[ "$memory_test_failures" -eq 0 ]]
