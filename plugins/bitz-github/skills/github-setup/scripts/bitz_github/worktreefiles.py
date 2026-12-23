"""`git status` が示さない場所の読み取り（外殻。規範 05 §2、§4）。サブモジュールの場所と、中の別のリポジトリを調べる。"""

from __future__ import annotations

from collections.abc import Iterable
import os
import stat

from bitz_github.cleanuprules import Inside
from bitz_github.gitstate import exists
from bitz_github.reading import Reading

_POPULATED, _FILLED, _EMPTY = "populated", "filled", "empty"


def _submodule(place: str) -> str | None:
    """サブモジュールの場所の中の種類。読めなければ `None` とする。先のないリンクの `.git` は、Git が
    取り出していないものとして扱い、中身を示さないので、読めないものとする。ほかの壊れ方では `git status` が失敗するので、ここでは見分けない。
    """
    try:
        if not exists(place):
            return _EMPTY
        if not stat.S_ISDIR(os.lstat(place).st_mode):
            return _FILLED
        names = os.listdir(place)
        if exists(os.path.join(place, ".git")):  # 一覧だけを読める場所では、ここで権限の誤りになる
            os.stat(os.path.join(place, ".git"))  # 先のないリンクなら、ここで誤りになる
            return _POPULATED
        return _FILLED if names else _EMPTY
    except OSError:
        return None


def _repository(directory: str) -> bool | None:
    """ディレクトリに `.git` があるか。確かめられなければ `None` とする。"""
    try:
        return exists(os.path.join(directory, ".git"))
    except OSError:
        return None


def look_inside(root: str, gitlinks: Iterable[str], directories: Iterable[str]) -> Inside:
    """サブモジュールの場所 `gitlinks` と、追跡しているディレクトリ `directories` の中を調べる。読めないものがあっても、残りを調べる。"""
    places = [_submodule(os.path.join(root, path)) for path in gitlinks]
    repositories = [_repository(os.path.join(root, path)) for path in directories]
    return Inside(places.count(_POPULATED), places.count(_FILLED), places.count(None),
                  repositories.count(True), repositories.count(None))


def has_modules(directory: str) -> Reading:
    """管理用のディレクトリの `modules/` に、サブモジュールの Git のディレクトリがあるか。取り外しても、ここに残る。"""
    try:
        return Reading(bool(os.listdir(os.path.join(directory, "modules"))))
    except FileNotFoundError:
        return Reading(False)
    except OSError:
        return Reading(reason="管理用のディレクトリの `modules/` を読めない")
