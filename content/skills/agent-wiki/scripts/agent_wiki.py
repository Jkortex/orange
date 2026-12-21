#!/usr/bin/env python3
"""agent-wiki: 轻量级仓库 wiki 维护工具，仅依赖 Python 3 标准库。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import unquote

WIKI_DIR = "wiki"
MARKER_START = "<!-- agent-wiki:start -->"
MARKER_END = "<!-- agent-wiki:end -->"
SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__",
    ".cache", "dist", "build", "target", ".next", "vendor",
}
FRONTMATTER_ORDER = ("sources", "verified", "commit", "generated")

AGENTS_BLOCK = f"""{MARKER_START}
## Repository Wiki (agent-wiki)

- 项目详细文档在 `wiki/index.md`（项目概览、模块地图、关键流程）
- 需要理解代码结构、模块职责或关键流程时，先读 wiki 对应页面，再按需查看源码
- 修改源码后，若涉及架构或模块行为，运行 agent-wiki 的 update 流程更新受影响页面
{MARKER_END}
"""

INDEX_TEMPLATE = """# 项目 Wiki

> 由 agent-wiki 维护：入口从这里开始，模块细节见 `modules/`。

## 项目概览

<!-- TODO: 项目做什么、给谁用、核心能力 -->

## 技术栈

<!-- TODO: 语言、框架、关键依赖 -->

## 模块地图

<!-- TODO: 每个模块一行链接，例如 - [API 层](modules/api.md)：HTTP 路由与参数校验 -->

## 关键流程

<!-- TODO: 主要请求/数据流，细节链接到 architecture.md -->

## 构建与测试

<!-- TODO: 常用命令 -->

## 文档索引

- [架构说明](architecture.md)
"""

ARCHITECTURE_TEMPLATE = """---
sources:
  - <TODO: 例如 src/**/*.py>
verified:
generated: {today}
---

# 架构说明

## 分层与职责

<!-- TODO: 入口层 / 业务层 / 数据层分别在哪 -->

## 数据流

<!-- TODO: 一次典型请求或任务的调用链，用链接指向模块页 -->

## 关键依赖与外部系统

<!-- TODO: 数据库、队列、第三方 API 及其配置位置 -->

## 约定与注意事项

<!-- TODO: 错误处理、日志、测试等跨模块约定 -->
"""

LOG_HEADER = "# Wiki 更新日志\n\n"


def die(msg: str, code: int = 1) -> int:
    print(f"错误: {msg}", file=sys.stderr)
    return code


def git(root: Path, *args: str) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def repo_root(start: Path) -> Path:
    start = start.resolve()
    top = git(start, "rev-parse", "--show-toplevel")
    return Path(top) if top else start


def head_commit(root: Path) -> str:
    return git(root, "rev-parse", "--short", "HEAD")


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        inner = value[1:-1]
        if value[0] == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    return value


PLAIN_SCALAR_RE = re.compile(r"^[A-Za-z0-9_@%+=:,./*?{}\[\]-]+$")


def quote_scalar(value: str) -> str:
    if value and PLAIN_SCALAR_RE.match(value) and not value.startswith("-"):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def parse_frontmatter(text: str) -> tuple[dict | None, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = lines.index("---", 1)
    except ValueError:
        return None, text
    data: dict = {}
    current = None
    for line in lines[1:end]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            if current is None:
                raise ValueError("列表项缺少所属键")
            if not isinstance(data.get(current), list):
                data[current] = []
            data[current].append(unquote(stripped[2:]))
            continue
        if ":" not in line:
            raise ValueError(f"无法解析的 frontmatter 行: {line!r}")
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        current = key
        data[key] = [] if value == "" else unquote(value)
    return data, "\n".join(lines[end + 1:])


def build_frontmatter(data: dict) -> str:
    lines = ["---"]
    keys = [k for k in FRONTMATTER_ORDER if k in data]
    keys += [k for k in data if k not in FRONTMATTER_ORDER]
    for key in keys:
        value = data[key]
        if isinstance(value, list):
            lines.append(f"{key}:")
            lines.extend(f"  - {quote_scalar(str(item))}" for item in value)
        elif value == "":
            lines.append(f"{key}:")
        else:
            lines.append(f"{key}: {quote_scalar(str(value))}")
    lines.append("---")
    return "\n".join(lines)


def atomic_write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def matched_files(root: Path, patterns: list[str]) -> list[Path]:
    files: dict[str, Path] = {}
    for pattern in patterns:
        pattern = pattern.strip()
        if not pattern:
            continue
        if Path(pattern).is_absolute():
            continue
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            files[rel.as_posix()] = path
    return [files[k] for k in sorted(files)]


def fingerprint(root: Path, patterns: list[str]) -> tuple[str, list[str]]:
    digest = hashlib.sha256()
    files = matched_files(root, patterns)
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest(), [p.relative_to(root).as_posix() for p in files]


def find_pages(root: Path) -> list[Path]:
    wiki = root / WIKI_DIR
    if not wiki.is_dir():
        return []
    return sorted(p for p in wiki.rglob("*.md") if p.is_file())


def page_sources(data: dict | None) -> list[str]:
    if not data:
        return []
    value = data.get("sources")
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def visible_body(body: str) -> str:
    text = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    lines = []
    in_block = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_block = not in_block
            lines.append("")
            continue
        lines.append("" if in_block else line)
    return "\n".join(lines)


def link_targets(body: str) -> list[str]:
    return [m.group(1).strip() for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)", visible_body(body))]


def resolve_link(page: Path, target: str) -> Path | None:
    target = unquote(target)
    if target.startswith(("http://", "https://", "mailto:", "tel:", "#")):
        return None
    path_part = target.split("#", 1)[0]
    if not path_part:
        return None
    return (page.parent / path_part).resolve()


def code_block_span(body: str):
    in_block = False
    start = 0
    for number, line in enumerate(body.splitlines(), 1):
        if line.lstrip().startswith("```"):
            if in_block:
                yield start, number
                in_block = False
            else:
                start = number
                in_block = True


def cmd_init(root: Path) -> int:
    wiki = root / WIKI_DIR
    (wiki / "modules").mkdir(parents=True, exist_ok=True)
    created = []
    for name, content in (
        ("index.md", INDEX_TEMPLATE),
        ("architecture.md", ARCHITECTURE_TEMPLATE.format(today=date.today().isoformat())),
        ("log.md", LOG_HEADER),
    ):
        path = wiki / name
        if not path.exists():
            path.write_text(content, encoding="utf-8")
            created.append(path.relative_to(root).as_posix())

    agents = root / "AGENTS.md"
    block = AGENTS_BLOCK.strip("\n") + "\n"
    if agents.exists():
        text = agents.read_text(encoding="utf-8")
        if MARKER_START in text and MARKER_END in text:
            head = text[: text.index(MARKER_START)]
            tail = text[text.index(MARKER_END) + len(MARKER_END):].lstrip("\n")
            new_text = head + block + ("\n" + tail if tail else "")
        else:
            new_text = text.rstrip() + "\n\n" + block
    else:
        new_text = block
    if not agents.exists() or agents.read_text(encoding="utf-8") != new_text:
        agents.write_text(new_text, encoding="utf-8")
        created.append("AGENTS.md（指针块）")

    print(f"已初始化 {root / WIKI_DIR}")
    for item in created:
        print(f"  创建/更新: {item}")
    print("下一步: 补全 index.md、architecture.md 和 modules/*.md，然后运行 stamp + validate")
    return 0


def cmd_status(root: Path, as_json: bool, quiet: bool) -> int:
    pages = find_pages(root)
    if not pages:
        return die(f"{root} 下没有 wiki/ 目录或页面，先运行 init")
    stale, clean, no_evidence, missing = [], [], [], []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        data, _ = parse_frontmatter(text)
        rel = page.relative_to(root).as_posix()
        patterns = page_sources(data)
        if not patterns:
            if page.name not in ("index.md", "log.md"):
                no_evidence.append(rel)
            continue
        digest, files = fingerprint(root, patterns)
        if not files:
            missing.append(rel)
        elif not data.get("verified") or data.get("verified") != digest:
            stale.append(rel)
        else:
            clean.append(rel)

    if as_json:
        print(json.dumps({
            "stale": stale, "clean": clean,
            "no_evidence": no_evidence, "missing_sources": missing,
        }, ensure_ascii=False, indent=2))
    elif not quiet:
        print(f"过期页面 ({len(stale)}):")
        for item in stale:
            print(f"  - {item}")
        if missing:
            print(f"源未匹配 ({len(missing)}):")
            for item in missing:
                print(f"  - {item}")
        if no_evidence:
            print(f"无 sources ({len(no_evidence)}):")
            for item in no_evidence:
                print(f"  - {item}")
        print(f"最新页面 ({len(clean)}): {', '.join(clean) if clean else '无'}")
        if stale or missing:
            print("运行 agent-wiki 的 update 流程，或用 stamp 记录已同步的页面")
    return 1 if (stale or missing) else 0


def cmd_validate(root: Path, as_json: bool) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    pages = find_pages(root)
    if not pages:
        return die(f"{root} 下没有 wiki/，先运行 init")
    wiki = root / WIKI_DIR
    if not (wiki / "index.md").is_file():
        errors.append("缺少 wiki/index.md")

    indexed: set[Path] = set()
    for page in pages:
        rel = page.relative_to(root).as_posix()
        text = page.read_text(encoding="utf-8")
        try:
            data, body = parse_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{rel}: frontmatter 格式错误: {exc}")
            continue

        line_count = len(body.splitlines())
        if line_count > 300:
            warnings.append(f"{rel}: {line_count} 行，建议拆分（目标 ≤300 行）")
        for start, end in code_block_span(body):
            if end - start > 21:
                warnings.append(f"{rel}: 第 {start} 行代码块超过 20 行，建议改为链接源码")
                break

        for target in link_targets(body):
            resolved = resolve_link(page, target)
            if resolved is not None and not resolved.exists():
                errors.append(f"{rel}: 死链 {target}")

        if page.name == "index.md":
            for target in link_targets(body):
                resolved = resolve_link(page, target)
                if resolved is not None and resolved.is_file():
                    indexed.add(resolved)
            continue
        if page.name == "log.md":
            continue
        if not data or not page_sources(data):
            errors.append(f"{rel}: 缺少 sources frontmatter")
            continue
        patterns = page_sources(data)
        _, files = fingerprint(root, patterns)
        if not files:
            errors.append(f"{rel}: sources 没有匹配到文件: {', '.join(patterns)}")
        if any(f.startswith(WIKI_DIR + "/") for f in files):
            errors.append(f"{rel}: sources 不应包含 wiki/ 内文件")
        if not data.get("verified"):
            errors.append(f"{rel}: 缺少 verified，运行 stamp 补全")
        if not data.get("generated"):
            warnings.append(f"{rel}: 缺少 generated 日期")

    modules = wiki / "modules"
    if modules.is_dir():
        for page in sorted(modules.rglob("*.md")):
            if page.resolve() not in indexed:
                errors.append(
                    f"{page.relative_to(root).as_posix()}: 未被 index.md 链接（索引不完整）"
                )

    if as_json:
        print(json.dumps({"errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        for item in errors:
            print(f"[错误] {item}")
        for item in warnings:
            print(f"[警告] {item}")
        print(f"检查完成: {len(errors)} 个错误, {len(warnings)} 个警告")
    return 1 if errors else 0


def cmd_stamp(root: Path, targets: list[str]) -> int:
    commit = head_commit(root)
    updated = []
    for target in targets:
        path = Path(target)
        if not path.is_absolute():
            path = root / path
        path = path.resolve()
        if not path.is_file():
            return die(f"页面不存在: {target}")
        try:
            path.relative_to(root)
        except ValueError:
            return die(f"页面不在仓库内: {target}")
        text = path.read_text(encoding="utf-8")
        try:
            data, body = parse_frontmatter(text)
        except ValueError as exc:
            return die(f"{target}: frontmatter 格式错误: {exc}")
        patterns = page_sources(data)
        if not patterns:
            return die(f"{target}: 没有 sources，无法记录证据")
        digest, files = fingerprint(root, patterns)
        if not files:
            return die(f"{target}: sources 没有匹配到文件: {', '.join(patterns)}")
        data = data or {}
        data["verified"] = digest
        data["commit"] = commit or data.get("commit", "")
        data["generated"] = date.today().isoformat()
        atomic_write(path, build_frontmatter(data) + "\n" + body.rstrip("\n") + "\n")
        updated.append(path.relative_to(root).as_posix())

    log = root / WIKI_DIR / "log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    if not log.exists():
        log.write_text(LOG_HEADER, encoding="utf-8")
    stamp_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    suffix = f"（commit {commit}）" if commit else "（无 git 记录）"
    with log.open("a", encoding="utf-8") as handle:
        for rel in updated:
            handle.write(f"- {stamp_time} `{rel}` 已同步{suffix}\n")

    print(f"已记录 {len(updated)} 个页面的证据:")
    for rel in updated:
        print(f"  - {rel}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent_wiki", description="轻量级仓库 wiki 维护工具")
    parser.add_argument("--root", help="仓库根目录（默认当前目录，自动向上找 git 根）")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="创建 wiki 骨架并写入 AGENTS.md 指针")

    status = sub.add_parser("status", help="检查哪些页面过期")
    status.add_argument("--json", action="store_true")
    status.add_argument("--quiet", action="store_true", help="无输出，仅用退出码表示是否有过期页面")

    validate = sub.add_parser("validate", help="校验死链、frontmatter 与索引完整性")
    validate.add_argument("--json", action="store_true")

    stamp = sub.add_parser("stamp", help="更新页面的 verified/commit/generated")
    stamp.add_argument("pages", nargs="+")

    args = parser.parse_args(argv)
    root = repo_root(Path(args.root or Path.cwd()))

    if args.command == "init":
        return cmd_init(root)
    if args.command == "status":
        return cmd_status(root, args.json, args.quiet)
    if args.command == "validate":
        return cmd_validate(root, args.json)
    if args.command == "stamp":
        return cmd_stamp(root, args.pages)
    return 2


if __name__ == "__main__":
    sys.exit(main())
