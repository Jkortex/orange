---
title: "仓库 Wiki 维护"
date: 2026-12-21
name: "agent-wiki"
version: "1.0.0"
author: "Orange"
category: "docs"
description: "初始化、增量更新和校验仓库的 wiki/ 知识库（借鉴 OpenWiki 的 Agent wiki 思路）。 当用户要求初始化 wiki、更新 wiki、检查 wiki，或需要沉淀仓库级长期文档、架构说明时使用； 普通代码问答不要触发。"
tags:
  - "docs"
  - "agent-skills"
---

# agent-wiki

把仓库沉淀成一份可持续维护的 Markdown wiki，供人和编码 Agent 共用。
核心原则（来自 OpenWiki）：**Point, don't inline** —— `AGENTS.md` 只放指针，细节放在 `wiki/`。

## 硬规则

1. **没有事实依据，不写结论。** 现状与约束须来自读过的代码、文档或明确需求；未验证内容标“待确认”。
2. **没有通过校验，不声称完成。** 以 `status` / `validate` 的输出为准，先修正再汇报；同一问题最多修 2 轮。
3. **没有人工批准，不产生外部动作。** 只修改 `wiki/` 和 `AGENTS.md` 中的 agent-wiki 标记块；不自动 `git commit` / `git push`。

`$SKILL_DIR` 指本 `SKILL.md` 所在目录，不要假设当前工作目录。

## 何时使用

适用：

- 用户说“初始化 wiki”“更新 wiki”“检查 wiki”
- 需求收尾、架构变化后，需要同步长期文档

不适用：

- 普通代码问答：直接按 `AGENTS.md` 指引读 `wiki/` 即可，不启动本流程

## 工具

脚本仅依赖 Python 3 标准库：

```bash
AW="$SKILL_DIR/scripts/agent_wiki.py"
python3 "$AW" [--root DIR] init
python3 "$AW" [--root DIR] status [--json] [--quiet]
python3 "$AW" [--root DIR] validate [--json]
python3 "$AW" [--root DIR] stamp wiki/modules/api.md [更多页面...]
```

退出码：`status` 有页面过期时为 1；`validate` 有错误时为 1。

## 工作流程

| 阶段 | 动作 | 产物 | 通过条件 | 失败动作 |
| :--- | :--- | :--- | :--- | :--- |
| 判定 | 看用户意图：初始化 / 增量更新 / 仅检查；查仓库现有 `wiki/`、`AGENTS.md` 与 git 状态 | 模式与范围 | 三者明确 | 范围或覆盖边界不明确先问，不猜 |
| 初始化 | 运行 `init`，分析 README、构建清单、目录结构与入口文件，补全模板 | `wiki/index.md`、`architecture.md`、`modules/*.md` | `stamp` 后 `validate` 0 错误 | 修正后重跑，最多 2 轮 |
| 增量更新 | `status` 找过期页 → 读页面与源码变更 → 只改受影响事实和链接 → `stamp` | 更新后的页面与 `log.md` | `status` 无过期、`validate` 0 错误 | 修正后重跑，最多 2 轮 |
| 检查 | 只运行 `status` 与 `validate` | 过期页面与错误清单 | 如实汇报，不改文件 | 无 |

内层循环：读事实 → 改页面 → 跑 `stamp` / `validate` → 按报错修正；不要一次加载全部资料，只读当前页面与相关源码。

## 初始化（init）

1. 先确认 wiki 覆盖范围（全仓库或某个业务域），范围不明确先问
2. 运行 `init`，创建 `wiki/` 骨架和 `AGENTS.md` 指针块（幂等，不会覆盖已有内容）
3. 分析仓库：README、构建清单（package.json/pyproject.toml/Cargo.toml 等）、目录结构、入口文件
4. 写 `wiki/index.md`：项目概览、技术栈、模块地图（链接）、关键流程、构建与测试
5. 写 `wiki/architecture.md`：分层职责、数据流、关键依赖、跨模块约定
6. 为 3–8 个主要模块各写 `wiki/modules/<模块名>.md`
7. 每个页面在 frontmatter 的 `sources` 中列出对应源码（glob 可用 `**`）
8. 对所有页面运行 `stamp`，再运行 `validate`，确保 0 错误

页面格式见 `references/wiki-format.md`。

## 增量更新（update）

1. `status` 找出过期页面
2. 对每个过期页面：读页面内容，再看变更（优先 `git diff <页面 commit> -- <sources>`，没有 git 就直接读源码）
3. 只修改受影响的事实和链接，保持原结构
4. `stamp` 更新这些页面的证据，再 `validate`

## 检查（check）

运行 `status` 和 `validate`，汇报过期页面与错误；不要修改文件。

## 内容规则

- 索引优先：`wiki/index.md` 必须链接所有 `wiki/modules/*.md`
- 链接代替代码块；单页代码块不超过 20 行
- 单页不超过 300 行，超出就拆分
- 用中文书写，代码标识符保持原样
- 更多格式规则见 `references/wiki-format.md`

## 收尾

只报告：改动/检查的页面路径、`status` 与 `validate` 结果、阻塞与待确认项。不自动提交。
