"""人工验收用的检查脚本（plan.md §5.1）：检查重定向得到的文件是否与 AC1 一致。

用法：python3 scripts/check_ac1_output.py <重定向得到的文件>
全部满足时打印“通过”并以 0 退出，否则逐项打印“不通过：<哪一项>”并以 1 退出。
"""
from __future__ import annotations

import sys
from typing import List

EXPECTED = "1. 买牛奶\n2. 交水费\n3. 写周报\n".encode("utf-8")
BOM = b"\xef\xbb\xbf"


def check(data: bytes) -> List[str]:
    problems = []  # type: List[str]
    if data.startswith(BOM):
        problems.append("文件开头有 UTF-8 BOM（EF BB BF）")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        problems.append("文件是 UTF-16 编码（开头有 UTF-16 BOM）")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        problems.append("不能按 UTF-8 解码")
    if data != EXPECTED:
        problems.append("内容与“1. 买牛奶\\n2. 交水费\\n3. 写周报\\n”不是逐字节相同")
    return problems


def main(argv: List[str]) -> int:
    if len(argv) != 1:
        print("用法：check_ac1_output.py <重定向得到的文件>", file=sys.stderr)
        return 2
    try:
        with open(argv[0], "rb") as fh:
            data = fh.read()
    except OSError as exc:
        print("不通过：无法读取文件（{}）".format(exc.strerror or type(exc).__name__))
        return 1
    problems = check(data)
    if problems:
        for problem in problems:
            print("不通过：{}".format(problem))
        return 1
    print("通过")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main(sys.argv[1:]))
