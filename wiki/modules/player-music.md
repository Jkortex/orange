---
sources:
  - src/components/player/player-provider.tsx
  - src/components/player/album-card.tsx
  - src/components/player/album-track-list.tsx
  - src/components/chrome/player-bar.tsx
  - src/components/chrome/player-bar-loader.tsx
  - src/app/layout.tsx
  - src/app/music/page.tsx
  - src/app/music/[slug]/page.tsx
  - src/lib/content.ts
  - src/lib/format.ts
  - src/lib/floating-stack.ts
verified: sha256:183246baf7ae4f2a66e039889feea6ca9dee878d53999fd27855a4370cf454dc
commit: 93f8f41
generated: 2026-11-22
---

# 播放器与音乐

## 不可破坏的规则

- 全站只有 [`PlayerProvider`](../../src/components/player/player-provider.tsx) 创建 `Audio`
- 任何组件都通过 `usePlayer()` / `usePlayerState()` / `usePlayerPlayback()` 操作播放
- `PlayerProvider` 挂在根布局，页面切换不重建音频，播放不中断
- 队列为空时不渲染播放条，也不留常驻底部空白

## 状态结构

Provider 把值拆成三个 Context，避免 `timeupdate` 让所有消费者重渲染：

| Context | 内容 | 典型消费者 |
| --- | --- | --- |
| State | `queue`、`index`、`playing` | 播放条、专辑卡、浮动栈 |
| Time | `currentTime`、`duration`、`volume`、`muted` | 进度条、音量控件 |
| Actions | `playAlbum`、`toggle`、`next`、`prev`、`seekTo`、`setVolume`、`toggleMute`、`clear` | 各处交互 |

`usePlayer()` 合并三个 Context，适合不介意重渲染的组件；
高频组件优先用拆分后的 hook。

## 音频生命周期

- 挂载时创建一个 `Audio`，注册 `ended`、`timeupdate`、`loadedmetadata`、
  `durationchange`、`error`
- 曲目变化时只在 `file` 真正变化时赋 `src`：浏览器对同值赋值也会重载媒体、进度归零
- `playing` 变化只调用 `play()` / `pause()`；自动播放被拦截时降级为暂停，不抛错
- 加载/解码失败停在暂停态，保留队列与位置，不静默跳歌
- 卸载时移除监听并暂停

## 音量与持久化

- 音量 0 即静音表现；从 0 拉起会取消静音
- 取消静音时音量若为 0，恢复上一次非零音量
- 音量/静音存 `localStorage['player-volume']`；队列**不持久化**（刷新即清空，刻意设计）
- localStorage 不可用时静默降级为本次会话生效

## 专辑队列

[`useAlbumQueue()`](../../src/components/player/player-provider.tsx) 给曲目补上封面与艺术家，
供播放条展示；队列比较用 `isQueueMatch()`：

- 比较 `file` 序列，不做引用比较
- 跨页面/跨组件实例入队后引用必不相等，引用比较会让「当前专辑」判断失效

## 播放条

[`player-bar.tsx`](../../src/components/chrome/player-bar.tsx) 是 fixed 底部栏（z-50）：

- 封面、标题、艺术家、播放/暂停、上一首/下一首
- 进度条可拖动，时间用 `formatTime()`（未知时长显示 `--:--`，不编造数字）
- 音量滑杆、静音、关闭（清空队列）
- 队列为空时整个组件不渲染

[`player-bar-loader.tsx`](../../src/components/chrome/player-bar-loader.tsx) 负责底部占位：
播放条不占文档流，footer 不会被覆盖；无队列时占位为零，不留空白。

右下角浮动控件栈会通过 `useOptionalPlayerIndex()` 检测播放条，自动抬高避让。

## 音乐内容模型

- 一篇 Markdown = 一张专辑，frontmatter 里的 `tracks` 顺序就是播放队列
- `musicSchema` 要求 `artist` 与至少 1 首 `tracks`；`file` / `cover` 允许完整 `https://` URL
- 音频与封面通常放 `public/media/music/`，内容文件只存路径引用
- `/music` 是专辑网格，[`AlbumCard`](../../src/components/player/album-card.tsx) 可直接播放，
  不必进入详情
- `/music/<slug>` 展示封面、艺术家、年份、曲目数，
  [`AlbumTrackList`](../../src/components/player/album-track-list.tsx) 负责选曲与当前曲高亮

## 测试

- 用 [`test-utils/mock-audio.ts`](../../src/components/test-utils/mock-audio.ts) 替换 `Audio`
- DOM 测试第一行加 `// @vitest-environment jsdom`
- jsdom 没有媒体实现，不要断言真实播放进度；断言状态与调用序列
- `player-provider.test.tsx` 覆盖队列、切歌、音量、静音、错误降级等边界

## 注意事项

- 禁止在组件里 `new Audio()`；否则会出现多个音频同时播放、切页中断
- 新增播放相关 UI 时优先复用 `usePlayerPlayback()`，不要自己维护第二份播放状态
- 队列不持久化是有意为之；需要「继续播放」要先设计存储与恢复策略
- 播放条的底部占位只能由 `PlayerBarLoader` 负责，页面和 footer 不要自行加 padding
