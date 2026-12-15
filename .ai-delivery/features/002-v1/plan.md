# 待办导出 · 命令行小工具 编码计划

依据：已确认意图第 2 版、`spec.md`（按退回意见修订后的版本，含 FR-015 与“空白”的统一定义）。项目没有 `.ai-delivery/system-current.md`，仓库中只有 `README.md`，本次全部为新建。

## 1. 总体做法与关键决定

| 决定 | 做法 | 理由（指回需求） |
| --- | --- | --- |
| 实现语言 | Python 3，只用标准库，零第三方依赖 | 三平台都能运行（FR-013、Q3）；不联网（FR-012），安装和测试都不需要下载任何包；Agent Pod 预装 Python 3.12，可以直接实测。 |
| 最低版本 | Python 3.8 及以上 | 3.6 起 Windows 控制台输出走宽字符接口（PEP 528），是 FR-015“终端不乱码”的前提；3.8 是目前各系统常见安装的下限。代码不使用 3.9 及以后的语法，由静态检查按 3.8 语法解析来把关（见 §6）。 |
| 分发形态 | 标准库 `zipapp` 打成单文件 `todo-md.pyz`，用 `python3 todo-md.pyz <文件>`（Windows 用 `py todo-md.pyz <文件>`）运行；也可以在源码目录用 `python3 -m todo_md <文件>` 运行 | 满足前置条件“已安装本工具”的最简单做法：拷一个文件就算装好，不需要构建后端，也不需要包管理器。 |
| 命令名 | `todo-md` | 用法提示和错误提示的前缀；规格把措辞交给编码自定（spec 第 50 行）。 |
| 读取方式 | 一次性按字节读入整个文件，校验并解码成功后，才生成整段输出 | 失败时标准输出不会出现半截列表（FR-009、不变量“不会出现输出了一半的列表”）。 |
| 输出方式 | 先把整段 Markdown 按 UTF-8（无 BOM）编码成字节，再一次写入 `sys.stdout.buffer`；行尾在所有系统上统一用 LF | FR-015：不经过随区域设置变化的文本层。重定向或接管道时得到的字节在三种系统上相同（FR-013、AC-012）。在 Windows 控制台上，CPython 的 `sys.stdout.buffer` 接受 UTF-8 字节并转成 `WriteConsoleW` 调用，所以不受代码页 936 影响（见风险 R2）。 |
| 错误输出 | 写到标准错误，经 Python 的文本层输出（`errors=backslashreplace`） | FR-011、A-3。只含路径和原因，不含文件内容（FR-014）。 |

拿不准、但不改变产品行为的技术点，由我按下面的方式定下，实现报告里照此列出（“实现中自定的事项”）：

- **退出状态**：`0` 表示成功，包括空文件、全是空行、`-h/--help`；`1` 表示文件问题（不存在、是目录、不是普通文件、没有权限、读取出错、不是有效的 UTF-8）；`2` 表示用法错误（没给文件、给了多个文件、未知选项、用 `-` 表示标准输入）。规格只要求失败时退出状态非零，这里区分 1 和 2 是命令行工具的惯例。
- **分行**：只把 LF 和 CRLF 当作分行（FR-008）。每行去掉末尾的一个 CR 之后，单独出现的 CR 以及 `\x0b`、`\x0c`、U+2028 等字符都按普通文字保留。这是因为规格“领域术语”把空白限定为三种字符，分行限定为 LF/CRLF，所以不用 `str.splitlines()`（它会把这些字符也当成分行）。
- **BOM**：用 `utf-8-sig` 解码，只去掉文件开头的一个 BOM（A-2）。
- **帮助**：参数恰好是 `-h` 或 `--help` 时，把用法写到标准输出，以 0 结束。
- **`--`**：`--` 之后的参数一律当作文件名，用来支持以 `-` 开头的文件名。

## 2. 改哪些文件，按什么顺序

实现按下面的顺序进行。每完成一步，就按对应的验收标准在本地提交一次。`docs/dependencies.json`、`docs/deployment.json`、`.ai-delivery/features/002-v1/runtime/deployment.json` 由本计划写出，实现中不改，需要改时以 `replan` 结束。

| 步骤 | 文件（全部新建，`README.md` 除外） | 内容 | 对应 |
| --- | --- | --- | --- |
| 1 | `.gitignore` | 忽略 `__pycache__/`、`*.pyc`、`*.pyz`、`dist/` | 卫生 |
| 1 | `scripts/static_check.py` | 静态检查：按 Python 3.8 语法（`ast.parse(..., feature_version=(3, 8))`）解析给定目录下的全部 `.py` 文件，再用 `compile()` 编译一遍；有任何错误就以非零退出，并指出是哪个文件、哪一行 | 最低版本决定 |
| 1 | `scripts/build_pyz.py` | 用 `zipapp.create_archive` 把 `src/` 打成 `.pyz`，排除 `__pycache__`，入口为 `todo_md.cli:run`，解释器行为 `/usr/bin/env python3`。参数是输出路径，缺省为 `dist/todo-md.pyz` | 分发形态 |
| 2 | `src/todo_md/__init__.py`、`src/todo_md/__main__.py` | 包、`python -m todo_md` 入口（调用 `cli.run()`） | FR-001 |
| 2 | `src/todo_md/core.py` | 纯函数：解码、分行、去空白、跳过空行、编号、渲染（契约见 §3.2） | FR-004～FR-008、FR-010；AC1、AC2、AC3、AC-005、AC-006、AC-007、AC-010 |
| 2 | `tests/__init__.py`、`tests/unit/__init__.py`、`tests/unit/test_core.py` | `core` 的单元测试（先写测试） | 同上 |
| 3 | `src/todo_md/cli.py` | 解析参数，检查并读取文件，把错误写到标准错误，用字节写出结果，设置退出状态（契约见 §3.1） | FR-001～FR-003、FR-009、FR-011、FR-012、FR-014、FR-015；AC4、AC-008、AC-009、AC-011 |
| 3 | `tests/unit/test_cli.py` | 调用 `cli.main(argv, stdout_bytes, stderr)`，在临时目录里造文件。读取中途出错的情况用一个读到一半就抛 `OSError` 的文件对象模拟（公开入口无法稳定造出这种情况） | 同上，另含“读取过程中出错” |
| 4 | `tests/e2e/__init__.py`、`tests/e2e/test_cli_e2e.py` | 端到端：先用 `scripts/build_pyz.py` 在 `TMPDIR` 中构建 `.pyz`，再以子进程按真实用法运行，对标准输出的原始字节、标准错误和退出状态逐条断言（见 §5） | AC1～AC4、AC-005～AC-012（Linux 部分） |
| 5 | `deploy/Dockerfile`、`.dockerignore` | 平台部署声明要求的承载镜像（见 §4、风险 R1） | 平台约束 |
| 6 | `README.md` | 在现有项目名下追加：安装（拷贝 `.pyz`，要求 Python 3.8+）、用法、退出状态、示例 | US-001、US-002 |

## 3. 接口契约

本工具没有网络接口、没有服务之间的调用、没有持久化数据，因此**没有 HTTP 路径、请求或响应字段，也没有数据模型或数据迁移**。它对外的契约就是命令行契约，下面写到字段级。契约的权威位置是本节，`README.md` 写同样的内容给使用者看。

### 3.1 命令行契约（`todo-md`）

调用方式：`python3 todo-md.pyz [--] <待办文件>`，或在源码目录运行 `python3 -m todo_md [--] <待办文件>`。

**参数**（组织约定“不合要求的参数不静默忽略、指明是哪个参数”的精神按 spec A-5 落实在这里）：

| 输入 | 处理 | 标准输出 | 标准错误 | 退出状态 |
| --- | --- | --- | --- | --- |
| 恰好一个文件参数，文件可读、是有效的 UTF-8 | 生成列表 | 列表（见下文“输出格式”），没有非空行时什么都不输出 | 无 | 0 |
| 恰好一个参数，且是 `-h` 或 `--help` | 显示帮助 | 用法说明 | 无 | 0 |
| 没有参数 | 立即报错，不读标准输入 | 无 | `todo-md: 错误：未指定待办文件` 和用法行 | 2 |
| `--` 之后，或去掉选项后，有两个及以上文件参数 | 报错 | 无 | `todo-md: 错误：只能指定一个待办文件（收到 N 个）` 和用法行 | 2 |
| 参数 `-`（出现在 `--` 之前） | 报错，不读标准输入 | 无 | `todo-md: 错误：不支持从标准输入读取，请指定一个待办文件` 和用法行 | 2 |
| 其他以 `-` 开头的参数（出现在 `--` 之前） | 报错，不回显参数原值 | 无 | `todo-md: 错误：不支持选项参数；文件名以 - 开头时请写在 -- 之后` 和用法行 | 2 |
| 文件不存在 | 报错 | 无 | `todo-md: 错误：无法读取文件“<路径>”：文件不存在` | 1 |
| 路径是目录 | 报错 | 无 | `todo-md: 错误：无法读取文件“<路径>”：这是一个目录` | 1 |
| 路径存在，但不是普通文件（设备、管道等） | 先用 `os.stat` 判断，**不打开**这类路径，所以不会阻塞 | 无 | `todo-md: 错误：无法读取文件“<路径>”：不是普通文件` | 1 |
| 没有读取权限 | 报错 | 无 | `todo-md: 错误：无法读取文件“<路径>”：没有读取权限` | 1 |
| 读取过程中出现其他 `OSError` | 报错，原因只写错误类别（`strerror`），不写文件内容 | 无 | `todo-md: 错误：无法读取文件“<路径>”：读取出错（<系统给出的原因>）` | 1 |
| 文件内容不是有效的 UTF-8 | 报错，不写出错字节的值或位置附近的内容 | 无 | `todo-md: 错误：无法读取文件“<路径>”：不是有效的 UTF-8 文本` | 1 |

- 用法行：`用法：todo-md [--] <待办文件>`。
- `<路径>` 按使用者给出的写法原样显示（FR-009 要求指明文件，FR-014 允许显示路径）。错误提示中不出现文件内容（FR-014、AC-009）。
- 每次运行只写一条错误提示（再加用法行），并且只写到标准错误（FR-011）。
- 以上错误提示的措辞是自定事项，实现报告中按最终措辞列出。验收只依据“写到标准错误、指明文件或参数、说明原因、退出状态非零、标准输出为空”来判定。

**输出格式**（成功时，FR-003、FR-005、FR-007、FR-015、A-4）：

- 字节流是 UTF-8 编码，不带 BOM，不随操作系统、终端、代码页、`LANG`/`LC_ALL`、`PYTHONIOENCODING` 改变。
- 第 k 行（k 从 1 开始）是 `"{k}. {第 k 条待办}"` 加 LF。编号后面是一个英文句点和一个半角空格。最后一行同样以 LF 结尾。列表前后不加标题或空行。
- 没有待办时，输出 0 个字节。

### 3.2 内部模块契约（`src/todo_md/core.py`，供单元测试使用）

| 函数 | 输入 | 输出 / 异常 | 规则 |
| --- | --- | --- | --- |
| `decode_input(data: bytes) -> str` | 文件的全部字节 | 解码后的文本；不是有效的 UTF-8 时抛出 `InvalidEncodingError`（`ValueError` 的子类，消息里不带内容） | `utf-8-sig` 严格解码，只去掉开头的一个 BOM（A-2） |
| `split_lines(text: str) -> list[str]` | 文本 | 各行，不含行尾符 | 只按 `\n` 切分，每行去掉末尾的一个 `\r`。文件以 LF 结尾时，最后的空段由后续规则当作空行跳过（FR-008、AC-006） |
| `WHITESPACE = " \t　"` | — | — | spec“领域术语 · 空白”的唯一定义，FR-006 和 FR-007 共用这一个常量（A-6） |
| `extract_items(text: str) -> list[str]` | 文本 | 待办列表 | 对每行做 `line.strip(WHITESPACE)`，结果为空的跳过，其余按原顺序保留，中间的空白不动（FR-004、FR-006、FR-007、AC-005） |
| `render_markdown(items: list[str]) -> str` | 待办列表 | Markdown 文本 | 按 §3.1“输出格式”拼接，不做转义（FR-005、AC-010） |
| `cli.main(argv, out: BinaryIO, err: TextIO) -> int` | 参数（不含程序名），标准输出的字节流，标准错误 | 退出状态 | 按 §3.1 处理；成功时只调用一次 `out.write(bytes)` |
| `cli.run() -> NoReturn` | — | — | 用 `sys.argv[1:]`、`sys.stdout.buffer`、`sys.stderr` 调用 `main`，再以它的返回值退出。写标准输出时遇到 `BrokenPipeError`（例如接 `| head`）不打印堆栈，以 1 退出 |

## 4. 依赖与部署声明

### 4.1 外部依赖（`docs/dependencies.json`）

**无外部依赖**，`dependencies` 和 `secrets` 都是空数组。依据：需求原文写明“不需要联网”，spec 的“依赖”一节写“无外部系统或在线服务依赖”。因为没有依赖，所以没有探测脚本、IaC 或共享隔离脚本，也不需要任何 `AIDH_DEP_*` 或 `AIDH_SECRET_*` 变量。仓库中原本没有任何连接信息或密钥。

### 4.2 部署声明（`docs/deployment.json`）

本产品是在使用者本机运行的命令行工具，没有服务。平台的部署声明要求至少有一个服务（`runtime/candidate.md`），所以只声明一个**承载镜像**：

- 服务 `todo-md`：构建上下文 `.`，构建文件 `deploy/Dockerfile`；不声明 `port` 和 `healthPath`，`exposed: false`。
- `deploy/Dockerfile`：基础镜像 `python:3.12-slim`，把 `src/` 和 `scripts/build_pyz.py` 复制进去，构建出 `/app/todo-md.pyz`，设置 `USER 10001`，主进程为 `sleep infinity`。平台按“进程存活”判断它健康。
- 这个容器不对外提供任何能力，也不运行工具本身，只用来满足平台的部署流程，并证明 `.pyz` 能在干净的 Linux 镜像中构建出来。它不改变任何产品行为（见风险 R1）。
- `externalDomains`：构建时需要从 Docker Hub 拉取基础镜像，因此声明 `registry-1.docker.io`、`auth.docker.io`、`production.cloudflare.docker.com`（`stages: ["build"]`）。运行和测试时不访问任何外部域名。
- `fullEndToEndCommands`：项目的全量端到端用例，目前就是本次的端到端用例，命令与 §6 的 `functionalTests` 相同。
- `testIdentities`：**不声明**。本工具没有账号，也没有造数令牌，端到端用例不需要任何测试身份。
- `operations.errorLogRules`：**不声明**。部署出来的容器只运行 `sleep`，不写任何日志；工具本身的错误提示只出现在使用者本机终端的标准错误中，不进入任何日志系统（FR-014）。

## 5. 可测性约定

| 项 | 约定 |
| --- | --- |
| 接口契约的位置 | 本计划 §3（权威），`README.md`（给使用者看） |
| 无障碍角色与可见名称 | 不适用：没有界面（spec“观感检查点”） |
| 造数与清理 | 端到端用例和单元测试在 `tempfile.TemporaryDirectory()`（位于 `TMPDIR`）中自己生成输入文件，测试结束后自动删除。不需要测试环境专用的造数入口，也不新增任何为测试服务的产品能力 |
| 测试身份 | 无（`testIdentities` 不声明） |
| 公开观察点 | 只有三个：标准输出的**原始字节**、标准错误的文本、退出状态（取值见 §3.1：0、1、2） |
| 端到端用例怎么运行 | 在仓库的全新检出中执行 §6 的 `functionalTests` 命令，不需要事先安装任何东西。用例先用 `scripts/build_pyz.py` 在 `TMPDIR` 中构建 `.pyz`，再用当前的 `python3` 以子进程运行它。用例之间互不依赖，可以重复执行，不访问测试环境中的容器（本产品没有可以访问的服务） |

**验收标准与证明方式：**

| 验收标准 | 端到端用例（`tests/e2e/test_cli_e2e.py`）的断言 | 单元测试 |
| --- | --- | --- |
| AC1 | 三行中文输入，标准输出的字节等于 `"1. 买牛奶\n2. 交水费\n3. 写周报\n".encode("utf-8")`，退出状态为 0 | `extract_items`、`render_markdown` |
| AC2 | 中间夹一个空行，输出恰好两行，编号为 1、2 | 同上 |
| AC3 | 首尾带空白、含全角标点的中文行：标准输出按 UTF-8 严格解码成功，每项文字与预期逐字相同，开头没有 `EF BB BF` | 同上 |
| AC4 | 文件不存在：退出状态非零，标准输出为空字节，标准错误含该路径和“不存在” | `cli.main` |
| AC-005 | 只含半角空格、只含制表符、只含全角空格、三者混合的行都被跳过；首尾的全角空格被去掉；行中间的空白保留；首尾的 U+00A0 保留 | `WHITESPACE` 常量和 `extract_items` |
| AC-006 | 同样三行分别用 LF、CRLF、最后一行无换行三种写法，输出字节完全相同，且不含 `\r` | `split_lines` |
| AC-007 | 空文件、只有空行（含只有空白的行）的文件：输出 0 字节，退出状态为 0 | `extract_items` |
| AC-008 | 不给参数、给两个文件：子进程的标准输入接一个**永不结束的管道**，并设 5 秒超时，断言工具立即退出、退出状态非零、标准输出为空 | `cli.main` |
| AC-009 | 目录、权限 000 的文件、非 UTF-8 文件（例如 GBK 编码的“买牛奶”）：退出状态非零，标准输出为空，标准错误指明路径和原因，且不含文件中的文字。以 root 运行时无法造出“没有权限”，权限用例会以 `skipTest` 注明并显示在输出中；当前 Pod 以 UID 10001 运行 | `cli.main`，另含“读取中途出错”的模拟 |
| AC-010 | `*重要*`、`# 标题` 原样输出；运行前后输入文件的字节和修改时间都不变 | `render_markdown` |
| AC-011 | 成功时标准输出只有列表项；失败时列表项不出现在标准输出中，错误提示只在标准错误中 | `cli.main` |
| AC-012 | 用 `LC_ALL=C`、`LANG=C`、`PYTHONIOENCODING=gbk`、`PYTHONUTF8=0` 运行，输出的字节与 AC1 完全相同（证明输出不随区域和编码设置改变）。**Windows、macOS 上的运行结果，以及三种系统默认终端里的显示效果，在平台的 Linux 环境中做不了**，见风险 R2 | — |

## 6. 开发者命令（`.ai-delivery/features/002-v1/runtime/deployment.json`）

所有命令只用标准库，不访问网络，`stdin` 为 `/dev/null`，在仓库根目录执行。字节码缓存写到 `TMPDIR`，不写进仓库。

| 类别 | 命令 | 全量运行一次的大致用时 |
| --- | --- | --- |
| `staticAnalysis` | `PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/todo-md-pycache" python3 scripts/static_check.py src tests scripts` | 约 1 秒 |
| `build` | 先 `python3 scripts/build_pyz.py "${TMPDIR:-/tmp}/todo-md-build/todo-md.pyz"`，再 `python3 "${TMPDIR:-/tmp}/todo-md-build/todo-md.pyz" --help` | 约 1 秒 |
| `developerTests` | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m unittest discover -s tests/unit -t . -v` | 约 2 秒 |
| `integrationTests` | 不设置：没有外部集成（§4.1），宪章要求的“针对真实测试服务的 contract/integration 测试”在本项目中没有适用对象 | — |
| `functionalTests` | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/e2e -t . -v` | 约 5 秒 |

一个测试都没发现时，`unittest discover` 以非零退出（Python 3.12 起），不会被当成“没有测试也算通过”。

## 7. 风险

- **R1 平台的部署模型与本地命令行工具不匹配。** 证据：`runtime/candidate.md` 要求 `services` 至少一项，并在部署后检查服务健康；而本产品按需求原文“只在本机运行”，没有服务。做法：声明一个只承载工具、主进程为 `sleep infinity` 的镜像（§4.2）。端到端用例在平台执行环境的检出中直接运行工具，不经过这个容器。这个容器不是产品的一部分。技术负责人如果认为本交付应该跳过测试环境部署，可以在批准时改为别的做法，产品代码不受影响。
- **R2 跨平台的验收（AC-012，以及 FR-015 中“终端显示不乱码”）在平台上只能部分证明。** 证据：Agent Pod、部署前验证和独立核验都只在 Linux 上运行（`runtime/agent-pod.md`）；`.github/**` 是受保护的路径，不能加 Windows/macOS 的 CI。平台上能证明的部分：输出字节不随 `LC_ALL`、`PYTHONIOENCODING` 改变（§5 AC-012 行）；逻辑只操作字节和 `str`，不调用任何与系统有关的接口（`os.linesep`、`locale` 等），由代码评审核对。**待验证的假设**：在 Windows 默认终端（conhost / Windows Terminal，代码页 936）中，CPython ≥3.6 会把写入 `sys.stdout.buffer` 的 UTF-8 字节转成 `WriteConsoleW` 调用（PEP 528），中文显示为原字符。这一项预计在第 9 步被判为 `test-gap`，在验收（G4）时由产品负责人决定是否接受。建议在 Windows（简体中文、代码页 936）和 macOS 上各手工执行一次 README 中的示例：直接运行，以及 `> out.md` 后用支持 UTF-8 的编辑器打开。**假设不成立时的后备做法**：在 `cli.run()` 中检测到 Windows 控制台时，用 `ctypes` 调用 `WriteConsoleW` 写出文本，重定向时的行为不变。这只是实现层面的修改，不改变契约。
- **R3 使用者必须先装好 Python 3.8+。** 这是本计划选定的技术做法带来的前提，spec 的前置条件只写了“已安装本工具”。macOS、Linux 通常自带或很容易装上 Python 3；Windows 需要从 python.org 或 Microsoft Store 安装。如果要求“不装运行环境、双击即用的单个可执行文件”，那就需要按平台分别打包（例如 PyInstaller，要联网下载构建工具，还要在三种系统上分别构建），超出了最简做法，也超出了本环境能验证的范围，建议作为后续交付另提。
- **R4 Python 3.8 的兼容性只能靠静态检查保证。** 本环境只有 Python 3.12。`scripts/static_check.py` 按 3.8 语法解析，能拦住新语法，但拦不住 3.9 及以后才有的标准库 API（例如 `str.removeprefix`）。实现时只使用 3.8 已有的 API，由代码评审核对。
- **R5 规格观察（不需要退回）。** 规格只把 LF、CRLF 列为分行，没有提到单独的 CR 和 Unicode 行分隔符。按“领域术语”的定义，计划把它们当作普通文字保留（§1）。这类字符原样留在列表项里时，终端显示可能会错乱，但规格对此有明确定义，所以只记录、不改动。

## 8. 拆分建议

不拆分。改动是一个约 200 行代码的小工具加测试，一次交付可以完成。

## 9. 范围与收窄

- 不做规格之外的能力。为满足平台约束而加的承载镜像（R1）不是产品能力。
- 本计划没有比规格做窄的地方。
