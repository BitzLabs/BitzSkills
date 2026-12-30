"""JOURNAL の lint の規則（spec/04_journal.md §4〜§7）。"""

from __future__ import annotations

from pathlib import Path

from bitz_sdd import journal as journal_module
from bitz_sdd.basever import BaseSnapshot
from bitz_sdd.config import ExtensionConfig
from bitz_sdd.coredocs import TASKS, CoreDocument
from bitz_sdd.diagnostics import Collector
from bitz_sdd.journal import JournalReadError, JournalScan, JournalText, read_journal_bytes
from bitz_sdd.journal_status import is_closed_append_allowed
from bitz_sdd.schemas import Schemas
from bitz_sdd.suggestions import Suggester, add_broken_links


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
        suggester: Suggester | None = None,
    ):
        self.schemas = schemas
        self.suggester = suggester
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
            problem = journal_module.entry_problem(self.schemas, record)
            if problem is not None:
                self.add("JOURNAL-ENTRY", journal.path, problem, record.line_number())

    # 04 §5

    def tasks_exist(self) -> None:
        assert self.core_documents is not None
        task_ids = {document.id for document in self.core_documents if document.directory == TASKS and document.id is not None}
        for journal in self.scan.journals:
            if journal.task_id not in task_ids:
                self.add("JOURNAL-TASK", journal.path, f"ファイル名の TASK（{journal.task_id}）の文書がない")

    def order(self, journal: journal_module.JournalFile) -> None:
        assert journal.content is not None
        for record in journal_module.out_of_order(journal.content.records):
            self.add("JOURNAL-ORDER", journal.path, journal_module.ORDER_MESSAGE, record.line_number())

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
        add_broken_links(self.schemas, self.root, self.collector, journal.path, journal.content.body, self.suggester)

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
        closed_ids = journal_module.closed_task_ids(self.schemas, self.snapshot.tasks.values())
        base = self.base_journals()
        allowed = self.schemas.journal_closed_allowed_statuses
        allowed_label = "・".join(allowed)
        for journal in self.scan.journals:
            if journal.content is None or journal.task_id not in closed_ids:
                continue
            base_journal = base.get(journal.name)
            start = len(base_journal.records) if base_journal is not None else 0
            for record in journal.content.records[start:]:
                if not is_closed_append_allowed(
                    record.items.get(self.schemas.journal_status_item),
                    closed_allowed_statuses=allowed,
                ):
                    self.add(
                        "JOURNAL-CLOSED",
                        journal.path,
                        f"完了した TASK の JOURNAL に、{allowed_label}でない記録を追記した",
                        record.line_number(),
                    )
