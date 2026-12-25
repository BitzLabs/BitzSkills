"""`bitz_sdd.lint_diff` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-029 AC-02〜AC-04）。"""

from __future__ import annotations

import unittest

from bitz_sdd.lint_diff import (
    DIFF_TARGET_CODES,
    DiffItem,
    filter_new_warning_indices,
    filter_new_warnings,
    forbid_struct_key,
    is_diff_target,
)

EXPECTED_TARGET_CODES = frozenset(
    {
        "GLOSSARY-FORBID-TERM",
        "GLOSSARY-RELATED-MISSING",
        "GLOSSARY-DEFINED-BY-SUPERSEDED",
        "ADR-SIZE",
        "TASK-SIZE",
        "NOTE-SIZE",
        "JOURNAL-SIZE",
        "NOTE-FACT-EVIDENCE",
        "JOURNAL-ORDER",
        "EXT-RELATED-MISSING",
        "MS-ORDER-TARGET",
    }
)

ALWAYS_KEEP_WARNING_CODES = (
    "PLAN-CHECK-CHANGED",
    "PLAN-REGRESSION",
    "EXT-BASE-UNAVAILABLE",
    "NOTE-FILE-UNKNOWN",
    "JOURNAL-FILE-UNKNOWN",
    "PLANS-FILE-UNKNOWN",
    "GLOSSARY-FILE-UNKNOWN",
    "NOTE-ATTACH-ORPHAN",
    "NOTE-ATTACH-UNUSED",
    "SPIKE-NOTE",
    "SPIKE-LEFTOVER",
)


class TargetClassificationTest(unittest.TestCase):
    def test_diff_target_codes_match_spec(self) -> None:
        self.assertEqual(DIFF_TARGET_CODES, EXPECTED_TARGET_CODES)
        self.assertEqual(len(DIFF_TARGET_CODES), 11)

    def test_is_diff_target(self) -> None:
        for code in sorted(EXPECTED_TARGET_CODES):
            self.assertTrue(is_diff_target(DiffItem(code, "warning", ".spec/a.md", 1)))
            self.assertTrue(is_diff_target(DiffItem(code, "warning", ".spec/a.md", None)))
            self.assertFalse(is_diff_target(DiffItem(code, "warning", None, None)))
            self.assertFalse(is_diff_target(DiffItem(code, "error", ".spec/a.md", 1)))
            self.assertFalse(is_diff_target(DiffItem(code, "info", ".spec/a.md", 1)))

        for code in ALWAYS_KEEP_WARNING_CODES:
            self.assertFalse(is_diff_target(DiffItem(code, "warning", ".spec/a.md", None)))


class ForbidStructKeyTest(unittest.TestCase):
    def test_empty_matches(self) -> None:
        self.assertEqual(forbid_struct_key([]), ())

    def test_single_match(self) -> None:
        self.assertEqual(forbid_struct_key([("TERM-CORE-001", "旧称")]), ("旧称", "TERM-CORE-001"))

    def test_multiple_matches_pick_min_by_codepoint(self) -> None:
        # (termId, matchedWord) のコードポイント辞書順で最小の組から (matchedWord, termId) を返す
        matches_a = [
            ("TERM-B-001", "aaa"),
            ("TERM-A-002", "zzz"),
            ("TERM-A-001", "bbb"),
            ("TERM-A-001", "aaa"),
        ]
        matches_b = list(reversed(matches_a))
        self.assertEqual(forbid_struct_key(matches_a), ("aaa", "TERM-A-001"))
        self.assertEqual(forbid_struct_key(matches_b), ("aaa", "TERM-A-001"))


class FilterNewWarningsTest(unittest.TestCase):
    def test_empty_baseline_keeps_all(self) -> None:
        current = [
            DiffItem("ADR-SIZE", "warning", ".spec/decisions/ADR-001.md", None),
            DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 10, ("旧語", "TERM-A-001")),
        ]
        self.assertEqual(filter_new_warnings(current, []), current)
        self.assertEqual(filter_new_warning_indices(current, []), [0, 1])

    def test_exact_match_offsets_one_to_one(self) -> None:
        w1 = DiffItem("ADR-SIZE", "warning", ".spec/decisions/ADR-001.md", None)
        w2 = DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 11, ("旧語", "TERM-A-001"))
        self.assertEqual(filter_new_warnings([w1, w2], [w1, w2]), [])

    def test_line_shift_and_addition_in_same_file(self) -> None:
        # 基準版 10 行目の警告が現行で 12 行目にずれ、さらに 14 行目に増えた
        base = [
            DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 10, ("旧語", "TERM-A-001")),
        ]
        current = [
            DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 12, ("旧語", "TERM-A-001")),
            DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 14, ("旧語", "TERM-A-001")),
        ]
        self.assertEqual(filter_new_warnings(current, base), [current[1]])
        # 入力順が逆でも line 昇順で 12 行目が相殺され 14 行目が残る
        self.assertEqual(filter_new_warnings([current[1], current[0]], base), [current[1]])

    def test_stage1_exact_match_precedes_stage2_loose_match(self) -> None:
        # 基準版 10 行目が現行 10 行目と完全一致で相殺され、5 行目が新規として残る
        base = [
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 10),
        ]
        current = [
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 5),
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 10),
        ]
        self.assertEqual(filter_new_warnings(current, base), [current[0]])

    def test_stage1_and_stage2_combined(self) -> None:
        base = [
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 10),
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 20),
        ]
        current = [
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 10),
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 25),
        ]
        self.assertEqual(filter_new_warnings(current, base), [])

    def test_line_none_ordered_before_integer_lines_in_stage2(self) -> None:
        base = [
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 10),
        ]
        current = [
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", None),
            DiffItem("NOTE-FACT-EVIDENCE", "warning", ".spec/notes/NOTE-001.md", 12),
        ]
        self.assertEqual(filter_new_warnings(current, base), [current[1]])

    def test_struct_key_distinguishes_forbid_terms_on_same_line(self) -> None:
        base = [
            DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 10, ("旧語A", "TERM-A-001")),
        ]
        current = [
            DiffItem("GLOSSARY-FORBID-TERM", "warning", ".spec/requirements/REQ-001.md", 10, ("旧語B", "TERM-B-001")),
        ]
        self.assertEqual(filter_new_warnings(current, base), current)

    def test_errors_infos_and_always_keep_warnings_are_preserved(self) -> None:
        keep_items = [
            DiffItem("LINK-BROKEN", "error", ".spec/notes/NOTE-001.md", 5),
            DiffItem("DOC-ORPHAN", "info", ".spec/notes/NOTE-001.md", None),
            DiffItem("GLOSSARY-FORBID-TERM", "warning", None, None),
            *(DiffItem(code, "warning", ".spec/x", None) for code in ALWAYS_KEEP_WARNING_CODES),
        ]
        offset_item = DiffItem("ADR-SIZE", "warning", ".spec/decisions/ADR-001.md", None)
        current = [*keep_items, offset_item]
        # 基準版に同じエラー・info・常に残す警告・対象警告があっても、対象警告だけが相殺される
        baseline = [*keep_items, offset_item]
        self.assertEqual(filter_new_warnings(current, baseline), keep_items)


if __name__ == "__main__":
    unittest.main()
