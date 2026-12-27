"""`bitz-sdd ids next` と `ids check` の、人が読む形（spec/17_ids.md §6）。形は契約にしない。"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from bitz_sdd.ids_rules import BRANCH, NEXT_OPERATION, REMOTE, WORKTREE_FILES, WORKTREE_HEAD
from bitz_sdd.pass_record import visible

PLACE_LABELS = {
    BRANCH: "ブランチ",
    REMOTE: "追跡参照",
    WORKTREE_HEAD: "ワークツリーの HEAD",
    WORKTREE_FILES: "ワークツリーのファイル",
}
SAME_LABELS = {True: "中身は同じ", False: "中身が違う", None: "中身が同じかは分からない"}


def _place(place: dict[str, Any]) -> str:
    where = f"（{place['worktree']}）" if place["worktree"] is not None else ""
    return f"{PLACE_LABELS[place['kind']]} {place['name']}{where}"


def _limited(lines: Sequence[str], limit: int) -> list[str]:
    """初めの limit 件と、残りの件数。"""
    rest = [f"    ほか {len(lines) - limit} 件（--format json ですべてを示す）"] if len(lines) > limit else []
    return [*(f"    {line}" for line in lines[:limit]), *rest]


def _view_lines(result: dict[str, Any]) -> list[str]:
    places = result["places"]
    lines = [
        f"見た場所: 参照 {places['refs']} 件、ワークツリーの HEAD {places['worktreeHeads']} 件、"
        f"ワークツリーのファイル {places['worktreeFiles']} 件"
    ]
    if result["unseen"]:
        lines.append(f"ディレクトリがなく、ファイルを見られなかったワークツリー: {len(result['unseen'])} 件")
        lines += [f"  {item['name']}（{item['worktree']}）" for item in result["unseen"]]
    return lines


def _next_lines(result: dict[str, Any], limit: int) -> list[str]:
    lines = [f"空き番号: {'、'.join(result['ids'])}"]
    if result["max"] is None:
        return [*lines, f"{result['kind']} の文書はどこにもない"]
    grouped: dict[str, list[str]] = {}
    for item in result["max"]["found"]:
        grouped.setdefault(item["id"], []).append(f"{_place(item['place'])}: {item['path']}")
    for document_id, found in grouped.items():
        lines += [f"最大の番号の文書 {document_id}: {len(found)} 件", *_limited(found, limit)]
    return lines


def _check_lines(result: dict[str, Any], limit: int) -> list[str]:
    lines = [f"番号の重なり: {len(result['overlaps'])} 件" if result["overlaps"] else "番号の重なりはない"]
    for item in result["overlaps"]:
        lines.append(f"  {item['id']}（今のワークツリーでは {'、'.join(item['paths'])}）")
        found = [f"{_place(entry['place'])}: {entry['path']}（{SAME_LABELS[entry['same']]}）" for entry in item["found"]]
        lines += _limited(found, limit)
    lines.append(f"基準版の後に加えた ID: {len(result['added'])} 件" if result["added"] else "基準版の後に加えた ID はない")
    return lines + [f"  {item['id']}: {'、'.join(item['paths'])}" for item in result["added"]]


def ids_lines(result: dict[str, Any], limit: int) -> list[str]:
    """診断を除く行。limit は、1つの ID について示す場所の数の上限である。"""
    is_next = result["operation"] == NEXT_OPERATION
    lines = [f"bitz-sdd {result['operation'].replace('-', ' ')}: {result['status']}"]
    if result["places"] is None:
        lines.append("空き番号を示していない。理由は診断にある" if is_next else "確認の結果を示していない。理由は診断にある")
    else:
        lines += (_next_lines if is_next else _check_lines)(result, limit)
        lines += _view_lines(result)
    return [visible(line) for line in lines]
