/*
 * 路径模糊匹配（工程文件跳转用）：
 * - 子串命中优先，其次子序列（`p/osvc` 命中 `pkg/platform/observability`）
 * - 纯函数，客户端直接跑，零请求
 */

function isSubsequence(query: string, text: string): boolean {
  let cursor = 0
  for (let i = 0; i < text.length && cursor < query.length; i++) {
    if (text[i] === query[cursor]) cursor++
  }
  return cursor === query.length
}

/** 过滤并按相关度排序：空查询原样返回，子串命中排在子序列命中之前 */
export function filterPaths(paths: string[], query: string): string[] {
  const q = query.trim().toLowerCase()
  if (!q) return paths

  const substringHits: string[] = []
  const subsequenceHits: string[] = []
  for (const path of paths) {
    const lower = path.toLowerCase()
    if (lower.includes(q)) {
      substringHits.push(path)
    } else if (isSubsequence(q, lower)) {
      subsequenceHits.push(path)
    }
  }
  return [...substringHits, ...subsequenceHits]
}
