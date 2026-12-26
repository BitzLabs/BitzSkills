"""`bitz-sdd lint --only-new-warnings` の差分警告絞り込み純粋核（spec/15_lint_diff.md）。"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

StructKey = tuple[str, ...]

# 文書内容から決定論的に判定でき、基準版スナップショットとの差分相殺の対象となる警告 11 種（15_lint_diff.md §3）
DIFF_TARGET_CODES: frozenset[str] = frozenset(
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

WARNING_SEVERITY = "warning"


@dataclass(frozen=True)
class DiffItem:
    """相殺判定に使う診断項目（位置・コード・重大度・構造キー）。"""

    code: str
    severity: str
    path: str | None
    line: int | None
    key: StructKey = ()


def is_diff_target(item: DiffItem) -> bool:
    """差分相殺の対象警告（文書内容系 11 種かつ path が非 null の warning）か。"""
    return item.severity == WARNING_SEVERITY and item.path is not None and item.code in DIFF_TARGET_CODES


def forbid_struct_key(matches: Sequence[tuple[str, str]]) -> StructKey:
    """`GLOSSARY-FORBID-TERM` の構造キー `(matchedWord, termId)` を決定論的に算出する（15_lint_diff.md §5）。

    引数 `matches` は 1 行内で一致した `(termId, matchedWord)` の列。
    コードポイントの辞書順で最小の `(termId, matchedWord)` から `(matchedWord, termId)` を返す。
    """
    if not matches:
        return ()
    term_id, matched_word = min(matches)
    return (matched_word, term_id)


def _line_order(line: int | None) -> tuple[int, int]:
    """行番号の並び順（None は先頭、ほかは昇順）。"""
    return (0, 0) if line is None else (1, line)


def filter_new_warning_indices(
    current: Sequence[DiffItem],
    baseline: Sequence[DiffItem],
) -> list[int]:
    """現行診断のうち、`--only-new-warnings` で残す要素のインデックスを元の順で返す（15_lint_diff.md §3・§5）。

    - `error`・`info`・常に残す警告（`path is None` または対象 11 種以外の `warning`）はすべて残す。
    - 対象警告 11 種は、第 1 段 `(path, line, code, key)` 完全一致 1 対 1 相殺 →
      第 2 段 `(path, code, key)` 現行の `line` 昇順（`None` は先頭）1 対 1 相殺を行い、残った要素だけを残す。
    """
    kept: set[int] = set()
    target_current: list[tuple[int, DiffItem]] = []
    for index, item in enumerate(current):
        if is_diff_target(item):
            target_current.append((index, item))
        else:
            kept.add(index)

    exact_base: Counter[tuple[str | None, int | None, str, StructKey]] = Counter(
        (item.path, item.line, item.code, item.key) for item in baseline if is_diff_target(item)
    )

    # 第 1 段: (path, line, code, key) の完全一致を 1 対 1 で相殺
    remaining_current: list[tuple[int, DiffItem]] = []
    for index, item in target_current:
        exact_key = (item.path, item.line, item.code, item.key)
        if exact_base[exact_key] > 0:
            exact_base[exact_key] -= 1
        else:
            remaining_current.append((index, item))

    # 第 2 段: 残った基準版要素を (path, code, key) ごとに集計し、現行の line 昇順（None 先頭）で相殺
    loose_base: Counter[tuple[str | None, str, StructKey]] = Counter()
    for (path, _, code, key), count in exact_base.items():
        if count > 0:
            loose_base[(path, code, key)] += count

    remaining_current.sort(key=lambda pair: (_line_order(pair[1].line), pair[0]))
    for index, item in remaining_current:
        loose_key = (item.path, item.code, item.key)
        if loose_base[loose_key] > 0:
            loose_base[loose_key] -= 1
        else:
            kept.add(index)

    return [index for index in range(len(current)) if index in kept]


def filter_new_warnings(
    current: Sequence[DiffItem],
    baseline: Sequence[DiffItem],
) -> list[DiffItem]:
    """現行診断リストから、`--only-new-warnings` で残す診断だけを元の順で返す。"""
    return [current[index] for index in filter_new_warning_indices(current, baseline)]
