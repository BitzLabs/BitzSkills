"""`bitz-sdd lint` の `TASK-SIZE` 用本文抽出・サイズ計算純粋核（spec/02_note.md §10.3、REQ-032）。"""

from __future__ import annotations

BOM = "\ufeff"
FRONTMATTER_DELIMITER = "---"


def normalize_task_text(text: str) -> str:
    """先頭の BOM を 1 つ除き、改行を LF に正規化する（01_共通契約 §4.3・§5）。"""
    if text.startswith(BOM):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def extract_task_body(text: str) -> str:
    """TASK 文書の文字列から先頭のフロントマターを除いた本文だけを返す（02_note §10.3）。

    先頭の BOM を 1 つ除き改行を LF に正規化した文字列から、
    1 行目のちょうど 3 文字の `---` の行から最初に現れる閉じるちょうど 3 文字の `---` の行
    およびその直後の LF があればその 1 つまでを除く。
    閉じる `---` の行の直後に文字がない場合（直後に LF が 1 つだけの場合を含む）は空文字列を返す。
    フロントマターの開始または終了の区切りがない場合は ValueError を送出する。
    """
    normalized = normalize_task_text(text)
    prefix = FRONTMATTER_DELIMITER + "\n"
    if not normalized.startswith(prefix):
        raise ValueError("フロントマターの 1 行目がちょうど 3 文字の --- でない")
    pos = len(prefix)
    length = len(normalized)
    while pos < length:
        newline = normalized.find("\n", pos)
        if newline == -1:
            line = normalized[pos:]
            next_pos = length
        else:
            line = normalized[pos:newline]
            next_pos = newline + 1
        if line == FRONTMATTER_DELIMITER:
            return normalized[next_pos:]
        pos = next_pos
    raise ValueError("フロントマターを閉じるちょうど 3 文字の --- の行がない")


def count_text_size(text: str) -> tuple[int, int]:
    """字数（Unicode コードポイント数）と行数（LF の数、空でなく末尾が LF でなければ 1 を足す）を返す（02_note §10.3）。"""
    lines = text.count("\n")
    if text and not text.endswith("\n"):
        lines += 1
    return len(text), lines


def count_task_body_size(text: str) -> tuple[int, int]:
    """TASK 文書から本文を切り出し、(字数, 行数) を返す（02_note §10.3）。"""
    return count_text_size(extract_task_body(text))


def exceeds_size_guideline(chars: int, lines: int, max_chars: int, max_lines: int) -> bool:
    """字数または行数が目安を超えているかを返す（02_note §10.3）。"""
    return chars > max_chars or lines > max_lines
