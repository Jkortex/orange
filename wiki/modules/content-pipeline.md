---
sources:
  - src/lib/content.ts
  - src/lib/categories.ts
  - src/lib/column-data.ts
  - src/lib/format.ts
  - scripts/build-content.ts
verified: sha256:c9e18eb8172032bda26982b48ab15a4da0f740c150e8efc014525881f0eeeca2
commit: 93f8f41
generated: 2026-11-22
---

# 内容层与构建清单

## 职责

[`src/lib/content.ts`](../../src/lib/content.ts) 是唯一直接读 `content/` 的模块（`node:fs` 红线）。
它负责：

- 用 zod 校验 frontmatter，把 Markdown 解析成 `CollectionEntry`
- 读取单文件集合与包形态集合（skills / systems）
- 聚合分类、分类分桶、标签、上一篇/下一篇
- 生成构建期清单 `.generated/content-manifest.json`
- 提供草稿（dev-only）读取
- 在读取时执行 Markdown 结构校验（代码块定界符、LaTeX 转义残骸）

[`scripts/build-content.ts`](../../scripts/build-content.ts) 在 `predev` / `prebuild` 调用它，
并把 systems 包打成源码 zip。专栏的编辑信息与合成逻辑在
[`src/lib/column-data.ts`](../../src/lib/column-data.ts)。

## 关键类型

| 类型 | 含义 |
| --- | --- |
| `CollectionType` | `posts` / `life` / `music` / `skills` / `systems` |
| `CollectionEntry<T>` | `{ collection, slug, data, body }`，跨集合聚合的基本单位 |
| `ContentManifest` | 清单根对象：collections、skills、systems、allEntries、categories、entriesByCategory、allTags、adjacent |
| `SkillPackage` / `SystemPackage` | 包目录的完整读取结果（入口正文 + 全部文件 + 树） |
| `SystemPackageOutline` | 可安全传给客户端的轻量视图：树 + 文件路径 + 计数，**不含正文** |
| `AdjacentResult` | 集合内 `prev`（更早）/ `next`（更新） |
| `CategorySummary` | `{ name, count }` |

## frontmatter schema

基础字段（所有集合共享）：

- `title: string`（必填）
- `date: Date`（`z.coerce.date()`）
- `tags: string[]`（默认空）
- `description?: string`
- `category?: string`，正则 `^[\w-]+$`，必须是英文 slug

各集合扩展：

| 集合 | 额外字段 |
| --- | --- |
| posts | `column?: string`（专栏 id，同样英文 slug） |
| life | `location?`、`weather?`、`photos: string[]` |
| music | `artist`（必填）、`year?`、`cover?`、`tracks: { title, file }[]`（至少 1 首） |
| skills | `name`（kebab-case）、`version?`、`author?` |
| systems | `name`（kebab-case）、`architecture?`、`language?`、`repoUrl?`、`version?` |

`collectionSchemas` 是集合到 schema 的映射；**schema 是 frontmatter 的唯一事实源**，
页面里不允许绕过 schema 直接读字段。

`TAGGED_TYPES` 登记拥有标签落地页的类型（当前为全部五个集合）。新增路由类型时
必须同步登记，否则 sitemap 会为它生成标签页但没有页面实现。

## 读取 API

| 函数 | 说明 |
| --- | --- |
| `getCollection(type)` | 读整个单文件集合，按日期倒序 |
| `getEntry(type, slug)` | 读单条；slug 非法或不存在抛 `ContentNotFoundError` |
| `getAllEntries()` | 全类型聚合（含 skills / systems 包条目），按日期倒序 |
| `getArticleEntries()` | posts 中排除专栏文章，供首页列表 |
| `getAdjacentEntries(type, slug)` | 集合内相邻条目 |
| `getCategories()` / `getEntriesByCategory(name)` | 全类型分类聚合 / 分类分桶（排除专栏文章） |
| `getAllTags(types)` / `getEntriesByTag(tag, types)` | 标签聚合 / 按标签取条目 |
| `getSkillPackage(slug)` / `getSkillEntries()` | 技能包读取 / 包条目化 |
| `getSystemPackage(slug)` / `getSystemEntries()` | 系统工程读取 / 包条目化 |
| `toSystemOutline(pkg)` | 包 → 客户端轻量视图 |
| `buildContentManifest()` | 构建清单（强制 `skipManifest`） |
| `getDrafts()` / `getDraft(slug)` / `isDraftsEnabled()` | dev-only 草稿 |

### manifest 优先与缓存

- 非测试调用（没有 `contentDir`）优先读 `.generated/content-manifest.json`
- 清单存在但解析失败或版本不符 → 直接抛错，提示重跑 `prebuild`
- 清单不存在 → 回退到直读 `content/`，结果写入模块级缓存
- `clearContentCache()` 清空清单与所有集合/包缓存（测试专用）
- **dev 运行中改 `content/` 不生效**：清单和缓存都在进程内，必须重启 `pnpm dev`

## 校验链

单条内容读取时依次执行：

1. 文件名必须是 `YYYY-MM-DD-<slug>.md`
2. `gray-matter` 解析 frontmatter，失败时报文件路径
3. `assertMarkdownFences()`：嵌套代码块定界符长度冲突、紧邻定界符、未闭合
4. `assertNoMangledEscapes()`：行中 TAB 或 C0 控制字符（通常是 LaTeX 反斜杠被错误解码）
5. zod `safeParse`，把所有 issue 拼成一行并指出文件

包形态还会校验入口文件是否存在：skills 缺 `SKILL.md`、systems 缺 `SYSTEM.md` 都抛
`ContentNotFoundError`，由页面转 404。

## 聚合与排序

- 所有条目按 `date` 倒序；同日按 slug、再按 collection 的码位顺序
- 排序统一用 [`compareText`](../../src/lib/format.ts)，不用 `localeCompare`
- 分类计数/分桶在 [`categories.ts`](../../src/lib/categories.ts)：
  `countByCategory()` 与 `groupByCategory()`，客户端与构建期共用
- 标签聚合的数据源是「单文件集合 + 包条目」；包形态不会走 `getCollection`
- `adjacent` 在 manifest 里以 `<type>/<slug>` 为键预计算

## 专栏

专栏文章不是独立集合：posts 的 frontmatter 写 `column: <id>` 即归属该专栏。

- `isColumnEntry()` 用 `column` 字段判定
- 首页列表、分类聚合、分类页、RSS 全部排除专栏文章
- 专栏页与 `/posts/<slug>` 直达仍然可读
- `column-data.ts` 只存编辑信息（标题、副标题、阶段、章节 slug 顺序等）；
  章节标题、描述、标签、分类、篇数、更新日期在构建期从文章 frontmatter 合成
- `assertColumnsConsistent()` 在 prebuild 执行：
  - 章节 slug 缺对应文章 → 失败
  - 专栏内文章分类不一致 → 失败
  - 文章声明的专栏不存在 / 不在该专栏目录中 → 失败
- 专栏文章的上一篇/下一篇沿专栏章节顺序，而不是全局日期序
  （`getColumnAdjacentEntries`）

## 包形态

### skills

- 只认目录，目录名即 slug；散落的 `.md` 忽略
- `SKILL.md` 是入口，frontmatter 走 `skillSchema`
- `files` 递归列出全部文件（相对路径排序）；不可读/二进制内容记为 `null`
- 页面路由映射见[工程与技能浏览](systems-skills-explorer.md)

### systems

- 只认目录，目录名即 slug；`SYSTEM.md` 是入口
- 递归列出文件，忽略 `.git`、`node_modules`、`dist`、`.next`、`target`、`vendor` 等
- 文件 ≤1MB 时读取文本并统计行数；超过则 `content: null`，只保留路径/大小
- `buildFileTree()` 生成目录优先、名称排序的树，`SYSTEM.md` 固定排在最前
- `toSystemOutline()` 移除所有正文，只保留树与文件元信息；**客户端只能收这个视图**

## 构建清单

`buildContentManifest()` 产出：

- `version`：当前为 `5`，结构变化必须 +1
- `generatedAt`
- `collections`：五个集合的条目
- `skills` / `systems`：slugs、packages、entries
- `allEntries`
- `categories` / `entriesByCategory`（已排除专栏文章）
- `allTags`：预计算三种组合（`TAGGED_TYPES`、`posts+music+skills`、`posts`）
- `adjacent`

[`scripts/build-content.ts`](../../scripts/build-content.ts) 用临时文件 + 原子 rename 写清单，
避免中断留下半截 JSON；随后把每个 system 包写成 `public/downloads/systems/<slug>.zip`。

## 注意事项

- 新增集合：加 schema 到 `collectionSchemas`、加路由、登记 `TAGGED_TYPES`、
  更新 manifest 类型与 `MANIFEST_VERSION`
- 启用集合但内容非法必须构建失败；只有目录不存在才视为「尚未启用」
- 草稿故意绕过 manifest 与模块缓存直读 `fs`：改动已有草稿刷新即可见，新增文件仍需重启
- 草稿不要注册进 `collectionSchemas` / `TAGGED_TYPES`，否则会进入 sitemap / RSS / 搜索
- `content/` 里不要写 JSX/HTML；自定义块用 remark-directive，见[渲染管线](markdown-pipeline.md)
