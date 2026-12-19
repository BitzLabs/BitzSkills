"""本文のリンクの参照先の解決（spec/02_note.md §9.1 の手順1〜5）。"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote

from bitz_sdd.schemas import Schemas

if TYPE_CHECKING:
    from bitz_sdd.textdoc import Body, Link

SKIP = "skip"  # 手順1、2で検査しない
BROKEN = "broken"  # 手順3で UTF-8 として戻せない
OUTSIDE = "outside"  # 手順4でワークスペースのルートの外
POSITION = "position"  # 手順4で位置が決まった


@dataclass(frozen=True)
class Resolution:
    kind: str
    parts: tuple[str, ...] = ()

    @property
    def path(self) -> str:
        return "/".join(self.parts)


def collapse(directory_parts: tuple[str, ...], path: str) -> tuple[str, ...] | None:
    """`.` と `..` を字句の上で畳む。ワークスペースのルートの外へ出れば None。"""
    parts = list(directory_parts)
    for component in path.split("/"):
        if component in ("", "."):
            continue
        if component == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(component)
    return tuple(parts)


def resolve(schemas: Schemas, directory_parts: tuple[str, ...], target: str) -> Resolution:
    """参照先を、ワークスペースのルートからの位置（要素の並び）へ解決する。"""
    if schemas.link_skip_scheme_re.search(target) or target.startswith("/") or target.startswith("#"):
        return Resolution(SKIP)
    cut = len(target)
    for marker in ("#", "?"):
        found = target.find(marker)
        if found != -1:
            cut = min(cut, found)
    target = target[:cut]
    if not target:
        return Resolution(SKIP)
    try:
        decoded = unquote(target, errors="strict")
    except UnicodeDecodeError:
        return Resolution(BROKEN)
    parts = collapse(directory_parts, decoded)
    return Resolution(OUTSIDE) if parts is None else Resolution(POSITION, parts)


def position_exists(root: Path, parts: tuple[str, ...], planned: tuple[str, ...] = ()) -> bool:
    """途中の各要素がシンボリックリンクでないディレクトリで、最後の要素に何かがあるか（シンボリックリンクはたどらない。手順5）。

    planned は、これから書くファイルの位置である。書いた後の状態で判定するため、その位置と、途中のディレクトリはあるものとする。
    """
    if parts and parts == planned[: len(parts)]:
        return True
    current = root
    try:
        for component in parts[:-1]:
            current = current / component
            if not stat.S_ISDIR(os.lstat(current).st_mode):
                return False
        if parts:
            os.lstat(current / parts[-1])
        return True
    except (OSError, ValueError):
        return False


@dataclass(frozen=True)
class BrokenLink:
    """LINK-BROKEN になるリンクか画像。"""

    link: Link
    resolution: Resolution
    message: str

    @property
    def line(self) -> int:
        return self.link.line_number


def directory_of(path: str) -> tuple[str, ...]:
    """ワークスペースのルートからの相対パスの、ディレクトリの要素。"""
    return tuple(path.split("/")[:-1])


def broken_links(schemas: Schemas, root: Path, path: str, body: Body, *, planned: bool = False) -> Iterator[BrokenLink]:
    """文書の本文の LINK-BROKEN のリンク（02_note §9.1。文書のあるディレクトリから解決する）。

    planned なら、この文書をまだ書いていないものとして、書いた後の状態で参照先を判定する（09_write_commands §4.4、§5.3）。
    """
    position = tuple(path.split("/"))
    directory = position[:-1]
    for link in body.links():
        resolution = resolve(schemas, directory, link.target)
        if resolution.kind == BROKEN:
            yield BrokenLink(link, resolution, f"参照先 {link.target} を UTF-8 として戻せない")
        elif resolution.kind == POSITION and not position_exists(root, resolution.parts, position if planned else ()):
            yield BrokenLink(link, resolution, f"参照先 {link.target} がない")
