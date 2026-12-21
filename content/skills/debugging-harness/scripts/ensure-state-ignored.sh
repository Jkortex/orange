#!/usr/bin/env bash
# Ensure a path is ignored by git via .git/info/exclude when inside a repo.
# 用法: ensure-state-ignored.sh <PATH>

set -uo pipefail

target="${1:-}"
[ -n "$target" ] || exit 2
command -v git >/dev/null 2>&1 || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
case "$target" in
    /*) abs="$target" ;;
    *) abs="$(pwd)/$target" ;;
esac
if command -v realpath >/dev/null 2>&1; then
    abs="$(realpath -m "$abs" 2>/dev/null || printf '%s' "$abs")"
    root="$(realpath -m "$root" 2>/dev/null || printf '%s' "$root")"
fi

case "$abs" in
    "$root"/*) rel="${abs#"$root"/}" ;;
    *) exit 0 ;;
esac

top="${rel%%/*}"
if [ "$top" = ".debug" ]; then
    rel=".debug"
else
    rel="${rel%/}"
fi
check_path="${rel}/"

if git -C "$root" check-ignore -q -- "$check_path" 2>/dev/null; then
    exit 0
fi

gitdir="$(git -C "$root" rev-parse --absolute-git-dir 2>/dev/null)" || exit 0
exclude="$gitdir/info/exclude"
mkdir -p "$gitdir/info" 2>/dev/null || exit 0
pattern="/${rel%/}/"

if [ -f "$exclude" ] && grep -F -x -q -- "$pattern" "$exclude"; then
    exit 0
fi
if [ -s "$exclude" ] && [ -n "$(tail -c 1 "$exclude" 2>/dev/null)" ]; then
    printf '\n' >> "$exclude"
fi
printf '%s\n' "$pattern" >> "$exclude"
exit 0
