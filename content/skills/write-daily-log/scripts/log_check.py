#!/usr/bin/env python3
"""Deterministic checks for daily work logs."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SECTIONS = [
    ("今日结果", [r"今日结果", r"今日完成", r"完成事项"]),
    ("进行中与偏差", [r"进行中", r"偏差"]),
    ("问题与求助", [r"问题", r"求助", r"风险"]),
    ("明日计划", [r"明日计划", r"下一步计划"]),
]

PLACEHOLDER_RE = re.compile(r"\{\{[^{}\n]*\}\}")
TODO_RE = re.compile(r"\bTODO\b|\bTBD\b|待补充|待填写|\[TODO", re.IGNORECASE)
VAGUE_RE = re.compile(r"尽量|尽快|继续跟进|持续推进|积极推进|跟进中|差不多|适当|大概|较好|方便|很忙")
EVIDENCE_RE = re.compile(r"\b[0-9a-f]{7,40}\b|https?://|PR\s*#?\d+|!\d+|#\d+")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?$")
BULLET_RE = re.compile(r"^(?:[-*+]|\d+\.)\s+")


def iter_lines(text: str):
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            yield lineno, line, True
            continue
        yield lineno, line, in_fence


def get_sections(text: str) -> list[tuple[str, str]]:
    items = list(iter_lines(text))
    headings = []
    for index, (_, line, in_fence) in enumerate(items):
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append((index, len(match.group(1)), match.group(2)))
    sections = []
    for pos, (index, level, title) in enumerate(headings):
        end = len(items)
        for next_index, next_level, _ in headings[pos + 1:]:
            if next_level <= level:
                end = next_index
                break
        content = "\n".join(line for _, line, _ in items[index + 1:end]).strip()
        sections.append((title, content))
    return sections


def find_section_content(sections: list[tuple[str, str]], patterns: list[str]) -> tuple[str | None, str | None]:
    for title, content in sections:
        if any(re.search(pattern, title) for pattern in patterns):
            return title, content
    return None, None


def item_lines(content: str) -> list[str]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines:
        return []
    if any(line.startswith("|") for line in lines):
        rows: list[str] = []
        header_skipped = False
        in_body = False
        for line in lines:
            if not line.startswith("|"):
                continue
            if SEP_RE.match(line):
                in_body = True
                continue
            if not in_body:
                if not header_skipped:
                    header_skipped = True
                continue
            rows.append(line)
        return rows
    bullets = [line for line in lines if BULLET_RE.match(line)]
    if bullets:
        return bullets
    return [line for line in lines if line not in {"无", "暂无", "N/A"}]


def run_checks(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    sections = get_sections(text)
    titles = [title for title, _ in sections]
    errors: list[str] = []
    warnings: list[str] = []

    for label, patterns in SECTIONS:
        title, content = find_section_content(sections, patterns)
        if title is None:
            errors.append(f"缺少必需章节：{label}")
            continue
        if not content:
            if label in ("今日结果", "明日计划"):
                errors.append(f"章节“{title}”不能为空")
            else:
                warnings.append(f"章节“{title}”为空")
            continue
        if label == "今日结果" and not item_lines(content):
            errors.append("“今日结果”至少需要 1 条带产出/证据的结果")
        if label == "明日计划":
            count = len(item_lines(content))
            if count == 0:
                errors.append("“明日计划”至少需要 1 条可验证计划")
            elif count > 3:
                errors.append(f"“明日计划”应为 1–3 条，当前 {count} 条")

    for lineno, line, _ in iter_lines(text):
        match = PLACEHOLDER_RE.search(line)
        if match:
            errors.append(f"第 {lineno} 行仍有模板占位符：{match.group(0)}")
        if TODO_RE.search(line):
            errors.append(f"第 {lineno} 行仍有占位符：{line.strip()[:60]}")

    for lineno, line, in_fence in iter_lines(text):
        if in_fence:
            continue
        match = VAGUE_RE.search(line)
        if match:
            warnings.append(f"第 {lineno} 行出现模糊/过程词“{match.group(0)}”，改成结果或具体动作")

    if not DATE_RE.search(text):
        errors.append("未发现 YYYY-MM-DD 日期，日志日期未写清")
    if not re.search(r"仓库|分支|范围", text):
        warnings.append("未写明仓库/分支范围，确认日志头部信息完整")

    visible_text = "\n".join(line for _, line, in_fence in iter_lines(text) if not in_fence)
    if not EVIDENCE_RE.search(visible_text):
        warnings.append("未发现 commit/PR/文档链接证据，确认今日结果可追溯")

    print(f"文档：{path}")
    print(f"章节：{', '.join(titles) if titles else '无'}")
    print(f"错误：{len(errors)}，警告：{len(warnings)}")
    for item in errors[:20]:
        print(f"[FAIL] {item}")
    if len(errors) > 20:
        print(f"[FAIL] 其余 {len(errors) - 20} 条错误已省略")
    for item in warnings[:15]:
        print(f"[WARN] {item}")
    if len(warnings) > 15:
        print(f"[WARN] 其余 {len(warnings) - 15} 条警告已省略")
    print("结果：" + ("FAIL" if errors else "PASS"))
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a daily work log markdown file.")
    parser.add_argument("doc", type=Path, help="Daily log markdown path")
    args = parser.parse_args()

    if not args.doc.exists():
        print(f"文档不存在：{args.doc}", file=sys.stderr)
        return 2
    return run_checks(args.doc)


if __name__ == "__main__":
    raise SystemExit(main())
