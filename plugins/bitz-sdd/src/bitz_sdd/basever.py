"""基準版（spec/01_共通契約.md §9）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from bitz_sdd import gitutil
from bitz_sdd.schemas import Schemas

REGULAR_MODES = (b"100644", b"100755")
NOTES_PREFIX = ".spec/notes/"
DECISIONS_PREFIX = ".spec/decisions/"


@dataclass
class BaseSnapshot:
    """基準版の `.spec/notes/` の直下の note ファイルと、`.spec/decisions/` の配下の `*.md` の内容。"""

    notes: dict[str, bytes] = field(default_factory=dict)  # ファイル名 → 内容
    decisions: dict[str, bytes] = field(default_factory=dict)  # ワークスペースのルートからの相対パス → 内容


class BaseUnavailable(Exception):
    pass


def _list_tree(root: Path, commit: str) -> list[tuple[str, str]]:
    """`git ls-tree -r -z <commit> -- .spec/notes .spec/decisions` の、モードが通常のファイルの項目（パス、オブジェクト）。"""
    output = gitutil.run_git(root, "ls-tree", "-r", "-z", commit, "--", ".spec/notes", ".spec/decisions")
    items: list[tuple[str, str]] = []
    for record in output.split(b"\0"):
        if not record:
            continue
        meta, _, raw_path = record.partition(b"\t")
        parts = meta.split(b" ")
        if len(parts) != 3 or parts[0] not in REGULAR_MODES or parts[1] != b"blob":
            continue
        items.append((raw_path.decode("utf-8", "surrogateescape"), parts[2].decode("ascii")))
    return items


def _read_blobs(root: Path, objects: list[str]) -> dict[str, bytes]:
    """オブジェクトの内容をまとめて読む（`git cat-file --batch`）。"""
    if not objects:
        return {}
    unique = sorted(set(objects))
    output = gitutil.run_git(root, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in unique).encode("ascii"))
    result: dict[str, bytes] = {}
    position = 0
    for oid in unique:
        newline = output.index(b"\n", position)
        header = output[position:newline].split(b" ")
        if len(header) != 3:
            raise gitutil.GitFailed(f"オブジェクトを読めない: {oid}")
        size = int(header[2])
        start = newline + 1
        result[oid] = output[start : start + size]
        position = start + size + 1
    return result


def load_base(root: Path, revision: str | None, schemas: Schemas) -> BaseSnapshot:
    """基準版を読む。

    `revision` がない場合（既定の HEAD）に、リポジトリの外、Git を起動できない、HEAD を解決できない場合は、空の基準版を返す。
    `revision` を指定してそれらに当たる場合は BaseUnavailable を投げる。
    """
    explicit = revision is not None
    target = revision if explicit else "HEAD"
    if gitutil.show_prefix(root) is None:
        if explicit:
            raise BaseUnavailable("ワークスペースが Git のリポジトリの中にないか、Git を起動できない")
        return BaseSnapshot()
    commit = gitutil.resolve_commit(root, target)
    if commit is None:
        if explicit:
            raise BaseUnavailable(f"基準版のリビジョンを解決できない: {target}")
        return BaseSnapshot()
    try:
        items = _list_tree(root, commit)
        wanted: list[tuple[str, str]] = []
        for path, oid in items:
            if path.startswith(NOTES_PREFIX):
                name = path[len(NOTES_PREFIX) :]
                if "/" not in name and schemas.note_file_re.fullmatch(name):
                    wanted.append((path, oid))
            elif path.startswith(DECISIONS_PREFIX) and path.endswith(".md"):
                wanted.append((path, oid))
        blobs = _read_blobs(root, [oid for _, oid in wanted])
    except (gitutil.GitFailed, ValueError) as error:
        if explicit:
            raise BaseUnavailable(f"基準版を読めない: {error}") from error
        return BaseSnapshot()
    snapshot = BaseSnapshot()
    for path, oid in wanted:
        if path.startswith(NOTES_PREFIX):
            snapshot.notes[path[len(NOTES_PREFIX) :]] = blobs[oid]
        else:
            snapshot.decisions[path] = blobs[oid]
    return snapshot
