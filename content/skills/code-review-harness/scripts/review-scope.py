#!/usr/bin/env python3
"""Report PR or commit-range size and scope from git numstat.

Usage:
    review-scope.py (--base REF [--head REF] | --last N [--head REF] |
                     --commit REV | --numstat-file FILE)
                    [--repo PATH] [--json] [--strict]
                    [--max-lines N] [--max-files N]

Exit: 0 ok; 1 strict limit exceeded; 2 cannot execute.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from git_scope import ScopeError, diff_args, resolve_scope


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def read_numstat_from_git(repo: str, base: str | None, head: str | None,
                          last: int | None, commit: str | None) -> tuple[str, dict]:
    info = resolve_scope(repo, base=base, head=head, last=last, commit=commit)
    proc = subprocess.run(
        [
            "git",
            "-C",
            info["repo_root"],
            "-c",
            "core.quotepath=false",
            *diff_args(info, kind="numstat"),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise ScopeError(proc.stderr.strip() or "git diff failed")
    return proc.stdout, info


def parse_numstat(text: str):
    files = []
    total_added = 0
    total_deleted = 0
    for line in text.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        added_s, deleted_s, path = parts
        if added_s == "-" or deleted_s == "-":
            added = deleted = 0
            binary = True
        else:
            added = int(added_s)
            deleted = int(deleted_s)
            binary = False
        total_added += added
        total_deleted += deleted
        files.append(
            {
                "path": path,
                "added": added,
                "deleted": deleted,
                "changed": added + deleted,
                "binary": binary,
            }
        )
    files.sort(key=lambda x: x["changed"], reverse=True)
    return files, total_added, total_deleted


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=".")
    selectors = p.add_mutually_exclusive_group(required=True)
    selectors.add_argument("--base")
    selectors.add_argument("--last", type=positive_int)
    selectors.add_argument("--commit")
    selectors.add_argument("--numstat-file")
    p.add_argument("--head")
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--max-lines", type=int, default=500)
    p.add_argument("--max-files", type=int, default=20)
    args = p.parse_args()

    if args.head is not None and (args.commit is not None or args.numstat_file):
        print("error: --head cannot be combined with --commit or --numstat-file", file=sys.stderr)
        return 2

    try:
        info = None
        if args.numstat_file:
            try:
                text = Path(args.numstat_file).read_text(encoding="utf-8")
            except OSError as exc:
                raise ScopeError(str(exc)) from exc
            base_label = "numstat-file"
            head_label = "n/a"
            scope_label = f"numstat-file:{args.numstat_file}"
            commits = None
        else:
            text, info = read_numstat_from_git(
                args.repo, args.base, args.head, args.last, args.commit
            )
            base_label = info["base_ref"]
            head_label = info["head_ref"]
            scope_label = info["scope"]
            commits = info["commit_count"]
        files, added, deleted = parse_numstat(text)
    except (ScopeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    changed = added + deleted
    lines_exceeded = changed > args.max_lines
    files_exceeded = len(files) > args.max_files

    result = {
        "scope": scope_label,
        "base": base_label,
        "head": head_label,
        "files": len(files),
        "added": added,
        "deleted": deleted,
        "changed": changed,
        "limits": {
            "max_changed_lines": args.max_lines,
            "max_files": args.max_files,
        },
        "exceeded": {
            "lines": lines_exceeded,
            "files": files_exceeded,
        },
        "top_files": files[:10],
    }
    if info is not None:
        result["base_sha"] = info["base_sha"]
        result["head_sha"] = info["head_sha"]
        result["commits"] = info["commit_count"]

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"scope: {scope_label}")
        if commits is not None:
            print(f"commits: {commits}")
        print(f"files: {len(files)}")
        print(f"changed: {changed} (+{added}/-{deleted})")
        print(f"limits: {args.max_files} files / {args.max_lines} changed lines")
        print("status: " + ("EXCEEDED" if (lines_exceeded or files_exceeded) else "OK"))
        if lines_exceeded:
            print(f"  - lines exceeded by {changed - args.max_lines}")
        if files_exceeded:
            print(f"  - files exceeded by {len(files) - args.max_files}")
        if files:
            print("top files:")
            for f in files[:10]:
                print(f"  {f['changed']:>6}  {f['path']}")

    if args.strict and (lines_exceeded or files_exceeded):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
