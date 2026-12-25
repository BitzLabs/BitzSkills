"""JOURNAL の置き場と探索、読み込み、記録への分け方、項目（spec/04_journal.md §2〜§4）。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from bitz_sdd import timepoint
from bitz_sdd.coredocs import read_core_text
from bitz_sdd.diagnostics import Diagnostic
from bitz_sdd.listing import is_real_directory, list_directory, lstat_or_none
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import BOM, Body, Heading, normalize_newlines, split_lines

RECORD_LEVEL = 2  # 記録は水準2の見出しで分ける（04 §4.1）
H1_LEVEL = 1


class JournalReadError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Record:
    heading: Heading  # 見出し（index は全体の行の添字）
    end: int  # 記録の終わりの次の行の添字
    text: str  # 記録の文字列（04 §4.1。末尾の空行を除く）
    timepoint: int | None  # 見出しの名前が日時の形に合えば時点
    items: dict[str, str]  # 項目の名前 → 最初の項目の行の値（空でないものだけ）
    status_lines: int  # 状態の項目の行の数

    @property
    def name(self) -> str:
        return self.heading.name

    def line_number(self) -> int:
        return self.heading.index + 1


@dataclass
class JournalText:
    """読めた JOURNAL（§3）の、行と記録。"""

    text: str
    lines: list[str]
    body: Body
    records: list[Record]
    preamble_end: int  # 前書きの終わりの次の行の添字


@dataclass
class JournalFile:
    name: str
    path: str
    task_id: str
    content: JournalText | None = None

    @property
    def readable(self) -> bool:
        return self.content is not None


@dataclass
class JournalScan:
    journals: list[JournalFile] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def by_name(self) -> dict[str, JournalFile]:
        return {journal.name: journal for journal in self.journals}


def task_id_of(name: str) -> str:
    """JOURNAL ファイルの名前の `.md` の前（04 §2）。"""
    return name[: -len(".md")]


def read_journal_bytes(schemas: Schemas, data: bytes) -> JournalText:
    """§3 の段で読み、記録に分ける。止まった段の診断コードを JournalReadError で返す。"""
    if len(data) > schemas.journal_max_bytes:
        raise JournalReadError("EXT-DOC-TOO-LARGE", f"JOURNAL が上限の {schemas.journal_max_bytes} バイトを超えている")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise JournalReadError("EXT-YAML-INVALID", f"UTF-8 として読めない: {error}") from error
    if text.startswith(BOM):
        raise JournalReadError("EXT-YAML-INVALID", "先頭に BOM がある")
    return parse_journal(schemas, normalize_newlines(text))


def _item_values(schemas: Schemas, body: Body, start: int, end: int) -> tuple[dict[str, str], int]:
    """記録の本文（start から end の前まで）の項目の値（04 §4.4）。"""
    values: dict[str, str] = {}
    seen: set[str] = set()
    status_lines = 0
    lines = body.lines
    index = start
    while index < end:
        match = None if body.in_code[index] else schemas.journal_item_re.search(lines[index])
        if match is None:
            index += 1
            continue
        name = match.group(1)
        parts = [match.group(2)]
        following = index + 1
        while following < end:
            line = lines[following]
            if not body.in_code[following] and schemas.journal_item_re.search(line):
                break
            if body.is_blank(line) or line.startswith((" ", "\t")):
                parts.append(line)
                following += 1
                continue
            break
        if name == schemas.journal_status_item:
            status_lines += 1
        if name not in seen:
            seen.add(name)
            value = "\n".join(parts).strip()
            if value:
                values[name] = value
        index = following
    return values, status_lines


def parse_journal(schemas: Schemas, normalized: str) -> JournalText:
    lines = split_lines(normalized)
    body = Body(schemas, lines, 1)
    starts = [heading for heading in body.headings if heading.level == RECORD_LEVEL]
    records: list[Record] = []
    for position, heading in enumerate(starts):
        end = starts[position + 1].index if position + 1 < len(starts) else len(lines)
        last = end
        while last > heading.index + 1 and body.is_blank(lines[last - 1]):
            last -= 1
        items, status_lines = _item_values(schemas, body, heading.index + 1, end)
        records.append(
            Record(
                heading=heading,
                end=end,
                text="\n".join(lines[heading.index : last]),
                timepoint=timepoint.parse(schemas, heading.name),
                items=items,
                status_lines=status_lines,
            )
        )
    preamble_end = starts[0].index if starts else len(lines)
    return JournalText(text=normalized, lines=lines, body=body, records=records, preamble_end=preamble_end)


def scan_journals(root: Path, schemas: Schemas) -> JournalScan:
    """`.spec/journal/` の直下を名前のコードポイントの順に調べ、JOURNAL ファイルを読む（04 §2、§3）。"""
    scan = JournalScan()
    directory = root.joinpath(*schemas.journal_dir.split("/"))
    if lstat_or_none(directory) is None:
        return scan
    if not is_real_directory(directory):
        scan.unknown.append(schemas.journal_dir)
        return scan
    for entry in list_directory(directory):
        path = f"{schemas.journal_dir}/{entry.name}"
        if not (entry.is_file and schemas.journal_file_re.fullmatch(entry.name)):
            scan.unknown.append(path)
            continue
        journal = JournalFile(name=entry.name, path=path, task_id=task_id_of(entry.name))
        scan.journals.append(journal)
        if entry.info.st_size > schemas.journal_max_bytes:
            scan.diagnostics.append(
                Diagnostic("EXT-DOC-TOO-LARGE", path, None, f"JOURNAL が上限の {schemas.journal_max_bytes} バイトを超えている")
            )
            continue
        try:
            data = entry.path.read_bytes()
            journal.content = read_journal_bytes(schemas, data)
        except OSError as error:
            scan.diagnostics.append(Diagnostic("EXT-YAML-INVALID", path, None, f"JOURNAL を読めない: {error}"))
        except JournalReadError as error:
            scan.diagnostics.append(Diagnostic(error.code, path, None, error.message))
    return scan


def scan_journals_from_bytes(contents: Mapping[str, bytes], schemas: Schemas) -> JournalScan:
    """ファイル名 → バイト列の写像から JOURNAL を読む（基準版スナップショット用）。"""
    scan = JournalScan()
    for name, data in sorted(contents.items()):
        path = f"{schemas.journal_dir}/{name}"
        journal = JournalFile(name=name, path=path, task_id=task_id_of(name))
        scan.journals.append(journal)
        try:
            journal.content = read_journal_bytes(schemas, data)
        except JournalReadError as error:
            scan.diagnostics.append(Diagnostic(error.code, path, None, error.message))
    return scan


def format_problems(schemas: Schemas, journal: JournalFile) -> list[tuple[int | None, str]]:
    """JOURNAL-FORMAT の行と理由（04 §4.2）。"""
    content = journal.content
    assert content is not None
    body = content.body
    problems: list[tuple[int | None, str]] = []
    expected = f"# {journal.task_id}{schemas.journal_h1_suffix}"
    preamble = [index for index in range(content.preamble_end) if not body.is_blank(content.lines[index])]
    if not preamble:
        problems.append((None, f"前書きに H1 の「{expected}」がない"))
    else:
        if content.lines[preamble[0]] != expected:
            problems.append((preamble[0] + 1, f"前書きの最初の行が H1 の「{expected}」でない"))
        if len(preamble) > 1:
            problems.append((preamble[1] + 1, "前書きに H1 のほかの行がある"))
    first_level_one = [heading for heading in body.headings if heading.level == H1_LEVEL]
    for heading in first_level_one[1:]:
        problems.append((heading.index + 1, "水準1の見出しが2つ以上ある"))
    for record in content.records:
        if record.timepoint is None:
            problems.append((record.line_number(), f"記録の見出しが日時の形でない: {record.name}"))
    return problems


def entry_problem(schemas: Schemas, record: Record) -> str | None:
    """JOURNAL-ENTRY の理由（04 §4.4、§4.5）。違反がなければ None。"""
    if record.status_lines >= 2:
        return "記録に状態の項目の行が2つ以上ある"
    if any(True for _ in schemas.journal_entry_validator.iter_errors(record.items)):
        return "記録の項目がスキーマに合わない（状態、必須の項目）"
    return None


def out_of_order(records: list[Record]) -> list[Record]:
    """JOURNAL-ORDER に当たる記録（04 §5）。日時の形に合わない記録は飛ばす。"""
    found: list[Record] = []
    previous: int | None = None
    for record in records:
        if record.timepoint is None:
            continue
        if previous is not None and record.timepoint < previous:
            found.append(record)
        previous = record.timepoint
    return found


ORDER_MESSAGE = "記録の日時が直前の記録より前である"


def closed_task_ids(schemas: Schemas, tasks: Iterable[bytes]) -> set[str]:
    """基準版の TASK の文書の内容のうち、状態が完了か取りやめのものの `id`（04 §6、§6.2）。"""
    closed: set[str] = set()
    for data in tasks:
        document = read_core_text(data)
        if document is None:
            continue
        identifier = document.frontmatter.get("id")
        status = document.frontmatter.get("status")
        if isinstance(identifier, str) and isinstance(status, str) and status in schemas.closed_task_statuses:
            closed.add(identifier)
    return closed
