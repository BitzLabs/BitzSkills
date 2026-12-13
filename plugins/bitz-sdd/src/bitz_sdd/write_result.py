"""書くコマンドに共通の、結果の形と、対象の TASK（spec/09_write_commands.md §1.3、§1.4）。"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from bitz_sdd import __version__
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.coreversion import CoreVersion
from bitz_sdd.diagnostics import STATUS_EXIT, Collector
from bitz_sdd.writer import Target, WriteRefused

ERROR = "error"


@dataclass
class WriteResult:
    result: dict[str, Any]
    exit_code: int


def make_result(
    operation: str, status: str, collector: Collector, fields: dict[str, Any], targets: Sequence[Target] = ()
) -> WriteResult:
    """結果を作る。fields は、コマンドごとのフィールドである。"""
    written = [{"path": "/".join(target.position), "change": target.change} for target in targets]
    return WriteResult(
        {
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": __version__,
            "operation": operation,
            "status": status,
            "written": sorted(written, key=lambda item: item["path"]),
            **fields,
            "diagnostics": collector.as_json(),
        },
        STATUS_EXIT[status],
    )


def refuse(collector: Collector, error: WriteRefused) -> None:
    collector.add("EXT-WRITE-REFUSED", error.path, error.reason)


def find_tasks(version: CoreVersion, task_ids: Iterable[str], collector: Collector) -> list[CoreDocument]:
    """対象の TASK の文書（§1.3）。ちょうど1つに決まらない ID があれば、その全部の診断を加える。"""
    found: list[CoreDocument] = []
    missing: list[str] = []
    for task_id in task_ids:
        documents = version.tasks_with_id(task_id)
        if len(documents) == 1:
            found.append(documents[0])
            continue
        if not documents:
            missing.append(task_id)
        for document in documents:
            collector.add("EXT-TARGET-UNAVAILABLE", document.path, f"{task_id} の TASK の文書が2つ以上ある")
    if missing:
        collector.add("EXT-TARGET-UNAVAILABLE", None, f"TASK の文書がない: {'、'.join(missing)}")
    return found
