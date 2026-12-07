"""第2段の lint の規則: JOURNAL（spec/04_journal.md §4〜§7）と spike（spec/05_spike.md §2）。"""

from __future__ import annotations

import os
import stat
from pathlib import Path

from bitz_sdd import journal as journal_module
from bitz_sdd import links
from bitz_sdd.basever import BaseSnapshot
from bitz_sdd.config import ExtensionConfig
from bitz_sdd.coredocs import TASKS, CoreDocument, read_core_text
from bitz_sdd.diagnostics import Collector
from bitz_sdd.journal import JournalReadError, JournalScan, JournalText, read_journal_bytes
from bitz_sdd.notes import NotesScan
from bitz_sdd.schemas import Schemas

SPIKE_FIELD = "spike"
SPIKE_RETAINED_FIELD = "spike_retained"


class JournalRules:
    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        collector: Collector,
        config: ExtensionConfig,
        scan: JournalScan,
        core_documents: list[CoreDocument] | None,
        snapshot: BaseSnapshot | None,
    ):
        self.schemas = schemas
        self.root = root
        self.collector = collector
        self.config = config
        self.scan = scan
        self.core_documents = core_documents
        self.snapshot = snapshot
        self._base_journals: dict[str, JournalText] | None = None

    def add(self, code: str, path: str | None, message: str, line: int | None = None) -> None:
        self.collector.add(code, path, message, line)

    def run(self) -> None:
        for path in self.scan.unknown:
            self.add("JOURNAL-FILE-UNKNOWN", path, f"{self.schemas.journal_dir}/ の直下の、JOURNAL ファイルでないエントリ")
        self.collector.extend(self.scan.diagnostics)
        if self.core_documents is not None:
            self.tasks_exist()
        for journal in self.scan.journals:
            if journal.content is None:
                continue
            self.format(journal)
            self.entries(journal)
            self.order(journal)
            self.size(journal)
            self.broken_links(journal)
        if self.snapshot is not None:
            self.append_only()
            if self.core_documents is not None:
                self.closed()

    # 04 §4.2

    def format(self, journal: journal_module.JournalFile) -> None:
        for line, message in journal_module.format_problems(self.schemas, journal):
            self.add("JOURNAL-FORMAT", journal.path, message, line)

    # 04 §4.4、§4.5

    def entries(self, journal: journal_module.JournalFile) -> None:
        assert journal.content is not None
        for record in journal.content.records:
            if record.status_lines >= 2:
                self.add("JOURNAL-ENTRY", journal.path, "記録に状態の項目の行が2つ以上ある", record.line_number())
                continue
            if any(True for _ in self.schemas.journal_entry_validator.iter_errors(record.items)):
                self.add("JOURNAL-ENTRY", journal.path, "記録の項目がスキーマに合わない（状態、必須の項目）", record.line_number())

    # 04 §5

    def tasks_exist(self) -> None:
        assert self.core_documents is not None
        task_ids = {document.id for document in self.core_documents if document.directory == TASKS and document.id is not None}
        for journal in self.scan.journals:
            if journal.task_id not in task_ids:
                self.add("JOURNAL-TASK", journal.path, f"ファイル名の TASK（{journal.task_id}）の文書がない")

    def order(self, journal: journal_module.JournalFile) -> None:
        assert journal.content is not None
        previous: int | None = None
        for record in journal.content.records:
            if record.timepoint is None:
                continue
            if previous is not None and record.timepoint < previous:
                self.add("JOURNAL-ORDER", journal.path, "記録の日時が直前の記録より前である", record.line_number())
            previous = record.timepoint

    def size(self, journal: journal_module.JournalFile) -> None:
        assert journal.content is not None
        records = journal.content.records
        since_summary = len(records)
        for index, record in enumerate(records):
            if self.schemas.journal_summary_item in record.items:
                since_summary = len(records) - index - 1
        chars = len(journal.content.text)
        limit_entries = self.config.journal_entries_since_summary
        limit_chars = self.config.journal_chars
        if since_summary > limit_entries or chars > limit_chars:
            self.add(
                "JOURNAL-SIZE",
                journal.path,
                f"長さの目安（要約の後の記録 {limit_entries} 件か {limit_chars} 字）を超えている（{since_summary} 件、{chars} 字）",
            )

    def broken_links(self, journal: journal_module.JournalFile) -> None:
        assert journal.content is not None
        directory = tuple(journal.path.split("/")[:-1])
        for link in journal.content.body.links():
            resolution = links.resolve(self.schemas, directory, link.target)
            if resolution.kind == links.BROKEN:
                self.add("LINK-BROKEN", journal.path, f"参照先 {link.target} を UTF-8 として戻せない", link.line_number)
            elif resolution.kind == links.POSITION and not links.position_exists(self.root, resolution.parts):
                self.add("LINK-BROKEN", journal.path, f"参照先 {link.target} がない", link.line_number)

    # 04 §6

    def base_journals(self) -> dict[str, JournalText]:
        """基準版の JOURNAL（読めないものは基準版にないものとする）。"""
        if self._base_journals is None:
            assert self.snapshot is not None
            result: dict[str, JournalText] = {}
            for name, data in sorted(self.snapshot.journals.items()):
                try:
                    result[name] = read_journal_bytes(self.schemas, data)
                except JournalReadError:
                    continue
            self._base_journals = result
        return self._base_journals

    def append_only(self) -> None:
        current = self.scan.by_name()
        for name, base in self.base_journals().items():
            path = f"{self.schemas.journal_dir}/{name}"
            journal = current.get(name)
            if journal is None:
                self.add("JOURNAL-APPEND-ONLY", path, "基準版の JOURNAL が削除された")
                continue
            if journal.content is None:
                continue
            now_records = journal.content.records
            for index, record in enumerate(base.records):
                if index >= len(now_records) or now_records[index].text != record.text:
                    self.add("JOURNAL-APPEND-ONLY", path, f"基準版の {index + 1} 件目の記録が変更か削除された")
                    break

    def closed(self) -> None:
        assert self.snapshot is not None
        closed_ids: set[str] = set()
        for data in self.snapshot.tasks.values():
            document = read_core_text(data)
            if document is None:
                continue
            identifier = document.frontmatter.get("id")
            status = document.frontmatter.get("status")
            if isinstance(identifier, str) and isinstance(status, str) and status in self.schemas.closed_task_statuses:
                closed_ids.add(identifier)
        base = self.base_journals()
        for journal in self.scan.journals:
            if journal.content is None or journal.task_id not in closed_ids:
                continue
            base_journal = base.get(journal.name)
            start = len(base_journal.records) if base_journal is not None else 0
            for record in journal.content.records[start:]:
                if record.items.get(self.schemas.journal_status_item) != self.schemas.journal_correction_status:
                    self.add(
                        "JOURNAL-CLOSED",
                        journal.path,
                        f"完了した TASK の JOURNAL に、{self.schemas.journal_correction_status}でない記録を追記した",
                        record.line_number(),
                    )


class SpikeRules:
    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        collector: Collector,
        notes: NotesScan,
        core_documents: list[CoreDocument] | None,
    ):
        self.schemas = schemas
        self.root = root
        self.collector = collector
        self.notes = notes
        self.core_documents = core_documents

    def run(self) -> None:
        usable = [note for note in self.notes.notes if note.usable]
        declared = {note.frontmatter[SPIKE_FIELD] for note in usable if isinstance(note.frontmatter.get(SPIKE_FIELD), str)}
        for path in self.spike_directories():
            if path not in declared:
                self.collector.add("SPIKE-NOTE", path, f"spike のディレクトリ {path} を spike に持つ note がない")
        for note in usable:
            frontmatter = note.frontmatter
            spike = frontmatter.get(SPIKE_FIELD)
            if (
                frontmatter.get("status") in self.schemas.spike_concluded_statuses
                and isinstance(spike, str)
                and SPIKE_RETAINED_FIELD not in frontmatter
                and links.position_exists(self.root, tuple(spike.split("/")))
            ):
                self.collector.add("SPIKE-LEFTOVER", note.path, f"結論の後に spike（{spike}）が残っている")
        if self.core_documents is not None:
            self.references()

    def spike_directories(self) -> list[str]:
        """`sandbox/` の直下の、シンボリックリンクでないディレクトリ（05 §1）。"""
        root_name = self.schemas.spike_root
        directory = self.root / root_name
        try:
            if not stat.S_ISDIR(os.lstat(directory).st_mode):
                return []
            entries = sorted(os.scandir(directory), key=lambda entry: entry.name)
        except OSError:
            return []
        result: list[str] = []
        for entry in entries:
            try:
                if stat.S_ISDIR(entry.stat(follow_symlinks=False).st_mode):
                    result.append(f"{root_name}/{entry.name}")
            except OSError:
                continue
        return result

    def references(self) -> None:
        assert self.core_documents is not None
        root_name = self.schemas.spike_root
        for document in self.core_documents:
            directory = tuple(document.path.split("/")[:-1])
            for link in document.document.body(self.schemas).links():
                resolution = links.resolve(self.schemas, directory, link.target)
                if resolution.kind != links.POSITION:
                    continue
                position = resolution.path
                if position == root_name or position.startswith(root_name + "/"):
                    self.collector.add("SPIKE-REF", document.path, f"本体の規範の文書が sandbox の中（{position}）を参照している", link.line_number)
