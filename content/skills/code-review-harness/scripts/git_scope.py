#!/usr/bin/env python3
"""Resolve a Git review scope for local commit ranges."""

from __future__ import annotations

import subprocess
from pathlib import Path

EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


class ScopeError(Exception):
    pass


def git(repo: str | Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", *args],
        capture_output=True,
        text=True,
    )
    if check and proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or f"git {' '.join(args)} failed"
        raise ScopeError(msg)
    return proc


def verify_commit(repo: str | Path, ref: str) -> str | None:
    proc = git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}", check=False)
    if proc.returncode != 0:
        return None
    value = proc.stdout.strip()
    return value or None


def resolve_scope(
    repo: str | Path = ".",
    *,
    base: str | None = None,
    head: str | None = None,
    last: int | None = None,
    commit: str | None = None,
) -> dict:
    selectors = sum(x is not None for x in (base, last, commit))
    if selectors != 1:
        raise ScopeError("specify exactly one of --base, --last, or --commit")

    repo_root = Path(git(repo, "rev-parse", "--show-toplevel").stdout.strip()).resolve()

    first_parent = False
    single_commit = False
    root_commit = False
    log_range = None

    if commit is not None:
        if head is not None:
            raise ScopeError("--head cannot be combined with --commit")
        head_ref = commit
        head_sha = verify_commit(repo_root, commit)
        if not head_sha:
            raise ScopeError(f"invalid commit: {commit}")
        parent_sha = verify_commit(repo_root, f"{head_sha}^1")
        if parent_sha:
            base_ref = f"{commit}^1"
            base_sha = parent_sha
        else:
            parents = git(repo_root, "rev-list", "--parents", "-n", "1", head_sha).stdout.strip().split()
            if len(parents) != 1:
                raise ScopeError(f"cannot resolve first parent for commit: {commit}")
            base_ref = "(root)"
            base_sha = EMPTY_TREE_SHA
            root_commit = True
        scope_kind = "commit"
        scope = f"commit:{commit}"
        commit_count = 1
        single_commit = True
    elif last is not None:
        if last < 1:
            raise ScopeError("--last must be a positive integer")
        head_ref = head or "HEAD"
        head_sha = verify_commit(repo_root, head_ref)
        if not head_sha:
            raise ScopeError(f"invalid head: {head_ref}")
        base_ref = f"{head_ref}~{last}"
        base_sha = verify_commit(repo_root, base_ref)
        if not base_sha:
            raise ScopeError(f"cannot resolve {last} commits back from {head_ref}")
        scope_kind = "last"
        scope = f"last:{last}"
        commit_count = last
        first_parent = True
        log_range = f"{base_sha}..{head_sha}"
    else:
        if not base:
            raise ScopeError("base ref is empty")
        head_ref = head or "HEAD"
        head_sha = verify_commit(repo_root, head_ref)
        if not head_sha:
            raise ScopeError(f"invalid head: {head_ref}")
        base_tip = verify_commit(repo_root, base)
        if not base_tip:
            raise ScopeError(f"invalid base: {base}")
        proc = git(repo_root, "merge-base", base_tip, head_sha, check=False)
        if proc.returncode != 0 or not proc.stdout.strip():
            raise ScopeError(f"no common ancestor between {base} and {head_ref}")
        base_sha = proc.stdout.strip().splitlines()[0].strip()
        commit_count = int(
            git(repo_root, "rev-list", "--count", f"{base_sha}..{head_sha}").stdout.strip()
        )
        if commit_count == 0:
            raise ScopeError(f"no commits in range {base}...{head_ref}")
        base_ref = base
        scope_kind = "branch"
        scope = f"branch:{base}"
        log_range = f"{base_sha}..{head_sha}"

    status = git(repo_root, "status", "--porcelain").stdout
    dirty_lines = [line for line in status.splitlines() if line.strip()]

    return {
        "repo_root": str(repo_root),
        "scope_kind": scope_kind,
        "scope": scope,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "commit_count": commit_count,
        "first_parent": first_parent,
        "single_commit": single_commit,
        "root_commit": root_commit,
        "log_range": log_range,
        "worktree": "dirty" if dirty_lines else "clean",
        "dirty_files": len(dirty_lines),
    }


def log_selector(info: dict) -> list[str]:
    if info["single_commit"]:
        return ["-1", info["head_sha"]]
    args = []
    if info["first_parent"]:
        args.append("--first-parent")
    args.append(info["log_range"])
    return args


def diff_args(info: dict, *, kind: str) -> list[str]:
    if info["root_commit"]:
        args = ["diff-tree", "--no-commit-id", "-r", "--root"]
        if kind == "stat":
            args.append("--stat")
        elif kind == "numstat":
            args.append("--numstat")
        else:
            args.extend(["--patch", "--no-color", "--no-ext-diff"])
        args.append(info["head_sha"])
        return args
    args = ["diff"]
    if kind == "stat":
        args.append("--stat")
    elif kind == "numstat":
        args.append("--numstat")
    else:
        args.extend(["--no-color", "--no-ext-diff"])
    args.extend([info["base_sha"], info["head_sha"]])
    return args


def ensure_state_dir_ignored(repo_root: Path, out_dir: Path) -> None:
    try:
        rel = out_dir.relative_to(repo_root)
    except ValueError:
        return
    if not rel.parts:
        raise ScopeError("--out must not be the repository root")

    rel_posix = rel.as_posix()
    tracked = git(repo_root, "ls-files", "--", rel_posix).stdout.strip()
    if tracked:
        raise ScopeError(f"state directory contains tracked files: {rel_posix}")
    if out_dir.exists() and not out_dir.is_dir():
        raise ScopeError(f"output path exists and is not a directory: {out_dir}")

    check_path = rel_posix.rstrip("/") + "/"
    check = git(repo_root, "check-ignore", "-q", "--", check_path, check=False)
    if check.returncode == 0:
        return

    git_dir = Path(git(repo_root, "rev-parse", "--absolute-git-dir").stdout.strip()).resolve()
    exclude_path = git_dir / "info" / "exclude"
    exclude_path.parent.mkdir(parents=True, exist_ok=True)
    pattern = f"/{rel_posix.rstrip('/')}/"
    existing = exclude_path.read_text(encoding="utf-8") if exclude_path.is_file() else ""
    lines = existing.splitlines()
    if pattern not in [line.strip() for line in lines]:
        prefix = ""
        if existing and not existing.endswith("\n"):
            prefix = "\n"
        with exclude_path.open("a", encoding="utf-8") as handle:
            handle.write(f"{prefix}{pattern}\n")

    recheck = git(repo_root, "check-ignore", "-q", "--", check_path, check=False)
    if recheck.returncode != 0:
        raise ScopeError(
            f"cannot ensure state directory is ignored: {rel_posix}; "
            "check tracked files or .gitignore negation rules"
        )
