"""書くコマンドの、自由な文の値の整え方と検査（spec/09_write_commands.md §2、§4.2、§5.3、spec/10_plan_pass.md §1）。ファイルを見ずに、引数だけで決まる。"""

from __future__ import annotations

import unicodedata
from typing import Any

from bitz_sdd.journal_reason import resolve_journal_option_items
from bitz_sdd.schemas import Schemas

ITEM_CONTROLS = "\n\t"  # 項目の値に書ける制御文字
LINE_SEPARATORS = "\u2028\u2029"


class ValueInvalid(ValueError):
    """値が、引数の誤りに当たる。"""


def _check_characters(text: str, allowed: str = "") -> None:
    for character in text:
        if character in allowed:
            continue
        category = unicodedata.category(character)
        if category == "Cc" or character in LINE_SEPARATORS:
            raise ValueInvalid(f"制御文字か行の区切りの文字 U+{ord(character):04X} がある")
        if category == "Cs":
            raise ValueInvalid("UTF-8 で表せない文字がある")


def single_line(value: str) -> str:
    """前後の空白を除くと空でなく、制御文字と行の区切りの文字のない文（10_plan_pass §1 の --by と --confirm）。"""
    text = value.strip()
    if not text:
        raise ValueInvalid("値が空である")
    _check_characters(text)
    return text


def title(validator: Any, value: str) -> str:
    """題（§5.3）。前後の空白を除き、スキーマの形に合うかを確かめる。"""
    text = value.strip()
    _check_characters(text)
    if any(True for _ in validator.iter_errors(text)):
        raise ValueInvalid("題が空か、長すぎる")
    return text


def journal_items(schemas: Schemas, values: dict[str, str]) -> dict[str, str]:
    """JOURNAL の項目の名前と値（§4.2）。表の順に並べ、記録の項目のスキーマに合うかを確かめる。values はオプションと値である。"""
    status_option = next(option for option, name in schemas.journal_options if name == schemas.journal_status_item)
    raw_status = values.get(status_option)
    normalized_status = raw_status.replace("\r\n", "\n").strip() if raw_status is not None else None
    option_items = resolve_journal_option_items(
        schemas.journal_options,
        normalized_status,
        correction_status=schemas.journal_correction_status,
        stop_reason_item=schemas.journal_stop_reason_item,
        correction_reason_item=schemas.journal_correction_reason_item,
    )
    items: dict[str, str] = {}
    for option, name in option_items:
        if option not in values:
            continue
        text = values[option].replace("\r\n", "\n").strip()
        try:
            _check_characters(text, ITEM_CONTROLS)
        except ValueInvalid as error:
            raise ValueInvalid(f"{option}: {error}") from error
        if not text:
            raise ValueInvalid(f"{option}: 値が空である")
        items[name] = text
    if any(True for _ in schemas.journal_entry_validator.iter_errors(items)):
        statuses = "、".join(schemas.journal_statuses)
        raise ValueInvalid(f"項目が記録の形に合わない（状態は {statuses} のいずれか。状態ごとの必須の項目は 04_journal §4.5）")
    return items
