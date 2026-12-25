"""Core の文書の読み方（spec/01_共通契約.md §4.3）。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import yamlstrict
from bitz_sdd.listing import is_real_directory, list_directory
from bitz_sdd.textdoc import BOM, Document, read_document

# Core の文書の種別のディレクトリ（Core の文書・フロントマター・状態仕様 §1）
CORE_DIRECTORIES = ("requirements", "technical", "decisions", "tasks")
DECISIONS = "decisions"
TASKS = "tasks"


@dataclass
class CoreDocument:
    directory: str  # requirements、technical、decisions、tasks
    path: str  # ワークスペースのルートからの相対パス
    document: Document

    @property
    def frontmatter(self) -> dict[str, Any]:
        return self.document.frontmatter

    @property
    def id(self) -> str | None:
        value = self.frontmatter.get("id")
        return value if isinstance(value, str) else None

    @property
    def status(self) -> str | None:
        value = self.frontmatter.get("status")
        return value if isinstance(value, str) else None


def read_core_text(data: bytes) -> Document | None:
    """Core の文書の内容を、先頭の BOM を1つ除いて §5 の規則で読む。読めなければ None（ないものとする）。"""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if text.startswith(BOM):
        text = text[1:]
    try:
        return read_document(text)
    except yamlstrict.YamlInvalid:
        return None


def _walk_markdown(directory: Path, relative: str) -> list[tuple[Path, str]]:
    """シンボリックリンクをたどらずに、名前のコードポイントの順に `*.md` の通常のファイルを再帰的に集める。"""
    found: list[tuple[Path, str]] = []
    for entry in list_directory(directory):
        child_relative = f"{relative}/{entry.name}"
        if entry.is_directory:
            found.extend(_walk_markdown(entry.path, child_relative))
        elif entry.is_file and entry.name.endswith(".md"):
            found.append((entry.path, child_relative))
    return found


def scan_core_documents_from_mapping(
    contents_by_directory: Mapping[str, Mapping[str, bytes]],
    directories: tuple[str, ...] = CORE_DIRECTORIES,
) -> list[CoreDocument]:
    """ディレクトリ名 → (相対パス → バイト列) の写像から Core 文書を読む（基準版スナップショット用）。"""
    documents: list[CoreDocument] = []
    for name in directories:
        entries = contents_by_directory.get(name, {})
        for relative, data in sorted(entries.items()):
            document = read_core_text(data)
            if document is not None:
                documents.append(CoreDocument(directory=name, path=relative, document=document))
    return documents


def scan_core_documents(root: Path, directories: tuple[str, ...] = CORE_DIRECTORIES) -> list[CoreDocument]:
    documents: list[CoreDocument] = []
    for name in directories:
        directory = root / ".spec" / name
        if not is_real_directory(directory):
            continue
        for file, relative in _walk_markdown(directory, f".spec/{name}"):
            try:
                data = file.read_bytes()
            except OSError:
                continue
            document = read_core_text(data)
            if document is not None:
                documents.append(CoreDocument(directory=name, path=relative, document=document))
    return documents
