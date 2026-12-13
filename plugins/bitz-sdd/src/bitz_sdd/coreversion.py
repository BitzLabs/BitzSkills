"""ある版（作業ツリー、基準版、記録のコミット）の Core の文書と、TASK の関係するパス（spec/08_plan_status.md §2.2）。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from bitz_sdd import gittree, gitutil
from bitz_sdd.coredocs import CORE_DIRECTORIES, TASKS, CoreDocument, read_core_text
from bitz_sdd.task_rules import changes_of
from bitz_sdd.textdoc import Document

CORE_PATHS = tuple(f".spec/{name}" for name in CORE_DIRECTORIES)


def addresses_of(frontmatter: dict[str, Any]) -> list[str]:
    """TASK の `relations.addresses` の値。"""
    relations = frontmatter.get("relations")
    values = relations.get("addresses") if isinstance(relations, dict) else None
    return [value for value in values if isinstance(value, str)] if isinstance(values, list) else []


def implements_of(frontmatter: dict[str, Any]) -> list[str]:
    values = frontmatter.get("implements")
    return [value for value in values if isinstance(value, str)] if isinstance(values, list) else []


def test_paths_of(frontmatter: dict[str, Any]) -> list[str]:
    values = frontmatter.get("tests")
    if not isinstance(values, list):
        return []
    return [value["path"] for value in values if isinstance(value, dict) and isinstance(value.get("path"), str)]


class CoreVersion:
    """1つの版の Core の文書。読めない文書は、渡す前に「ない」ものとして除いてある（01 §4.3）。"""

    def __init__(self, documents: Iterable[CoreDocument]):
        self.documents = sorted(documents, key=lambda document: document.path)
        self.tasks = [document for document in self.documents if document.directory == TASKS]
        self._by_id: dict[str, list[CoreDocument]] = {}
        for document in self.documents:
            if document.id is not None:
                self._by_id.setdefault(document.id, []).append(document)

    def with_id(self, identifier: str) -> list[CoreDocument]:
        return self._by_id.get(identifier, [])

    def tasks_with_id(self, identifier: str) -> list[CoreDocument]:
        return [document for document in self.with_id(identifier) if document.directory == TASKS]

    def single_task(self, identifier: str) -> CoreDocument | None:
        """その id の TASK の文書がちょうど1つあれば返す。"""
        found = self.tasks_with_id(identifier)
        return found[0] if len(found) == 1 else None

    def scope_documents(self, task: CoreDocument) -> list[CoreDocument]:
        """TASK の範囲の文書（`relations.addresses` の値の持ち主の文書。TASK 自身は入れない。同じ文書が2回以上現れてもよい）。"""
        return [
            owner
            for value in addresses_of(task.frontmatter)
            for owner in self.with_id(value.split(":", 1)[0])
            if owner.path != task.path
        ]

    def related_paths(self, task: CoreDocument) -> list[str]:
        """TASK の関係するパス（changes、範囲の文書の位置、implements、tests の path）。"""
        paths = changes_of(task.frontmatter)
        for owner in self.scope_documents(task):
            paths += [owner.path, *implements_of(owner.frontmatter), *test_paths_of(owner.frontmatter)]
        return paths


class DocumentParser:
    """Core の文書の内容を解釈し、同じ内容は1回だけ解釈する。"""

    def __init__(self) -> None:
        self._parsed: dict[bytes, Document | None] = {}

    def version(self, contents: Mapping[str, bytes]) -> CoreVersion:
        """パスから内容への対応（`.spec/<種別>/` の配下の `*.md`）から、版を作る。"""
        documents: list[CoreDocument] = []
        for path, data in contents.items():
            if data not in self._parsed:
                self._parsed[data] = read_core_text(data)
            document = self._parsed[data]
            if document is not None:
                documents.append(CoreDocument(directory=path.split("/")[1], path=path, document=document))
        return CoreVersion(documents)


class CommitVersions:
    """記録のコミットの版を読み、使い回す。

    Git の起動は、異なるコミットごとに、一覧が1回と、まだ読んでいない内容があるときの読み取りが1回である。
    """

    def __init__(self, root: Path, parser: DocumentParser):
        self.root = root
        self.parser = parser
        self._blobs: dict[str, bytes] = {}
        self._versions: dict[str, CoreVersion | None] = {}

    def at(self, commit: str) -> CoreVersion | None:
        """コミットの版。一覧か、文書のどれかの内容を Git から取り出せなければ None（判定できない）。"""
        if commit not in self._versions:
            try:
                files = gittree.list_regular_files(self.root, commit, CORE_PATHS)
                files = {path: oid for path, oid in files.items() if path.endswith(".md")}
                self._blobs |= gittree.read_blobs(self.root, [oid for oid in files.values() if oid not in self._blobs])
                self._versions[commit] = self.parser.version({path: self._blobs[oid] for path, oid in files.items()})
            except gitutil.GitFailed:
                self._versions[commit] = None
        return self._versions[commit]
