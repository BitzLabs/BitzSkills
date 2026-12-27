"""番号を見る場所を集める（spec/17_ids.md §3）。ほかのワークツリーでは Git を起動せず、場所があるかだけを調べる。

見る場所を決められなければ gitutil.GitFailed を投げる。決められないことを、場所がないこととして扱わない。
"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass, replace
from pathlib import Path

from bitz_sdd import gitutil
from bitz_sdd.ids_rules import BRANCH, REMOTE, WORKTREE_FILES, WORKTREE_HEAD, Place, View

HEADS, REMOTES = "refs/heads/", "refs/remotes/"
REFERENCE_FORMAT = "%(refname)%00%(symref)%00%(objecttype)%00%(objectname)"


@dataclass(frozen=True)
class Repository:
    """ワークスペースを含む Git のリポジトリの、今のワークツリー。"""

    root: Path  # ワークスペースのルート。Git はここで起動する
    top: Path  # 今のワークツリーの実際の場所
    prefix: str  # top から root までの相対パス。末尾に / が付く。同じなら空


@dataclass(frozen=True)
class Spot:
    """見る場所と、その文書を集めるのに要るもの。"""

    place: Place
    commit: str | None  # ワークツリーのファイルでは、その HEAD。コミットのないワークツリーなら None
    directory: Path | None = None  # ワークツリーのファイルの場所。ほかは None
    current: bool = False  # 今のワークツリーのファイルか


@dataclass(frozen=True)
class Places:
    spots: tuple[Spot, ...]
    unseen: tuple[tuple[str, str], ...]  # ファイルを見られなかったワークツリーの name と worktree

    def view(self) -> View:
        return View(tuple(spot.place for spot in self.spots), self.unseen)


def read_text(root: Path, purpose: str, *args: str) -> str:
    """Git の出力。警告が出た場合と、UTF-8 として読めない場合も失敗とする（§3.3）。purpose は、失敗の理由の前に書く。"""
    try:
        return gitutil.run_git_silent(root, *args).decode("utf-8")
    except gitutil.GitFailed as error:
        raise gitutil.GitFailed(f"{purpose}: {gitutil.summary(str(error))}") from error
    except UnicodeDecodeError as error:
        raise gitutil.GitFailed(f"{purpose}: Git の出力を UTF-8 として読めない") from error


def _read_path(root: Path, purpose: str, *args: str) -> Path:
    """Git が1行で示した場所の、シンボリックリンクを解いた実際の場所。"""
    value = read_text(root, purpose, "rev-parse", *args).removesuffix("\n")
    return Path(os.path.realpath(root / value))


def open_repository(root: Path) -> Repository:
    try:
        gitutil.require_repository(root)
    except gitutil.GitAbsent as error:
        raise gitutil.GitFailed("ワークスペースが Git のリポジトリの中にないか、Git を起動できない") from error
    except gitutil.GitFailed as error:
        raise gitutil.GitFailed(f"Git のリポジトリを読めない: {gitutil.summary(str(error))}") from error
    top = _read_path(root, "今のワークツリーの場所を読めない", "--show-toplevel")
    try:
        parts = Path(os.path.realpath(root)).relative_to(top).parts
    except ValueError as error:
        raise gitutil.GitFailed("ワークスペースの、リポジトリのルートからの位置を求められない") from error
    return Repository(root, top, "".join(f"{part}/" for part in parts))


# 参照（§3.1）


def _references(root: Path) -> list[Spot]:
    output = read_text(root, "参照の一覧を読めない", "for-each-ref", f"--format={REFERENCE_FORMAT}", "refs/heads", "refs/remotes")
    spots: list[Spot] = []
    for line in output.split("\n")[:-1]:  # 参照の名前は U+2028 などを含みうるので、splitlines を使わない
        name, target, object_type, commit = line.split("\0")
        if target or object_type != "commit":
            continue
        if name.startswith(HEADS):
            place = Place(BRANCH, name.removeprefix(HEADS), None)
        else:
            place = Place(REMOTE, name.removeprefix(REMOTES), None)
        spots.append(Spot(place, commit))
    return spots


# ワークツリー（§3.2）


@dataclass(frozen=True)
class _Worktree:
    location: Path  # 実際の場所
    commit: str | None  # コミットがなければ None
    name: str
    bare: bool = False


def _worktree(fields: list[str]) -> _Worktree:
    """`git worktree list --porcelain -z` の項目1つ。"""
    values = dict((key, value) for key, _, value in (field.partition(" ") for field in fields))
    location = Path(os.path.realpath(values["worktree"]))
    if "bare" in values:
        return _Worktree(location, None, "", bare=True)
    commit, branch = values.get("HEAD", ""), values.get("branch")
    if commit.strip("0"):
        return _Worktree(location, commit, commit if branch is None else branch.removeprefix(HEADS))
    if branch is None:
        raise gitutil.GitFailed("ワークツリーの一覧に、HEAD が壊れている項目がある")
    return _Worktree(location, None, branch.removeprefix(HEADS))


def _listed(root: Path) -> list[_Worktree]:
    output = read_text(root, "ワークツリーの一覧を読めない", "worktree", "list", "--porcelain", "-z")
    records = [record.split("\0") for record in output.split("\0\0") if record]
    return [_worktree(fields) for fields in records]


def _main_location_is_hidden(root: Path) -> bool:
    """core.worktree が設定されていて、加えたワークツリーからは、メインのワークツリーの場所が分からないか。"""
    try:
        return gitutil.run_git_optional(root, "config", "--get", "core.worktree") is not None
    except gitutil.GitFailed as error:
        raise gitutil.GitFailed(f"core.worktree の設定を読めない: {gitutil.summary(str(error))}") from error


def _worktrees(repository: Repository) -> list[_Worktree]:
    """ワークツリーの一覧。Git が作業ツリーの場所の代わりに Git のディレクトリを示した項目は、作業ツリーの場所に読み替える。"""
    root = repository.root
    listed = _listed(root)
    own = _read_path(root, "Git のディレクトリの場所を読めない", "--git-dir")
    common = _read_path(root, "共通の Git のディレクトリの場所を読めない", "--git-common-dir")
    hidden = [item for item in listed if not item.bare and item.location == common]
    if own == common:
        listed = [replace(item, location=repository.top) if item in hidden else item for item in listed]
    elif hidden or (listed and not listed[0].bare and _main_location_is_hidden(root)):
        raise gitutil.GitFailed("メインのワークツリーのファイルの場所が分からない。メインのワークツリーで実行する")
    if not any(not item.bare and item.location == repository.top for item in listed):
        raise gitutil.GitFailed("ワークツリーの一覧に、今のワークツリーが見つからない")
    return listed


def _has_directory(item: _Worktree, shown: str) -> bool:
    try:
        return stat.S_ISDIR(os.stat(item.location).st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as error:
        raise gitutil.GitFailed(f"ワークツリー {shown} のディレクトリがあるかを確かめられない: {error.strerror}") from error


def _worktree_places(repository: Repository) -> Places:
    listed = _worktrees(repository)
    spots: list[Spot] = []
    unseen: list[tuple[str, str]] = []
    for item in listed:
        if item.bare:
            continue
        shown = Path(os.path.relpath(item.location, listed[0].location)).as_posix()
        if item.commit is not None:
            spots.append(Spot(Place(WORKTREE_HEAD, item.name, shown), item.commit))
        if _has_directory(item, shown):
            files = Place(WORKTREE_FILES, item.name, shown)
            spots.append(Spot(files, item.commit, item.location, current=item.location == repository.top))
        else:
            unseen.append((item.name, shown))
    return Places(tuple(spots), tuple(unseen))


def gather_places(repository: Repository) -> Places:
    """見る場所のすべて（§3）。"""
    worktrees = _worktree_places(repository)
    return Places((*_references(repository.root), *worktrees.spots), worktrees.unseen)


# 履歴（§3.3、§4.3）


def merge_bases(root: Path, first: str, second: str) -> tuple[str, ...]:
    """2つのコミットのすべての merge base。なければ空。"""
    output = gitutil.run_git_optional(root, "merge-base", "--all", first, second)
    return () if output is None else tuple(output.decode("ascii", "replace").split())
