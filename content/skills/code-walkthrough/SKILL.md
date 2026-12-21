---
title: "代码导览"
date: 2026-12-21
name: "code-walkthrough"
version: "1.0.0"
author: "Orange"
category: "collaboration"
description: "Interactive nvim walkthrough of finished code: one stop per turn, explains rationale, asks a judgment question. Use 'codewalk this feature' or 'codewalk this module'; not for defect-focused review."
tags:
  - "collaboration"
  - "agent-skills"
---

# 代码导览

把一个已完成的变更变成一段短的、由人主导的阅读过程：人在 nvim 里看真实代码，Agent 在每个停靠点解释原因并请人做判断。产出是共识和记录下来的反馈，不是评审结论。

## 术语

| 术语 | 含义 |
|---|---|
| 变更（scope） | 本次导览覆盖的变动范围：feature 相对基线的净结果、工作区改动、最近 N 个提交或提交区间 |
| 停靠点（stop，S1…） | 一个阅读单元：`anchor` + `what` + `why` + `question`；不是文件 |
| 一轮（turn） | Agent 的一次回合：跳转、解释、提一个停靠点的问题、停下等回复 |
| 锚点（anchor） | 停靠点指向的仓库相对路径与行号 `path:line` |
| 终态 | 停靠点结束状态：`reviewed` / `commented` / `change-requested` / `skipped` / `unreviewed` |

## 硬规则

1. **一轮一个停靠点。** 跳转、解释、只问一个问题，然后停下等待。不要一条消息发多个停靠点，也不要在用户回复前继续。
2. **人读代码，Agent 指路。** 不要贴整文件、整 diff 或长摘要。每个停靠点说明控制在约 200–250 字（英文约 120 词）；只有 nvim 不可用或用户要求时，才展示不超过 20 行的片段。
3. **不是评审，也不是修代码会。** 问题、分歧和改动请求记录到状态里。除非用户明确退出导览并要求修复，否则不要改代码。不要提交、推送或做任何外部动作。
4. **状态落盘。** 每次用户回复后更新 `progress.md`，让新会话可以中途续讲。
5. **锚点必须真实且在变更范围内。** 每个停靠点都指向变更文件里的 `path:line`；首次跳转前先校验计划。

## 边界

负责：

- 从 diff、代码、测试、文档和对话里还原这次变更的 what 和 why
- 按理解价值排列停靠点
- 用 nvim 跳转，按停靠点引导阅读
- 记录用户反馈、待决问题和改动请求，收尾总结

不负责：

- 系统性找缺陷或下评审结论（用 `code-review-harness`）
- 未经用户明确要求就修复代码
- 导览没有变更范围的陌生代码库；普通代码问答
- 写项目文档、日志或 PR 描述

## 范围选择

1. 用户明确给了范围，就按原样用。
2. 否则默认 `--feature`：当前分支相对基线的净结果，包含已提交、暂存、未提交和未跟踪文件。基线自动探测顺序：`origin/HEAD`、`origin/dev`、`dev`、`origin/main`、`main`、`origin/master`、`master`；范围从 `merge-base(基线, HEAD)` 算到工作区。没有可探测基线且有未提交改动时，退回 `--worktree` 并说明。
3. 用户明确说只看未提交改动，用 `--worktree`；只看最近 N 个提交，用 `--last N`；给了明确区间，用 `--base REF [--head REF]`。
4. 仍不明确（例如工作区干净且没有可探测基线）：只问一个带选项的问题。

支持的模式：`--feature [--base REF]`、`--worktree`、`--last N`、`--base REF [--head REF]`。

## 状态目录

状态目录在仓库外的全局状态根：`<root>/<repo-key>/<id>/`。不会往仓库工作区写任何文件，也不改 `.git/info/exclude`。

- `<root>` 解析优先级：`--state-root DIR` → 环境变量 `WALKTHROUGH_STATE_HOME` → `${XDG_STATE_HOME:-$HOME/.local/state}/agent-skills/code-walkthrough`
- `<repo-key>`：`<basename(realpath(repo_root))>-<8 位十六进制>`；哈希取 `realpath(repo_root)` 的 sha256 前 8 位（无 `sha256sum` 时退回 `shasum -a 256` 或 `cksum`）
- `<id>`：用户指定，用 `YYYYMMDD-<slug>` 或会话名

```text
<root>/<repo-key>/<id>/
├── meta.txt          # id, repo_root, scope, base, head, status, created
├── changed-files.txt # 范围内的仓库相对路径
├── diff.stat         # 精简 diff 统计
├── hunks.txt         # 新侧变更行区间：path:start-end
├── plan.md           # 停靠点（见 assets/plan-template.md）
├── progress.md       # 当前停靠点 + 各停靠点状态和笔记
└── summary.md        # 收尾时写入
```

`meta.txt` 的 `status` 取值 `planning`、`walking`、`done`。

## 双层循环与门禁

外层循环：`G0 范围收集 → G1 计划 → G2 导览 → G3 收尾`。
内层循环（每个停靠点）：`Guides → Action → Sensors → Steer`。

| 门禁 | 通过条件 | 产物 | 失败动作 |
|---|---|---|---|
| G0 范围收集 | 仓库根、范围、变更文件已确定；仓库外的状态目录已初始化 | `meta.txt`、`changed-files.txt`、`diff.stat`、`hunks.txt` | 修正范围参数或只问一个简短问题；范围内无变更则停止 |
| G1 计划 | 1–10 个停靠点，每个有 anchor / what / why / question；`verify-plan.py` 通过 | `plan.md` | 修复字段或锚点后重跑；计划不通过不要开始 |
| G2 导览 | 每轮只跳转并发送一个停靠点（或记录行内降级），最后等待回复；每个回复都已记录 | `progress.md` | 无 nvim 服务：按 `references/nvim-setup.md` 降级；锚点失效：先修正并重新校验 |
| G3 收尾 | 每个停靠点都有终态；写完总结；给出下一步 | `summary.md`、`progress.md`、`meta.txt` 的 `status=done` | 如实列出跳过和未覆盖的停靠点，写完再停 |

## 脚本

`$SKILL_DIR` 是安装后的 skill 目录。相对路径从仓库根目录解析。

| 用途 | 命令 |
|---|---|
| 收集范围、初始化状态 | `bash "$SKILL_DIR/scripts/collect-change.sh" --id <id> [--state-root DIR] [--feature [--base REF] \| --worktree \| --base REF [--head REF] \| --last N]` |
| 查询状态目录路径 | `bash "$SKILL_DIR/scripts/collect-change.sh" --where <id> [--state-root DIR]` |
| 列出当前仓库已有状态 | `bash "$SKILL_DIR/scripts/collect-change.sh" --list [--state-root DIR]` |
| 校验计划与进度 | `python3 "$SKILL_DIR/scripts/verify-plan.py" <state_dir>` |
| 检查 nvim 桥接 | `bash "$SKILL_DIR/scripts/reveal.sh" --check` |
| 跳转 nvim | `bash "$SKILL_DIR/scripts/reveal.sh" <path> <line>` |

收集成功时脚本打印 `collected: scope=<scope> files=<n> state=<abs path>`；其中的 `state` 就是后续命令使用的 `<state_dir>`。`verify-plan.py` 接受这个绝对路径。

## G0 范围收集

1. 从用户消息或对话里确定范围；只有默认值明显匹配时才用默认值。
2. 传入 `--id <id>`（需要时加 `--state-root DIR`）和一个范围参数运行 `collect-change.sh`，从输出捕获绝对路径 `state=<abs path>` 作为 `<state_dir>`。非零退出就修正范围或换新的状态 id；不要手写状态文件。
3. 读 `<state_dir>` 下的 `meta.txt`、`changed-files.txt`、`diff.stat`、`hunks.txt`。只在解释决策时看目标 diff 或周边代码。
4. `meta.txt` 的 `status` 不是 `planning` 时设为 `planning`。不要往已有状态目录重复收集。

## G1 计划

先读 [references/facilitation.md](/skills/code-walkthrough/references/facilitation)，再用 [assets/plan-template.md](/skills/code-walkthrough/assets/plan-template) 写 `plan.md`。

- 1–10 个停靠点；数量跟随独立判断点，不要为了凑“典型 3–6”而加：小改动（如单文件、约十行）只需 1–2 个停靠点，一般 feature 3–6 个。一个停靠点是一个决策或行为单元，不是文件。
- 按理解价值排序：入口/契约 → 主流程 → 关键决策 → 边界与失败路径 → 测试 → 未决风险。
- 每个停靠点必须写：
  - `anchor`：变更文件里的单个 `path:line`，指向相关符号或 hunk 的首行
  - `what`：1–2 句可观察的改动
  - `why`：为什么这样做以及被否方案，要有依据；不知道就写 `unclear` 并问用户，不要编
  - `question`：一句请用户判断的话，必须允许反对
- 砍掉机械性停靠点：格式、改名、锁文件、生成代码、样板配置。
- 跑 `verify-plan.py`，修到输出 `PASS`。两次修复仍失败，就展示错误并停下。
- `PASS` 后，先发计划摘要：范围行（如 `范围：merge-base(origin/dev)..worktree，12 个文件`）、状态目录（`状态目录：<state_dir>`）和各停靠点标题，然后在同一轮跳转并发送 S1。不要把“确认计划”单独变成一轮往返；用户可以在 S1 直接改方向。
- 发出 S1 前把 `meta.txt` 的 `status` 设为 `walking`。

## G2 导览

每个停靠点跑内层循环：

- **Guides**：plan.md 里该停靠点的 what / why / question；约 200–250 字（英文约 120 词）；用用户的语言。
- **Action**：运行 `reveal.sh`，发送停靠点消息，然后停下。
- **Sensors**：检查 `reveal.sh` 退出码（0 正常、2 用法错、3 无服务、4 路径/行号错、5 RPC 失败），并在跳转前确认锚点仍对应该停靠点。
- **Steer**：按下表处理回复，然后写 `progress.md`。

停靠点消息格式（用用户的语言）：

```text
[S2/6] <标题> — `path/to/file:120`

改了什么：...
为什么：...
看哪里：第 120–138 行；重点看 <符号>。<提醒看什么>
问题：...
```

以一个“问题”结尾并等待。不要预告下一个停靠点，不要把“继续吗？”当问题，也不要替用户补充反应。

| 用户回复 | 动作 |
|---|---|
| 继续 / 同意 / next | 该停靠点标 `reviewed`，写一行笔记，推进 |
| 提问题 | 简短回答；有帮助时多跳几行；留在当前停靠点直到用户继续 |
| 反对 / 提改动请求 | 记 `change-requested`，写清 `file:line` 和期望结果；不要改代码或争辩；按用户意愿停留或推进 |
| 展开讲讲 / deeper | 在当前停靠点展开（权衡、失败模式）；停留 |
| 跳过 / skip | 标 `skipped`，推进 |
| 结束 / stop | 剩余停靠点标 `unreviewed`，进入 G3 |
| 偏题 | 简短回答，回到当前停靠点 |

每次回复后：

1. 更新 `progress.md`（见 [assets/progress-template.md](/skills/code-walkthrough/assets/progress-template)）：设置 `current`，写 `- S<n>: <status> — <笔记>`，保留用户的理由，不要只写“ok”。
2. 只有用户新增或重排停靠点时才更新 `plan.md`。
3. 如果计划后文件有改动，下一个停靠点跳转前重新检查受影响的锚点。

无 nvim 服务（`reveal.sh` 退出 3）：告诉用户一次怎么启动（[references/nvim-setup.md](/skills/code-walkthrough/references/nvim-setup)）；当前停靠点展示目标 `path:line` 和 20 行以内片段，笔记里记 `reveal: inline`，下一个停靠点继续重试 `reveal.sh`。不要静默跳过跳转，也不要卡在配置上。

## G3 收尾

1. 确认 `progress.md` 里每个停靠点都有终态：`reviewed`、`commented`、`change-requested`、`skipped` 或 `unreviewed`；补齐缺失的停靠点；设置 `current: done`。
2. 按 [assets/summary-template.md](/skills/code-walkthrough/assets/summary-template) 写 `summary.md`：停靠点表、已确认决策、待决问题、改动请求（`file:line` 加期望结果）、未覆盖文件和停靠点、下一步选项。
3. 把 `meta.txt` 的 `status` 设为 `done`，重跑 `verify-plan.py`；有偏差就修正。
4. 回复简短版本，包含状态目录路径 `<state_dir>`，并给出选择：现在实现改动请求 / 用 `code-review-harness` 做缺陷审查 / 结束。没有用户选择前不要开始其中任何一项。

## 续讲

当用户要求继续导览且已有状态 `status=walking` 时：

1. 用 `collect-change.sh --list` 找当前仓库的已有状态（每行 `<id>\t<scope>\t<status>`），确定要续讲的 `<id>`，再用 `collect-change.sh --where <id>` 取得绝对 `<state_dir>`（需要时带 `--state-root`）。
2. 读 `<state_dir>` 下的 `meta.txt`、`plan.md`、`progress.md`，找到 `current`。
3. 跑 `reveal.sh --check`，需要时告诉用户怎么启用 nvim。
4. 确认当前和下一个停靠点的锚点仍对应标题（文件可能已改）；不对就更新 `plan.md` 并重跑 `verify-plan.py`。
5. 从 `current` 继续。除用户要求外，不重新规划，也不重讲已完成的停靠点。

## 停止条件

- 范围内没有变更：问用户要正确的范围，不要编导览。
- 某停靠点的 `why` 无法从代码或文档确认：记为用户待决问题，不要编造理由。
- `verify-plan.py` 两次修复后仍失败：展示错误并停止。
- 用户中途明确要求改代码：记录请求，保持导览状态为 `walking`，只在正常实现流程里改，改完重新校验锚点，等用户要求再续讲。
