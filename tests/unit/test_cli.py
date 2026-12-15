"""cli.main 的单元测试：out 用 BytesIO，err 用 StringIO，在临时目录造文件。"""
from __future__ import annotations

import io
import os
import tempfile
import unittest
from unittest import mock

from todo_md import cli

AC1_BYTES = "1. 买牛奶\n2. 交水费\n3. 写周报\n".encode("utf-8")


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = self._tmp.name

    def make(self, name, data):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def call(self, argv):
        out = io.BytesIO()
        err = io.StringIO()
        code = cli.main(argv, out, err)
        return code, out.getvalue(), err.getvalue()


class SuccessTest(_Base):
    def test_ac1(self):
        path = self.make("todo.txt", "买牛奶\n交水费\n写周报\n".encode("utf-8"))
        code, out, err = self.call([path])
        self.assertEqual((code, out, err), (0, AC1_BYTES, ""))

    def test_ac2(self):
        path = self.make("todo.txt", "买牛奶\n\n交水费\n".encode("utf-8"))
        code, out, _ = self.call([path])
        self.assertEqual(code, 0)
        self.assertEqual(out, "1. 买牛奶\n2. 交水费\n".encode("utf-8"))

    def test_ac007_empty_file_writes_nothing(self):
        path = self.make("empty.txt", b"")
        self.assertEqual(self.call([path]), (0, b"", ""))

    def test_bom_input_output_has_no_bom(self):
        path = self.make("bom.txt", b"\xef\xbb\xbf" + "买牛奶\r\n".encode("utf-8"))
        code, out, _ = self.call([path])
        self.assertEqual((code, out), (0, "1. 买牛奶\n".encode("utf-8")))

    def test_double_dash_allows_dash_filename(self):
        path = self.make("-x", "a\n".encode("utf-8"))
        old = os.getcwd()
        os.chdir(self.dir)
        self.addCleanup(os.chdir, old)
        self.assertEqual(self.call(["--", "-x"]), (0, b"1. a\n", ""))

    def test_help(self):
        for flag in ("-h", "--help"):
            code, out, err = self.call([flag])
            self.assertEqual(code, 0)
            self.assertIn("todo-md", out.decode("utf-8"))
            self.assertEqual(err, "")

    def test_single_write_then_flush(self):
        path = self.make("todo.txt", "买牛奶\n交水费\n写周报\n".encode("utf-8"))
        out = mock.Mock()
        code = cli.main([path], out, io.StringIO())
        self.assertEqual(code, 0)
        self.assertEqual(out.method_calls, [mock.call.write(AC1_BYTES), mock.call.flush()])


class UsageErrorTest(_Base):
    def assert_usage_error(self, argv, *fragments):
        code, out, err = self.call(argv)
        self.assertEqual(code, 2)
        self.assertEqual(out, b"")
        for fragment in fragments:
            self.assertIn(fragment, err)
        self.assertIn("用法：todo-md", err)
        return err

    def test_ac008_no_args(self):
        self.assert_usage_error([], "未指定待办文件")

    def test_ac008_two_files(self):
        a = self.make("a.txt", b"a\n")
        b = self.make("b.txt", b"b\n")
        self.assert_usage_error([a, b], "只能指定一个待办文件", "2")

    def test_unknown_option_reports_position_not_value(self):
        err = self.assert_usage_error(["a.txt", "--secret-xyz"], "第 2 个参数", "不支持的选项")
        self.assertNotIn("secret-xyz", err)

    def test_help_with_other_args_is_unsupported_option(self):
        self.assert_usage_error(["a.txt", "-h"], "第 2 个参数", "不支持的选项")

    def test_dash_means_stdin_rejected(self):
        self.assert_usage_error(["-"], "第 1 个参数", "标准输入")

    def test_first_bad_option_wins(self):
        self.assert_usage_error(["-a", "-"], "第 1 个参数", "不支持的选项")

    def test_double_dash_counts_toward_position_and_files(self):
        self.assert_usage_error(["--", "a", "b"], "只能指定一个待办文件")
        self.assert_usage_error(["--"], "未指定待办文件")


class FileErrorTest(_Base):
    def assert_file_error(self, path, reason, secret=None):
        code, out, err = self.call([path])
        self.assertNotEqual(code, 0)
        self.assertEqual(code, 1)
        self.assertEqual(out, b"")
        self.assertIn(path, err)
        self.assertIn(reason, err)
        self.assertEqual(err.count("\n"), 1)
        if secret is not None:
            self.assertNotIn(secret, err)
        return err

    def test_ac4_missing(self):
        self.assert_file_error(os.path.join(self.dir, "nope.txt"), "文件不存在")

    def test_directory(self):
        self.assert_file_error(self.dir, "这是一个目录")

    def test_not_regular_file(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("当前系统没有 mkfifo")
        path = os.path.join(self.dir, "fifo")
        os.mkfifo(path)
        self.assert_file_error(path, "不是普通文件")

    def test_invalid_utf8(self):
        path = self.make("gbk.txt", "买牛奶\n".encode("gbk"))
        self.assert_file_error(path, "不是有效的 UTF-8 文本", secret="买牛奶")

    def test_permission_denied_simulated(self):  # 退回意见 5：不依赖运行用户
        path = self.make("secret.txt", "买牛奶\n".encode("utf-8"))
        with mock.patch(
            "todo_md.cli.open", side_effect=PermissionError(13, "Permission denied"), create=True
        ):
            self.assert_file_error(path, "没有读取权限", secret="买牛奶")

    def test_read_error_midway_simulated(self):
        path = self.make("todo.txt", "买牛奶\n".encode("utf-8"))

        class Broken(io.BytesIO):
            def read(self, *args):
                raise OSError(5, "Input/output error")

        with mock.patch("todo_md.cli.open", return_value=Broken(b"x"), create=True):
            err = self.assert_file_error(path, "读取出错", secret="买牛奶")
        self.assertIn("Input/output error", err)

    def test_not_found_at_open_simulated(self):  # 检查与打开之间被删除
        path = self.make("todo.txt", b"a\n")
        with mock.patch(
            "todo_md.cli.open", side_effect=FileNotFoundError(2, "No such file"), create=True
        ):
            self.assert_file_error(path, "文件不存在")


class BrokenPipeTest(_Base):
    def test_flush_broken_pipe_propagates_without_stderr(self):
        path = self.make("todo.txt", "买牛奶\n".encode("utf-8"))

        class ClosedOnFlush(io.BytesIO):
            def flush(self):
                raise BrokenPipeError(32, "Broken pipe")

        err = io.StringIO()
        with self.assertRaises(BrokenPipeError):
            cli.main([path], ClosedOnFlush(), err)
        self.assertEqual(err.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
