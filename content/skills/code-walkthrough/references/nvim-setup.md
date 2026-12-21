# nvim 桥接

`scripts/reveal.sh` 把用户正在运行的 nvim 跳到 `path:line`。它通过 nvim 的 RPC socket 通信，不需要插件。

## 启用 socket

二选一：

1. 在正在运行的 nvim 里执行一次，不改配置：

   ```vim
   :call serverstart(expand('~/.cache/nvim/agent.sock'))
   ```

2. 持久化：加入 `~/.config/nvim/init.lua`：

   ```lua
   pcall(vim.fn.serverstart, vim.fn.stdpath('cache') .. '/agent.sock')
   ```

未设置 `XDG_CACHE_HOME` 时，`stdpath('cache')` 是 `~/.cache/nvim`。默认 socket 是 `${XDG_CACHE_HOME:-~/.cache}/nvim/agent.sock`。

## socket 发现顺序

1. 参数 `--socket PATH`
2. 环境变量 `WALKTHROUGH_NVIM_SOCK`
3. `$NVIM`（位于 nvim `:terminal` 内时设置，且必须是 socket）
4. 上面的默认路径

显式给出的 `--socket` 或 `WALKTHROUGH_NVIM_SOCK` 必须存在；脚本不会退而猜别的路径。

## 验证

```bash
bash "$SKILL_DIR/scripts/reveal.sh" --check
# nvim server: /home/<user>/.cache/nvim/agent.sock
```

## reveal 做什么

- 在当前 nvim 窗口打开文件，或聚焦已经显示该文件的窗口。
- 当前 buffer 有未保存修改导致 `:edit` 失败时，改为新开 split，不丢弃修改。
- 光标移到 `line`，居中（`zz`）并重绘。
- 不修改文件，不保存 buffer。

## 退出码与降级

| 退出码 | 含义 | Agent 动作 |
|---|---|---|
| 0 | 已跳转 | 继续当前停靠点 |
| 2 | 用法错误或行号参数非法 | 修正命令 |
| 3 | 找不到 nvim 服务 | 告诉用户一行启用方法，展示 `path:line` 和 20 行以内片段，记录 `reveal: inline`，下一个停靠点重试 |
| 4 | 文件不存在或行号越界 | 修正计划锚点，重跑 `verify-plan.py`，重试 |
| 5 | RPC 调用失败或超时 | 报一次错；按退出码 3 的方式降级为行内片段 |

不要从 Agent shell 新起一个 nvim：它会阻塞非交互 shell，而且打开的是用户没在看的第二个会话。

## 范围之外

不支持其他编辑器（zed、vscode）。导览流程保持与编辑器无关，只有 `reveal.sh` 是 nvim 专用的。
