"""纯函数：解码、分行、去首尾空白、跳过空行、编号、渲染。

这里只操作 bytes 与 str，不调用任何与操作系统、区域设置有关的接口。
"""
from __future__ import annotations

# 规格“领域术语 · 空白”的唯一定义：半角空格、制表符、全角空格（A-6）。
WHITESPACE = " \t\u3000"


class InvalidEncodingError(ValueError):
    """输入不是有效的 UTF-8。消息里不带任何文件内容。"""

    def __init__(self) -> None:
        super().__init__("不是有效的 UTF-8 文本")


def decode_input(data: bytes) -> str:
    """按 UTF-8 严格解码，只去掉开头的一个 BOM（A-2）。"""
    try:
        return data.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError:
        raise InvalidEncodingError() from None


def split_lines(text: str) -> list[str]:
    """只把 LF 与 CRLF 当作分行（FR-008）；每行去掉末尾的一个 CR。"""
    lines = text.split("\n")
    return [line[:-1] if line.endswith("\r") else line for line in lines]


def extract_items(text: str) -> list[str]:
    """去首尾空白、跳过空行，按原顺序返回待办（FR-004、FR-006、FR-007）。"""
    items = []
    for line in split_lines(text):
        item = line.strip(WHITESPACE)
        if item:
            items.append(item)
    return items


def render_markdown(items: list[str]) -> str:
    """渲染为 Markdown 有序列表，每行以 LF 结尾，不转义（FR-005、A-4）。"""
    return "".join("{}. {}\n".format(number, item) for number, item in enumerate(items, start=1))
