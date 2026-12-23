"""`git` の機械向けの出力の解釈（規範 03 §2）。ファイルの名前は数えるだけで、残さない。"""

from __future__ import annotations

from collections.abc import Callable, Collection
from dataclasses import dataclass

# 途中の操作と、その印になる Git のディレクトリの中の名前。結果に示す順に並べる
OPERATION_MARKS = (("merge", ("MERGE_HEAD",)), ("rebase", ("rebase-merge", "rebase-apply")),
                   ("cherry-pick", ("CHERRY_PICK_HEAD",)), ("revert", ("REVERT_HEAD",)))
SEQUENCER = "sequencer"
MARK_NAMES = (*(name for _, names in OPERATION_MARKS for name in names), SEQUENCER)
# `sequencer/todo` の命令と、その種類
_SEQUENCED = {"pick": "cherry-pick", "p": "cherry-pick", "revert": "revert"}


@dataclass(frozen=True)
class Changes:
    """コミットしていない変更の件数と、途中の操作。"""

    staged: int = 0
    unstaged: int = 0
    untracked: int = 0
    unmerged: int = 0
    in_progress: tuple[str, ...] = ()

    @property
    def exist(self) -> bool:
        return bool(self.staged or self.unstaged or self.untracked or self.unmerged or self.in_progress)


def _sequenced(todo: str) -> str:
    """`sequencer/todo` の最初の命令から、途中の操作の種類を返す。分からなければ `sequencer` とする。"""
    commands = (line.split()[0] for line in lines_of(todo) if line.strip() and not line.lstrip().startswith("#"))
    return _SEQUENCED.get(next(commands, ""), SEQUENCER)


def operations(marks: Collection[str], todo: str) -> tuple[str, ...]:
    """あった印の名前から、途中の操作を決まった順に返す。

    複数のコミットのチェリーピックと打ち消しでは、途中のコミットを終えると `sequencer` だけが残る。
    """
    found = {operation for operation, names in OPERATION_MARKS if any(name in marks for name in names)}
    if SEQUENCER in marks:
        found.add(_sequenced(todo))
    return tuple(name for name in (*(operation for operation, _ in OPERATION_MARKS), SEQUENCER) if name in found)


def parse_status(output: str, in_progress: tuple[str, ...] = ()) -> Changes | None:
    """`git status --porcelain=v2 -z` の出力を数える。`in_progress` は途中の操作。知らない行があれば `None` を返す。"""
    counts = dict.fromkeys(("staged", "unstaged", "untracked", "unmerged"), 0)
    records = iter(output.split("\0"))
    for record in records:
        kind, _, rest = record.partition(" ")
        if kind in ("1", "2"):
            counts["staged"] += rest[:1] != "."
            counts["unstaged"] += rest[1:2] != "."
            if kind == "2":
                next(records, None)  # 名前の変更では、元の名前が次の区切りまで続く
        elif kind in ("u", "?"):
            counts["unmerged" if kind == "u" else "untracked"] += 1
        elif record and kind != "#":
            return None
    return Changes(**counts, in_progress=in_progress)


def count_hidden(output: str, exists: Callable[[str], bool]) -> int:
    """`git ls-files -v -z` の出力から、変更を見ない指定のあるファイルを数える。

    小文字の印は `assume-unchanged`、`S` は `skip-worktree` を表す。sparse checkout で取り出していないだけのファイルを
    除くため、`S` のファイルは、作業ツリーにある（`exists` が真を返す）ものだけを数える。
    """
    entries = (record.partition(" ") for record in output.split("\0") if record)
    return sum(tag.islower() or (tag == "S" and exists(path)) for tag, _, path in entries)


def lines_of(output: str) -> list[str]:
    """改行で区切った行を返す。名前に入りうるほかの行の区切り（U+2028 など）では分けない。"""
    return output.removesuffix("\n").split("\n") if output else []


def main_worktree(output: str) -> str | None:
    """`git worktree list --porcelain -z` の最初の項目から、メインの作業ツリーのルートを返す。bare なら `None` を返す。"""
    attributes = output.partition("\0\0")[0].split("\0")
    label, _, path = attributes[0].partition(" ")
    return path if label == "worktree" and path and "bare" not in attributes else None


def worktree_branches(output: str) -> list[str]:
    """`git worktree list --porcelain -z` に現れるブランチの名前を返す。まだコミットのないブランチを含む。"""
    label = "branch refs/heads/"
    return [attribute.removeprefix(label) for attribute in output.split("\0") if attribute.startswith(label)]


def parse_refs(output: str) -> dict[str, str]:
    """`git for-each-ref --format='%(objectname) %(refname)'` の出力を、参照の名前からコミットへの対応にする。"""
    pairs = (line.partition(" ") for line in lines_of(output))
    return {name: commit for commit, _, name in pairs}
