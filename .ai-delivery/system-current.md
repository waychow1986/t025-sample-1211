# 系统现状

本文只记录仓库代码中已有的事实，每条注明出处（仓库相对路径与行号）。依据：交付 DLV-20261211-EF9F0422789B V1（Feature 目录 `.ai-delivery/features/002-v1/`）发布后的代码。本次交付之前，仓库里只有 `README.md`（只写了项目名称），没有任何代码；以下内容全部由本次交付新增。

## 1. 系统概述

- 系统只有一个产品：命令行工具 `todo-md`。它读取一个纯文本文件（UTF-8），每行一条待办，跳过空行，按原顺序从 1 开始编号，以 Markdown 有序列表写到标准输出。出处：`src/todo_md/__init__.py:1`、`src/todo_md/cli.py:13-23`、`README.md:4-6`。
- 只在本机运行：没有界面，不联网，不修改输入文件，也不自己写出任何文件。出处：`README.md:6`；代码中没有网络调用，也没有对输入文件的写操作，只有 `open(path, "rb")`（`src/todo_md/cli.py:80`）。
- 没有服务、没有端口、没有数据库、没有外部集成。出处：`docs/dependencies.json:3-4`（`dependencies`、`secrets` 都是空数组），`docs/deployment.json:11`（`"exposed": false`）。
- 版本号：`1.0.0`。出处：`src/todo_md/__init__.py:4`。

## 2. 模块与目录

| 路径 | 作用 | 出处 |
| --- | --- | --- |
| `src/todo_md/__init__.py` | 包说明与版本号 `__version__ = "1.0.0"` | `src/todo_md/__init__.py:1-4` |
| `src/todo_md/__main__.py` | `python -m todo_md` 入口，调用 `cli.run()` | `src/todo_md/__main__.py:4-7` |
| `src/todo_md/cli.py` | 命令行层：解析参数、读文件、写标准输出与标准错误、决定退出状态 | `src/todo_md/cli.py:1` |
| `src/todo_md/core.py` | 纯函数层：解码、分行、去首尾空白、跳过空行、编号、渲染；只处理 `bytes` 与 `str`，不调用与操作系统、区域设置有关的接口 | `src/todo_md/core.py:1-3` |
| `scripts/build_pyz.py` | 把 `src/` 打包成单文件 `todo-md.pyz`（zipapp） | `scripts/build_pyz.py:1-3`、`scripts/build_pyz.py:23-33` |
| `scripts/static_check.py` | 静态检查：按 Python 3.8 语法解析并编译 `.py`，并要求每个文件第一条语句是 `from __future__ import annotations` | `scripts/static_check.py:1-6` |
| `scripts/check_ac1_output.py` | 人工验收用的检查脚本：检查重定向得到的文件是否与 AC1 的预期字节一致 | `scripts/check_ac1_output.py:1-4` |
| `docs/acceptance/ac1-todo.txt` | 人工验收用的输入文件（`买牛奶`、`交水费`、`写周报` 三行） | `docs/acceptance/ac1-todo.txt:1-3` |
| `tests/unit/` | 单元测试：`test_core.py`（core 各函数）、`test_cli.py`（`cli.main`） | `tests/unit/test_core.py`、`tests/unit/test_cli.py:1` |
| `tests/e2e/` | 端到端用例：先构建 `.pyz`，再以子进程按真实用法运行 | `tests/e2e/test_cli_e2e.py:1-6` |
| `deploy/Dockerfile` | 承载镜像（见 §8） | `deploy/Dockerfile:1-2` |
| `docs/dependencies.json`、`docs/deployment.json` | 依赖声明与部署声明 | 见 §5、§8 |

模块依赖方向：`__main__` → `cli` → `core`；`core` 不依赖其他模块。出处：`src/todo_md/__main__.py:4`、`src/todo_md/cli.py:9`、`src/todo_md/core.py`（无 import）。

## 3. 技术栈和版本

- 语言：Python，只用标准库，没有第三方依赖。出处：`README.md:22`；`src/todo_md/cli.py:4-9`、`src/todo_md/core.py` 的 import 只有标准库与本包；仓库中没有 `requirements*.txt`、`pyproject.toml`、`setup.py`。
- 支持的最低版本：Python 3.8（使用者需事先装好 3.8 或更新版本）。出处：`README.md:20-30`；静态检查按 3.8 语法解析：`scripts/static_check.py:15`、`scripts/static_check.py:54`。
- 每个 `.py` 文件开头是 `from __future__ import annotations`，注解不在运行时求值（`core.py` 的注解中写了 `list[str]`，靠这一行在 3.8 上可导入）。出处：`src/todo_md/core.py:5`、`src/todo_md/core.py:26`、`scripts/static_check.py:61-62`。
- 分发形式：zipapp 单文件 `todo-md.pyz`，解释器行 `/usr/bin/env python3`，入口 `todo_md.cli:run`；打包时排除 `__pycache__`、`.pyc`、`.pyo`。出处：`scripts/build_pyz.py:16-33`。没有按平台打包的单个可执行文件，也没有安装后的 `todo-md` 命令（没有打包元数据）。
- 承载镜像的基础镜像：`python:3.12-slim`。出处：`deploy/Dockerfile:3`。
- 目标操作系统：Windows、macOS、Linux。出处：`README.md:24-28`、`README.md:42-43`。

## 4. 命令

所有命令在仓库根目录执行，只用标准库，不访问网络。

| 用途 | 命令 | 出处 |
| --- | --- | --- |
| 运行工具（macOS、Linux） | `python3 todo-md.pyz [--] <待办文件>` | `README.md:42` |
| 运行工具（Windows） | `py todo-md.pyz [--] <待办文件>` | `README.md:43` |
| 不打包、在源码目录运行 | `PYTHONPATH=src python3 -m todo_md <待办文件>` | `README.md:37`、`src/todo_md/__main__.py:6-7` |
| 构建 | `python3 scripts/build_pyz.py [输出路径]`，缺省输出 `dist/todo-md.pyz`；多于一个参数时以 2 退出 | `scripts/build_pyz.py:3`、`scripts/build_pyz.py:13`、`scripts/build_pyz.py:36-43` |
| 静态检查 | `PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/todo-md-pycache" python3 scripts/static_check.py src tests scripts` | `.ai-delivery/features/002-v1/runtime/deployment.json`（`staticAnalysis`） |
| 构建并自检 | `python3 scripts/build_pyz.py "${TMPDIR:-/tmp}/todo-md-build/todo-md.pyz"`，再 `python3 "${TMPDIR:-/tmp}/todo-md-build/todo-md.pyz" --help` | 同上（`build`） |
| 单元测试 | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests/unit -t . -v` | 同上（`developerTests`） |
| 端到端用例 | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/e2e -t . -v` | 同上（`functionalTests`）；`docs/deployment.json:14-16`（`fullEndToEndCommands`） |
| 人工验收检查 | `python3 scripts/check_ac1_output.py <重定向得到的文件>`：全部满足时打印“通过”并以 0 退出，否则逐项打印“不通过：…”并以 1 退出；参数个数不对时以 2 退出 | `scripts/check_ac1_output.py:3-4`、`scripts/check_ac1_output.py:30-46` |

没有集成测试命令（没有外部集成）。出处：`.ai-delivery/features/002-v1/runtime/deployment.json`（无 `integrationTests`）、`docs/dependencies.json:3`。

## 5. 依赖和配置

- 外部依赖与密钥：无。出处：`docs/dependencies.json:1-5`。
- 工具本身不读取任何配置文件，也不读取任何环境变量；输出编码不随 `LC_ALL`、`LANG`、`PYTHONIOENCODING`、`PYTHONUTF8` 改变（标准输出直接写 UTF-8 字节）。出处：`src/todo_md/cli.py`（无 `os.environ`、无 `locale`）、`src/todo_md/cli.py:97`、`src/todo_md/cli.py:117`、`src/todo_md/cli.py:139`；端到端用例 `tests/e2e/test_cli_e2e.py:152`（`test_ac012_output_bytes_independent_of_locale_and_encoding`）。
- 外部域名只在构建承载镜像时使用（`registry-1.docker.io`、`auth.docker.io`、`production.cloudflare.docker.com`，拉取基础镜像）。出处：`docs/deployment.json:17-21`。
- 忽略规则：`.gitignore` 忽略 `__pycache__/`、`*.pyc`、`*.pyz`、`dist/`；`.dockerignore` 排除 `.git`、`.ai-delivery`、`__pycache__`、`*.pyc`、`dist`、`*.pyz`、`tests`、`docs`。出处：`.gitignore`、`.dockerignore`。

## 6. 接口

### 6.1 命令行接口（`todo-md`）

- 用法：`todo-md [--] <待办文件>`；程序名在提示中固定写作 `todo-md`。出处：`src/todo_md/cli.py:11-12`。
- 参数规则（从左到右检查，报第一个出错的位置；`--` 本身也计入位置）。出处：`src/todo_md/cli.py:36-55`。
  - 恰好一个参数且为 `-h` 或 `--help`：把帮助（用法、说明、参数、退出状态、保存为文件的示例）以 UTF-8 字节写到标准输出，退出状态 0。出处：`src/todo_md/cli.py:13-23`、`src/todo_md/cli.py:96-99`。`-h`/`--help` 与其他参数同时出现时按不支持的选项处理（`src/todo_md/cli.py:47-48`）。
  - `--` 之后的参数一律当作文件名。出处：`src/todo_md/cli.py:41-44`。
  - 单独的 `-`：报“第 N 个参数：不支持从标准输入读取，请指定一个待办文件”。不从标准输入读取。出处：`src/todo_md/cli.py:45-46`。
  - 其他以 `-` 开头的参数：报“第 N 个参数是不支持的选项；文件名以 - 开头时请写在 -- 之后”，不回显参数原值。出处：`src/todo_md/cli.py:47-48`。
  - 没有文件参数：报“未指定待办文件”；多于一个：报“只能指定一个待办文件（收到 N 个）”。出处：`src/todo_md/cli.py:51-54`。
- 读文件：先 `os.stat` 判断类型，只打开普通文件，用内置 `open(path, "rb")` 一次读入全部字节。出处：`src/todo_md/cli.py:69-83`。
- 输出：成功时把列表的 UTF-8 字节（不带 BOM）写到 `sys.stdout.buffer`，写一次后在同一处 `flush`；没有列表项时什么都不写。出处：`src/todo_md/cli.py:117-121`、`src/todo_md/cli.py:139`。
- 错误提示：只写到标准错误，格式为 `todo-md: 错误：<原因>`；用法错误另加一行用法。标准错误设置 `errors="backslashreplace"`，终端编码无法表示的字符不会让提示本身出错。错误提示中不出现文件里的内容。出处：`src/todo_md/cli.py:86-91`、`src/todo_md/cli.py:124-132`、`src/todo_md/core.py:11-15`。
- 文件错误的提示：`无法读取文件“<路径>”：<原因>`，原因为下列之一。出处：`src/todo_md/cli.py:58-66`、`src/todo_md/cli.py:75-78`、`src/todo_md/cli.py:110-115`。
  - `文件不存在`（`FileNotFoundError`，以及路径中间某一级不是目录的 `NotADirectoryError`）
  - `没有读取权限`（`PermissionError`）
  - `这是一个目录`
  - `不是普通文件`（例如 `/dev/null`、FIFO，不会阻塞）
  - `读取出错（<系统原因>）`（其他 `OSError`）
  - `不是有效的 UTF-8 文本`
- 退出状态。出处：`src/todo_md/cli.py:25-27`、`src/todo_md/cli.py:94-146`、`README.md:57-63`。

| 值 | 含义 |
| --- | --- |
| 0 | 成功，包括文件为空或全是空行、显示帮助 |
| 1 | 文件无法读取（上面六种原因之一）；或标准输出的读端已被关闭 |
| 2 | 用法错误：没有文件参数、多个文件参数、不支持的选项、用 `-` 表示标准输入 |

- 标准输出读端已关闭（`BrokenPipeError`）：`cli.main` 把异常原样抛出；`cli.run` 捕获后按 Python 官方文档 signal 模块“Note on SIGPIPE”的做法把标准输出改指向空设备，以 1 退出，不打印堆栈。出处：`src/todo_md/cli.py:135-146`。

### 6.2 内部模块接口（供单元测试与打包入口使用）

| 名称 | 签名与行为 | 出处 |
| --- | --- | --- |
| `core.WHITESPACE` | `" \t\u3000"`：“空白”的唯一定义（半角空格、制表符、全角空格） | `src/todo_md/core.py:7-8` |
| `core.InvalidEncodingError` | `ValueError` 子类，消息固定为“不是有效的 UTF-8 文本”，不带文件内容 | `src/todo_md/core.py:11-15` |
| `core.decode_input(data: bytes) -> str` | 按 `utf-8-sig` 严格解码（只去掉开头一个 BOM），失败时抛 `InvalidEncodingError` | `src/todo_md/core.py:18-23` |
| `core.split_lines(text: str) -> list[str]` | 只按 `\n` 分行，每行去掉末尾一个 `\r`（即只认 LF、CRLF） | `src/todo_md/core.py:26-29` |
| `core.extract_items(text: str) -> list[str]` | 每行 `strip(WHITESPACE)`，去掉后为空的行跳过，按原顺序返回 | `src/todo_md/core.py:32-39` |
| `core.render_markdown(items: list[str]) -> str` | 渲染为 `"{编号}. {待办}\n"` 的拼接，编号从 1 开始，不转义 | `src/todo_md/core.py:42-44` |
| `cli.main(argv: List[str], out: BinaryIO, err: TextIO) -> int` | 运行工具并返回退出状态；`out` 为字节流，`err` 为文本流 | `src/todo_md/cli.py:94-121` |
| `cli.run() -> NoReturn` | 进程入口：用 `sys.argv[1:]`、`sys.stdout.buffer`、`sys.stderr` 调用 `main` 并 `sys.exit` | `src/todo_md/cli.py:135-146` |

## 7. 数据模型与处理规则

没有持久化数据。输入是一个文件的字节，输出是标准输出的字节，处理规则如下。

- 编码：输入只接受 UTF-8，开头的一个 UTF-8 BOM 被去掉；其他编码（例如 GBK）按“不是有效的 UTF-8 文本”报错，以 1 退出。出处：`src/todo_md/core.py:18-23`、`src/todo_md/cli.py:113-115`。
- 分行：只有 LF 与 CRLF 算分行；单独的 CR、`\x0b`、`\x0c`、U+2028 等按普通文字保留在待办中。出处：`src/todo_md/core.py:26-29`；测试 `tests/unit/test_core.py:48`。
- 空白：只有半角空格、制表符、全角空格（U+3000）三种；U+00A0、零宽字符不算空白，保留。出处：`src/todo_md/core.py:7-8`；测试 `tests/unit/test_core.py:56`、`tests/unit/test_core.py:73-77`。
- 空行：去掉首尾空白后为空的行跳过，不占编号；其他行去掉首尾空白后原样输出，行中间的空白保留。出处：`src/todo_md/core.py:32-39`。
- 编号与格式：有序列表 `1. 待办`，编号从 1 开始连续，每行以 LF 结尾（不随系统改变），Markdown 特殊字符不转义；顺序与重复项都保留。出处：`src/todo_md/core.py:42-44`；测试 `tests/unit/test_core.py:86`、`tests/unit/test_core.py:100`。

## 8. 部署

- 平台部署声明只有一个服务 `todo-md`，用 `deploy/Dockerfile` 构建，不对外暴露。它是承载镜像，不是产品能力：镜像内只有构建好的 `/app/todo-md.pyz`，主进程是 `sleep infinity`，不提供端口或任何服务。出处：`docs/deployment.json:3-13`、`deploy/Dockerfile:1-2`、`deploy/Dockerfile:15`。
- 镜像构建时运行 `build_pyz.py` 生成 `/app/todo-md.pyz`，执行一次 `--help` 自检，然后删除 `/app/src` 与 `/app/scripts`；镜像以 UID 10001 运行。出处：`deploy/Dockerfile:5-13`。
- 端到端用例在仓库检出中直接构建并运行工具，不经过这个容器，也不使用 `AIDH_SERVICE_*_URL`。出处：`tests/e2e/test_cli_e2e.py:1-6`、`tests/e2e/test_cli_e2e.py:26-36`。

## 9. 约定

- 每个 `.py` 文件的第一条语句（模块文档字符串之后）必须是 `from __future__ import annotations`，并且必须符合 Python 3.8 语法；由 `scripts/static_check.py` 检查。出处：`scripts/static_check.py:30-63`。
- 运行时需要求值的类型用 `typing.List` 等写法，不用 3.9 才支持的 `list[...]`（`cli.py` 用 `typing`，`core.py` 只在注解中写 `list[str]`）。出处：`src/todo_md/cli.py:7`、`src/todo_md/core.py:26`、`src/todo_md/core.py:32`、`src/todo_md/core.py:42`。
- 参数错误的提示只写“第几个参数”，不回显参数原值；文件错误的提示写路径和原因，不出现文件内容。出处：`src/todo_md/cli.py:37`、`src/todo_md/cli.py:45-48`、`src/todo_md/core.py:11-15`。
- 列表只写到标准输出，错误提示只写到标准错误；出错时标准输出为空。出处：`src/todo_md/cli.py:101-121`。
- 构建与测试不把字节码写进仓库（`PYTHONDONTWRITEBYTECODE=1` 或 `PYTHONPYCACHEPREFIX`）。出处：`.ai-delivery/features/002-v1/runtime/deployment.json`、`deploy/Dockerfile:9`。

## 10. 只供测试的入口与开关

- 产品代码中没有只供测试的入口、开关或环境变量，也没有造数接口。出处：`src/todo_md/cli.py`、`src/todo_md/core.py`（无环境变量读取、无隐藏参数）。
- 单元测试直接调用 `cli.main(argv, out, err)`，`out` 用 `io.BytesIO`、`err` 用 `io.StringIO`，在临时目录造文件。出处：`tests/unit/test_cli.py:1`、`tests/unit/test_cli.py:15-31`。
- `cli` 用内置 `open(path, "rb")` 打开文件，单元测试通过 `unittest.mock.patch("todo_md.cli.open", ..., create=True)` 模拟打开时的权限错误、读取中途出错等。出处：`src/todo_md/cli.py:80`、`tests/unit/test_cli.py:143-168`。
- 端到端用例在 `tempfile.TemporaryDirectory()` 中构建 `.pyz` 和造输入文件，结束后删除；子进程环境去掉 `PYTHONIOENCODING`、`PYTHONUTF8`、`LC_ALL`、`LANG` 后按需再设置；每次运行超时 5 秒。出处：`tests/e2e/test_cli_e2e.py:20`、`tests/e2e/test_cli_e2e.py:26-73`。
- 以 root 运行时造不出“没有读取权限”，对应的端到端用例会跳过并注明。出处：`tests/e2e/test_cli_e2e.py:211-213`。
- 人工验收用的输入文件和检查脚本：`docs/acceptance/ac1-todo.txt`、`scripts/check_ac1_output.py`（只检查文件开头没有 UTF-8/UTF-16 BOM、能按 UTF-8 解码、与 `1. 买牛奶\n2. 交水费\n3. 写周报\n` 逐字节相同）。出处：`scripts/check_ac1_output.py:11-27`。

## 11. 已知限制

- 需要使用者事先装好 Python 3.8 或更新版本；没有按平台打包的可执行文件。出处：`README.md:20-30`。
- 测试只在 Python 3.12（Linux）上运行；3.8 兼容性只由 `scripts/static_check.py` 的语法检查保证。出处：`deploy/Dockerfile:3`、`scripts/static_check.py:15`、`scripts/static_check.py:54`。
- Windows PowerShell 5.1 中用 `>` 重定向或用管道把输出交给其他程序时，PowerShell 会按控制台编码重新解码，中文会乱码（原因在 shell，工具写出的字节不变）。README 给出两种得到正确 UTF-8 文件的方法：`cmd /c "py todo-md.pyz todo.txt > todo.md"`，或改用 PowerShell 7.4 及以上。出处：`README.md:65-76`。
- 不支持从标准输入读取、不支持一次处理多个文件、不支持 UTF-8 以外的输入编码。出处：`src/todo_md/cli.py:45-46`、`src/todo_md/cli.py:53-54`、`src/todo_md/core.py:18-23`。
- 单独的 CR、U+2028 等字符原样留在列表项里，终端显示时可能错乱。出处：`src/todo_md/core.py:26-29`。
