"""文書とつながり（spec/11_links.md §2.2、§3）。

Core の文書の一覧と関係は Core の索引（coreindex）から読み、Core の文書のフロントマターを自分で解釈しない。
note、MS、PLAN、JOURNAL は lint と同じ読み方（notes、plans、journal）で読む。
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from bitz_sdd import links
from bitz_sdd.coredocs import read_core_text
from bitz_sdd.coreindex import IndexDocument
from bitz_sdd.diagnostics import Collector
from bitz_sdd.journal import scan_journals
from bitz_sdd.msplan_rules import exit_references
from bitz_sdd.notes import scan_notes
from bitz_sdd.plans import MS, PLAN, scan_plans
from bitz_sdd.records import RecordInvalid, RecordMissing, open_regular
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body, Link

JOURNAL_KIND = "journal"  # links-result の kind の値（JOURNAL の文書）
DECISION_PREFIX = "ADR"
TASK_PREFIX = "TASK"
NOTE_PREFIX = "NOTE"
STATEMENT_SEPARATOR = ":"  # 規範文の ID（REQ-001:AC-01）の区切り


@dataclass
class Doc:
    """つながりに使う文書（§2.2）。"""

    id: str  # JOURNAL では対象の TASK の ID
    kind: str
    path: str
    title: str | None  # 値を使えなければ None
    relations: list[tuple[str, str]]  # 型のある関係の（relation、値）。同じ組は1つにまとめ、現れた順
    body: Body | None = None  # 読めた本文
    core: IndexDocument | None = None  # Core の文書なら索引の項目
    _mentions: dict[str, list[int]] | None = field(default=None, repr=False)

    @property
    def journal(self) -> bool:
        return self.kind == JOURNAL_KIND


def id_prefix(document_id: str) -> str:
    return document_id.split("-", 1)[0]


def kind_of(schemas: Schemas, document_id: str) -> str:
    """ID の接頭辞で決める種類（§5）。"""
    return schemas.kind_by_prefix[id_prefix(document_id)]


def target_id(schemas: Schemas, value: str) -> str | None:
    """関係の値の示す ID（規範文の ID なら `:` の前）。ID の形でなければ None。"""
    candidate = value.split(STATEMENT_SEPARATOR, 1)[0]
    return candidate if schemas.document_id_re.fullmatch(candidate) else None


def _unique(pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    result: list[tuple[str, str]] = []
    for pair in pairs:
        if pair not in seen:
            seen.add(pair)
            result.append(pair)
    return result


def core_relations(schemas: Schemas, item: IndexDocument) -> list[tuple[str, str]]:
    """Core の文書の宣言する関係（§3.1。Core の語彙、ADR の x-derived-from、TASK の x-plan）。"""
    pairs = [(kind, value) for kind, value in item.relations if kind in schemas.core_relations]
    prefix = id_prefix(item.id)
    if prefix == DECISION_PREFIX and schemas.derived_from_relation in item.extensions:
        value = item.extensions[schemas.derived_from_relation]
        if not any(True for _ in schemas.note_id_array_validator.iter_errors(value)):
            pairs += [(schemas.derived_from_relation, element) for element in value]
    if prefix == TASK_PREFIX and schemas.plan_relation in item.extensions:
        value = item.extensions[schemas.plan_relation]
        if not any(True for _ in schemas.x_plan_validator.iter_errors(value)):
            pairs.append((schemas.plan_relation, value))
    return _unique(pairs)


@dataclass
class Collection:
    """ワークスペースの文書（§2.2）。"""

    schemas: Schemas
    root: Path
    documents: list[Doc]  # JOURNAL を含む
    by_id: dict[str, list[Doc]]  # ID → JOURNAL でない文書
    by_path: dict[str, Doc]  # パス → JOURNAL でない文書

    def single(self, document_id: str) -> Doc | None:
        """その ID の JOURNAL でない文書がちょうど1つなら、その文書。"""
        found = self.by_id.get(document_id, [])
        return found[0] if len(found) == 1 else None

    def path_of(self, document_id: str) -> str | None:
        found = self.single(document_id)
        return found.path if found is not None else None

    def title_of(self, document_id: str) -> str | None:
        found = self.single(document_id)
        return found.title if found is not None else None

    # 本文のリンクと言及

    def body_links(self, document: Doc) -> Iterator[tuple[Link, links.Resolution]]:
        """§3.2 のリンク（画像でなく、インラインのコードの中でなく、数えない参照先を除いたもの）。"""
        if document.body is None:
            return
        directory = links.directory_of(document.path)
        for link in document.body.links():
            if link.image:
                continue
            resolution = links.resolve(self.schemas, directory, link.target)
            if resolution.kind != links.POSITION or not resolution.parts or resolution.path == document.path:
                continue
            yield link, resolution

    def mentions(self, document: Doc) -> dict[str, list[int]]:
        """§3.3 の言及（ID → 昇順の行番号）。自分の ID への言及は数えない。"""
        if document._mentions is not None:
            return document._mentions
        found: dict[str, list[int]] = {}
        body = document.body
        if body is not None:
            schemas = self.schemas
            for index, line in enumerate(body.lines):
                if body.in_code[index]:
                    continue
                spans: list[tuple[int, int]] | None = None
                for match in schemas.mention_re.finditer(line):
                    mentioned = match.group(0)
                    if mentioned == document.id:
                        continue
                    if spans is None:
                        spans = [found_link.span() for found_link in schemas.link_re.finditer(line)]
                    if any(match.start() < end and start < match.end() for start, end in spans):
                        continue
                    lines = found.setdefault(mentioned, [])
                    number = body.line_number(index)
                    if not lines or lines[-1] != number:
                        lines.append(number)
        document._mentions = found
        return found


def _core_body(schemas: Schemas, root: Path, document: Doc, collector: Collector) -> Body | None:
    """Core の文書の本文を 01_共通契約 §4.3 の読み方で読む。読めないか、id と status が索引と違えば EXT-INPUT-CHANGED（§2.2）。"""
    item = document.core
    assert item is not None
    parts = tuple(item.path.split("/"))
    read = None
    if all(part not in ("", ".", "..") for part in parts):
        try:
            with open_regular(root, parts) as stream:
                read = read_core_text(stream.read())
        except (RecordMissing, RecordInvalid, OSError):
            read = None
    if read is None or read.frontmatter.get("id") != item.id or read.frontmatter.get("status") != item.status:
        collector.add(
            "EXT-INPUT-CHANGED", document.path, "Core の索引を読んだ後に文書が変わったか読めないので、この文書の本文を使わない"
        )
        return None
    return read.body(schemas)


def collect(
    schemas: Schemas,
    root: Path,
    core_documents: list[IndexDocument],
    collector: Collector,
    *,
    bodies: bool,
) -> Collection:
    """文書を集める（§2.2）。bodies が偽なら（graph）、本文と JOURNAL を読まない（型のある関係だけを使うため）。"""
    documents: list[Doc] = []
    for item in core_documents:
        document = Doc(item.id, kind_of(schemas, item.id), item.path, item.title or None, core_relations(schemas, item), core=item)
        if bodies:
            document.body = _core_body(schemas, root, document, collector)
        documents.append(document)

    notes = scan_notes(root, schemas)
    note_kind = schemas.kind_by_prefix[NOTE_PREFIX]
    for note in notes.notes:
        relations: list[tuple[str, str]] = []
        title = None
        if note.usable:
            title = note.frontmatter["title"]
            relations = _unique([(name, value) for name in schemas.note_relations for value in note.relation(name)])
        body = note.document.body(schemas) if note.document is not None and bodies else None
        documents.append(Doc(note.id, note_kind, note.path, title, relations, body))

    plans = scan_plans(root, schemas)
    for plan_document in plans.documents:
        kind = schemas.kind_by_prefix[plan_document.kind]
        relations = []
        title = None
        if plan_document.usable:
            title = plan_document.frontmatter["title"]
            names = schemas.milestone_relations if plan_document.kind == MS else schemas.plan_relations
            pairs = [(name, value) for name in names for value in plan_document.relation(name)]
            if plan_document.kind == PLAN:
                pairs += [(schemas.exit_relation, value) for value in exit_references(plan_document)]
            relations = _unique(pairs)
        body = plan_document.body(schemas) if plan_document.readable and bodies else None
        documents.append(Doc(plan_document.id, kind, plan_document.path, title, relations, body))

    if bodies:
        for journal in scan_journals(root, schemas).journals:
            body = journal.content.body if journal.content is not None else None
            relations = [(schemas.journal_relation, journal.task_id)]
            documents.append(Doc(journal.task_id, JOURNAL_KIND, journal.path, None, relations, body))

    by_id: dict[str, list[Doc]] = {}
    by_path: dict[str, Doc] = {}
    for document in documents:
        if document.journal:
            continue
        by_id.setdefault(document.id, []).append(document)
        by_path[document.path] = document
    return Collection(schemas, root, documents, by_id, by_path)
