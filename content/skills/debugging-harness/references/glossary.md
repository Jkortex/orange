# 术语表

- **Harness**：入口 skill / 流程编排（`debugging-harness`），负责在阶段和门禁之间路由。
- **Gate / G0–G5**：阶段门禁编号：G0 Frame（框定问题）、G1 Reproduce（复现）、G2 Probe（找入口与排除）、G3 Examine（根因）、G4 Fix（修复方案）、G5 Verify & Learn（验证与复盘）。
- **复现判据（repro check）**：能按需重复观察症状的判定依据，包含可执行的步骤或命令、预期症状和观察方式；记录在 `repro-check.md`，用 `run-repro-check.sh` 统计触发率。
- **baseline / fixed / rollback / independent**：四段验证：修复前触发、修复后不触发、撤销后再次触发、独立复验。
- **L1 / L2 / L3**：确定性检查（退出码、测试、grep）/ 半确定检查（日志、性能）/ 判断性结论（根因解释、方案取舍）。
- **P1–P11**：`principles.md` 中的原则编号，不是优先级。
- **PSO**：Vulkan 管线状态对象（Pipeline State Object），出现在 `fix-options.md` 的示例中。
- **RNG**：随机数生成器（Random Number Generator）。
- **FIXME / TODO**：代码中的待办标记；临时方案需关联 bug 号、负责人和移除条件。
- **H1 / H2**：`hypotheses.md` 中的假设编号。
