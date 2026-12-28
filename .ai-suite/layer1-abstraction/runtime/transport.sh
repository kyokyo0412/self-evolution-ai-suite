#!/usr/bin/env bash
# Local arrays preserve argv; only these helpers serialize remote shell text.
_SUITE_TRANSPORT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

suite_transport_exec() {
  PYTHONDONTWRITEBYTECODE=1 python3 "$_SUITE_TRANSPORT_DIR/process.py" "$@"
}

suite_validate_host() {
  [[ "$1" =~ ^([a-zA-Z0-9_][a-zA-Z0-9._-]*@)?([a-zA-Z0-9][a-zA-Z0-9.-]*|\[[a-fA-F0-9:]+\])$ ]] || {
    printf 'invalid remote host; use [user@]hostname or an IP address\n' >&2; return 1;
  }
}

suite_validate_agent() {
  case "$1" in
    cursor|claude|opencode|continue|roo-code|codex|deepseek|all) return 0 ;;
    *) printf 'invalid agent: %q\n' "$1" >&2; return 1 ;;
  esac
}

suite_validate_scope() {
  case "$1" in
    project|global) return 0 ;;
    *) printf 'invalid remote scope: %q\n' "$1" >&2; return 1 ;;
  esac
}

suite_validate_remote_path() {
  [[ -n "$1" && "$1" != -* && "$1" != *[[:cntrl:]]* ]] || {
    printf 'invalid remote path\n' >&2; return 1;
  }
  # Literal remote-root markers are rejected before intentional expansion.
  # shellcheck disable=SC2016
  case "$1" in /|.|'~'|'$HOME') printf 'remote deployment root is too broad\n' >&2; return 1 ;; esac
  case "/$1/" in
    */../*|*/./*) printf 'remote path traversal is not allowed\n' >&2; return 1 ;;
  esac
}

suite_shell_quote() {
  local value="$1" quote="'" escaped="'\"'\"'"
  value="${value//$quote/$escaped}"
  printf "'%s'" "$value"
}

suite_remote_path() {
  suite_validate_remote_path "$1" || return 1
  # These are explicit remote expansion markers, never local expansions.
  # shellcheck disable=SC2016,SC2088
  case "$1" in
    '$HOME/'*) printf '"$HOME"/'; suite_shell_quote "${1#\$HOME/}" ;;
    '~/'*) printf '"$HOME"/'; suite_shell_quote "${1#\~/}" ;;
    *) suite_shell_quote "$1" ;;
  esac
}

suite_remote_command() {
  local path="$1" action="$2" scope="$3" agent="$4" project="${5:-}" domain="${6:-}"
  local agent_root_alias="${7:-}"
  suite_validate_scope "$scope" && suite_validate_agent "$agent" || return 1
  if [[ -n "$agent_root_alias" ]]; then
    case "$scope:$agent:$agent_root_alias" in
      global:cursor:/*|global:codex:/*) ;;
      *) printf 'agent root alias requires global Cursor or Codex and an absolute path\n' >&2; return 1 ;;
    esac
    suite_validate_remote_path "$agent_root_alias" || return 1
  fi
  case "$action" in enable|disable) ;; *) return 1 ;; esac
  printf 'bash '; suite_remote_path "$path/ai-suite" || return 1
  printf ' %s --scope %s --agent %s' "$action" "$scope" "$agent"
  if [[ -n "$project" ]]; then
    suite_validate_remote_path "$project" || return 1
    printf ' --project '; suite_shell_quote "$project"
  fi
  if [[ -n "$domain" ]]; then
    [[ "$domain" =~ ^[a-z0-9][a-z0-9_-]*$ ]] || return 1
    printf ' --domain '; suite_shell_quote "$domain"
  fi
  if [[ -n "$agent_root_alias" ]]; then
    printf ' --agent-root-alias '; suite_shell_quote "$agent_root_alias"
  fi
}

suite_rsync_remote() {
  suite_validate_host "$1" || return 1
  printf '%s:' "$1"
  suite_remote_path "$2"
}

suite_sync_deployment() (
  local host="$1" remote="$2" suite="$3" launcher="$4" method="${5:-rsync}"
  local target mkdir_cmd
  local -a sources
  sources=("$suite" "$launcher")
  if [[ "${AI_SUITE_DRY_RUN:-0}" != 1 ]] &&
     [[ -f "$suite/../tests/run-tests.py" || -f "$suite/../public-root/tests/run-tests.py" ]]; then
    local work
    work=$(mktemp -d "${TMPDIR:-/tmp}/suite-deploy-public.XXXXXX") || return 1
    trap 'rm -rf -- "$work"' EXIT
    python3 -B "$suite/layer1-abstraction/runtime/package.py" "$suite" \
      --mirror-public "$work/public-root" || return 1
    sources+=("$work/public-root")
  fi
  target=$(suite_rsync_remote "$host" "$remote/") || return 1
  mkdir_cmd="mkdir -p -- $(suite_remote_path "$remote")" || return 1
  run suite_transport_exec ssh -o BatchMode=yes -o ConnectTimeout=15 "$host" "$mkdir_cmd" || return 1
  case "$method" in
    rsync) run suite_transport_exec rsync -az "${sources[@]}" "$target" ;;
    scp) run suite_transport_exec scp -r "${sources[@]}" "$target" ;;
    *) printf 'unsupported sync method: %s\n' "$method" >&2; return 1 ;;
  esac
)
