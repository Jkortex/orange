---
title: "Debugging Harness"
date: 2026-12-21
name: "debugging-harness"
version: "1.0.0"
author: "Orange"
category: "debugging"
description: "端到端调试流程编排：从 bug 报告、复现、找入口点、追根因到修复与独立验证。当用户报告 bug、要求排查/复现/定位/修复，或遇到偶发崩溃、线上问题、回归、性能回退、跨系统故障，或说“帮我调试”“这个 bug 怎么查”“复现不了”时使用。负责判断走快速通道还是完整六门流程，并按门禁路由到复现、探查、检查、修复和团队流程。"
tags:
  - "debugging"
  - "agent-skills"
---

# Debugging Harness

把 bug 从报告带到“已验证的修复”，不要直接猜代码。
两条硬约束：**没有可观察的复现，不进入定位；没有独立验证，不算修好。**

## 目标与边界

适用：

- 已有 bug，来源可以是自己、QA、用户或线上告警
- 行为不符合预期，需要找根因或判断是否值得修

不适用：

- 新功能开发、纯代码评审、性能优化（除非先表现为回归）
- 安全事件响应、数据恢复：先按组织流程升级，再回来调试
- 已知根因的单行修复：走快速通道

## 快速通道

同时满足才走：症状明确且能一次复现；根因明显（typo、空指针、配置错、单行逻辑错）；改动局部且可回滚。

1. 用 5 行写清预期 vs 实际，排除有意行为和旧构建。
2. 复现一次。
3. 只改根因一处。
4. 再复现一次确认消失，检查副作用。
5. 第 2 或第 4 步失败，立即转入完整流程。

快速通道也要在 `.debug/<bug-id>/problem.md` 留记录。

## 双层循环

外层（任务）：

`G0 Frame → G1 Reproduce → G2 Probe → G3 Examine → G4 Fix → G5 Verify & Learn`

内层（每次实验）：

`观察 → 假设 → 预测 → 实验 → 更新`

规则：

- G1 和 G5 必须使用同一个复现判据。
- G2 与 G3 是短迭代，允许回退，不是瀑布。
- 任何一步证伪假设，回到上一门，不要硬推。
- 一次只改一个变量；每次实验写入 `hypotheses.md`。

六道门的产出、通过条件和失败动作见 [gates.md](/skills/debugging-harness/references/gates)。只读当前门和下一门，不要一次读完。
术语见 [references/glossary.md](/skills/debugging-harness/references/glossary)。

## Harness 四子系统自检

每进入一门，花 30 秒检查：

| 子系统 | 检查问题 | 缺失信号 | 动作 |
|---|---|---|---|
| 目标 | 问题陈述是否 5 行内？预期是否可判定？ | 需求模糊、范围蔓延 | 回 G0 重写 |
| 知识 | 是否读过相关代码、案例或项目模板？ | 隐性约定、上下文倾倒 | 只读当前门需要的内容 |
| 工具 | 复现判据、调试器、日志、崩溃转储是否可用？ | 环境缺失 | 先补最小工具 |
| 验证 | 通过条件能否被脚本或他人独立判定？ | 假装完成 | 写复现判据或验证脚本 |
| 状态 | 进展是否已写进 `.debug/<bug-id>/`？ | 状态污染、重复劳动 | 立即落盘 |

## 验证分层

- L1 确定性：退出码、测试通过、文件存在、grep 命中、schema/hash 比对。由脚本判定。
- L2 半确定：日志差异、性能数据、崩溃签名。脚本采集，模型解释。
- L3 判断性：根因解释力、方案取舍、同类风险。由模型或人判定。

优先把门禁的通过条件写成 L1/L2 检查；不能机器判定的才留给模型。模型不得代替脚本报告结果。详见 [verification.md](/skills/debugging-harness/references/verification)。

## 状态目录

所有产出写入 `.debug/<bug-id>/`，`bug-id` 用 `YYYYMMDD-<slug>`：

```text
.debug/<bug-id>/
├── problem.md          # G0 问题陈述
├── env.txt             # 环境快照
├── repro-check.md           # G1 复现步骤、命令、频率
├── repro.sh            # 可选：可执行复现
├── entrypoints.md      # G2 候选入口与排除清单
├── hypotheses.md       # G3 假设台账
├── root-cause.md       # G3 根因陈述
├── fix-plan.md         # G4 修复方案与回滚
├── verification.md     # G5 验证记录
└── logs/               # 运行证据
```

模板见 [problem-statement.md](/skills/debugging-harness/assets/problem-statement) 和 [debug-log.md](/skills/debugging-harness/assets/debug-log)。

在 git 仓库内运行时，`collect-env.sh` 与 `check-gate.sh` 会自动把 `.debug/` 加入 `.git/info/exclude`，避免调试证据出现在 `git status` 或被误提交。

## 脚本

`$SKILL_DIR` 指本 skill 目录，安装后通常为 `~/.trae/skills/debugging-harness`。

```bash
bash "$SKILL_DIR/scripts/collect-env.sh" --out .debug/<id>/env.txt
bash "$SKILL_DIR/scripts/check-gate.sh" G1 .debug/<id>
REPRO_CMD='...' EXPECT_MARKER='...' bash "$SKILL_DIR/scripts/run-repro-check.sh" --expect bug --attempts 5 --outdir .debug/<id>/logs/repro-check
REPRO_CMD='...' EXPECT_MARKER='...' bash "$SKILL_DIR/scripts/verify-fix.sh" baseline|fixed|rollback|check --outdir .debug/<id>/logs/verify
```

退出码统一为 `0 通过 / 1 失败 / 2 无法执行`。脚本只给事实和证据路径，结果解释由模型完成。

## 路由

| 当前状态 | 下一步 |
|---|---|
| 不确定是否 bug，或报告信息缺失 | 读 [gates.md](/skills/debugging-harness/references/gates) G0，补 `problem.md` |
| 不能稳定复现 | 读 [../debug-reproduce/SKILL.md](/skills/debug-reproduce)；未安装则按 G1 和 `run-repro-check.sh` 执行 |
| 能复现，但不知道从哪查 | 读 [../debug-probe/SKILL.md](/skills/debug-probe)；未安装则读 [gates.md](/skills/debugging-harness/references/gates) G2 |
| 已有入口点，要证明因果 | 读 [../debug-examine/SKILL.md](/skills/debug-examine)；未安装则按 G3 假设台账执行 |
| 已找到根因，要选修复方案 | 读 [../debug-fix/SKILL.md](/skills/debug-fix)；未安装则读 G4/G5 |
| 团队分派、独立验证、复盘 | 读 [../debug-triage/SKILL.md](/skills/debug-triage)；未安装则先按 G5 执行 |
| 偶发、崩溃、回归、第三方、数据错误 | 先读 [scenarios.md](/skills/debugging-harness/references/scenarios) 定位场景，再进入对应门 |

阶段 skill 未安装时，入口必须自包含：以 `gates.md` 和本文件为准，不要停下等安装。

## 停止与交接

- 修好：原复现判据不再触发，独立验证通过，副作用已查，回归测试已加。
- 不能复现：交回 QA/报告者，附已尝试条件和环境差异；不要标记为已修复。
- 修不了：按修复经济学选择绕过、重写、移除或接受；登记技术债和后续任务。
- 交接：写一页摘要，包含症状、复现判据、已排除项、当前假设、证据路径。

## 记录

每个门禁结束，更新 `.debug/<bug-id>/` 对应文件，并在 `verification.md` 追加一行时间线。不要只把结论留在对话里。
