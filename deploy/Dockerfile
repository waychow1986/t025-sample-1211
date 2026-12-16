# 承载镜像（plan.md §4.2、风险 R1）：本产品是本机命令行工具，没有服务。
# 镜像只包含构建好的 /app/todo-md.pyz，主进程保持存活以满足平台部署流程，不对外提供任何能力。
FROM python:3.12-slim

WORKDIR /app
COPY src/ /app/src/
COPY scripts/build_pyz.py /app/scripts/build_pyz.py

RUN PYTHONDONTWRITEBYTECODE=1 python3 /app/scripts/build_pyz.py /app/todo-md.pyz \
    && python3 /app/todo-md.pyz --help > /dev/null \
    && rm -rf /app/src /app/scripts

USER 10001

CMD ["sleep", "infinity"]
