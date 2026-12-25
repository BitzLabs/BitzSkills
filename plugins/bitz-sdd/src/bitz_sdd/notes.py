"""note の置き場と探索、読み込み、フロントマターの検証（spec/02_note.md §2〜§4）。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd import yamlstrict
from bitz_sdd.diagnostics import Diagnostic
from bitz_sdd.listing import is_real_directory, list_directory
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body, Document, read_document

NOTES_RELATIVE = ".spec/notes"
X_DIAGNOSTIC = "x-diagnostic"
DEFAULT_SCHEMA_CODE = "NOTE-SCHEMA"


@dataclass
class NoteFile:
    name: str
    path: str  # ワークスペースのルートからの相対パス
    id: str  # ファイル名から決めた note の ID
    document: Document | None = None  # 読めた note だけ
    schema_codes: list[str] = field(default_factory=list)  # スキーマの違反の診断コード（並びは決定的）
    schema_messages: dict[str, str] = field(default_factory=dict)

    @property
    def readable(self) -> bool:
        return self.document is not None

    @property
    def usable(self) -> bool:
        """値を使える note（読めた note で、NOTE-SCHEMA になるスキーマの違反がない。02 §1）。"""
        return self.document is not None and DEFAULT_SCHEMA_CODE not in self.schema_codes

    @property
    def frontmatter(self) -> dict[str, Any]:
        assert self.document is not None
        return self.document.frontmatter

    def relation(self, name: str) -> list[str]:
        relations = self.frontmatter.get("relations")
        if not isinstance(relations, dict):
            return []
        values = relations.get(name)
        return [v for v in values if isinstance(v, str)] if isinstance(values, list) else []


@dataclass
class AttachmentDir:
    name: str
    path: str
    id: str


@dataclass
class NotesScan:
    notes: list[NoteFile]
    attachments: list[AttachmentDir]
    unknown: list[str]  # NOTE-FILE-UNKNOWN のパス
    diagnostics: list[Diagnostic]  # 読み込みの段の診断（EXT-DOC-TOO-LARGE、EXT-YAML-INVALID）

    def ids(self) -> set[str]:
        return {note.id for note in self.notes}

    def by_id(self) -> dict[str, list[NoteFile]]:
        result: dict[str, list[NoteFile]] = {}
        for note in self.notes:
            result.setdefault(note.id, []).append(note)
        return result


def note_id_of(schemas: Schemas, name: str) -> str:
    match = schemas.note_id_prefix_re.match(name)
    assert match is not None, name
    return match.group(0)


class NoteReadError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def read_note_bytes(schemas: Schemas, data: bytes) -> Document:
    """note ファイルの内容を §3 の段で読む。止まった段の診断コードを NoteReadError で返す。"""
    if len(data) > schemas.document_max_bytes:
        raise NoteReadError("EXT-DOC-TOO-LARGE", f"note が上限の {schemas.document_max_bytes} バイトを超えている")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise NoteReadError("EXT-YAML-INVALID", f"UTF-8 として読めない: {error}") from error
    try:
        document = read_document(text)
    except yamlstrict.YamlInvalid as error:
        raise NoteReadError("EXT-YAML-INVALID", f"フロントマターを読めない: {error}") from error
    if document.frontmatter_bytes > schemas.frontmatter_max_bytes:
        raise NoteReadError(
            "EXT-DOC-TOO-LARGE",
            f"フロントマターが上限の {schemas.frontmatter_max_bytes} バイトを超えている（{document.frontmatter_bytes} バイト）",
        )
    return document


def classify_violations(validator: Any, instance: Any, default_code: str) -> dict[str, str]:
    """スキーマの違反を診断コードへ分ける（02 §4.1）。違反を出したキーワードを直接持つサブスキーマの x-diagnostic による。"""
    result: dict[str, str] = {}
    errors = sorted(
        validator.iter_errors(instance),
        key=lambda e: ([str(p) for p in e.absolute_path], [str(p) for p in e.absolute_schema_path], e.message),
    )
    for error in errors:
        subschema = error.schema if isinstance(error.schema, dict) else {}
        code = subschema.get(X_DIAGNOSTIC, default_code)
        if code not in result:
            where = "/".join(str(part) for part in error.absolute_path) or "(トップレベル)"
            result[code] = f"フロントマターがスキーマに合わない: {where}: {error.message}"
    return result


def schema_violations(schemas: Schemas, frontmatter: dict[str, Any]) -> dict[str, str]:
    return classify_violations(schemas.note_validator, frontmatter, DEFAULT_SCHEMA_CODE)


def h1_problems(body: Body, frontmatter: dict[str, Any], file_id: str) -> list[str]:
    """H1 とファイル名との ID の一致（02 §5.1）。値を使える文書（id と title が文字列）に当てる。"""
    problems: list[str] = []
    expected = f"# {frontmatter['id']} {frontmatter['title']}"
    if body.first_nonblank() != expected:
        problems.append(f"本文の最初の行が H1 の「{expected}」でない")
    if sum(1 for heading in body.headings if heading.level == 1) >= 2:
        problems.append("コードブロックの外に水準1の見出しが2つ以上ある")
    if frontmatter["id"] != file_id:
        problems.append(f"フロントマターの id がファイル名の ID {file_id} と異なる")
    return problems


def scan_notes(root: Path, schemas: Schemas) -> NotesScan:
    """`.spec/notes/` の直下を名前のコードポイントの順に調べて分け、note ファイルを読む（02 §2、§3）。"""
    scan = NotesScan(notes=[], attachments=[], unknown=[], diagnostics=[])
    directory = root / ".spec" / "notes"
    if not is_real_directory(directory):
        return scan
    for entry in list_directory(directory):
        name = entry.name
        path = f"{NOTES_RELATIVE}/{name}"
        if entry.is_file and schemas.note_file_re.fullmatch(name):
            note = NoteFile(name=name, path=path, id=note_id_of(schemas, name))
            scan.notes.append(note)
            _load_note(schemas, entry.path, entry.info.st_size, note, scan)
        elif entry.is_directory and schemas.attachment_dir_re.fullmatch(name):
            scan.attachments.append(AttachmentDir(name=name, path=path, id=name))
        else:
            scan.unknown.append(path)
    return scan


def _load_note(schemas: Schemas, file: Path, size: int, note: NoteFile, scan: NotesScan) -> None:
    if size > schemas.document_max_bytes:
        scan.diagnostics.append(
            Diagnostic("EXT-DOC-TOO-LARGE", note.path, None, f"note が上限の {schemas.document_max_bytes} バイトを超えている")
        )
        return
    try:
        data = file.read_bytes()
    except OSError as error:
        scan.diagnostics.append(Diagnostic("EXT-YAML-INVALID", note.path, None, f"note を読めない: {error}"))
        return
    try:
        document = read_note_bytes(schemas, data)
    except NoteReadError as error:
        scan.diagnostics.append(Diagnostic(error.code, note.path, None, error.message))
        return
    note.document = document
    violations = schema_violations(schemas, document.frontmatter)
    note.schema_codes = sorted(violations)
    note.schema_messages = violations


def scan_notes_from_bytes(contents: Mapping[str, bytes], schemas: Schemas) -> NotesScan:
    """ファイル名 → バイト列の写像から note を読む（基準版スナップショット用）。"""
    scan = NotesScan(notes=[], attachments=[], unknown=[], diagnostics=[])
    for name, data in sorted(contents.items()):
        path = f"{NOTES_RELATIVE}/{name}"
        note = NoteFile(name=name, path=path, id=note_id_of(schemas, name))
        scan.notes.append(note)
        try:
            document = read_note_bytes(schemas, data)
        except NoteReadError as error:
            scan.diagnostics.append(Diagnostic(error.code, note.path, None, error.message))
            continue
        note.document = document
        violations = schema_violations(schemas, document.frontmatter)
        note.schema_codes = sorted(violations)
        note.schema_messages = violations
    return scan


def usable_status(schemas: Schemas, document: Document) -> str | None:
    """基準版の note の status（スキーマの語彙に合う場合だけ）。"""
    status = document.frontmatter.get("status")
    if isinstance(status, str) and status in schemas.note_statuses:
        return status
    return None
