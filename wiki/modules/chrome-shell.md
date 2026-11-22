---
sources:
  - src/app/layout.tsx
  - src/app/globals.css
  - src/styles/theme.css
  - src/styles/no-hardcoded-colors.test.ts
  - src/components/chrome/*.tsx
  - src/components/chrome/search/**/*.ts
  - src/components/chrome/search/**/*.tsx
  - src/lib/pagefind.ts
  - src/lib/pagefind-excerpt.ts
  - src/lib/theme-mode.ts
  - src/lib/theme-transition.ts
verified: sha256:9dda1ca81db515f20e2532382474559da7db2cab84836362ca5f80c6ee8125d4
commit: 93f8f41
generated: 2026-11-22
---

# 全局外壳与搜索

## 骨架

[`src/app/layout.tsx`](../../src/app/layout.tsx) 固定全站骨架，页面只替换 `main`：

```text
PlayerProvider
  header（sticky top-0 z-40）
  main（flex-1、data-pagefind-body、页面自持宽度）
  footer
  PlayerBarLoader / BackToTop / HotkeyHelpModal / RouteScrollReset
  DraftFloatingButton（仅 dev）
```

- header 全宽单行，`px-4 sm:px-6`，高度来自 `--header-height`
- main 不加常驻底部内边距；播放条占位由 `PlayerBarLoader` 负责
- footer 有 iOS 安全区占位
- 页面不复制骨架，也不改 chrome 宽度

## 顶栏与导航

- 左侧品牌 `Orange`，右侧是导航、搜索、主题控件
- [`header-nav.tsx`](../../src/components/chrome/header-nav.tsx) 的 `defaultNavItems`：
  文章 `/`、专栏 `/columns`、生活 `/life`、音乐 `/music`、技能 `/skills`、工程 `/systems`
- `sm` 以下导航收进 [`mobile-nav-drawer.tsx`](../../src/components/chrome/mobile-nav-drawer.tsx)；
  `sm` 起显示行内 `HeaderNav`
- 专栏文章详情（`/posts/<slug>` 且 slug 属于专栏）在导航里高亮「专栏」而不是「文章」
- 品牌图标是 [`brand-mark.tsx`](../../src/components/chrome/brand-mark.tsx)

## 主题系统

两套主题 `default` / `catppuccin`，每套有 light + dark 两个变量块，全部集中在
[`src/styles/theme.css`](../../src/styles/theme.css)。两个正交轴：

| 轴 | 载体 | 取值 |
| --- | --- | --- |
| 主题名 | `html[data-theme]` | `default` / `catppuccin` |
| 深浅色 | `html.dark` | 有/无 `dark` 类 |

### 变量与工具类

[`globals.css`](../../src/app/globals.css) 通过 `@theme inline` 把变量映射成 Tailwind 工具类：
`bg-background`、`text-foreground`、`border-border-subtle`、`bg-surface`、`shadow-card` 等。
组件禁止硬编码颜色；[`no-hardcoded-colors.test.ts`](../../src/styles/no-hardcoded-colors.test.ts)
扫描 `src/components` 与 `src/app`，发现调色板工具类、hex、rgb/hsl/oklch 就失败。

新增主题变量时必须在**每个主题的 light 与 dark 块**都补齐，再在 `@theme inline` 里映射。

### 首帧与持久化

- `layout.tsx` 的 `<head>` 内联脚本在首帧前读取：
  - `localStorage['theme-name']` → `dataset.theme`
  - `localStorage['theme-mode']` → `html.dark` + `style.colorScheme`
  - `localStorage['content-font-size']` → `dataset.fontSize`
- [`theme-mode.ts`](../../src/lib/theme-mode.ts) 是模式唯一写入口：更新 DOM、localStorage，
  并派发 `orange:theme-mode-change` 事件
- [`theme-select.tsx`](../../src/components/chrome/theme-select.tsx) 写 `theme-name`；
  触发器上的主题名用 CSS 按 `data-theme` 显示，避免 state 首帧跳变
- [`theme-toggle.tsx`](../../src/components/chrome/theme-toggle.tsx) 调 `setThemeMode()`，
  用 View Transition 做圆形扩散；热键 `T`
- 主题切换动画在 [`theme-transition.ts`](../../src/lib/theme-transition.ts)，
  尊重 `prefers-reduced-motion`

### 代码高亮

Shiki token 输出 `--shiki-light` / `--shiki-dark`；`globals.css` 的 `html.dark` 规则切换。
无运行时重新高亮，也无主题闪烁。

## 搜索

[`search-dialog.tsx`](../../src/components/chrome/search-dialog.tsx) 是全局搜索入口：

- 唤起：`Ctrl/Cmd+K` 切换；`/` 仅打开（输入框内不抢；有其它 dialog 时不叠）
- 输入框是 `combobox`，结果是 `listbox`，支持键盘上下选择
- 范围 chips：全部 / 文章 / 技能 / 工程 / 生活 / 音乐
- 打开时扫描当前页标题，把「本文大纲」作为一组结果
- 关闭或切换范围后不残留上一次的作用域

### Pagefind

- 索引由 postbuild 的 `pagefind --site out` 生成到 `out/pagefind/`
- [`pagefind.ts`](../../src/lib/pagefind.ts) 用变量 URL + 打包器 ignore 注释动态 import
- dev 下索引不存在 → 缓存 `null`，UI 显示「无索引」降级提示（预期行为，不是 bug）
- 过滤条件下推：`search(query, { filters: { type: 'posts' } })`
- 每个详情页渲染 [`PagefindFilters`](../../src/components/listing/pagefind-filters.tsx)，
  写出 `data-pagefind-filter="type:..."` / `category:...`
- Pagefind 要求 inline 过滤（`name:value`）只能放最后一项，所以每个过滤值独占一个属性
- excerpt 由 [`sanitizeExcerpt()`](../../src/lib/pagefind-excerpt.ts) 处理：
  先全量转义，再只放行无属性的 `<mark>`，防止索引内容反射 XSS

搜索 UI 在 [`search/`](../../src/components/chrome/search/) 下拆分：
`types.ts`、`search-filter-chips.tsx`、`search-results-list.tsx`、`search-outline.ts`。

## 其它全局组件

| 组件 | 作用 |
| --- | --- |
| [`back-to-top.tsx`](../../src/components/chrome/back-to-top.tsx) | 滚动到一定位置后出现，回到顶部 |
| [`route-scroll-reset.tsx`](../../src/components/chrome/route-scroll-reset.tsx) | 路由切换滚动复位，配合系统工程的 `scroll={false}` |
| [`hotkey-help-trigger.tsx`](../../src/components/chrome/hotkey-help-trigger.tsx) / [`hotkey-help-modal.tsx`](../../src/components/chrome/hotkey-help-modal.tsx) | 页脚热键帮助入口与弹窗 |
| [`draft-floating-button.tsx`](../../src/components/chrome/draft-floating-button.tsx) | dev-only 草稿入口；生产被编译分支消除，导出审计检查其标记 |
| [`player-bar-loader.tsx`](../../src/components/chrome/player-bar-loader.tsx) | 播放条占位；播放条 fixed 不占流 |
| [`player-bar.tsx`](../../src/components/chrome/player-bar.tsx) | 队列、进度、音量、上下曲、关闭 |

## 约定

- 图标按钮统一用 [`icon-button.tsx`](../../src/components/primitives/icon-button.tsx) +
  [`tip.tsx`](../../src/components/primitives/tip.tsx)：`aria-label` 即 tooltip 文案，
  hover 与 focus 都显示，触屏自动隐藏，触摸目标 ≥36px
- 复杂浮层用 `src/components/ui/` 的 shadcn vendor（Radix），不要手写 focus trap / Portal
- chrome 不继承页面宽度；`--header-height` 只在这里定义，sticky 与锚点避让都读它
- 新增主题变量先改 `theme.css` 的四个块，再改 `globals.css` 映射，最后才在组件使用
