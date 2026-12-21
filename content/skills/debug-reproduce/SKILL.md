---
title: "复现（G1）"
date: 2026-12-21
name: "debug-reproduce"
version: "1.0.0"
author: "Orange"
category: "debugging"
description: "建立稳定、可观察的 bug 复现（复现判据）并缩短反馈回路。当用户说“复现不了”“时有时无”“怎么稳定触发”“帮我写复现脚本”，或完整调试流程进入 G1 时使用。只负责复现与取证，不负责找根因或修复。"
tags:
  - "debugging"
  - "agent-skills"
---

# 复现（G1）

目标：把“听说有 bug”变成“能按需观察 bug”。没有复现判据，不进入定位。

## 边界

负责：

- 稳定触发、记录频率、环境快照
- 缩短构建、部署、启动、跳转回路
- 自动化复现、去随机
- 无法复现时给出可交接的结论

不负责：

- 找入口点（G2，`debug-probe`）
- 根因分析（G3，`debug-examine`）
- 修复（G4，`debug-fix`）

## 协议

1. **先严格照做**：从干净环境开始，按报告步骤一次做完，包含等待、前置条件、输入数据。不要先跳步。
2. **对齐环境**：版本/commit、构建配置、系统/驱动、硬件、分辨率、后台程序、磁盘空间、账号/权限。
3. **做变体**：删步骤、换顺序、改时间间隔、换入口、换数据。一次只改一个变量，记录哪些必要。
4. **排除假 bug**：已修复、有意行为、需求差异、旧构建、stale 资产。
5. **缩短回路**：测 Build/Deploy/Startup/Jump 四段，先优化最长的一段；保留一键回到现场的方式。
6. **自动化**：按侵入性从轻到重选择：启动配置 → 外部脚本 → 源码硬编码 → 录制回放 → 函数 harness → 状态恢复。自动化必须能通知你并保留现场（日志/调试器/转储）。
7. **去随机**：固定时间、种子、线程、输入、网络；无法自动化时，把人类时序当成候选条件。
8. **固化复现判据**：写 `repro-check.md`、`env.txt`，可选 `repro.sh`，用 `run-repro-check.sh` 记录触发率。
9. **无法复现**：写清已尝试条件，交回 QA/报告者；线上问题先补日志、崩溃转储、遥测，不要猜代码。

详细配方见 [repro-playbook.md](/skills/debug-reproduce/references/repro-playbook)；自动化见 [automation.md](/skills/debug-reproduce/references/automation)。

## 完成标准

- `repro-check.md` 包含可重复执行的命令或步骤、预期症状、观察方式。
- `env.txt` 已生成。
- 触发率已知，例如 5/5 或 2/10。
- 任何加速手段后，症状仍与原始报告一致。
- 无法复现时：已尝试条件、环境差异、下一步交接对象都写清。

## 脚本

`$HARNESS` 指入口 skill 目录，安装后通常为 `~/.trae/skills/debugging-harness`。

```bash
bash "$HARNESS/scripts/collect-env.sh" --out .debug/<id>/env.txt
REPRO_CMD='...' EXPECT_MARKER='...' \
  bash "$HARNESS/scripts/run-repro-check.sh" --expect bug --attempts 5 --outdir .debug/<id>/logs/repro-check
bash "$HARNESS/scripts/check-gate.sh" G1 .debug/<id>
```

退出码：0 符合预期；1 不符合；2 无法执行。

## 状态

写入 `.debug/<bug-id>/`：

- `repro-check.md`，模板见 [repro-check.md](/skills/debug-reproduce/assets/repro-check)
- `env.txt`
- `repro.sh`（可选）
- `logs/`

## 路由

| 结果 | 下一步 |
|---|---|
| 稳定复现 | `debug-probe`（G2） |
| 偶发 | 先按“去随机”扩触发率，仍不稳定再读 [scenarios.md](/skills/debugging-harness/references/scenarios) 场景 3 |
| 线上崩溃 | 读场景 4，先补崩溃转储与符号 |
| 网络/多端 | 用 [repro-playbook.md](/skills/debug-reproduce/references/repro-playbook) 的网络配方，减少实例或录制回放 |
| 无法复现 | 交回 QA/报告者，记录条件和证据 |

## 常见坏味道

- 没有复现判据就开始读代码。
- 只复现一次就下结论。
- 为了快把 bug“优化没了”，却以为修好。
- 自动化跑了一晚，出问题后没有任何现场。
- 保存状态本身已坏，追的是另一个 bug。
