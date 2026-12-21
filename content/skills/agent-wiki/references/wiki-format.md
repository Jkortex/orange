# wiki 格式规范

## 目录结构

```
wiki/
  index.md             # 入口：项目概览、技术栈、模块地图、关键流程
  architecture.md      # 分层、数据流、关键依赖、跨模块约定
  log.md               # stamp 自动追加的更新日志
  modules/
    api.md             # 一个模块一页
    storage.md
```

页面文件名用小写连字符：`modules/user-service.md`。

## frontmatter

frontmatter 规则按页面区分：

- `index.md`：不需要 frontmatter，也不需要 `sources`
- `log.md`：由 `stamp` 自动维护，不需要 frontmatter，也不要手写
- `architecture.md` 与 `modules/*.md`：必须有 frontmatter，且必须包含 `sources`

```markdown
---
sources:
  - src/api/**/*.py
  - src/api/**/*.ts
verified: sha256:9f2c...（由 stamp 生成）
commit: 1a2b3c4（由 stamp 生成，仅作展示）
generated: 2026-11-22（由 stamp 生成）
---

# API 层

## 职责

## 关键文件

## 对外接口

## 注意事项
```

规则：

- `sources` 使用相对仓库根目录的 glob，`**` 表示任意层级
- `sources` 不能指向 `wiki/` 内的文件
- `verified` 是脚本对 sources 文件内容计算的 sha256；**不要手写或修改**
- 代码改动后运行 `stamp` 刷新证据，否则 `status` 会报告页面过期
- 未知键会原样保留，但只支持“键: 值”和“键: + - 列表”两种形式，不支持嵌套

## 内容规则

- **Point, don't inline**：关键结论用链接指向源码文件/函数，不整段复制代码
- 代码块不超过 20 行；需要展开时链接到源码路径
- 单页不超过 300 行；超出拆成子页并在父页链接
- 用中文书写，函数名、路径、命令保持原文
- 模块页之间用相对链接互相引用，例如 `[存储层](storage.md)`

## index.md 要求

- 必须存在，且链接所有 `wiki/modules/*.md`
- 建议包含：项目概览、技术栈、模块地图、关键流程、构建与测试、文档索引

## 脚本行为

| 命令 | 作用 |
|---|---|
| `init` | 创建骨架（不覆盖已有文件）+ 写入 `AGENTS.md` 指针块（标记可重复执行） |
| `status` | 按 sources 内容指纹判断页面是否过期；有 `--json`/`--quiet` |
| `validate` | 检查死链、frontmatter、sources 匹配、index 完整性、页面/代码块大小 |
| `stamp` | 重算 verified，写入 commit/generated，并在 `log.md` 追加一条记录 |

`validate` 的警告（页面过长、代码块过长）不导致失败，只有错误才返回退出码 1。
