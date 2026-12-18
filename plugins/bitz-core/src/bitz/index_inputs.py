"""index の実行中だけ、設定の初回読取りと文書の事前計数から入力の変更を監視する。"""

from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field


class Changed(Exception):
    """読取り対象の追加、消失、置換または更新を検出した。"""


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


def _documents(root: str) -> dict[str, tuple[int, ...]]:
    from . import discovery

    spec = os.path.join(root, ".spec")
    directories: set[str] = set()
    discovery.top_level(spec, directories=directories)
    result = {}
    for directory in sorted(directories):
        for relative, markdown in discovery.walk(spec, directory):
            if markdown:
                path = os.path.join(root, relative)
                try:
                    info = _stat(path)
                except FileNotFoundError as exc:
                    raise Changed from exc
                except OSError as exc:
                    raise discovery.DiscoveryError(relative) from exc
                if not stat.S_ISREG(info.st_mode):
                    raise Changed
                result[path] = _identity(info)
    return result


@dataclass
class Inputs:
    files: dict[str, tuple[int, ...]] = field(default_factory=dict)
    owners: dict[str, str] = field(default_factory=dict)
    documents: dict[str, dict[str, tuple[int, ...]]] = field(default_factory=dict)

    def watch(self, root: str, owner: str) -> None:
        if root not in self.owners:
            self.documents[root] = _documents(root)
            self.files.update(self.documents[root])
            self.owners[root] = owner

    def opener(self, path: str, flags: int) -> int:
        # 文書は列挙時、設定は最初に読む直前の情報を使う。
        if path not in self.files:
            if not path.endswith("/.spec/bitz.yaml"):
                raise Changed
            info = _stat(path)
            if not stat.S_ISREG(info.st_mode):
                raise OSError("設定が通常ファイルではありません")
            self.files[path] = _identity(info)
        with _parent(path) as parent:
            fd = os.open(os.path.basename(path), flags | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        try:
            if _identity(os.fstat(fd)) != self.files[path]:
                raise Changed
            return fd
        except BaseException:
            os.close(fd)
            raise

    def verify(self):
        """設定と文書を再照合し、再確認できなければ読取り障害の診断を返す。"""
        from . import discovery

        for path, before in self.files.items():
            try:
                info = _stat(path)
            except (FileNotFoundError, NotADirectoryError) as exc:
                raise Changed from exc
            except OSError:
                root, _, relative = path.rpartition("/.spec/")
                return discovery.DiscoveryError(".spec/" + relative).diagnostic(self.owners.get(root))
            if not stat.S_ISREG(info.st_mode) or _identity(info) != before:
                raise Changed
        for root, owner in self.owners.items():
            try:
                if _documents(root) != self.documents[root]:
                    raise Changed
            except discovery.DiscoveryError as exc:
                return exc.diagnostic(owner)
        return None


_current: ContextVar[Inputs | None] = ContextVar("index_inputs", default=None)


@contextmanager
def monitor():
    inputs = Inputs()
    token = _current.set(inputs)
    try:
        yield inputs
    finally:
        _current.reset(token)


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


def watch_workspace(root: str, owner: str) -> None:
    inputs = _current.get()
    if inputs is not None:
        inputs.watch(root, owner)


def verify_catalog(root: str, paths: set[str]) -> None:
    """前後の列挙が同じでも、カタログの作成時だけ消えた文書を検出する。"""
    inputs = _current.get()
    if inputs is not None and inputs.documents[root].keys() != paths:
        raise Changed
