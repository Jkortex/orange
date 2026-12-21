#!/usr/bin/env python3
"""Validate an English review report against the expected structure.

Usage:
    validate-report.py REPORT.md

Exit: 0 pass; 1 invalid; 2 cannot execute.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_H2 = [
    "## Evidence",
    "## Blocking findings",
    "## Non-blocking findings",
    "## Questions / missing context",
    "## Human decision required",
    "## Next action",
]

ALLOWED_VERDICTS = {
    "APPROVE",
    "COMMENT",
    "REQUEST_CHANGES",
    "NEEDS_CONTEXT",
    "HUMAN_REVIEW",
}

ALLOWED_RISKS = {"low", "medium", "high"}

FINDING_RE = re.compile(r"`[^`]+:\d+(?:-\d+)?`")
FIELD_RE = re.compile(
    r"^\s*-\s*(Observation|Why|Expected|Confidence|Evidence):\s*(.*?)\s*$"
)
REQUIRED_FIELDS = ("Observation", "Why", "Expected", "Confidence", "Evidence")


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


def section(lines: list[str], heading: str) -> list[str]:
    out: list[str] = []
    active = False
    for line in lines:
        if line.strip() == heading:
            active = True
            continue
        if active and line.startswith("## "):
            break
        if active:
            out.append(line)
    return out


def header_value(lines: list[str], name: str) -> str | None:
    pattern = re.compile(rf"^\s*-\s*{name}:\s*(.*?)\s*$")
    for line in lines:
        match = pattern.match(line)
        if match:
            return match.group(1).strip()
    return None


def is_valid_value(value: str | None) -> bool:
    if value is None:
        return False
    text = value.strip()
    if not text:
        return False
    if text.startswith("<") and text.endswith(">"):
        return False
    if text.lower() in {"tbd", "todo", "..."}:
        return False
    return True


def parse_findings(lines: list[str], heading: str) -> list[tuple[str, list[str]]]:
    body = section(lines, heading)
    items: list[tuple[str, list[str]]] = []
    current = None
    current_body: list[str] = []
    for line in body:
        if line.startswith("### "):
            if current is not None:
                items.append((current, current_body))
            current = line.strip()
            current_body = []
        elif current is not None:
            current_body.append(line)
    if current is not None:
        items.append((current, current_body))
    return items


def parse_fields(body: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in body:
        match = FIELD_RE.match(line)
        if match and match.group(1) not in fields:
            fields[match.group(1)] = match.group(2).strip()
    return fields


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("report")
    args = p.parse_args()

    path = Path(args.report)
    if not path.is_file():
        print(f"error: report not found: {path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8", errors="replace")
    raw_lines = text.splitlines()
    lines = mask_code_fences(raw_lines)
    errors: list[str] = []

    if not text.strip():
        print("FAIL: report is empty")
        return 1

    if text.strip().lower() in {"lgtm", "looks good to me"}:
        print("FAIL: report is only LGTM; add evidence and findings")
        return 1

    h1_lines = [line for line in lines if line.startswith("# Review:")]
    if len(h1_lines) != 1:
        errors.append("expected exactly one '# Review: <title>' heading")
    else:
        title = h1_lines[0][len("# Review:"):].strip()
        if not title:
            errors.append("review title is empty")

    for heading in REQUIRED_H2:
        count = sum(1 for line in lines if line.strip() == heading)
        if count == 0:
            errors.append(f"missing heading: {heading}")
        elif count > 1:
            errors.append(f"duplicate heading: {heading}")

    verdict = header_value(lines, "Verdict")
    risk = header_value(lines, "Risk")
    range_value = header_value(lines, "Range")
    scope_value = header_value(lines, "Scope")

    if verdict is None:
        errors.append("missing '- Verdict:' line")
    elif verdict not in ALLOWED_VERDICTS:
        errors.append(
            "verdict must be one of: " + ", ".join(sorted(ALLOWED_VERDICTS))
        )

    if risk is None:
        errors.append("missing '- Risk:' line")
    elif risk.lower() not in ALLOWED_RISKS:
        errors.append("risk must be low, medium, or high")

    if not is_valid_value(range_value):
        errors.append("missing or empty '- Range:' line")

    if not is_valid_value(scope_value):
        errors.append("missing or empty '- Scope:' line")

    blocking = parse_findings(lines, "## Blocking findings")
    for title, body in blocking:
        if not FINDING_RE.search(title):
            errors.append(f"blocking finding lacks `path:line`: {title}")
        fields = parse_fields(body)
        for field in REQUIRED_FIELDS:
            if not is_valid_value(fields.get(field)):
                errors.append(f"{title} missing or empty {field}")
        if "Confidence" in fields and is_valid_value(fields.get("Confidence")):
            confidence = fields["Confidence"].lower()
            if confidence not in ALLOWED_RISKS:
                errors.append(
                    f"{title} confidence must be low, medium, or high: {fields['Confidence']}"
                )

    if verdict in {"APPROVE", "COMMENT"} and blocking:
        errors.append(
            f"verdict {verdict} cannot have blocking findings ({len(blocking)} found)"
        )
    if verdict == "REQUEST_CHANGES" and not blocking:
        errors.append("verdict REQUEST_CHANGES requires at least one blocking finding")

    if errors:
        print("FAIL: report validation")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(
        f"PASS: verdict={verdict}, risk={risk}, "
        f"blocking_findings={len(blocking)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
