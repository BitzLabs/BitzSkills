"""`bitz-sdd report --overdue`（spec/06_ms.md §7）。Core を呼び出さず、拡張の設定を読まない。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from bitz_sdd import __version__, gitutil, timepoint
from bitz_sdd.diagnostics import Collector
from bitz_sdd.plans import MS, scan_plans
from bitz_sdd.report import reference_point
from bitz_sdd.schemas import Schemas
from bitz_sdd.workspace import find_workspace, multi_workspace_diagnostic_path


@dataclass
class OverdueResult:
    result: dict[str, Any]
    exit_code: int


def _result(collector: Collector, status: str, reference: dict[str, str] | None, items: list[dict[str, Any]]) -> OverdueResult:
    return OverdueResult(
        result={
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": __version__,
            "operation": "report-overdue",
            "status": status,
            "reference": reference,
            "items": items,
            "diagnostics": collector.as_json(),
        },
        exit_code=0 if status == "passed" else 3,
    )


def run_overdue(start: Path, use_now: bool, schemas: Schemas, now: datetime | None = None) -> OverdueResult:
    collector = Collector(schemas)
    # 1. ワークスペース
    workspace = find_workspace(start)
    if workspace is None:
        collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
        return _result(collector, "error", None, [])
    multi, multi_path = multi_workspace_diagnostic_path(workspace)
    if multi:
        collector.add("EXT-MULTI-UNSUPPORTED", multi_path, "複合ワークスペースは対象の外である")
        return _result(collector, "error", None, [])
    root = workspace.root

    # 2. 基準の時点と基準の日（UTC の日付）
    try:
        reference, reference_at = reference_point(root, schemas, use_now, now)
    except (gitutil.GitFailed, UnicodeDecodeError, ValueError) as error:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"Git を読めない: {error}")
        return _result(collector, "error", None, [])
    reference_day = timepoint.utc_day(reference_at)

    # 3〜4. 対象と超過した日数
    items: list[dict[str, Any]] = []
    for ms in scan_plans(root, schemas).usable(MS):
        status = ms.frontmatter["status"]
        if status not in schemas.ms_overdue_statuses or ms.target is None:
            continue
        overdue = reference_day - ms.target.end
        if overdue >= 1:
            items.append(
                {
                    "id": ms.id,
                    "path": ms.path,
                    "status": status,
                    "target": ms.frontmatter["target"],
                    "periodEnd": ms.target.end_text,
                    "daysOverdue": overdue,
                }
            )

    # 5. 並び
    items.sort(key=lambda item: (-item["daysOverdue"], item["id"], item["path"]))
    return _result(collector, "passed", reference, items)
