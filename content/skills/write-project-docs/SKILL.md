---
title: "项目需求与技术方案写作"
date: 2026-12-21
name: "write-project-docs"
version: "1.0.0"
author: "Orange"
category: "docs"
description: "编写、改写、评审和校验需求文档（PRD/需求说明）与技术方案（设计文档/RFC）。 当用户要求写需求文档、技术方案、方案评审、接口/架构/事件设计、把讨论沉淀成文档、 检查文档完整性、补齐验收标准/需求追踪矩阵/决策记录，或反馈“阅读体验差、不够书面、补充流程”时使用。"
tags:
  - "docs"
  - "agent-skills"
---

# 项目需求文档与技术方案写作

## 硬规则

1. **没有事实依据，不写结论。** 现状与约束须有代码/文档依据；未验证内容标“待确认”。
2. **没有通过校验，不声称完成。** 写完必须运行 `doc_check.py` 并复核检查清单；先修正再汇报。
3. **没有人工批准，不产生外部动作。** 不主动 `git commit` / `git push`；不替用户拍板未确认口径。

## 1. 判定类型

| 请求 | 产物 | 读取 |
| :--- | :--- | :--- |
| 需求文档 | 需求文档（路径随项目约定） | [需求模板](/skills/write-project-docs/assets/requirements-doc-template)、[requirements-doc.md](/skills/write-project-docs/references/requirements-doc) |
| 技术方案 | 技术方案（路径随项目约定） | [技术方案模板](/skills/write-project-docs/assets/tech-design-doc-template)、[tech-design-doc.md](/skills/write-project-docs/references/tech-design-doc) |
| 两者都要 | 两份文档互相链接，共享 `R-xx` / `AC-xx` | 两套模板与规范 |
| 只评审/改写 | 修订后的原文 + 问题清单；不重写无关内容 | 先读原文与关联文档 |

`$SKILL_DIR` 指本 `SKILL.md` 所在目录，不要假设当前工作目录。

## 2. 工作流程

| 阶段 | 动作 | 产物 | 通过条件 | 失败动作 |
| :--- | :--- | :--- | :--- | :--- |
| 判定 | 判类型、读者、落点；查 `git branch --show-current`、`git worktree list`、`AGENTS.md`、既有文档 | 类型、落点、基线 | 三者明确 | 信息不足先问关键问题，或标“待确认” |
| 事实对齐 | 读相关代码/现有文档；区分已决策/未决策；选同模块示例基线 | 事实清单、待确认项 | 事实有出处，猜测已隔离 | 不猜路径/口径；缺事实标“待确认” |
| 起草 | 按模板与 reference 写；先主线后规则、先结论后细节 | 文档初稿 | 章节完整、无占位符 | 缺信息写待确认，不编造 |
| 校验 | 运行 `doc_check.py`；对照 reference 完成清单与事实复核 | 校验结果、修订稿 | 脚本 PASS 且复核通过 | 修正重跑，最多 2 轮；仍失败报告未通过项 |
| 收尾 | 汇报文件路径、校验结果、待确认项 | 交付说明 | 用户可决定下一步 | 不自动 commit/push |

只读当前需要的资料；质量反复不稳定时，读 [harness-method.md](/skills/write-project-docs/references/harness-method) 按坏味道诊断。

## 3. 写作要求

- **需求文档**：先流程后规则；需求用 `R-xx` 可验证句式（当……时，系统应……）；验收用 `AC-xx` 的 Given-When-Then 且关联 `R-xx`；指标写清分母、公式、示例。
- **技术方案**：先问题后方案；选型给候选、放弃理由与接受代价；流程覆盖正常与失败/边界；追踪矩阵覆盖需求文档全部 `R-xx` / `AC-xx`。
- **通用**：分层披露（摘要 → 流程 → 细节/附录）；对照用表、流程用图、步骤编号；用具体数字和例子替代形容词；事实与推断分开；代码定位用类名/方法名/文件路径，不写行号。

## 4. 校验与收尾

```bash
python3 "$SKILL_DIR/scripts/doc_check.py" <doc.md> --type requirements
python3 "$SKILL_DIR/scripts/doc_check.py" <doc.md> --type tech-design --requirements <requirements.md>
```

- 复核事实出处、路径、指标口径、读者分层、已确认/待确认分离。
- 新确认口径写入决策记录；未决问题写入待确认项并标确认方；同类反馈先建议改 skill / reference / 脚本，经用户确认后再改。
