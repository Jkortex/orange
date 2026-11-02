import { describe, expect, it } from 'vitest'
import { filterPaths } from './fuzzy-match'

const paths = [
  'cmd/gateway/main.go',
  'internal/orders/service.go',
  'pkg/platform/observability/metrics.go',
  'pkg/platform/observability/tracing.go',
  'migrations/000001_init_schema.up.sql',
]

describe('filterPaths 文件路径模糊匹配', () => {
  it('空查询返回全部，保持原顺序', () => {
    expect(filterPaths(paths, '')).toEqual(paths)
    expect(filterPaths(paths, '   ')).toEqual(paths)
  })

  it('子串命中（大小写不敏感）', () => {
    expect(filterPaths(paths, 'SERVICE')).toEqual(['internal/orders/service.go'])
    expect(filterPaths(paths, 'observability')).toHaveLength(2)
  })

  it('子序列命中：p/osvc 命中 pkg/platform/observability/...', () => {
    expect(filterPaths(paths, 'p/osvc')).toEqual([
      'pkg/platform/observability/metrics.go',
      'pkg/platform/observability/tracing.go',
    ])
  })

  it('子串命中排在子序列命中之前', () => {
    // 'main' 是 cmd/gateway/main.go 的子串，也是 migrations/... 的子序列
    const result = filterPaths(paths, 'main')
    expect(result[0]).toBe('cmd/gateway/main.go')
    expect(result).toContain('migrations/000001_init_schema.up.sql')
  })

  it('无命中返回空数组', () => {
    expect(filterPaths(paths, 'zzz')).toEqual([])
  })
})
