"""`bitz-sdd journal add`（spec/09_write_commands.md §4）。Core を呼び出さない。"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from bitz_sdd import journal as journal_module
from bitz_sdd import links, writer
from bitz_sdd.basever import BaseUnavailable, load_base
from bitz_sdd.coredocs import TASKS, CoreDocument, scan_core_documents
from bitz_sdd.coreversion import CoreVersion
from bitz_sdd.diagnostics import Collector
from bitz_sdd.journal import JournalFile, JournalReadError, Record, read_journal_bytes
from bitz_sdd.journal_status import is_closed_append_allowed
from bitz_sdd.listing import lstat_or_none
from bitz_sdd.records import RecordInvalid, RecordMissing, open_regular
from bitz_sdd.schemas import Schemas
from bitz_sdd.suggestions import workspace_suggester
from bitz_sdd.textdoc import closing_fence
from bitz_sdd.workspace import open_workspace
from bitz_sdd.write_result import ERROR, WriteResult, find_tasks, make_result, refuse
from bitz_sdd.writer import Target, WriteRefused

OPERATION = "journal-add"
ITEM_INDENT = "  "
NEWLINE_RE = re.compile(r"\r\n|\r|\n")


def current_timestamp(now: datetime | None = None) -> str:
    """実行した時点の見出し（§4.2）。機械の時間帯で書き、時差に秒の端数があれば UTC で書く。"""
    moment = (now if now is not None else datetime.now(UTC)).astimezone().replace(microsecond=0)
    offset = moment.utcoffset()
    if offset is None or offset % timedelta(minutes=1):
        moment = moment.astimezone(UTC)
    return moment.isoformat(timespec="seconds")


def item_lines(schemas: Schemas, name: str, value: str) -> tuple[list[str], str]:
    """項目の行と、読み直したときの値（書いた値）（§4.2）。"""
    first, *rest = value.split("\n")
    written = ["" if schemas.blank_line_re.search(line) else ITEM_INDENT + line for line in rest]
    closing = closing_fence(schemas, first)
    if closing is not None and any(closing.search(line) for line in rest):
        # `- ` の後のフェンスはコードブロックを開かず、閉じるフェンスが逆に開いてしまうので、次の行から書く
        lines = [f"- {name}:", ITEM_INDENT + first, *written]
    else:
        lines = [f"- {name}: {first}", *written]
    return lines, "\n".join([first, *written])


def record_lines(schemas: Schemas, at: str, items: Mapping[str, str]) -> tuple[list[str], dict[str, str]]:
    """記録の行と、項目ごとの書いた値。items は表の順に並んでいるものとする。"""
    lines = [f"## {at}"]
    values: dict[str, str] = {}
    for name, value in items.items():
        own, values[name] = item_lines(schemas, name, value)
        lines += own
    return lines, values


def addition(schemas: Schemas, task_id: str, existing: bytes, record: list[str]) -> bytes:
    """末尾へ足すバイト列（§4.4）。existing は UTF-8 として読めることを確かめてある。"""
    if not existing:
        return "".join(f"{line}\n" for line in (f"# {task_id}{schemas.journal_h1_suffix}", "", *record)).encode("utf-8")
    text = existing.decode("utf-8")
    newlines = NEWLINE_RE.findall(text)
    newline = "\r\n" if newlines and newlines[-1] == "\r\n" else "\n"
    ended = text.endswith("\n")
    last_line = NEWLINE_RE.split(text)[-2 if ended else -1]
    lines = [*([] if ended else [""]), *([] if schemas.blank_line_re.search(last_line) else [""]), *record]
    return "".join(line + newline for line in lines).encode("utf-8")


def is_closed(root: Path, schemas: Schemas, task: CoreDocument) -> bool:
    """完了した TASK か（§4.3）。HEAD の版で決め、読めなければ今の版で決める。"""
    try:
        snapshot = load_base(root, None, schemas)
    except BaseUnavailable:
        return task.status in schemas.closed_task_statuses
    return task.id in journal_module.closed_task_ids(schemas, snapshot.tasks.values())


def _is_present(path: Path) -> bool:
    try:
        return lstat_or_none(path) is not None
    except OSError:
        return False  # 途中を調べられなければ、書けるかの確認（writer.check）がその要素を返す


def read_existing(root: Path, schemas: Schemas, position: tuple[str, ...]) -> bytes:
    """今の JOURNAL の内容。上限を超えることが分かるところまで読む。"""
    try:
        with open_regular(root, position) as stream:
            return stream.read(schemas.journal_max_bytes + 1)
    except (RecordMissing, RecordInvalid, OSError) as error:
        raise WriteRefused(position, f"今の JOURNAL を読めない: {error}") from error


def _parse(schemas: Schemas, position: tuple[str, ...], data: bytes, when: str) -> journal_module.JournalText:
    try:
        return read_journal_bytes(schemas, data)
    except JournalReadError as error:
        raise WriteRefused(position, f"{when} JOURNAL を読めない: {error.message}") from error


def compose(
    root: Path, schemas: Schemas, position: tuple[str, ...], task_id: str, at: str, items: Mapping[str, str], existing: bytes
) -> tuple[bytes, Record, bool]:
    """足すバイト列を作り、足した後の全体を読み直して確かめる（§4.4）。新しい記録と、JOURNAL-ORDER に当たるかも返す。"""
    before = _parse(schemas, position, existing, "今の")
    if existing.endswith(b"\r"):
        raise WriteRefused(position, "JOURNAL が CR だけで終わっているので、追記すると前の行が変わる")
    lines, values = record_lines(schemas, at, items)
    added = addition(schemas, task_id, existing, lines)
    path = "/".join(position)
    after = _parse(schemas, position, existing + added, "足した後の")
    if [record.text for record in after.records[:-1]] != [record.text for record in before.records] or not after.records:
        raise WriteRefused(
            position, "足すと、記録が1件だけ増える形にならない（前の記録に閉じていないコードブロックがあるか、値に見出しに見える行がある）"
        )
    record = after.records[-1]
    start = record.line_number()
    file = JournalFile(name=position[-1], path=path, task_id=task_id, content=after)
    problems = [message for line, message in journal_module.format_problems(schemas, file) if line is not None and line >= start]
    entry = journal_module.entry_problem(schemas, record)
    if entry is not None:
        problems.append(entry)
    if problems:
        raise WriteRefused(position, f"新しい記録が JOURNAL の形に合わない: {problems[0]}")
    if record.name != at or record.items != values:
        raise WriteRefused(position, "新しい記録を読み直すと、指定した日時か項目の値と異なる")
    if after.body.unclosed_code:
        raise WriteRefused(position, "足した後の終わりがコードブロックの中である（閉じていないフェンスがある）")
    for broken in links.broken_links(schemas, root, path, after.body, planned=True):
        if broken.line >= start:
            message = workspace_suggester(root, schemas, [task_id]).message(path, broken)
            raise WriteRefused(position, f"新しい記録のリンクが切れている: {message}")
    late = any(found is record for found in journal_module.out_of_order(after.records))
    return added, record, late


def run_journal_add(start: Path, task_id: str, items: Mapping[str, str], at: str | None, schemas: Schemas) -> WriteResult:
    collector = Collector(schemas)
    failure: dict[str, Any] = {"task": None, "at": None}

    def stop(error: WriteRefused | None = None) -> WriteResult:
        if error is not None:
            refuse(collector, error)
        return make_result(OPERATION, ERROR, collector, failure)

    # 1. ワークスペース
    workspace = open_workspace(start, collector)
    if workspace is None:
        return stop()
    root = workspace.root

    # 2. 対象の TASK
    tasks = find_tasks(CoreVersion(scan_core_documents(root, (TASKS,))), [task_id], collector)
    if not tasks:
        return stop()

    # 3. 完了した TASK への追記
    position = (*schemas.journal_dir.split("/"), f"{task_id}.md")
    allowed = schemas.journal_closed_allowed_statuses
    if not is_closed_append_allowed(
        items[schemas.journal_status_item],
        closed_allowed_statuses=allowed,
    ) and is_closed(root, schemas, tasks[0]):
        allowed_label = "・".join(allowed)
        return stop(WriteRefused(position, f"{task_id} は完了している。{allowed_label}の記録だけを書ける"))

    # 4と5. 確かめて書く
    try:
        present = _is_present(root.joinpath(*position))
        writer.check(root, position, append=present)
        existing = read_existing(root, schemas, position) if present else b""
        timestamp = at if at is not None else current_timestamp()
        added, record, late = compose(root, schemas, position, task_id, timestamp, items, existing)
        target = Target(position, added, len(existing) if present else None)
        writer.write(root, [target])
    except WriteRefused as error:
        return stop(error)
    if late:
        collector.add("JOURNAL-ORDER", "/".join(position), journal_module.ORDER_MESSAGE, record.line_number())
    status = "passed_with_warnings" if late else "passed"
    return make_result(OPERATION, status, collector, {"task": task_id, "at": timestamp}, [target])
