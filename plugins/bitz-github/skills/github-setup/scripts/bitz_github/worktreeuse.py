"""対象のブランチを使うワークツリーの判定（規範 05 §4）。

`git worktree list` は、リベースと二分探索の途中のワークツリーのブランチを示さない。管理用のディレクトリのファイルと合わせて調べる。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from bitz_github.gitoutput import ListedWorktree, lines_of
from bitz_github.reading import Reading

_REBASED = ("rebase-merge/head-name", "rebase-apply/head-name")
_UPDATED = "rebase-merge/update-refs"
_BISECTED = "BISECT_START"
MARK_FILES = (*_REBASED, _UPDATED, _BISECTED)


@dataclass(frozen=True)
class AdminDirectory:
    """Git の共通のディレクトリか、その `worktrees/` の下の管理用のディレクトリ。

    `worktree` は、`gitdir` が示すワークツリーの場所（メインの作業ツリーと、分からない場合は `None`）。`marks` は、
    `MARK_FILES` の内容で、ないファイルの値は `None` とする。
    """

    directory: str
    worktree: str | None = None
    marks: Mapping[str, Reading] = field(default_factory=dict)


@dataclass(frozen=True)
class WorktreeUse:
    """対象のブランチを使うワークツリー。分からない値は `None` とする。"""

    path: str | None
    directory: str | None
    main: bool
    locked: bool | None


def _is_marked(name: str, marks: Mapping[str, Reading]) -> bool:
    """途中のリベースか二分探索が、ブランチ `name` を使っているかを返す。"""
    contents = {file: str(reading.value or "") for file, reading in marks.items()}
    reference = f"refs/heads/{name}"
    return (any(contents.get(file, "").strip() == reference for file in _REBASED)
            or reference in lines_of(contents.get(_UPDATED, ""))
            or contents.get(_BISECTED, "").strip() in (name, reference))


def _use(name: str, admin: AdminDirectory | None, entries: Sequence[ListedWorktree], main: bool) -> WorktreeUse | None:
    marked = admin is not None and _is_marked(name, admin.marks)
    if not marked and all(entry.branch != f"refs/heads/{name}" for entry in entries):
        return None
    path = entries[0].path if entries else None if admin is None else admin.worktree
    return WorktreeUse(path, None if admin is None else admin.directory, main,
                       any(entry.locked for entry in entries) if entries else None)


def _doubts(listed: Sequence[ListedWorktree], admins: Sequence[AdminDirectory]) -> list[str]:
    """使っているかを確かめられない理由。"""
    doubts = [f"ワークツリー `{entry.path}` が取り出しているものを読めない" for entry in listed if not entry.known]
    doubts += [f"`{admin.directory}` の `{file}`: {reading.reason}"
               for admin in admins for file, reading in admin.marks.items() if reading.reason is not None]
    paths, places = {entry.path for entry in listed[1:]}, {admin.worktree for admin in admins[1:]}
    if listed:
        doubts += [f"管理用のディレクトリ `{admin.directory}` のワークツリーの場所が分からない"
                   for admin in admins[1:] if admin.worktree not in paths]
        doubts += [f"ワークツリー `{path}` の管理用のディレクトリが分からない" for path in sorted(paths - places)]
    return doubts


def find_uses(name: str, listed: Sequence[ListedWorktree],
              admins: Sequence[AdminDirectory]) -> tuple[tuple[WorktreeUse, ...], tuple[str, ...]]:
    """ブランチ `name` を使うワークツリーと、確かめられない理由を返す。

    `listed` は `git worktree list` の並び（読めなければ空）、`admins` は管理用のディレクトリの並びで、どちらも最初が
    メインの作業ツリーである。残りは、場所で結び付ける。
    """
    found = [_use(name, admins[0], listed[:1], True)]
    for admin in admins[1:]:
        found.append(_use(name, admin, [entry for entry in listed[1:] if entry.path == admin.worktree], False))
    places = {admin.worktree for admin in admins[1:]}
    found += [_use(name, None, [entry], False) for entry in listed[1:] if entry.path not in places]
    return tuple(use for use in found if use is not None), tuple(_doubts(listed, admins))
