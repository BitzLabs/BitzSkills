"""見る場所の、文書の一覧と中身を読む（spec/17_ids.md §2、§4.4）。

一覧を読めなければ gitutil.GitFailed を投げる。読めないことを、文書がないこととして扱わない。中身を読めないことは None で表す。
"""

from __future__ import annotations

from collections.abc import Collection, Iterator
from pathlib import Path

from bitz_sdd import gitutil, listing
from bitz_sdd.gittree import REGULAR_MODES
from bitz_sdd.ids_places import Repository, Spot, read_text
from bitz_sdd.ids_rules import Document, Found, Located, Rules, directories, is_recursive, read_documents

REGULAR = frozenset(mode.decode("ascii") for mode in REGULAR_MODES)


def _reason(error: OSError) -> str:
    """OSError の理由。絶対パスを含むので、文言の全体は使わない。"""
    return error.strerror or type(error).__name__


class DocumentReader:
    """指定した種別の文書の一覧。同じコミットは1回だけ読む。"""

    def __init__(self, repository: Repository, rules: Rules, kinds: Collection[str]):
        self._repository = repository
        self._rules = rules
        self._kinds = kinds
        self._directories = directories(rules, kinds)
        self._commits: dict[str, dict[str, tuple[str, str]]] = {}  # コミット → パス → モードとオブジェクトの ID
        self._blobs: dict[str, bytes | None] = {}

    def locate(self, spot: Spot, shown: str) -> Located:
        """場所の文書。shown は、一覧を読めない理由に書く場所の名前である。"""
        documents = self.of_directory(spot.directory, shown) if spot.directory is not None else self.of_commit(str(spot.commit))
        return Located(spot.place, spot.commit, documents)

    # コミット

    def _items(self, commit: str) -> dict[str, tuple[str, str]]:
        """コミットの置き場の項目。木（ディレクトリ）は入らない。"""
        if commit not in self._commits:
            prefix = self._repository.prefix
            places = [prefix + directory for directory in self._directories]
            # 名前が `:(top)` のような特別な形のワークスペースでも、書かれたとおりのパスとして渡す
            command = ("--literal-pathspecs", "ls-tree", "-r", "-z", "--full-tree", commit, "--", *places)
            output = read_text(self._repository.root, f"コミット {commit} の文書の一覧を読めない", *command)
            items: dict[str, tuple[str, str]] = {}
            for record in output.split("\0")[:-1]:
                meta, _, path = record.partition("\t")
                mode, _, object_id = meta.split(" ")
                if path.startswith(prefix):
                    items[path.removeprefix(prefix)] = (mode, object_id)
            self._commits[commit] = items
        return self._commits[commit]

    def of_commit(self, commit: str) -> tuple[Document, ...]:
        return read_documents(self._items(commit), self._rules, self._kinds)

    def _commit_content(self, commit: str, path: str) -> bytes | None:
        mode, object_id = self._items(commit)[path]
        if mode not in REGULAR:
            return None
        if object_id not in self._blobs:
            try:
                self._blobs[object_id] = gitutil.run_git(self._repository.root, "cat-file", "blob", object_id)
            except gitutil.GitFailed:
                self._blobs[object_id] = None
        return self._blobs[object_id]

    # ワークツリーのファイル

    def of_directory(self, worktree: Path, shown: str) -> tuple[Document, ...]:
        """ワークツリーの今のファイルのうちの文書。無視の設定に当たるものも含む。"""
        workspace = worktree / self._repository.prefix
        paths: list[str] = []
        for directory in self._directories:
            try:
                if self._is_directory(worktree, self._repository.prefix + directory):
                    paths += self._files(workspace, directory, is_recursive(self._rules, directory))
            except OSError as error:
                raise gitutil.GitFailed(f"{shown}の {directory} の一覧を読めない: {_reason(error)}") from error
        documents = read_documents(paths, self._rules, self._kinds)
        for document in documents:
            try:
                document.path.encode("utf-8")
            except UnicodeEncodeError as error:
                raise gitutil.GitFailed(f"{shown}に、UTF-8 として読めない名前の文書がある: {document.id}") from error
        return documents

    @staticmethod
    def _is_directory(worktree: Path, relative: str) -> bool:
        """置き場までの途中が、どれもシンボリックリンクでないディレクトリか。"""
        current = worktree
        for part in relative.split("/"):
            current = current / part
            if not listing.is_real_directory(current):
                return False
        return True

    @staticmethod
    def _files(workspace: Path, directory: str, recursive: bool) -> Iterator[str]:
        """置き場の、ディレクトリでない項目の、ワークスペースのルートからの相対パス。シンボリックリンクはたどらない。"""
        pending = [directory]
        while pending:
            relative = pending.pop()
            for entry in listing.list_directory(workspace / relative):
                path = f"{relative}/{entry.name}"
                if not entry.is_directory:
                    yield path
                elif recursive:
                    pending.append(path)

    @staticmethod
    def _file_content(place: Path) -> bytes | None:
        try:
            info = listing.lstat_or_none(place)
            regular = info is not None and listing.Entry(place.name, place, info).is_file
            return place.read_bytes() if regular else None
        except OSError:
            return None

    # 中身（§4.4）

    def current_contents(self, paths: Collection[str]) -> list[bytes | None]:
        """今のワークツリーの文書の中身。通常のファイルでないか読めなければ None。"""
        return [self._file_content(self._repository.root / path) for path in paths]

    def content(self, found: Found, directory: Path | None) -> bytes | None:
        """ほかの場所の文書の中身。directory は、ワークツリーのファイルの場所である。"""
        path = found.document.path
        if directory is None:
            return self._commit_content(str(found.commit), path)
        return self._file_content(directory / self._repository.prefix / path)
