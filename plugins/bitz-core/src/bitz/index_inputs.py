"""index の実行中だけ、設定の初回読取りと文書の事前計数から入力の変更を監視する。

監視の文脈と開封は`inputwatch`に置き、ここでは文書の列挙と再照合を行う（ADR-106）。
従来の名前（`Changed`、`directory_fd`、`open_input`など）は、ここからも同じものを使える。
"""

from __future__ import annotations

import os
import stat
from contextlib import contextmanager
from dataclasses import dataclass, field

from . import discovery
from .inputwatch import Changed, _current, _identity, _parent, _stat, directory_fd, open_input


def _documents(root: str) -> dict[str, tuple[int, ...]]:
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


@contextmanager
def monitor():
    inputs = Inputs()
    token = _current.set(inputs)
    try:
        yield inputs
    finally:
        _current.reset(token)


def watch_workspace(root: str, owner: str) -> None:
    inputs = _current.get()
    if inputs is not None:
        inputs.watch(root, owner)


def verify_catalog(root: str, paths: set[str]) -> None:
    """前後の列挙が同じでも、カタログの作成時だけ消えた文書を検出する。"""
    inputs = _current.get()
    if inputs is not None and inputs.documents[root].keys() != paths:
        raise Changed
