"""`bitz-sdd task done` の外殻実行（spec/16_task_done.md）。"""

from __future__ import annotations

import os
import stat
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import core
from bitz_sdd.diagnostics import Collector
from bitz_sdd.doc_build import run_doc_build
from bitz_sdd.lint import run_lint
from bitz_sdd.schemas import Schemas
from bitz_sdd.task_done_core import (
    FAILED_TASK_STATUSES,
    FS_DIR,
    FS_FILE,
    FS_MISSING,
    FS_OTHER,
    FS_SYMLINK,
    PASSING_STATUSES,
    STATUS_ERROR,
    STATUS_FAILED,
    DocBuildPathsState,
    DocBuildSummary,
    LintSummary,
    TaskDoneInput,
    TaskStepResult,
    build_task_done_result,
    decide_doc_build,
    pad_not_run_tasks,
    parse_core_status_response,
)
from bitz_sdd.workspace import open_workspace

CORE_STATUS_UNAVAILABLE_MSG = "Core の status コマンドを実行できないか、応答が契約に合わない"


@dataclass(frozen=True)
class TaskDoneOptions:
    """`task done` の実行オプション。"""

    base: str | None = None
    only_new_warnings: bool = False
    dry_run: bool = False
    no_doc_build: bool = False


@dataclass(frozen=True)
class TaskDoneOutcome:
    """`task done` の実行結果と終了コード。"""

    result: dict[str, Any]
    exit_code: int


def _outcome(data: TaskDoneInput) -> TaskDoneOutcome:
    result, exit_code = build_task_done_result(data)
    return TaskDoneOutcome(result=result, exit_code=exit_code)


def _lstat_kind(path: Path) -> str:
    """パスに対して lstat 相当の種別を返す（リンク切れも symlink として検出する）。"""
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return FS_MISSING
    except OSError:
        return FS_OTHER
    mode = info.st_mode
    if stat.S_ISLNK(mode):
        return FS_SYMLINK
    if stat.S_ISREG(mode):
        return FS_FILE
    if stat.S_ISDIR(mode):
        return FS_DIR
    return FS_OTHER


def _inspect_doc_build_paths(root: Path, schemas: Schemas) -> DocBuildPathsState:
    config_parts = tuple(schemas.doc_config_path.split("/"))
    extensions_path = root.joinpath(*config_parts[:-1])
    doc_config_path = root.joinpath(*config_parts)
    docs_path = root / schemas.doc_default_output_dir
    manifest_path = docs_path / schemas.doc_manifest_file_name
    return DocBuildPathsState(
        extensions_dir=_lstat_kind(extensions_path),
        doc_config=_lstat_kind(doc_config_path),
        docs_dir=_lstat_kind(docs_path),
        doc_manifest=_lstat_kind(manifest_path),
    )


@dataclass(frozen=True)
class _RunContext:
    argv: list[str]
    root: Path
    options: TaskDoneOptions
    schemas: Schemas
    collector: Collector


def _status_json(ctx: _RunContext, task_id: str, *, dry_run: bool) -> dict[str, Any] | None:
    command = ctx.argv + ["status", task_id, ctx.schemas.task_done_status]
    if dry_run:
        command.append("--dry-run")
    if ctx.options.base is not None:
        command += ["--base", ctx.options.base]
    command += ["--format", "json"]
    return core.run_json(command, ctx.root)


def _run_precheck(ctx: _RunContext, task_ids: Sequence[str]) -> tuple[tuple[TaskStepResult, ...], bool]:
    """手順 3: 全 TASK の原子的事前検証を行う。停止すべき場合は (tasks, True) を返す。"""
    executed: list[TaskStepResult] = []
    for task_id in task_ids:
        data = _status_json(ctx, task_id, dry_run=True)
        step, unavailable = parse_core_status_response(task_id, data, dry_run=True)
        executed.append(step)
        if unavailable:
            ctx.collector.add("EXT-CORE-UNAVAILABLE", None, CORE_STATUS_UNAVAILABLE_MSG)
            return pad_not_run_tasks(executed, task_ids), True
        if step.status == STATUS_ERROR:
            return pad_not_run_tasks(executed, task_ids), True
    has_failure = any(step.status in FAILED_TASK_STATUSES for step in executed)
    return tuple(executed), has_failure


def _run_apply(ctx: _RunContext, task_ids: Sequence[str]) -> tuple[tuple[TaskStepResult, ...], bool]:
    """手順 4: `--dry-run` 未指定時に各 TASK の状態変更を順次実行する。途中失敗時は非ロールバックで即停止する。"""
    executed: list[TaskStepResult] = []
    for task_id in task_ids:
        data = _status_json(ctx, task_id, dry_run=False)
        step, unavailable = parse_core_status_response(task_id, data, dry_run=False)
        executed.append(step)
        if unavailable:
            ctx.collector.add("EXT-CORE-UNAVAILABLE", None, CORE_STATUS_UNAVAILABLE_MSG)
            return pad_not_run_tasks(executed, task_ids), True
        if step.status not in PASSING_STATUSES:
            return pad_not_run_tasks(executed, task_ids), True
    return tuple(executed), False


def run_task_done(
    start: Path,
    task_ids: Sequence[str],
    options: TaskDoneOptions,
    schemas: Schemas,
    environment: Mapping[str, str],
) -> TaskDoneOutcome:
    """`bitz-sdd task done` を手順 1〜6 に従って実行する（16_task_done §2）。"""
    collector = Collector(schemas)

    # 1. ワークスペース決定
    workspace = open_workspace(start, collector)
    if workspace is None:
        return _outcome(
            TaskDoneInput(
                dry_run=options.dry_run,
                diagnostic_groups=(collector.as_json(),),
                initial_error=True,
            )
        )

    # 2. Core 互換確認
    argv = core.compatible_core(environment, workspace.root, collector)
    if argv is None:
        return _outcome(
            TaskDoneInput(
                dry_run=options.dry_run,
                diagnostic_groups=(collector.as_json(),),
                initial_error=True,
            )
        )

    # 3. 事前検証（全 TASK の原子的検分）
    ctx = _RunContext(argv=argv, root=workspace.root, options=options, schemas=schemas, collector=collector)
    tasks, stopped = _run_precheck(ctx, task_ids)
    if stopped:
        return _outcome(
            TaskDoneInput(
                dry_run=options.dry_run,
                tasks=tasks,
                diagnostic_groups=(collector.as_json(),),
            )
        )

    # 4. 状態変更
    if not options.dry_run:
        tasks, stopped = _run_apply(ctx, task_ids)
        if stopped:
            return _outcome(
                TaskDoneInput(
                    dry_run=options.dry_run,
                    tasks=tasks,
                    diagnostic_groups=(collector.as_json(),),
                )
            )

    # 5. ドキュメント再生成（条件付き doc build）
    paths_state = _inspect_doc_build_paths(workspace.root, schemas)
    decision = decide_doc_build(
        paths_state,
        no_doc_build=options.no_doc_build,
        dry_run=options.dry_run,
        planned_status=schemas.doc_build_planned_status,
    )
    doc_build_diags: list[dict[str, Any]] = []
    if not decision.should_run:
        doc_summary = DocBuildSummary(status=str(decision.status), reason=decision.reason)
    else:
        doc_outcome = run_doc_build(workspace.root, False, schemas, environment)
        doc_res = doc_outcome.result
        doc_build_diags = list(doc_res["diagnostics"])
        doc_summary = DocBuildSummary(
            status=str(doc_res["status"]),
            reason=None,
            output_dir=doc_res["outputDir"],
            written=tuple(doc_res["written"]),
            unchanged=tuple(doc_res["unchanged"]),
            deleted=tuple(doc_res["deleted"]),
        )
        if doc_summary.status in (STATUS_FAILED, STATUS_ERROR):
            return _outcome(
                TaskDoneInput(
                    dry_run=options.dry_run,
                    tasks=tasks,
                    doc_build=doc_summary,
                    lint=None,
                    diagnostic_groups=(collector.as_json(), doc_build_diags),
                )
            )

    # 6. 最終確認（lint）
    lint_outcome = run_lint(
        workspace.root,
        options.base,
        schemas,
        environment,
        only_new_warnings=options.only_new_warnings,
    )
    lint_res = lint_outcome.result
    lint_summary = LintSummary(
        status=str(lint_res["status"]),
        only_new_warnings=options.only_new_warnings,
    )
    lint_diags = list(lint_res["diagnostics"])
    return _outcome(
        TaskDoneInput(
            dry_run=options.dry_run,
            tasks=tasks,
            doc_build=doc_summary,
            lint=lint_summary,
            diagnostic_groups=(collector.as_json(), doc_build_diags, lint_diags),
        )
    )


def task_done_text(result: dict[str, Any]) -> str:
    """`bitz-sdd task done` の text 形式の出力（契約外）。"""
    mode = " --dry-run" if result["dryRun"] else ""
    lines = [f"bitz-sdd {result['operation'].replace('-', ' ')}{mode}: {result['status']}"]
    for task in result["tasks"]:
        changed = "（変更あり）" if task["changed"] else ""
        lines.append(f"  {task['id']}: {task['status']}{changed}")
        for path in task["writtenPaths"]:
            lines.append(f"    更新: {path}")
        if task["message"]:
            lines.append(f"    {task['message']}")
    doc_build = result["docBuild"]
    if doc_build is not None:
        reason = f"（{doc_build['reason']}）" if doc_build["reason"] is not None else ""
        lines.append(f"doc build: {doc_build['status']}{reason}")
        if doc_build["outputDir"] is not None:
            lines.append(
                f"  出力先: {doc_build['outputDir']}（更新 {len(doc_build['written'])} 件、"
                f"変更なし {len(doc_build['unchanged'])} 件、削除 {len(doc_build['deleted'])} 件）"
            )
    lint = result["lint"]
    if lint is not None:
        only_new = "（新規警告のみ）" if lint["onlyNewWarnings"] else ""
        lines.append(f"lint: {lint['status']}{only_new}")
    if result["diagnostics"]:
        lines.append("診断:")
        for item in result["diagnostics"]:
            where = item["path"] if item["path"] is not None else "(パスなし)"
            if item["line"] is not None:
                where = f"{where}:{item['line']}"
            lines.append(f"  {item['severity']} {item['code']} {where}: {item['message']}")
    return "\n".join(lines) + "\n"
