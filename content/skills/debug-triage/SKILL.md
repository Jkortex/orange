---
title: "团队流转"
date: 2026-12-21
name: "debug-triage"
version: "1.0.0"
author: "Orange"
category: "debugging"
description: "团队层面的 bug 流程：写结构化 bug 报告、分派单一负责人、独立验证、复盘根因如何进入项目、添加防回归措施和分享经验。当用户需要 bug 报告模板、设计 QA/开发协作流程、做 bug 复盘、防止同类问题再发生，或问“这个 bug 该谁修/怎么验证/怎么防再犯”时使用。"
tags:
  - "debugging"
  - "agent-skills"
---

# 团队流转

目标：让 bug 从报告到关闭都有责任人、证据和防回归措施，而不是靠记忆和口头同步。

## 边界

负责：

- 收报告、补字段、判优先级
- 分派单一负责人
- 独立验证与关闭
- 复盘、防回归、分享

不负责：

- 具体复现/定位/修复（由 `debug-reproduce`、`debug-probe`、`debug-examine`、`debug-fix` 完成）

## 协议

1. **收报告**：按模板收集症状、预期、步骤、频率、严重度、平台/版本、已尝试、历史、附件、联系人。必填项按 bug 类型裁剪。
2. **入 tracker**：所有 bug 走同一个工具；中英文、聊天记录里的结论回到单里。
3. **判优先级**：严重度不等于优先级；考虑用户影响、阻塞范围、持续时间、绕过难度。
4. **单一负责人**：一个 bug 只指派一个人；避免多人重复或无人负责。
5. **按流程修**：负责人走 G0–G5；提交只含该 bug 的必要改动。
6. **独立验证**：标记 resolved 后交回原报告者或 QA，在同类环境复验；修复者不能自己关闭。
7. **结果状态**：fixed、unable to reproduce、won't fix；每种都要写依据，相似 bug 重开旧单。
8. **复盘**：根因怎么进来的？是知识不足还是疏忽？对应补教育、流程、规范、断言、测试或 CI。
9. **防回归**：把复现判据转成自动化测试；搜索同类问题；更新代码规范/资产规范。
10. **分享**：commit message、bug 单、团队会议、文档；把调查记录归档到可搜索的位置。

报告模板见 [bug-report.md](/skills/debug-triage/assets/bug-report)；流程细节见 [team-process.md](/skills/debug-triage/references/team-process)。

## 完成标准

- bug 单包含足够复现和验证的信息。
- 只有一个负责人，且状态与证据同步。
- 修复由非修复者独立验证。
- 已添加回归测试或明确的替代监控。
- 复盘结论落到具体改进项，有负责人。

## 脚本

团队流程没有统一脚本；门禁产物仍可用：

```bash
bash "$HARNESS/scripts/check-gate.sh" G0 .debug/<id>
bash "$HARNESS/scripts/check-gate.sh" G5 .debug/<id>
```

`$HARNESS` 指入口 skill 目录，通常为 `~/.trae/skills/debugging-harness`。

## 状态

- bug tracker 单
- `.debug/<bug-id>/` 调查记录
- 回归测试/监控
- 技术债清单

## 路由

| 情况 | 下一步 |
|---|---|
| 报告信息不足 | 回报告者补 G0 字段 |
| 需要开发排查 | 入口 `debugging-harness` |
| 修复完成待验证 | 本 skill 的独立验证 |
| 反复出现的同类 bug | 复盘 + 防回归 + 可能重构 |
| 无法复现 | 退回 QA/报告者，附已尝试条件 |

## 常见坏味道

- 多人共管，或指派后无人跟进。
- 修复者自己关闭 bug。
- 只修单点，不找同类。
- 复盘变成追责。
- 报告只有一句“XX 不好用”。
- 把聊天里的结论当作已记录。
- 修复后不加测试，等下次再犯。
