"""`PLAN-REGRESSION` と `PLAN-CHECK-CHANGED` の lint の規則（spec/08_plan_status.md §7）。"""

from __future__ import annotations

from bitz_sdd.diagnostics import Collector
from bitz_sdd.plan_eval import (
    FAILED,
    PHASE_CONDITION,
    QUALITY_CONDITION,
    SPEC_CONDITION,
    STALE,
    TASKS_CONDITION,
    VERIFY_CONDITION,
    Evaluator,
    current_phase,
    has_pass_record,
)
from bitz_sdd.plans import PLAN, PlanDocument

# lint の中で評価する条件。check と lint は自分を呼ぶ循環になり、manual と review は人の判断なので評価しない
REGRESSION_CONDITIONS = frozenset({TASKS_CONDITION, SPEC_CONDITION, VERIFY_CONDITION, QUALITY_CONDITION, PHASE_CONDITION})


class PlanStatusRules:
    def __init__(self, evaluator: Evaluator, collector: Collector):
        self.evaluator = evaluator
        self.collector = collector
        self.schemas = evaluator.schemas

    def run(self) -> None:
        for plan in self.evaluator.context.plans.usable(PLAN):
            status = plan.frontmatter["status"]
            if status in self.schemas.regression_plan_statuses:
                self.regression(plan)
            before = self.evaluator.base_plans().get(plan.id)
            before_status = before.frontmatter["status"] if before is not None else None
            if (
                status in self.schemas.check_changed_plan_statuses
                # 1つの変更の中で PLAN を done か cancelled にしながら、検査や exit を緩めた場合にも知らせる
                or before_status in self.schemas.check_changed_base_plan_statuses
            ):
                self.check_changed(plan)

    def regression(self, plan: PlanDocument) -> None:
        problems: list[str] = []
        for phase in plan.phases:
            if not has_pass_record(phase):
                continue
            for condition in phase["exit"]:
                if not REGRESSION_CONDITIONS.issuperset(condition):
                    continue
                found = self.evaluator.condition(plan, phase, condition, in_lint=True)
                if found.outcome.result in (FAILED, STALE):
                    problems.append(f"{phase['id']} の {found.kind} が {found.outcome.result}")
        if problems:
            self.collector.add("PLAN-REGRESSION", plan.path, "通過を記録した段階の条件が、今は満たされない: " + "、".join(problems))

    def check_changed(self, plan: PlanDocument) -> None:
        """判定できない部分は警告にしない（`plan status` の null と `EXT-BASE-UNAVAILABLE` で知らせる）。"""
        current = current_phase(plan)
        problems: list[str] = []
        for phase in plan.phases:
            if not has_pass_record(phase) and phase is not current:
                continue
            if self.evaluator.exit_changed(plan, phase) is True:
                problems.append(f"{phase['id']} の exit が変わった")
            for task in self.evaluator.phase_tasks(plan, phase):
                problems += [f"{task.id} の範囲の {path}" for path in self.evaluator.task_check_changes(task)]
        if problems:
            self.collector.add("PLAN-CHECK-CHANGED", plan.path, "段階の検査が基準版から変わった: " + "、".join(problems))
