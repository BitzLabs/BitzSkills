"""文書の ID を場所ごとのパスから読み、空き番号と重なりを求め、結果を組み立てる（spec/17_ids.md §2、§4.2〜§6）。

値だけを受け取って値を返す。Git とファイルは、ids.py と、そこから呼ぶ ids_places.py と ids_documents.py が扱う。
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from bitz_sdd import __version__

NEXT_OPERATION, CHECK_OPERATION = "ids-next", "ids-check"

# 場所の種類（§3）
BRANCH, REMOTE, WORKTREE_HEAD, WORKTREE_FILES = "branch", "remote", "worktree-head", "worktree-files"


@dataclass(frozen=True)
class Directory:
    """種別の置き場（§2 の表）。"""

    path: str  # ワークスペースのルートからの相対パス
    recursive: bool


@dataclass(frozen=True)
class Rules:
    """スキーマから読んだ、文書の ID の規則。"""

    kinds: Mapping[str, Directory]
    file_name_re: re.Pattern[str]
    minimum_digits: int


@dataclass(frozen=True)
class Document:
    """ID を読めた文書。"""

    id: str
    kind: str
    path: str  # ワークスペースのルートからの相対パス


@dataclass(frozen=True)
class Place:
    """見る場所の示し方（§3）。"""

    kind: str
    name: str
    worktree: str | None  # メインのワークツリーから見た相対パス

    def as_json(self) -> dict[str, str | None]:
        return {"kind": self.kind, "name": self.name, "worktree": self.worktree}


@dataclass(frozen=True)
class Located:
    """1つの場所の文書。"""

    place: Place
    commit: str | None  # 比べるコミット（§4.3 の1）。コミットのないワークツリーのファイルなら None
    documents: tuple[Document, ...]


@dataclass(frozen=True)
class Found:
    """ある場所で見つけた文書。"""

    place: Place
    commit: str | None
    document: Document


@dataclass(frozen=True)
class View:
    """見た場所の数と、ファイルを見られなかったワークツリーの (name, worktree)（§3.2、§6）。"""

    places: tuple[Place, ...]
    unseen: tuple[tuple[str, str], ...]


# 文書の ID（§2）


def directories(rules: Rules, kinds: Iterable[str]) -> tuple[str, ...]:
    """種別の置き場。同じ置き場は1つにまとめる。"""
    return tuple(sorted({rules.kinds[kind].path for kind in kinds}))


def is_recursive(rules: Rules, directory: str) -> bool:
    """置き場の配下のすべてを探すか。"""
    return any(place.recursive for place in rules.kinds.values() if place.path == directory)


def _read_document(path: str, rules: Rules) -> Document | None:
    """パスが文書のものなら、その文書。種別は名前で決まり、その種別の置き場になければ文書でない。"""
    parent, _, name = path.rpartition("/")
    match = rules.file_name_re.fullmatch(name)
    if match is None:
        return None
    kind = match.group(1)
    directory = rules.kinds[kind]
    if parent != directory.path and not (directory.recursive and parent.startswith(directory.path + "/")):
        return None
    return Document(f"{kind}-{match.group(2)}", kind, path)


def read_documents(paths: Iterable[str], rules: Rules, kinds: Collection[str]) -> tuple[Document, ...]:
    """パスの一覧のうち、指定した種別の文書。パスの順に並べる。"""
    found = (_read_document(path, rules) for path in sorted(paths))
    return tuple(document for document in found if document is not None and document.kind in kinds)


def document_ids(documents: Iterable[Document]) -> frozenset[str]:
    return frozenset(document.id for document in documents)


# 空き番号（§5）


def _number(document_id: str) -> int:
    return int(document_id.rpartition("-")[2])


def largest(places: Iterable[Located]) -> tuple[int, list[Found]] | None:
    """最も大きい番号と、その番号の文書のすべて。文書がなければ None。"""
    found = [Found(item.place, item.commit, document) for item in places for document in item.documents]
    if not found:
        return None
    number = max(_number(item.document.id) for item in found)
    return number, [item for item in found if _number(item.document.id) == number]


def next_ids(kind: str, after: int, count: int, rules: Rules) -> list[str]:
    """after の次の番号から始まる、連続した ID。"""
    return [f"{kind}-{number:0{rules.minimum_digits}d}" for number in range(after + 1, after + 1 + count)]


# 加えた ID と重なり（§4.2、§4.3）


def added_ids(now: Iterable[Document], base: Iterable[Collection[str]]) -> dict[str, tuple[str, ...]]:
    """今のワークツリーにあり、基準版のどれにもない ID と、そのすべてのパス。"""
    known = frozenset(document_id for ids in base for document_id in ids)
    paths: dict[str, list[str]] = {}
    for document in now:
        if document.id not in known:
            paths.setdefault(document.id, []).append(document.path)
    return {document_id: tuple(sorted(paths[document_id])) for document_id in sorted(paths)}


def same_ids(added: Collection[str], others: Iterable[Located]) -> list[Found]:
    """加えた ID と同じ ID の、ほかの場所の文書。"""
    return [
        Found(item.place, item.commit, document)
        for item in others
        for document in item.documents
        if document.id in added
    ]


def overlapping(found: Iterable[Found], inherited: Mapping[str, Collection[str]]) -> list[Found]:
    """引き継いだものでない文書。inherited は、場所のコミットから、今の HEAD とのどれかの merge base にある ID への対応である。

    コミットのない場所は merge base を持たないので、すべてを重なりとする。対応にないコミットは KeyError とし、重なりがないとも、
    あるとも扱わない。
    """
    return [item for item in found if item.commit is None or item.document.id not in inherited[item.commit]]


# 中身の比較（§4.4）


def same_content(ours: Sequence[bytes | None], theirs: bytes | None) -> bool | None:
    """ほかの場所の文書が、今のワークツリーの同じ ID の文書のどれか1つと等しいか。None は、読めない中身と、分からないことを表す。"""
    if theirs is None:
        return None
    normalized = [None if content is None else content.replace(b"\r\n", b"\n") for content in ours]
    if theirs.replace(b"\r\n", b"\n") in normalized:
        return True
    return None if None in normalized else False


# 結果（§6）


def _order(item: Found) -> tuple[str, str, str, bool, str, str]:
    """ID、場所の kind、name、worktree（null を先にする）、パスの順。"""
    place = item.place
    return (item.document.id, place.kind, place.name, place.worktree is not None, place.worktree or "", item.document.path)


def _counts(places: Iterable[Place]) -> dict[str, int]:
    kinds = [place.kind for place in places]
    return {
        "refs": kinds.count(BRANCH) + kinds.count(REMOTE),
        "worktreeHeads": kinds.count(WORKTREE_HEAD),
        "worktreeFiles": kinds.count(WORKTREE_FILES),
    }


def _header(operation: str, status: str) -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "tool": "bitz-sdd",
        "toolVersion": __version__,
        "operation": operation,
        "status": status,
    }


def _footer(view: View) -> dict[str, Any]:
    unseen = [{"name": name, "worktree": worktree} for name, worktree in sorted(view.unseen)]
    return {"places": _counts(view.places), "unseen": unseen, "diagnostics": []}


def _error_footer(diagnostics: list[dict[str, object]]) -> dict[str, Any]:
    return {"places": None, "unseen": [], "diagnostics": diagnostics}


def next_error(kind: str, diagnostics: list[dict[str, object]]) -> dict[str, Any]:
    """空き番号を示さずに止まった結果。"""
    return {**_header(NEXT_OPERATION, "error"), "kind": kind, "ids": [], "max": None, **_error_footer(diagnostics)}


def next_result(kind: str, count: int, places: Iterable[Located], view: View, rules: Rules) -> dict[str, Any]:
    """空き番号の結果。"""
    top = largest(places)
    number, found = top if top is not None else (0, [])
    shown = [
        {"id": item.document.id, "place": item.place.as_json(), "path": item.document.path}
        for item in sorted(found, key=_order)
    ]
    return {
        **_header(NEXT_OPERATION, "passed"),
        "kind": kind,
        "ids": next_ids(kind, number, count, rules),
        "max": {"number": number, "found": shown} if shown else None,
        **_footer(view),
    }


def check_error(diagnostics: list[dict[str, object]]) -> dict[str, Any]:
    """確認の結果を示さずに止まった結果。"""
    return {**_header(CHECK_OPERATION, "error"), "base": [], "added": [], "overlaps": [], **_error_footer(diagnostics)}


def check_result(
    base: Iterable[str], added: Mapping[str, Sequence[str]], overlaps: Mapping[Found, bool | None], view: View
) -> dict[str, Any]:
    """重なりの確認の結果。overlaps は、重なりの文書から、中身が同じかへの対応である。"""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in sorted(overlaps, key=_order):
        entry = {"place": item.place.as_json(), "path": item.document.path, "same": overlaps[item]}
        grouped.setdefault(item.document.id, []).append(entry)
    return {
        **_header(CHECK_OPERATION, "failed" if grouped else "passed"),
        "base": sorted(base),
        "added": [{"id": document_id, "paths": list(added[document_id])} for document_id in sorted(added)],
        "overlaps": [{"id": document_id, "paths": list(added[document_id]), "found": grouped[document_id]} for document_id in grouped],
        **_footer(view),
    }
