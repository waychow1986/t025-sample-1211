# t025-sample-1211
AIDelivery Hub project: 067 T025 实测用的中性测试项目：一个记录待办事项的小工具

## todo-md：把待办文件整理成 Markdown 编号列表

`todo-md` 是一个只在本机运行的命令行小工具：读取一个纯文本文件（UTF-8），每行一条待办，跳过空行，按原顺序从 1 开始编号，以 Markdown 有序列表输出到终端（标准输出）。不联网，不修改输入文件，也不自己写出任何文件。

```
$ cat todo.txt
买牛奶

交水费
写周报
$ python3 todo-md.pyz todo.txt
1. 买牛奶
2. 交水费
3. 写周报
```

### 前提：需要 Python 3.8 或更新版本

本工具只用 Python 标准库，不需要安装任何第三方包，但电脑上要先装好 Python 3.8 或更新版本。

| 系统 | 安装方法 | 检查版本 |
| --- | --- | --- |
| Windows | 推荐从 [python.org](https://www.python.org/downloads/) 下载安装程序，它会同时装上 `py` 启动器。也可以从 Microsoft Store 安装 “Python 3.x”；这种安装没有 `py`，下文的 `py` 一律换成 `python`。 | `py --version`（Microsoft Store 安装：`python --version`） |
| macOS | 从 [python.org](https://www.python.org/downloads/) 下载安装程序，或用 Homebrew：`brew install python` | `python3 --version` |
| Linux | 用发行版的包管理器，例如 `sudo apt install python3`（Debian/Ubuntu）、`sudo dnf install python3`（Fedora） | `python3 --version` |

显示的版本号不低于 3.8 即可（例如 `Python 3.12.3`）。

### 获得工具

- 直接拷贝单文件 `todo-md.pyz`，放在任意目录即可，不需要安装；
- 或者在本仓库根目录生成：`python3 scripts/build_pyz.py`（Windows：`py scripts\build_pyz.py`），得到 `dist/todo-md.pyz`。

在源码目录中也可以不打包直接运行：`PYTHONPATH=src python3 -m todo_md <待办文件>`。

### 用法

```
python3 todo-md.pyz [--] <待办文件>      # macOS、Linux
py todo-md.pyz [--] <待办文件>           # Windows
```

- 必须且只能指定一个待办文件；不从标准输入读取（不支持 `cat todo.txt | todo-md`）。
- 文件名以 `-` 开头时，写在 `--` 之后，例如 `py todo-md.pyz -- -todo.txt`。
- `-h` 或 `--help` 显示帮助。

规则：

- 输入文件按 UTF-8 读取（开头的 BOM 会被忽略）；Windows 换行（CRLF）和 Unix 换行（LF）都可以。
- “空白”指半角空格、制表符、全角空格三种字符。只由空白组成的行算空行，跳过，不占编号；其他行去掉首尾空白后原样输出，行中间的空白保留，Markdown 特殊字符不转义。
- 输出固定为 UTF-8（不带 BOM），每行以 LF 结尾，不随系统、终端、代码页或区域设置改变。文件为空或全是空行时什么都不输出。
- 错误提示只写到标准错误，并指明是哪个文件或第几个参数、什么原因；错误提示中不出现文件里的待办内容。出错时不输出任何列表项。

### 退出状态

| 值 | 含义 |
| --- | --- |
| 0 | 成功（包括文件为空或全是空行、显示帮助） |
| 1 | 文件无法读取：不存在、是目录、不是普通文件、没有读取权限、读取出错、不是有效的 UTF-8 文本；或输出被下游程序提前关闭 |
| 2 | 用法错误：没指定文件、指定了多个文件、不支持的选项、用 `-` 表示标准输入 |

### 保存为文件或交给其他程序

- **macOS、Linux，以及 Windows 的 cmd**：直接重定向即可，例如 `python3 todo-md.pyz todo.txt > todo.md`（Windows cmd：`py todo-md.pyz todo.txt > todo.md`）。用 `|` 交给其他程序时，对方收到的也是原样的 UTF-8。
- **注意：Windows PowerShell 5.1（Windows 10/11 默认的 PowerShell）中，用 `>` 保存，或用管道把输出交给其他程序（`| Out-File`、`| Set-Content`，或接另一个外部程序）时，中文会乱码。** 原因是 PowerShell 5.1 先按控制台编码（简体中文系统上是代码页 936）把工具写出的 UTF-8 字节当作 GBK 解码，再按它自己的编码写出；这样得到的文件换编码打开也恢复不了。在终端里直接看结果不受影响。
- **在 Windows 上得到正确 UTF-8 文件的方法**（任选一种，照着做即可）：
  1. 用 cmd 执行重定向：
     ```
     cmd /c "py todo-md.pyz todo.txt > todo.md"
     ```
     这一句在 PowerShell 5.1 里也能直接用。需要接管道时，同样把整条命令放进 `cmd /c "…"` 中。
  2. 改用 PowerShell 7.4 或更新版本（`pwsh`，可从 Microsoft Store 安装，或运行 `winget install Microsoft.PowerShell`；在 `pwsh` 中运行 `$PSVersionTable.PSVersion` 检查版本）。它的 `>`，以及把输出接给另一个外部程序的 `|`，会原样保留外部程序输出的字节，直接用 `py todo-md.pyz todo.txt > todo.md` 即可。（接给 `Out-File`、`Set-Content` 等 PowerShell 命令时仍会重新解码，不要这样用。）
- **检查保存结果**：用 VS Code 等编辑器打开 `todo.md`，右下角的编码显示 “UTF-8”（不是 “UTF-8 with BOM” 或 “UTF-16”），中文正常。

### 开发

所有命令在仓库根目录执行，只用标准库，不访问网络：

```
python3 scripts/static_check.py src tests scripts                                  # 静态检查（按 Python 3.8 语法）
python3 scripts/build_pyz.py                                                        # 构建 dist/todo-md.pyz
PYTHONPATH=src python3 -m unittest discover -s tests/unit -t . -v                   # 单元测试
python3 -m unittest discover -s tests/e2e -t . -v                                   # 端到端用例
```

Windows、macOS 上的人工验收步骤见 `.ai-delivery/features/002-v1/plan.md` §5.1（输入文件 `docs/acceptance/ac1-todo.txt`，检查脚本 `scripts/check_ac1_output.py`）。
