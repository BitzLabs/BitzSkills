"""index の実行中の入力の監視の文脈と、その下での入力の開封（index_inputs から分けた下位の部分）。

モジュール`config`と`discovery`はこのモジュールだけを使い、文書を列挙して監視する`index_inputs`を使わない。
`index_inputs`は`discovery`を使うので、この分け方でインポートが循環しない（ADR-106）。
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Protocol


class Changed(Exception):
    """読取り対象の追加、消失、置換または更新を検出した。"""


class _Opener(Protocol):
    def opener(self, path: str, flags: int) -> int: ...


def _identity(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


@contextmanager
def _parent(path: str):
    # 祖先も一段ずつ開く。検査後にディレクトリがリンクに替わってもその先のファイルを開かない。
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_PATH", getattr(os, "O_SEARCH", os.O_RDONLY))
    fd = os.open("/", flags)
    try:
        for part in os.path.dirname(os.path.abspath(path)).split("/"):
            if part:
                child = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = child
        yield fd
    finally:
        os.close(fd)


def _stat(path: str) -> os.stat_result:
    with _parent(path) as parent:
        return os.stat(os.path.basename(path), dir_fd=parent, follow_symlinks=False)


# 値は index_inputs.Inputs。index_inputs.monitor が設定する。
_current: ContextVar[_Opener | None] = ContextVar("index_inputs", default=None)


@contextmanager
def directory_fd(path: str):
    """index の探索中は列挙と種別判定に同じディレクトリを使う。"""
    if _current.get() is None:
        yield None
        return
    with _parent(path) as parent:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open(os.path.basename(path), flags, dir_fd=parent)
    try:
        yield fd
        if not os.path.samestat(os.fstat(fd), _stat(path)):
            raise Changed
    finally:
        os.close(fd)


def open_input(path: str):
    inputs = _current.get()
    if inputs is None:
        return open(path, "rb")
    return open(path, "rb", opener=inputs.opener)
