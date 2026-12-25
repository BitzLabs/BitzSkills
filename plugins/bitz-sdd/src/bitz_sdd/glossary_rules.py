"""用語集 spec（`.spec/glossary/*.yaml`）の読み込みと lint 規則（spec/12_glossary.md）。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd import coreindex, yamlstrict
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.diagnostics import Collector, Diagnostic
from bitz_sdd.lint_diff import forbid_struct_key
from bitz_sdd.listing import is_real_directory, list_directory
from bitz_sdd.notes import NotesScan
from bitz_sdd.plans import PlansScan
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import BOM, Body, inline_code_spans, normalize_newlines

SUPERSEDES_RELATION = "supersedes"


@dataclass(frozen=True)
class GlossaryTerm:
    """値を使える用語集ファイルの1用語。"""

    id: str
    ja: str
    defined_by: tuple[str, ...]
    forbid: tuple[str, ...]
    related: tuple[str, ...]
    en: str | None = None
    identifiers: tuple[str, ...] = ()
    definition: str = ""
    notes: str | None = None


@dataclass(frozen=True)
class GlossaryFile:
    """スキーマ検証を通った、値を使える用語集ファイル。"""

    name: str
    path: str
    terms: tuple[GlossaryTerm, ...]
    domain: str = ""
    order: int | None = None


@dataclass
class GlossaryScan:
    files: list[GlossaryFile] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)


def _prefix(document_id: str) -> str:
    return document_id.split("-", 1)[0]


def _load_glossary_bytes(
    schemas: Schemas,
    name: str,
    path: str,
    data: bytes,
) -> tuple[GlossaryFile | None, Diagnostic | None]:
    if len(data) > schemas.glossary_max_bytes:
        return None, Diagnostic(
            "GLOSSARY-SCHEMA",
            path,
            None,
            f"用語集ファイルが上限の {schemas.glossary_max_bytes} バイトを超えている（{len(data)} バイト）",
        )
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, Diagnostic("GLOSSARY-SCHEMA", path, None, "用語集ファイルを UTF-8 として読めない")
    if text.startswith(BOM):
        return None, Diagnostic("GLOSSARY-SCHEMA", path, None, "用語集ファイルの先頭に BOM がある")
    normalized = normalize_newlines(text)
    try:
        value = yamlstrict.load_mapping(normalized)
    except yamlstrict.YamlInvalid as error:
        return None, Diagnostic("GLOSSARY-SCHEMA", path, None, f"用語集ファイルを YAML として読めない: {error}")
    errors = sorted(
        schemas.glossary_validator.iter_errors(value),
        key=lambda e: ([str(part) for part in e.absolute_path], e.message),
    )
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "(トップレベル)"
        return None, Diagnostic("GLOSSARY-SCHEMA", path, None, f"用語集ファイルがスキーマに合わない: {where}: {first.message}")
    terms: list[GlossaryTerm] = []
    for item in value["terms"]:
        terms.append(
            GlossaryTerm(
                id=item["id"],
                ja=item["ja"],
                defined_by=tuple(item.get("definedBy", ())),
                forbid=tuple(item.get("forbid", ())),
                related=tuple(item.get("related", ())),
                en=item.get("en"),
                identifiers=tuple(item.get("identifiers", ())),
                definition=item["definition"],
                notes=item.get("notes"),
            )
        )
    raw_order = value.get("order")
    order = int(raw_order) if isinstance(raw_order, str) else None
    return GlossaryFile(name=name, path=path, terms=tuple(terms), domain=value["domain"], order=order), None


def _load_glossary_file(schemas: Schemas, file: Path, path: str, size: int) -> tuple[GlossaryFile | None, Diagnostic | None]:
    if size > schemas.glossary_max_bytes:
        return None, Diagnostic(
            "GLOSSARY-SCHEMA",
            path,
            None,
            f"用語集ファイルが上限の {schemas.glossary_max_bytes} バイトを超えている（{size} バイト）",
        )
    try:
        data = file.read_bytes()
    except OSError as error:
        return None, Diagnostic("GLOSSARY-SCHEMA", path, None, f"用語集ファイルを読めない: {error}")
    return _load_glossary_bytes(schemas, file.name, path, data)


def scan_glossary_from_bytes(contents: Mapping[str, bytes], schemas: Schemas) -> GlossaryScan:
    """ファイル名 → バイト列の写像から用語集ファイルを読む（基準版スナップショット用）。"""
    scan = GlossaryScan()
    for name, data in sorted(contents.items()):
        path = f"{schemas.glossary_dir}/{name}"
        loaded, diagnostic = _load_glossary_bytes(schemas, name, path, data)
        if diagnostic is not None:
            scan.diagnostics.append(diagnostic)
        elif loaded is not None:
            scan.files.append(loaded)
    return scan


def scan_glossary(root: Path, schemas: Schemas) -> GlossaryScan:
    """用語集ディレクトリ直下を名前のコードポイント順に分類し、用語集ファイルを読む（12_glossary §1、§2）。"""
    scan = GlossaryScan()
    directory = root.joinpath(*schemas.glossary_dir.split("/"))
    if not is_real_directory(directory):
        return scan
    for entry in list_directory(directory):
        path = f"{schemas.glossary_dir}/{entry.name}"
        if not (entry.is_file and schemas.glossary_file_re.fullmatch(entry.name)):
            scan.unknown.append(path)
            continue
        loaded, diagnostic = _load_glossary_file(schemas, entry.path, path, entry.info.st_size)
        if diagnostic is not None:
            scan.diagnostics.append(diagnostic)
        elif loaded is not None:
            scan.files.append(loaded)
    return scan


def superseded_ids(
    active_by_prefix: dict[str, str],
    documents: list[coreindex.IndexDocument],
) -> set[str]:
    """同種別の適用可能な別文書から supersedes で参照されている文書 ID の集合（12_glossary §4.2、13_doc_build §4.1）。"""
    superseded: set[str] = set()
    for document in documents:
        prefix = _prefix(document.id)
        if active_by_prefix.get(prefix) != document.status:
            continue
        for rel_type, target in document.relations:
            if rel_type == SUPERSEDES_RELATION and target != document.id and _prefix(target) == prefix:
                superseded.add(target)
    return superseded


def superseded_ids_from_core_documents(
    active_by_prefix: dict[str, str],
    documents: list[CoreDocument],
) -> set[str]:
    """Core 文書フロントマターの status と relations.supersedes から置換済み ID 集合を算出する（15_lint_diff.md §4）。"""
    superseded: set[str] = set()
    for document in documents:
        if document.id is None or document.status is None:
            continue
        prefix = _prefix(document.id)
        if active_by_prefix.get(prefix) != document.status:
            continue
        relations = document.frontmatter.get("relations")
        if not isinstance(relations, dict):
            continue
        targets = relations.get(SUPERSEDES_RELATION)
        if not isinstance(targets, list):
            continue
        for target in targets:
            if isinstance(target, str) and target != document.id and _prefix(target) == prefix:
                superseded.add(target)
    return superseded


def _merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not spans:
        return []
    ordered = sorted(spans)
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            if end > prev_end:
                merged[-1] = (prev_start, end)
        else:
            merged.append((start, end))
    return merged


def _unmasked_fragments(line: str, excluded: list[tuple[int, int]]) -> list[str]:
    if not excluded:
        return [line]
    fragments: list[str] = []
    cursor = 0
    for start, end in _merge_spans(excluded):
        if cursor < start:
            fragments.append(line[cursor:start])
        if end > cursor:
            cursor = end
    if cursor < len(line):
        fragments.append(line[cursor:])
    return fragments


def _link_url_spans(schemas: Schemas, line: str, code_spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """リンク・画像の参照先括弧 `(...)` の範囲（12_glossary §6.2 の4）。"""
    spans: list[tuple[int, int]] = []
    for match in schemas.link_re.finditer(line):
        start = match.start()
        if any(span_start <= start < span_end for span_start, span_end in code_spans):
            continue
        spans.append((match.start(1) - 1, match.end()))
    return spans


def _defined_by_paren_spans(schemas: Schemas, line: str, term_ja: str) -> list[tuple[int, int]]:
    """定義元文書での `<T.ja>` 直後の英語初出括弧の範囲（12_glossary §6.2 の5）。"""
    spans: list[tuple[int, int]] = []
    search_from = 0
    while True:
        pos = line.find(term_ja, search_from)
        if pos == -1:
            break
        match = schemas.glossary_defined_by_paren_re.match(line, pos + len(term_ja))
        if match is not None:
            spans.append((match.start(), match.end()))
        search_from = pos + 1
    return spans


class GlossaryRules:
    """用語集 spec の lint 規則（spec/12_glossary.md）。"""

    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        argv: list[str],
        collector: Collector,
        notes_scan: NotesScan,
        plans_scan: PlansScan,
        core_documents: list[CoreDocument] | None,
        get_index: Callable[[], coreindex.CoreIndex] | None = None,
    ):
        self.schemas = schemas
        self.root = root
        self.argv = argv
        self.collector = collector
        self.notes_scan = notes_scan
        self.plans_scan = plans_scan
        self.core_documents = core_documents
        self._get_index = get_index
        self.forbid_keys: dict[tuple[str, int], tuple[str, str]] = {}

    def run(self) -> None:
        scan = scan_glossary(self.root, self.schemas)
        for path in scan.unknown:
            self.collector.add("GLOSSARY-FILE-UNKNOWN", path, f"{self.schemas.glossary_dir}/ 直下の、用語集ファイルでないエントリ")
        self.collector.extend(scan.diagnostics)
        if not scan.files:
            return
        self._duplicates(scan.files)
        self._related(scan.files)
        superseded: set[str] = set()
        if self.core_documents is not None:
            index = self._get_index() if self._get_index is not None else coreindex.read_index(self.schemas, self.argv, self.root)
            if index.state == coreindex.UNAVAILABLE:
                self.collector.add("EXT-CORE-INDEX-UNAVAILABLE", None, index.reason)
            elif index.state == coreindex.FAILED:
                self.collector.add("EXT-CORE-INDEX-FAILED", None, index.reason)
            else:
                superseded = superseded_ids(self.schemas.glossary_defined_by_active_successor_status, index.documents)
                self._defined_by(scan.files, index.documents, superseded)
        self._forbid(scan.files, superseded)

    def run_content_warnings(self, files: list[GlossaryFile]) -> None:
        """基準版スナップショット向けに文書内容系の用語集警告 3 種だけを実行する（bitz index を使わない。15_lint_diff.md §4）。"""
        if not files:
            return
        self._related(files)
        superseded: set[str] = set()
        if self.core_documents is not None:
            superseded = superseded_ids_from_core_documents(
                self.schemas.glossary_defined_by_active_successor_status,
                self.core_documents,
            )
            self._defined_by_superseded_from_core_documents(files, self.core_documents, superseded)
        self._forbid(files, superseded)

    def _defined_by_superseded_from_core_documents(
        self,
        files: list[GlossaryFile],
        documents: list[CoreDocument],
        superseded: set[str],
    ) -> None:
        by_id: dict[str, list[CoreDocument]] = {}
        for document in documents:
            if document.id is not None:
                by_id.setdefault(document.id, []).append(document)
        excluded = set(self.schemas.glossary_defined_by_excluded_statuses)
        for glossary_file in files:
            for term in glossary_file.terms:
                for doc_id in term.defined_by:
                    targets = by_id.get(doc_id, [])
                    if targets and (any(target.status in excluded for target in targets) or doc_id in superseded):
                        self.collector.add(
                            "GLOSSARY-DEFINED-BY-SUPERSEDED",
                            glossary_file.path,
                            f"用語 {term.id} の definedBy が指す文書 {doc_id} は置換済みまたは却下されている",
                        )

    def _duplicates(self, files: list[GlossaryFile]) -> None:
        by_id: dict[str, list[str]] = {}
        by_ja: dict[str, list[str]] = {}
        for glossary_file in files:
            for term in glossary_file.terms:
                by_id.setdefault(term.id, []).append(glossary_file.path)
                by_ja.setdefault(term.ja, []).append(glossary_file.path)
        for term_id, paths in sorted(by_id.items()):
            if len(paths) >= 2:
                for path in sorted(set(paths)):
                    self.collector.add("GLOSSARY-ID-DUPLICATE", path, f"用語 ID {term_id} が重複している")
        for term_ja, paths in sorted(by_ja.items()):
            if len(paths) >= 2:
                for path in sorted(set(paths)):
                    self.collector.add("GLOSSARY-ID-DUPLICATE", path, f"用語の日本語名「{term_ja}」が重複している")

    def _defined_by(
        self,
        files: list[GlossaryFile],
        documents: list[coreindex.IndexDocument],
        superseded: set[str],
    ) -> None:
        by_id = {document.id: document for document in documents}
        excluded = set(self.schemas.glossary_defined_by_excluded_statuses)
        for glossary_file in files:
            for term in glossary_file.terms:
                for doc_id in term.defined_by:
                    target = by_id.get(doc_id)
                    if target is None:
                        self.collector.add(
                            "GLOSSARY-DEFINED-BY-MISSING",
                            glossary_file.path,
                            f"用語 {term.id} の definedBy が指す文書 {doc_id} が索引にない",
                        )
                    elif target.status in excluded or doc_id in superseded:
                        self.collector.add(
                            "GLOSSARY-DEFINED-BY-SUPERSEDED",
                            glossary_file.path,
                            f"用語 {term.id} の definedBy が指す文書 {doc_id} は置換済みまたは却下されている",
                        )

    def _related(self, files: list[GlossaryFile]) -> None:
        valid_ids = {term.id for glossary_file in files for term in glossary_file.terms}
        for glossary_file in files:
            for term in glossary_file.terms:
                for related_id in term.related:
                    if related_id not in valid_ids:
                        self.collector.add(
                            "GLOSSARY-RELATED-MISSING",
                            glossary_file.path,
                            f"用語 {term.id} の related が指す用語 {related_id} がない",
                        )

    def _forbid_targets(self, superseded: set[str]) -> list[tuple[str, str | None, Body]]:
        excluded = set(self.schemas.glossary_forbid_excluded_statuses)
        targets: list[tuple[str, str | None, Body]] = []
        if self.core_documents is not None:
            for document in self.core_documents:
                if document.status in excluded:
                    continue
                if document.id is not None and document.id in superseded:
                    continue
                targets.append((document.path, document.id, document.document.body(self.schemas)))
        for note in self.notes_scan.notes:
            if not note.readable:
                continue
            if note.usable and note.frontmatter.get("status") in excluded:
                continue
            assert note.document is not None
            targets.append((note.path, note.id, note.document.body(self.schemas)))
        for plan_doc in self.plans_scan.documents:
            if not plan_doc.readable:
                continue
            if plan_doc.usable and plan_doc.frontmatter.get("status") in excluded:
                continue
            targets.append((plan_doc.path, plan_doc.id, plan_doc.body(self.schemas)))
        return targets

    def _line_forbid_matches(
        self,
        line: str,
        doc_id: str | None,
        forbid_terms: list[GlossaryTerm],
    ) -> list[tuple[str, str]]:
        """1 行内で一致した (termId, matchedWord) の一覧を返す（12_glossary §6.2・15_lint_diff §5）。"""
        code_spans = inline_code_spans(line)
        link_spans = _link_url_spans(self.schemas, line, code_spans)
        base_excluded = code_spans + link_spans
        base_fragments: list[str] | None = None
        matches: list[tuple[str, str]] = []
        for term in forbid_terms:
            if doc_id is not None and doc_id in term.defined_by:
                paren_spans = _defined_by_paren_spans(self.schemas, line, term.ja)
                if paren_spans:
                    fragments = _unmasked_fragments(line, base_excluded + paren_spans)
                else:
                    if base_fragments is None:
                        base_fragments = _unmasked_fragments(line, base_excluded)
                    fragments = base_fragments
            else:
                if base_fragments is None:
                    base_fragments = _unmasked_fragments(line, base_excluded)
                fragments = base_fragments
            for word in term.forbid:
                if any(word in frag for frag in fragments):
                    matches.append((term.id, word))
        return matches

    def _forbid(self, files: list[GlossaryFile], superseded: set[str]) -> None:
        forbid_terms = [term for glossary_file in files for term in glossary_file.terms if term.forbid]
        if not forbid_terms:
            return
        ja_by_id: dict[str, str] = {}
        for term in forbid_terms:
            ja_by_id.setdefault(term.id, term.ja)
        for path, doc_id, body in self._forbid_targets(superseded):
            for index, line in enumerate(body.lines):
                if body.in_code[index]:
                    continue
                if self.schemas.glossary_quote_line_re.search(line):
                    continue
                matches = self._line_forbid_matches(line, doc_id, forbid_terms)
                if not matches:
                    continue
                key = forbid_struct_key(matches)
                matched, term_id = key[0], key[1]
                line_no = body.line_number(index)
                self.forbid_keys[(path, line_no)] = (matched, term_id)
                self.collector.add(
                    "GLOSSARY-FORBID-TERM",
                    path,
                    f"禁止語「{matched}」が含まれている（正式名: {ja_by_id[term_id]}、{term_id}）",
                    line_no,
                )
