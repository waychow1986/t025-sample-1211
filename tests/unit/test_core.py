"""core 模块的单元测试。"""
from __future__ import annotations

import unittest

from todo_md.core import (
    WHITESPACE,
    InvalidEncodingError,
    decode_input,
    extract_items,
    render_markdown,
    split_lines,
)


class DecodeInputTest(unittest.TestCase):
    def test_utf8(self):
        self.assertEqual(decode_input("买牛奶\n".encode("utf-8")), "买牛奶\n")

    def test_strips_one_leading_bom_only(self):
        data = b"\xef\xbb\xbf" + "\ufeff买牛奶".encode("utf-8")
        self.assertEqual(decode_input(data), "\ufeff买牛奶")

    def test_invalid_utf8_raises_value_error_without_content(self):
        data = "买牛奶".encode("gbk")
        with self.assertRaises(InvalidEncodingError) as ctx:
            decode_input(data)
        self.assertIsInstance(ctx.exception, ValueError)
        self.assertNotIn("买", str(ctx.exception))
        self.assertNotIn("\\x", str(ctx.exception))

    def test_empty(self):
        self.assertEqual(decode_input(b""), "")


class SplitLinesTest(unittest.TestCase):
    def test_lf_crlf_and_no_trailing_newline_are_equivalent(self):  # AC-006
        lf = split_lines("a\nb\nc\n")
        crlf = split_lines("a\r\nb\r\nc\r\n")
        bare = split_lines("a\nb\nc")
        self.assertEqual([x for x in lf if x], ["a", "b", "c"])
        self.assertEqual(lf, crlf)
        self.assertEqual([x for x in bare if x], ["a", "b", "c"])
        for line in lf + crlf + bare:
            self.assertNotIn("\r", line)
            self.assertNotIn("\n", line)

    def test_lone_cr_and_unicode_separators_are_text(self):  # R5
        self.assertEqual(split_lines("a\rb c\x0bd\n"), ["a\rb c\x0bd", ""])

    def test_only_one_trailing_cr_removed(self):
        self.assertEqual(split_lines("a\r\r\n"), ["a\r", ""])


class ExtractItemsTest(unittest.TestCase):
    def test_whitespace_definition(self):  # A-6
        self.assertEqual(set(WHITESPACE), {" ", "\t", "\u3000"})

    def test_ac1_three_lines(self):
        self.assertEqual(extract_items("买牛奶\n交水费\n写周报\n"), ["买牛奶", "交水费", "写周报"])

    def test_ac2_blank_line_skipped(self):
        self.assertEqual(extract_items("买牛奶\n\n交水费\n"), ["买牛奶", "交水费"])

    def test_ac3_strip_edges_keep_middle(self):
        text = "  买牛奶，两盒！ \t\n\u3000交 水费\u3000\n"
        self.assertEqual(extract_items(text), ["买牛奶，两盒！", "交 水费"])

    def test_ac005_whitespace_only_lines_skipped(self):
        text = "a\n   \n\t\t\n\u3000\u3000\n \t\u3000 \nb\n"
        self.assertEqual(extract_items(text), ["a", "b"])

    def test_ac005_nbsp_kept(self):
        self.assertEqual(extract_items("\u00a0买牛奶\u00a0\n"), ["\u00a0买牛奶\u00a0"])

    def test_ac005_zero_width_kept(self):
        self.assertEqual(extract_items("\u200b\n"), ["\u200b"])

    def test_ac007_empty_and_blank_only(self):
        self.assertEqual(extract_items(""), [])
        self.assertEqual(extract_items("\n\n \t\n\u3000\r\n"), [])

    def test_crlf(self):
        self.assertEqual(extract_items("买牛奶\r\n\r\n交水费"), ["买牛奶", "交水费"])

    def test_order_and_duplicates_preserved(self):  # FR-004
        self.assertEqual(extract_items("b\na\nb\n"), ["b", "a", "b"])


class RenderMarkdownTest(unittest.TestCase):
    def test_ac1(self):
        self.assertEqual(
            render_markdown(["买牛奶", "交水费", "写周报"]),
            "1. 买牛奶\n2. 交水费\n3. 写周报\n",
        )

    def test_empty(self):
        self.assertEqual(render_markdown([]), "")

    def test_ac010_no_escaping(self):
        self.assertEqual(
            render_markdown(["*重要*", "# 标题", "1. x"]),
            "1. *重要*\n2. # 标题\n3. 1. x\n",
        )

    def test_numbering_beyond_nine(self):
        out = render_markdown([str(i) for i in range(12)])
        self.assertTrue(out.endswith("12. 11\n"))


if __name__ == "__main__":
    unittest.main()
