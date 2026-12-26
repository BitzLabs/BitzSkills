"""章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）の読み込みと検査（spec/13_doc_build.md §2）。"""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import coreindex, yamlstrict
from bitz_sdd.connections import id_prefix
from bitz_sdd.diagnostics import Collector, Diagnostic
from bitz_sdd.glossary_rules import SUPERSEDES_RELATION, superseded_ids
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import BOM, normalize_newlines


@dataclass(frozen=True)
class DocChapter:
    """章立てマニフェストの1章。"""

    id: str
    title: str
    summary: str | None
    docs: tuple[str, ...]


@dataclass(frozen=True)
class DocAppendix:
    """章立てマニフェストの1付録。"""

    title: str
    source: str


@dataclass(frozen=True)
class DocConfig:
    """章立てマニフェストの読み込み結果。"""

    present: bool
    usable: bool
    output_dir: str
    title: str
    summary: str | None
    chapters: tuple[DocChapter, ...]
    appendices: tuple[DocAppendix, ...]


def default_doc_config(schemas: Schemas, *, present: bool = False, usable: bool = True) -> DocConfig:
    """既定の章立てマニフェスト値を返す（13_doc_build §2）。"""
    return DocConfig(
        present=present,
        usable=usable,
        output_dir=schemas.doc_default_output_dir,
        title=schemas.doc_default_title,
        summary=None,
        chapters=(),
        appendices=(),
    )


def _is_regular_path(root: Path, parts: tuple[str, ...]) -> bool:
    """途中の各要素がシンボリックリンクでないディレクトリで、最後の要素がシンボリックリンクでない通常ファイルか。"""
    if not parts:
        return False
    current = root
    try:
        for component in parts[:-1]:
            current = current / component
            if not stat.S_ISDIR(os.lstat(current).st_mode):
                return False
        info = os.lstat(current / parts[-1])
        return stat.S_ISREG(info.st_mode)
    except (OSError, ValueError):
        return False


def superseded_qualified_ids(
    active_by_prefix: dict[str, str],
    documents: list[coreindex.IndexDocument],
) -> set[tuple[str, str]]:
    """全ワークスペース横断で、同種別の適用可能状態の別文書から supersedes されている (workspaceId, docId) の集合（13_doc_build §7.4）。"""
    superseded: set[tuple[str, str]] = set()
    for document in documents:
        prefix = id_prefix(document.id)
        if active_by_prefix.get(prefix) != document.status:
            continue
        for rel_type, target_ws, target in document.all_relations:
            if (
                rel_type == SUPERSEDES_RELATION
                and (target_ws, target) != (document.workspace_id, document.id)
                and id_prefix(target) == prefix
            ):
                superseded.add((target_ws, target))
    return superseded


def load_doc_config(
    root: Path,
    schemas: Schemas,
    *,
    config_diag_path: str | None = None,
) -> tuple[DocConfig, list[Diagnostic]]:
    """章立てマニフェストを読み、構文・スキーマ・追加制約を検査する（13_doc_build §2・§7.2）。"""
    config_rel = config_diag_path if config_diag_path is not None else schemas.doc_config_path
    parts = tuple(schemas.doc_config_path.split("/"))
    current = root
    for component in parts[:-1]:
        current = current / component
        try:
            dir_info = os.lstat(current)
        except (FileNotFoundError, NotADirectoryError):
            return default_doc_config(schemas, present=False, usable=True), []
        except OSError as error:
            return default_doc_config(schemas, present=True, usable=False), [
                Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"章立てマニフェストの親ディレクトリを読めない: {error}")
            ]
        if not stat.S_ISDIR(dir_info.st_mode):
            target = root.joinpath(*parts)
            if target.exists() or target.is_symlink():
                return default_doc_config(schemas, present=True, usable=False), [
                    Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, "章立てマニフェストの親ディレクトリが通常のディレクトリでない")
                ]
            return default_doc_config(schemas, present=False, usable=True), []

    file_path = current / parts[-1]
    try:
        info = os.lstat(file_path)
    except (FileNotFoundError, NotADirectoryError):
        return default_doc_config(schemas, present=False, usable=True), []
    except OSError as error:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"章立てマニフェストを読めない: {error}")
        ]

    if not stat.S_ISREG(info.st_mode):
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, "章立てマニフェストが通常ファイルでない（シンボリックリンクは不可）")
        ]

    if info.st_size > schemas.doc_config_max_bytes:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic(
                "DOC-CONFIG-SCHEMA",
                config_rel,
                None,
                f"章立てマニフェストが上限の {schemas.doc_config_max_bytes} バイトを超えている（{info.st_size} バイト）",
            )
        ]

    try:
        data = file_path.read_bytes()
    except OSError as error:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"章立てマニフェストを読めない: {error}")
        ]

    return parse_doc_config(data, schemas, config_rel)


def parse_doc_config(data: bytes, schemas: Schemas, config_rel: str) -> tuple[DocConfig, list[Diagnostic]]:
    """章立てマニフェストの内容を読み、構文・スキーマ・追加制約を検査する（13_doc_build §2 の1〜3）。"""
    if len(data) > schemas.doc_config_max_bytes:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic(
                "DOC-CONFIG-SCHEMA",
                config_rel,
                None,
                f"章立てマニフェストが上限の {schemas.doc_config_max_bytes} バイトを超えている（{len(data)} バイト）",
            )
        ]

    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, "章立てマニフェストを UTF-8 として読めない")
        ]

    if text.startswith(BOM):
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, "章立てマニフェストの先頭に BOM がある")
        ]

    normalized = normalize_newlines(text)
    try:
        value = yamlstrict.load_mapping(normalized)
    except yamlstrict.YamlInvalid as error:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"章立てマニフェストを YAML として読めない: {error}")
        ]

    errors = sorted(
        schemas.doc_config_validator.iter_errors(value),
        key=lambda e: ([str(part) for part in e.absolute_path], e.message),
    )
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "(トップレベル)"
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"章立てマニフェストがスキーマに合わない: {where}: {first.message}")
        ]

    output_dir = value.get("outputDir", schemas.doc_default_output_dir)
    first_segment = output_dir.split("/", 1)[0]
    if first_segment in schemas.doc_forbidden_output_prefixes:
        return default_doc_config(schemas, present=True, usable=False), [
            Diagnostic(
                "DOC-CONFIG-SCHEMA",
                config_rel,
                None,
                f"outputDir に禁止された先頭要素が含まれている: {output_dir}",
            )
        ]

    chapters: list[DocChapter] = []
    seen_chapter_ids: set[str] = set()
    seen_doc_ids: set[str] = set()
    for raw_chapter in value.get("chapters", []):
        chapter_id = raw_chapter["id"]
        if chapter_id in seen_chapter_ids:
            return default_doc_config(schemas, present=True, usable=False), [
                Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"章 ID {chapter_id} が重複している")
            ]
        seen_chapter_ids.add(chapter_id)
        docs = tuple(raw_chapter["docs"])
        for doc_id in docs:
            if doc_id in seen_doc_ids:
                return default_doc_config(schemas, present=True, usable=False), [
                    Diagnostic("DOC-CONFIG-SCHEMA", config_rel, None, f"文書 ID {doc_id} が複数の章に重複している")
                ]
            seen_doc_ids.add(doc_id)
        chapters.append(
            DocChapter(
                id=chapter_id,
                title=raw_chapter["title"],
                summary=raw_chapter.get("summary"),
                docs=docs,
            )
        )

    appendices = tuple(
        DocAppendix(title=raw_appendix["title"], source=raw_appendix["source"])
        for raw_appendix in value.get("appendices", [])
    )

    return (
        DocConfig(
            present=True,
            usable=True,
            output_dir=output_dir,
            title=value.get("title", schemas.doc_default_title),
            summary=value.get("summary"),
            chapters=tuple(chapters),
            appendices=appendices,
        ),
        [],
    )


def validate_doc_config_refs(
    root: Path,
    schemas: Schemas,
    config: DocConfig,
    index_documents: list[coreindex.IndexDocument] | None,
    collector: Collector,
    *,
    config_diag_path: str | None = None,
    superseded_override: set[str] | None = None,
) -> None:
    """値を使える章立てマニフェストの参照検査（13_doc_build §2.1・§7.2）。"""
    if not (config.present and config.usable):
        return
    config_rel = config_diag_path if config_diag_path is not None else schemas.doc_config_path

    for appendix in config.appendices:
        parts = tuple(appendix.source.split("/"))
        if not _is_regular_path(root, parts):
            collector.add(
                "DOC-CONFIG-APPENDIX-MISSING",
                config_rel,
                f"付録 {appendix.title} の参照先 {appendix.source} が存在しない",
            )

    if index_documents is None:
        return

    indexed_ids = {document.id for document in index_documents}
    for chapter in config.chapters:
        for doc_id in chapter.docs:
            if doc_id not in indexed_ids:
                collector.add(
                    "DOC-CONFIG-REF-MISSING",
                    config_rel,
                    f"章 {chapter.id} の文書 ID {doc_id} が索引に存在しない",
                )

    if config.chapters:
        superseded = (
            superseded_override
            if superseded_override is not None
            else superseded_ids(schemas.doc_active_book_statuses, index_documents)
        )
        active_ids = {
            document.id
            for document in index_documents
            if schemas.doc_active_book_statuses.get(id_prefix(document.id)) == document.status
            and document.id not in superseded
        }
        assigned_ids = {doc_id for chapter in config.chapters for doc_id in chapter.docs}
        unclassified = sorted(active_ids - assigned_ids)
        if unclassified:
            collector.add(
                "DOC-CONFIG-UNCLASSIFIED",
                config_rel,
                f"どの章にも含まれない現行有効文書がある: {', '.join(unclassified)}",
            )


class DocConfigRules:
    """`bitz-sdd lint` で実行する章立てマニフェスト検査（13_doc_build §2.1）。"""

    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        collector: Collector,
        core_available: bool,
        get_index: Callable[[], coreindex.CoreIndex],
    ):
        self.schemas = schemas
        self.root = root
        self.collector = collector
        self.core_available = core_available
        self._get_index = get_index

    def run(self) -> None:
        config, diagnostics = load_doc_config(self.root, self.schemas)
        self.collector.extend(diagnostics)
        if not (config.present and config.usable):
            return
        index_documents: list[coreindex.IndexDocument] | None = None
        if self.core_available:
            index = self._get_index()
            if index.state == coreindex.UNAVAILABLE:
                self.collector.add("EXT-CORE-INDEX-UNAVAILABLE", None, index.reason)
            elif index.state == coreindex.FAILED:
                self.collector.add("EXT-CORE-INDEX-FAILED", None, index.reason)
            else:
                index_documents = index.documents
        validate_doc_config_refs(self.root, self.schemas, config, index_documents, self.collector)
