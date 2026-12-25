"""`bitz-sdd task done` の結果集約・判定純粋核（spec/16_task_done.md）。

値だけを受け取って値を返す。ファイル、Git、環境変数、Core サブプロセスは外殻（task_done.py・cli.py）が扱う。
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from bitz_sdd import __version__

TASK_DONE_OPERATION = "task-done"
CORE_STATUS_OPERATION = "status"

STATUS_PASSED = "passed"
STATUS_PASSED_WITH_WARNINGS = "passed_with_warnings"
STATUS_FAILED = "failed"
STATUS_BLOCKED = "blocked"
STATUS_ERROR = "error"
STATUS_NOT_RUN = "not_run"
STATUS_SKIPPED = "skipped"

CORE_STATUS_VALUES = frozenset(
    {
        STATUS_PASSED,
        STATUS_PASSED_WITH_WARNINGS,
        STATUS_FAILED,
        STATUS_BLOCKED,
        STATUS_ERROR,
    }
)
PASSING_STATUSES = frozenset({STATUS_PASSED, STATUS_PASSED_WITH_WARNINGS})
FAILED_TASK_STATUSES = frozenset({STATUS_FAILED, STATUS_BLOCKED})

REASON_NO_DOC_BUILD = "no-doc-build"
REASON_NOT_CONFIGURED = "not-configured"

STATUS_EXIT: dict[str, int] = {
    STATUS_PASSED: 0,
    STATUS_PASSED_WITH_WARNINGS: 0,
    STATUS_FAILED: 1,
    STATUS_ERROR: 3,
}

# lstat 相当のファイルシステム種別
FS_MISSING = "missing"
FS_FILE = "file"
FS_DIR = "dir"
FS_SYMLINK = "symlink"
FS_OTHER = "other"

_SURROGATE_START = 0xD800
_SURROGATE_END = 0xDFFF
_UNICODE_LINE_SEPARATORS = ("\u2028", "\u2029")


@dataclass(frozen=True)
class TaskStepResult:
    """各 TASK に対する Core `bitz status` 実行（または未実行）の結果。"""

    id: str
    status: str
    changed: bool = False
    written_paths: tuple[str, ...] = ()
    message: str | None = None
    core_diagnostics: tuple[dict[str, Any], ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status,
            "changed": self.changed,
            "writtenPaths": list(self.written_paths),
            "message": self.message,
            "coreDiagnostics": [dict(item) for item in self.core_diagnostics],
        }


@dataclass(frozen=True)
class DocBuildPathsState:
    """`doc build` 対象判定に使う 4 パスのファイルシステム種別（lstat 相当）。"""

    extensions_dir: str
    doc_config: str
    docs_dir: str
    doc_manifest: str


@dataclass(frozen=True)
class DocBuildDecision:
    """`doc build` の実行可否と非実行時の状態・理由。"""

    should_run: bool
    status: str | None
    reason: str | None


@dataclass(frozen=True)
class DocBuildSummary:
    """`docBuild` フィールドの要約。"""

    status: str
    reason: str | None = None
    output_dir: str | None = None
    written: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    deleted: tuple[str, ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason": self.reason,
            "outputDir": self.output_dir,
            "written": list(self.written),
            "unchanged": list(self.unchanged),
            "deleted": list(self.deleted),
        }


@dataclass(frozen=True)
class LintSummary:
    """`lint` フィールドの要約。"""

    status: str
    only_new_warnings: bool

    def to_json(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "onlyNewWarnings": self.only_new_warnings,
        }


@dataclass(frozen=True)
class TaskDoneInput:
    """結果オブジェクト組み立てへの入力。"""

    dry_run: bool
    tasks: tuple[TaskStepResult, ...] = ()
    doc_build: DocBuildSummary | None = None
    lint: LintSummary | None = None
    diagnostic_groups: tuple[Sequence[Mapping[str, Any]], ...] = ()
    initial_error: bool = False


def is_valid_base_revision(value: str) -> bool:
    """`--base` の値が空・空白のみ・制御文字(Cc)・行区切り(U+2028/U+2029)・孤立サロゲートを含まないか（16_task_done §1）。"""
    if not value or not value.strip():
        return False
    for ch in value:
        code = ord(ch)
        if _SURROGATE_START <= code <= _SURROGATE_END or ch in _UNICODE_LINE_SEPARATORS:
            return False
        if unicodedata.category(ch) == "Cc":
            return False
    return True


def _extract_written_paths(raw: Any) -> tuple[str, ...]:
    """文字列配列から重複を除いて順序を保持して取り出す。"""
    if not isinstance(raw, list):
        return ()
    seen: set[str] = set()
    items: list[str] = []
    for entry in raw:
        if isinstance(entry, str) and entry not in seen:
            seen.add(entry)
            items.append(entry)
    return tuple(items)


def _extract_core_diagnostics(raw: Any) -> tuple[dict[str, Any], ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(dict(item) for item in raw if isinstance(item, Mapping))


def parse_core_status_response(
    task_id: str,
    data: Mapping[str, Any] | None,
    *,
    dry_run: bool,
) -> tuple[TaskStepResult, bool]:
    """Core `bitz status` の JSON 応答を解析する。

    Returns:
        (task_result, core_unavailable):
            応答が契約外（None、operation != "status"、status が想定 5 値以外）なら
            core_unavailable=True を返す（16_task_done §2.3・§2.4）。
    """
    if (
        not isinstance(data, Mapping)
        or data.get("operation") != CORE_STATUS_OPERATION
        or data.get("status") not in CORE_STATUS_VALUES
    ):
        return TaskStepResult(id=task_id, status=STATUS_ERROR), True

    status = str(data["status"])
    raw_message = data.get("message")
    message = raw_message if isinstance(raw_message, str) else None
    core_diags = _extract_core_diagnostics(data.get("diagnostics"))

    if dry_run or status not in PASSING_STATUSES:
        return (
            TaskStepResult(
                id=task_id,
                status=status,
                changed=False,
                written_paths=(),
                message=message,
                core_diagnostics=core_diags,
            ),
            False,
        )

    written = _extract_written_paths(data.get("writtenPaths"))
    return (
        TaskStepResult(
            id=task_id,
            status=status,
            changed=len(written) > 0,
            written_paths=written,
            message=message,
            core_diagnostics=core_diags,
        ),
        False,
    )


def pad_not_run_tasks(
    executed: Sequence[TaskStepResult],
    task_ids: Sequence[str],
) -> tuple[TaskStepResult, ...]:
    """途中停止時に未実行の後続 TASK を `not_run` で補完する。"""
    result = list(executed)
    for task_id in task_ids[len(executed) :]:
        result.append(TaskStepResult(id=task_id, status=STATUS_NOT_RUN))
    return tuple(result)


def decide_doc_build(
    paths: DocBuildPathsState,
    *,
    no_doc_build: bool,
    dry_run: bool,
    planned_status: str,
) -> DocBuildDecision:
    """`doc build` の対象判定と実行方針を決める（16_task_done §2.5）。"""
    if no_doc_build:
        return DocBuildDecision(should_run=False, status=STATUS_SKIPPED, reason=REASON_NO_DOC_BUILD)

    is_target = (
        paths.doc_config != FS_MISSING
        or paths.docs_dir in (FS_SYMLINK, FS_FILE)
        or paths.doc_manifest != FS_MISSING
    )
    if not is_target:
        return DocBuildDecision(should_run=False, status=STATUS_SKIPPED, reason=REASON_NOT_CONFIGURED)

    if dry_run:
        return DocBuildDecision(should_run=False, status=planned_status, reason=None)

    return DocBuildDecision(should_run=True, status=None, reason=None)


def _diagnostic_sort_key(item: Mapping[str, Any]) -> tuple[int, str, int, int, str]:
    path = item.get("path")
    line = item.get("line")
    code = str(item.get("code", ""))
    return (
        0 if path is None else 1,
        str(path) if path is not None else "",
        0 if line is None else 1,
        int(line) if line is not None else 0,
        code,
    )


def _merge_suggestions(
    existing: Sequence[Mapping[str, Any]],
    incoming: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    merged = [dict(entry) for entry in existing]
    seen_targets = {entry.get("target") for entry in merged}
    for entry in incoming:
        target = entry.get("target")
        if target not in seen_targets:
            seen_targets.add(target)
            merged.append(dict(entry))
    return merged


def merge_diagnostics(groups: Sequence[Sequence[Mapping[str, Any]]]) -> list[dict[str, Any]]:
    """複数工程の `bitz-sdd` 診断を `(path, line, code)` で重複排除し、01_共通契約 §6.1 の順で並べる。"""
    by_key: dict[tuple[str | None, int | None, str], dict[str, Any]] = {}
    for group in groups:
        for raw in group:
            path = raw.get("path")
            line = raw.get("line")
            code = str(raw["code"])
            key = (path, line, code)
            current = by_key.get(key)
            if current is None:
                entry: dict[str, Any] = {
                    "code": code,
                    "severity": raw["severity"],
                    "path": path,
                    "line": line,
                    "message": raw["message"],
                }
                if raw.get("suggestions"):
                    entry["suggestions"] = _merge_suggestions((), raw["suggestions"])
                by_key[key] = entry
            elif raw.get("suggestions"):
                current["suggestions"] = _merge_suggestions(current.get("suggestions", ()), raw["suggestions"])
    return sorted(by_key.values(), key=_diagnostic_sort_key)


def resolve_overall_status(data: TaskDoneInput, diagnostics: Sequence[Mapping[str, Any]]) -> str:
    """トップレベル `status` を優先順位に従って決定する（16_task_done §3）。"""
    step_statuses = [task.status for task in data.tasks]
    if data.doc_build is not None:
        step_statuses.append(data.doc_build.status)
    if data.lint is not None:
        step_statuses.append(data.lint.status)

    if data.initial_error or STATUS_ERROR in step_statuses:
        return STATUS_ERROR

    has_task_failure = any(task.status in FAILED_TASK_STATUSES for task in data.tasks)
    has_step_failure = (
        (data.doc_build is not None and data.doc_build.status == STATUS_FAILED)
        or (data.lint is not None and data.lint.status == STATUS_FAILED)
    )
    has_diag_error = any(item.get("severity") == STATUS_ERROR for item in diagnostics)
    if has_task_failure or has_step_failure or has_diag_error:
        return STATUS_FAILED

    has_diag_warning = any(item.get("severity") == "warning" for item in diagnostics)
    if STATUS_PASSED_WITH_WARNINGS in step_statuses or has_diag_warning:
        return STATUS_PASSED_WITH_WARNINGS

    return STATUS_PASSED


def build_task_done_result(data: TaskDoneInput) -> tuple[dict[str, Any], int]:
    """`task-done-result.schema.json` 準拠の結果オブジェクトと終了コードを組み立てる。"""
    diagnostics = merge_diagnostics(data.diagnostic_groups)
    status = resolve_overall_status(data, diagnostics)
    result: dict[str, Any] = {
        "schemaVersion": "1.0",
        "tool": "bitz-sdd",
        "toolVersion": __version__,
        "operation": TASK_DONE_OPERATION,
        "status": status,
        "dryRun": data.dry_run,
        "tasks": [task.to_json() for task in data.tasks],
        "docBuild": data.doc_build.to_json() if data.doc_build is not None else None,
        "lint": data.lint.to_json() if data.lint is not None else None,
        "diagnostics": diagnostics,
    }
    return result, STATUS_EXIT[status]
