"""JOURNAL の完了済み追記許可判定と open TASK 表示解決（純粋核。spec/04_journal.md §6.2、08_plan_status.md §8.3、09_write_commands.md §4.3、REQ-043）。"""

from __future__ import annotations

from collections.abc import Collection


def is_closed_append_allowed(
    status: str | None,
    *,
    closed_allowed_statuses: Collection[str],
) -> bool:
    """完了済み（done / cancelled）TASK の JOURNAL への追記が許可される状態かを判定する。"""
    return status is not None and status in closed_allowed_statuses


def resolve_open_task_display(
    last_status: str | None,
    *,
    closed_allowed_statuses: Collection[str],
    not_started_display: str,
) -> str:
    """open TASK の最後の状態を持つ JOURNAL 記録の状態を plan status の display へ変換する。

    状態を持つ記録がない（None）、または完了済み追記状態（closed_allowed_statuses）のときは
    `not_started_display`（未着手）を返す。それ以外の有効状態はそのまま返す。
    """
    if last_status is None or last_status in closed_allowed_statuses:
        return not_started_display
    return last_status
