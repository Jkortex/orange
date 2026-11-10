/*
 * md-serve — 用博客同款渲染管线本地预览 Markdown（omd 的实现端）
 *
 * 用法：
 *   tsx scripts/md-serve.tsx [--root DIR] [--port 8787]
 *
 * 设计约定：
 * - 单一真值：样式直接服务博客构建产物 out/_next/static/chunks/*.css，
 *   没有构建产物直接报错退出（绝不手写近似样式与博客长期漂移）
 * - 只绑 127.0.0.1；/f、/raw 一律先 resolve 再做 realpath 前缀校验，杜绝路径穿越
 * - /f 只出服 .md（正文交给 MarkdownRenderer 渲染成完整页面）
 * - /raw 出服 root 内普通静态文件（相对图片/媒体按原路径命中）
 * - /_next/static/* 映射到博客 out/_next/static/*（字体等相对资源原样可用）
 * - /media/* 映射到博客 public/media/*（博客正文里引用的绝对媒体路径）
 * - /assets/katex.css 与 /assets/katex/fonts/* 来自博客 node_modules/katex/dist
 * - 没有客户端 hydration：React 客户端组件（如图片放大）只渲染静态外壳，点击不执行
 */
import http from 'node:http'
import { promises as fsp, createReadStream, existsSync, readdirSync, realpathSync, statSync, readFileSync } from 'node:fs'
import { createElement } from 'react'
import { renderToReadableStream } from 'react-dom/server'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { MarkdownRenderer } from '../src/lib/markdown'

const ORANGE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
// realpath：resolveUnder 会对命中文件取 realpath 再做前缀校验；基准目录也必须
// realpath，否则经软链（pnpm 的 node_modules/katex → .pnpm/…）的路径会被误判为越界
const realpathOr = (p: string) => {
  try {
    return realpathSync(p)
  } catch {
    return p
  }
}
const STATIC_ROOT = realpathOr(path.join(ORANGE_DIR, 'out', '_next', 'static'))
const CSS_DIR = path.join(STATIC_ROOT, 'chunks')
const PUBLIC_DIR = realpathOr(path.join(ORANGE_DIR, 'public'))
const KATEX_DIST = path.join(ORANGE_DIR, 'node_modules', 'katex', 'dist')
const KATEX_FONTS = path.join(KATEX_DIST, 'fonts')
const FAVICON = path.join(ORANGE_DIR, 'out', 'icon.svg')
const HOST = '127.0.0.1'

/** 构建产物兜底为空则直接失败（单一真值：只认 out/_next/static/chunks/*.css） */
function builtCssFiles(): string[] {
  if (!existsSync(CSS_DIR)) return []
  return readdirSync(CSS_DIR)
    .filter((f) => f.endsWith('.css'))
    .sort((a, b) => {
      const aProse = cssHasProse(a) ? 1 : 0
      const bProse = cssHasProse(b) ? 1 : 0
      return aProse - bProse || a.localeCompare(b) // 主样式（含 .prose）最后加载
    })
}
function cssHasProse(file: string): boolean {
  try {
    return readFileSync(path.join(CSS_DIR, file), 'utf8').includes('.prose')
  } catch {
    return false
  }
}

const cssFiles = builtCssFiles()
if (cssFiles.length === 0) {
  console.error(
    `[omd] 博客样式未构建：找不到 ${path.relative(process.cwd(), CSS_DIR)}/*.css\n` +
      `      请先 cd ${ORANGE_DIR} && pnpm build，再重新启动 omd`,
  )
  process.exit(1)
}

/* ---------- 参数解析 ---------- */
const args = process.argv.slice(2)
let root = process.cwd()
let port = 8787
for (let i = 0; i < args.length; i++) {
  const a = args[i]
  if (a === '--root' && args[i + 1]) root = args[++i]
  else if (a === '--port' && args[i + 1]) port = Number(args[++i])
  else if (a === '--help' || a === '-h') {
    console.log('用法: tsx scripts/md-serve.tsx [--root DIR] [--port 8787]')
    process.exit(0)
  } else {
    console.error(`[omd] 未知参数：${a}（支持 --root DIR --port N）`)
    process.exit(1)
  }
}
if (!Number.isInteger(port) || port <= 0 || port > 65535) {
  console.error(`[omd] 非法端口：${port}`)
  process.exit(1)
}
root = path.resolve(root)
const realRoot = realpathSync(root)

/* ---------- 工具 ---------- */
const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

/** 把 urlPath 解析为 root 内的真实路径；越界返回 null */
function resolveUnder(base: string, urlPath: string): string | null {
  let decoded: string
  try {
    decoded = decodeURIComponent(urlPath)
  } catch {
    return null
  }
  const resolved = path.resolve(base, decoded.replace(/^\/+/, ''))
  try {
    const real = realpathSync(resolved) // 含软链，防止 root 外逃逸
    if (real !== base && !real.startsWith(base + path.sep)) return null
    return real
  } catch {
    return null // 不存在（或不可读）
  }
}

const MIME: Record<string, string> = {
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif',
  '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.pdf': 'application/pdf',
  '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.txt': 'text/plain; charset=utf-8', '.md': 'text/plain; charset=utf-8',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.mp3': 'audio/mpeg', '.wav': 'audio/wav',
  '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf',
  '.xml': 'application/xml; charset=utf-8', '.csv': 'text/csv; charset=utf-8',
}
const mimeOf = (p: string) => MIME[path.extname(p).toLowerCase()] ?? 'application/octet-stream'

/** 递归列举 root 下的 .md（跳过隐藏目录与构建目录） */
const SKIP_DIRS = new Set(['.git', '.next', 'node_modules', 'out', 'public', '.generated', '.idea', '.vscode'])
function listMarkdown(dir: string, base: string, out: string[]): void {
  let entries
  try {
    entries = readdirSync(dir, { withFileTypes: true })
  } catch {
    return
  }
  for (const e of entries) {
    if (e.name.startsWith('.')) continue
    const full = path.join(dir, e.name)
    if (e.isDirectory()) {
      if (!SKIP_DIRS.has(e.name)) listMarkdown(full, base, out)
    } else if (e.isFile() && /\.md$/i.test(e.name)) {
      out.push(path.relative(base, full))
    }
  }
}

function extractTitle(markdown: string, fallback: string): string {
  for (const line of markdown.split('\n')) {
    const m = line.match(/^#{1,3}\s+(.+?)\s*#*\s*$/)
    if (m) return m[1]
  }
  return fallback
}

function page(title: string, relPath: string, bodyHtml: string): string {
  const links = cssFiles.map((f) => `<link rel="stylesheet" href="/_next/static/chunks/${esc(f)}">`).join('\n')
  const dir = path.posix.dirname(relPath)
  const base = dir === '.' ? '/' : `/raw/${encodeURIComponent(dir).replace(/%2F/g, '/')}/`
  return `<!doctype html>
<html lang="zh-CN" data-theme="default">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)} · omd</title>
<script>(function(){try{var m=localStorage.getItem('omd-theme-mode');var d=m?m==='dark':matchMedia('(prefers-color-scheme: dark)').matches;document.documentElement.classList.toggle('dark',d)}catch(e){document.documentElement.classList.toggle('dark',matchMedia('(prefers-color-scheme: dark)').matches)}})()</script>
${links}
<link rel="stylesheet" href="/assets/katex.css">
<link rel="icon" href="/favicon.svg">
<base href="${base}">
<style>
.omd-bar{position:sticky;top:0;z-index:40;display:flex;align-items:center;gap:12px;padding:10px 20px;background:color-mix(in oklab,var(--background) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--border);font-size:13px;color:var(--muted-foreground)}
.omd-bar a{color:var(--primary);text-decoration:none}
.omd-bar a:hover{text-decoration:underline}
.omd-path{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}
.omd-toggle{border:1px solid var(--border);background:var(--card);color:var(--foreground);border-radius:8px;padding:6px 10px;cursor:pointer;font-size:14px;line-height:1;flex:none}
.omd-article{max-width:46rem;margin:0 auto;padding:24px 20px 96px}
@media (max-width:640px){.omd-article{padding:16px 16px 96px}}
</style>
</head>
<body>
<header class="omd-bar">
  <a href="/" rel="up">← 目录</a>
  <span class="omd-path" title="${esc(relPath)}">${esc(relPath)}</span>
  <button class="omd-toggle" id="omd-toggle" aria-label="切换深浅主题">🌓</button>
</header>
<article class="prose omd-article">
${bodyHtml}
</article>
<script>document.getElementById('omd-toggle').addEventListener('click',function(){var d=document.documentElement.classList.toggle('dark');try{localStorage.setItem('omd-theme-mode',d?'dark':'light')}catch(e){}})</script>
</body>
</html>`
}

function indexPage(entries: string[]): string {
  const items = entries
    .map((rel) => `    <li><a href="/f/${encodeURIComponent(rel).replace(/%2F/g, '/')}">${esc(rel)}</a></li>`)
    .join('\n')
  return `<!doctype html>
<html lang="zh-CN" data-theme="default">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>omd · ${esc(root)}</title>
<script>(function(){try{var m=localStorage.getItem('omd-theme-mode');var d=m?m==='dark':matchMedia('(prefers-color-scheme: dark)').matches;document.documentElement.classList.toggle('dark',d)}catch(e){}})()</script>
${cssFiles.map((f) => `<link rel="stylesheet" href="/_next/static/chunks/${esc(f)}">`).join('\n')}
<style>
.omd-index{max-width:46rem;margin:0 auto;padding:48px 20px}
.omd-index h1{font-size:1.25rem;margin:0 0 4px}
.omd-root{color:var(--muted-foreground);font-size:13px;margin:0 0 20px;word-break:break-all}
.omd-index ul{list-style:none;padding:0;margin:0}
.omd-index li{border-bottom:1px solid var(--border-subtle, var(--border))}
.omd-index a{display:block;padding:10px 8px;color:var(--foreground);text-decoration:none;word-break:break-all}
.omd-index a:hover{background:var(--accent);border-radius:8px}
.omd-empty{color:var(--muted-foreground)}
</style>
</head>
<body>
<main class="omd-index">
  <h1>omd · Markdown 阅读器</h1>
  <p class="omd-root">${esc(root)}</p>
  ${entries.length ? `<ul>\n${items}\n  </ul>` : '<p class="omd-empty">该目录下没有 .md 文件</p>'}
</main>
</body>
</html>`
}

function send(res: http.ServerResponse, status: number, body: string | Buffer, type = 'text/html; charset=utf-8') {
  res.writeHead(status, { 'content-type': type, 'x-content-type-options': 'nosniff' })
  res.end(body)
}

async function streamToString(stream: ReadableStream): Promise<string> {
  return new Response(stream).text()
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', `http://${HOST}`)
  const pathname = url.pathname

  try {
    /* 目录索引 */
    if (req.method === 'GET' && pathname === '/') {
      const found: string[] = []
      listMarkdown(realRoot, realRoot, found)
      found.sort((a, b) => a.localeCompare(b))
      return send(res, 200, indexPage(found))
    }

    /* 渲染的 Markdown 页 */
    if (req.method === 'GET' && pathname.startsWith('/f/')) {
      const real = resolveUnder(realRoot, pathname.slice('/f/'.length))
      if (!real || !statSync(real, { throwIfNoEntry: false })?.isFile() || !/\.md$/i.test(real)) {
        return send(res, 404, '<h1>404</h1><p>文件不存在或不是 Markdown</p>')
      }
      const rel = path.relative(realRoot, real)
      const markdown = await fsp.readFile(real, 'utf8')
      const title = extractTitle(markdown, path.basename(real, '.md'))
      try {
        const stream = await renderToReadableStream(createElement(MarkdownRenderer, { children: markdown }))
        await stream.allReady
        const bodyHtml = await streamToString(stream)
        return send(res, 200, page(title, rel.replace(/\\/g, '/'), bodyHtml))
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error)
        return send(res, 500, `<h1>渲染失败</h1><p><code>${esc(message)}</code></p><p><a href="/">返回目录</a></p>`)
      }
    }

    /* /raw 静态文件（root 内） */
    if (req.method === 'GET' && pathname.startsWith('/raw/')) {
      const real = resolveUnder(realRoot, pathname.slice('/raw/'.length))
      if (!real || !statSync(real, { throwIfNoEntry: false })?.isFile()) {
        return send(res, 404, '<h1>404</h1>')
      }
      const stream = createReadStream(real)
      stream.on('error', () => res.destroy())
      return void stream.pipe(res.writeHead(200, { 'content-type': mimeOf(real), 'x-content-type-options': 'nosniff' }))
    }

    /* 博客构建静态资源（字体等） */
    if (req.method === 'GET' && pathname.startsWith('/_next/static/')) {
      const real = resolveUnder(STATIC_ROOT, pathname.slice('/_next/static/'.length))
      if (!real || !statSync(real, { throwIfNoEntry: false })?.isFile()) {
        return send(res, 404, '<h1>404</h1>')
      }
      const stream = createReadStream(real)
      stream.on('error', () => res.destroy())
      return void stream.pipe(res.writeHead(200, { 'content-type': mimeOf(real), 'x-content-type-options': 'nosniff', 'cache-control': 'public, max-age=3600' }))
    }

    /* 博客 public/media（文章里的绝对媒体路径） */
    if (req.method === 'GET' && pathname.startsWith('/media/')) {
      const real = resolveUnder(PUBLIC_DIR, pathname)
      if (!real || !statSync(real, { throwIfNoEntry: false })?.isFile()) {
        return send(res, 404, '<h1>404</h1>')
      }
      const stream = createReadStream(real)
      stream.on('error', () => res.destroy())
      return void stream.pipe(res.writeHead(200, { 'content-type': mimeOf(real), 'x-content-type-options': 'nosniff' }))
    }

    /* KaTeX 样式与字体（博客 node_modules，不复制） */
    if (req.method === 'GET' && pathname === '/assets/katex.css') {
      const stream = createReadStream(path.join(KATEX_DIST, 'katex.min.css'))
      stream.on('error', () => res.destroy())
      return void stream.pipe(res.writeHead(200, { 'content-type': 'text/css; charset=utf-8' }))
    }
    if (req.method === 'GET' && pathname.startsWith('/assets/katex/fonts/')) {
      const real = resolveUnder(realpathOr(KATEX_FONTS), pathname.slice('/assets/katex/fonts/'.length))
      if (!real) return send(res, 404, '<h1>404</h1>')
      const stream = createReadStream(real)
      stream.on('error', () => res.destroy())
      return void stream.pipe(res.writeHead(200, { 'content-type': mimeOf(real), 'cache-control': 'public, max-age=31536000, immutable' }))
    }

    if (req.method === 'GET' && pathname === '/favicon.svg') {
      if (!existsSync(FAVICON)) return send(res, 404, '')
      const stream = createReadStream(FAVICON)
      stream.on('error', () => res.destroy())
      return void stream.pipe(res.writeHead(200, { 'content-type': 'image/svg+xml' }))
    }

    send(res, 404, '<h1>404</h1>')
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    send(res, 500, `<h1>内部错误</h1><p><code>${esc(message)}</code></p>`)
  }
})

server.listen(port, HOST, () => {
  console.log(`[omd] 预览目录：${realRoot}`)
  console.log(`[omd] 访问：http://${HOST}:${port}/  （Ctrl+C 停止）`)
})
