---
sources:
  - src/lib/system-routes.ts
  - src/lib/skill-routes.ts
  - src/lib/content.ts
  - src/lib/highlight.ts
  - src/lib/scroll.ts
  - src/lib/fuzzy-match.ts
  - src/components/listing/system-*.tsx
  - src/components/listing/skill-*.tsx
  - src/components/listing/systems-explorer.tsx
  - src/components/listing/skills-explorer.tsx
  - src/app/systems/**/*.tsx
  - src/app/skills/**/*.tsx
  - scripts/build-content.ts
verified: sha256:188e11cbced1acc7d8aa0f00fab7292ac47bf070286bf2e5f56a2fd73df153fa
commit: 93f8f41
generated: 2026-11-22
---

# 工程与技能浏览

## 核心设计：一个文件一个静态页

技能包与系统工程都不是「把整包塞进一个页面再用客户端隐藏」：

- 每个文件都有独立 URL，可深链、可分享
- 每页只编译当前文件，heading id 天然不重复
- 每个文件的正文都进入静态 HTML，Pagefind 可以逐页检索
- 客户端不需要整包正文，切文件不会重下数十万字

## 路由映射

### skills

入口 `SKILL.md` → `/skills/<slug>`；附属文件**去掉最后一段扩展名**：

```text
SKILL.md                    → /skills/<slug>
references/pitfalls.md      → /skills/<slug>/references/pitfalls
templates/checklist.md      → /skills/<slug>/templates/checklist
scripts/run.sh              → /skills/<slug>/scripts/run
```

去扩展名是为了静态导出后是 `pitfalls.html` 而不是 `pitfalls.md.html`。
代价是 `notes.md` 与 `notes.txt` 会撞到同一路由，因此
[`assertSkillFileRoutes()`](../../src/lib/skill-routes.ts) 在构建期检查并直接失败。

规则与碰撞检测在 [`skill-routes.ts`](../../src/lib/skill-routes.ts)。

### systems

入口 `SYSTEM.md` → `/systems/<slug>`；附属文件**保留完整路径与扩展名**：

```text
SYSTEM.md                 → /systems/<slug>
internal/raft/state.go    → /systems/<slug>/internal/raft/state.go
cmd/main.go               → /systems/<slug>/cmd/main.go
```

保留扩展名可以区分同名不同语言的文件（`server.c` 与 `server.h`）。

规则在 [`system-routes.ts`](../../src/lib/system-routes.ts)：

- `activeSystemPath()`：布局层从 `pathname` 反推当前文件（layout 拿不到子路由 params）
- `systemFileHref()`：包内文件 → 可分享地址
- `findSystemFileByRoute()`：路由段 → 文件，不匹配返回 `undefined` 交给页面 404
- `systemDownloadHref()`：`/downloads/systems/<slug>.zip`

## 工程外壳为什么不重挂载

[`src/app/systems/[slug]/layout.tsx`](../../src/app/systems/[slug]/layout.tsx) 在
`/systems/<slug>` 与 `/systems/<slug>/<file...>` 之间共享同一个 layout。
Next.js 同 layout 切换子页面不会重挂载，因此：

- 左侧文件树的展开状态保留
- 代码折行偏好保留
- 页面滚动位置不被路由重置（文件链接统一 `scroll={false}`）
- 进入工程的淡入动画只播一次

外壳 [`SystemShell`](../../src/components/listing/system-shell.tsx) 常驻，渲染：

- 页眉：返回、工程名、语言/架构/日期、标签、源码仓库、下载 zip
- 左栏：桌面端文件树
- 中栏：`children`（当前文件页）
- 浮层：文件快速跳转面板
- 阅读控件与阅读进度

### 客户端只拿轻量视图

布局调用 `toSystemOutline(pkg)`，只把以下内容传给客户端：

- `data`（frontmatter）
- `tree`（文件树）
- `filePaths`（移动端横滑文件栏）
- `fileCount` / `lineCount`

**绝不传 `SystemPackage.files` 的正文**。否则每次切文件都会把整包内容重新下发，
表现像整页刷新。正文由当前文件页服务端读取并渲染。

## 文件内容渲染

[`SystemPackageView`](../../src/components/listing/system-package-view.tsx)：

- 根据 `activePath` 找到当前文件；入口文件用 `pkg.body`，其余用 `file.content`
- `.md` 文件走 `MarkdownRenderer` 并提取 TOC
- 非 Markdown 文件走 [`highlightCode()`](../../src/lib/highlight.ts)：
  - 按扩展名 / 文件名推断 Shiki 语言
  - 与正文共用 `github-light` / `github-dark` 双主题
  - 超过 3000 行或 200KB 回退纯文本
  - 不可读/二进制 `content: null`，只显示路径与大小

[`SystemFilePane`](../../src/components/listing/system-file-pane.tsx) 负责：

- 移动端横滑文件栏 + 文件信息条
- 右侧当前文件 TOC 或工程指标
- 复制全文、Markdown 源码切换
- 切文件后在读者已滚过面板顶时，把面板顶对齐顶栏
  （`alignSystemPaneToTop`，返回/前进时让位给浏览器）
- 热键：
  - `Mod+P` 或 `F`：文件快速跳转
  - `E`：聚焦文件树
  - `[` / `]`：上一个 / 下一个文件
  - `Alt+Z`：切换折行

## 源码 zip

[`scripts/build-content.ts`](../../scripts/build-content.ts) 在 prebuild 为每个 system 包生成：

```text
public/downloads/systems/<slug>.zip
```

压缩包根目录是 `pkg.data.name`，包含所有 `content !== null` 的文件。
页面上的「下载源码」只是普通静态链接，不需要客户端打包或请求 API。
`public/downloads/` 是 gitignored 构建产物。

## 技能包浏览

[`SkillPackageView`](../../src/components/listing/skill-package-view.tsx) 与
[`SkillPackageExplorer`](../../src/components/listing/skill-package-explorer.tsx)
组成三栏：左侧文件导航、中间当前文件、右侧当前文件 TOC。

- 入口 `SKILL.md` 走 `/skills/<slug>`，附属文件各自成页
- 每页同样只编译当前文件
- `PagefindFilters` 由 `SkillPackageView` 渲染，带 `type="skills"` 与分类
- 技能索引 `/skills` 用 [`SkillsExplorer`](../../src/components/listing/skills-explorer.tsx)
- 工程索引 `/systems` 用 [`SystemsExplorer`](../../src/components/listing/systems-explorer.tsx)

## 测试与守卫

- `src/lib/systems.test.ts`：临时目录 fixture 覆盖包读取、文件树、outline
- `src/lib/system-routes.test.ts`：路由映射、下载地址、pathname 反推
- `src/lib/skill-routes.test.ts`：去扩展名、撞车检测、入口排除
- `src/app/systems/[slug]/[...file]/page.test.ts` 与
  `src/app/skills/[slug]/[...file]/page.test.ts`：静态参数与页面渲染
- 包目录必须存在入口文件，否则 `ContentNotFoundError` → 404
- 文件路由撞车是构建期错误，不允许静默覆盖

## 注意事项

- 不要为了「切换更快」把整包正文传给客户端；这正是 layout + outline 设计要避免的
- 文件页路由必须保持 `dynamicParams = false`，所有文件在 `generateStaticParams` 枚举
- systems 的路由保留扩展名，skills 的去扩展名，两者不要互相套用
- 新增文件类型（如二进制）时考虑 `content: null` 的展示与下载行为
- 文件树展开状态、折行偏好属于外壳状态，不要下放到每个文件页
