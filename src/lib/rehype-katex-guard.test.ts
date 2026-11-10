import { describe, expect, it } from 'vitest'
import type { Element, Root } from 'hast'
import { rehypeKatexGuard } from '@/lib/rehype-katex-guard'

function mathTree(className: string, value: string): Root {
  return {
    type: 'root',
    children: [
      {
        type: 'element',
        tagName: 'code',
        properties: { className: [className] },
        children: [{ type: 'text', value }],
      } as Element,
    ],
  }
}

describe('rehypeKatexGuard', () => {
  it('数学元素含中文（非 \\text 模式）时抛出 KaTeX parse error', () => {
    const run = rehypeKatexGuard()
    expect(() => run(mathTree('math-inline', '1 +，'))).toThrowError(/unicodeTextInMathMode/)
  })

  it('块级数学同样校验', () => {
    const run = rehypeKatexGuard()
    expect(() => run(mathTree('math-display', 'a + 结'))).toThrowError(/unicodeTextInMathMode/)
  })

  it('\\text{} 包裹的中文是合法文本模式，不抛错', () => {
    const run = rehypeKatexGuard()
    expect(() => run(mathTree('math-inline', '\\text{中文} = 1'))).not.toThrow()
  })

  it('纯 ASCII 数学不抛错', () => {
    const run = rehypeKatexGuard()
    expect(() => run(mathTree('math-inline', '\\frac{1}{2} + \\sqrt{x}'))).not.toThrow()
  })

  it('非数学元素不参与校验', () => {
    const run = rehypeKatexGuard()
    expect(() => run(mathTree('language-python', '中文，'))).not.toThrow()
    expect(() =>
      run({
        type: 'root',
        children: [{ type: 'text', value: '中文，' }],
      } as Root),
    ).not.toThrow()
  })
})
