#!/usr/bin/env python3
"""Check that review state artifacts exist and are complete for a gate.

Usage:
    check-review-state.py STATE_DIR --mode review|prepare|process [--gate G0|...|G6]

Exit: 0 pass; 1 missing/incomplete; 2 cannot execute.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from git_scope import ScopeError, ensure_state_dir_ignored, git

REVIEW_REQUIRED = {
    "G0": ["scope.md"],
    "G1": ["scope.md", "context.md"],
    "G2": ["scope.md", "context.md", "sensors.md"],
    "G3": ["scope.md", "context.md", "sensors.md", "findings.md"],
    "G3H": ["scope.md", "context.md", "sensors.md", "findings.md", "debug-handoff.md"],
    "G3R": ["scope.md", "context.md", "sensors.md", "findings.md", "debug-handoff.md"],
    "G4": ["scope.md", "context.md", "sensors.md", "findings.md", "report.md"],
    "G5": ["scope.md", "context.md", "sensors.md", "findings.md", "report.md", "decisions.md"],
}

PREPARE_REQUIRED = {
    "G0": ["scope.md"],
    "G1": ["scope.md", "context.md"],
    "G2": ["scope.md", "context.md", "sensors.md"],
    "G5": ["scope.md", "context.md", "sensors.md", "pr-draft.md", "decisions.md"],
}

PROCESS_REQUIRED = {
    "G6": ["process-review.md"],
}

ALLOWED_GATES = {
    "review": ["G0", "G1", "G2", "G3", "G3H", "G3R", "G4", "G5"],
    "prepare": ["G0", "G1", "G2", "G5"],
    "process": ["G6"],
}

DEFAULT_GATE = {
    "review": "G3",
    "prepare": "G5",
    "process": "G6",
}

MODE_LINE_RE = re.compile(r"^\s*-\s*Mode:\s*(\S+)\s*$", re.IGNORECASE)
FIELD_RE = re.compile(r"^\s*-\s*([^:]+?):\s*(.*?)\s*$")
HEADING_RE = re.compile(r"^\s*#{1,6}\s+(.*?)\s*$")
FINDING_HEADING_RE = re.compile(r"^\s*###\s+(.*)$")
QUESTION_RE = re.compile(r"^(?:Q\d+)\b|\[question\]", re.IGNORECASE)
LOCATION_RE = re.compile(r"`[^`]+:\d+(?:-\d+)?`|\b[\w./-]+:\d+(?:-\d+)?\b")
TEMPLATE_HINTS = (
    "≤3 sentences",
    "base_sha..head_sha",
    "n commits",
    "executable steps or commands",
    "which files first",
    'use "none" if complete',
)
NO_FINDINGS_VALUES = {
    "none",
    "none.",
    "no findings",
    "no findings.",
    "no issues",
    "no issues.",
    "no issues found",
    "no issues found.",
}


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def is_real_value(value: str) -> bool:
    text = value.strip()
    if not text:
        return False
    if text.startswith("<") and text.endswith(">"):
        return False
    if text.lower() in {"todo", "tbd", "..."}:
        return False
    if text.startswith("(") and text.endswith(")"):
        low = text.lower()
        if any(hint in low for hint in TEMPLATE_HINTS):
            return False
    return True


def parse_fields(lines: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in lines:
        match = FIELD_RE.match(line)
        if not match:
            continue
        key = match.group(1).strip().strip("*").strip().lower()
        fields.setdefault(key, match.group(2).strip())
    return fields


def require_fields(path: Path, lines: list[str], specs: list[tuple[str, str]]) -> list[str]:
    fields = parse_fields(lines)
    problems: list[str] = []
    for label, key in specs:
        value = fields.get(key.lower())
        if value is None:
            problems.append(f"{path.name} missing '- {label}:' line")
        elif not is_real_value(value):
            problems.append(f"{path.name} has empty or placeholder '- {label}:'")
    return problems


def get_section(lines: list[str], title: str) -> list[str] | None:
    target = title.strip().rstrip(":").lower()
    start = None
    for index, line in enumerate(lines):
        match = HEADING_RE.match(line)
        if not match:
            continue
        if start is not None:
            break
        if match.group(1).strip().rstrip(":").lower() == target:
            start = index + 1
    if start is None:
        return None
    body: list[str] = []
    for line in lines[start:]:
        if HEADING_RE.match(line):
            break
        body.append(line)
    return body


def section_has_content(lines: list[str], title: str) -> bool:
    body = get_section(lines, title)
    if body is None:
        return False
    for line in body:
        text = line.strip()
        if not text or text.startswith("```") or text.startswith("~~~"):
            continue
        if re.fullmatch(r"(?:[-*+]|\d+\.)\s*", text):
            continue
        if text.startswith(("- ", "* ", "+ ")):
            text = text[2:].strip()
        if is_real_value(text):
            return True
    return False


def split_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def is_sep_row(line: str) -> bool:
    text = line.strip()
    if not text.startswith("|") or "-" not in text:
        return False
    return re.fullmatch(r"\|[\s:|-]+\|?", text) is not None


def mask_code_fences(lines: list[str]) -> list[str]:
    masked: list[str] = []
    fence = None
    for line in lines:
        stripped = line.strip()
        if fence is None:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                fence = stripped[:3]
                masked.append("")
            else:
                masked.append(line)
        else:
            if stripped.startswith(fence):
                fence = None
            masked.append("")
    return masked


def validate_scope(path: Path, lines: list[str]) -> list[str]:
    return require_fields(path, lines, [("Range", "range"), ("Goal", "goal")])


def validate_context(path: Path, lines: list[str]) -> list[str]:
    problems: list[str] = []
    for title in ("Range", "What changed", "Why", "How to test"):
        if not section_has_content(lines, title):
            problems.append(f"{path.name} missing or empty section '## {title}'")
    return problems


def validate_sensors(path: Path, lines: list[str]) -> list[str]:
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line.startswith("|"):
            index += 1
            continue
        cells = split_row(line)
        lower = [cell.lower() for cell in cells]
        if "check" not in lower or "result" not in lower:
            index += 1
            continue
        result_col = lower.index("result")
        if index + 1 >= len(lines) or not is_sep_row(lines[index + 1]):
            return [f"{path.name} table missing separator row"]
        row_index = index + 2
        rows = 0
        while row_index < len(lines) and lines[row_index].strip().startswith("|"):
            row = lines[row_index]
            if not is_sep_row(row):
                cells = split_row(row)
                if len(cells) > result_col:
                    result = cells[result_col].strip().upper()
                    if result in {"PASS", "FAIL", "NOT RUN"}:
                        rows += 1
            row_index += 1
        if rows == 0:
            return [f"{path.name} has no completed check rows"]
        return []
    return [f"{path.name} missing Check/Command/Result/Evidence table"]


def validate_findings(path: Path, lines: list[str]) -> list[str]:
    masked = mask_code_fences(lines)
    blocks: list[tuple[str, list[str]]] = []
    current = None
    body: list[str] = []
    for line in masked:
        match = FINDING_HEADING_RE.match(line)
        if match:
            if current is not None:
                blocks.append((current, body))
            current = match.group(1).strip()
            body = []
        elif current is not None:
            body.append(line)
    if current is not None:
        blocks.append((current, body))

    if not blocks:
        cleaned = re.sub(r"^\s*#.*$", "", "\n".join(lines), flags=re.MULTILINE).strip().lower()
        if cleaned in NO_FINDINGS_VALUES:
            return []
        return [f"{path.name} has no findings/questions and no explicit 'No findings'"]

    problems: list[str] = []
    for title, body_lines in blocks:
        is_question = QUESTION_RE.search(title) is not None
        fields = parse_fields(body_lines)
        if is_question:
            question = fields.get("question")
            if question is None:
                problems.append(f"{path.name} question missing '- Question:': {title}")
            elif not is_real_value(question):
                problems.append(f"{path.name} question has empty '- Question:': {title}")
            continue

        if not LOCATION_RE.search(title):
            problems.append(f"{path.name} finding lacks path:line: {title}")
        if "[" not in title or "]" not in title:
            problems.append(f"{path.name} finding lacks [signal] in heading: {title}")
        for label, key in (
            ("Observation", "observation"),
            ("Why", "why"),
            ("Expected", "expected"),
            ("Blocking", "blocking"),
            ("Confidence", "confidence"),
            ("Evidence", "evidence"),
        ):
            value = fields.get(key)
            if value is None:
                problems.append(f"{path.name} {title} missing '- {label}:'")
            elif not is_real_value(value):
                problems.append(f"{path.name} {title} has empty '- {label}:'")
        blocking = fields.get("blocking")
        if blocking is not None and is_real_value(blocking) and blocking.lower() not in {"yes", "no"}:
            problems.append(f"{path.name} {title} Blocking must be yes or no")
        confidence = fields.get("confidence")
        if confidence is not None and is_real_value(confidence) and confidence.lower() not in {"high", "medium", "low"}:
            problems.append(f"{path.name} {title} Confidence must be high, medium, or low")
    return problems


def validate_debug_handoff(path: Path, lines: list[str]) -> list[str]:
    problems = require_fields(
        path,
        lines,
        [
            ("Review ID", "review id"),
            ("Status", "status"),
            ("Handoff Reason", "handoff reason"),
            ("Base / Head", "base / head"),
            ("Resume Condition", "resume condition"),
        ],
    )
    fields = parse_fields(lines)
    status = fields.get("status")
    if status is not None and is_real_value(status) and status.strip().lower() != "paused_for_debug":
        problems.append(f"{path.name} Status must be paused_for_debug")
    masked = mask_code_fences(lines)
    if not any(line.strip().startswith("### ") for line in masked):
        problems.append(f"{path.name} has no issue entries (### ...)")
    for title in ("Reviewed Scope", "Unreviewed Scope", "Debug Session Return Requirements"):
        if not section_has_content(lines, title):
            problems.append(f"{path.name} missing or empty section '## {title}'")
    return problems


def validate_pr_draft(path: Path, lines: list[str]) -> list[str]:
    problems = require_fields(
        path,
        lines,
        [("Title", "title"), ("Base / Head", "base / head")],
    )
    for title in ("Description", "How to test", "Risk"):
        if not section_has_content(lines, title):
            problems.append(f"{path.name} missing or empty section '## {title}'")
    return problems


def validate_decisions(path: Path, lines: list[str]) -> list[str]:
    problems = require_fields(
        path,
        lines,
        [
            ("Reviewer", "reviewer"),
            ("Decision", "decision"),
            ("Approved external actions", "approved external actions"),
            ("Timestamp", "timestamp"),
        ],
    )
    fields = parse_fields(lines)
    decision = fields.get("decision")
    if decision is not None and is_real_value(decision):
        token = decision.strip().strip(".,;").upper()
        if token not in {"APPROVE", "REQUEST_CHANGES", "COMMENT", "HOLD"}:
            problems.append(
                f"{path.name} Decision must be APPROVE, REQUEST_CHANGES, COMMENT, or HOLD"
            )
    return problems


def validate_process_review(path: Path, lines: list[str]) -> list[str]:
    return require_fields(
        path,
        lines,
        [
            ("Primary problem", "primary problem"),
            ("Evidence", "evidence"),
            ("Gaps", "gaps"),
            ("Impact", "impact"),
            ("Recommendations", "recommendations"),
            ("Owner", "owner"),
            ("Next step", "next step"),
        ],
    )


VALIDATORS = {
    "scope.md": validate_scope,
    "context.md": validate_context,
    "sensors.md": validate_sensors,
    "findings.md": validate_findings,
    "debug-handoff.md": validate_debug_handoff,
    "pr-draft.md": validate_pr_draft,
    "decisions.md": validate_decisions,
    "process-review.md": validate_process_review,
}


def required_files(mode: str, gate: str) -> list[str]:
    if mode == "review":
        return REVIEW_REQUIRED[gate]
    if mode == "prepare":
        return PREPARE_REQUIRED[gate]
    return PROCESS_REQUIRED[gate]


def check_scope_mode(root: Path, mode: str) -> list[str]:
    scope = root / "scope.md"
    if not scope.is_file():
        return []
    found = None
    for line in scope.read_text(encoding="utf-8", errors="replace").splitlines():
        match = MODE_LINE_RE.match(line)
        if match:
            found = match.group(1).strip().lower()
            break
    if found is None:
        return ["scope.md missing '- Mode:' line"]
    if found != mode:
        return [f"scope.md Mode is '{found}', expected '{mode}'"]
    return []


def meta_status(root: Path) -> str:
    meta = root / "meta.txt"
    if not meta.is_file():
        return ""
    for line in read_lines(meta):
        if "=" in line:
            key, value = line.split("=", 1)
            if key.strip().lower() == "status":
                return value.strip().lower()
    return ""


def main() -> int:
    choices = ["G0", "G1", "G2", "G3", "G3H", "G3R", "G4", "G5", "G6"]
    p = argparse.ArgumentParser()
    p.add_argument("state_dir")
    p.add_argument("--mode", required=True, choices=["review", "prepare", "process"])
    p.add_argument("--gate", choices=choices)
    args = p.parse_args()

    gate = args.gate or DEFAULT_GATE[args.mode]
    if gate not in ALLOWED_GATES[args.mode]:
        print(
            f"error: gate {gate} is not valid for mode {args.mode} "
            f"(allowed: {', '.join(ALLOWED_GATES[args.mode])})",
            file=sys.stderr,
        )
        return 2

    root = Path(args.state_dir)
    if not root.is_dir():
        print(f"error: state dir not found: {root}", file=sys.stderr)
        return 2

    repo_proc = git(root, "rev-parse", "--show-toplevel", check=False)
    if repo_proc.returncode == 0 and repo_proc.stdout.strip():
        repo_root = Path(repo_proc.stdout.strip()).resolve()
        try:
            ensure_state_dir_ignored(repo_root, root.resolve())
        except ScopeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    missing: list[str] = []
    empty: list[str] = []
    problems: list[str] = []
    for name in required_files(args.mode, gate):
        path = root / name
        if not path.is_file():
            missing.append(name)
            continue
        lines = read_lines(path)
        if not "".join(line.strip() for line in lines):
            empty.append(name)
            continue
        validator = VALIDATORS.get(name)
        if validator is not None:
            problems.extend(validator(path, lines))

    if args.mode in {"review", "prepare"}:
        problems.extend(check_scope_mode(root, args.mode))

    status = meta_status(root)
    if args.mode == "review":
        if gate == "G3H" and status != "paused_for_debug":
            problems.append("meta.txt status must be paused_for_debug for G3H")
        if gate in {"G4", "G5"} and status == "paused_for_debug":
            problems.append("review is paused for debug; complete fix and run G3R before report gates")

    if args.mode == "review" and gate in {"G4", "G5"}:
        report = root / "report.md"
        validator = Path(__file__).with_name("validate-report.py")
        proc = subprocess.run(
            [sys.executable, str(validator), str(report)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            problems.append("report.md invalid: " + proc.stdout.strip())

    if missing or empty or problems:
        print(f"gate {gate}: FAIL")
        if missing:
            print("missing: " + ", ".join(missing))
        if empty:
            print("empty: " + ", ".join(empty))
        for problem in problems:
            print(f"error: {problem}")
        return 1

    print(f"gate {gate}: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
