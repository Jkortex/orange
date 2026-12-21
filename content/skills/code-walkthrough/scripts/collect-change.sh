#!/usr/bin/env bash
# Collect change scope for a code-walkthrough session.
# Usage:
#   collect-change.sh --id ID [--state-root DIR] [--feature [--base REF] | --worktree | --base REF [--head REF] | --last N]
#   collect-change.sh --where ID [--state-root DIR]
#   collect-change.sh --list [--state-root DIR]
# State root: --state-root DIR, else $WALKTHROUGH_STATE_HOME, else ${XDG_STATE_HOME:-$HOME/.local/state}/agent-skills/code-walkthrough
# State dir: <state-root>/<basename(realpath(repo_root))>-<8 hex hash>/<id>
# Writes meta.txt, changed-files.txt, diff.stat, hunks.txt into the state dir; never writes inside the repo.
# Exit codes: 0 ok; 1 git/collection failure; 2 usage or argument error

set -uo pipefail

id=""
state_root_flag=""
where_id=""
list_mode=0
mode=""
base=""
base_given=0
head_ref="HEAD"
head_given=0
last=""

usage() {
    sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
}

err() {
    echo "error: $*" >&2
}

set_mode() {
    if [ -n "$mode" ] && [ "$mode" != "$1" ]; then
        err "choose only one of --feature, --worktree, --last"
        exit 2
    fi
    mode="$1"
}

validate_id() {
    local value="$1"
    case "$value" in
        ''|*/*|.|..) err "invalid id: $value"; exit 2 ;;
    esac
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --id)
            [ "$#" -ge 2 ] || { err "missing --id value"; exit 2; }
            id="$2"; shift 2 ;;
        --state-root)
            [ "$#" -ge 2 ] || { err "missing --state-root value"; exit 2; }
            state_root_flag="$2"; shift 2 ;;
        --where)
            [ "$#" -ge 2 ] || { err "missing --where value"; exit 2; }
            where_id="$2"; shift 2 ;;
        --list)
            list_mode=1; shift ;;
        --feature)
            set_mode "feature"; shift ;;
        --worktree)
            set_mode "worktree"; shift ;;
        --base)
            [ "$#" -ge 2 ] || { err "missing --base value"; exit 2; }
            base="$2"; base_given=1; shift 2 ;;
        --head)
            [ "$#" -ge 2 ] || { err "missing --head value"; exit 2; }
            head_ref="$2"; head_given=1; shift 2 ;;
        --last)
            [ "$#" -ge 2 ] || { err "missing --last value"; exit 2; }
            set_mode "last"; last="$2"; shift 2 ;;
        -h|--help)
            usage; exit 0 ;;
        *)
            err "unknown argument: $1"; exit 2 ;;
    esac
done

if [ -n "$where_id" ] && [ "$list_mode" -eq 1 ]; then
    err "choose only one of --where, --list"
    exit 2
fi
if { [ -n "$where_id" ] || [ "$list_mode" -eq 1 ]; } && [ -n "$id" ]; then
    err "--id cannot be combined with --where or --list"
    exit 2
fi
if [ -z "$where_id" ] && [ "$list_mode" -eq 0 ]; then
    [ -n "$id" ] || { err "missing --id"; usage >&2; exit 2; }
    validate_id "$id"
elif [ -n "$where_id" ]; then
    validate_id "$where_id"
fi

if [ -z "$mode" ]; then
    if [ "$base_given" -eq 1 ]; then
        mode="range"
    else
        mode="worktree"
    fi
fi

case "$mode" in
    feature)
        [ "$head_given" -eq 0 ] || { err "--head cannot be combined with --feature"; exit 2; } ;;
    worktree|last)
        [ "$base_given" -eq 0 ] || { err "--base cannot be combined with --$mode"; exit 2; }
        [ "$head_given" -eq 0 ] || { err "--head cannot be combined with --$mode"; exit 2; } ;;
    range)
        [ "$base_given" -eq 1 ] || { err "--head requires --base"; exit 2; } ;;
esac

if [ "$mode" = "last" ]; then
    case "$last" in
        ''|*[!0-9]*) err "--last expects a positive integer"; exit 2 ;;
    esac
    [ "$last" -ge 1 ] || { err "--last expects a positive integer"; exit 2; }
fi

root="$(git rev-parse --show-toplevel 2>/dev/null)" || { err "not inside a git repository"; exit 1; }

state_root=""
if [ -n "$state_root_flag" ]; then
    state_root="$state_root_flag"
elif [ -n "${WALKTHROUGH_STATE_HOME:-}" ]; then
    state_root="$WALKTHROUGH_STATE_HOME"
else
    state_root="${XDG_STATE_HOME:-$HOME/.local/state}/agent-skills/code-walkthrough"
fi
case "$state_root" in
    /*) ;;
    *) state_root="$PWD/$state_root" ;;
esac

root_real="$root"
if command -v realpath >/dev/null 2>&1; then
    root_real="$(realpath "$root" 2>/dev/null || printf '%s' "$root")"
fi
root_name="$(basename "$root_real")"
if command -v sha256sum >/dev/null 2>&1; then
    hash="$(printf '%s' "$root_real" | sha256sum | awk '{print $1}')"
elif command -v shasum >/dev/null 2>&1; then
    hash="$(printf '%s' "$root_real" | shasum -a 256 | awk '{print $1}')"
elif command -v cksum >/dev/null 2>&1; then
    hash="$(printf '%s' "$root_real" | cksum | awk '{printf "%08x", $1}')"
else
    err "no hash tool available (need sha256sum, shasum, or cksum)"
    exit 1
fi
hash="${hash:0:8}"
repo_key="${root_name}-${hash}"
repo_state_dir="$state_root/$repo_key"

if [ -n "$where_id" ]; then
    printf '%s/%s\n' "$repo_state_dir" "$where_id"
    exit 0
fi

meta_field() {
    local file="$1" key="$2" line
    while IFS= read -r line; do
        case "$line" in
            "$key="*) printf '%s' "${line#"$key="}"; return 0 ;;
        esac
    done < "$file"
    return 1
}

if [ "$list_mode" -eq 1 ]; then
    if [ -d "$repo_state_dir" ]; then
        shopt -s nullglob
        metas=("$repo_state_dir"/*/meta.txt)
        shopt -u nullglob
        for meta in "${metas[@]}"; do
            [ -f "$meta" ] || continue
            sid="$(meta_field "$meta" id || true)"
            [ -n "$sid" ] || sid="$(basename "$(dirname "$meta")")"
            scope="$(meta_field "$meta" scope || true)"
            status="$(meta_field "$meta" status || true)"
            printf '%s\t%s\t%s\n' "$sid" "$scope" "$status"
        done | LC_ALL=C sort -t $'\t' -k1,1
    fi
    exit 0
fi

cd "$root" || exit 1
state_dir="$repo_state_dir/$id"
if [ -f "$state_dir/meta.txt" ]; then
    err "state already initialized: $state_dir/meta.txt (use a new id or remove it)"
    exit 1
fi

gitq() {
    git -c core.quotePath=false "$@"
}

auto_base() {
    local cand up
    local -a candidates=()
    up="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)"
    [ -n "$up" ] && candidates+=("$up")
    candidates+=(origin/dev dev origin/main main origin/master master)
    for cand in "${candidates[@]}"; do
        [ -n "$cand" ] || continue
        git rev-parse --verify --quiet "${cand}^{commit}" >/dev/null 2>&1 || continue
        git merge-base "$cand" HEAD >/dev/null 2>&1 || continue
        printf '%s\n' "$cand"
        return 0
    done
    return 1
}

meta_scope=""
meta_base=""
meta_base_ref=""
meta_head=""
diff_base=""
include_untracked=0

if [ "$mode" = "feature" ]; then
    git rev-parse --verify --quiet 'HEAD^{commit}' >/dev/null || { err "repository has no commits"; exit 1; }
    base_ref="$base"
    if [ "$base_given" -eq 0 ]; then
        base_ref="$(auto_base)" || { err "cannot detect base branch; pass --base REF"; exit 1; }
    fi
    git rev-parse --verify --quiet "${base_ref}^{commit}" >/dev/null || { err "invalid base ref: $base_ref"; exit 1; }
    merge_base="$(git merge-base "$base_ref" HEAD)" || { err "no merge-base between $base_ref and HEAD"; exit 1; }
    if git diff --quiet "$merge_base" -- && [ -z "$(git status --porcelain --untracked-files=normal)" ]; then
        err "no changes between $base_ref (merge-base $merge_base) and worktree"
        exit 1
    fi
    meta_scope="feature"
    meta_base="$merge_base"
    meta_base_ref="$base_ref"
    meta_head="WORKTREE"
    diff_base="$merge_base"
    include_untracked=1
elif [ "$mode" = "worktree" ]; then
    git rev-parse --verify --quiet 'HEAD^{commit}' >/dev/null || { err "repository has no commits"; exit 1; }
    if [ -z "$(git status --porcelain --untracked-files=normal)" ]; then
        err "no uncommitted changes; use --feature, --base REF, or --last N"
        exit 1
    fi
    meta_scope="worktree"
    meta_base="HEAD"
    meta_head="WORKTREE"
    diff_base="HEAD"
    include_untracked=1
else
    if [ "$mode" = "last" ]; then
        base="HEAD~$last"
    fi
    git rev-parse --verify --quiet "${base}^{commit}" >/dev/null || { err "invalid base ref: $base"; exit 1; }
    git rev-parse --verify --quiet "${head_ref}^{commit}" >/dev/null || { err "invalid head ref: $head_ref"; exit 1; }
    if git diff --quiet "$base" "$head_ref" --; then
        err "no changes between $base and $head_ref"
        exit 1
    fi
    meta_scope="range"
    meta_base="$base"
    meta_head="$head_ref"
    diff_base="$base"
    include_untracked=0
fi

mkdir -p "$state_dir" || { err "cannot create state directory: $state_dir"; exit 1; }

created="$(date -Is 2>/dev/null || date)"
{
    printf 'id=%s\n' "$id"
    printf 'repo_root=%s\n' "$root"
    printf 'scope=%s\n' "$meta_scope"
    printf 'base=%s\n' "$meta_base"
    if [ -n "$meta_base_ref" ]; then
        printf 'base_ref=%s\n' "$meta_base_ref"
    fi
    printf 'head=%s\n' "$meta_head"
    printf 'status=planning\n'
    printf 'created=%s\n' "$created"
} > "$state_dir/meta.txt"

untracked_file=""
if [ "$include_untracked" -eq 1 ]; then
    untracked_file="$(mktemp "${TMPDIR:-/tmp}/walkthrough-untracked.XXXXXX")"
    trap 'rm -f "$untracked_file"' EXIT
    gitq ls-files --others --exclude-standard > "$untracked_file"
    { gitq diff --name-only "$diff_base"; cat "$untracked_file"; } | awk '!seen[$0]++' > "$state_dir/changed-files.txt"
    {
        gitq diff --stat "$diff_base"
        if [ -s "$untracked_file" ]; then
            printf 'Untracked (not in git diff):\n'
            while IFS= read -r f; do
                [ -n "$f" ] || continue
                n="$(awk 'END { print NR + 0 }' "$f")"
                printf '  %s (%s lines)\n' "$f" "$n"
            done < "$untracked_file"
        fi
    } > "$state_dir/diff.stat"
else
    gitq diff --name-only "$base" "$head_ref" > "$state_dir/changed-files.txt"
    gitq diff --stat "$base" "$head_ref" > "$state_dir/diff.stat"
fi

emit_hunks() {
    awk '
        /^diff --git / { old = ""; new = ""; deleted = 0; next }
        /^--- / {
            if ($0 == "--- /dev/null") { old = "" }
            else { old = substr($0, 5); sub(/^a\//, "", old) }
            next
        }
        /^\+\+\+ / {
            if ($0 == "+++ /dev/null") { new = old; deleted = 1 }
            else { new = substr($0, 5); sub(/^b\//, "", new); deleted = 0 }
            next
        }
        /^@@ / {
            if (new == "") next
            info = $0
            sub(/^@@ [^+]*\+/, "", info)
            sub(/ .*$/, "", info)
            count = 1
            if (index(info, ",") > 0) {
                split(info, p, ",")
                start = p[1] + 0
                count = p[2] + 0
            } else {
                start = info + 0
            }
            if (deleted == 1 || count == 0) {
                printf "%s:%d (deleted)\n", new, start
            } else if (count == 1) {
                printf "%s:%d\n", new, start
            } else {
                printf "%s:%d-%d\n", new, start, start + count - 1
            }
        }
    '
}

if [ "$include_untracked" -eq 1 ]; then
    {
        gitq diff -U0 --no-color --no-ext-diff "$diff_base" | emit_hunks
        if [ -s "$untracked_file" ]; then
            while IFS= read -r f; do
                [ -n "$f" ] || continue
                n="$(awk 'END { print NR + 0 }' "$f")"
                [ "$n" -gt 0 ] && printf '%s:1-%s\n' "$f" "$n"
            done < "$untracked_file"
        fi
    } > "$state_dir/hunks.txt"
else
    gitq diff -U0 --no-color --no-ext-diff "$base" "$head_ref" | emit_hunks > "$state_dir/hunks.txt"
fi

count="$(wc -l < "$state_dir/changed-files.txt" | tr -d ' ')"
echo "collected: scope=$meta_scope files=$count state=$state_dir"
exit 0
