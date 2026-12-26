"""JOURNAL 記録の理由項目名解決（純粋核。spec/09_write_commands.md §4.2、REQ-033）。"""

from __future__ import annotations

from collections.abc import Sequence


def resolve_journal_option_items(
    option_items: Sequence[tuple[str, str]],
    status: str | None,
    *,
    correction_status: str,
    stop_reason_item: str,
    correction_reason_item: str,
) -> tuple[tuple[str, str], ...]:
    """状態値に応じて `journal add` のオプションと出力項目名の対応列（表の順）を解決する。

    `status` の前後の空白を除いた値が `correction_status` と等しいときのみ、
    通常理由項目名（`stop_reason_item`）に対応する項目名を `correction_reason_item` へ切替える。
    それ以外（未指定・他状態・未知状態）では元の対応列をそのまま返す。
    """
    is_correction = status is not None and status.strip() == correction_status
    if not is_correction:
        return tuple(option_items)
    return tuple(
        (option, correction_reason_item if item == stop_reason_item else item)
        for option, item in option_items
    )
