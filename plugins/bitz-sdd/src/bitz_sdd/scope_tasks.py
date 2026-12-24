"""`scope` の、今の版と基準版の TASK の文書の読み取り（spec/14_scope.md §3.1）。値の検査は scope_rules が行う。"""

from __future__ import annotations

import stat
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd import gittree, gitutil
from bitz_sdd.coredocs import TASKS, read_core_text
from bitz_sdd.listing import list_directory, lstat_or_none
from bitz_sdd.paths import self_and_ancestors
from bitz_sdd.records import RecordInvalid, RecordMissing, open_regular
from bitz_sdd.schemas import Schemas
from bitz_sdd.scope_rules import TASK_UNREADABLE, Problem

SPEC_ROOT = ".spec"
TASKS_ROOT = f"{SPEC_ROOT}/{TASKS}"
GIT_NAME = ".git"
SUFFIX = ".md"
BASE_UNAVAILABLE = "EXT-BASE-UNAVAILABLE"

LINK_REASON = "シンボリックリンクである"
REPOSITORY_REASON = "別の Git のリポジトリ（サブモジュールを含む）である"
NOT_DIRECTORY_REASON = "ディレクトリでない"


@dataclass
class TaskSources:
    """1つの版の、読めた文書のフロントマターと、読めない文書か場所の理由。"""

    documents: dict[str, Mapping[str, Any]] = field(default_factory=dict)  # パス → フロントマター
    problems: list[Problem] = field(default_factory=list)

    def reject(self, path: str, reason: str) -> None:
        self.problems.append(Problem(TASK_UNREADABLE, path, reason))

    def unavailable(self, error: gitutil.GitFailed) -> None:
        self.problems.append(Problem(BASE_UNAVAILABLE, None, f"TASK の一覧か内容を取り出せない: {gitutil.summary(str(error))}"))

    def add(self, path: str, data: bytes, schemas: Schemas) -> None:
        """文書の内容を、01_共通契約 §4.3 と §5 の規則で読む。"""
        if len(data) > schemas.document_max_bytes:
            self.reject(path, f"大きさが上限の {schemas.document_max_bytes} バイトを超えている")
            return
        document = read_core_text(data)
        if document is None:
            self.reject(path, "UTF-8 の文書として、フロントマターを読めない")
        elif document.frontmatter_bytes > schemas.frontmatter_max_bytes:
            self.reject(path, f"フロントマターが上限の {schemas.frontmatter_max_bytes} バイトを超えている")
        else:
            self.documents[path] = document.frontmatter


class _WorktreeReader:
    """作業ツリーから読む。ディレクトリの一覧を取れなくても、残りの場所を調べる。"""

    def __init__(self, root: Path, schemas: Schemas, submodules: set[str]):
        self.root = root
        self.schemas = schemas
        self.submodules = submodules  # インデックスでモードが 160000 のパス
        self.sources = TaskSources()
        self.closed: set[str] = set()  # リンクか別のリポジトリか、ディレクトリでない場所。中のサブモジュールも返さない

    def read(self) -> TaskSources:
        if self._close(SPEC_ROOT):
            return self.sources
        info = lstat_or_none(self.root / TASKS_ROOT)
        if info is not None and not self._close(TASKS_ROOT):
            if stat.S_ISDIR(info.st_mode):
                self._walk(TASKS_ROOT)
            else:
                self.closed.add(TASKS_ROOT)
                self.sources.reject(TASKS_ROOT, NOT_DIRECTORY_REASON)
        # 作業ツリーにない場所も、インデックスにサブモジュールがあれば返す
        for path in sorted(self.submodules):
            if path.startswith(f"{TASKS_ROOT}/") or path == TASKS_ROOT:
                if self.closed.isdisjoint(self_and_ancestors(path)):
                    self.sources.reject(path, REPOSITORY_REASON)
        return self.sources

    def _close(self, relative: str) -> bool:
        """中を調べない場所か。シンボリックリンクか、別の Git のリポジトリか、それを調べられない場所なら、理由を加える。"""
        try:
            reason = self._foreign_reason(relative)
        except OSError as error:
            self._reject_unlisted(relative, error)
            return True
        if reason is None:
            return False
        self.closed.add(relative)
        self.sources.reject(relative, reason)
        return True

    def _foreign_reason(self, relative: str) -> str | None:
        place = self.root / relative
        info = lstat_or_none(place)
        if info is not None and stat.S_ISLNK(info.st_mode):
            return LINK_REASON
        if relative in self.submodules or lstat_or_none(place / GIT_NAME) is not None:
            return REPOSITORY_REASON
        return None

    def _reject_unlisted(self, relative: str, error: OSError) -> None:
        # インデックスにある、この中のサブモジュールは別に返すので、closed には入れない
        self.sources.reject(relative, f"ディレクトリの中を調べられない: {error}")

    def _walk(self, relative: str) -> None:
        try:
            entries = list_directory(self.root / relative)
        except OSError as error:
            self._reject_unlisted(relative, error)
            return
        for entry in entries:
            child = f"{relative}/{entry.name}"
            if self._close(child):
                continue
            if entry.is_directory:
                self._walk(child)
            elif entry.name.endswith(SUFFIX):
                self._read_file(child)

    def _read_file(self, path: str) -> None:
        try:
            with open_regular(self.root, tuple(path.split("/"))) as stream:
                data = stream.read(self.schemas.document_max_bytes + 1)
        except (RecordMissing, RecordInvalid, OSError) as error:
            self.sources.reject(path, f"通常のファイルとして読めない: {error}")
            return
        self.sources.add(path, data, self.schemas)


class _CommitReader:
    """コミットの木から読む。取り出せないものがあっても、残りを調べる。"""

    def __init__(self, tree: gittree.CommitTree, schemas: Schemas):
        self.tree = tree
        self.schemas = schemas
        self.sources = TaskSources()

    def read(self) -> TaskSources:
        try:
            spec = self.tree.entry(SPEC_ROOT)
            if spec is not None and not self._close(SPEC_ROOT, spec):
                tasks = self.tree.entry(TASKS_ROOT)
                if tasks is not None and not self._close(TASKS_ROOT, tasks):
                    if tasks.is_tree:
                        self._walk(TASKS_ROOT, tasks)
                    else:
                        self.sources.reject(TASKS_ROOT, NOT_DIRECTORY_REASON)
        except gitutil.GitFailed as error:
            self.sources.unavailable(error)
        return self.sources

    def _close(self, relative: str, item: gittree.TreeItem) -> bool:
        if not (item.is_link or item.is_submodule):
            return False
        self.sources.reject(relative, LINK_REASON if item.is_link else REPOSITORY_REASON)
        return True

    def _walk(self, relative: str, directory: gittree.TreeItem) -> None:
        try:
            items = self.tree.items(directory)
        except gitutil.GitFailed as error:
            self.sources.unavailable(error)
            return
        for item in items:
            child = f"{relative}/{item.name}"
            if self._close(child, item):
                continue
            if item.is_tree:
                self._walk(child, item)
            elif item.name.endswith(SUFFIX):
                self._read_file(child, item)

    def _read_file(self, path: str, item: gittree.TreeItem) -> None:
        try:
            data = self.tree.read(item)
        except gitutil.GitFailed as error:
            self.sources.unavailable(error)
            return
        self.sources.add(path, data, self.schemas)


def worktree_tasks(root: Path, schemas: Schemas) -> TaskSources:
    """今の版の文書。インデックスを読めなければ gitutil.GitFailed。"""
    return _WorktreeReader(root, schemas, gittree.index_submodules(root, SPEC_ROOT)).read()


def commit_tasks(tree: gittree.CommitTree, schemas: Schemas) -> TaskSources:
    """基準版の文書。"""
    return _CommitReader(tree, schemas).read()
