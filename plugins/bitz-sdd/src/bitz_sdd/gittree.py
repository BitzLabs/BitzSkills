"""コミットの木から、一覧と内容を読む（spec/01_共通契約.md §9、spec/08_plan_status.md §2.2）。

どの関数も、Git から取り出せなければ gitutil.GitFailed を投げる。取り出せないことを「ない」として扱わない。
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from bitz_sdd import gitutil
from bitz_sdd.paths import self_and_ancestors, strip_slash

REGULAR_MODES = (b"100644", b"100755")
SUBMODULE_MODE = b"160000"


@dataclass(frozen=True)
class TreeEntry:
    mode: bytes
    kind: bytes  # blob、commit、tree
    object_id: str
    path: str  # 作業ディレクトリからの相対パス


def _entries(root: Path, commit: str, options: tuple[str, ...], paths: tuple[str, ...]) -> Iterator[TreeEntry]:
    output = gitutil.run_git(root, "--literal-pathspecs", "ls-tree", *options, f"{commit}^{{commit}}", "--", *paths)
    for record in output.split(b"\0"):
        if not record:
            continue
        meta, _, raw_path = record.partition(b"\t")
        parts = meta.split(b" ")
        if len(parts) != 3:
            raise gitutil.GitFailed("git ls-tree の出力の形が想定と違う")
        yield TreeEntry(parts[0], parts[1], parts[2].decode("ascii"), raw_path.decode("utf-8", "surrogateescape"))


def list_regular_files(root: Path, commit: str, paths: tuple[str, ...], *, recursive: bool = True) -> dict[str, str]:
    """コミットの木の、paths とその配下の通常のファイル（パスからオブジェクトの ID へ）。シンボリックリンクとサブモジュールは入れない。"""
    options = ("-r", "-z") if recursive else ("-z",)
    return {
        entry.path: entry.object_id
        for entry in _entries(root, commit, options, paths)
        if entry.mode in REGULAR_MODES and entry.kind == b"blob"
    }


class TreePaths:
    """コミットの木の、ワークスペースのルートからのパスの集まり（09_write_commands §3.4 の6）。

    宣言と木の綴りが NFC と NFD で違っても Core は試験を見つけるので、Core と同じく NFC に正規化して比べる。
    """

    def __init__(self, root: Path, commit: str):
        self._paths: set[str] = set()  # 項目と、その親のディレクトリ
        self._submodules: set[str] = set()
        for entry in _entries(root, commit, ("-r", "-z"), ()):
            path = unicodedata.normalize("NFC", entry.path)
            self._paths.update(self_and_ancestors(path))
            if entry.mode == SUBMODULE_MODE:
                self._submodules.add(path)

    def contains(self, path: str) -> bool:
        """等しいパスか、その配下のパスがあるか、サブモジュールの項目の配下にあるか。"""
        path = unicodedata.normalize("NFC", path)
        return strip_slash(path) in self._paths or any(part in self._submodules for part in self_and_ancestors(path))


def read_blobs(root: Path, objects: list[str]) -> dict[str, bytes]:
    """オブジェクトの内容をまとめて読む（`git cat-file --batch`）。1つでも取り出せなければ失敗とする。"""
    if not objects:
        return {}
    unique = sorted(set(objects))
    output = gitutil.run_git(root, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in unique).encode("ascii"))
    result: dict[str, bytes] = {}
    position = 0
    for oid in unique:
        newline = output.find(b"\n", position)
        header = output[position:newline].split(b" ") if newline != -1 else []
        if len(header) != 3 or header[0] != oid.encode("ascii") or header[1] != b"blob" or not header[2].isdigit():
            raise gitutil.GitFailed(f"オブジェクトを取り出せない: {oid}")
        size = int(header[2])
        start = newline + 1
        if len(output) < start + size + 1:
            raise gitutil.GitFailed(f"オブジェクトの内容が途中で切れている: {oid}")
        result[oid] = output[start : start + size]
        position = start + size + 1
    return result
