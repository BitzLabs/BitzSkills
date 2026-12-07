"""`bitz-sdd report --stale`（spec/02_note.md §11）。Core を呼び出さない。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bitz_sdd import __version__, gitutil
from bitz_sdd.config import load_config
from bitz_sdd.diagnostics import Collector
from bitz_sdd.notes import scan_notes
from bitz_sdd.schemas import Schemas
from bitz_sdd.workspace import find_workspace, multi_workspace_diagnostic_path

SECONDS_PER_DAY = 86_400
OPEN_STATUS = "open"


@dataclass
class ReportResult:
    result: dict[str, Any]
    exit_code: int


def _result(
    collector: Collector,
    status: str,
    reference: dict[str, str] | None,
    note_days: int | None,
    items: list[dict[str, Any]],
) -> ReportResult:
    return ReportResult(
        result={
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": __version__,
            "operation": "report-stale",
            "status": status,
            "reference": reference,
            "noteDays": note_days,
            "items": items,
            "diagnostics": collector.as_json(),
        },
        exit_code=0 if status == "passed" else 3,
    )


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def normalize_git_time(value: str) -> str:
    """Git の `%cI` の時差を `±HH:MM` に揃える（spec/02_note.md §11）。

    Git 2.43 は時差0を `+00:00` と、新しい Git は `Z` と出すので、Git の版によらず同じ結果にするため `Z` を `+00:00` に置き換える。
    """
    return value[:-1] + "+00:00" if value.endswith("Z") else value


def run_report(
    start: Path,
    note_days_option: int | None,
    use_now: bool,
    schemas: Schemas,
    now: datetime | None = None,
) -> ReportResult:
    collector = Collector(schemas)
    # 1. ワークスペース
    workspace = find_workspace(start)
    if workspace is None:
        collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
        return _result(collector, "error", None, None, [])
    multi, multi_path = multi_workspace_diagnostic_path(workspace)
    if multi:
        collector.add("EXT-MULTI-UNSUPPORTED", multi_path, "複合ワークスペースは対象の外である")
        return _result(collector, "error", None, None, [])
    root = workspace.root

    # 2. 設定と閾値
    config, diagnostics = load_config(root, schemas)
    collector.extend(diagnostics)
    threshold = note_days_option if note_days_option is not None else config.note_days

    # 3. 基準の時点
    try:
        head_time = normalize_git_time(gitutil.run_git(root, "log", "-1", "--format=%cI", "HEAD", "--").decode("utf-8").strip())
        if not head_time:
            raise gitutil.GitFailed("HEAD のコミットの日時を読めない")
        head_at = _parse_time(head_time)
    except (gitutil.GitFailed, UnicodeDecodeError, ValueError) as error:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"Git を読めない: {error}")
        return _result(collector, "error", None, threshold, [])
    if use_now:
        moment = (now or datetime.now(UTC)).astimezone(UTC).replace(microsecond=0)
        reference = {"kind": "now", "at": moment.strftime("%Y-%m-%dT%H:%M:%SZ")}
        reference_at = moment
    else:
        reference = {"kind": "head", "at": head_time}
        reference_at = head_at

    # 4〜6. 対象と日数
    items: list[dict[str, Any]] = []
    for note in scan_notes(root, schemas).notes:
        if not note.usable or note.frontmatter.get("status") != OPEN_STATUS:
            continue
        try:
            output = gitutil.run_git(root, "--literal-pathspecs", "log", "-1", "-z", "--format=%H%x00%cI", "--", note.path)
        except gitutil.GitFailed as error:
            collector.add("EXT-GIT-UNAVAILABLE", None, f"Git を読めない: {error}")
            return _result(collector, "error", None, threshold, [])
        fields = output.decode("utf-8", "replace").split("\0")
        if len(fields) < 2 or not fields[0]:
            continue  # 未コミットの note ファイル
        commit, changed = fields[0].strip(), normalize_git_time(fields[1].strip())
        seconds = (reference_at - _parse_time(changed)).total_seconds()
        days = int(seconds // SECONDS_PER_DAY)
        if days >= threshold:
            items.append(
                {"id": note.id, "path": note.path, "status": OPEN_STATUS, "lastCommit": commit, "lastChangedAt": changed, "days": days}
            )

    # 7. 並び
    items.sort(key=lambda item: (-item["days"], item["id"], item["path"]))
    return _result(collector, "passed", reference, threshold, items)
