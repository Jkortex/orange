'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { FileCode, FileText, Search } from 'lucide-react'
import { Dialog, DialogContent, DialogTitle } from '@/components/ui/dialog'
import { filterPaths } from '@/lib/fuzzy-match'
import { systemFileHref } from '@/lib/system-routes'

/*
 * 本工程文件跳转（Ctrl/⌘+P 或 f）：
 * - 只匹配路径，数据来自构建期的 outline.filePaths，纯客户端过滤，零请求
 * - 与站内搜索（/ 或 Ctrl/⌘+K，Pagefind 全文）分工：一个找文件，一个找内容
 * - 焦点留在输入框，用 combobox + aria-activedescendant 表达高亮项
 */

export function SystemFilePalette({
  slug,
  filePaths,
  open,
  onOpenChange,
}: {
  slug: string
  filePaths: string[]
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const router = useRouter()
  const [query, setQuery] = useState('')
  const [activeIndex, setActiveIndex] = useState(0)
  const listRef = useRef<HTMLUListElement>(null)

  const results = useMemo(() => filterPaths(filePaths, query), [filePaths, query])

  // 每次打开都从空查询开始，避免上次的残留
  useEffect(() => {
    if (open) {
      setQuery('')
      setActiveIndex(0)
    }
  }, [open])

  useEffect(() => {
    setActiveIndex(0)
  }, [query])

  // 高亮项跟随滚动（键盘移动时保持可见）
  useEffect(() => {
    listRef.current?.children[activeIndex]?.scrollIntoView?.({ block: 'nearest' })
  }, [activeIndex])

  function choose(path: string) {
    onOpenChange(false)
    router.push(systemFileHref(slug, path), { scroll: false })
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveIndex((index) => Math.min(index + 1, Math.max(results.length - 1, 0)))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((index) => Math.max(index - 1, 0))
    } else if (event.key === 'Enter') {
      event.preventDefault()
      const target = results[activeIndex]
      if (target) choose(target)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent showCloseButton={false} className="gap-0 overflow-hidden p-0 sm:max-w-lg">
        <DialogTitle className="sr-only">在本工程内查找文件</DialogTitle>

        <div className="flex items-center gap-2 border-b border-border-subtle px-4 py-3">
          <Search className="size-4 shrink-0 text-muted-foreground" aria-hidden />
          <input
            autoFocus
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="按路径查找本工程文件…"
            aria-label="按路径查找本工程文件"
            role="combobox"
            aria-expanded
            aria-controls="system-file-palette-list"
            aria-activedescendant={
              results[activeIndex] ? `system-file-option-${activeIndex}` : undefined
            }
            className="type-meta w-full bg-transparent text-foreground outline-none placeholder:text-muted-foreground"
          />
        </div>

        <ul
          ref={listRef}
          id="system-file-palette-list"
          role="listbox"
          aria-label="工程文件"
          className="max-h-[50vh] space-y-0.5 overflow-y-auto p-1.5"
        >
          {results.length === 0 ? (
            <li className="type-meta px-3 py-6 text-center text-muted-foreground">没有匹配的文件</li>
          ) : (
            results.map((path, index) => {
              const isActive = index === activeIndex
              return (
                <li
                  key={path}
                  id={`system-file-option-${index}`}
                  role="option"
                  aria-selected={isActive}
                  onClick={() => choose(path)}
                  onMouseEnter={() => setActiveIndex(index)}
                  className={`type-meta flex cursor-pointer items-center gap-2 rounded-md px-2.5 py-2 font-mono transition-colors ${
                    isActive ? 'bg-primary/10 text-primary' : 'text-muted-foreground'
                  }`}
                >
                  {path.endsWith('.md') ? (
                    <FileText className="size-4 shrink-0" aria-hidden />
                  ) : (
                    <FileCode className="size-4 shrink-0" aria-hidden />
                  )}
                  <span className="truncate">{path}</span>
                </li>
              )
            })
          )}
        </ul>

        <div className="type-caption flex items-center justify-between border-t border-border-subtle px-4 py-2 text-muted-foreground">
          <span>{results.length} 个文件</span>
          <span>↑↓ 选择 · ↵ 打开 · Esc 关闭</span>
        </div>
      </DialogContent>
    </Dialog>
  )
}
