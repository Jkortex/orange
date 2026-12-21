#!/usr/bin/env bash
# Reveal a file location in a running nvim instance over its RPC socket.
# Usage:
#   reveal.sh [--socket PATH] <file> <line>
#   reveal.sh --check [--socket PATH]
# Exit codes: 0 ok; 2 usage; 3 no nvim server; 4 bad file/line; 5 rpc failure

set -uo pipefail

socket=""
check=0

usage() {
    sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'
}

err() {
    echo "error: $*" >&2
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --socket)
            [ "$#" -ge 2 ] || { err "missing --socket value"; exit 2; }
            socket="$2"; shift 2 ;;
        --check)
            check=1; shift ;;
        -h|--help)
            usage; exit 0 ;;
        --*)
            err "unknown argument: $1"; exit 2 ;;
        *)
            break ;;
    esac
done

default_socket() {
    printf '%s\n' "${XDG_CACHE_HOME:-$HOME/.cache}/nvim/agent.sock"
}

resolve_socket() {
    local cand
    if [ -n "$socket" ]; then
        printf '%s\n' "$socket"
        return 0
    fi
    if [ -n "${WALKTHROUGH_NVIM_SOCK:-}" ]; then
        printf '%s\n' "$WALKTHROUGH_NVIM_SOCK"
        return 0
    fi
    if [ -n "${NVIM:-}" ] && [ -S "$NVIM" ]; then
        printf '%s\n' "$NVIM"
        return 0
    fi
    cand="$(default_socket)"
    printf '%s\n' "$cand"
}

sock="$(resolve_socket)"
if [ ! -S "$sock" ]; then
    echo "no nvim server: $sock" >&2
    echo "hint: in nvim run :call serverstart(expand('~/.cache/nvim/agent.sock')) or add the init.lua snippet from references/nvim-setup.md" >&2
    exit 3
fi

if [ "$check" -eq 1 ]; then
    echo "nvim server: $sock"
    exit 0
fi

[ "$#" -eq 2 ] || { err "expected <file> <line>"; usage >&2; exit 2; }
input_file="$1"
line="$2"

case "$line" in
    ''|*[!0-9]*) err "invalid line: $line"; exit 2 ;;
esac
if [ "$line" -lt 1 ]; then
    err "invalid line: $line"
    exit 2
fi

root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
file="$input_file"
if [ ! -f "$file" ]; then
    if [ -n "$root" ] && [ -f "$root/$file" ]; then
        file="$root/$file"
    else
        err "file not found: $input_file"
        exit 4
    fi
fi
if command -v realpath >/dev/null 2>&1; then
    file="$(realpath -- "$file" 2>/dev/null || printf '%s' "$file")"
else
    file="$(cd "$(dirname "$file")" && pwd)/$(basename "$file")"
fi

max="$(awk 'END { print NR + 0 }' "$file")"
if [ "$line" -gt "$max" ]; then
    err "line $line out of range 1-$max: $input_file"
    exit 4
fi

if ! command -v nvim >/dev/null 2>&1; then
    err "nvim not found"
    exit 5
fi

tmp="$(mktemp "${TMPDIR:-/tmp}/walkthrough-reveal.XXXXXX.lua")" || { err "cannot create temp file"; exit 5; }
trap 'rm -f "$tmp"' EXIT

lua_escape() {
    local s="$1"
    s="${s//\\/\\\\}"
    s="${s//\"/\\\"}"
    s="${s//$'\n'/\\n}"
    s="${s//$'\t'/\\t}"
    printf '%s' "$s"
}

esc="$(lua_escape "$file")"
{
    printf 'local file = "%s"\n' "$esc"
    printf 'local line = %d\n' "$line"
    cat <<'LUA'
local bn = vim.fn.bufnr(file)
local wins = {}
if bn ~= -1 then
  wins = vim.fn.win_findbuf(bn)
end
if #wins > 0 and vim.api.nvim_win_is_valid(wins[1]) then
  vim.api.nvim_set_current_win(wins[1])
else
  local ok = pcall(vim.cmd, 'edit ' .. vim.fn.fnameescape(file))
  if not ok then
    ok = pcall(vim.cmd, 'split ' .. vim.fn.fnameescape(file))
  end
  if not ok then
    error('cannot open buffer: ' .. vim.v.errmsg)
  end
end
local max = vim.api.nvim_buf_line_count(0)
if line > max then
  line = max
end
vim.api.nvim_win_set_cursor(0, {line, 0})
vim.cmd('normal! zz')
vim.cmd('redraw')
LUA
} > "$tmp" || { err "cannot write temp file"; exit 5; }

expr="luaeval('dofile(\"$tmp\")')"
if command -v timeout >/dev/null 2>&1; then
    output="$(timeout 5 nvim --server "$sock" --remote-expr "$expr" 2>&1)"
    rc=$?
else
    output="$(nvim --server "$sock" --remote-expr "$expr" 2>&1)"
    rc=$?
fi
if [ "$rc" -ne 0 ]; then
    err "reveal failed (rc=$rc): $output"
    exit 5
fi

display="$file"
if [ -n "$root" ]; then
    case "$file" in
        "$root"/*) display="${file#"$root"/}" ;;
    esac
fi
echo "revealed: $display:$line"
exit 0
