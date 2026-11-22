---
sources:
  - vitest.config.mts
  - package.json
  - tsconfig.json
  - .gitignore
  - src/components/test-utils/**/*.ts
  - scripts/build-content.ts
  - scripts/audit-export.ts
  - scripts/md-serve.tsx
  - src/styles/no-hardcoded-colors.test.ts
  - src/app/globals.test.ts
  - src/lib/content.test.ts
  - src/lib/systems.test.ts
verified: sha256:40be86e4f26c96f8d1fe597736ec029dcb06a532e7365b1f90d339fc2de7dc4f
commit: 93f8f41
generated: 2026-11-22
---

# 测试与脚本工具

## 命令

```bash
pnpm dev                 # 0.0.0.0；predev 重建内容清单
pnpm build               # manifest → next build → pagefind → audit-export
pnpm test                # Vitest 全量
pnpm test src/lib/content.test.ts   # 单个文件
pnpm exec tsc --noEmit   # 类型检查
```

仓库**没有 lint/format 工具链**，不要引入 ESLint / Prettier。
`scripts/*.ts` 用 `node --experimental-strip-types` 运行，内部相对导入必须带 `.ts` 扩展名；
`scripts/` 被 tsconfig 排除，不参与常规类型检查。

## Vitest 配置

[`vitest.config.mts`](../../vitest.config.mts)：

- 插件：`@vitejs/plugin-react`
- 别名：`@` → `src/`
- 默认 `environment: 'node'`
- 只收集 `src/**/*.test.{ts,tsx}`

DOM 测试**必须在文件第一行**写：

```ts
// @vitest-environment jsdom
```

## 测试纪律

1. **测试先行**：先写失败测试，再实现，一次只让一个测试变绿
2. 覆盖正常渲染 + 异常边界（空数据、缺 frontmatter 字段、非法 slug、路由撞车等）
3. 内容层测试使用临时目录 fixture：
   - `GetOptions.contentDir` 注入临时内容目录
   - `clearContentCache()` 清理模块缓存
   - **绝不依赖真实 `content/`**
4. 服务端组件断言 HTML：用
   [`test-utils/render-server.ts`](../../src/components/test-utils/render-server.ts)
5. 音频测试用 [`test-utils/mock-audio.ts`](../../src/components/test-utils/mock-audio.ts)
6. jsdom 缺口用 [`test-utils/stub-browser-apis.ts`](../../src/components/test-utils/stub-browser-apis.ts)
   补：`ResizeObserver`、`matchMedia`、`scrollIntoView`、`SVGSVGElement.getBBox`
7. jsdom 的 `Not implemented: navigation / scrollTo` 输出是预期噪音，不是失败

### 重点测试文件

| 文件 | 覆盖点 |
| --- | --- |
| `src/lib/content.test.ts` | schema、文件名、代码块校验、聚合、manifest |
| `src/lib/systems.test.ts` | 系统工程读取、文件树、outline |
| `src/lib/system-routes.test.ts` / `skill-routes.test.ts` | 文件 ↔ 路由映射、撞车 |
| `src/app/*.test.ts(x)` | 静态参数、页面 HTML、RSS / sitemap |
| `src/components/player/player-provider.test.tsx` | 队列、切歌、音量、错误降级 |
| `src/components/chrome/search-dialog.test.tsx` | 快捷键、范围、Pagefind 降级 |
| `src/styles/no-hardcoded-colors.test.ts` | 主题纪律守卫 |
| `src/app/globals.test.ts` | 全局样式契约 |

`no-hardcoded-colors.test.ts` 扫描 `src/components` 与 `src/app` 的源码，禁止调色板工具类、
hex、rgb/hsl/oklch；`code-demo.tsx` 因沙箱 iframe 的 `srcDoc` 需要自包含样式而单独放行。

## 脚本

### build-content.ts

[`scripts/build-content.ts`](../../scripts/build-content.ts)：

1. `assertColumnsConsistent()`：专栏目录与文章一一对应
2. `buildContentManifest({ skipManifest: true })`
3. 临时文件 + 原子 rename 写 `.generated/content-manifest.json`
4. 为每个 system 包生成 `public/downloads/systems/<slug>.zip`
5. 输出条目、分类、技能包、工程数量统计

### audit-export.ts

[`scripts/audit-export.ts`](../../scripts/audit-export.ts) 是 postbuild 的生产守卫：

- 扫描 `out/` 的所有文件（含二进制），任何草稿 slug 出现在产物中都失败
- 任何 `.html` 含草稿入口按钮标记 `aria-label="草稿（仅本地）"` 都失败
- 命中即 `exit 1`，让构建失败

### md-serve.tsx

[`scripts/md-serve.tsx`](../../scripts/md-serve.tsx)（omd 的实现端）用博客同款渲染管线
本地预览 Markdown：

```bash
tsx scripts/md-serve.tsx [--root DIR] [--port 8787]
```

- 只绑 `127.0.0.1`，默认端口 8787
- 样式直接复用 `out/_next/static/chunks/*.css`；没有构建产物直接报错退出
- `/f` 只出服 `.md`；`/raw` 出服 root 内普通静态文件
- `/media/*` 映射到 `public/media/*`；`/_next/static/*` 映射到 `out/_next/static/*`
- `/assets/katex.css` 与字体来自 `node_modules/katex/dist`
- `/f`、`/raw` 先 resolve 再 realpath 前缀校验，阻断路径穿越
- 没有客户端 hydration：图片放大等客户端组件只渲染静态外壳

### 其他

- `pnpm preview`：`npx serve out`
- `.generated/`、`out/`、`public/downloads/` 都是 gitignored
- `next.config.ts` 的 `allowedDevOrigins` 支持 `ALLOWED_DEV_ORIGINS` 覆盖

## 注意事项

- 新增内容层测试不要读真实 `content/`；用 `fs.mkdtempSync` 建临时目录
- 改了 manifest 结构：`MANIFEST_VERSION` +1，并更新测试与[内容层文档](content-pipeline.md)
- 测试中涉及 localStorage 的组件要自行清理，避免用例间串状态
- 构建脚本会写 `public/downloads/` 与 `.generated/`，不要把它们提交进仓库
- 不要在 `scripts/` 里使用 `@/` 别名；Node 直接加载时不会解析
