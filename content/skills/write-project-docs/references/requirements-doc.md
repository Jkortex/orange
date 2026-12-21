# 需求文档规范与检查清单

> 写需求文档时读取；写技术方案时改读 [tech-design-doc.md](/skills/write-project-docs/references/tech-design-doc)。

## 1. 推荐结构

1. **文档信息与关联文档**：面向对象、状态、版本、更新日期、关联技术方案链接。
2. **需求摘要**：背景与问题、核心口径（3–5 条边界）、成功指标、范围边界（本期不做）。
3. **主线流程**：一个具体用户故事 + 一张 Mermaid 流程图，串起主链路。
4. **核心概念与口径**：术语表、分层口径、参数分类（如安全距离 vs 业务参数）。
5. **需求清单**：`R-01`…，每条用可验证的 EARS 句式。
6. **场景速查**：情况 → 系统记录/行为 → 统计/处理 → 对应需求编号。
7. **指标计算**：分母、公式、计算示例、差异判定规则。
8. **验收标准**：`AC-01`…，Given-When-Then 表格，必须引用对应 `R-xx`。
9. **决策记录与待确认项**：`D-01`… 已确认决策、口径答疑、待确认项（含确认方）。

## 2. 写作规则

### 先流程，后规则

- 开头用 6–10 步用户故事讲顺流程，再抽规则；规则用编号和表格承载，不散落在段落里。
- 关键异常/边界（取消、失败、强制关闭、重复操作、删除）在场景速查表中一次讲清。

### 需求条目用 EARS 风格

每条需求只描述一个可验证行为：

- 事件驱动：**当**〔触发条件〕**时，系统应**〔响应〕。
- 状态驱动：**当**〔状态〕**时，系统应**〔行为〕。
- 禁止/边界：**当**〔操作〕**时，系统不应**〔禁止行为〕。
- 避免“尽量、快速、友好、支持”等不可测试措辞；无法量化就列为待确认项。

例：`R-01 当用户生成航线成功且 KMZ 文件成功落盘时，系统应记录一条“最终确认”，并关联最近一次已应用的算法规划结果（如有）。`

### 验收标准用 Given-When-Then

- 每条验收标准一个场景，编号 `AC-xx`；写清 `Given`（前提）、`When`（动作）、`Then`（预期），并关联 `R-xx`。
- 覆盖主路径与关键异常/边界路径，不重复需求条目原文。

例：`Given 已成功预测并应用算法结果，When 修改航点后生成成功，Then 最终确认仍判定存在航点介入（即使中间人工编辑事件丢失）`（对应 `R-06`、`R-11`）。

### 指标口径

- 先定义分母（哪些样本算数）与排除项，再定义各层分子；明确“什么算有差异”。
- 给具体数字示例，说明多层指标可同时命中、不能直接相加。

### 读者分层

- 产品/算法读者：第 1–5 节能读懂业务口径，不出现 DDL、字段类型、接口路径。
- 算法读者：明确数据可获取范围、保留时长、算法输入与业务参数的划分。
- 测试读者：场景速查表 + `AC-xx` 可直接转测试清单。
- 研发实现细节放技术方案，需求文档只留链接。

## 3. 完成前检查清单

- [ ] 第一节能看出结论、范围边界和成功指标
- [ ] 有具体故事或流程图解释主线
- [ ] 术语只有一种叫法，且与关联技术方案一致
- [ ] 每条需求有 `R-xx`，语句可验证，无模糊形容词
- [ ] 每条 `AC-xx` 使用 Given-When-Then 并关联 `R-xx`
- [ ] 每条 `R-xx` 至少被一条 `AC-xx` 覆盖
- [ ] 指标有分母、公式、数字示例
- [ ] 已确认决策和待确认问题分开
- [ ] 每条需求与决策可追溯到原始材料、代码或已确认口径；推断内容标为待确认
- [ ] 已替换全部 `{{...}}` 占位符
- [ ] 运行 `python3 "$SKILL_DIR/scripts/doc_check.py" <doc> --type requirements` 通过

## 4. 社区规范与示例（可选引用）

- [ISO/IEC/IEEE 29148:2018](https://www.iso.org/es/contents/data/standard/07/20/72089.html)：需求工程标准（完整、无歧义、可验证、可追踪）
- [IEEE 830-1998](https://ieeexplore.ieee.org/document/720574)：SRS 推荐实践（已被 29148 取代）
- [IEEE Computer Society: SRS](https://www.computer.org/resources/software-requirements-specifications)：常见 SRS 章节列表
- [EARS](https://alistairmavin.com/ears/)：需求句式
- [INVEST 用户故事](https://business.adobe.com/au/blog/basics/user-stories-overview)：Independent / Negotiable / Valuable / Estimable / Small / Testable
- [Given-When-Then](https://dl.acm.org/doi/fullHtml/10.1145/3555228.3555230)：验收标准三段结构
- [Atlassian Product Requirements blueprint](https://confluence.atlassian.com/doc/product-requirements-blueprint-329975392.html)：精简 PRD 结构
- [Amazon PR/FAQ](https://www.workingbackwards.com/resources/working-backwards-pr-faq)：从用户价值倒推需求

## 5. 常见反模式

| 反模式 | 修正 |
| :--- | :--- |
| 第一页直接贴字段表 | 先写问题、范围、流程和核心口径 |
| 需求句子混入多个行为 | 拆成多条 `R-xx`，一条一个可验证行为 |
| 把“待确认”写成确定口径 | 移入待确认项并标明确认方 |
| 场景只写正常流程 | 补齐取消、失败、重复操作、强制关闭、删除等边界 |
| 指标只给公式没有分母 | 先定义分母和排除项，再给示例 |
