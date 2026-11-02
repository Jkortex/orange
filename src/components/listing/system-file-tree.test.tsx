// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SystemFileTree } from './system-file-tree'
import type { FileTreeNode } from '@/lib/content'

beforeEach(() => {
  // jsdom 未实现 scrollIntoView（揭示激活项时调用）
  window.HTMLElement.prototype.scrollIntoView = vi.fn()
})

afterEach(() => {
  cleanup()
})

const mockTree: FileTreeNode[] = [
  { name: 'SYSTEM.md', path: 'SYSTEM.md', type: 'file', size: 100 },
  {
    name: 'internal',
    path: 'internal',
    type: 'directory',
    children: [
      {
        name: 'raft',
        path: 'internal/raft',
        type: 'directory',
        children: [
          { name: 'state.go', path: 'internal/raft/state.go', type: 'file', size: 50 },
        ],
      },
    ],
  },
  { name: 'go.mod', path: 'go.mod', type: 'file', size: 30 },
]

describe('SystemFileTree 树形文件导航', () => {
  it('正确渲染文件与目录结构', () => {
    render(<SystemFileTree tree={mockTree} slug="mini-raft" activePath="SYSTEM.md" />)

    expect(screen.getByText('SYSTEM.md')).toBeTruthy()
    expect(screen.getByText('go.mod')).toBeTruthy()
    expect(screen.getByText('internal')).toBeTruthy()
  })

  it('激活的文件带有 aria-current="page"', () => {
    render(
      <SystemFileTree tree={mockTree} slug="mini-raft" activePath="internal/raft/state.go" />,
    )

    const activeLink = screen.getByRole('link', { name: /state\.go/ })
    expect(activeLink.getAttribute('aria-current')).toBe('page')
  })

  it('点击文件夹可以折叠和重新展开', () => {
    render(<SystemFileTree tree={mockTree} slug="mini-raft" activePath="SYSTEM.md" />)

    const folderBtn = screen.getByRole('button', { name: /internal/ })
    // 初始 internal 是展开状态
    expect(screen.getByText('raft')).toBeTruthy()

    // 点击折叠
    fireEvent.click(folderBtn)
    expect(screen.queryByText('raft')).toBeNull()

    // 再次点击展开
    fireEvent.click(folderBtn)
    expect(screen.getByText('raft')).toBeTruthy()
  })

  it('点击当前已激活的文件不导航，语义为回到本文件顶部', () => {
    render(<SystemFileTree tree={mockTree} slug="mini-raft" activePath="SYSTEM.md" />)

    const activeLink = screen.getByRole('link', { name: /SYSTEM\.md/ })
    // fireEvent.click 返回 false 表示默认行为（导航）已被阻止
    expect(fireEvent.click(activeLink)).toBe(false)
  })

  it('点击其它文件照常导航', () => {
    render(<SystemFileTree tree={mockTree} slug="mini-raft" activePath="SYSTEM.md" />)

    expect(fireEvent.click(screen.getByRole('link', { name: /go\.mod/ }))).toBe(true)
  })

  it('键盘：↑↓ 移动焦点，←→ 折叠展开', () => {
    render(<SystemFileTree tree={mockTree} slug="mini-raft" activePath="SYSTEM.md" />)

    const nav = screen.getByRole('navigation', { name: '工程文件导航' })
    const systemLink = screen.getByRole('link', { name: /SYSTEM\.md/ })
    const internalBtn = screen.getByRole('button', { name: /internal/ })

    systemLink.focus()
    expect(document.activeElement).toBe(systemLink)

    fireEvent.keyDown(nav, { key: 'ArrowDown' })
    expect(document.activeElement).toBe(internalBtn)
    // 焦点项即树的 tab 停靠点
    expect(internalBtn.getAttribute('tabindex')).toBe('0')
    expect(systemLink.getAttribute('tabindex')).toBe('-1')

    // ← 折叠当前目录
    fireEvent.keyDown(nav, { key: 'ArrowLeft' })
    expect(screen.queryByText('raft')).toBeNull()

    // → 重新展开
    fireEvent.keyDown(nav, { key: 'ArrowRight' })
    expect(screen.getByText('raft')).toBeTruthy()

    // j/k 作为方向键别名
    fireEvent.keyDown(nav, { key: 'j' })
    expect(document.activeElement).toBe(screen.getByRole('button', { name: /raft/ }))
    fireEvent.keyDown(nav, { key: 'k' })
    expect(document.activeElement).toBe(internalBtn)
  })

  it('键盘：← 在子项上回到父目录', () => {
    render(<SystemFileTree tree={mockTree} slug="mini-raft" activePath="internal/raft/state.go" />)

    const nav = screen.getByRole('navigation', { name: '工程文件导航' })
    const stateLink = screen.getByRole('link', { name: /state\.go/ })
    stateLink.focus()

    fireEvent.keyDown(nav, { key: 'ArrowLeft' })
    expect(document.activeElement).toBe(screen.getByRole('button', { name: /raft/ }))
  })

  it('切换到被折叠目录内的文件时自动补开祖先目录', () => {
    const { rerender } = render(
      <SystemFileTree tree={mockTree} slug="mini-raft" activePath="SYSTEM.md" />,
    )

    fireEvent.click(screen.getByRole('button', { name: /internal/ }))
    expect(screen.queryByText('raft')).toBeNull()

    rerender(
      <SystemFileTree tree={mockTree} slug="mini-raft" activePath="internal/raft/state.go" />,
    )

    expect(screen.getByText('raft')).toBeTruthy()
    expect(screen.getByRole('link', { name: /state\.go/ }).getAttribute('aria-current')).toBe(
      'page',
    )
  })
})
