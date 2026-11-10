import type { Element, Root } from 'hast'
import katex from 'katex'

/*
 * 构建期 KaTeX 严格校验（必须排在 rehype-katex 之前）：
 * rehype-katex 对 KaTeX 抛错的设计是永不炸 —— catch 后仅 file.message 并以
 * strict:'ignore' 重渲染，中文会静默渲染成乱码且没有任何提示。
 * 这里对每个数学元素先用同一份 KaTeX 以 strict 函数渲染一次：
 * unicodeTextInMathMode 返回 'error' 触发抛错，让构建直接失败并打印带定位的
 * parse error；其余 transgression 保持 'warn'（维持现状可见性）。双重渲染开销可忽略
 * （每页数学节点有限）。
 */

const MATH_CLASSES = ['math-inline', 'math-display', 'language-math']

function mathClassesOf(node: Element): { display: boolean } | null {
  // hast 类型把 className 标为数组；仓库里字符串/数组两种实际都会出现，统一 unknown 处理
  const raw = node.properties?.className as unknown
  const classes = Array.isArray(raw) ? raw.map(String) : typeof raw === 'string' ? raw.split(/\s+/) : []
  if (classes.includes('math-display')) return { display: true }
  if (classes.includes('math-inline') || classes.includes('language-math')) return { display: false }
  return MATH_CLASSES.some((c) => classes.includes(c)) ? { display: false } : null
}

function textOf(node: Element): string {
  let out = ''
  for (const child of node.children) {
    if (child.type === 'text') out += child.value
    else if (child.type === 'element') out += textOf(child as Element)
  }
  return out
}

function visitElements(node: Element | Root, fn: (el: Element) => void): void {
  for (const child of node.children) {
    if (child.type !== 'element') continue
    fn(child as Element)
    visitElements(child as Element, fn)
  }
}

/** rehype 插件：在 rehype-katex 之前对数学元素做 strict 渲染校验，fail fast */
export function rehypeKatexGuard() {
  return (tree: Root) => {
    visitElements(tree, (el) => {
      const math = mathClassesOf(el)
      if (!math) return
      katex.renderToString(textOf(el), {
        displayMode: math.display,
        throwOnError: true,
        strict: (code) => (code === 'unicodeTextInMathMode' ? 'error' : 'warn'),
      })
    })
  }
}
