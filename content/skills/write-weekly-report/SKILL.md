---
title: "工作周报"
date: 2026-12-21
name: "write-weekly-report"
version: "1.0.0"
author: "Orange"
category: "docs"
description: "编写、改写和校验工作周报：个人周报（本周结果/风险求助/下周计划）与项目周报（状态/里程碑/指标/风险/决策）。 当用户要求写周报、汇总本周 git 提交或工作记录、把讨论整理成周报，或评审现有周报质量时使用。"
tags:
  - "docs"
  - "agent-skills"
---

# 工作周报

## 硬规则

1. **没有依据不写。** 结果、指标、里程碑须来自本周提交、任务记录、文档或用户输入；未确认信息标“待确认”，不编造数据。
2. **没有通过校验，不声称完成。** 写完运行 `report_check.py` 并复核完成清单；先修正再汇报。
3. **不产生外部动作。** 不自动发邮件/群消息/更新共享文档，不 `git commit` / `git push`；对外发布前需用户批准。

`$SKILL_DIR` 指本 `SKILL.md` 所在目录，不要假设当前工作目录。

## 1. 判定模式

| 请求 | 产出 | 读取 |
| :--- | :--- | :--- |
| 个人周报 | 3P：本周结果、风险与求助、下周计划 | [个人模板](/skills/write-weekly-report/assets/personal-weekly-template)、[weekly-report-norms.md](/skills/write-weekly-report/references/weekly-report-norms) |
| 项目周报 | 状态与结论、里程碑/交付、关键指标、风险与依赖、需决策、下周计划 | [项目模板](/skills/write-weekly-report/assets/project-weekly-template)、[weekly-report-norms.md](/skills/write-weekly-report/references/weekly-report-norms) |
| 只评审/改写 | 修订后的原文 + 问题清单；不重写无关内容 | 先读原文、关联文档与上周周报 |

## 2. 收集本周事实

1. **定范围**：周期（默认本周一至报告日；用户指定按用户，文档头写明起止日期）、读者、仓库/worktree/分支；查 `git branch --show-current`、`git worktree list`、`AGENTS.md`、既有周报目录与上周周报；多仓库先确认范围。
2. **读本周提交**：优先用采集脚本（自动发现工作区内仓库与 worktree，补扫各仓默认分支，合并后已删除 worktree 的提交也能看到；按 SHA 去重，排除 notes 引用噪音）：

```bash
python3 "$SKILL_DIR/scripts/collect_commits.py" --since YYYY-MM-DD --until YYYY-MM-DD --root <工作区根目录>
# 项目周报追 --all-authors；个人周报默认取各仓 git config user.name
```

   手动采集时，对每个仓库/worktree 的当前分支运行（`--until` 到 `23:59:59`；不要用 `--all`）：

```bash
git log --since="YYYY-MM-DD 00:00:00" --until="YYYY-MM-DD 23:59:59" \
  --author="$(git config user.name)" --no-merges --date=short \
  --pretty=format:'%h %ad %an %s'
```

   合并后 worktree 已删除的，看默认分支（dev/main）上的合并或 squash 提交；同主题跨分支/跨仓保留合并后的提交，不重复列。提交标题过粗（尤其 squash/大批量提交）时，读 `git show -s --shortstat --format='%h %s%n%b' <hash>` 的正文与规模拆出 2–4 个改动点；工作区已有的 `.review/`、`.debug/`、未提交文档和测试记录也是事实来源。提交信息不清时用 `git show --stat <hash>` 或按需看 diff；不要把原始提交列表或大段 diff 贴进周报，按目标/事项归并，用 hash/PR 链接作证据。
3. **补事实**：结合任务记录、会议纪要、指标/文档，核对上周未完成项与行动项；缺失或矛盾的数据列待确认，不编造。与每日日志解耦：有日志可交叉核对，但不是必需输入。

## 3. 写作要求

- **结论先行**：首段一句话结论 + 最关键的风险或决策请求。
- **结果导向**：写产出、指标变化、证据；不写“参与/跟进/持续推进/完成 80%”这类表述。
- **量化对比**：目标 vs 实际、本周 vs 上周；项目状态写红/黄/绿并附原因。
- **可行动**：风险/依赖/决策写清影响、责任人、措施、截止；没有写“无”。
- **计划可验收**：下周计划 3–5 项，写预期产出，承接上周未完成事项。
- **一页以内**：固定格式，细节放链接/附录；事实与推断分开。

## 4. 校验与收尾

```bash
python3 "$SKILL_DIR/scripts/report_check.py" <report.md> --type personal
python3 "$SKILL_DIR/scripts/report_check.py" <report.md> --type project
```

修正脚本报错/警告，最多 2 轮；无法确定就写进“待确认”。收尾只报告：周报路径/草稿、校验结果、待确认项。
