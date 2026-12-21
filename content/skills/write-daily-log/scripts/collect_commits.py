#!/usr/bin/env python3
"""Collect commits across git repositories and worktrees for work-log writing.

Defaults to the local user from each repo's git config user.name. Worktree
HEADs plus each repo's default branch are scanned so commits from merged and
deleted worktrees are still visible; commits are deduplicated by full SHA.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".idea",
    ".cache",
    ".trae",
    ".venv",
    "venv",
    "node_modules",
    "target",
    "dist",
    "build",
}
LOCAL_BRANCH_CANDIDATES = ("dev", "develop", "main", "master")
REMOTE_BRANCH_CANDIDATES = ("origin/dev", "origin/develop", "origin/main", "origin/master")
FIELD_SEP = "\x1f"


def run_git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def git_text(cwd: Path, *args: str) -> str | None:
    result = run_git(cwd, *args)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def resolve_range(args: argparse.Namespace) -> tuple[str, str]:
    if args.date and (args.since or args.until):
        raise ValueError("--date cannot be combined with --since/--until")
    if args.date:
        day = parse_date(args.date)
        return day.isoformat(), day.isoformat()
    today = date.today()
    if args.since:
        since = parse_date(args.since)
        until = parse_date(args.until) if args.until else today
    elif args.until:
        until = parse_date(args.until)
        since = until
    else:
        since = until = today
    if until < since:
        raise ValueError("--until is earlier than --since")
    return since.isoformat(), until.isoformat()


def normalize_repo(path: Path) -> Path:
    common = git_text(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if common:
        common_path = Path(common)
        if common_path.name == ".git":
            return common_path.parent.resolve()
        return common_path.resolve()
    return path.resolve()


def is_repo_root(path: Path) -> bool:
    top = git_text(path, "rev-parse", "--show-toplevel")
    return bool(top) and Path(top).resolve() == path.resolve()


def discover_repos(roots: list[Path], max_depth: int) -> list[Path]:
    repos: set[Path] = set()
    for root in roots:
        base = root.expanduser().resolve()
        if not base.exists():
            print(f"warn: root not found: {base}", file=sys.stderr)
            continue
        if (base / ".git").exists() and is_repo_root(base):
            repos.add(normalize_repo(base))
            continue
        before = len(repos)
        for dirpath, dirnames, _ in os.walk(base):
            current = Path(dirpath)
            depth = len(current.relative_to(base).parts)
            if (current / ".git").exists() and is_repo_root(current):
                repos.add(normalize_repo(current))
                dirnames[:] = []
                continue
            if depth >= max_depth:
                dirnames[:] = []
                continue
            dirnames[:] = sorted(
                name
                for name in dirnames
                if not name.startswith(".") and name not in SKIP_DIRS
            )
        if len(repos) == before:
            top = git_text(base, "rev-parse", "--show-toplevel")
            if top:
                repos.add(normalize_repo(Path(top)))
    return sorted(repos)


def list_worktrees(repo: Path) -> list[Path]:
    text = git_text(repo, "worktree", "list", "--porcelain")
    if not text:
        return []
    worktrees: list[Path] = []
    for block in text.split("\n\n"):
        path = None
        skip = False
        for line in block.splitlines():
            if line.startswith("worktree "):
                path = Path(line[len("worktree "):])
            elif line == "bare" or line.startswith("prunable"):
                skip = True
        if path and not skip and path.exists():
            worktrees.append(path.resolve())
    return worktrees


def branch_label(worktree: Path) -> str:
    branch = git_text(worktree, "symbolic-ref", "--quiet", "--short", "HEAD")
    if branch:
        return branch
    short = git_text(worktree, "rev-parse", "--short", "HEAD") or "unknown"
    return f"detached@{short}"


def default_branch(repo: Path) -> str | None:
    upstream = git_text(
        repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"
    )
    candidates = list(LOCAL_BRANCH_CANDIDATES)
    if upstream and upstream not in candidates:
        candidates.append(upstream)
    candidates.extend(REMOTE_BRANCH_CANDIDATES)
    for branch in candidates:
        if not branch:
            continue
        if git_text(repo, "rev-parse", "--verify", "--quiet", f"{branch}^{{commit}}"):
            return branch
    return None


def resolve_author(repo: Path, args: argparse.Namespace) -> str | None:
    if args.all_authors:
        return None
    if args.author:
        return args.author
    name = git_text(repo, "config", "user.name")
    if not name:
        raise ValueError(
            f"cannot determine author for {repo}; pass --author or --all-authors"
        )
    return name


def collect_ref(
    cwd: Path,
    ref: str,
    since: str,
    until: str,
    author: str | None,
) -> list[dict[str, str]] | None:
    args = [
        "log",
        ref,
        f"--since={since} 00:00:00",
        f"--until={until} 23:59:59",
        "--no-merges",
        "--date=short",
        f"--pretty=format:%H{FIELD_SEP}%h{FIELD_SEP}%ad{FIELD_SEP}%an{FIELD_SEP}%s",
    ]
    if author:
        args.append(f"--author={author}")
    output = git_text(cwd, *args)
    if output is None:
        return None
    rows = []
    for line in output.splitlines():
        parts = line.split(FIELD_SEP)
        if len(parts) != 5:
            continue
        sha, short, day, name, subject = parts
        rows.append(
            {
                "sha": sha,
                "short": short,
                "date": day,
                "author": name,
                "subject": subject,
            }
        )
    return rows


def dirty_entries(worktree: Path, repo_name: str, label: str) -> list[tuple[str, str, str, str]]:
    result = run_git(worktree, "-c", "core.quotePath=false", "status", "--porcelain")
    if result.returncode != 0 or not result.stdout:
        return []
    entries = []
    for line in result.stdout.splitlines():
        if len(line) < 4:
            continue
        entries.append((repo_name, label, line[:2].strip() or "?", line[3:]))
    return entries


def collect(args: argparse.Namespace) -> int:
    try:
        since, until = resolve_range(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    roots = [Path(item) for item in args.root] if args.root else [Path.cwd()]
    repos = discover_repos(roots, args.max_depth)
    if not repos:
        print(
            "error: no git repositories found under: "
            + ", ".join(str(path.resolve()) for path in roots),
            file=sys.stderr,
        )
        return 2

    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    dirty: list[tuple[str, str, str, str]] = []
    scanned_refs = 0

    for repo in repos:
        try:
            author = resolve_author(repo, args)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        worktrees = list_worktrees(repo)
        tip_shas: set[str] = set()
        refs: list[tuple[Path, str, str]] = []
        for worktree in worktrees:
            tip = git_text(worktree, "rev-parse", "HEAD")
            if not tip:
                continue
            label = branch_label(worktree)
            tip_shas.add(tip)
            refs.append((worktree, label, "HEAD"))
            if args.dirty:
                dirty.extend(dirty_entries(worktree, repo.name, label))
        merged_branch = default_branch(repo)
        if merged_branch:
            tip = git_text(repo, "rev-parse", merged_branch)
            if tip and tip not in tip_shas:
                refs.append((repo, merged_branch, merged_branch))

        for cwd, label, ref in refs:
            scanned_refs += 1
            ref_rows = collect_ref(cwd, ref, since, until, author)
            if ref_rows is None:
                print(f"warn: git log failed: {repo} {label}", file=sys.stderr)
                continue
            for row in ref_rows:
                if row["sha"] in seen:
                    continue
                seen.add(row["sha"])
                rows.append({**row, "repo": repo.name, "ref": label})

    print(f"# range: {since}..{until}")
    if args.all_authors:
        print("# author: all")
    else:
        print(f"# author: {args.author or 'git config user.name'}")
    print(f"# repos: {len(repos)}, refs: {scanned_refs}, commits: {len(rows)}")
    print("# repo\tref\tcommit\tdate\tauthor\tsubject")
    for row in sorted(rows, key=lambda item: (item["date"], item["repo"], item["ref"], item["sha"])):
        print(
            "\t".join(
                [
                    row["repo"],
                    row["ref"],
                    row["short"],
                    row["date"],
                    row["author"],
                    row["subject"],
                ]
            )
        )
    if args.dirty and dirty:
        print("# uncommitted (not part of commit list)")
        for repo_name, label, status, path in sorted(dirty):
            print(f"# dirty\t{repo_name}\t{label}\t{status}\t{path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Collect commits across git repos and worktrees for work logs."
    )
    parser.add_argument("--root", action="append", help="workspace/repo root; repeatable (default: cwd)")
    parser.add_argument(
        "--max-depth",
        type=int,
        default=1,
        help="how many directory levels below --root to scan for repos (default: 1)",
    )
    parser.add_argument("--date", help="single day YYYY-MM-DD")
    parser.add_argument("--since", help="start date YYYY-MM-DD (inclusive)")
    parser.add_argument("--until", help="end date YYYY-MM-DD (inclusive, default: today)")
    parser.add_argument("--author", help="author regex override")
    parser.add_argument("--all-authors", action="store_true", help="do not filter by author")
    parser.add_argument("--dirty", action="store_true", help="also list uncommitted files per worktree")
    return parser


def main() -> int:
    return collect(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
