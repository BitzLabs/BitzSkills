"""現在版の文書一覧と複合ワークスペースの事前計数に共通の探索（ADR-098）。"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator

from . import index_inputs, lex, messages
from .config import Diagnostic

_RESERVED = frozenset({"reports", "journal", "plans"})
_EXTENSION_DIRS = frozenset({"notes", "extensions", "glossary"})
KIND_DIRS = tuple(lex.DOC_KIND_DIR.values())


class DiscoveryError(Exception):
    """列挙できないディレクトリまたは種別を判定できない項目の相対パスを保持する。"""

    def diagnostic(self, workspace_id: str) -> Diagnostic:
        return Diagnostic(
            code="SPEC-INPUT-READ-001",
            severity="error",
            resultStatus="error",
            summary=messages.SPEC_DISCOVERY_UNREADABLE,
            source={"kind": "file", "workspaceId": workspace_id, "path": str(self)},
        )


def _entries(directory: str, relative: str) -> Iterator[tuple[str, int]]:
    try:
        with index_inputs.directory_fd(directory) as fd:
            for name in sorted(os.listdir(directory if fd is None else fd)):
                if relative == ".spec" and name in _RESERVED:
                    continue
                # isdir や isfile は権限不足や列挙後の消失も False にするので、種別を直接調べる。
                try:
                    if fd is None:
                        info = os.lstat(os.path.join(directory, name))
                    else:
                        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                except OSError as exc:
                    raise DiscoveryError(f"{relative}/{name}") from exc
                yield name, info.st_mode
    except OSError as exc:
        raise DiscoveryError(relative) from exc


def top_level(spec_dir: str, *, directories: set[str] | None = None) -> list[str]:
    """直下の未知の項目を返す。文書の置き場も同じ列挙で確定し、不在と探索失敗を分ける。"""

    unknown = []
    for name, mode in _entries(spec_dir, ".spec"):
        if name in _EXTENSION_DIRS and stat.S_ISDIR(mode):
            continue
        if stat.S_ISLNK(mode) or (name != "bitz.yaml" and name not in KIND_DIRS):
            unknown.append(name)
        elif name in KIND_DIRS and stat.S_ISDIR(mode) and directories is not None:
            directories.add(name)
    return unknown


def walk(spec_dir: str, kind_dir: str) -> Iterator[tuple[str, bool]]:
    """各階層でファイルを先に、子ディレクトリを辞書順にたどり、相対パスと Markdown かどうかを返す。"""

    pending = [kind_dir]
    while pending:
        directory = pending.pop()
        children = []
        for name, mode in _entries(os.path.join(spec_dir, directory), f".spec/{directory}"):
            path = f"{directory}/{name}"
            if stat.S_ISDIR(mode):
                children.append(path)
            elif stat.S_ISREG(mode) or stat.S_ISLNK(mode):
                yield f".spec/{path}", stat.S_ISREG(mode) and name.endswith(".md")
        pending.extend(reversed(children))
