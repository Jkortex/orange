#!/usr/bin/env python3
"""Deterministic checks for personal and project weekly reports."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PERSONAL_SECTIONS = [
    ("一句话结论", [r"一句话", r"结论", r"摘要"]),
    ("本周结果", [r"本周结果", r"本周进展", r"本周完成"]),
    ("风险与求助", [r"风险", r"求助", r"问题"]),
    ("下周计划", [r"下周计划", r"下周重点"]),
]

PROJECT_SECTIONS = [
    ("状态与结论", [r"状态", r"结论", r"摘要"]),
    ("里程碑与交付", [r"里程碑", r"交付", r"本周进展"]),
    ("关键指标", [r"指标"]),
    ("风险与依赖", [r"风险", r"依赖"]),
    ("需决策事项", [r"决策"]),
    ("下周计划", [r"下周计划", r"下周里程碑"]),
]

PLACEHOLDER_RE = re.compile(r"\{\{[^{}\n]*\}\}")
TODO_RE = re.compile(r"\bTODO\b|\bTBD\b|待补充|待填写|\[TODO", re.IGNORECASE)
VAGUE_RE = re.compile(r"尽量|尽快|持续推进|积极推进|跟进中|继续跟进|差不多|适当|大概|较好|参与|很忙|完成\s*\d{1,3}\s*%")
EVIDENCE_RE = re.compile(r"\b[0-9a-f]{7,40}\b|https?://|PR\s*#?\d+|!\d+|#\d+")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
ACTIONABLE_RE = re.compile(r"责任人|确认方|需要|谁|措施|截止|期限|owner|due", re.IGNORECASE)
RAG_RE = re.compile(r"红|黄|绿|Red|Yellow|Green", re.IGNORECASE)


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


def detect_type(path: Path, text: str) -> str:
    if "项目" in path.stem or "里程碑" in text or "整体状态" in text:
        return "project"
    return "personal"


def run_checks(path: Path, report_type: str) -> int:
    text = path.read_text(encoding="utf-8")
    sections = get_sections(text)
    titles = [title for title, _ in sections]
    section_groups = PERSONAL_SECTIONS if report_type == "personal" else PROJECT_SECTIONS
    errors: list[str] = []
    warnings: list[str] = []

    for label, patterns in section_groups:
        title, content = find_section_content(sections, patterns)
        if title is None:
            errors.append(f"缺少必需章节：{label}")
        elif not content:
            warnings.append(f"章节“{title}”为空")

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

    risk_title, risk_content = find_section_content(sections, [r"风险", r"求助", r"依赖"])
    if risk_content and not re.fullmatch(r"无[。.]?", risk_content) and not ACTIONABLE_RE.search(risk_content):
        warnings.append(f"章节“{risk_title}”未见责任人、下一步或截止时间，确认是否可行动")

    visible_lines = [line for _, line, in_fence in iter_lines(text) if not in_fence]
    visible_text = "\n".join(visible_lines)
    if not EVIDENCE_RE.search(visible_text):
        warnings.append("未发现 commit/PR/文档链接证据，确认结果可追溯")
    if len(DATE_RE.findall(visible_text)) < 2:
        warnings.append("未写清起止日期（YYYY-MM-DD），确认周报周期")
    if len(visible_lines) > 160:
        warnings.append("周报超过 160 行，确认能否压缩到一页内，细节放链接/附录")
    if report_type == "project" and not RAG_RE.search(visible_text):
        warnings.append("项目周报未发现红/黄/绿状态标记，确认整体状态已给出")

    print(f"文档：{path}")
    print(f"类型：{report_type}")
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
    parser = argparse.ArgumentParser(description="Check a personal or project weekly report markdown file.")
    parser.add_argument("doc", type=Path, help="Weekly report markdown path")
    parser.add_argument("--type", choices=["auto", "personal", "project"], default="auto")
    args = parser.parse_args()

    if not args.doc.exists():
        print(f"文档不存在：{args.doc}", file=sys.stderr)
        return 2
    text = args.doc.read_text(encoding="utf-8")
    report_type = args.type
    if report_type == "auto":
        report_type = detect_type(args.doc, text)
    return run_checks(args.doc, report_type)


if __name__ == "__main__":
    raise SystemExit(main())
