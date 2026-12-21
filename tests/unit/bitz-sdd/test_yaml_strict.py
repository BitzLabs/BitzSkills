"""YAML の厳格な読み方（spec/01_共通契約.md §5）の単体試験。"""

from __future__ import annotations

import sys
import unittest

from bitz_sdd import yamlstrict
from bitz_sdd.textdoc import FrontmatterMissing, read_document


class ScalarsAreStrings(unittest.TestCase):
    def test_implicit_types_stay_strings(self) -> None:
        value = yamlstrict.load_mapping(
            "a: 2027\nb: true\nc: null\nd: ~\ne: 2027-03-31\nf: 1.0\ng: 0x10\nh: .inf\ni: no\nj: 1_000\n"
        )
        self.assertEqual(
            value,
            {
                "a": "2027",
                "b": "true",
                "c": "null",
                "d": "~",
                "e": "2027-03-31",
                "f": "1.0",
                "g": "0x10",
                "h": ".inf",
                "i": "no",
                "j": "1_000",
            },
        )

    def test_empty_value_is_empty_string(self) -> None:
        self.assertEqual(yamlstrict.load_mapping("a:\nb: ''\n"), {"a": "", "b": ""})

    def test_keys_are_strings(self) -> None:
        self.assertEqual(yamlstrict.load_mapping("1: a\ntrue: b\n"), {"1": "a", "true": "b"})

    def test_nested_structures_and_block_scalars(self) -> None:
        value = yamlstrict.load_mapping("a:\n  - x\n  - [y, z]\nb: {c: d}\ne: |\n  t\n# 注釈\n")
        self.assertEqual(value, {"a": ["x", ["y", "z"]], "b": {"c": "d"}, "e": "t\n"})

    def test_folded_scalars_have_no_marks_of_the_parser(self) -> None:
        """折り返しの形（>）の値に、ruamel.yaml が折った位置に残す印（U+0007）が入らない。引用符の中の制御文字は残す。"""
        self.assertEqual(yamlstrict.load_mapping("a: >-\n  一\n  二\n\n  三\n    四\n"), {"a": "一 二\n三\n  四"})
        self.assertEqual(yamlstrict.load_mapping('a: "\\a"\n'), {"a": "\a"})

    def test_quoted_merge_key_is_a_string_key(self) -> None:
        # マージキーは引用符のない << だけである。引用符で囲んだ "<<" はただの文字列のキーとして読む
        self.assertEqual(yamlstrict.load_mapping('"<<": a\n'), {"<<": "a"})

    def test_explicit_scalar_key(self) -> None:
        self.assertEqual(yamlstrict.load_mapping("? a\n: b\n"), {"a": "b"})

    def test_single_explicit_document(self) -> None:
        self.assertEqual(yamlstrict.load_mapping("--- \na: b\n...\n"), {"a": "b"})


class ForbiddenForms(unittest.TestCase):
    CASES = {
        "標準のタグ": "a: !!int 1\n",
        "文字列のタグ": "a: !!str x\n",
        "独自のタグ": "a: !foo x\n",
        "非特定のタグ": "a: ! x\n",
        "マッピングのタグ": "a: !!map {b: c}\n",
        "列のタグ": "a: !!seq [b]\n",
        "キーのタグ": "!!str a: b\n",
        "トップレベルのタグ": "!!map\na: b\n",
        "アンカー": "a: &x 1\n",
        "マッピングのアンカー": "a: &x {b: c}\n",
        "エイリアス": "a: &x 1\nb: *x\n",
        "マージキー": "<<: {a: 1}\n",
        "エイリアスのマージキー": "base: &b {a: 1}\nc:\n  <<: *b\n",
        "重複したキー": "a: 1\na: 2\n",
        "入れ子の重複したキー": "a:\n  b: 1\n  b: 2\n",
        "引用符の有無が違う重複したキー": "a: 1\n'a': 2\n",
        "列のキー": "? [a, b]\n: c\n",
        "マッピングのキー": "? {a: b}\n: c\n",
        "ブロックの列のキー": "? - a\n: c\n",
        "複数のドキュメント": "a: 1\n--- \nb: 2\n",
        "終わりの記号の後のドキュメント": "a: 1\n...\n---\nb: 2\n",
        "構文の誤り": "a: [b\n",
        "字下げの誤り": "a: b\n c: d\n",
        "トップレベルが列": "- a\n- b\n",
        "トップレベルがスカラー": "a\n",
        "空": "",
        "注釈だけ": "# 注釈\n",
        "制御文字": "a: \x07\n",
    }

    def test_each_form_is_rejected(self) -> None:
        for name, text in self.CASES.items():
            with self.subTest(name=name):
                with self.assertRaises(yamlstrict.YamlInvalid):
                    yamlstrict.load_mapping(text)

    def test_deep_nesting_does_not_crash(self) -> None:
        # 深い入れ子でも、YamlInvalid 以外の例外（RecursionError など）で落ちないことを確かめる。
        # 入れ子の深さは、再帰の上限を超える深さにする。ruamel.yaml の走査は深さの2乗以上の時間がかかる
        # （深さ1500で約3秒）ので、深さを大きくする代わりに、この試験の間だけ再帰の上限を下げる。
        # 上限は、いまのスタックの深さに headroom を足した値とする。今の実装（スタックを自分で持つ）が使う
        # 追加のフレームは約20で、入れ子1段ごとに1つ以上のフレームを使う再帰の実装は、depth 段で必ず上限を超える。
        headroom = 100
        depth = 300
        text = "a: " + "[" * depth + "]" * depth + "\n"
        frame = sys._getframe()
        current = 0
        while frame is not None:
            current += 1
            frame = frame.f_back
        original_limit = sys.getrecursionlimit()
        sys.setrecursionlimit(current + headroom)
        try:
            value = yamlstrict.load_mapping(text)
        except yamlstrict.YamlInvalid:
            return
        finally:
            sys.setrecursionlimit(original_limit)
        node = value["a"]
        for _ in range(depth - 1):
            node = node[0]
        self.assertEqual(node, [])


class FrontmatterDelimiters(unittest.TestCase):
    def test_delimiter_is_exactly_three_hyphens(self) -> None:
        document = read_document("---\na: b\n---\n本文\n")
        self.assertEqual(document.frontmatter, {"a": "b"})
        self.assertEqual(document.body_lines, ["本文"])
        self.assertEqual(document.body_start, 3)

    def test_trailing_space_line_is_yaml_not_delimiter(self) -> None:
        # 1行目が "--- " なら区切りではない
        with self.assertRaises(FrontmatterMissing):
            read_document("--- \na: b\n---\n")
        # 中の "--- " は2つ目のドキュメントになる
        with self.assertRaises(yamlstrict.YamlInvalid):
            read_document("---\na: b\n--- \nc: d\n---\n")
        # 閉じの行が "---- " なら閉じない
        with self.assertRaises(FrontmatterMissing):
            read_document("---\na: b\n----\n")

    def test_bom_is_not_removed(self) -> None:
        with self.assertRaises(FrontmatterMissing):
            read_document("\ufeff---\na: b\n---\n")

    def test_newlines_are_normalized(self) -> None:
        crlf = read_document("---\r\na: b\r\n---\r\n本文\r\n")
        cr = read_document("---\ra: b\r---\r本文\r")
        self.assertEqual(crlf.frontmatter, {"a": "b"})
        self.assertEqual(cr.frontmatter, {"a": "b"})
        self.assertEqual(crlf.text, "---\na: b\n---\n本文\n")
        self.assertEqual(cr.text, crlf.text)
        # フロントマターの大きさは、区切りの2行の間の各行を、LF を含めて数える
        self.assertEqual(crlf.frontmatter_bytes, len("a: b\n"))

    def test_frontmatter_bytes_counts_utf8(self) -> None:
        document = read_document("---\ntitle: 日本語\nb: c\n---\n")
        self.assertEqual(document.frontmatter_bytes, len("title: 日本語\nb: c\n".encode("utf-8")))

    def test_empty_frontmatter_is_invalid(self) -> None:
        with self.assertRaises(yamlstrict.YamlInvalid):
            read_document("---\n---\n")

    def test_unclosed_frontmatter(self) -> None:
        with self.assertRaises(FrontmatterMissing):
            read_document("---\na: b\n")


if __name__ == "__main__":
    unittest.main()
