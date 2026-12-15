#!/bin/bash
echo "# 测试环境可达性探查（独立核验，$(date -u +%FT%TZ)）"
echo "## 1. 注入的服务地址变量（只列名称）"
env | grep -E '^AIDH_' | sed 's/=.*//' ; echo "(AIDH_* 变量数: $(env | grep -cE '^AIDH_'))"
echo "## 2. 平台读取的服务日志状态"
cat "$QA_SERVICE_LOGS_DIR/status.json"; echo; echo "logs.jsonl 行数: $(wc -l < "$QA_SERVICE_LOGS_DIR/logs.jsonl")"
echo "## 3. 受限工作区内容（是否有可运行的工具或源码检出）"
(cd /workspace/agent/repo && find . -type f | sort)
echo "## 4. 本机是否有已安装的 todo-md / todo_md"
command -v todo-md || echo "PATH 中没有 todo-md"
python3 -I -c "import todo_md" 2>&1 | tail -1
find / \( -name 'todo-md*' -o -name 'todo_md' \) -not -path '/proc/*' 2>/dev/null | grep -v '/workspace/agent/repo/.ai-delivery' || echo "文件系统中没有找到 todo-md*.pyz 或 todo_md 包"
echo "## 5. 取得承载镜像的途径"
for t in docker podman crane skopeo oras kubectl; do command -v $t >/dev/null && echo "$t: 有" || echo "$t: 没有"; done
echo "镜像仓库 https://acraidhwlwz5.azurecr.io/v2/ ："
timeout 15 curl -sS -o /dev/null -w 'HTTP %{http_code}\n' --max-time 10 https://acraidhwlwz5.azurecr.io/v2/ 2>&1 || echo "（连接失败，退出码 $?）"
