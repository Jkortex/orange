'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import Link from 'next/link'
import {
  ChevronDown,
  ChevronRight,
  File,
  FileCode,
  FileText,
  Folder,
  FolderOpen,
} from 'lucide-react'
import type { FileTreeNode } from '@/lib/content'
import { alignSystemPaneToTop } from '@/lib/scroll'
import { systemFileHref } from '@/lib/system-routes'

/*
 * 文件树键盘导航（VSCode 式）：
 * - 整棵树一个 tab 停靠点（roving tabindex），e 键直接聚焦当前项
 * - ↑/↓ 或 j/k 移动，←/→ 折叠展开或回父级，Home/End 到首尾
 * - ↵/空格沿用原生行为（链接导航、按钮折叠），无需自绘
 */

export type SystemFileTreeProps = {
  tree: FileTreeNode[]
  slug: string
  activePath: string
}

type VisibleNode = {
  path: string
  type: 'file' | 'directory'
  parent: string | null
}

function getFileIcon(name: string) {
  if (name.endsWith('.md') || name.endsWith('.txt')) {
    return <FileText className="size-4 shrink-0 text-primary" aria-hidden />
  }
  if (
    name.endsWith('.go') ||
    name.endsWith('.rs') ||
    name.endsWith('.c') ||
    name.endsWith('.h') ||
    name.endsWith('.cpp') ||
    name.endsWith('.ts') ||
    name.endsWith('.tsx') ||
    name.endsWith('.js') ||
    name.endsWith('.py') ||
    name.endsWith('.sh') ||
    name.endsWith('.json') ||
    name.endsWith('.toml') ||
    name.endsWith('.yaml') ||
    name.endsWith('.yml') ||
    name === 'Makefile' ||
    name === 'go.mod' ||
    name === 'Cargo.toml'
  ) {
    return <FileCode className="size-4 shrink-0 text-muted-foreground" aria-hidden />
  }
  return <File className="size-4 shrink-0 text-muted-foreground" aria-hidden />
}

function ancestorPaths(filePath: string): string[] {
  const parts = filePath.split('/')
  const ancestors: string[] = []
  let current = ''
  for (let i = 0; i < parts.length - 1; i++) {
    current = current ? `${current}/${parts[i]}` : parts[i]
    ancestors.push(current)
  }
  return ancestors
}

export function SystemFileTree({ tree, slug, activePath }: SystemFileTreeProps) {
  // 初始展开：activePath 的各级祖先 + 第一层所有文件夹（方便一览全貌）
  const initialOpenPaths = useMemo(() => {
    const set = new Set<string>(ancestorPaths(activePath))
    for (const node of tree) {
      if (node.type === 'directory') {
        set.add(node.path)
      }
    }
    return set
  }, [activePath, tree])

  const [openPaths, setOpenPaths] = useState<Set<string>>(initialOpenPaths)
  const [focusedPath, setFocusedPath] = useState(activePath)
  const navRef = useRef<HTMLElement>(null)

  // 外壳常驻后展开状态不再随导航重置：切到被折叠目录里的文件时补开其祖先
  useEffect(() => {
    setOpenPaths((prev) => {
      const missing = ancestorPaths(activePath).filter((path) => !prev.has(path))
      if (missing.length === 0) return prev
      const next = new Set(prev)
      for (const path of missing) next.add(path)
      return next
    })
  }, [activePath])

  // 导航到别的文件后，树的键盘停靠点跟着当前文件走
  useEffect(() => {
    setFocusedPath(activePath)
  }, [activePath])

  // 深链/搜索/返回进入深层文件时，当前项可能落在树的视口外：
  // 等祖先目录展开后再揭示，block:'nearest' 只滚树容器，不带动页面
  useEffect(() => {
    if (typeof requestAnimationFrame === 'undefined') return
    const frame = requestAnimationFrame(() => {
      navRef.current
        ?.querySelector<HTMLElement>('[aria-current="page"]')
        ?.scrollIntoView?.({ block: 'nearest' })
    })
    return () => cancelAnimationFrame(frame)
  }, [activePath])

  // 可见项（已展开的层级），键盘移动只在这条序列上走
  const visibleNodes = useMemo<VisibleNode[]>(() => {
    const out: VisibleNode[] = []
    const walk = (nodes: FileTreeNode[], parent: string | null) => {
      for (const node of nodes) {
        out.push({ path: node.path, type: node.type, parent })
        if (node.type === 'directory' && openPaths.has(node.path) && node.children) {
          walk(node.children, node.path)
        }
      }
    }
    walk(tree, null)
    return out
  }, [tree, openPaths])

  // 折叠后原停靠点可能不可见，退回第一项，保证树始终有一个 tab 停靠点
  const tabbablePath = visibleNodes.some((node) => node.path === focusedPath)
    ? focusedPath
    : visibleNodes[0]?.path

  function toggleDirectory(dirPath: string) {
    setOpenPaths((prev) => {
      const next = new Set(prev)
      if (next.has(dirPath)) {
        next.delete(dirPath)
      } else {
        next.add(dirPath)
      }
      return next
    })
  }

  function focusItem(path: string) {
    setFocusedPath(path)
    navRef.current?.querySelector<HTMLElement>(`[data-path="${path}"]`)?.focus()
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLElement>) {
    const index = visibleNodes.findIndex((node) => node.path === focusedPath)
    if (index === -1) return
    const current = visibleNodes[index]

    function move(targetIndex: number) {
      const target = visibleNodes[Math.max(0, Math.min(targetIndex, visibleNodes.length - 1))]
      if (target) focusItem(target.path)
    }

    switch (event.key) {
      case 'ArrowDown':
      case 'j':
        move(index + 1)
        break
      case 'ArrowUp':
      case 'k':
        move(index - 1)
        break
      case 'Home':
        move(0)
        break
      case 'End':
        move(visibleNodes.length - 1)
        break
      case 'ArrowRight':
        if (current.type === 'directory') {
          if (openPaths.has(current.path)) move(index + 1)
          else toggleDirectory(current.path)
        }
        break
      case 'ArrowLeft':
        if (current.type === 'directory' && openPaths.has(current.path)) {
          toggleDirectory(current.path)
        } else if (current.parent) {
          focusItem(current.parent)
        }
        break
      default:
        return
    }
    event.preventDefault()
  }

  function renderNode(node: FileTreeNode, depth = 0) {
    const isDir = node.type === 'directory'
    const isOpen = openPaths.has(node.path)
    const isActive = node.path === activePath
    const isTabbable = node.path === tabbablePath
    const paddingLeft = `${depth * 0.75 + 0.5}rem`

    if (isDir) {
      return (
        <li key={node.path} className="space-y-0.5">
          <button
            type="button"
            data-path={node.path}
            tabIndex={isTabbable ? 0 : -1}
            onFocus={() => setFocusedPath(node.path)}
            onClick={() => toggleDirectory(node.path)}
            aria-expanded={isOpen}
            style={{ paddingLeft }}
            className="type-meta flex w-full items-center gap-1.5 rounded-md py-1.5 pr-2 text-left font-mono text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:ring-2 focus-visible:ring-primary/40 focus-visible:outline-none"
          >
            {isOpen ? (
              <ChevronDown className="size-3.5 shrink-0 opacity-70" aria-hidden />
            ) : (
              <ChevronRight className="size-3.5 shrink-0 opacity-70" aria-hidden />
            )}
            {isOpen ? (
              <FolderOpen className="size-4 shrink-0 text-primary/80" aria-hidden />
            ) : (
              <Folder className="size-4 shrink-0 text-muted-foreground" aria-hidden />
            )}
            <span className="truncate">{node.name}</span>
          </button>
          {isOpen && node.children && (
            <ul className="space-y-0.5">{node.children.map((child) => renderNode(child, depth + 1))}</ul>
          )}
        </li>
      )
    }

    return (
      <li key={node.path}>
        {/* 点当前文件不导航，语义为「回到本文件顶部」 */}
        <Link
          href={systemFileHref(slug, node.path)}
          scroll={false}
          data-path={node.path}
          tabIndex={isTabbable ? 0 : -1}
          onFocus={() => setFocusedPath(node.path)}
          aria-current={isActive ? 'page' : undefined}
          onClick={
            isActive
              ? (event) => {
                  event.preventDefault()
                  alignSystemPaneToTop()
                }
              : undefined
          }
          style={{ paddingLeft }}
          className={`type-meta flex w-full items-center gap-1.5 rounded-md py-1.5 pr-2 text-left font-mono transition-colors focus-visible:ring-2 focus-visible:ring-primary/40 focus-visible:outline-none ${
            isActive
              ? 'bg-primary/10 font-medium text-primary'
              : 'text-muted-foreground hover:bg-muted hover:text-foreground'
          }`}
        >
          <span className="inline-block size-3.5 shrink-0" aria-hidden />
          {getFileIcon(node.name)}
          <span className="truncate">{node.name}</span>
        </Link>
      </li>
    )
  }

  return (
    <nav
      ref={navRef}
      id="system-file-tree"
      aria-label="工程文件导航"
      onKeyDown={handleKeyDown}
      className="space-y-1"
    >
      <ul className="space-y-0.5">{tree.map((node) => renderNode(node, 0))}</ul>
    </nav>
  )
}
