"""`bitz_sdd.task_size` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-032 AC-01〜AC-03）。"""

from __future__ import annotations

import unittest

from bitz_sdd.task_size import (
    BOM,
    count_task_body_size,
    count_text_size,
    exceeds_size_guideline,
    extract_task_body,
    normalize_task_text,
)


class NormalizeTaskTextTest(unittest.TestCase):
    def test_removes_single_leading_bom_only(self) -> None:
        self.assertEqual(normalize_task_text(BOM + "---\nid: TASK-001\n---\n"), "---\nid: TASK-001\n---\n")
        self.assertEqual(normalize_task_text(BOM + BOM + "---\n"), BOM + "---\n")

    def test_normalizes_crlf_and_cr_to_lf(self) -> None:
        self.assertEqual(normalize_task_text("a\r\nb\rc\n"), "a\nb\nc\n")


class ExtractTaskBodyTest(unittest.TestCase):
    def test_empty_body_variants(self) -> None:
        cases = {
            "閉じ --- 直後に LF が 1 つだけ": "---\nid: TASK-001\n---\n",
            "閉じ --- 直後がファイル終端": "---\nid: TASK-001\n---",
            "空フロントマター + LF 1 つ": "---\n---\n",
            "空フロントマター + ファイル終端": "---\n---",
            "BOM + CRLF + 閉じ --- 直後に CRLF 1 つ": BOM + "---\r\nid: TASK-001\r\n---\r\n",
            "CR 改行 + 閉じ --- 直後に CR 1 つ": "---\rid: TASK-001\r---\r",
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                self.assertEqual(extract_task_body(text), "")
                self.assertEqual(count_task_body_size(text), (0, 0))

    def test_two_newlines_after_closing_delimiter_yields_single_lf(self) -> None:
        text = "---\nid: TASK-001\n---\n\n"
        self.assertEqual(extract_task_body(text), "\n")
        self.assertEqual(count_task_body_size(text), (1, 1))

    def test_trailing_newline_presence_and_unicode_codepoints(self) -> None:
        self.assertEqual(count_task_body_size("---\nid: TASK-001\n---\nabc"), (3, 1))
        self.assertEqual(count_task_body_size("---\nid: TASK-001\n---\nabc\n"), (4, 1))
        self.assertEqual(count_task_body_size("---\nid: TASK-001\n---\na\nb"), (3, 2))
        self.assertEqual(count_task_body_size("---\nid: TASK-001\n---\na\nb\n"), (4, 2))
        # 日本語と絵文字は Unicode コードポイント単位で数える
        self.assertEqual(count_task_body_size("---\nid: TASK-001\n---\nあ😀\n"), (3, 1))

    def test_crlf_and_cr_body_normalization(self) -> None:
        text = "---\r\nid: TASK-001\r\n---\r\nline1\r\nline2\r"
        self.assertEqual(extract_task_body(text), "line1\nline2\n")
        self.assertEqual(count_task_body_size(text), (12, 2))

    def test_leading_bom_removed_before_frontmatter_check(self) -> None:
        text = BOM + "---\nid: TASK-001\n---\n# TASK-001\n"
        self.assertEqual(extract_task_body(text), "# TASK-001\n")
        self.assertEqual(count_task_body_size(text), (11, 1))

    def test_non_exact_delimiter_lines_inside_frontmatter_are_ignored(self) -> None:
        text = (
            "---\n"
            "id: TASK-001\n"
            "note: |\n"
            "--- \n"
            "  ---\n"
            "----\n"
            "---\n"
            "本文\n"
        )
        self.assertEqual(extract_task_body(text), "本文\n")
        self.assertEqual(count_task_body_size(text), (3, 1))

    def test_horizontal_rule_in_body_is_preserved(self) -> None:
        text = "---\nid: TASK-001\n---\n# 見出し\n---\n本文\n"
        self.assertEqual(extract_task_body(text), "# 見出し\n---\n本文\n")
        self.assertEqual(count_task_body_size(text), (13, 3))

    def test_large_frontmatter_with_short_body(self) -> None:
        addresses = "".join(f"    - REQ-001:AC-{i:02d}\n" for i in range(1, 121))
        frontmatter = f"---\nid: TASK-001\ntitle: {'あ' * 100}\nrelations:\n  addresses:\n{addresses}---\n"
        body = "# TASK-001 作業\n\n短い本文。\n"
        full_text = frontmatter + body
        # ファイル全体は 80 行・3,000 字を超える規模でも、本文だけを数える
        self.assertGreater(count_text_size(full_text)[1], 80)
        self.assertEqual(extract_task_body(full_text), body)
        self.assertEqual(count_task_body_size(full_text), (len(body), 3))

    def test_invalid_inputs_without_valid_frontmatter_raise_value_error(self) -> None:
        invalid_cases = {
            "空文字列": "",
            "開始区切りのみ": "---",
            "開始区切り + 改行のみ": "---\n",
            "1 行目に末尾空白": "--- \nid: TASK-001\n---\nbody\n",
            "1 行目にインデント": "  ---\nid: TASK-001\n---\nbody\n",
            "フロントマターなし見出し開始": "# TASK-001\nbody\n",
            "BOM が 2 つ": BOM + BOM + "---\nid: TASK-001\n---\nbody\n",
            "閉じ --- がない（末尾 LF あり）": "---\nid: TASK-001\nstatus: open\n",
            "閉じ --- がない（末尾 LF なし）": "---\nid: TASK-001\nstatus: open",
            "閉じ候補が末尾空白やインデントのみ": "---\nid: TASK-001\n--- \n  ---\n",
        }
        for name, text in invalid_cases.items():
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    extract_task_body(text)


class SizeGuidelineBoundaryTest(unittest.TestCase):
    def test_exact_limit_and_limit_plus_one(self) -> None:
        # ちょうど 3,000 字・ちょうど 80 行は超えない
        exact_lines_body = "a\n" * 80
        chars, lines = count_task_body_size("---\nid: TASK-001\n---\n" + exact_lines_body)
        self.assertEqual((chars, lines), (160, 80))
        self.assertFalse(exceeds_size_guideline(chars, lines, 3000, 80))

        over_lines_body = "a\n" * 81
        chars, lines = count_task_body_size("---\nid: TASK-001\n---\n" + over_lines_body)
        self.assertEqual((chars, lines), (162, 81))
        self.assertTrue(exceeds_size_guideline(chars, lines, 3000, 80))

        exact_chars_body = "a" * 2999 + "\n"
        chars, lines = count_task_body_size("---\nid: TASK-001\n---\n" + exact_chars_body)
        self.assertEqual((chars, lines), (3000, 1))
        self.assertFalse(exceeds_size_guideline(chars, lines, 3000, 80))

        over_chars_body = "a" * 3000 + "\n"
        chars, lines = count_task_body_size("---\nid: TASK-001\n---\n" + over_chars_body)
        self.assertEqual((chars, lines), (3001, 1))
        self.assertTrue(exceeds_size_guideline(chars, lines, 3000, 80))

        self.assertTrue(exceeds_size_guideline(3001, 81, 3000, 80))
        self.assertFalse(exceeds_size_guideline(0, 0, 3000, 80))


if __name__ == "__main__":
    unittest.main()
