"""`bitz-sdd plan status` と `bitz-sdd plan next`（spec/08_plan_status.md §1、§8）。記録を読むだけで、書かない。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import __version__
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.diagnostics import STATUS_EXIT, Collector
from bitz_sdd.journal_status import resolve_open_task_display
from bitz_sdd.lint import run_lint_session
from bitz_sdd.plan_eval import FAILED, PASSED, ConditionOutcome, Evaluator, current_phase, has_pass_record
from bitz_sdd.plans import PlanDocument, target_plan
from bitz_sdd.schemas import Schemas
from bitz_sdd.write_result import ERROR

STATUS_OPERATION = "plan-status"
NEXT_OPERATION = "plan-next"
DISPLAY_NOT_STARTED = "未着手"
DISPLAY_DONE = "完了"
DISPLAY_CANCELLED = "取りやめ"

CHECK_FAILED_CODE = "EXT-CORE-CHECK-FAILED"
# `nextTasksReason`（08 §8.2）
CORE_CHECK_FAILED = "core-check-failed"
PLAN_NOT_ACTIVE = "plan-not-active"
ALL_PHASES_PASSED = "all-phases-passed"
NO_TASKS = "no-tasks"
TASKS_DONE = "tasks-done"
TASKS_CLOSED = "tasks-closed"
TASKS_WAITING = "tasks-waiting"
# `otherTasks[].reason`。終わった TASK と取りやめた TASK では、TASK の status をそのまま使う
INVALID_EXTENSION = "invalid-extension"
PHASE_UNKNOWN = "phase-unknown"
REQUIRES_OPEN = "requires-open"


@dataclass
class PlanResult:
    result: dict[str, Any]
    exit_code: int


def _result(
    collector: Collector,
    next_only: bool,
    plan: PlanDocument | None = None,
    phases: list[dict[str, Any]] | None = None,
    next_tasks: list[CoreDocument] | None = None,
    reason: str | None = None,
    other_tasks: list[dict[str, Any]] | None = None,
) -> PlanResult:
    """結果を作る。plan がなければ error の形（08 §8.1）。"""
    status = ERROR if plan is None else FAILED if collector.has_code(CHECK_FAILED_CODE) else PASSED
    current = current_phase(plan) if plan is not None else None
    result: dict[str, Any] = {
        "schemaVersion": "1.0",
        "tool": "bitz-sdd",
        "toolVersion": __version__,
        "operation": NEXT_OPERATION if next_only else STATUS_OPERATION,
        "status": status,
        "plan": plan_row(plan) if plan is not None else None,
        "currentPhase": current["id"] if current is not None else None,
    }
    if not next_only:
        result["phases"] = phases or []
    result["nextTasks"] = [{"id": task.id, "path": task.path} for task in next_tasks or []]
    if next_only:
        result["nextTasksReason"] = reason
        result["otherTasks"] = other_tasks or []
    result["diagnostics"] = collector.as_json()
    return PlanResult(result, STATUS_EXIT[status])


def plan_row(plan: PlanDocument) -> dict[str, Any]:
    return {"id": plan.id, "path": plan.path, "status": plan.frontmatter["status"]}


def run_plan(
    start: Path, plan_id: str, next_only: bool, base: str | None, schemas: Schemas, environment: Mapping[str, str]
) -> PlanResult:
    # 1と2. ワークスペース、Core、lint（同じプロセスの中で行う）
    session = run_lint_session(start, base, schemas, environment)
    collector = session.collector
    evaluator = session.evaluator
    if evaluator is None:
        return _result(collector, next_only)

    # 3. 対象の PLAN
    plan = target_plan(evaluator.context.plans, plan_id, collector)
    if plan is None:
        return _result(collector, next_only)

    # 4. 段階と条件
    evaluator.lint_clean = not collector.has_severity("error")
    next_tasks = evaluator.next_tasks(plan)
    if next_only:
        reason, others = _other_tasks(evaluator, plan, next_tasks, collector.has_code(CHECK_FAILED_CODE))
        return _result(collector, next_only, plan, None, next_tasks, reason, others)
    return _result(collector, next_only, plan, [phase_result(evaluator, plan, phase) for phase in plan.phases], next_tasks)


def _other_tasks(
    evaluator: Evaluator, plan: PlanDocument, next_tasks: list[CoreDocument], check_failed: bool
) -> tuple[str | None, list[dict[str, Any]]]:
    """着手できる TASK がない理由（あれば None）と、着手できない TASK（08 §8.2）。"""
    schemas = evaluator.schemas
    phase = current_phase(plan)
    if check_failed:
        return CORE_CHECK_FAILED, []
    if plan.frontmatter["status"] not in schemas.next_tasks_plan_statuses:
        return PLAN_NOT_ACTIVE, []
    if phase is None:
        return ALL_PHASES_PASSED, []

    members = evaluator.members(plan, phase["id"])
    ready = {task.path for task in next_tasks}
    rows = [
        _other_task(task, INVALID_EXTENSION if task.path not in evaluator.context.valid_tasks else PHASE_UNKNOWN)
        for task in members.unbound
    ]
    for task in members.tasks:
        if task.path in ready:
            continue
        if task.status == schemas.open_task_status:
            rows.append(_other_task(task, REQUIRES_OPEN, evaluator.pending_requires(task)))
        else:
            rows.append(_other_task(task, str(task.status)))
    rows.sort(key=lambda row: (row["id"], row["path"]))

    statuses = {task.status for task in members.tasks}
    if next_tasks:
        reason = None
    elif not members.tasks:
        reason = NO_TASKS
    elif schemas.open_task_status in statuses:
        reason = TASKS_WAITING
    elif members.unbound or statuses != {schemas.task_done_status}:
        reason = TASKS_CLOSED
    else:
        reason = TASKS_DONE
    return reason, rows


def _other_task(task: CoreDocument, reason: str, requires: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"id": str(task.id), "path": task.path, "reason": reason, "requires": requires or []}


def phase_result(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any]) -> dict[str, Any]:
    outcomes = [evaluator.condition(plan, phase, condition, in_lint=False) for condition in phase["exit"]]
    changes: list[dict[str, Any]] | None = None  # 検査の変更を判定できなければ、TASK の有無によらず null
    if evaluator.check_changes() is not None:
        tasks = evaluator.phase_tasks(plan, phase)
        pairs = sorted({(str(task.id), path) for task in tasks for path in evaluator.task_check_changes(task)})
        changes = [{"task": task_id, "path": path} for task_id, path in pairs]
    return {
        "id": phase["id"],
        "title": phase["title"],
        "passed": has_pass_record(phase),
        "passable": evaluator.passable(plan, phase, outcomes),
        "tasks": task_rows(evaluator, plan, phase),
        "conditions": condition_rows(outcomes),
        "checkChanges": changes,
        "exitChanged": evaluator.exit_changed(plan, phase),
    }


def task_rows(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"id": task.id, "path": task.path, "status": task.status, "display": display(evaluator, task)}
        for task in evaluator.phase_tasks(plan, phase)
    ]


def condition_rows(outcomes: list[ConditionOutcome]) -> list[dict[str, Any]]:
    conditions: list[dict[str, Any]] = []
    for item in outcomes:
        row: dict[str, Any] = {
            "kind": item.kind,
            "blocking": item.blocking,
            "result": item.outcome.result,
            # 同じ理由（帯の要素どうしで重なるもの）は1つにまとめる
            "reasons": list(dict.fromkeys(item.outcome.reasons)),
        }
        if item.review is not None:
            row["review"] = item.review
        conditions.append(row)
    return conditions


def display(evaluator: Evaluator, task: CoreDocument) -> str:
    """TASK の表示（08 §8.3）。"""
    schemas = evaluator.schemas
    if task.status == schemas.task_done_status:
        return DISPLAY_DONE
    if task.status != schemas.open_task_status:
        return DISPLAY_CANCELLED
    last: str | None = None
    for journal in evaluator.context.journals.journals:
        if journal.task_id == task.id and journal.content is not None:
            for record in journal.content.records:
                value = record.items.get(schemas.journal_status_item)
                if value in schemas.journal_statuses:
                    last = value
    return resolve_open_task_display(
        last,
        closed_allowed_statuses=schemas.journal_closed_allowed_statuses,
        not_started_display=DISPLAY_NOT_STARTED,
    )
