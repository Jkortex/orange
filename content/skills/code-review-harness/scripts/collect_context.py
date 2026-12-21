#!/usr/bin/env python3
"""Collect review context for a commit range into a state directory.

Usage:
    collect-context.py --out DIR (--base REF [--head REF] | --last N | --commit REV)
                       [--pr NUM] [--repo PATH]

Exit: 0 success; 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from git_scope import (
    ScopeError,
    diff_args,
    ensure_state_dir_ignored,
    git,
    log_selector,
    resolve_scope,
)

KNOWN_FILES = [
    "meta.txt",
    "brief.md",
    "commits.txt",
    "commit-messages.txt",
    "commit-stats.txt",
    "diff.stat",
    "diff.numstat",
    "diff.patch",
    "pr.json",
    "pr.md",
]

MAX_CHANGED_LINES = 500
MAX_FILES = 20


def summarize_numstat(text: str):
    entries = []
    total_added = 0
    total_deleted = 0
    for line in text.splitlines():
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        added_s, deleted_s, path = parts
        if added_s == "-" or deleted_s == "-":
            added = 0
            deleted = 0
            binary = True
        else:
            added = int(added_s)
            deleted = int(deleted_s)
            binary = False
        total_added += added
        total_deleted += deleted
        entries.append(
            {
                "path": path,
                "added": added,
                "deleted": deleted,
                "changed": added + deleted,
                "binary": binary,
            }
        )
    entries.sort(key=lambda item: item["changed"], reverse=True)
    return entries, total_added, total_deleted


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def fetch_pr(repo_root: Path, pr: str) -> dict:
    if shutil.which("gh") is None:
        raise ScopeError("gh CLI not found; cannot fetch --pr context")
    proc = subprocess.run(
        [
            "gh",
            "pr",
            "view",
            str(pr),
            "--json",
            "title,body,author,labels,state,url,baseRefName,headRefName",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or "gh pr view failed"
        raise ScopeError(f"gh pr view failed for #{pr}: {detail}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ScopeError(f"gh pr view returned invalid JSON: {exc}") from exc


def render_pr_markdown(data: dict) -> str:
    labels = ", ".join(item.get("name", "") for item in data.get("labels", [])) or "None"
    author = (data.get("author") or {}).get("login", "unknown")
    lines = [
        f"# {data.get('title', '')}",
        "",
        f"- URL: {data.get('url', '')}",
        f"- Author: {author}",
        f"- State: {data.get('state', '')}",
        f"- Base: {data.get('baseRefName', '')}",
        f"- Head: {data.get('headRefName', '')}",
        f"- Labels: {labels}",
        "",
        "## Description",
        "",
        data.get("body") or "(empty)",
    ]
    return "\n".join(lines) + "\n"


def run_git_to_file(repo_root: Path, args: list[str], dest: Path) -> None:
    with dest.open("wb") as handle:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "-c", "core.quotepath=false", *args],
            stdout=handle,
            stderr=subprocess.PIPE,
        )
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", errors="replace").strip()
        raise ScopeError(detail or f"git {' '.join(args)} failed")


def collect(args: argparse.Namespace) -> dict:
    if args.commit is not None and args.head is not None:
        raise ScopeError("--head cannot be combined with --commit")
    if not args.repo or not Path(args.repo).is_dir():
        raise ScopeError(f"repo not found: {args.repo}")
    git(args.repo, "rev-parse", "--is-inside-work-tree")

    info = resolve_scope(
        args.repo,
        base=args.base,
        head=args.head,
        last=args.last,
        commit=args.commit,
    )
    repo_root = Path(info["repo_root"])

    pr_data = fetch_pr(repo_root, args.pr) if args.pr else None

    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = repo_root / out_dir
    out_dir = out_dir.resolve()

    git_dir = Path(git(repo_root, "rev-parse", "--absolute-git-dir").stdout.strip()).resolve()
    if out_dir == repo_root:
        raise ScopeError("--out must not be the repository root")
    if out_dir == git_dir or git_dir in out_dir.parents:
        raise ScopeError("--out must not be inside the git directory")

    ensure_state_dir_ignored(repo_root, out_dir)
    out_dir.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=f".{out_dir.name}.tmp-", dir=str(out_dir.parent)) as tmp:
        staged = Path(tmp)

        selector = log_selector(info)
        commits = git(repo_root, "log", "--format=%h %s", *selector).stdout
        messages = git(
            repo_root,
            "log",
            "--format=commit %H%nAuthor: %an <%ae>%nDate: %aI%n%n%B",
            *selector,
        ).stdout
        stats = git(
            repo_root,
            "log",
            "--format==== %h %s%n",
            "--numstat",
            *selector,
        ).stdout

        diff_numstat = git(repo_root, *diff_args(info, kind="numstat")).stdout
        entries, added_lines, deleted_lines = summarize_numstat(diff_numstat)
        changed_files = len(entries)
        changed_lines = added_lines + deleted_lines
        size_exceeded = (
            changed_lines > MAX_CHANGED_LINES or changed_files > MAX_FILES
        )
        size_status = "EXCEEDED" if size_exceeded else "OK"

        meta_lines = [
            f"repo={repo_root}",
            f"scope={info['scope']}",
            f"base_ref={info['base_ref']}",
            f"head_ref={info['head_ref']}",
            f"base_sha={info['base_sha']}",
            f"head_sha={info['head_sha']}",
            f"commit_count={info['commit_count']}",
            f"changed_files={changed_files}",
            f"added_lines={added_lines}",
            f"deleted_lines={deleted_lines}",
            f"changed_lines={changed_lines}",
            f"size_exceeded={'true' if size_exceeded else 'false'}",
            f"worktree={info['worktree']}",
            f"dirty_files={info['dirty_files']}",
            f"pr={args.pr or 'none'}",
            f"collected_at={datetime.now().astimezone().isoformat(timespec='seconds')}",
        ]
        (staged / "meta.txt").write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

        commit_lines = [line for line in commits.splitlines() if line.strip()]
        brief_commits = commit_lines[:20]
        if len(commit_lines) > len(brief_commits):
            brief_commits.append(
                f"... {len(commit_lines) - len(brief_commits)} more in commits.txt"
            )
        if not brief_commits:
            brief_commits = ["(none)"]
        top_files = []
        for entry in entries[:10]:
            detail = "binary" if entry["binary"] else f"+{entry['added']}/-{entry['deleted']}"
            top_files.append(f"- {entry['changed']:>5}  {entry['path']} ({detail})")
        if not top_files:
            top_files = ["- (none)"]
        brief_lines = [
            "# Review Brief",
            "",
            f"- Scope: {info['scope']}",
            f"- Range: {info['base_sha']}..{info['head_sha']}",
            f"- Commits: {info['commit_count']}",
            f"- Changed: {changed_files} files, +{added_lines}/-{deleted_lines} ({changed_lines} lines)",
            f"- Size limits: {MAX_FILES} files / {MAX_CHANGED_LINES} changed lines ({size_status})",
            f"- Worktree: {info['worktree']} ({info['dirty_files']} uncommitted files)",
            f"- PR: {args.pr or 'none'}",
            "",
            "## Commits",
            "",
            *[f"- {line}" for line in brief_commits],
            "",
            "## Top changed files",
            "",
            *top_files,
            "",
            "## Reading hints",
            "",
            "- Start with this brief, meta.txt, and diff.numstat.",
            "- Do not dump diff.patch or commit-messages.txt wholesale.",
            "- Inspect targeted files with `git diff <base_sha> <head_sha> -- <path>` or `git show <sha>`.",
        ]
        (staged / "brief.md").write_text("\n".join(brief_lines) + "\n", encoding="utf-8")

        (staged / "commits.txt").write_text(commits, encoding="utf-8")
        (staged / "commit-messages.txt").write_text(messages, encoding="utf-8")
        (staged / "commit-stats.txt").write_text(stats, encoding="utf-8")
        (staged / "diff.numstat").write_text(diff_numstat, encoding="utf-8")
        run_git_to_file(repo_root, diff_args(info, kind="stat"), staged / "diff.stat")
        run_git_to_file(repo_root, diff_args(info, kind="patch"), staged / "diff.patch")

        if pr_data is not None:
            (staged / "pr.json").write_text(
                json.dumps(pr_data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            (staged / "pr.md").write_text(render_pr_markdown(pr_data), encoding="utf-8")

        out_dir.mkdir(parents=True, exist_ok=True)
        staged_names = {path.name for path in staged.iterdir()}
        for path in staged.iterdir():
            os.replace(path, out_dir / path.name)
        for name in KNOWN_FILES:
            if name not in staged_names:
                stale = out_dir / name
                if stale.exists():
                    stale.unlink()

    if info["worktree"] == "dirty":
        print(
            f"warning: working tree has {info['dirty_files']} uncommitted change(s); "
            "review and diff cover commits only",
            file=sys.stderr,
        )

    try:
        display_out = out_dir.relative_to(repo_root).as_posix()
    except ValueError:
        display_out = str(out_dir)
    print(
        f"scope={info['scope']} commits={info['commit_count']} "
        f"files={changed_files} changed={changed_lines} "
        f"(+{added_lines}/-{deleted_lines}) size={size_status} state={display_out}"
    )
    return info


def main() -> int:
    p = argparse.ArgumentParser(
        prog="collect-context.sh",
        description="Collect review context for a commit range into a state directory.",
    )
    p.add_argument("--out", required=True)
    selectors = p.add_mutually_exclusive_group(required=True)
    selectors.add_argument("--base")
    selectors.add_argument("--last", type=positive_int)
    selectors.add_argument("--commit")
    p.add_argument("--head")
    p.add_argument("--pr")
    p.add_argument("--repo", default=".")

    args = p.parse_args()
    try:
        collect(args)
    except (ScopeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
