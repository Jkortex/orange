# 验证分层与脚本契约

验证不是“再跑一次看看”，而是让不同角色给出可检查的结论：脚本给事实，模型给解释，人给独立确认。

## 三层验证

| 层级 | 例子 | 判定者 | 产出 |
|---|---|---|---|
| L1 确定性 | 退出码、测试通过、文件存在、grep 命中、schema/hash 比对 | 脚本 | 退出码 + 证据文件 |
| L2 半确定 | 日志差异、性能前后对比、崩溃签名聚类 | 脚本采集，模型解释 | 数据 + 解释 |
| L3 判断性 | 根因解释力、修复方案取舍、同类风险 | 模型/人 | 有依据的结论 |

优先把门禁条件降到 L1；降不下去再接受 L2/L3，并在 `verification.md` 写清判定依据。

## 脚本的三值契约

所有脚本统一：

| 退出码 | 含义 | 使用方式 |
|---|---|---|
| 0 | 验证通过（符合预期） | 可进入下一门 |
| 1 | 验证失败（不符合预期） | 回到对应门 |
| 2 | 无法执行（配置缺失、环境错误、前置未满足） | 先修工具/环境，不得当作通过 |

关键约束：

- **2 不等于 0**。命令没跑起来、marker 未配置、目录不存在，都必须报 2。
- 脚本输出证据路径；模型读取证据后再解释，不得只引用退出码。
- 脚本不决定策略，也不自动切换代码状态；状态切换由人/模型完成，脚本只测量。

## 输入配置

脚本通过环境变量读取项目差异，不硬编码命令：

| 变量 | 用途 | 示例 |
|---|---|---|
| `REPRO_CMD` | 复现命令 | `npm run repro:export-bug` |
| `EXPECT_MARKER` | 症状在输出中的标记（grep -E） | `无法写入文件` |
| `ATTEMPTS` | 运行次数 | `5` |
| `DEBUG_DIR` | 证据目录 | `.debug/20260101-csv-export` |
| `ALLOW_NONZERO_EXIT` | 是否允许 `--expect none` 出现非零退出码，默认 `0` | `1`（仅当复现命令约定用非零退出表示“无 bug”） |

首次在项目中使用时，把 `REPRO_CMD` 和 `EXPECT_MARKER` 写进 `repro-check.md`，并在 `repro.sh` 里固化同样的命令，避免只存在于对话中。

## 脚本与门禁

| 脚本 | 用途 | 通过条件 |
|---|---|---|
| `collect-env.sh` | 采集 commit、分支、系统、运行时版本 | 文件生成且非空 |
| `check-gate.sh` | 检查门禁产物字段 | 0 表示实际填写内容齐全（模板示例与检查清单不计入）；1 列出缺失项 |
| `run-repro-check.sh --expect bug` | 建立复现率 | 至少 1 次触发 |
| `run-repro-check.sh --expect none` | 修复后复测 | 0 次触发且无非零退出（除非 `ALLOW_NONZERO_EXIT=1`） |
| `verify-fix.sh check` | 校验四段验证记录 | baseline 触发、fixed 不触发、rollback 触发（均 `STATUS=pass`） |

## verify-fix 的四段验证

```bash
# 1. 修复前：确认 bug 能出现
bash "$SKILL_DIR/scripts/verify-fix.sh" baseline --outdir .debug/<id>/logs/verify

# 2. 应用修复后：确认 bug 不出现
bash "$SKILL_DIR/scripts/verify-fix.sh" fixed --outdir .debug/<id>/logs/verify

# 3. 撤销修复：确认 bug 回来（证明修复是原因）
bash "$SKILL_DIR/scripts/verify-fix.sh" rollback --outdir .debug/<id>/logs/verify

# 4. 汇总前三步结果
bash "$SKILL_DIR/scripts/verify-fix.sh" check --outdir .debug/<id>/logs/verify
```

第 3 步无法执行时（例如修复已提交、不易撤销），可以跳过，但必须在 `verification.md` 记录原因，并把第 4 步（独立验证）作为补偿；此时 `verify-fix.sh check` 需显式加 `--allow-missing-rollback`，默认缺少 rollback 结果会返回 2。rollback 结果文件存在但缺少 `STATUS`/`TRIGGERED` 字段也按无法执行（2）处理，不会被当作跳过。

## 防止假阴性

- 先用已知坏版本确认脚本报 1，再用已知好版本确认报 0；否则脚本本身未经验证。
- 复现命令本身可能失败（编译错误、路径错），这属于失败或无法执行，不是“bug 没出现”。`--expect none` 默认要求退出码为 0，避免修复后崩溃被误判通过；只有命令约定用非零退出表示“无 bug”时才设 `ALLOW_NONZERO_EXIT=1`。
- 检查证据文件规模：0 字节日志通常说明命令没真正运行。
- 对偶发 bug，记录触发率，不只记录单次结果。

## 何时不写脚本

- 一次性判断，成本高于收益。
- 判定标准还不稳定：先人工走两次，再固化。
- 动作有副作用或环境不可控：脚本只采集证据，不判定。
- 需要主观判断：根因解释力、方案取舍、用户体验。

## 模型与脚本的交接格式

每次脚本运行后，模型应记录：

```text
命令:
退出码:
证据:
解释:
下一步:
```

只写“已通过/已修复”而没有证据路径，视为未验证。
