"""`bitz_sdd.journal_status` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-043 AC-01・AC-02・AC-04・AC-05）。"""

from __future__ import annotations

import unittest

from bitz_sdd.journal_status import is_closed_append_allowed, resolve_open_task_display

DEFAULT_CLOSED_ALLOWED: tuple[str, ...] = ("訂正", "再確認")


class IsClosedAppendAllowedTest(unittest.TestCase):
    def test_allowed_statuses_return_true(self) -> None:
        """訂正と再確認は完了済み TASK への追記が許可される。"""
        for status in ("訂正", "再確認"):
            with self.subTest(status=status):
                self.assertTrue(
                    is_closed_append_allowed(status, closed_allowed_statuses=DEFAULT_CLOSED_ALLOWED)
                )

    def test_disallowed_or_missing_statuses_return_false(self) -> None:
        """進行中・停止・完了待ち・None・空・空白付き・未知状態は許可されない。"""
        for status in ("進行中", "停止", "完了待ち", None, "", " 再確認 ", "訂正中", "未知の状態"):
            with self.subTest(status=status):
                self.assertFalse(
                    is_closed_append_allowed(status, closed_allowed_statuses=DEFAULT_CLOSED_ALLOWED)
                )

    def test_follows_custom_closed_allowed_statuses(self) -> None:
        """呼び出し元が渡した closed_allowed_statuses に追従する。"""
        self.assertTrue(is_closed_append_allowed("audit", closed_allowed_statuses=("audit",)))
        self.assertFalse(is_closed_append_allowed("再確認", closed_allowed_statuses=("訂正",)))
        self.assertFalse(is_closed_append_allowed("訂正", closed_allowed_statuses=()))


class ResolveOpenTaskDisplayTest(unittest.TestCase):
    def test_none_and_closed_allowed_statuses_display_not_started(self) -> None:
        """状態記録なし・訂正・再確認は open TASK の表示で 未着手 になる。"""
        for last_status in (None, "訂正", "再確認"):
            with self.subTest(last_status=last_status):
                self.assertEqual(
                    resolve_open_task_display(
                        last_status,
                        closed_allowed_statuses=DEFAULT_CLOSED_ALLOWED,
                        not_started_display="未着手",
                    ),
                    "未着手",
                )

    def test_active_statuses_are_preserved(self) -> None:
        """進行中・停止・完了待ちはそのまま表示される。"""
        for last_status in ("進行中", "停止", "完了待ち"):
            with self.subTest(last_status=last_status):
                self.assertEqual(
                    resolve_open_task_display(
                        last_status,
                        closed_allowed_statuses=DEFAULT_CLOSED_ALLOWED,
                        not_started_display="未着手",
                    ),
                    last_status,
                )

    def test_follows_custom_constants(self) -> None:
        """カスタム定数へ追従し、入力コレクションを変更しない。"""
        allowed = ["fix", "recheck"]
        snapshot = list(allowed)
        self.assertEqual(
            resolve_open_task_display("recheck", closed_allowed_statuses=allowed, not_started_display="idle"),
            "idle",
        )
        self.assertEqual(
            resolve_open_task_display("working", closed_allowed_statuses=allowed, not_started_display="idle"),
            "working",
        )
        self.assertEqual(allowed, snapshot)


if __name__ == "__main__":
    unittest.main()
