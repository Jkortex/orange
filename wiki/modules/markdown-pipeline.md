---
sources:
  - src/lib/markdown.tsx
  - src/lib/remark-callouts.ts
  - src/lib/remark-mermaid.ts
  - src/lib/remark-code-demo.ts
  - src/lib/remark-video.ts
  - src/lib/remark-system-flow.ts
  - src/lib/remark-directive-fallback.ts
  - src/lib/rehype-css-vars.ts
  - src/lib/rehype-heading-ids.ts
  - src/lib/rehype-katex-guard.ts
  - src/lib/toc.ts
  - src/lib/highlight.ts
  - src/lib/system-flow-schema.ts
  - src/components/reading/code-block.tsx
  - src/components/reading/code-demo.tsx
  - src/components/reading/mermaid-diagram.tsx
  - src/components/reading/video-player.tsx
  - src/components/reading/system-flow.tsx
  - src/components/reading/media-zoom.tsx
  - src/components/reading/heading-anchor.tsx
  - src/components/reading/en-disclosure.tsx
verified: sha256:33316dacd31cfafa775eeaff8e130be13d797f95ff45062fde2aafb93c5cdbf7
commit: 93f8f41
generated: 2026-11-22
---

# Markdown 渲染管线

## 入口

所有集合的正文都由 [`MarkdownRenderer`](../../src/lib/markdown.tsx) 渲染。
它使用 `MarkdownAsync`（RSC 构建期执行），外层是 `.prose` 容器，插件顺序固定。

```tsx
<MarkdownAsync
  remarkPlugins={[remarkCjkFriendly, remarkGfm, remarkMath, remarkDirective,
    remarkCallouts, remarkMermaid, remarkCodeDemo, remarkVideo,
    remarkSystemFlow, remarkDirectiveFallback]}
  rehypePlugins={[[rehypePrettyCode, options], rehypeKatexGuard,
    rehypeKatex, rehypeKeepCssVars, rehypeHeadingIds]}
  components={components}
/>
```

## remark 插件顺序

| 插件 | 作用 | 顺序要求 |
| --- | --- | --- |
| `remark-cjk-friendly` | 修全角标点收尾的加粗/强调 | **必须在 GFM 之前** |
| `remark-gfm` | 表格、删除线、任务列表等 | 常规 |
| `remark-math` | `$...$` / `$$...$$` | 在 KaTeX 之前 |
| `remark-directive` | `:::note` 等容器指令语法 | 在自定义块插件之前 |
| `remark-callouts` | `:::note` → `<aside data-callout>`；`:::en` → `<details>` | 自定义块第一层 |
| `remark-mermaid` | ` ```mermaid ` / ` ```mmd ` → 构建期 SVG | 需在 pretty-code 之前替换节点 |
| `remark-code-demo` | `:::demo` / `:::code-demo` → `<code-demo>` | 收集子代码块 |
| `remark-video` | `:::video` → `<video>` | 解析 `src/poster/title` 行 |
| `remark-system-flow` | `:::system-flow` + JSON → 交互拓扑图 | 用 zod 校验 JSON |
| `remark-directive-fallback` | 未处理的指令还原成文本 | **必须最后** |

`remark-directive-fallback` 很关键：正文里的 `:is()`、`:where()`、`::before`
会被 remark-directive 误认成指令；没有兜底就会渲染成空节点，正文缺失且 TOC 锚点错位。

## 自定义块语法

### 提示与英文折叠

```markdown
:::note
提示内容
:::

:::en
英文原文 / 译文折叠
:::
```

### 代码演示

````markdown
:::demo
```html
<div>预览</div>
```

```css
div { color: red; }
```
:::
````

`:::demo` 收集 `html` / `css` / `js` 子代码块，转成 `<code-demo>`；子代码块仍会经过
Shiki 高亮。组件在沙箱 iframe 中渲染（`srcDoc` 自带最小样式，拿不到语义 token，
因此 `src/styles/no-hardcoded-colors.test.ts` 对它单独放行）。

### 视频

```markdown
:::video
src: /media/posts/x.mp4
poster: /media/posts/x.jpg
title: 系统演示
这里是图注
:::
```

属性写在指令正文里按 `key: value` 解析；`remark-directive` 不解析 `{...}` 属性语法。
缺少 `src` 时不认领，交给 fallback 还原为文本。

### Mermaid

````markdown
```mermaid
flowchart LR
  A --> B
```
````

`beautiful-mermaid` 在构建期同步生成 SVG，注入站点 CSS 变量（`--surface`、`--foreground`、
`--border`、`--primary`），深浅主题自动跟随，零客户端 JS。语法错误降级为普通代码块。

### system-flow

````markdown
:::system-flow
title: 下单链路

```json
{ "nodes": [], "edges": [], "steps": [] }
```
:::
````

JSON 由 [`system-flow-schema.ts`](../../src/lib/system-flow-schema.ts) 校验：
节点类型（client/gateway/service/cache/database/queue 等）、边、步骤、节点状态。
渲染成 `@xyflow/react` 交互图，支持步骤高亮。

## rehype 插件

| 插件 | 作用 |
| --- | --- |
| `rehype-pretty-code` | Shiki 双主题高亮；`defaultColor: false`，token 输出 `--shiki-light/--shiki-dark` |
| `rehype-katex-guard` | 在 KaTeX 之前用严格模式渲染每个数学节点，错误直接让构建失败 |
| `rehype-katex` | 公式 → HTML |
| `rehype-css-vars` | 把 `style` 字符串暂存到 `data-hast-style`，绕开 style-to-js 丢弃 CSS 变量 |
| `rehype-heading-ids` | 给 h2/h3 加锚点 id，复用 `toc.ts` 的 slug 规则 |

`rehype-katex` 默认对错误「永不炸」：KaTeX 抛错后会以 `strict: 'ignore'` 重渲染，
中文等不支持的字符会静默变乱码。`rehype-katex-guard` 把 `unicodeTextInMathMode`
提升为构建错误，并打印带定位的信息。

## 组件映射

[`markdown.tsx`](../../src/lib/markdown.tsx) 的 `components`：

| hast 节点 | React 组件 | 说明 |
| --- | --- | --- |
| h2 / h3 | `HeadingWithAnchor` | 标题锚点链接 |
| note | `<aside data-callout="note">` | 提示卡片，样式在 `globals.css` |
| en | `EnDisclosure` | 英文折叠 |
| vocab / grammar | `ReadingAid` | **当前缺失，见下文** |
| table | `div.overflow-x-auto > table` | 宽表横向滚动 |
| img | `MediaZoom` | 点击/回车放大 |
| pre | `CodeBlock` | 代码块外壳、复制按钮、折行 |
| code / span / mark | `makeStyled` | 还原 Shiki 内联样式 |
| code-demo / mermaid-diagram / video / system-flow | 对应阅读组件 | 指令插件产出 |

`node` 属性必须解构掉：它是 react-markdown 注入的 hast 节点，透传会把 AST 塞进 DOM。

## TOC 与锚点

[`src/lib/toc.ts`](../../src/lib/toc.ts) 是锚点规则的唯一事实源：

- `slugifyHeading()`：保留中英文与数字，空格/下划线转连字符，其余符号丢弃
- 重名标题追加 `-1`、`-2` 后缀
- `extractToc()` 只收 h2/h3，跳过围栏代码块
- `TOC_MIN_HEADINGS = 3`：达到 3 个标题才显示目录
- `rehype-heading-ids` 复用同一套函数，保证目录链接与渲染锚点一致

## Shiki 双主题

- 主题对固定为 `github-light` / `github-dark`，定义在
  [`highlight.ts`](../../src/lib/highlight.ts) 的 `SHIKI_THEMES`
- 正文与系统工程文件查看器共用同一对主题
- `defaultColor: false` 让每个 token 同时输出两套 CSS 变量；`globals.css` 的
  `html.dark` 规则切换，无客户端重新高亮
- 文件查看器按扩展名推断语言；超过 3000 行或 200KB 回退纯文本

## 内容纪律

- **内容文件不允许 JSX/HTML**；需要结构就用 directive + components 映射
- 展示包含代码块的内容时，外层定界符至少 4 个反引号；`assertMarkdownFences` 在读取期拦截
- LaTeX 反斜杠不要被二次解码；`assertNoMangledEscapes` 拦截 TAB / C0 控制字符
- 行内 `$` 会被 micromark 当作公式定界符，需要转义或换写法

## 当前缺口

`markdown.tsx` 引入了 `@/components/reading/reading-aid`，但
`src/components/reading/reading-aid.tsx` 当前不在源码树中（HEAD 提交即如此）。
`vocab` / `grammar` 指令暂时无法通过 TypeScript 检查或构建。补齐该组件或移除这两条映射后，
本页的组件表与[架构说明](../architecture.md)的「当前缺口」应同步更新。
