import { describe, expect, it } from 'vitest'
import { sanitizeExcerpt } from '@/lib/pagefind-excerpt'

describe('sanitizeExcerpt', () => {
  it('纯文本原样返回', () => {
    expect(sanitizeExcerpt('普通文本')).toBe('普通文本')
  })

  it('无属性的 <mark> 命中标记保留', () => {
    expect(sanitizeExcerpt('用 <mark>grid</mark> 布局')).toBe('用 <mark>grid</mark> 布局')
  })

  it('script 等标签一律转义，不会被渲染为元素', () => {
    expect(sanitizeExcerpt('<script>alert(1)</script>')).toBe(
      '&lt;script&gt;alert(1)&lt;/script&gt;',
    )
  })

  it('excerpt 正文里的原始属性不会注入（带属性的 mark 开标签被转义）', () => {
    // 带属性的开标签被转义为文本；无属性的闭标签放行（无配对开标签，浏览器会丢弃，无害）
    expect(sanitizeExcerpt('<mark onclick="steal()">x</mark>')).toBe(
      '&lt;mark onclick="steal()"&gt;x</mark>',
    )
  })

  it('& 与 > 正确转义', () => {
    expect(sanitizeExcerpt('a & b > c')).toBe('a &amp; b &gt; c')
  })

  it('空字符串安全返回', () => {
    expect(sanitizeExcerpt('')).toBe('')
  })
})
