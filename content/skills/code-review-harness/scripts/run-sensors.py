#!/usr/bin/env python3
"""Run review checks, store logs, and write sensors.md.

Usage:
    run-sensors.py --out .review/<id>/sensors.md [--repo PATH]
                   [--check NAME=COMMAND ...] [--skip NAME=REASON ...]
                   [--timeout SECONDS] [--tail LINES]

Exit: 0 all executed checks passed; 1 at least one check failed;
      2 usage or environment error.
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

from git_scope import ScopeError, ensure_state_dir_ignored, git


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def nonnegative_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number < 0:
        raise argparse.ArgumentTypeError("must be non-negative")
    return number


def parse_pairs(values: list[str], flag: str) -> list[tuple[str, str]]:
    items = []
    seen = set()
    for raw in values:
        if "=" not in raw:
            raise ScopeError(f"{flag} expects NAME=VALUE: {raw}")
        name, value = raw.split("=", 1)
        name = name.strip()
        value = value.strip()
        if not name or not value:
            raise ScopeError(f"{flag} expects non-empty NAME=VALUE: {raw}")
        if name in seen:
            raise ScopeError(f"duplicate check name: {name}")
        seen.add(name)
        items.append((name, value))
    return items


def cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def safe_log_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return cleaned or "check"


def run_command(command: str, repo_root: Path, log_path: Path, timeout: int) -> tuple[str, int | None]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("wb") as handle:
        proc = subprocess.Popen(
            command,
            shell=True,
            cwd=str(repo_root),
            stdout=handle,
            stderr=subprocess.STDOUT,
            start_new_session=(os.name != "nt"),
        )
        try:
            returncode = proc.wait(timeout=timeout)
            return "exit", returncode
        except subprocess.TimeoutExpired:
            if os.name != "nt":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                proc.kill()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            return "timeout", None


def tail_lines(text: str, limit: int) -> list[str]:
    lines = text.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    selected = lines[-limit:] if limit else []
    return [line[:300] + ("..." if len(line) > 300 else "") for line in selected]


def read_meta(path: Path) -> dict[str, str]:
    meta: dict[str, str] = {}
    if not path.is_file():
        return meta
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            meta[key.strip()] = value.strip()
    return meta


def main() -> int:
    p = argparse.ArgumentParser(
        prog="run-sensors.py",
        description="Run review checks, store full logs, and write sensors.md.",
    )
    p.add_argument("--out", required=True)
    p.add_argument("--repo", default=".")
    p.add_argument("--timeout", type=positive_int, default=300)
    p.add_argument("--tail", type=nonnegative_int, default=10)
    p.add_argument("--check", action="append", default=[], metavar="NAME=COMMAND")
    p.add_argument("--skip", action="append", default=[], metavar="NAME=REASON")
    args = p.parse_args()

    try:
        checks = parse_pairs(args.check, "--check")
        skips = parse_pairs(args.skip, "--skip")
        all_names = [name for name, _ in checks] + [name for name, _ in skips]
        if not checks and not skips:
            raise ScopeError("pass at least one --check NAME=COMMAND or --skip NAME=REASON")
        seen = set()
        for name in all_names:
            if name in seen:
                raise ScopeError(f"duplicate check name: {name}")
            seen.add(name)

        if not args.repo or not Path(args.repo).is_dir():
            raise ScopeError(f"repo not found: {args.repo}")
        proc = git(args.repo, "rev-parse", "--show-toplevel", check=False)
        if proc.returncode != 0 or not proc.stdout.strip():
            raise ScopeError(proc.stderr.strip() or f"not a git repository: {args.repo}")
        repo_root = Path(proc.stdout.strip()).resolve()

        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = repo_root / out_path
        out_path = out_path.resolve()
        if out_path.exists() and out_path.is_dir():
            raise ScopeError(f"--out must be a file path: {out_path}")

        meta_path = out_path.parent / "meta.txt"
        meta = read_meta(meta_path)
        if meta.get("status", "").strip().lower() == "paused_for_debug":
            raise ScopeError(
                "review is paused for debug; wait for fix-complete input and update meta status "
                "before running review sensors"
            )
        reviewed_head = meta.get("head_sha", "")
        if meta_path.is_file() and not reviewed_head:
            raise ScopeError(f"meta.txt missing head_sha: {meta_path}")
        meta_repo = meta.get("repo", "")
        if meta_repo and Path(meta_repo).resolve() != repo_root:
            raise ScopeError(
                f"meta.txt repo {meta_repo} does not match current repo {repo_root}"
            )
        head_proc = git(repo_root, "rev-parse", "HEAD", check=False)
        current_head = head_proc.stdout.strip() if head_proc.returncode == 0 else ""
        if reviewed_head and current_head != reviewed_head:
            raise ScopeError(
                f"current HEAD {current_head[:12] or 'unknown'} does not match reviewed "
                f"head_sha {reviewed_head[:12]}; checkout the reviewed commit or use a "
                "separate worktree before running sensors"
            )
        try:
            out_path.parent.relative_to(repo_root)
        except ValueError:
            pass
        else:
            ensure_state_dir_ignored(repo_root, out_path.parent)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        logs_dir = out_path.parent / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        status_proc = git(repo_root, "status", "--porcelain", check=False)
        dirty_lines = [line for line in status_proc.stdout.splitlines() if line.strip()]
        dirty_count = len(dirty_lines)

        if not meta_path.is_file():
            print(
                f"warning: meta.txt not found under {out_path.parent}; "
                "checked commit is not verified against a reviewed range",
                file=sys.stderr,
            )
        if dirty_count:
            print(
                f"warning: worktree has {dirty_count} uncommitted change(s); "
                f"checks ran against the working tree, not committed head {current_head[:12]}",
                file=sys.stderr,
            )

        table_rows = []
        failure_sections = []
        summary_lines = []
        any_failure = False

        for name, command in checks:
            log_path = logs_dir / f"{safe_log_name(name)}.log"
            kind, code = run_command(command, repo_root, log_path, args.timeout)
            try:
                log_display = log_path.relative_to(repo_root).as_posix()
            except ValueError:
                log_display = str(log_path)
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            if kind == "timeout":
                any_failure = True
                result = "FAIL"
                evidence = f"timeout after {args.timeout}s; log: {log_display}"
                summary_lines.append(f"{name}: FAIL (timeout after {args.timeout}s)")
            elif code == 0:
                result = "PASS"
                evidence = f"exit 0; log: {log_display}"
                summary_lines.append(f"{name}: PASS (exit 0)")
            else:
                any_failure = True
                result = "FAIL"
                evidence = f"exit {code}; log: {log_display}"
                summary_lines.append(f"{name}: FAIL (exit {code})")
            table_rows.append(
                f"| {cell(name)} | `{cell(command)}` | {result} | {cell(evidence)} |"
            )
            if result == "FAIL":
                tail = tail_lines(log_text, args.tail)
                if tail:
                    failure_sections.append((name, tail))
                    summary_lines.append("tail:")
                    summary_lines.extend(f"  {line}" for line in tail)

        for name, reason in skips:
            table_rows.append(
                f"| {cell(name)} | `n/a` | NOT RUN | {cell(reason)} |"
            )
            summary_lines.append(f"{name}: NOT RUN ({reason})")

        reviewed_display = reviewed_head if meta_path.is_file() else "unknown (meta.txt not found)"
        checked_display = current_head or "unknown"
        worktree_display = (
            f"dirty ({dirty_count} uncommitted files; checks ran against the working tree)"
            if dirty_count
            else "clean"
        )
        lines = [
            "# Sensors",
            "",
            f"- Reviewed head: {reviewed_display}",
            f"- Review scope: {meta.get('scope', 'unknown')}",
            f"- Checked commit: {checked_display}",
            f"- Worktree: {worktree_display}",
            "",
            "| Check | Command | Result | Evidence |",
            "|---|---|---|---|",
            *table_rows,
        ]
        if failure_sections:
            lines.extend(["", "## Failure details"])
            for name, tail in failure_sections:
                lines.extend(["", f"### {name}", "", "````text", *tail, "````"])
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        for line in summary_lines:
            print(line)
        try:
            display_out = out_path.relative_to(repo_root).as_posix()
        except ValueError:
            display_out = str(out_path)
        print(f"wrote {display_out}")
        return 1 if any_failure else 0
    except (ScopeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
