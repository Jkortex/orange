---
sources:
  - src/components/listing/entry-view.tsx
  - src/components/listing/detail-header.tsx
  - src/components/listing/photo-gallery.tsx
  - src/components/reading/*.tsx
  - src/lib/ai-explain.ts
  - src/lib/gemini-explain.ts
  - src/lib/content-font-size.ts
  - src/lib/floating-stack.ts
  - src/lib/scroll.ts
  - src/lib/toc.ts
  - src/lib/mermaid-viewbox.ts
verified: sha256:dcc84ba50d28fdaef8185929696b475beeb86c3d4a80d994805e86f128d948d7
commit: 93f8f41
generated: 2026-11-22
---

# 阅读体验

## 详情页主流程

posts 与 life 共用 [`EntryView`](../../src/components/listing/entry-view.tsx)：

1. 路由调用 `readEntry()`（404 转换）与 `entryMetadata()`（Metadata）
2. `EntryView` 判断集合、专栏、是否分栏
3. 渲染 `PagefindFilters`（草稿除外）
4. `DetailHeader`：返回链接、标题、日期、阅读时长、地点/天气、标签
5. 正文 `MarkdownRenderer`
6. 长文目录（窄屏折叠块 + 浮动抽屉）
7. 相册（life 的 `photos`）、相邻导航、阅读控件

`EntryView` 支持 `draft` 模式：显示「草稿」标识、跳过 `PagefindFilters`、相邻导航留空。
默认返回目标：专栏文章回专栏页，life 回 `/life`，posts 回 `/`；`BackButton` 会优先使用站内来源。

## 双栏阅读

正文里写 `<!-- split -->` 或 `<!-- split:original -->` 即切换为双栏：

- 标记前的正文进左栏，标记后进右栏
- `split:original` 与 `split` 目前都按同一标记处理（见 `SPLIT_MARKER`）
- [`SplitReader`](../../src/components/reading/split-reader.tsx) 提供：
  - 视图模式 `split` / `left` / `right`
  - 可拖拽分割比例（10%–90%）
  - 宽屏模式、流式高度、独立滚动
  - 偏好持久化在 `localStorage['split-reader-prefs']`
- 分栏文章不渲染顶部 `ReadingProgress`：滚动发生在左右栏内部，页面进度条会一直停在 0

## 目录

- [`toc.ts`](../../src/lib/toc.ts) 提取 h2/h3；标题数 ≥ `TOC_MIN_HEADINGS`（3）才算长文
- 窄屏/笔记本（`< xl`）在正文前渲染折叠目录
- 所有屏幕另有右下角浮动胶囊 [`MobileTocDrawer`](../../src/components/reading/mobile-toc-drawer.tsx)
- 锚点 id 由 `rehype-heading-ids` 生成，slug 规则与 `extractToc` 完全一致
- 点击目录用 [`scrollToHeading()`](../../src/lib/scroll.ts)：平滑滚动 + 更新 hash，找不到目标时返回 `false`
- 目录组件会监听滚动高亮当前章节（jsdom 里需要 stub `scrollIntoView`）

## 字号与 Zen 模式

[`ReadingControls`](../../src/components/reading/reading-controls.tsx) 是右上角浮动胶囊：

- **正文字号**：`sm` / `base` / `lg` / `xl` 四档
  - 写 `document.documentElement.dataset.fontSize`
  - 持久化到 `localStorage['content-font-size']`
  - 广播 `orange:content-font-size-change`
  - `globals.css` 用 `--content-font-size` 驱动 `.prose`
- **Zen 全屏**：优先 `requestFullscreen()`，失败时退化为 `html.zen` 类
  - `html.zen` 隐藏 header / footer / 播放条 / 浮动按钮，正文铺满视口
  - `fullscreenchange` 是状态事实源，Esc 退出也能同步
  - `.zen-toggle` 与 `.reading-controls` 在 Zen 下保持可见

## 阅读进度

[`ReadingProgress`](../../src/components/reading/reading-progress.tsx) 是顶部 3px 进度条：

- `requestAnimationFrame` 节流，滚动事件 passive
- `role="progressbar"`，带 `aria-valuenow`
- 进度为 0 时不渲染

## 媒体与代码

| 组件 | 行为 |
| --- | --- |
| [`MediaZoom`](../../src/components/reading/media-zoom.tsx) | 正文图片/图表点击或回车放大；Escape / 点击遮罩关闭 |
| [`PhotoGallery`](../../src/components/listing/photo-gallery.tsx) | life `photos` 网格；与 `image-lightbox` 配合 |
| [`VideoPlayer`](../../src/components/reading/video-player.tsx) | `:::video` 产出的视频播放器 |
| [`CodeBlock`](../../src/components/reading/code-block.tsx) | 代码块外壳、语言标签、复制、折行 |
| [`CodeDemo`](../../src/components/reading/code-demo.tsx) | `:::demo` 的 HTML/CSS/JS 实时预览（沙箱 iframe） |
| [`MermaidDiagram`](../../src/components/reading/mermaid-diagram.tsx) | 构建期 SVG；`mermaid-viewbox.ts` 负责量取/校正 viewBox |
| [`SystemFlow`](../../src/components/reading/system-flow.tsx) | `@xyflow/react` 交互拓扑图，支持步骤高亮 |
| [`HeadingWithAnchor`](../../src/components/reading/heading-anchor.tsx) | 标题锚点链接 |
| [`EnDisclosure`](../../src/components/reading/en-disclosure.tsx) | `:::en` 英文折叠 |

媒体放大组件在移动端是点击打开、桌面端支持键盘；`MediaZoom` 的标签与提示由
`markdown.tsx` 的 `img` 映射传入。

## AI 解释

[`ai-explain.ts`](../../src/lib/ai-explain.ts) 支持 DeepSeek（默认）与 Gemini：

- `buildAiExplainPrompt()` 把文章标题 + 选中的小节标题组合成结构化 Prompt
- `explainWithAi()` 先复制 Prompt 到剪贴板，再打开对应 AI 网页
- 提供商偏好存 `localStorage['ai-explain-provider']`，切换时广播
  `orange:ai-provider-change`
- [`gemini-explain.ts`](../../src/lib/gemini-explain.ts) 是向后兼容适配层，内部委托给 `ai-explain`

## 浮动控件栈

[`floating-stack.ts`](../../src/lib/floating-stack.ts) 统一右下角浮动按钮的竖向档位：

- 回到顶部（滚动 300px 出现）、移动端目录、分类筛选共用同一条基准轴
- 两级让位：播放条出现抬一层；回到顶部出现再抬一层
- 新增常驻浮动按钮必须用 `useFloatingStackOffset()`，不要硬编码 `bottom-*`
- 左下角草稿入口有独立的 `draftStackOffset()`，避开 Next.js 开发徽标

## 注意事项

- 正文只读，不在客户端请求内容；阅读偏好可以存 localStorage
- `PagefindFilters` 在草稿模式必须跳过，否则开发草稿会进入搜索索引
- 分栏文章不要显示页面级进度条；滚动容器在栏内
- 滚动/锚点逻辑统一走 `scroll.ts`，不要各组件自己 `scrollIntoView`
- 复杂浮层（目录抽屉、灯箱、视频）优先复用 `src/components/ui/` 的 Radix vendor
