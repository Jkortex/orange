#!/usr/bin/env python3
"""Assemble report.md from findings.md, sensors.md, and meta.txt.

Usage:
    render-report.py STATE_DIR --verdict VERDICT --risk RISK
                     [--title TEXT] [--praise TEXT]
                     [--human-decision TEXT ...] [--next-action TEXT ...]

Exit: 0 report rendered and valid; 1 content/validation error; 2 cannot execute.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_VERDICTS = [
    "APPROVE",
    "COMMENT",
    "REQUEST_CHANGES",
    "NEEDS_CONTEXT",
    "HUMAN_REVIEW",
]
ALLOWED_RISKS = ["low", "medium", "high"]
DEFAULT_FIELD_RE = re.compile(r"^\s*-\s*([A-Za-z][A-Za-z ]*?):\s*(.*?)\s*$")


def read_meta(path: Path) -> dict[str, str]:
    meta = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            meta[key.strip()] = value.strip()
    return meta


def read_scope_field(scope_path: Path, name: str) -> str | None:
    if not scope_path.is_file():
        return None
    pattern = re.compile(rf"^\s*-\s*{name}:\s*(.*?)\s*$", re.IGNORECASE)
    for line in scope_path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = pattern.match(line)
        if match:
            return match.group(1).strip()
    return None


def parse_findings(text: str) -> tuple[list[str], list[str], list[str]]:
    lines = text.splitlines()
    blocks: list[tuple[str, list[str]]] = []
    current = None
    body: list[str] = []
    fenced = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fenced = not fenced
            if current is not None:
                body.append(line)
            continue
        if not fenced and line.startswith("### "):
            if current is not None:
                blocks.append((current, body))
            current = line.strip()
            body = []
        elif current is not None:
            body.append(line)
    if current is not None:
        blocks.append((current, body))

    blocking: list[str] = []
    nonblocking: list[str] = []
    questions: list[str] = []

    for title, body_lines in blocks:
        lower_title = title.lower()
        if title.startswith("### Q") or "[question]" in lower_title:
            questions.append("\n".join([title, *body_lines]).strip())
            continue
        blocking_value = None
        cleaned = []
        for line in body_lines:
            match = DEFAULT_FIELD_RE.match(line)
            if match and match.group(1).strip().lower() == "blocking":
                blocking_value = match.group(2).strip().lower()
                continue
            cleaned.append(line)
        if blocking_value not in {"yes", "no"}:
            raise ValueError(f"{title} missing or invalid '- Blocking: yes|no' field")
        rendered = "\n".join([title, *cleaned]).strip()
        if blocking_value == "yes":
            blocking.append(rendered)
        else:
            nonblocking.append(rendered)
    return blocking, nonblocking, questions


def read_sensors_table(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    table = []
    for line in lines:
        if line.strip().startswith("|"):
            table.append(line)
        elif table:
            break
    if not table:
        raise ValueError(f"no markdown table found in {path}")
    return "\n".join(table)


def default_human_decision(verdict: str) -> list[str]:
    if verdict == "REQUEST_CHANGES":
        return ["Fix the blocking findings before pushing or merging."]
    if verdict == "NEEDS_CONTEXT":
        return ["Provide the missing context, then rerun the review."]
    if verdict == "HUMAN_REVIEW":
        return ["Review the high-risk or low-confidence findings and confirm the verdict."]
    return ["Confirm the verdict and approve any external actions (comments, merge, push branch)."]


def default_next_actions(verdict: str) -> list[str]:
    if verdict == "REQUEST_CHANGES":
        return ["Address blocking findings.", "Re-run checks and re-review."]
    if verdict == "NEEDS_CONTEXT":
        return ["Provide missing context and re-run the review."]
    if verdict == "HUMAN_REVIEW":
        return ["Resolve the human decision, then re-run checks if the code changes."]
    return ["Human confirms the verdict and external actions."]


def main() -> int:
    p = argparse.ArgumentParser(prog="render-report.py")
    p.add_argument("state_dir")
    p.add_argument("--verdict", required=True, choices=ALLOWED_VERDICTS)
    p.add_argument("--risk", required=True, choices=ALLOWED_RISKS)
    p.add_argument("--title")
    p.add_argument("--praise")
    p.add_argument("--human-decision", action="append", default=[])
    p.add_argument("--next-action", action="append", default=[])
    args = p.parse_args()

    root = Path(args.state_dir)
    if not root.is_dir():
        print(f"error: state dir not found: {root}", file=sys.stderr)
        return 2

    meta_path = root / "meta.txt"
    sensors_path = root / "sensors.md"
    findings_path = root / "findings.md"
    for path in (meta_path, sensors_path, findings_path):
        if not path.is_file():
            print(f"error: missing required file: {path}", file=sys.stderr)
            return 2

    try:
        meta = read_meta(meta_path)
        if meta.get("status", "").strip().lower() == "paused_for_debug":
            print(
                "error: review is paused for debug; complete the fix and resume via G3R "
                "before rendering report (see debug-handoff.md)",
                file=sys.stderr,
            )
            return 2
        evidence_table = read_sensors_table(sensors_path)
        blocking, nonblocking, questions = parse_findings(
            findings_path.read_text(encoding="utf-8", errors="replace")
        )
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    scope = meta.get("scope", "review")
    pr_value = meta.get("pr", "none")
    pr_line = "n/a" if pr_value in {"", "none"} else (pr_value if pr_value.startswith("#") else f"#{pr_value}")
    base_display = "root" if meta.get("base_ref") == "(root)" else meta.get("base_sha", "")[:7]
    head_display = meta.get("head_sha", "")[:7]
    range_line = f"{scope} {base_display}..{head_display} ({meta.get('commit_count', '?')} commits)"
    scope_line = (
        f"{meta.get('changed_files', '?')} files, "
        f"+{meta.get('added_lines', '?')}/-{meta.get('deleted_lines', '?')}"
    )
    mode = read_scope_field(root / "scope.md", "Mode") or "review"
    title = args.title
    if not title:
        goal = read_scope_field(root / "scope.md", "Goal")
        title = goal if goal and not goal.startswith("<") else scope

    def section(items: list[str], numbered: bool = False) -> str:
        if not items:
            return "None."
        if numbered:
            return "\n".join(f"{index}. {item}" for index, item in enumerate(items, 1))
        return "\n\n".join(items)

    decisions = args.human_decision or default_human_decision(args.verdict)
    actions = args.next_action or default_next_actions(args.verdict)
    praise = args.praise.strip() if args.praise else "None"
    if not praise.startswith("-"):
        praise = f"- {praise}"

    report_lines = [
        f"# Review: {title}",
        "",
        f"- PR: {pr_line}",
        f"- Range: {range_line}",
        f"- Verdict: {args.verdict}",
        f"- Risk: {args.risk}",
        f"- Scope: {scope_line}",
        f"- Review mode: {mode}",
        "",
        "## Evidence",
        "",
        evidence_table,
        "",
        "## Blocking findings",
        "",
        section(blocking),
        "",
        "## Non-blocking findings",
        "",
        section(nonblocking),
        "",
        "## Questions / missing context",
        "",
        section(questions),
        "",
        "## Praise",
        "",
        praise,
        "",
        "## Human decision required",
        "",
        "\n".join(f"- {line}" for line in decisions),
        "",
        "## Next action",
        "",
        section(actions, numbered=True),
        "",
    ]
    report_path = root / "report.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    validator = Path(__file__).with_name("validate-report.py")
    proc = subprocess.run(
        [sys.executable, str(validator), str(report_path)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print("error: rendered report is invalid", file=sys.stderr)
        if proc.stdout.strip():
            print(proc.stdout.strip(), file=sys.stderr)
        if proc.stderr.strip():
            print(proc.stderr.strip(), file=sys.stderr)
        return 1
    print(f"wrote {report_path}")
    if proc.stdout.strip():
        print(proc.stdout.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
