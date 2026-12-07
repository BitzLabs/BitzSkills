"""`bitz-sdd report --stale`（spec/02_note.md §11、spec/04_journal.md §8）。Core を呼び出さない。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bitz_sdd import __version__, gitutil, timepoint
from bitz_sdd.config import load_config
from bitz_sdd.coredocs import TASKS, scan_core_documents
from bitz_sdd.diagnostics import Collector
from bitz_sdd.journal import scan_journals
from bitz_sdd.notes import scan_notes
from bitz_sdd.schemas import Schemas
from bitz_sdd.workspace import find_workspace, multi_workspace_diagnostic_path

NOTE_KIND = "note"
TASK_KIND = "task"
OPEN_NOTE_STATUS = "open"


@dataclass
class ReportResult:
    result: dict[str, Any]
    exit_code: int


def _result(
    collector: Collector,
    status: str,
    reference: dict[str, str] | None,
    note_days: int | None,
    task_days: int | None,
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
            "taskDays": task_days,
            "items": items,
            "diagnostics": collector.as_json(),
        },
        exit_code=0 if status == "passed" else 3,
    )


def normalize_git_time(value: str) -> str:
    """Git の `%cI` の時差を `±HH:MM` に揃える（spec/02_note.md §11）。

    Git 2.43 は時差0を `+00:00` と、新しい Git は `Z` と出すので、Git の版によらず同じ結果にするため `Z` を `+00:00` に置き換える。
    """
    return value[:-1] + "+00:00" if value.endswith("Z") else value


class GitTimeInvalid(ValueError):
    pass


def git_timepoint(schemas: Schemas, value: str) -> int:
    """Git の `%cI` の時刻の時点（UTC の整数の秒）。"""
    result = timepoint.parse(schemas, value)
    if result is None:
        raise GitTimeInvalid(f"Git の時刻を読めない: {value}")
    return result


def last_commit(root: Path, path: str) -> tuple[str, str] | None:
    """パスを最後に変更したコミットの ID と、その `%cI`（時差を揃える）。コミットがなければ None。"""
    output = gitutil.run_git(root, "--literal-pathspecs", "log", "-1", "-z", "--format=%H%x00%cI", "--", path)
    fields = output.decode("utf-8", "replace").split("\0")
    if len(fields) < 2 or not fields[0].strip():
        return None
    return fields[0].strip(), normalize_git_time(fields[1].strip())


def reference_point(root: Path, schemas: Schemas, use_now: bool, now: datetime | None) -> tuple[dict[str, str], int]:
    """基準の時点（02_note §11 の3）。`--now` でも、Git と HEAD を読めなければ失敗とする。

    Git を起動できない、リポジトリの外、HEAD を解決できない場合は、gitutil.GitFailed か ValueError を投げる。
    """
    head_time = normalize_git_time(gitutil.run_git(root, "log", "-1", "--format=%cI", "HEAD", "--").decode("utf-8").strip())
    if not head_time:
        raise gitutil.GitFailed("HEAD のコミットの日時を読めない")
    head_at = git_timepoint(schemas, head_time)
    if use_now:
        moment = (now or datetime.now(UTC)).astimezone(UTC).replace(microsecond=0)
        return {"kind": "now", "at": moment.strftime("%Y-%m-%dT%H:%M:%SZ")}, timepoint.from_datetime(moment)
    return {"kind": "head", "at": head_time}, head_at


def run_report(
    start: Path,
    note_days_option: int | None,
    use_now: bool,
    schemas: Schemas,
    now: datetime | None = None,
    task_days_option: int | None = None,
) -> ReportResult:
    collector = Collector(schemas)
    # 1. ワークスペース
    workspace = find_workspace(start)
    if workspace is None:
        collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
        return _result(collector, "error", None, None, None, [])
    multi, multi_path = multi_workspace_diagnostic_path(workspace)
    if multi:
        collector.add("EXT-MULTI-UNSUPPORTED", multi_path, "複合ワークスペースは対象の外である")
        return _result(collector, "error", None, None, None, [])
    root = workspace.root

    # 2. 設定と閾値
    config, diagnostics = load_config(root, schemas)
    collector.extend(diagnostics)
    note_threshold = note_days_option if note_days_option is not None else config.note_days
    task_threshold = task_days_option if task_days_option is not None else config.task_days

    def git_error(error: Exception) -> ReportResult:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"Git を読めない: {error}")
        return _result(collector, "error", None, note_threshold, task_threshold, [])

    # 3. 基準の時点
    try:
        reference, reference_at = reference_point(root, schemas, use_now, now)
    except (gitutil.GitFailed, UnicodeDecodeError, ValueError) as error:
        return git_error(error)

    items: list[dict[str, Any]] = []
    try:
        # 02 §11 の4〜6: note
        for note in scan_notes(root, schemas).notes:
            if not note.usable or note.frontmatter.get("status") != OPEN_NOTE_STATUS:
                continue
            found = last_commit(root, note.path)
            if found is None:
                continue  # 未コミットの note ファイル
            commit, changed = found
            days = timepoint.elapsed_days(reference_at, git_timepoint(schemas, changed))
            if days >= note_threshold:
                items.append(_item(NOTE_KIND, note.id, note.path, OPEN_NOTE_STATUS, commit, changed, None, days))

        # 04 §8: TASK
        journals = {journal.task_id: journal for journal in scan_journals(root, schemas).journals}
        for task in scan_core_documents(root, (TASKS,)):
            task_id = task.id
            if task_id is None or not schemas.task_id_re.fullmatch(task_id):
                continue  # id が taskIdPattern（^TASK-[0-9]{3,}$）に合わない
            if task.status != schemas.open_task_status:
                continue
            found = last_commit(root, task.path)
            if found is None:
                continue
            commit, changed = found
            latest = git_timepoint(schemas, changed)
            last_journal: str | None = None
            journal = journals.get(task_id)
            if journal is not None and journal.content is not None:
                dated = [record for record in journal.content.records if record.timepoint is not None]
                if dated:
                    last_journal = dated[-1].name
                    latest = max(latest, dated[-1].timepoint)  # type: ignore[arg-type]
            days = timepoint.elapsed_days(reference_at, latest)
            if days >= task_threshold:
                items.append(_item(TASK_KIND, task_id, task.path, schemas.open_task_status, commit, changed, last_journal, days))
    except (gitutil.GitFailed, ValueError) as error:
        return git_error(error)

    # 02 §11 の7、8
    items.sort(key=lambda item: (-item["days"], item["id"], item["path"]))
    return _result(collector, "passed", reference, note_threshold, task_threshold, items)


def _item(kind: str, identifier: str, path: str, status: str, commit: str, changed: str, last_journal: str | None, days: int) -> dict[str, Any]:
    return {
        "kind": kind,
        "id": identifier,
        "path": path,
        "status": status,
        "lastCommit": commit,
        "lastChangedAt": changed,
        "lastJournalAt": last_journal,
        "days": days,
    }
