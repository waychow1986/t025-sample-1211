# 独立核验证据（第 1 轮）

- `env-probe-steps.sh`：探查步骤（可复现，在核验 Pod 中以 `bash env-probe-steps.sh` 执行）。
- `env-probe.txt`：上述步骤在 2026-12-15T04:03:56Z 的实际输出。

结论：本次测试环境没有对外公开的入口（服务 `todo-md` 为 `exposed: false`，没有注入任何 `AIDH_SERVICE_*_URL`），
核验 Pod 的受限工作区只有规格、计划与实现报告，没有工具本身（`.pyz`）或可构建的检出，
承载镜像所在的仓库在 Pod 中连接超时，本机也没有可用的容器工具。因此无法像使用者那样运行工具。
