/*
 * 锚点滚动复用（toc / mobile-toc-drawer / skill-package-explorer / search-dialog 共用）：
 * - 平滑滚动到指定 id，同步更新地址栏 hash（可回退、无抛错）
 * - 返回是否找到目标，便于调用方降级处理
 */

export function scrollToHeading(id: string, init?: ScrollIntoViewOptions): boolean {
  if (typeof document === 'undefined') return false
  const el = document.getElementById(id)
  if (!el) return false
  el.scrollIntoView({ behavior: 'smooth', ...init })
  if (typeof window !== 'undefined' && window.history?.replaceState) {
    window.history.replaceState(null, '', `#${encodeURIComponent(id)}`)
  }
  return true
}

/*
 * 系统工程内容面板定位（文件即页面，切文件后应从第一行读起）：
 * - alignSystemPaneToTop：把面板顶对齐到 sticky 顶栏下方
 * - onlyIfPast：仅在读者已滚过面板顶时对齐，首屏与标题区不动
 * - popstate 守卫：浏览器返回/前进时滚动位置归浏览器，别抢
 */

export const SYSTEM_PANE_ID = 'system-pane'

const POP_GUARD_MS = 250
let lastPopAt = -Infinity

/** 记录一次浏览器后退/前进（由全局 popstate 监听调用） */
export function markPopState(): void {
  lastPopAt = Date.now()
}

/** 是否刚刚发生过后退/前进：此时任何自动滚动都应让位 */
export function isRecentPopNavigation(): boolean {
  const elapsed = Date.now() - lastPopAt
  return elapsed >= 0 && elapsed < POP_GUARD_MS
}

/** 仅测试用：模块级时间戳在用例之间共享，需要复位 */
export function resetPopStateGuard(): void {
  lastPopAt = -Infinity
}

function headerOffset(): number {
  const raw = getComputedStyle(document.documentElement).getPropertyValue('--header-height')
  return Number.parseFloat(raw) || 64
}

/** 面板顶部在文档中的位置（已让开 sticky 顶栏） */
function paneTop(): number | null {
  if (typeof document === 'undefined') return null
  const pane = document.getElementById(SYSTEM_PANE_ID)
  if (!pane) return null
  return pane.getBoundingClientRect().top + window.scrollY - headerOffset() - 16
}

/** 把内容面板顶对齐到顶栏下方；返回是否真的滚动了 */
export function alignSystemPaneToTop({ onlyIfPast = false } = {}): boolean {
  const top = paneTop()
  if (top === null || top <= 0) return false
  if (onlyIfPast && window.scrollY <= top) return false
  window.scrollTo({ top, behavior: 'instant' })
  return true
}
