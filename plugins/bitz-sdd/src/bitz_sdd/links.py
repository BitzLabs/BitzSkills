"""本文のリンクの参照先の解決（spec/02_note.md §9.1 の手順1〜5）。"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from bitz_sdd.schemas import Schemas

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
    parts = list(directory_parts)
    for component in decoded.split("/"):
        if component in ("", "."):
            continue
        if component == "..":
            if not parts:
                return Resolution(OUTSIDE)
            parts.pop()
        else:
            parts.append(component)
    return Resolution(POSITION, tuple(parts))


def position_exists(root: Path, parts: tuple[str, ...]) -> bool:
    """途中の各要素がシンボリックリンクでないディレクトリで、最後の要素に何かがあるか（シンボリックリンクはたどらない。手順5）。"""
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
