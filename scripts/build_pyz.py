"""把 src/ 打成单文件 todo-md.pyz。

用法：python3 scripts/build_pyz.py [输出路径]（缺省为 dist/todo-md.pyz）
"""
from __future__ import annotations

import os
import sys
import zipapp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DEFAULT_OUTPUT = os.path.join(ROOT, "dist", "todo-md.pyz")


def _include(path) -> bool:
    parts = str(path).replace("\\", "/").split("/")
    if "__pycache__" in parts:
        return False
    return not str(path).endswith((".pyc", ".pyo"))


def build(output: str) -> str:
    parent = os.path.dirname(os.path.abspath(output))
    os.makedirs(parent, exist_ok=True)
    zipapp.create_archive(
        SRC,
        target=output,
        interpreter="/usr/bin/env python3",
        main="todo_md.cli:run",
        filter=_include,
    )
    return output


def main(argv) -> int:
    if len(argv) > 1:
        print("用法：build_pyz.py [输出路径]", file=sys.stderr)
        return 2
    output = argv[0] if argv else DEFAULT_OUTPUT
    build(output)
    print("已生成 {}".format(output))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
