"""`git` の機械向けの出力の解釈（規範 03 §2、05 §2）。変更されたファイルの名前は数えるだけで、残さない。"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterator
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


COUNT_TEXT = (("staged", "索引の変更"), ("unstaged", "作業ツリーの変更"), ("untracked", "追跡していないファイル"),
              ("unmerged", "競合"))


def changes_document(changes: Changes | None) -> dict[str, object] | None:
    """JSON の結果の `changes`（規範 03 §6）。読めなければ `None` とする。"""
    if changes is None:
        return None
    return {**{name: getattr(changes, name) for name, _ in COUNT_TEXT}, "inProgress": list(changes.in_progress)}


def changes_text(changes: Changes) -> str:
    """種類ごとの件数と、途中の操作を示す文。"""
    if not changes.exist:
        return "なし"
    parts = [f"{text} {getattr(changes, name)}" for name, text in COUNT_TEXT]
    if changes.in_progress:
        parts.append(f"途中の操作 {'、'.join(changes.in_progress)}")
    return "、".join(parts)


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


def _status_records(output: str) -> Iterator[tuple[str, str]]:
    """`git status --porcelain=v2 -z` の出力を、行の種類と残りの組に分ける。"""
    records = iter(output.split("\0"))
    for record in records:
        if not record:
            continue
        kind, _, rest = record.partition(" ")
        if kind == "2":
            next(records, None)  # 名前の変更では、元の名前が次の区切りまで続く
        yield kind, rest


def parse_status(output: str, in_progress: tuple[str, ...] = ()) -> Changes | None:
    """`git status --porcelain=v2 -z` の出力を数える。`in_progress` は途中の操作。知らない行があれば `None` を返す。"""
    counts = dict.fromkeys(("staged", "unstaged", "untracked", "unmerged"), 0)
    for kind, rest in _status_records(output):
        if kind in ("1", "2"):
            counts["staged"] += rest[:1] != "."
            counts["unstaged"] += rest[1:2] != "."
        elif kind in ("u", "?"):
            counts["unmerged" if kind == "u" else "untracked"] += 1
        elif kind != "#":
            return None
    return Changes(**counts, in_progress=in_progress)


def parse_ignored(output: str) -> tuple[str, ...]:
    """`git status --porcelain=v2 -z --ignored` の出力から、無視されるファイルとディレクトリを、名前の順に返す。"""
    return tuple(sorted(rest for kind, rest in _status_records(output) if kind == "!"))


@dataclass(frozen=True)
class Tracked:
    """索引にあるサブモジュール（モード160000）のパスと、索引にあるもののディレクトリ。どちらも重複を除く。"""

    gitlinks: tuple[str, ...]
    directories: tuple[str, ...]  # 途中のディレクトリを含み、ルートとサブモジュールの場所を除く


def parse_tracked(output: str) -> Tracked:
    """`git ls-files -s -z` の出力を読む。ディレクトリは、見たものの上をたどり直さず、出力の大きさに比例する時間で求める。"""
    gitlinks: dict[str, None] = {}
    directories: dict[str, None] = {}
    for record in output.split("\0"):
        tag, _, path = record.partition("\t")
        if tag.startswith("160000 "):
            gitlinks[path] = None
        directory = path.rpartition("/")[0]
        while directory and directory not in directories:
            directories[directory] = None
            directory = directory.rpartition("/")[0]
    return Tracked(tuple(gitlinks), tuple(name for name in directories if name not in gitlinks))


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


@dataclass(frozen=True)
class ListedWorktree:
    """`git worktree list` の1件。`branch` は参照の名前で、ブランチを取り出していなければ `None` とする。

    `known` は、取り出しているものを `git` が読めたかどうか。
    """

    path: str
    branch: str | None = None
    locked: bool = False
    bare: bool = False
    known: bool = True


def _listed_worktree(record: str) -> ListedWorktree | None:
    pairs = [attribute.partition(" ") for attribute in record.split("\0")]
    label, _, path = pairs[0]
    if label != "worktree" or not path:
        return None
    values = {label: value for label, _, value in pairs[1:]}
    return ListedWorktree(path, values.get("branch"), "locked" in values, "bare" in values,
                          any(label in values for label in ("branch", "detached", "bare")))


def parse_worktrees(output: str) -> tuple[ListedWorktree, ...] | None:
    """`git worktree list --porcelain -z` の出力を読む。最初の項目は、メインの作業ツリーである。形が違えば `None` を返す。"""
    entries = [_listed_worktree(record) for record in output.removesuffix("\0\0").split("\0\0")]
    return None if None in entries else tuple(entries)  # type: ignore[arg-type]


def worktree_branches(output: str) -> list[str]:
    """`git worktree list --porcelain -z` に現れるブランチの名前を返す。まだコミットのないブランチを含む。"""
    label = "branch refs/heads/"
    return [attribute.removeprefix(label) for attribute in output.split("\0") if attribute.startswith(label)]


def parse_refs(output: str) -> dict[str, str]:
    """`git for-each-ref --format='%(objectname) %(refname)'` の出力を、参照の名前からコミットへの対応にする。"""
    pairs = (line.partition(" ") for line in lines_of(output))
    return {name: commit for commit, _, name in pairs}
