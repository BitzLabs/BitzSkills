"""`bitz_sdd.core_argv` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-042 AC-01〜AC-03）。"""

from __future__ import annotations

import unittest

from bitz_sdd.core_argv import DEFAULT_CORE, parse_core_argv


class ParseCoreArgvTest(unittest.TestCase):
    def test_unset_empty_or_whitespace_returns_default(self) -> None:
        """AC-01: 未設定・空文字列・空白文字のみの場合は既定の ("bitz",) を返す。"""
        for value in (None, "", " ", "\t", "\n", " \t\r\n ", "\u3000"):
            with self.subTest(value=value):
                result = parse_core_argv(value)
                self.assertTrue(result.ok)
                self.assertEqual(result.argv, (DEFAULT_CORE,))
                self.assertIsNone(result.error)

    def test_posix_quoting_and_escaping(self) -> None:
        """AC-02: 単一/二重引用符・空白含むパス・バックスラッシュエスケープを POSIX 規則で分割する。"""
        cases: list[tuple[str, tuple[str, ...]]] = [
            (" uv  run --project p\tbitz ", ("uv", "run", "--project", "p", "bitz")),
            ('"/path/with space/bitz"', ("/path/with space/bitz",)),
            ("'/path/with space/bitz' '--flag' 'value with space'", ("/path/with space/bitz", "--flag", "value with space")),
            (r'/path/with\ space/bitz --opt a\"b', ("/path/with space/bitz", "--opt", 'a"b')),
            ('"/my dir/bitz" \'a "b" \\c\' "d \'e\' f"', ("/my dir/bitz", 'a "b" \\c', "d 'e' f")),
            ('"/tmp/テスト 用/bitz" --flag "日本語 引数"', ("/tmp/テスト 用/bitz", "--flag", "日本語 引数")),
            ('bitz ""', ("bitz", "")),
            ("bitz ''", ("bitz", "")),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                result = parse_core_argv(value)
                self.assertTrue(result.ok)
                self.assertEqual(result.argv, expected)
                self.assertIsNone(result.error)

    def test_shell_metacharacters_are_preserved_literally(self) -> None:
        """AC-02: シェルメタ文字は解釈せず通常の引数要素として保持する。"""
        cases: list[tuple[str, tuple[str, ...]]] = [
            ("bitz ;echo |cat $(id) `uname` $HOME >out", ("bitz", ";echo", "|cat", "$(id)", "`uname`", "$HOME", ">out")),
            ('"/path/with space/bitz" ";echo" "|cat" "$(id)"', ("/path/with space/bitz", ";echo", "|cat", "$(id)")),
            ("bitz 'a;b|c$(d)'", ("bitz", "a;b|c$(d)")),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                result = parse_core_argv(value)
                self.assertTrue(result.ok)
                self.assertEqual(result.argv, expected)
                self.assertIsNone(result.error)

    def test_syntax_errors_and_empty_first_element_return_error_without_raising(self) -> None:
        """AC-03: 未閉鎖引用符・末尾単独バックスラッシュ・空引用符・先頭空要素は例外にせずエラー結果を返す。"""
        invalid_cases = [
            '"/path/with space/bitz',
            "'/path/with space/bitz",
            'bitz "unclosed',
            "bitz 'unclosed",
            "\\",
            "bitz \\",
            "/path/bitz\\",
            '""',
            "''",
            '"" ""',
            "'' ''",
            '"" --flag',
            "'' --flag",
            '"" bitz',
        ]
        for value in invalid_cases:
            with self.subTest(value=value):
                result = parse_core_argv(value)
                self.assertFalse(result.ok)
                self.assertIsNone(result.argv)
                self.assertIsInstance(result.error, str)
                self.assertTrue(result.error)


if __name__ == "__main__":
    unittest.main()
