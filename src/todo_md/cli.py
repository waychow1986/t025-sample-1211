"""命令行入口：解析参数，读取文件，写出结果，设置退出状态（plan.md §3.1）。"""
from __future__ import annotations

import os
import stat
import sys
from typing import BinaryIO, List, NoReturn, Optional, TextIO, Tuple

from todo_md.core import InvalidEncodingError, decode_input, extract_items, render_markdown

PROG = "todo-md"
USAGE = "用法：{} [--] <待办文件>".format(PROG)
HELP = (
    USAGE
    + "\n\n"
    + "读取一个纯文本文件（UTF-8），每行一条待办，跳过空行，\n"
    + "按原顺序编号后以 Markdown 有序列表输出到标准输出。\n\n"
    + "参数：\n"
    + "  <待办文件>   要读取的文件；文件名以 - 开头时写在 -- 之后\n"
    + "  -h, --help   显示本帮助\n\n"
    + "退出状态：0 成功；1 文件无法读取；2 用法错误。\n"
    + "保存为文件：{} todo.txt > todo.md\n".format(PROG)
)

EXIT_OK = 0
EXIT_FILE_ERROR = 1
EXIT_USAGE = 2


class _FileError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _parse(argv: List[str]) -> Tuple[List[str], Optional[str]]:
    """返回 (文件参数, 错误提示)。错误提示不回显参数原值，只写位置。"""
    files = []  # type: List[str]
    after_double_dash = False
    for position, arg in enumerate(argv, start=1):
        if after_double_dash:
            files.append(arg)
        elif arg == "--":
            after_double_dash = True
        elif arg == "-":
            return files, "第 {} 个参数：不支持从标准输入读取，请指定一个待办文件".format(position)
        elif arg.startswith("-"):
            return files, "第 {} 个参数是不支持的选项；文件名以 - 开头时请写在 -- 之后".format(position)
        else:
            files.append(arg)
    if not files:
        return files, "未指定待办文件"
    if len(files) > 1:
        return files, "只能指定一个待办文件（收到 {} 个）".format(len(files))
    return files, None


def _reason_for(exc: OSError) -> str:
    if isinstance(exc, (FileNotFoundError, NotADirectoryError)):
        return "文件不存在"
    if isinstance(exc, PermissionError):
        return "没有读取权限"
    if isinstance(exc, IsADirectoryError):
        return "这是一个目录"
    detail = exc.strerror or type(exc).__name__
    return "读取出错（{}）".format(detail)


def _read_file(path: str) -> bytes:
    """先用 os.stat 判断类型，只打开普通文件，一次读入全部字节。"""
    try:
        info = os.stat(path)
    except OSError as exc:
        raise _FileError(_reason_for(exc)) from None
    if stat.S_ISDIR(info.st_mode):
        raise _FileError("这是一个目录")
    if not stat.S_ISREG(info.st_mode):
        raise _FileError("不是普通文件")
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError as exc:
        raise _FileError(_reason_for(exc)) from None


def _write_error(err: TextIO, message: str, with_usage: bool) -> None:
    text = "{}: 错误：{}\n".format(PROG, message)
    if with_usage:
        text += USAGE + "\n"
    err.write(text)
    err.flush()


def main(argv: List[str], out: BinaryIO, err: TextIO) -> int:
    """运行工具，返回退出状态。标准输出被关闭时 BrokenPipeError 原样抛出。"""
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        out.write(HELP.encode("utf-8"))
        out.flush()
        return EXIT_OK

    files, usage_error = _parse(argv)
    if usage_error is not None:
        _write_error(err, usage_error, with_usage=True)
        return EXIT_USAGE

    path = files[0]
    try:
        data = _read_file(path)
        text = decode_input(data)
    except _FileError as exc:
        _write_error(err, "无法读取文件“{}”：{}".format(path, exc.reason), with_usage=False)
        return EXIT_FILE_ERROR
    except InvalidEncodingError:
        _write_error(err, "无法读取文件“{}”：不是有效的 UTF-8 文本".format(path), with_usage=False)
        return EXIT_FILE_ERROR

    output = render_markdown(extract_items(text)).encode("utf-8")
    if output:
        out.write(output)
        out.flush()
    return EXIT_OK


def _configure_stderr() -> Optional[TextIO]:
    stream = sys.stderr
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(errors="backslashreplace")
        except (ValueError, OSError):
            pass
    return stream


def run() -> NoReturn:
    """进程入口：标准输出用字节流；读端已关闭时改指向空设备并以 1 退出，不打印堆栈。"""
    err = _configure_stderr()
    try:
        code = main(sys.argv[1:], sys.stdout.buffer, err)
    except BrokenPipeError:
        # Python 官方文档 signal 模块 “Note on SIGPIPE” 的做法：
        # 让解释器退出时对标准输出的再次刷新不再出错。
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        code = EXIT_FILE_ERROR
    sys.exit(code)
