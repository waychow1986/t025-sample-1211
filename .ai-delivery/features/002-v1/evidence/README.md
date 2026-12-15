# 独立核验证据（第 1 轮）

- `env-probe-steps.sh`：探查步骤（可复现，在核验 Pod 中以 `bash env-probe-steps.sh` 执行）。
- `env-probe.txt`：上述步骤在 2026-12-15T04:03:56Z 的实际输出。

结论：本次测试环境没有对外公开的入口（服务 `todo-md` 为 `exposed: false`，没有注入任何 `AIDH_SERVICE_*_URL`），
核验 Pod 的受限工作区只有规格、计划与实现报告，没有工具本身（`.pyz`）或可构建的检出，
承载镜像所在的仓库在 Pod 中连接超时，本机也没有可用的容器工具。因此无法像使用者那样运行工具。

# 独立核验证据（第 2 轮，目录 `r2/`）

- `r2/env-entry.txt`：公开入口（`AIDH_SERVICE_TODO_MD_IMAGE_DIR` 只读挂载的部署镜像）、工具 sha256、镜像内解释器版本、平台日志状态。
- `r2/todo-md-wrapper.sh.txt`：用镜像内加载器与解释器运行镜像内 `/app/todo-md.pyz` 的包装脚本（另存为可执行文件使用）。
- `r2/run_ac.py.txt`：逐条核验脚本（`python3 -I run_ac.py <输出目录> [编号...]`，与包装脚本放在同一目录、包装脚本名为 `todo-md`）。
- `r2/<编号>.txt`：每条验收标准的输入、命令、原始输出、预期与判定。
- `r2/AC3-pty-raw.bin`、`r2/AC3-terminal-*.png`、`r2/shot.js.txt`：伪终端收到的原始字节与其渲染截图（1440 / 390 宽）。
- `r2/extra-probes*.txt`：补充探查（查找未申报的自定事项）。
