"""`bitz_sdd.journal_reason` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-033 AC-01・AC-02）。"""

from __future__ import annotations

import unittest

from bitz_sdd.journal_reason import resolve_journal_option_items

DEFAULT_OPTIONS: tuple[tuple[str, str], ...] = (
    ("--status", "状態"),
    ("--did", "行ったこと"),
    ("--result", "検証と結果"),
    ("--reason", "止まった理由"),
    ("--resume", "再開の条件"),
    ("--next", "次に行うこと"),
    ("--summary", "要約"),
)


class ResolveJournalOptionItemsTest(unittest.TestCase):
    def test_correction_status_replaces_reason_item_and_preserves_table_order(self) -> None:
        """AC-01: 状態が 訂正（前後空白付き含む）のとき --reason が 訂正の理由 になり、表の順を保つ。"""
        expected = (
            ("--status", "状態"),
            ("--did", "行ったこと"),
            ("--result", "検証と結果"),
            ("--reason", "訂正の理由"),
            ("--resume", "再開の条件"),
            ("--next", "次に行うこと"),
            ("--summary", "要約"),
        )
        for status in ("訂正", " 訂正 ", "\t訂正\n", "\u3000訂正\u3000"):
            with self.subTest(status=status):
                resolved = resolve_journal_option_items(
                    DEFAULT_OPTIONS,
                    status,
                    correction_status="訂正",
                    stop_reason_item="止まった理由",
                    correction_reason_item="訂正の理由",
                )
                self.assertEqual(resolved, expected)

    def test_non_correction_statuses_keep_stop_reason_item(self) -> None:
        """AC-02 / REQ-043:AC-03: 停止・進行中・完了待ち・再確認・未指定・空・未知状態では 止まった理由 のまま表の順を保つ。"""
        for status in ("停止", "進行中", "完了待ち", "再確認", " 再確認 ", " 停止 ", None, "", "   ", "未知の状態", "訂正中"):
            with self.subTest(status=status):
                resolved = resolve_journal_option_items(
                    DEFAULT_OPTIONS,
                    status,
                    correction_status="訂正",
                    stop_reason_item="止まった理由",
                    correction_reason_item="訂正の理由",
                )
                self.assertEqual(resolved, DEFAULT_OPTIONS)

    def test_custom_constants_and_purity(self) -> None:
        """カスタム定数名へ追従し、入力シーケンスを変更しない。"""
        options = [
            ("--state", "state"),
            ("--why", "stop_why"),
            ("--tail", "tail"),
        ]
        snapshot = list(options)
        resolved = resolve_journal_option_items(
            options,
            " fix ",
            correction_status="fix",
            stop_reason_item="stop_why",
            correction_reason_item="fix_why",
        )
        self.assertEqual(
            resolved,
            (
                ("--state", "state"),
                ("--why", "fix_why"),
                ("--tail", "tail"),
            ),
        )
        self.assertEqual(options, snapshot)

    def test_empty_option_items(self) -> None:
        """空のオプション列でも例外を出さず空タプルを返す。"""
        self.assertEqual(
            resolve_journal_option_items(
                (),
                "訂正",
                correction_status="訂正",
                stop_reason_item="止まった理由",
                correction_reason_item="訂正の理由",
            ),
            (),
        )
        self.assertEqual(
            resolve_journal_option_items(
                (),
                "停止",
                correction_status="訂正",
                stop_reason_item="止まった理由",
                correction_reason_item="訂正の理由",
            ),
            (),
        )


if __name__ == "__main__":
    unittest.main()
