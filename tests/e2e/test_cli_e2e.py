"""端到端用例：先构建 .pyz，再以子进程按真实用法运行（plan.md §5）。

公开观察点只有标准输出的原始字节、标准错误、退出状态。
每个用例在自己的临时目录里造数据，结束后自动删除，互不依赖、可重复执行。
本产品没有可访问的服务，用例不使用 AIDH_SERVICE_*_URL。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILD_SCRIPT = os.path.join(ROOT, "scripts", "build_pyz.py")
CHECK_SCRIPT = os.path.join(ROOT, "scripts", "check_ac1_output.py")
AC1_INPUT = "买牛奶\n交水费\n写周报\n".encode("utf-8")
AC1_OUTPUT = "1. 买牛奶\n2. 交水费\n3. 写周报\n".encode("utf-8")
TIMEOUT = 5

_build_dir = None  # type: tempfile.TemporaryDirectory
PYZ = ""


def setUpModule():
    global _build_dir, PYZ
    _build_dir = tempfile.TemporaryDirectory()
    PYZ = os.path.join(_build_dir.name, "todo-md.pyz")
    subprocess.run(
        [sys.executable, BUILD_SCRIPT, PYZ],
        check=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        timeout=60,
    )


def tearDownModule():
    if _build_dir is not None:
        _build_dir.cleanup()


def _env(extra=None):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    for key in ("PYTHONIOENCODING", "PYTHONUTF8", "LC_ALL", "LANG"):
        env.pop(key, None)
    if extra:
        env.update(extra)
    return env


class _Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def make(self, name, data):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def run_tool(self, args, env=None, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE):
        return subprocess.run(
            [sys.executable, PYZ] + list(args),
            stdin=stdin,
            stdout=stdout,
            stderr=subprocess.PIPE,
            env=_env(env),
            timeout=TIMEOUT,
        )

    def assert_success(self, result, expected):
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stdout, expected)
        self.assertEqual(result.stderr, b"")

    def assert_failure(self, result, *fragments):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        stderr = result.stderr.decode("utf-8")
        for fragment in fragments:
            self.assertIn(fragment, stderr)
        self.assertNotIn("Traceback", stderr)
        return stderr


class ListOutputTest(_Case):
    def test_ac1_three_items_in_order(self):
        path = self.make("todo.txt", AC1_INPUT)
        self.assert_success(self.run_tool([path]), AC1_OUTPUT)

    def test_ac2_blank_line_skipped_numbering_continuous(self):
        path = self.make("todo.txt", "买牛奶\n\n交水费\n".encode("utf-8"))
        self.assert_success(self.run_tool([path]), "1. 买牛奶\n2. 交水费\n".encode("utf-8"))

    def test_ac3_text_matches_trimmed_line_utf8_no_bom(self):
        source = "  买牛奶（两盒）！\t\n\u3000交水费：“电费”、燃气费。\u3000\n写 周 报 \n"
        path = self.make("todo.txt", source.encode("utf-8"))
        result = self.run_tool([path])
        self.assertEqual(result.returncode, 0)
        self.assertFalse(result.stdout.startswith(b"\xef\xbb\xbf"))
        decoded = result.stdout.decode("utf-8", errors="strict")
        self.assertEqual(
            decoded.split("\n"),
            ["1. 买牛奶（两盒）！", "2. 交水费：“电费”、燃气费。", "3. 写 周 报", ""],
        )

    def test_ac005_whitespace_definition(self):
        source = (
            "a\n"
            "   \n"  # 只含半角空格
            "\t\t\n"  # 只含制表符
            "\u3000\u3000\n"  # 只含全角空格
            " \t\u3000 \n"  # 三者混合
            "\u3000中 间\t保留\u3000\n"
            "\u00a0不换行空格\u00a0\n"
        )
        path = self.make("todo.txt", source.encode("utf-8"))
        expected = "1. a\n2. 中 间\t保留\n3. \u00a0不换行空格\u00a0\n".encode("utf-8")
        self.assert_success(self.run_tool([path]), expected)

    def test_ac006_lf_crlf_no_trailing_newline_identical(self):
        outputs = []
        for name, data in (
            ("lf.txt", "买牛奶\n交水费\n写周报\n"),
            ("crlf.txt", "买牛奶\r\n交水费\r\n写周报\r\n"),
            ("bare.txt", "买牛奶\n交水费\n写周报"),
        ):
            result = self.run_tool([self.make(name, data.encode("utf-8"))])
            self.assertEqual(result.returncode, 0)
            self.assertNotIn(b"\r", result.stdout)
            outputs.append(result.stdout)
        self.assertEqual(outputs, [AC1_OUTPUT] * 3)

    def test_ac007_empty_or_blank_only(self):
        for name, data in (("empty.txt", b""), ("blank.txt", " \n\n\t\r\n\u3000\n".encode("utf-8"))):
            self.assert_success(self.run_tool([self.make(name, data)]), b"")

    def test_ac010_markdown_not_escaped_and_input_unchanged(self):
        data = "*重要*\n# 标题\n".encode("utf-8")
        path = self.make("todo.txt", data)
        before = os.stat(path).st_mtime_ns
        self.assert_success(self.run_tool([path]), "1. *重要*\n2. # 标题\n".encode("utf-8"))
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), data)
        self.assertEqual(os.stat(path).st_mtime_ns, before)

    def test_ac012_output_bytes_independent_of_locale_and_encoding(self):
        path = self.make("todo.txt", AC1_INPUT)
        for extra in (
            {"LC_ALL": "C", "LANG": "C"},
            {"PYTHONIOENCODING": "gbk"},
            {"PYTHONUTF8": "0", "LC_ALL": "C", "LANG": "C", "PYTHONIOENCODING": "gbk"},
        ):
            with self.subTest(env=extra):
                self.assert_success(self.run_tool([path], env=extra), AC1_OUTPUT)

    def test_source_module_entry(self):
        path = self.make("todo.txt", AC1_INPUT)
        result = subprocess.run(
            [sys.executable, "-m", "todo_md", path],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=_env({"PYTHONPATH": os.path.join(ROOT, "src")}),
            timeout=TIMEOUT,
        )
        self.assert_success(result, AC1_OUTPUT)


class ErrorTest(_Case):
    def test_ac4_missing_file(self):
        path = os.path.join(self.dir, "不存在.txt")
        result = self.run_tool([path])
        self.assertEqual(result.returncode, 1)
        self.assert_failure(result, path, "不存在")

    def test_ac008_no_args_or_two_files_do_not_wait_for_stdin(self):
        a = self.make("a.txt", b"a\n")
        b = self.make("b.txt", b"b\n")
        read_end, write_end = os.pipe()  # 写端一直不关：标准输入永不结束
        try:
            for args, fragment in (([], "未指定待办文件"), ([a, b], "只能指定一个待办文件")):
                with self.subTest(args=len(args)):
                    result = self.run_tool(args, stdin=read_end)
                    self.assertEqual(result.returncode, 2)
                    self.assert_failure(result, fragment, "用法：")
        finally:
            os.close(read_end)
            os.close(write_end)

    def test_unknown_option_reports_position_only(self):
        result = self.run_tool(["a.txt", "--secret-xyz"])
        stderr = self.assert_failure(result, "第 2 个参数", "不支持的选项")
        self.assertNotIn("secret-xyz", stderr)

    def test_ac009_directory(self):
        self.assert_failure(self.run_tool([self.dir]), self.dir, "目录")

    def test_ac009_not_utf8(self):
        path = self.make("gbk.txt", "买牛奶\n".encode("gbk"))
        result = self.run_tool([path])
        stderr = self.assert_failure(result, path, "UTF-8")
        self.assertNotIn("买牛奶", stderr)
        self.assertNotIn("\\x", stderr)

    def test_ac009_no_read_permission(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("以 root 运行，无法造出“没有读取权限”的文件（单元测试中有模拟用例）")
        path = self.make("secret.txt", "买牛奶\n".encode("utf-8"))
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, 0o600)
        result = self.run_tool([path])
        stderr = self.assert_failure(result, path, "没有读取权限")
        self.assertNotIn("买牛奶", stderr)

    def test_ac011_redirect_to_file(self):
        good = self.make("todo.txt", AC1_INPUT)
        out_path = os.path.join(self.dir, "todo.md")
        with open(out_path, "wb") as out:
            result = self.run_tool([good], stdout=out)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        with open(out_path, "rb") as fh:
            self.assertEqual(fh.read(), AC1_OUTPUT)

        fail_path = os.path.join(self.dir, "fail.md")
        with open(fail_path, "wb") as out:
            result = self.run_tool([os.path.join(self.dir, "nope.txt")], stdout=out)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("不存在", result.stderr.decode("utf-8"))
        with open(fail_path, "rb") as fh:
            self.assertEqual(fh.read(), b"")

    def test_stdout_read_end_closed(self):
        path = self.make("todo.txt", AC1_INPUT)
        read_end, write_end = os.pipe()
        os.close(read_end)  # 先关掉读端：写入必然失败，结果与时序无关
        try:
            result = self.run_tool([path], stdout=write_end)
        finally:
            os.close(write_end)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, b"")


class AcceptanceCheckScriptTest(_Case):
    def run_check(self, path):
        return subprocess.run(
            [sys.executable, CHECK_SCRIPT, path],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=_env(),
            timeout=TIMEOUT,
        )

    def test_redirected_ac1_output_passes(self):
        out_path = os.path.join(self.dir, "out.md")
        with open(out_path, "wb") as out:
            result = self.run_tool([os.path.join(ROOT, "docs", "acceptance", "ac1-todo.txt")], stdout=out)
        self.assertEqual(result.returncode, 0)
        check = self.run_check(out_path)
        self.assertEqual(check.returncode, 0)
        self.assertEqual(check.stdout.decode("utf-8").strip(), "通过")

    def test_bom_and_gbk_fail(self):
        for name, data in (
            ("bom.md", b"\xef\xbb\xbf" + AC1_OUTPUT),
            ("gbk.md", AC1_OUTPUT.decode("utf-8").encode("gbk")),
        ):
            with self.subTest(name=name):
                check = self.run_check(self.make(name, data))
                self.assertEqual(check.returncode, 1)
                self.assertIn("不通过", check.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
