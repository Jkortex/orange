// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { stubBrowserApis, unstubBrowserApis } from '@/components/test-utils/stub-browser-apis'
import { SystemFilePalette } from './system-file-palette'

const push = vi.hoisted(() => vi.fn())

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push }),
}))

beforeEach(() => {
  stubBrowserApis()
  push.mockClear()
})

afterEach(() => {
  cleanup()
  unstubBrowserApis()
})

const filePaths = ['cmd/gateway/main.go', 'internal/orders/service.go', 'README.md']

describe('SystemFilePalette 工程文件跳转', () => {
  it('列出全部文件，输入后按路径过滤', () => {
    render(
      <SystemFilePalette slug="mini-raft" filePaths={filePaths} open onOpenChange={() => {}} />,
    )

    expect(screen.getAllByRole('option')).toHaveLength(3)

    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'service' } })
    const options = screen.getAllByRole('option')
    expect(options).toHaveLength(1)
    expect(options[0].textContent).toContain('internal/orders/service.go')
  })

  it('↑↓ 选择后回车打开对应文件并关闭弹层', () => {
    const onOpenChange = vi.fn()
    render(
      <SystemFilePalette
        slug="mini-raft"
        filePaths={filePaths}
        open
        onOpenChange={onOpenChange}
      />,
    )

    const input = screen.getByRole('combobox')
    fireEvent.keyDown(input, { key: 'ArrowDown' })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(push).toHaveBeenCalledWith('/systems/mini-raft/internal/orders/service.go', {
      scroll: false,
    })
    expect(onOpenChange).toHaveBeenCalledWith(false)
  })

  it('无匹配时给出空态提示', () => {
    render(
      <SystemFilePalette slug="mini-raft" filePaths={filePaths} open onOpenChange={() => {}} />,
    )

    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'zzz' } })
    expect(screen.queryAllByRole('option')).toHaveLength(0)
    expect(screen.getByText('没有匹配的文件')).toBeTruthy()
  })
})
