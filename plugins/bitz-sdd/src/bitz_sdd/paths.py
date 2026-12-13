"""ワークスペースのルートからの相対パスの、重なり（spec/07_plan.md §6.1）、当たり、実の位置（spec/08_plan_status.md §2.4）。"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path


# 1つのパスでたどるリンクの数の上限。Linux がパスを開くときの上限と同じで、超えれば循環しているとみなす
MAX_LINKS = 40


def strip_slash(path: str) -> str:
    """末尾の `/` を1つだけ除く。"""
    return path[:-1] if path.endswith("/") else path


def overlaps(first: str, second: str) -> bool:
    """2つのパスが重なるか（07_plan §6.1）。末尾の / を1つずつ除き、等しいか、一方が他方と / で始まれば重なる。"""
    a = strip_slash(first)
    b = strip_slash(second)
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def self_and_ancestors(path: str) -> Iterator[str]:
    """パス自身と、その親のディレクトリのパス（浅いものから深いものへ。末尾の / は除いて数える）。"""
    path = strip_slash(path)
    position = path.find("/")
    while position != -1:
        yield path[:position]
        position = path.find("/", position + 1)
    yield path


class RelatedPaths:
    """パスの集まり。変えたパスが当たる（重なる。08 §2.4）かを、パスの数によらない手間で調べる。"""

    def __init__(self, paths: Iterable[str], *, everything: bool = False):
        paths = list(paths)
        self.given = frozenset(paths)  # 書かれたままのパス
        self.elements: set[str] = set()  # 末尾の / を除いたパス
        self.everything = everything  # ワークスペースのルート自身を含む（どのパスとも重なる）
        self._parents: set[str] = set()
        for path in paths:
            *parents, own = self_and_ancestors(path)
            self.elements.add(own)
            self._parents.update(parents)

    def hit(self, changed: str) -> bool:
        """変えたパスが、集まりのパスと等しいか、その配下か、その親なら当たる。

        親も当たりとするのは、サブモジュール、シンボリックリンク、中に別の Git のリポジトリがある未追跡のディレクトリでは、
        Git がその場所だけを出し、中のどれが変わったかが分からないためである。
        """
        if self.everything or strip_slash(changed) in self._parents:
            return True
        return any(part in self.elements for part in self_and_ancestors(changed))


@dataclass(frozen=True)
class RealPosition:
    """シンボリックリンクをたどった先の位置と、途中で通ったリンク自身の位置（08 §2.4）。ワークスペースのルートからの相対パスで持つ。"""

    path: str | None = None  # たどった先。リンクを通らないか、位置が決まらないか、ルート自身なら None
    links: tuple[str, ...] = ()  # 通った順の、ワークスペースの中のリンク
    is_root: bool = False  # 先がワークスペースのルート自身
    # 先がワークスペースの外か、リンクが循環しているか、途中を読めないか、外のリンクを通った（その付け替えは Git に見えない）
    unresolved: bool = False


@dataclass(frozen=True)
class Scope:
    """実の位置を加えたパスの集まり。"""

    related: RelatedPaths
    unresolved: tuple[str, ...]  # 実の位置が決まらないパス


class RealPaths:
    """作業ツリーで、パスの実の位置を求める。位置だけを求め、先の内容は読まない。"""

    def __init__(self, root: Path):
        self.root = os.path.realpath(root)
        self._known: dict[str, RealPosition] = {}

    def scope(self, paths: Iterable[str]) -> Scope:
        paths = list(paths)
        elements = list(paths)
        unresolved: set[str] = set()
        everything = False
        for path in paths:
            position = self.position(path)
            elements += position.links
            if position.path is not None:
                elements.append(position.path)
            if position.unresolved:
                unresolved.add(path)
            everything = everything or position.is_root
        return Scope(RelatedPaths(elements, everything=everything), tuple(sorted(unresolved)))

    def position(self, path: str) -> RealPosition:
        path = strip_slash(path)
        if path not in self._known:
            self._known[path] = self._resolve(path)
        return self._known[path]

    def _inside(self, absolute: str) -> str | None:
        """ルートからの相対パス。ルートの外なら None、ルート自身なら空文字列。"""
        if absolute == self.root:
            return ""
        prefix = self.root if self.root.endswith(os.sep) else self.root + os.sep
        return absolute[len(prefix) :] if absolute.startswith(prefix) else None

    def _resolve(self, path: str) -> RealPosition:
        """`os.path.realpath` と同じ先を、通ったリンクを集めながら求める。"""
        current = self.root  # ここまでは、リンクを含まない位置
        pending = path.split("/")[::-1]
        links: list[str] = []
        followed = 0
        unresolved = False
        while pending:
            component = pending.pop()
            if component in ("", "."):
                continue
            if component == "..":
                current = os.path.dirname(current)
                continue
            candidate = os.path.join(current, component)
            try:
                is_link = stat.S_ISLNK(os.lstat(candidate).st_mode)
                target = os.readlink(candidate) if is_link else ""
            except (FileNotFoundError, NotADirectoryError):
                is_link = False  # 先がなくてもよい
            except (OSError, ValueError):
                return RealPosition(links=tuple(links), unresolved=True)  # 途中を読めない
            if not is_link:
                current = candidate
                continue
            followed += 1
            if followed > MAX_LINKS:
                return RealPosition(links=tuple(links), unresolved=True)  # 循環している
            position = self._inside(candidate)
            if position is None:
                unresolved = True
            elif position not in links:
                links.append(position)
            if target.startswith("/"):
                current = "/"
            pending += target.split("/")[::-1]
        if not followed:
            return RealPosition()
        final = self._inside(current)
        return RealPosition(
            path=final or None, links=tuple(links), is_root=final == "", unresolved=unresolved or final is None
        )
