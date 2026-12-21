---
title: "修复（G4 + G5）"
date: 2026-12-21
name: "debug-fix"
version: "1.0.0"
author: "Orange"
category: "debugging"
description: "已找到根因后，选择并验证修复方案：根因修复、revert、workaround、重写、下线功能、宣布为特性或接受；修复后做四段验证、副作用检查、回归测试和同类排查。当用户问“怎么修”“能不能先绕过”“修复怎么验证”“要不要回滚”“同类问题还有没有”时使用。"
tags:
  - "debugging"
  - "agent-skills"
---

# 修复（G4 + G5）

目标：用最小、可回滚的干预消除根因，并用证据证明它真的好了。

## 边界

负责：

- 选择修复策略，写修复计划
- 实现根因修复或临时方案
- 四段验证、副作用检查、回归测试
- 搜索同类问题，记录经验

不负责：

- 复现（G1）、找入口（G2）、根因分析（G3）
- 团队分派与独立验证流程（`debug-triage`）

## 协议

1. **引用根因**：修复计划必须基于 `root-cause.md`，不能边猜边改。
2. **列全选项**：根因修复、revert 引入变更、workaround、重写、移除功能、宣布为特性、接受。按时间压力、控制范围、改动规模、专业能力、技术限制评估。
3. **先选根因修复**：如果时间允许且可控，直接消除根因；否则先绕过，登记技术债并安排后续。
4. **质量取舍**：目标是同时满足最小、完整、永久、清晰、已测试、及时；做不到时，明确记录牺牲了哪一项。
5. **只修一个 bug**：提交只包含该 bug 的必要改动；改原始源，不改中间产物。
6. **保证可回滚**：改动集中、可撤销；临时方案加 `FIXME`、bug 号、负责人和到期条件。
7. **四段验证**：baseline（修复前 bug 出现）→ fixed（修复后不出现）→ rollback（撤销后回来）→ independent（报告者/QA 复验）。
8. **副作用与回归**：检查相关功能、边界、持久化数据；把复现判据转成自动化测试。
9. **同类排查**：搜索相同代码模式、相同依赖、相同 API 用法；批量修改要逐点验证。
10. **记录与分享**：commit message 写根因、症状、方案、bug 号；更新 bug 单；团队分享。

选项细节见 [fix-options.md](/skills/debug-fix/references/fix-options)；临时方案见 [workaround.md](/skills/debug-fix/references/workaround)。

## 完成标准

- `fix-plan.md` 包含根因、选项、选择理由、回滚、副作用清单。
- `verification.md` 包含四段验证结果和证据路径。
- 原复现判据不再触发；独立验证通过。
- 回归测试已添加；同类问题已查并记录。
- 临时方案已登记技术债和后续任务。

## 脚本

```bash
REPRO_CMD='...' EXPECT_MARKER='...' bash "$HARNESS/scripts/verify-fix.sh" baseline --outdir .debug/<id>/logs/verify
REPRO_CMD='...' EXPECT_MARKER='...' bash "$HARNESS/scripts/verify-fix.sh" fixed --outdir .debug/<id>/logs/verify
REPRO_CMD='...' EXPECT_MARKER='...' bash "$HARNESS/scripts/verify-fix.sh" rollback --outdir .debug/<id>/logs/verify
REPRO_CMD='...' EXPECT_MARKER='...' bash "$HARNESS/scripts/verify-fix.sh" check --outdir .debug/<id>/logs/verify
bash "$HARNESS/scripts/check-gate.sh" G4 .debug/<id>
bash "$HARNESS/scripts/check-gate.sh" G5 .debug/<id>
```

`$HARNESS` 指入口 skill 目录，通常为 `~/.trae/skills/debugging-harness`。
第 3 步无法执行时，记录原因，并用独立验证补偿；此时 `verify-fix.sh check` 需加 `--allow-missing-rollback`，否则会以退出码 2 拒绝缺少 rollback 结果。

## 状态

- `fix-plan.md`，模板见 [fix-plan.md](/skills/debug-fix/assets/fix-plan)
- `verification.md`
- `logs/verify/`

## 路由

| 结果 | 下一步 |
|---|---|
| 根因修复已验证 | `debug-triage` 做分享、防回归和流程改进 |
| 只能临时绕过 | 写技术债，继续找根因；不要停在绕过 |
| 修复引入新问题 | 回到 G3，确认根因或回滚 |
| 多原因 | 拆成独立 bug，一次修一个 |
| 同类问题很多 | 先完成本例验证，再做批量排查与代码评审 |

## 常见坏味道

- 绕过悄悄变成永久方案。
- 不可回滚的大改。
- 修一个 bug 顺手重构一片。
- 改完就关单，只跑新测试。
- 修复者自己验证自己。
- 整段回滚，把改进也撤掉。
- 临时方案没有负责人和到期条件。
