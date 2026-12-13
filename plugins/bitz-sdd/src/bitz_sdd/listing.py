"""文書と記録の置き場の一覧（spec/01_共通契約.md §10）。

読む権限がないなどで一覧を取れない場合は、OSError をそのまま投げて実行の誤りにする。中の文書や記録を「ない」とみなすと、検査が黙って抜けるためである。
"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Entry:
    name: str
    path: Path
    info: os.stat_result  # シンボリックリンクはたどらない

    @property
    def is_file(self) -> bool:
        return stat.S_ISREG(self.info.st_mode)

    @property
    def is_directory(self) -> bool:
        return stat.S_ISDIR(self.info.st_mode)

    @property
    def is_link(self) -> bool:
        return stat.S_ISLNK(self.info.st_mode)


def lstat_or_none(path: Path) -> os.stat_result | None:
    """パスの情報（シンボリックリンクはたどらない）。なければ None。"""
    try:
        return os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return None


def is_real_directory(path: Path) -> bool:
    info = lstat_or_none(path)
    return info is not None and stat.S_ISDIR(info.st_mode)


def list_directory(directory: Path) -> list[Entry]:
    """ディレクトリの直下のエントリを、名前のコードポイントの順に返す。一覧を得た後に消えたエントリは除く。"""
    result: list[Entry] = []
    for name in sorted(os.listdir(directory)):
        info = lstat_or_none(directory / name)
        if info is not None:
            result.append(Entry(name, directory / name, info))
    return result
