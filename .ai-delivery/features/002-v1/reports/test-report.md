# 待办导出 · 命令行小工具 独立核验测试报告（第 1 轮）

- 步骤：verify（第 9 步），recheck 第 1 轮，`basis`、`items` 均为空 → 全量核验。
- 候选版本：`42b999cecce815333e031bbccb97949c10f30a1b`；测试环境命名空间 `cand-ef9f0422789b`；服务 `todo-md`（`exposed: false`，`variable: null`，健康状态 running）。
- 依据：已确认意图第 2 版（AC1～AC4）、`spec.md`（AC1～AC4 定稿与 AC-005～AC-012）、`plan.md` §3、§5 可测性约定、人的决定（规格退回意见、编码计划两轮退回意见）。
- 观感检查点：规格写明“本次没有界面……不设观感检查点”，本报告不设观感条目；桌面 / 手机宽度截图不适用（没有页面）。

## 进度

- 已验：AC1、AC2、AC3、AC4、AC-005、AC-006、AC-007、AC-008、AC-009、AC-010、AC-011、AC-012（全部判为无法验证，原因相同，见下文“受阻原因”）。
- 剩余：无。
- 下一步：无。待技术负责人为核验会话提供可运行工具的公开入口后，由下一轮全量重验。

## 受阻原因（适用于全部条目）

本产品是在使用者本机运行的命令行工具，公开观察点只有标准输出原始字节、标准错误与退出状态（plan.md §5）。核验只能通过测试环境对外公开的入口使用产品，本轮实测（`evidence/env-probe.txt`，步骤见 `evidence/env-probe-steps.sh`）：

1. 没有注入任何 `AIDH_SERVICE_*_URL`；服务 `todo-md` 声明为 `exposed: false`，主进程只是 `sleep infinity`（plan.md §4.2、风险 R1），不对外提供任何能力。
2. 核验 Pod 的受限工作区只有 `intent.md`、`spec.md`、`plan.md`、`reports/implementation.md`，没有 `todo-md.pyz`，也没有可生成它的仓库检出；本机 PATH 与 Python 中都没有 `todo-md` / `todo_md`。
3. 承载镜像所在仓库 `acraidhwlwz5.azurecr.io` 连接超时；Pod 中没有 docker、podman、crane、skopeo、oras、kubectl；测试身份没有集群权限，按规定不自行读取集群。
4. 平台读取的服务日志 `logs.jsonl` 为 0 行（容器不运行工具），不能作为任何条目的证据。

因此无法像使用者那样亲手运行工具，不能依据“平台已执行的开发者测试 / 端到端用例已通过”判定达标（那需要读测试代码，且规则要求亲手操作）。全部条目判 `unverifiable`，归类 `platform`（测试环境没有给核验提供可操作的产品入口）。plan.md 风险 R1 已预见“部署模型与本地命令行工具不匹配”，需要技术负责人决定核验会话怎样取得工具（例如在核验工作区提供构建好的 `todo-md.pyz` 作为发行物，或把候选版本的检出放进核验可读位置），之后重验。

## 逐条结论

每条先写预期结果（依据规格与人的决定），再写结论。

### AC1 三行待办按原顺序编号输出
- 预期：输入 `买牛奶\n交水费\n写周报\n`，标准输出字节恰为 `1. 买牛奶\n2. 交水费\n3. 写周报\n`（UTF-8，无 BOM），退出状态 0。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。现象：测试环境没有可运行工具的公开入口，见“受阻原因”。

### AC2 空行跳过、编号连续
- 预期：输入 `买牛奶\n\n交水费\n`，输出恰为 `1. 买牛奶\n2. 交水费\n`，没有空列表项。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC3 文字一致、不乱码（含重定向文件与终端显示）
- 预期：如 `　 「买牛奶」，记得！\t` 输出项为 `1. 「买牛奶」，记得！`；重定向文件按 UTF-8 严格解码成功、开头无 `EF BB BF`；终端显示原字符。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。另注：终端显示部分在三种系统默认终端上的观察，按 plan.md §5.1 由产品负责人在验收时人工执行。

### AC4 文件不存在
- 预期：标准错误含该路径与“不存在”之意，退出状态非零，标准输出 0 字节。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-005 “空白”的统一定义
- 预期：只含半角空格 / 制表符 / 全角空格 / 三者混合的行跳过且不占号；首尾全角空格被去掉，行中间空白保留；首尾 U+00A0 保留在列表项中。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-006 CRLF、LF、末行无换行
- 预期：三种写法输出字节完全相同，不含 `\r`。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-007 空文件或全是空行
- 预期：标准输出 0 字节，退出状态 0。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-008 不指定文件 / 指定两个文件
- 预期：标准输入接一个不结束的管道时也立即退出，给出用法提示，退出状态非零，标准输出为空。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-009 目录、无读取权限、非 UTF-8 文件
- 预期：标准错误指明该路径与原因（目录 / 没有读取权限 / 不是有效 UTF-8），不含文件中的待办文字，退出状态非零，标准输出为空。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-010 Markdown 特殊字符原样输出、输入文件不变
- 预期：`*重要*`、`# 标题` 输出为 `1. *重要*`、`2. # 标题`；运行前后输入文件字节与修改时间不变。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-011 重定向时只有列表项、错误留在终端
- 预期：成功时重定向文件只有列表项；失败时文件 0 字节，错误提示只在标准错误。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。

### AC-012 三种系统结果相同、UTF-8 无 BOM、终端不乱码
- 预期：Linux 上 `LC_ALL=C`、`PYTHONIOENCODING=gbk` 等设置下输出字节与 AC1 相同；Windows（cmd 的 `>`，以及 B1 `cmd /c`、B2 PowerShell 7.4+，依技术负责人第二轮决定）、macOS 上得到相同的 UTF-8 无 BOM 文件；三种默认终端显示不乱码。
- 结论：无法验证（platform）。证据：`evidence/env-probe.txt`。另注：即使 Linux 部分可操作，Windows、macOS 部分在核验 Pod（只有 Linux）中也做不了，按 plan.md §5.1 由产品负责人在验收时人工执行（风险 R2）。

## 未申报的自定事项

本轮无法运行工具，没有观察到任何实际行为，无法发现未申报的自定事项。

## 观察

- 平台日志 `status.json` 记录了一段 `instance-replaced` 的空档（03:57:48～04:01:24），容器不运行工具，与本轮结论无关。
- 冒烟集 `.ai-delivery/smoke/` 为空（新项目）；实现报告写明无“冒烟用例更新”。

## 冒烟的挑选与确认

- 候选：本次给出的端到端用例只有一条命令 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/e2e -t . -v`（实现报告：19 个用例约 0.85 秒，覆盖主路径 AC1 等），单独运行用时短，挑为冒烟候选。本轮未能亲手运行它，依据实现报告的用时与平台“部署后已执行通过”的交接。
- 更新 / 去掉：实现报告没有“冒烟用例更新”，冒烟集为空，均无。

## 汇总

| 编号 | 结论 | 归类 |
| --- | --- | --- |
| AC1 | 无法验证 | platform |
| AC2 | 无法验证 | platform |
| AC3 | 无法验证 | platform |
| AC4 | 无法验证 | platform |
| AC-005 | 无法验证 | platform |
| AC-006 | 无法验证 | platform |
| AC-007 | 无法验证 | platform |
| AC-008 | 无法验证 | platform |
| AC-009 | 无法验证 | platform |
| AC-010 | 无法验证 | platform |
| AC-011 | 无法验证 | platform |
| AC-012 | 无法验证 | platform |

达标 0，不达标 0，无法验证 12（全部是环境或平台问题：测试环境没有给核验提供可运行工具的公开入口），交技术负责人。
