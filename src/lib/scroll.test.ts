// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup } from '@testing-library/react'
import {
  SYSTEM_PANE_ID,
  alignSystemPaneToTop,
  isRecentPopNavigation,
  markPopState,
  resetPopStateGuard,
  scrollToHeading,
} from '@/lib/scroll'

beforeEach(() => {
  // jsdom 未实现 scrollIntoView，各用例自备 spy（与 mobile-toc-drawer.test 一致）
  window.HTMLElement.prototype.scrollIntoView = vi.fn()
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  window.location.hash = ''
  document.body.innerHTML = ''
})

/** documentTop：面板在文档中的位置；rect.top 是视口相对坐标，随 scrollY 变化 */
function mountPane(documentTop: number) {
  document.body.innerHTML = `<div id="${SYSTEM_PANE_ID}"></div>`
  const pane = document.getElementById(SYSTEM_PANE_ID)!
  vi.spyOn(pane, 'getBoundingClientRect').mockImplementation(() => {
    const top = documentTop - window.scrollY
    return {
      top,
      bottom: top,
      left: 0,
      right: 0,
      width: 0,
      height: 0,
      x: 0,
      y: top,
      toJSON: () => ({}),
    } as DOMRect
  })
  return pane
}

function setScrollY(value: number) {
  Object.defineProperty(window, 'scrollY', { value, configurable: true, writable: true })
}

describe('scrollToHeading 正常渲染', () => {
  it('找到目标：平滑滚动并同步地址栏 hash，返回 true', () => {
    document.body.innerHTML = '<h2 id="一">一</h2>'
    const el = document.getElementById('一')!
    const spy = vi.spyOn(el, 'scrollIntoView').mockImplementation(() => {})

    expect(scrollToHeading('一')).toBe(true)
    expect(spy).toHaveBeenCalledWith({ behavior: 'smooth' })
    expect(window.location.hash).toBe(`#${encodeURIComponent('一')}`)
  })

  it('透传 ScrollIntoViewOptions（如搜索大纲的居中定位）', () => {
    document.body.innerHTML = '<h2 id="a">a</h2>'
    const el = document.getElementById('a')!
    const spy = vi.spyOn(el, 'scrollIntoView').mockImplementation(() => {})

    expect(scrollToHeading('a', { block: 'center' })).toBe(true)
    expect(spy).toHaveBeenCalledWith({ behavior: 'smooth', block: 'center' })
  })
})

describe('alignSystemPaneToTop 面板对齐', () => {
  beforeEach(() => {
    vi.stubGlobal('scrollTo', vi.fn())
    setScrollY(0)
  })

  it('把面板顶对齐到顶栏下方（让开 --header-height 与 1rem 间距）', () => {
    mountPane(600)

    expect(alignSystemPaneToTop()).toBe(true)
    expect(window.scrollTo).toHaveBeenCalledWith({ top: 520, behavior: 'instant' })
  })

  it('onlyIfPast：读者还没滚过面板顶时不动', () => {
    mountPane(600)
    setScrollY(100)

    expect(alignSystemPaneToTop({ onlyIfPast: true })).toBe(false)
    expect(window.scrollTo).not.toHaveBeenCalled()
  })

  it('onlyIfPast：读者已滚过面板顶时对齐', () => {
    mountPane(600)
    setScrollY(900)

    expect(alignSystemPaneToTop({ onlyIfPast: true })).toBe(true)
    expect(window.scrollTo).toHaveBeenCalledWith({ top: 520, behavior: 'instant' })
  })

  it('面板不在页面上时安全返回 false', () => {
    expect(alignSystemPaneToTop()).toBe(false)
    expect(window.scrollTo).not.toHaveBeenCalled()
  })
})

describe('popstate 守卫', () => {
  beforeEach(() => {
    resetPopStateGuard()
  })

  it('刚发生过后退/前进时判定为"最近返回"', () => {
    expect(isRecentPopNavigation()).toBe(false)
    markPopState()
    expect(isRecentPopNavigation()).toBe(true)
    resetPopStateGuard()
    expect(isRecentPopNavigation()).toBe(false)
  })
})

describe('scrollToHeading 异常渲染', () => {
  it('目标不存在：不抛错、不改 hash，返回 false', () => {
    document.body.innerHTML = ''
    expect(scrollToHeading('missing')).toBe(false)
    expect(window.location.hash).toBe('')
  })
})
