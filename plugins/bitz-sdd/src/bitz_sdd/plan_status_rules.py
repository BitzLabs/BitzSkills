"""`PLAN-REGRESSION` と `PLAN-CHECK-CHANGED` の lint の規則（spec/08_plan_status.md §7）。"""

from __future__ import annotations

from typing import Any

from bitz_sdd.coredocs import CoreDocument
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
from bitz_sdd.task_rules import X_RISK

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
        stale_verify = stale_evidence = False
        for phase in plan.phases:
            if not has_pass_record(phase):
                continue
            hits: list[str] = []
            for condition in phase["exit"]:
                if not REGRESSION_CONDITIONS.issuperset(condition):
                    continue
                found = self.evaluator.condition(plan, phase, condition, in_lint=True)
                if found.outcome.result in (FAILED, STALE):
                    hits.append(f"{found.kind} が {found.outcome.result}")
                    verify_tasks, evidence_tasks = self._verified_tasks(plan, phase, condition)
                    stale_verify |= any(self.evaluator.verify(task).result == STALE for task in verify_tasks)
                    stale_evidence |= any(self.evaluator.required_evidence(task).result == STALE for task in evidence_tasks)
            if hits:
                problems.append(f"{phase['id']} の {'、'.join(hits)}")
        if not problems:
            return
        message = "通過を記録した段階の条件が、今は満たされない: " + "。".join(problems) + "。"
        if stale_verify:
            message += (
                f"古い verify の記録は、変更をコミットしてから、ワークスペースのルートで `bitz-sdd record verify --plan {plan.id} --all-phases` を実行して採り直す"
                "（main の取り込みなど、自分の変更でない変更でも記録は古くなる）。"
            )
        if stale_evidence:
            message += "品質の証拠が古い TASK は、verify の記録を採り直しても直らないので、証拠を集め直してレビューの記録（review.json）を更新する。"
        self.collector.add("PLAN-REGRESSION", plan.path, message)

    def _verified_tasks(
        self, plan: PlanDocument, phase: dict[str, Any], condition: dict[str, Any]
    ) -> tuple[list[CoreDocument], list[CoreDocument]]:
        """条件の評価で 08 §5.1 を当てた TASK と、品質の証拠（§5.2 の (e)）を求めた TASK。"""
        ((kind, value),) = condition.items()
        evaluator = self.evaluator
        if evaluator.context.core_documents is None:
            return [], []
        if kind == VERIFY_CONDITION:
            if "ids" not in value:
                return list(evaluator.phase_tasks(plan, phase)), []
            found = (evaluator.now.single_task(task_id) for task_id in value["ids"])
            return [task for task in found if task is not None], []
        if kind == QUALITY_CONDITION:
            tasks = evaluator.phase_tasks(plan, phase)
            return (
                [task for task in tasks if task.frontmatter.get(X_RISK) in self.schemas.verify_bands],
                [task for task in tasks if task.frontmatter.get(X_RISK) in self.schemas.independent_bands],
            )
        return [], []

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
