#!/usr/bin/env python3
"""Deterministic checks for requirements and technical design docs."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQ_SECTIONS = [
    ("需求摘要", [r"需求摘要"]),
    ("背景与问题", [r"背景", r"要解决"]),
    ("核心口径", [r"核心口径", r"关键口径", r"核心概念"]),
    ("成功指标", [r"成功指标"]),
    ("范围边界", [r"范围边界", r"非目标", r"本期不做"]),
    ("流程/场景", [r"流程", r"场景"]),
    ("需求清单", [r"需求清单", r"需求编号"]),
    ("指标口径", [r"指标"]),
    ("验收标准", [r"验收"]),
    ("决策与待确认", [r"决策", r"待确认"]),
]

TECH_SECTIONS = [
    ("摘要/目标", [r"摘要"]),
    ("目标与非目标", [r"目标", r"非目标"]),
    ("背景与约束", [r"背景", r"约束"]),
    ("方案选型", [r"方案选型", r"候选方案", r"备选方案"]),
    ("架构/模块边界", [r"架构", r"模块边界", r"上下文图"]),
    ("关键流程", [r"关键流程", r"时序", r"流程"]),
    ("数据模型/接口/存储", [r"数据模型", r"接口契约", r"对象存储"]),
    ("横切设计", [r"横切", r"失败容忍", r"权限", r"容量"]),
    ("发布/迁移/回滚", [r"发布", r"迁移", r"回滚"]),
    ("追踪矩阵/测试", [r"需求追踪", r"追踪矩阵", r"测试分层"]),
    ("风险/决策/待确认", [r"风险", r"决策", r"待确认"]),
    ("任务拆解", [r"实施任务", r"任务拆解"]),
]

ID_RE = {
    "R": re.compile(r"\bR-(\d+)\b"),
    "AC": re.compile(r"\bAC-(\d+)\b"),
    "D": re.compile(r"\bD-(\d+)\b"),
    "TD": re.compile(r"\bTD-(\d+)\b"),
}
VAGUE_RE = re.compile(r"尽量|尽快|差不多|友好|操作简单|体验好|适当|大概|较好|方便")
TODO_RE = re.compile(r"\bTODO\b|\bTBD\b|待补充|待填写|\[TODO", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\{\{[^{}\n]*\}\}")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TRACE_HEADING_RE = re.compile(r"需求追踪|追踪矩阵|需求映射|覆盖矩阵")


def iter_lines(text: str):
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            yield lineno, line, True
            continue
        yield lineno, line, in_fence


def get_headings(text: str) -> list[str]:
    headings = []
    for _, line, in_fence in iter_lines(text):
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append(match.group(2))
    return headings


def collect_ids(text: str, prefix: str) -> list[str]:
    pattern = ID_RE[prefix]
    return sorted({f"{prefix}-{n}" for n in pattern.findall(text)}, key=lambda item: int(item.split("-")[1]))


def detect_type(name: str, text: str) -> str:
    if "需求" in name or "prd" in name.lower():
        return "requirements"
    if any(key in name for key in ("技术方案", "设计")) or "rfc" in name.lower():
        return "tech-design"
    if "需求清单" in text or "验收标准" in text:
        return "requirements"
    if "方案选型" in text or "追踪矩阵" in text or "接口契约" in text:
        return "tech-design"
    return "requirements"


def check_sections(headings: list[str], groups: list[tuple[str, list[str]]]) -> list[str]:
    missing = []
    joined = "\n".join(headings)
    for label, patterns in groups:
        if not any(re.search(pattern, joined) for pattern in patterns):
            missing.append(label)
    return missing


def check_vague(text: str) -> list[str]:
    warnings = []
    for lineno, line, in_fence in iter_lines(text):
        if in_fence:
            continue
        match = VAGUE_RE.search(line)
        if match:
            warnings.append(f"第 {lineno} 行出现模糊词“{match.group(0)}”，确认是否可量化")
    return warnings


def check_placeholders(text: str) -> list[str]:
    errors = []
    for lineno, line, _ in iter_lines(text):
        match = PLACEHOLDER_RE.search(line)
        if match:
            errors.append(f"第 {lineno} 行仍有模板占位符：{match.group(0)}")
    return errors


def check_template_comments(text: str) -> list[str]:
    warnings = []
    for lineno, line, in_fence in iter_lines(text):
        if in_fence or "<!--" not in line:
            continue
        warnings.append(f"第 {lineno} 行仍有 HTML 注释，确认模板提示已替换")
    return warnings


def check_todo(text: str) -> list[str]:
    errors = []
    for lineno, line, _ in iter_lines(text):
        if TODO_RE.search(line):
            errors.append(f"第 {lineno} 行仍有占位符：{line.strip()[:60]}")
    return errors


def check_requirement_links(text: str) -> tuple[list[str], set[str]]:
    errors = []
    linked_r: set[str] = set()
    for lineno, line, in_fence in iter_lines(text):
        if in_fence:
            continue
        acs = re.findall(r"\bAC-\d+\b", line)
        if not acs:
            continue
        rs = re.findall(r"\bR-\d+\b", line)
        if rs:
            linked_r.update(rs)
            continue
        looks_like_definition = (
            "|" in line
            or re.match(r"^\s*(?:[-*]\s*)?AC-\d+", line)
            or re.search(r"Given|When|Then|前提|操作|预期", line)
        )
        if looks_like_definition:
            errors.append(f"第 {lineno} 行 {acs[0]} 未在同一行关联任何 R-xx 需求编号")
    return errors, linked_r


def extract_section(text: str, pattern: re.Pattern[str]) -> str | None:
    items = list(iter_lines(text))
    headings = []
    for index, (_, line, in_fence) in enumerate(items):
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append((index, len(match.group(1)), match.group(2)))
    for start_index, level, title in headings:
        if not pattern.search(title):
            continue
        end_index = len(items)
        for index, other_level, _ in headings:
            if index > start_index and other_level <= level:
                end_index = index
                break
        return "\n".join(line for _, line, _ in items[start_index:end_index])
    return None


def run_checks(doc_path: Path, doc_type: str, req_path: Path | None) -> int:
    text = doc_path.read_text(encoding="utf-8")
    headings = get_headings(text)
    errors: list[str] = []
    warnings: list[str] = []

    if doc_type == "requirements":
        for item in check_sections(headings, REQ_SECTIONS):
            errors.append(f"缺少必需章节关键词：{item}")
        r_ids = collect_ids(text, "R")
        ac_ids = collect_ids(text, "AC")
        d_ids = collect_ids(text, "D")
        if not r_ids:
            errors.append("未找到需求编号 R-xx（需求清单需要编号，如 R-01）")
        if not ac_ids:
            errors.append("未找到验收编号 AC-xx（验收标准需要编号，如 AC-01）")
        if not d_ids:
            warnings.append("未找到决策编号 D-xx（建议在决策记录中编号，如 D-01）")
        link_errors, linked_r = check_requirement_links(text)
        errors.extend(link_errors)
        if ac_ids and not linked_r:
            errors.append("验收标准 AC-xx 未关联任何 R-xx")
        for rid in r_ids:
            if rid not in linked_r:
                errors.append(f"缺少验收覆盖：{rid} 未在 AC 行中被引用")
    else:
        for item in check_sections(headings, TECH_SECTIONS):
            errors.append(f"缺少必需章节关键词：{item}")
        r_ids = collect_ids(text, "R")
        ac_ids = collect_ids(text, "AC")
        decision_ids = sorted(
            set(collect_ids(text, "D")) | set(collect_ids(text, "TD")),
            key=lambda item: (item.split("-")[0], int(item.split("-")[1])),
        )
        if not r_ids:
            errors.append("未找到需求编号 R-xx（追踪矩阵需要关联需求）")
        if not ac_ids:
            errors.append("未找到验收编号 AC-xx（追踪矩阵/测试分层需要关联验收）")
        if not decision_ids:
            warnings.append("未找到决策编号 D-xx / TD-xx（建议记录关键设计决策）")
        if req_path is not None:
            if not req_path.exists():
                errors.append(f"需求文档不存在：{req_path}")
            else:
                req_text = req_path.read_text(encoding="utf-8")
                trace = extract_section(text, TRACE_HEADING_RE)
                if trace is None:
                    errors.append("未找到需求追踪矩阵章节（标题需包含“需求追踪”或“追踪矩阵”）")
                else:
                    for rid in collect_ids(req_text, "R"):
                        if rid not in trace:
                            errors.append(f"需求追踪矩阵缺少需求编号：{rid}")
                    for acid in collect_ids(req_text, "AC"):
                        if acid not in trace:
                            errors.append(f"需求追踪矩阵/验收场景缺少验收编号：{acid}")

    errors.extend(check_placeholders(text))
    errors.extend(check_todo(text))
    warnings.extend(check_template_comments(text))
    warnings.extend(check_vague(text))

    print(f"文档：{doc_path}")
    print(f"类型：{doc_type}")
    print(f"错误：{len(errors)}，警告：{len(warnings)}")
    for item in errors[:30]:
        print(f"[FAIL] {item}")
    if len(errors) > 30:
        print(f"[FAIL] 其余 {len(errors) - 30} 条错误已省略")
    for item in warnings[:15]:
        print(f"[WARN] {item}")
    if len(warnings) > 15:
        print(f"[WARN] 其余 {len(warnings) - 15} 条警告已省略")
    print("结果：" + ("FAIL" if errors else "PASS"))
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check project requirements / tech-design docs.")
    parser.add_argument("doc", type=Path, help="Markdown document path")
    parser.add_argument("--type", choices=["auto", "requirements", "tech-design"], default="auto")
    parser.add_argument("--requirements", type=Path, default=None, help="Associated requirements doc for traceability check")
    args = parser.parse_args()

    if not args.doc.exists():
        print(f"文档不存在：{args.doc}", file=sys.stderr)
        return 2
    text = args.doc.read_text(encoding="utf-8")
    doc_type = args.type
    if doc_type == "auto":
        doc_type = detect_type(args.doc.stem, text)
    return run_checks(args.doc, doc_type, args.requirements)


if __name__ == "__main__":
    raise SystemExit(main())
