"""切れたリンクの正しいパスの提示（spec/11_links.md §6）。

lint は Core の索引を使わないので、文書は lint と同じ読み方（01_共通契約 §4.3、02_note §2、07_plan §1）で求める。
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from pathlib import Path

from bitz_sdd import links
from bitz_sdd.coredocs import CoreDocument, scan_core_documents
from bitz_sdd.diagnostics import Collector
from bitz_sdd.journal import JournalScan, scan_journals
from bitz_sdd.notes import NotesScan, scan_notes
from bitz_sdd.plans import PlansScan, scan_plans
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body

PARENT = ".."
MARKDOWN_SUFFIX = ".md"


def encode_component(schemas: Schemas, component: str) -> str:
    """パスの1つの要素を、§6 の規則で書く（空白、制御文字と、スキーマの suggestionEncoded の文字を %XX で書く）。"""
    pieces: list[str] = []
    for character in component:
        if character.isspace() or character in schemas.suggestion_encoded or unicodedata.category(character) == "Cc":
            pieces.append("".join(f"%{byte:02X}" for byte in character.encode("utf-8")))
        else:
            pieces.append(character)
    return "".join(pieces)


def relative_path(schemas: Schemas, source_directory: tuple[str, ...], target: tuple[str, ...]) -> str:
    """source_directory から target（ファイルの位置）への相対パス。上のディレクトリは `..` で書き、`./` を付けない。"""
    common = 0
    while common < len(source_directory) and common < len(target) - 1 and source_directory[common] == target[common]:
        common += 1
    parts = [PARENT] * (len(source_directory) - common) + [encode_component(schemas, part) for part in target[common:]]
    return "/".join(parts)


def target_suffix(target: str) -> str:
    """参照先の、最初の `#` か `?` から後（なければ空）。"""
    positions = [index for index in (target.find("#"), target.find("?")) if index != -1]
    return target[min(positions) :] if positions else ""


class Suggester:
    """ID → その ID の、JOURNAL でない文書のパスと、JOURNAL のある TASK の ID から、候補を求める。"""

    def __init__(self, schemas: Schemas, documents: dict[str, list[str]], journal_ids: Iterable[str]):
        self.schemas = schemas
        self.documents = documents
        self.journal_ids = set(journal_ids)

    def candidate(self, source_path: str, broken: links.BrokenLink) -> tuple[str, str] | None:
        """1つの切れたリンクの候補（target、path）。なければ None。"""
        if broken.link.image or broken.resolution.kind != links.POSITION or not broken.resolution.parts:
            return None
        last = broken.resolution.parts[-1]
        match = self.schemas.link_target_id_re.match(last)
        if match is None:
            return None
        document_id = match.group(0)
        paths = self.documents.get(document_id, [])
        if len(paths) != 1:
            return None
        if last == f"{document_id}{MARKDOWN_SUFFIX}" and document_id in self.journal_ids:
            return None  # TASK の文書と JOURNAL のどちらを指したか決まらない
        target = broken.link.target
        path = relative_path(self.schemas, links.directory_of(source_path), tuple(paths[0].split("/")))
        return target, path + target_suffix(target)

    def suggestions(self, source_path: str, broken: links.BrokenLink) -> tuple[tuple[str, str], ...]:
        found = self.candidate(source_path, broken)
        return (found,) if found is not None else ()

    def message(self, source_path: str, broken: links.BrokenLink) -> str:
        """書くコマンドの診断の文（09_write_commands §4.4、§5.3）。候補があれば書き足す。"""
        found = self.candidate(source_path, broken)
        return broken.message if found is None else f"{broken.message}（正しいパスの候補: {found[1]}）"


def add_broken_links(
    schemas: Schemas, root: Path, collector: Collector, path: str, body: Body, suggester: Suggester | None
) -> None:
    """文書の本文の LINK-BROKEN を、正しいパスの候補とともに加える（02_note §9.1、§6）。"""
    for broken in links.broken_links(schemas, root, path, body):
        suggestions = suggester.suggestions(path, broken) if suggester is not None else ()
        collector.add("LINK-BROKEN", path, broken.message, broken.line, suggestions)


def lint_suggester(
    schemas: Schemas,
    notes: NotesScan,
    plans: PlansScan,
    core_documents: list[CoreDocument] | None,
    journals: JournalScan,
    planned_journals: Iterable[str] = (),
) -> Suggester:
    """lint の読み方の文書から作る。core_documents が None（Core の check が通過していない）なら、Core の文書を候補にしない。"""
    documents: dict[str, list[str]] = {}
    for note in notes.notes:
        documents.setdefault(note.id, []).append(note.path)
    for document in plans.documents:
        documents.setdefault(document.id, []).append(document.path)
    for core_document in core_documents or []:
        if core_document.id is not None:
            documents.setdefault(core_document.id, []).append(core_document.path)
    journal_ids = [journal.task_id for journal in journals.journals] + list(planned_journals)
    return Suggester(schemas, documents, journal_ids)


def workspace_suggester(root: Path, schemas: Schemas, planned_journals: Iterable[str] = ()) -> Suggester:
    """書くコマンドの候補（Core の check を行わないので、Core の文書は 01_共通契約 §4.3 の読み方で読めたもの。§6）。"""
    return lint_suggester(
        schemas,
        scan_notes(root, schemas),
        scan_plans(root, schemas),
        scan_core_documents(root),
        scan_journals(root, schemas),
        planned_journals,
    )
