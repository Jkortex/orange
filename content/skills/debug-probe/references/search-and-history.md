# 搜索与版本历史

## 1. 代码搜索

工具选择：

- IDE：符号搜索、引用查找、类型过滤，优先用于源码。
- `rg`/`ag`：全仓库快速文本搜索，适合跨文件。
- `grep -R`：环境里只有基础工具时使用。
- 文件查找：`fzf`、`fd`、系统搜索，用于按名字找文件。

配置：

- 先限制文件类型，例如 `-g '*.cpp' -g '*.h'`。
- 不要默认跳过二进制和大文件；需要时单独查。
- 注意生成代码、构建产物、缓存目录，避免误命中。

## 2. 搜索词

优先用：

- 用户可见的错误串、弹窗文字、日志片段。
- 唯一的部分串，不要求完整；代码里常拼接字符串。
- 功能名推测的源码命名：`input`、`controller`、`touch`、`export`、`rename`。
- 已知的文件名、资源 ID、配置键。
- 正则：`strn?cpy`、`printf\(.*\)`、`Set\w+Position`、`ColorGr[ae]y`。

注意：

- UI 文字可能被翻译，源码里不一定存在。
- 拼接字符串要搜片段，例如 `Hello ` 而不是 `Hello 42`。
- 命名太通用（`pos`）会命中过多；开发时就用可搜索的名字。

## 3. 搜索范围

按成本从低到高：

1. 源码和日志。
2. 配置和设置文件（用户目录、AppData、注册表）。
3. 资产和二进制文件（`strings`、十六进制编辑器）。
4. 数据库（可能需要专用工具）。
5. 项目文档、旧 bug 单、版本历史、内网 wiki。
6. 互联网。

不要只搜源码；文本、配置和资产也常是入口。

## 4. 互联网搜索

顺序：

1. 通用搜索引擎，精确错误串加引号。
2. 专用开发者社区（Stack Overflow、语言/框架官方论坛）。
3. 官方文档、FAQ、issue tracker、roadmap。
4. 内网 wiki、旧 bug 单、团队聊天记录。

常用运算符：

```text
-term            排除
"term"           精确匹配
term1 AND term2  同时出现
term1 OR term2   任一出现
filetype:pdf     文件类型
site:example.com 限定站点
intitle:term     标题包含
before:2024-01-01 / after:2024-01-01
```

停止条件：前 30–50 条或前两页无相关结果，就改查询或换渠道。不要手工翻几百条。

源码搜索：搜索引擎通常不索引代码；用 GitHub 搜索、仓库内搜索或克隆后本地搜索。

## 5. 版本历史

适用于“以前能用，现在坏了”。

步骤：

1. 问报告者/QA：最后一次正常是什么时候？从未正常过？
2. 在版本历史中找一个 good 版本和一个 bad 版本。
3. 大步伐逼近，再缩小步长；确认 bug 在区间内持续存在。
4. 用 `git bisect` 二分。

```bash
git bisect start
git bisect bad <bad-commit>
git bisect good <good-commit>
# 测试后
git bisect good   # 或 git bisect bad
git bisect reset
```

找到提交后：

- 逐项检查改动，必要时在提交内部再二分。
- 不要只信 commit message；看实际 diff。
- 不要整个回滚，除非紧急；尽量只撤问题部分，保留改进。
- 找作者要背景，可能知道被忽略的前提。

## 6. 向前看

- 检查当前版本之后的提交，也许别人已修。
- 查分支、hotfix、fork。
- 第三方产品：changelog、issue tracker、roadmap、源码仓库。
- 有源码时，优先升级到含修复的版本，或把修复 backport 回来。

## 7. 记录

`entrypoints.md` 或 `logs/search.md` 记录：

- 搜索词与范围
- 命中文件/链接
- good/bad 版本与 bisect 区间
- 排除项及依据
