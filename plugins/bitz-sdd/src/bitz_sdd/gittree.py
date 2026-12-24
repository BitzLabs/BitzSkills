"""コミットの木から、一覧と内容を読む（spec/01_共通契約.md §9、spec/08_plan_status.md §2.2）。

どの関数も、Git から取り出せなければ gitutil.GitFailed を投げる。取り出せないことを「ない」として扱わない。
"""

from __future__ import annotations

import stat
import subprocess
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


def index_submodules(root: Path, path: str) -> set[str]:
    """インデックスの、path とその配下のサブモジュール（作業ディレクトリからの相対パス）。"""
    output = gitutil.run_git(root, "ls-files", "--stage", "-z", "--", path)
    records = (record.partition(b"\t") for record in output.split(b"\0"))
    return {name.decode("utf-8", "surrogateescape") for meta, _, name in records if meta.startswith(SUBMODULE_MODE + b" ")}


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


@dataclass(frozen=True)
class TreeItem:
    """木の直下の項目1つ。"""

    name: str
    mode: int
    object_id: str

    @property
    def is_tree(self) -> bool:
        return stat.S_ISDIR(self.mode)

    @property
    def is_file(self) -> bool:
        """通常のファイルか（シンボリックリンクとサブモジュールは除く）。"""
        return stat.S_ISREG(self.mode)

    @property
    def is_link(self) -> bool:
        return stat.S_ISLNK(self.mode)

    @property
    def is_submodule(self) -> bool:
        return self.mode == int(SUBMODULE_MODE, 8)


class ObjectReader:
    """オブジェクトを、1つの `git cat-file --batch` を動かしたまま順に読む。コミットが多くても、Git の起動は1回で済む。

    with で使う。木は、同じものを何度も読むので控える。
    """

    def __init__(self, root: Path):
        self._root = root
        self._process: subprocess.Popen[bytes] | None = None
        self._trees: dict[str, tuple[TreeItem, ...]] = {}
        self._commit_trees: dict[str, str] = {}

    def __enter__(self) -> ObjectReader:
        return self

    def __exit__(self, *_: object) -> None:
        process, self._process = self._process, None
        if process is not None:
            process.kill()
            process.communicate()

    def _start(self) -> subprocess.Popen[bytes]:
        if self._process is None:
            self._process = gitutil.start_git(self._root, "cat-file", "--batch")
        return self._process

    def find(self, object_id: str) -> tuple[bytes, bytes] | None:
        """オブジェクトの種類と内容。なければ None。"""
        process = self._start()
        assert process.stdin is not None and process.stdout is not None
        try:
            process.stdin.write(object_id.encode("ascii") + b"\n")
            process.stdin.flush()
            header = process.stdout.readline().split()
            if len(header) == 2 and header[1] == b"missing":
                return None
            if len(header) != 3 or not header[2].isdigit():
                raise gitutil.GitFailed(f"オブジェクトを取り出せない: {object_id}")
            data = process.stdout.read(int(header[2]) + 1)
        except OSError as error:
            raise gitutil.GitFailed(f"オブジェクトを取り出せない: {object_id}: {error}") from error
        if len(data) != int(header[2]) + 1:
            raise gitutil.GitFailed(f"オブジェクトの内容が途中で切れている: {object_id}")
        # 省略した ID として別のオブジェクトに解決された場合（SHA-256 のリポジトリでの40桁など）は、ないものとする
        return (header[1], data[:-1]) if header[0] == object_id.encode("ascii") else None

    def read(self, object_id: str, kind: bytes) -> bytes:
        found = self.find(object_id)
        if found is None or found[0] != kind:
            raise gitutil.GitFailed(f"オブジェクトを取り出せない: {object_id}")
        return found[1]

    def is_commit(self, object_id: str) -> bool:
        found = self.find(object_id)
        return found is not None and found[0] == b"commit"

    def items(self, tree: str) -> tuple[TreeItem, ...]:
        """木の直下の項目。"""
        if tree not in self._trees:
            data = self.read(tree, b"tree")
            size = len(tree) // 2  # ID のバイト数
            items: list[TreeItem] = []
            position = 0
            while position < len(data):
                space, end = data.index(b" ", position), data.index(b"\0", position)
                mode, name = int(data[position:space], 8), data[space + 1 : end].decode("utf-8", "surrogateescape")
                position = end + 1 + size
                items.append(TreeItem(name, mode, data[end + 1 : position].hex()))
            self._trees[tree] = tuple(items)
        return self._trees[tree]

    def entry(self, commit: str, path: tuple[str, ...]) -> TreeItem | None:
        """コミットの木の、リポジトリのルートからの位置にある項目。なければ None。"""
        if commit not in self._commit_trees:
            first = self.read(commit, b"commit").split(b"\n", 1)[0].split(b" ")
            if len(first) != 2 or first[0] != b"tree":
                raise gitutil.GitFailed(f"コミットの木が分からない: {commit}")
            self._commit_trees[commit] = first[1].decode("ascii")
        item = TreeItem("", stat.S_IFDIR, self._commit_trees[commit])
        for name in path:
            found = next((child for child in self.items(item.object_id) if child.name == name), None) if item.is_tree else None
            if found is None:
                return None
            item = found
        return item

    def files(self, tree: str, prefix: str = "") -> Iterator[tuple[str, str]]:
        """木の下の通常のファイルの、相対パスとオブジェクトの ID（再帰）。"""
        for item in self.items(tree):
            if item.is_tree:
                yield from self.files(item.object_id, f"{prefix}{item.name}/")
            elif item.is_file:
                yield prefix + item.name, item.object_id


class CommitTree:
    """コミットの木を、ワークスペースのルートからの相対パスで読む。シンボリックリンクとサブモジュールの中はたどらない。"""

    def __init__(self, reader: ObjectReader, commit: str, prefix: str):
        self._reader = reader
        self._commit = commit
        self._prefix = tuple(part for part in prefix.split("/") if part)  # リポジトリのルートからワークスペースのルートまで

    def entry(self, path: str) -> TreeItem | None:
        """パスの項目。なければ（途中がディレクトリでない場合を含む）None。"""
        return self._reader.entry(self._commit, (*self._prefix, *path.split("/")))

    def items(self, directory: TreeItem) -> tuple[TreeItem, ...]:
        return self._reader.items(directory.object_id)

    def read(self, file: TreeItem) -> bytes:
        return self._reader.read(file.object_id, b"blob")
