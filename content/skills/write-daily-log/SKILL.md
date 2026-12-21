---
title: "每日工作日志"
date: 2026-12-21
name: "write-daily-log"
version: "1.0.0"
author: "Orange"
category: "docs"
description: "编写、补齐和校验每日工作日志：汇总当天 git 提交、任务进展、问题/风险与明日计划。 当用户要求写今日或某日工作日志/日报、梳理今天做了什么、根据提交生成日志，或检查日志是否具体可追踪时使用。"
tags:
  - "docs"
  - "agent-skills"
---

# 每日工作日志

## 硬规则

1. **没有依据不写。** 结果须来自当天提交、任务记录、文档或用户输入；未提交/未验证标“进行中”或“待验证”，未确认信息标“待确认”。
2. **不把过程当结果。** 写动作 + 产出/影响 + 证据，不写“很忙、继续跟进”这类流水账。
3. **不产生外部动作。** 不自动发送/发布日志，不 `git commit` / `git push`，不改业务代码。

`$SKILL_DIR` 指本 `SKILL.md` 所在目录，不要假设当前工作目录。

## 1. 收集当天事实

默认今天；用户指定日期按指定日期。开工前看 `git branch --show-current`、`git worktree list`、`AGENTS.md` 与既有日志位置；多仓库/worktree 逐个收集并把范围写进日志头部。姓名取 `git config user.name`。

- **提交**：优先用采集脚本（自动发现工作区仓库与 worktree，补扫各仓默认分支，合并后已删除 worktree 的提交也能看到；按 SHA 去重，排除 notes 引用噪音）：

```bash
python3 "$SKILL_DIR/scripts/collect_commits.py" --date YYYY-MM-DD --root <工作区根目录> --dirty
# 日期范围：--since YYYY-MM-DD --until YYYY-MM-DD；作者默认各仓 git config user.name，可 --author 覆盖
```

  手动采集时，对每个仓库/worktree 的当前分支运行：

```bash
git log --since="YYYY-MM-DD 00:00:00" --until="YYYY-MM-DD 23:59:59" \
  --author="$(git config user.name)" --no-merges --date=short \
  --pretty=format:'%h %ad %s'
```

  不要用 `--all`：会扫到 git notes、未合并旧分支与同主题 squash 提交。合并后 worktree 已删除的，看默认分支（dev/main）上的合并或 squash 提交；同一事项跨分支/跨仓归并，保留合并后的提交作证据，不重复列。`--dirty` 输出未提交文件，只作为“进行中/待确认”的提醒，不算完成。提交信息不清时用 `git show --stat <hash>` 或按需查看 diff；不要把原始提交列表整段搬进日志。作者名不匹配时确认 `git config user.name` 或让用户提供作者范围。

  提交标题过粗（尤其 squash/大批量提交）时，用 `git show -s --shortstat --format='%h %s%n%b' <hash>` 读正文与变更规模，拆出 2–4 个具体改动点，不要只复述标题。工作区已有的 `.review/`、`.debug/`、未提交文档和测试日志也是事实来源：把评审修复、根因验证、测试结果写进日志对应条目。
- **其他工作**：用户提供的任务记录、会议/讨论摘要、PR/文档链接；没有提交也要写实际工作，并注明“无代码提交”。
- **归并**：把同一事项的多个提交合并成一条结果；未完成、被阻塞、未验证的内容放进对应章节，不写成完成。

## 2. 写作

使用 [assets/daily-log-template.md](/skills/write-daily-log/assets/daily-log-template)；写法、正反例见 [references/daily-log-norms.md](/skills/write-daily-log/references/daily-log-norms)。

- **今日结果**：动作 + 产出/影响 + 证据（commit/PR/文档链接）。
- **进行中与偏差**：当前进度与未完成原因；没有写“无”。
- **问题与求助**：影响、需要谁做什么、截止时间；没有写“无”。
- **明日计划**：1–3 条，写预期产出，不写“继续推进”。
- **待确认与备注**：未确认口径、风险、补充链接。

## 3. 校验与收尾

```bash
python3 "$SKILL_DIR/scripts/log_check.py" <log.md>
```

若只输出到对话，把草稿写到临时文件校验后再回复。用户未指定日志路径时不要写入业务仓库。先改再汇报，同一问题最多修 2 轮；无法确定就标“待确认”。收尾只报告：日志路径/草稿、校验结果、阻塞与待确认项。
