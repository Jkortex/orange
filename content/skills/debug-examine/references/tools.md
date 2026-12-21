# 工具选型

工具用来回答具体问题，不按“流行度”选。先写假设，再选能区分假设的工具。

| 问题 | 首选 | 备选 | 注意 |
|---|---|---|---|
| 内存越界/释放后使用 | ASan | Valgrind、dmalloc | 需要重编译或运行变慢 |
| 未定义行为 | UBSan | 编译器警告、静态分析 | 只覆盖实际执行的路径 |
| 数据竞争 | TSan | 加锁/串行化复测 | 可能漏报，需多跑 |
| 内存泄漏 | ASan、Valgrind | 平台内存分析器 | 先区分“增长”与“泄漏” |
| 崩溃现场 | 崩溃转储 + 符号 | 调试器附加 | 优化版需局部关优化 |
| 性能热点 | 采样 profiler | 插桩 profiler、计时日志 | 先测基线，再看火焰图 |
| 网络协议 | Wireshark | tcpdump、代理工具 | 加密流量需密钥或端点日志 |
| HTTP/API | 浏览器 DevTools | Postman、curl、Fiddler | 先手工复现请求 |
| GPU/渲染 | RenderDoc、PIX、Nsight | 验证层 | 先确认 draw call 顺序和输入 |
| 系统调用/文件 | strace | 平台 Process Monitor | 看失败返回值和 errno |
| 二进制/未知格式 | 十六进制编辑器 | `strings`、`file`、diff | 不要直接改二进制 |
| 代码搜索 | ripgrep/ag | IDE 搜索、grep | 注意拼接字符串和生成代码 |
| 最小复现 | Compiler Explorer、playground | 独立样例工程 | 确认能在另一台设备运行 |

## 使用原则

- 先用最轻的工具排除大范围，再上重型工具。
- 工具报告的是“哪里发生了”，不是“为什么发生”；仍要回到假设和实验。
- 任何 sanitizer/分析器都要先确认它能报出已知问题，否则可能是配置没生效。
- 性能工具先建立基线，同一数据、同一机器、同一构建配置再比较。
- 抓包/日志注意隐私和机密数据，外发前脱敏。

## 调试器基础能力

无论语言/平台，确认你掌握：

- 启动与附加进程
- 断点、条件断点、数据断点
- 单步：step over / step into / step out
- 调用栈与栈帧切换
- 变量、内存、寄存器查看
- 线程列表与切换
- 异常时中断
- 加载符号文件

## 命令行速查

```bash
# 进程与参数
ps aux | grep <name>

# 系统调用与失败原因
strace -f -e trace=file,network <cmd>

# 内核日志
dmesg | tail -50

# 端口与连接
ss -tlnp

# 打开的文件
lsof -p <pid>

# 二进制里的可读字符串
strings <file> | head -50

# 目录差异
diff -r <dir-a> <dir-b>
```

工具不存在时不要猜参数；先查手册或换工具。命令失败时区分“没找到问题”和“命令没跑对”。
