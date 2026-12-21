# Orange Wiki

> 由 agent-wiki 维护：入口从这里开始，模块细节见 `modules/`。
> 修改源码后，涉及架构或模块行为时运行 `/agent-wiki update` 同步受影响页面。

## 项目概览

Orange 是一个中文个人博客：技术文章、专栏、生活随笔、音乐专辑、技能包与完整系统工程。
整站**纯静态导出**（Next.js `output: 'export'`），没有后端、没有运行时内容接口；Markdown
在构建期读盘、校验、渲染，搜索索引也由构建期 Pagefind 生成。产物在 `out/`，可直接部署到
任意静态托管（仓库带 `wrangler.json`）。

核心能力：

- 文章 / 专栏 / 生活 / 音乐 / 技能 / 工程六类内容，详情页全部静态预渲染
- 专栏文章与普通文章分流，专栏页按阶段展示章节路线
- 系统工程与技能包都是「一个文件一个静态页」，可深链、可被 Pagefind 逐页检索
- 全局播放器：切页面不中断，队列与音频实例由布局层单例持有
- 主题（default / catppuccin）× 深浅色双轴切换，纯客户端、首帧不闪
- Pagefind 全文搜索，类型 / 分类过滤条件下推到索引

## 技术栈

| 层 | 技术 |
| --- | --- |
| 框架 | Next.js 16 App Router、React 19、TypeScript 7（strict） |
| 样式 | Tailwind CSS 4、`@tailwindcss/typography`、语义 token + `theme.css` |
| 内容 | Markdown + gray-matter、zod 4（frontmatter 唯一事实源） |
| 渲染 | react-markdown 10、remark（GFM / math / directive / CJK）、rehype、Shiki 4 双主题 |
| 图表/公式 | beautiful-mermaid（构建期 SVG）、KaTeX、`@xyflow/react`（system-flow） |
| 搜索 | Pagefind 1.5（postbuild 写 `out/pagefind/`） |
| 交互组件 | Radix UI（dialog / dropdown-menu / slider / sheet 的 shadcn vendor） |
| 测试 | Vitest 5、Testing Library、jsdom（按文件启用） |
| 包管理 | pnpm；脚本用 `node --experimental-strip-types` 或 `tsx` |

## 模块地图

| 模块 | 说明 |
| --- | --- |
| [内容层与构建清单](modules/content-pipeline.md) | 内容读取、zod schema、manifest、分类/标签/相邻、专栏合成 |
| [路由与静态导出](modules/app-routes.md) | `src/app/` 各路由、`generateStaticParams`、sitemap / RSS / robots |
| [Markdown 渲染管线](modules/markdown-pipeline.md) | remark / rehype 插件顺序、自定义块、Shiki、TOC 锚点 |
| [全局外壳与搜索](modules/chrome-shell.md) | header / footer / 主题 / 搜索 / 返回顶部 / 热键帮助 |
| [阅读体验](modules/reading-experience.md) | `EntryView`、双栏阅读、目录、媒体放大、字号与 Zen 模式 |
| [播放器与音乐](modules/player-music.md) | `PlayerProvider` 单例音频、专辑队列、播放条 |
| [工程与技能浏览](modules/systems-skills-explorer.md) | 包目录、文件路由、文件树、构建期源码 zip、代码高亮 |
| [测试与脚本工具](modules/testing-tooling.md) | Vitest 约定、测试桩、构建脚本、导出审计、md-serve |

## 内容类型速查

| 类型 | 源位置 | 路由 | schema |
| --- | --- | --- | --- |
| posts | `content/posts/*.md` | `/` 列表、`/posts/<slug>` 详情 | `postSchema`（含可选 `column`） |
| life | `content/life/*.md` | `/life`、`/life/<slug>` | `lifeSchema`（`location` / `weather` / `photos`） |
| music | `content/music/*.md` | `/music`、`/music/<slug>` | `musicSchema`（`artist` / `tracks` / `cover`） |
| skills | `content/skills/<slug>/SKILL.md` + 附属文件 | `/skills`、`/skills/<slug>`、`/skills/<slug>/<path>` | `skillSchema` |
| systems | `content/systems/<slug>/SYSTEM.md` + 代码/配置 | `/systems`、`/systems/<slug>`、`/systems/<slug>/<path>` | `systemSchema` |
| drafts | `content/drafts/*.md` | 仅 dev：`/drafts`、`/drafts/<slug>` | 复用 `postSchema`，不属于正式集合 |

专栏不是独立集合：文章 frontmatter 写 `column: <id>` 即归入专栏，专栏元信息在
[`src/lib/column-data.ts`](../src/lib/column-data.ts)，章节标题/描述/日期由 frontmatter 合成。

## 关键流程

### 1. 构建

```text
prebuild: scripts/build-content.ts
  → assertColumnsConsistent()
  → buildContentManifest() 写 .generated/content-manifest.json
  → 为每个 system 包生成 public/downloads/systems/<slug>.zip
next build（output: 'export'）→ out/
postbuild: pagefind --site out → out/pagefind/
         → scripts/audit-export.ts 检查草稿泄漏
```

详见[内容层](modules/content-pipeline.md)与[路由](modules/app-routes.md)。

### 2. 页面数据

服务端组件只做三件事：解析 `params`、调用 `src/lib/content.ts` 取构建期数据、组装组件。
内容函数**同步**读 manifest（或直读 `fs`），客户端组件只接收内嵌好的轻量 props。
client 永不 `fetch` 内容。

### 3. 搜索

`SearchDialog`（Ctrl/Cmd+K 或 `/`）→ `loadPagefind()` 加载构建期索引 →
按范围把 `filters: { type }` 下推进查询 → 结果列表 / 当前页大纲。
dev 下索引不存在，返回 `null` 并显示降级提示，这是预期行为。

### 4. 播放

专辑卡/曲目列表调用 `usePlayer().playAlbum()`；`PlayerProvider` 持有唯一 `Audio`，
播放条固定在底部，无队列时不渲染。页面切换不重建音频。

### 5. 工程浏览

`/systems/<slug>` 与 `/systems/<slug>/<file...>` 共用 `layout.tsx` 外壳，切文件不重挂载；
客户端只拿 `toSystemOutline()`（树 + 文件元信息），正文按文件单独渲染，整包正文不进客户端。

## 构建与测试

```bash
pnpm dev        # 绑定 0.0.0.0；predev 重建内容清单
pnpm build      # manifest → next build → pagefind → 导出审计
pnpm test       # Vitest 全量（可加路径：pnpm test src/lib/content.test.ts）
pnpm exec tsc --noEmit   # 类型检查；仓库没有 lint/format 工具链
```

注意：

- `.generated/content-manifest.json` 有模块级缓存；**dev 运行期间改 `content/` 不生效**，需重启
- manifest 结构变化必须把 [`MANIFEST_VERSION`](../src/lib/content.ts) +1，否则旧清单直接报错
- `NEXT_PUBLIC_SITE_URL` 供 sitemap / RSS / robots 使用；未设置时默认
  `https://orange-cnc.pages.dev`（见 [`src/lib/site-url.ts`](../src/lib/site-url.ts)）
- Pagefind 索引只在 `pnpm build` 后存在；`out/pagefind/` 是构建产物，不提交
- 生产构建必须设置正确的站点 URL；本地预览可用 `pnpm preview`

## 文档索引

- [架构说明](architecture.md)
- [更新日志](log.md)
- [仓库协作约定](../AGENTS.md)
