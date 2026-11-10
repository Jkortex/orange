/**
 * Pagefind excerpt → 安全 HTML：
 * - excerpt 由 Pagefind 在构建期生成，正文来自本站索引；唯一需要渲染的标签是 <mark>（命中高亮）
 * - 其余一律转义，杜绝索引内容被反射为 XSS（如正文里写的 <script> 会原样出现在 excerpt 里）
 * - 只放行无属性的 <mark>/</mark>；带属性的 mark 一并转义，不猜属性白名单
 */
export function sanitizeExcerpt(excerpt: string): string {
  return excerpt
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/&lt;mark&gt;/g, '<mark>')
    .replace(/&lt;\/mark&gt;/g, '</mark>')
}
