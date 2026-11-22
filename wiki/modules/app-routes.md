---
sources:
  - src/app/**/page.tsx
  - src/app/**/layout.tsx
  - src/app/page.tsx
  - src/app/sitemap.ts
  - src/app/robots.ts
  - src/app/rss.xml/route.ts
  - src/lib/site-url.ts
  - next.config.ts
  - src/components/listing/entry-view.tsx
  - src/components/listing/pagefind-filters.tsx
verified: sha256:b63ac8c6cfd0099088750c5d588891048e3563d5771a8f8c875de2d2b6115aa1
commit: 93f8f41
generated: 2026-11-22
---

# 路由与静态导出

## 职责

`src/app/` 只做路由装配：解析 `params`、调用内容层取数、传给组件。
页面不允许自己读 `fs`、不允许运行时请求内容；所有动态路由都在构建期枚举完毕。

## 路由表

| 路由 | 文件 | 内容 |
| --- | --- | --- |
| `/` | [`src/app/page.tsx`](../../src/app/page.tsx) | 文章列表（排除专栏文章），分类侧栏 + 分页 |
| `/posts/[slug]` | [`src/app/posts/[slug]/page.tsx`](../../src/app/posts/[slug]/page.tsx) | 文章详情，复用 `EntryView` |
| `/columns` | [`src/app/columns/page.tsx`](../../src/app/columns/page.tsx) | 专栏中心：已发布 + 筹备中 |
| `/columns/[id]` | [`src/app/columns/[id]/page.tsx`](../../src/app/columns/[id]/page.tsx) | 专栏路线图、阶段与章节 |
| `/life` | [`src/app/life/page.tsx`](../../src/app/life/page.tsx) | 生活流（按日期倒序） |
| `/life/[slug]` | [`src/app/life/[slug]/page.tsx`](../../src/app/life/[slug]/page.tsx) | 生活详情，复用 `EntryView` |
| `/music` | [`src/app/music/page.tsx`](../../src/app/music/page.tsx) | 专辑网格 |
| `/music/[slug]` | [`src/app/music/[slug]/page.tsx`](../../src/app/music/[slug]/page.tsx) | 专辑详情 + 曲目列表 |
| `/skills` | [`src/app/skills/page.tsx`](../../src/app/skills/page.tsx) | 技能包列表 |
| `/skills/[slug]` | [`src/app/skills/[slug]/page.tsx`](../../src/app/skills/[slug]/page.tsx) | 技能包入口 `SKILL.md` |
| `/skills/[slug]/[...file]` | [`src/app/skills/[slug]/[...file]/page.tsx`](../../src/app/skills/[slug]/[...file]/page.tsx) | 包内单个附属文件 |
| `/systems` | [`src/app/systems/page.tsx`](../../src/app/systems/page.tsx) | 系统工程列表 |
| `/systems/[slug]` | [`src/app/systems/[slug]/page.tsx`](../../src/app/systems/[slug]/page.tsx) | 工程入口 `SYSTEM.md` |
| `/systems/[slug]/[...file]` | [`src/app/systems/[slug]/[...file]/page.tsx`](../../src/app/systems/[slug]/[...file]/page.tsx) | 工程内单个文件 |
| `/category/[name]` | [`src/app/category/[name]/page.tsx`](../../src/app/category/[name]/page.tsx) | 全类型分类聚合（排除专栏） |
| `/tags/[tag]` | [`src/app/tags/[tag]/page.tsx`](../../src/app/tags/[tag]/page.tsx) | 全类型标签聚合 |
| `/drafts` | [`src/app/drafts/page.tsx`](../../src/app/drafts/page.tsx) | dev-only 草稿索引 |
| `/drafts/[slug]` | [`src/app/drafts/[slug]/page.tsx`](../../src/app/drafts/[slug]/page.tsx) | dev-only 草稿详情 |
| `/rss.xml` | [`src/app/rss.xml/route.ts`](../../src/app/rss.xml/route.ts) | 静态 RSS Route Handler |
| `/sitemap.xml` | [`src/app/sitemap.ts`](../../src/app/sitemap.ts) | 站点地图 |
| `/robots.txt` | [`src/app/robots.ts`](../../src/app/robots.ts) | robots + sitemap 指向 |

`/posts` 本身不是页面：文章列表在根路径。专栏文章的详情仍走 `/posts/<slug>`。

## 动态路由的静态导出写法

每个动态路由都遵循同一模板：

```tsx
export const dynamicParams = false

export function generateStaticParams() {
  const entries = getCollection('music')
  if (entries.length === 0) return [{ slug: '__empty__' }]
  return entries.map(({ slug }) => ({ slug }))
}
```

- `dynamicParams = false`：未枚举的路径直接 404，不做运行时渲染
- 空集合返回 `__empty__` 哨兵：`output: 'export'` 下动态路由一个页面都产不出会构建失败；
  哨兵页读取时抛 `ContentNotFoundError`，页面转 `notFound()`，不会泄漏真实内容
- 内容不存在 / slug 非法：`readEntry` / 页面层捕获 `ContentNotFoundError` 后 `notFound()`
- `generateMetadata` 同样捕获内容不存在，返回占位标题而不是让构建失败

`/drafts` 在非 dev 环境直接 `notFound()`；`getDrafts()` 在生产也返回空，双保险。

## 列表页与详情页

### 列表

- 首页把 `getArticleEntries()` 投影成 `PostItem[]`（slug / title / ISO 日期 / category），
  内嵌给 `PostsExplorer`；分类切换是纯客户端过滤，不发请求
- `/skills`、`/systems` 同样把条目投影成轻量 props，交给各自的 Explorer
- `/life` 直接把 `getCollection('life')` 传给 `LifeStream`
- `/columns` 用 `getAllColumns()`；专栏章节数据由 `column-data.ts` 构建期合成

### 详情

- posts / life 共用 [`EntryView`](../../src/components/listing/entry-view.tsx)：
  返回链接、元信息、`PagefindFilters`、Markdown 正文、目录、相邻导航
- 详情页统一读取 pattern：
  `readEntry()` 转 404、`entryMetadata()` 生成 Metadata
- `PagefindFilters` 必须出现在每个详情页：
  posts / life 由 `EntryView` 渲染，music 在详情页渲染，skills 在 `SkillPackageView` 渲染，
  systems 在 [`systems/[slug]/layout.tsx`](../../src/app/systems/[slug]/layout.tsx) 渲染

## 页面宽度

宽度由页面自持，chrome 不继承：

| 页面 | 宽度 |
| --- | --- |
| 首页、`/skills`、`/systems`、`/columns` | `max-w-5xl` |
| 默认/生活/音乐详情 | `max-w-2xl` |
| 普通文章详情 | `max-w-3xl` |
| 双栏文章、技能包、系统工程 | `max-w-7xl` |

## SEO 与站点地址

[`src/lib/site-url.ts`](../../src/lib/site-url.ts) 统一读取 `NEXT_PUBLIC_SITE_URL`：

- 未设置时默认 `https://orange-cnc.pages.dev`
- 必须是 HTTP(S)、不能带 query/hash、末尾斜杠会去掉
- `getSiteUrl()` / `joinSiteUrl()` 供 sitemap、RSS、robots 共用

### sitemap

[`sitemap.ts`](../../src/app/sitemap.ts) 收录：

- 根路径、`/columns`、`/life`、`/music`、`/skills`、`/systems`
- 所有专栏详情
- `getAllEntries()` 的所有条目（含包入口）
- 分类、`TAGGED_TYPES` 的标签
- 技能包与系统工程的所有附属文件页

### RSS

[`rss.xml/route.ts`](../../src/app/rss.xml/route.ts)：

- 只聚合 posts + skills
- 排除专栏文章
- 描述取 `description`，否则正文前 300 字
- XML 转义 + CDATA 中的 `]]>` 拆分

### robots

[`robots.ts`](../../src/app/robots.ts) 全站 allow，并指向 `/sitemap.xml`。

## 新增内容类型 SOP

1. `content/<type>/` 放内容，写 zod schema 并注册进 `collectionSchemas`
2. 新建 `src/app/<type>/[slug]/page.tsx`，加 `generateStaticParams` + `dynamicParams = false`
3. 若需要标签页：登记到 `TAGGED_TYPES`，并补 `TypeBadge` 标签
4. 详情页复用 `readEntry` / `entryMetadata` / `EntryView`（若形态匹配）
5. 渲染 `PagefindFilters`
6. 把新路由登记进 [`sitemap.ts`](../../src/app/sitemap.ts)
7. 更新 `MANIFEST_VERSION`（清单结构变化时）并重启 dev

## 注意事项

- 不要在页面里新增 `fs` 读取；所有内容访问都走内容层
- 不要遗漏 `dynamicParams = false`，否则静态导出会出现未枚举的 404 行为差异
- 新详情页不渲染 `PagefindFilters` 会导致该类型在搜索范围里不可过滤
- `sitemap.ts` / `rss.xml` / `robots.ts` 必须设置 `dynamic = 'force-static'`
- 站点 URL 在生产必须配置；默认值只适合当前 Cloudflare Pages 部署
