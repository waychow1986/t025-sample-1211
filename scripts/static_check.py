"""静态检查：按 Python 3.8 语法解析并编译给定目录下的全部 .py 文件。

另外检查每个文件的第一条语句（跳过模块文档字符串）是
``from __future__ import annotations``。有任何错误时以 1 退出，并指出文件与行号。

用法：python3 scripts/static_check.py <目录或文件> [...]
"""
from __future__ import annotations

import ast
import os
import sys
from typing import Iterator, List

MIN_VERSION = (3, 8)


def iter_py_files(paths: List[str]) -> Iterator[str]:
    for root in paths:
        if os.path.isfile(root):
            yield root
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not d.startswith("."))
            for name in sorted(filenames):
                if name.endswith(".py"):
                    yield os.path.join(dirpath, name)


def has_future_annotations_first(tree: ast.Module) -> bool:
    body = list(tree.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    if not body:
        return False
    first = body[0]
    return (
        isinstance(first, ast.ImportFrom)
        and first.module == "__future__"
        and any(alias.name == "annotations" for alias in first.names)
    )


def check_file(path: str) -> List[str]:
    errors = []  # type: List[str]
    with open(path, "rb") as fh:
        source = fh.read()
    try:
        tree = ast.parse(source, filename=path, feature_version=MIN_VERSION)
    except SyntaxError as exc:
        return ["{}:{}: 不符合 Python 3.8 语法：{}".format(path, exc.lineno, exc.msg)]
    try:
        compile(source, path, "exec", dont_inherit=True)
    except SyntaxError as exc:
        errors.append("{}:{}: 编译失败：{}".format(path, exc.lineno, exc.msg))
    if not has_future_annotations_first(tree):
        errors.append("{}:1: 第一条语句必须是 from __future__ import annotations".format(path))
    return errors


def main(argv: List[str]) -> int:
    if not argv:
        print("用法：static_check.py <目录或文件> [...]", file=sys.stderr)
        return 2
    errors = []  # type: List[str]
    count = 0
    for path in iter_py_files(argv):
        count += 1
        errors.extend(check_file(path))
    for line in errors:
        print(line, file=sys.stderr)
    if count == 0:
        print("没有找到任何 .py 文件", file=sys.stderr)
        return 1
    if errors:
        print("静态检查失败：{} 处问题".format(len(errors)), file=sys.stderr)
        return 1
    print("静态检查通过：{} 个文件".format(count))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
