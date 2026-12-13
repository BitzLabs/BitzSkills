"""`bitz-sdd plan status` と `bitz-sdd plan next`（spec/08_plan_status.md §1、§8）。記録を読むだけで、書かない。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import __version__
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.diagnostics import STATUS_EXIT, Collector
from bitz_sdd.lint import run_lint_session
from bitz_sdd.plan_eval import Evaluator, current_phase, has_pass_record
from bitz_sdd.plans import PLAN, PlanDocument
from bitz_sdd.schemas import Schemas

STATUS_OPERATION = "plan-status"
NEXT_OPERATION = "plan-next"
DISPLAY_NOT_STARTED = "未着手"
DISPLAY_DONE = "完了"
DISPLAY_CANCELLED = "取りやめ"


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
) -> PlanResult:
    """結果を作る。plan がなければ error の形（08 §8.1）。"""
    status = "passed" if plan is not None else "error"
    current = current_phase(plan) if plan is not None else None
    result: dict[str, Any] = {
        "schemaVersion": "1.0",
        "tool": "bitz-sdd",
        "toolVersion": __version__,
        "operation": NEXT_OPERATION if next_only else STATUS_OPERATION,
        "status": status,
        "plan": {"id": plan.id, "path": plan.path, "status": plan.frontmatter["status"]} if plan is not None else None,
        "currentPhase": current["id"] if current is not None else None,
    }
    if not next_only:
        result["phases"] = phases or []
    result["nextTasks"] = [{"id": task.id, "path": task.path} for task in next_tasks or []]
    result["diagnostics"] = collector.as_json()
    return PlanResult(result, STATUS_EXIT[status])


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
    candidates = evaluator.context.plans.by_id(PLAN).get(plan_id, [])
    if len(candidates) != 1 or not candidates[0].usable:
        if not candidates:
            collector.add("EXT-PLAN-UNAVAILABLE", None, f"{plan_id} の PLAN ファイルがない")
        for candidate in candidates:
            reason = "同じ ID の PLAN ファイルが2つ以上ある" if len(candidates) > 1 else "PLAN ファイルの値を使えない"
            collector.add("EXT-PLAN-UNAVAILABLE", candidate.path, reason)
        return _result(collector, next_only)
    plan = candidates[0]

    # 4. 段階と条件
    evaluator.lint_clean = not collector.has_severity("error")
    phases = [] if next_only else [phase_result(evaluator, plan, phase) for phase in plan.phases]
    return _result(collector, next_only, plan, phases, evaluator.next_tasks(plan))


def phase_result(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any]) -> dict[str, Any]:
    tasks = evaluator.phase_tasks(plan, phase)
    outcomes = [evaluator.condition(plan, phase, condition, in_lint=False) for condition in phase["exit"]]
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
    changes: list[dict[str, Any]] | None = None  # 検査の変更を判定できなければ、TASK の有無によらず null
    if evaluator.check_changes() is not None:
        pairs = sorted({(str(task.id), path) for task in tasks for path in evaluator.task_check_changes(task)})
        changes = [{"task": task_id, "path": path} for task_id, path in pairs]
    return {
        "id": phase["id"],
        "title": phase["title"],
        "passed": has_pass_record(phase),
        "passable": evaluator.passable(plan, phase, outcomes),
        "tasks": [
            {"id": task.id, "path": task.path, "status": task.status, "display": display(evaluator, task)} for task in tasks
        ],
        "conditions": conditions,
        "checkChanges": changes,
        "exitChanged": evaluator.exit_changed(plan, phase),
    }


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
    return DISPLAY_NOT_STARTED if last is None or last == schemas.journal_correction_status else last
