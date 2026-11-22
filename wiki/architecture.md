---
sources:
  - package.json
  - next.config.ts
  - src/app/layout.tsx
  - src/lib/content.ts
  - src/lib/markdown.tsx
  - src/components/player/player-provider.tsx
  - scripts/build-content.ts
  - src/styles/theme.css
  - vitest.config.mts
verified: sha256:44baeddd06c91a1fa1ef25ab47b7496ed5cee8c901463997c2fd54e6b35cd7e6
commit: 93f8f41
generated: 2026-11-22
---

# 架构说明

## 分层与职责

| 目录 | 职责 | 约束 |
| --- | --- | --- |
| `src/app/` | 路由层：解析 `params`、构建期取数、组装页面 | 只放薄路由；动态路由必须有 `generateStaticParams`；不写业务逻辑 |
| `src/components/chrome/` | 全局外壳：顶栏、导航、主题、搜索、播放条、浮层入口 | 全站常量骨架，页面只替换 `main` |
| `src/components/listing/` | 列表、详情头部、explorer、Pagefind 过滤、包浏览器 | 可复用列表逻辑收敛在 `explorer.tsx` |
| `src/components/reading/` | 正文阅读组件：目录、代码块、媒体、双栏阅读、阅读控件 | 复杂交互可用 client，但内容本身由服务端渲染 |
| `src/components/player/` | 播放器状态与专辑 UI | 只有 `PlayerProvider` 可创建 `Audio` |
| `src/components/primitives/` | 基础组件（icon button、tip、空态、TypeBadge 等） | 第二次复用后才提炼 |
| `src/components/ui/` | shadcn vendor（dialog / dropdown / sheet / slider） | 只允许改语义 token，不改行为；不要运行 shadcn CLI |
| `src/lib/` | 内容层、Markdown 管线、纯函数工具 | `node:fs` 只允许出现在 `content.ts`（构建期） |
| `src/styles/theme.css` | 全部主题变量的唯一所在地 | 组件禁止硬编码颜色 |
| `scripts/` | 构建前置、导出审计、本地 Markdown 预览 | 用 `node --experimental-strip-types` / `tsx` 运行，不进 tsconfig |
| `content/` | Markdown 内容与包形态源码 | 一个 md = 一条内容；文件名即 slug |
| `public/media/` | 图片、音频等二进制 | 内容文件只存路径引用 |

分层之间是单向依赖：`app` → `components` / `lib`，`components` → `lib`，`lib` 不反向依赖页面。
`content.ts` 被 `scripts/*.ts` 以 Node 直接加载，所以它内部用带 `.ts` 扩展名的相对导入，
不用 `@/` 别名。

## 静态导出红线

- [`next.config.ts`](../next.config.ts) 固定 `output: 'export'`，图片 `unoptimized: true`
- 不使用 Server Actions、ISR、按需图片优化、运行时 API 路由
- `node:fs` 只出现在 [`src/lib/content.ts`](../src/lib/content.ts)，且只在构建期调用
- 客户端永不请求内容；页面把构建期数据作为 props 内嵌给 client 组件
- 唯一的运行时「数据加载」是 Pagefind 索引（构建产物）与静态媒体文件
- dev 跨源访问由 `allowedDevOrigins` 控制（默认 `192.168.*.*`、`localhost`、`127.0.0.1`，
  可用 `ALLOWED_DEV_ORIGINS` 覆盖）

## 数据流

### 构建期

```text
content/ + 包目录
  → scripts/build-content.ts
      → assertColumnsConsistent()
      → buildContentManifest() → .generated/content-manifest.json
      → JSZip → public/downloads/systems/<slug>.zip
  → next build
      → 每个 route 的 generateStaticParams 枚举页面
      → 服务端组件通过 content.ts 读取条目 / 包
      → React 静态 HTML + RSC payload → out/
  → pagefind --site out → out/pagefind/
  → scripts/audit-export.ts（草稿泄漏即失败）
```

### 运行时

```text
浏览器 → 静态 HTML（无内容请求）
  ├─ 搜索：动态 import /pagefind/pagefind.js
  ├─ 音频：public/media/music/*
  └─ 主题/字号/音量/阅读偏好：localStorage + dataset/class
```

### manifest 缓存规则

[`loadManifestFromDisk()`](../src/lib/content.ts) 把清单读进模块级缓存；集合、包也有各自缓存。
后果是：**dev 运行中修改 `content/` 不会生效**，必须重启 `pnpm dev`。测试通过
`GetOptions.contentDir` 注入临时目录并调用 `clearContentCache()` 绕过。

清单存在但读取失败 / 版本不符时 fail-fast；只有清单不存在才允许回退到直读源码目录。
修改 `ContentManifest` 形状时必须把 `MANIFEST_VERSION` +1。

## 内容模型与聚合边界

- 单文件集合：`posts` / `life` / `music`，一个 `.md` 一条，文件名 `YYYY-MM-DD-<slug>.md`
- 包集合：`skills`（必须 `SKILL.md`）、`systems`（必须 `SYSTEM.md`），目录名即 slug
- slug 必须匹配 `[\w-]+`，用于阻断路径穿越
- frontmatter 的 zod schema 是唯一事实源；非法字段直接让构建失败并指出文件
- 分类由内容声明、构建期聚合；`category` 必须是英文 slug。分类（导航）与标签（检索）分离
- 专栏文章通过 `column` 字段识别，**不进**首页列表、分类聚合与 RSS；只从专栏页和
  `/posts/<slug>` 直达。`prebuild` 的 `assertColumnsConsistent()` 保证专栏目录与文章一一对应
- 标签聚合只覆盖 `TAGGED_TYPES` 注册过的类型；新路由类型必须登记，否则没有标签落地页
- 草稿不注册进 `collectionSchemas` / `TAGGED_TYPES`，生产构建完全不可见

详细的 schema、聚合函数与 manifest 字段见[内容层模块](modules/content-pipeline.md)。

## 跨模块约定

### 排序

所有跨端排序使用 [`compareText`](../src/lib/format.ts)（码位比较），不用 `localeCompare`。
静态 HTML 在构建期烤死、到浏览器再水合，ICU 排序随宿主 locale 变化会导致 hydration mismatch。

### 主题与颜色

- 两套主题 `default` / `catppuccin`，各自 light + dark 变量块，集中在
  [`src/styles/theme.css`](../src/styles/theme.css)
- 两个正交轴：主题名走 `data-theme`，深浅色走 `html.dark`
- 组件只用语义 token（`bg-background`、`text-muted-foreground`…），禁止裸色值；
  `src/styles/no-hardcoded-colors.test.ts` 是纪律守卫
- Shiki 使用 `--shiki-light` / `--shiki-dark`，由 `html.dark` 切换，无运行时重新高亮

### 布局

- 全局骨架固定：sticky header（z-40）/ `main`（flex-1）/ footer / fixed 播放条（z-50）
- 页面自持宽度：默认 `max-w-2xl`，文章详情常见 `max-w-3xl` / 双栏 `max-w-7xl`，
  文章与技能索引 `max-w-5xl`
- `--header-height` 是顶栏高度唯一来源；锚点避让与 sticky 偏移都读它
- 播放条不占文档流，底部占位由 `PlayerBarLoader` 负责

### 搜索

每个详情页都要渲染 `PagefindFilters`，把 `type` / `category` 写成
`data-pagefind-filter`；搜索时条件下推进 Pagefind，而不是前端二次筛选。
索引 URL 由 `src/lib/pagefind.ts` 动态导入；dev 无索引时返回 `null`。

### 测试

Vitest 默认 `environment: 'node'`；DOM 测试第一行写 `// @vitest-environment jsdom`。
内容层测试必须使用临时目录 fixture，不依赖真实 `content/`。共享桩：

- `src/components/test-utils/render-server.ts`：服务端组件渲染成 HTML
- `src/components/test-utils/mock-audio.ts`：音频桩
- `src/components/test-utils/stub-browser-apis.ts`：`ResizeObserver` / `matchMedia` / `getBBox`

详见[测试与脚本工具](modules/testing-tooling.md)。

## 关键依赖与外部系统

| 依赖 | 用途 | 备注 |
| --- | --- | --- |
| Next.js / React | 静态站点与 RSC 构建期渲染 | `output: 'export'` |
| react-markdown + remark/rehype | 正文渲染 | 插件顺序敏感，见[渲染管线](modules/markdown-pipeline.md) |
| Shiki | 代码高亮 | 构建期双主题变量 |
| beautiful-mermaid | Mermaid → SVG | 构建期同步生成 |
| KaTeX | 数学公式 | `rehype-katex-guard` 先做严格校验 |
| Pagefind | 全文搜索 | postbuild 生成，dev 无索引 |
| zod | frontmatter 校验 | 失败即构建失败 |
| Radix UI | 浮层交互原语 | vendor 在 `src/components/ui/` |
| @xyflow/react | system-flow 交互图 | 客户端组件 |

外部资源：字体 CSS 从 unpkg 加载（`layout.tsx` 中的 HarmonyOS Sans 样式表与 preconnect）；
KaTeX CSS 从本地包导入。没有数据库、队列或第三方内容 API。

## 失败模式与构建守卫

| 守卫 | 位置 | 触发条件 |
| --- | --- | --- |
| frontmatter schema | `content.ts` | 字段缺失/类型不符，报错并指出文件 |
| 文件名格式 | `content.ts` | 不匹配 `YYYY-MM-DD-slug.md` |
| 代码块定界符 | `assertMarkdownFences` | 嵌套代码块长度冲突、连续定界符、未闭合 |
| LaTeX 转义残骸 | `assertNoMangledEscapes` | C0 控制字符 / 行中 TAB |
| KaTeX 严格模式 | `rehype-katex-guard` | 公式中出现 `unicodeTextInMathMode` 等错误 |
| 专栏一致性 | `assertColumnsConsistent` | 缺章节、分类不一致、孤儿专栏文章 |
| 技能文件路由撞车 | `assertSkillFileRoutes` | 去扩展名后两个文件映射到同一路由 |
| 草稿泄漏 | `scripts/audit-export.ts` | `out/` 出现草稿 slug 或草稿入口标记 |

## 当前缺口

[`src/lib/markdown.tsx`](../src/lib/markdown.tsx) 映射了 `vocab` / `grammar` 指令到
`@/components/reading/reading-aid`，但该文件当前不在源码树中（HEAD 提交即如此）。
在补齐或移除该映射之前，TypeScript 与构建无法通过；详见
[Markdown 渲染管线](modules/markdown-pipeline.md)。
