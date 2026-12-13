"""書くコマンドの、書けるかの確認と書き込み（spec/09_write_commands.md §1.1、§1.2）。拡張がワークスペースへ書くのは、ここだけである。

ワークスペースのルートから1要素ずつ、ディレクトリの記述子を基準に、シンボリックリンクをたどらずに開く。確かめた後に途中の要素を
シンボリックリンクに替えられても、その先へ書かないためである。
"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from pathlib import Path

# 位置だけを得る開き方（O_PATH）があれば使う。なければ（macOS）、読む権限も要る
DIRECTORY_FLAGS = getattr(os, "O_PATH", os.O_RDONLY) | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
CREATE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
APPEND_FLAGS = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC

CREATED = "created"
APPENDED = "appended"


class WriteRefused(Exception):
    """書けないか、書いてはいけない（EXT-WRITE-REFUSED）。"""

    def __init__(self, parts: Sequence[str], reason: str):
        super().__init__(reason)
        self.path = "/".join(parts)
        self.reason = reason


@dataclass(frozen=True)
class Target:
    """書くファイル1つ。position はワークスペースのルートからの要素の並びである。"""

    position: tuple[str, ...]
    data: bytes  # 新しく作るファイルの中身か、末尾へ足す部分
    existing_size: int | None = None  # 追記なら、読んだときの大きさ。None なら新しく作る

    @property
    def change(self) -> str:
        return CREATED if self.existing_size is None else APPENDED


def _lstat(name: str, directory: int) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return None


def _open_directory(position: tuple[str, ...], index: int, directory: int) -> int:
    """書くファイルの途中の要素（position の index 番目）を開く。"""
    try:
        return os.open(position[index], DIRECTORY_FLAGS, dir_fd=directory)
    except PermissionError as error:
        # 中に作るか書くことができない要素は、次の要素である
        raise WriteRefused(position[: index + 2], f"権限がなく、書くことができない: {error.strerror}") from error
    except OSError as error:
        raise WriteRefused(position[: index + 1], "シンボリックリンクでないディレクトリでない") from error


def _check_creatable(directory: int, position: tuple[str, ...]) -> None:
    if not os.access(".", os.W_OK | os.X_OK, dir_fd=directory):
        raise WriteRefused(position, "権限がなく、作ることができない")


def check(root: Path, position: tuple[str, ...], *, append: bool = False) -> None:
    """書くファイルを書けるか（§1.2）。ルートから順に見て、最初に当たった要素を WriteRefused で返す。何も作らない。

    append なら、ファイルが既にあるものとして、通常のファイルで、書く権限があることを確かめる。そうでなければ、何もないことを確かめる。
    """
    current = os.open(root, DIRECTORY_FLAGS & ~os.O_NOFOLLOW)
    try:
        for index, name in enumerate(position):
            here = position[: index + 1]
            last = index == len(position) - 1
            try:
                info = _lstat(name, current)
            except OSError as error:
                raise WriteRefused(here, f"場所を調べることができない: {error.strerror}") from error
            if info is None:
                _check_creatable(current, here)
                return  # ここから先はないので、自分で作る
            if not last:
                if not stat.S_ISDIR(info.st_mode):
                    raise WriteRefused(here, "シンボリックリンクでないディレクトリでない")
                child = _open_directory(position, index, current)
                os.close(current)
                current = child
            elif not append:
                raise WriteRefused(here, "既に何かがある（上書きしない）")
            elif not stat.S_ISREG(info.st_mode):
                raise WriteRefused(here, "シンボリックリンクでない通常のファイルでない")
            elif not os.access(name, os.W_OK, dir_fd=current):
                raise WriteRefused(here, "権限がなく、書くことができない")
    finally:
        os.close(current)


@dataclass
class _Written:
    """開いて書いたファイルの控え。"""

    position: tuple[str, ...]
    identity: tuple[int, int]  # 装置と inode の番号
    before: int | None  # 追記なら、足す前の大きさ
    count: int = 0  # 実際に書いたバイト数


def _identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


@dataclass
class _Transaction:
    """書いたものの控え。途中で書けなくなったら、始める前の状態へ戻す（§1.1）。"""

    root: Path
    directories: list[tuple[str, ...]] = field(default_factory=list)  # 作ったディレクトリ（作った順）
    files: list[_Written] = field(default_factory=list)

    @contextmanager
    def _parent(self, position: tuple[str, ...], *, create: bool) -> Iterator[int]:
        """要素の親のディレクトリの記述子。create なら、途中のない要素を作る。"""
        current = os.open(self.root, DIRECTORY_FLAGS & ~os.O_NOFOLLOW)
        try:
            for index, name in enumerate(position[:-1]):
                if create and _lstat(name, current) is None:
                    self._make_directory(name, current, position[: index + 1])
                child = _open_directory(position, index, current)
                os.close(current)
                current = child
            yield current
        finally:
            os.close(current)

    def _make_directory(self, name: str, parent: int, here: tuple[str, ...]) -> None:
        try:
            os.mkdir(name, dir_fd=parent)
        except FileExistsError:
            return  # 別のプロセスが先に作った。次に開くときに、種類を確かめる
        except PermissionError as error:
            raise WriteRefused(here, f"権限がなく、作ることができない: {error.strerror}") from error
        self.directories.append(here)

    def write(self, target: Target) -> None:
        position = target.position
        try:
            with self._parent(position, create=True) as parent:
                flags = CREATE_FLAGS if target.existing_size is None else APPEND_FLAGS
                descriptor = os.open(position[-1], flags, 0o666, dir_fd=parent)
            try:
                self._fill(descriptor, target)
            finally:
                os.close(descriptor)
        except FileExistsError as error:
            raise WriteRefused(position, "既に何かがある（上書きしない）") from error
        except OSError as error:
            raise WriteRefused(position, f"書くことができない: {error.strerror}") from error

    def _fill(self, descriptor: int, target: Target) -> None:
        info = os.fstat(descriptor)
        if target.existing_size is not None:
            if not stat.S_ISREG(info.st_mode):
                raise WriteRefused(target.position, "シンボリックリンクでない通常のファイルでない")
            if info.st_size != target.existing_size:
                raise WriteRefused(target.position, "読んだ後に大きさが変わった（別のプロセスが書いた）")
        written = _Written(target.position, _identity(info), target.existing_size)
        self.files.append(written)
        while written.count < len(target.data):
            written.count += os.write(descriptor, target.data[written.count :])
        os.fsync(descriptor)  # 容量の不足などを、書き終えた後の誤りとして見落とさない

    def roll_back(self) -> None:
        """自分が作ったファイルとディレクトリを消し、足した部分を除く。別のプロセスが替えたものには触らない。"""
        for written in reversed(self.files):
            with suppress(OSError, WriteRefused), self._parent(written.position, create=False) as parent:
                if written.before is None:
                    self._remove(written, parent)
                else:
                    self._cut(written, written.before, parent)
        for position in reversed(self.directories):
            with suppress(OSError, WriteRefused), self._parent(position, create=False) as parent:
                os.rmdir(position[-1], dir_fd=parent)  # 別のプロセスが中に何かを作っていれば、消えない

    def _remove(self, written: _Written, parent: int) -> None:
        found = _lstat(written.position[-1], parent)
        if found is not None and _identity(found) == written.identity:
            os.unlink(written.position[-1], dir_fd=parent)

    def _cut(self, written: _Written, before: int, parent: int) -> None:
        descriptor = os.open(written.position[-1], APPEND_FLAGS, dir_fd=parent)
        try:
            info = os.fstat(descriptor)
            # 大きさが自分の書いた分と合わなければ、別のプロセスも書いたので切り詰めない（§1.1）
            if _identity(info) == written.identity and info.st_size == before + written.count:
                os.ftruncate(descriptor, before)
        finally:
            os.close(descriptor)


def write(root: Path, targets: Sequence[Target]) -> None:
    """すべてのファイルを順に書く。1つでも書けなければ、始める前の状態へ戻して WriteRefused を投げる。"""
    transaction = _Transaction(root)
    try:
        for target in targets:
            transaction.write(target)
    except BaseException:  # 中断（KeyboardInterrupt）でも、書きかけを残さない
        transaction.roll_back()
        raise
