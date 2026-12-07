"""TASK の拡張のフィールドと、PLAN との対応、リスクの帯の lint の規則（spec/07_plan.md §5〜§7）。Core の文書を読めた場合だけ行う。"""

from __future__ import annotations

from typing import Any

from bitz_sdd.basever import BaseSnapshot
from bitz_sdd.config import ExtensionConfig
from bitz_sdd.coredocs import TASKS, CoreDocument, read_core_text
from bitz_sdd.diagnostics import Collector
from bitz_sdd.plans import PLAN, PlanDocument, PlansScan
from bitz_sdd.schemas import Schemas

X_PLAN = "x-plan"
X_PHASE = "x-phase"
X_RISK = "x-risk"
X_RISK_DOWNGRADE = "x-risk-downgrade"
CHANGES = "changes"


def overlaps(first: str, second: str) -> bool:
    """2つのパスが重なるか（07_plan §6.1）。末尾の / を1つずつ除き、等しいか、一方が他方と / で始まれば重なる。"""
    a = first[:-1] if first.endswith("/") else first
    b = second[:-1] if second.endswith("/") else second
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def requires_of(schemas: Schemas, frontmatter: dict[str, Any]) -> list[str]:
    """TASK の relations.requires のうち、TASK の ID の字句に合う値（07_plan §5）。"""
    relations = frontmatter.get("relations")
    values = relations.get("requires") if isinstance(relations, dict) else None
    if not isinstance(values, list):
        return []
    return [value for value in values if isinstance(value, str) and schemas.task_id_re.fullmatch(value)]


def changes_of(frontmatter: dict[str, Any]) -> list[str]:
    values = frontmatter.get(CHANGES)
    return [value for value in values if isinstance(value, str)] if isinstance(values, list) else []


class TaskRules:
    def __init__(
        self,
        schemas: Schemas,
        collector: Collector,
        config: ExtensionConfig,
        plans: PlansScan,
        core_documents: list[CoreDocument],
        snapshot: BaseSnapshot | None,
    ):
        self.schemas = schemas
        self.collector = collector
        self.config = config
        self.plans = plans
        self.snapshot = snapshot
        self.tasks = [document for document in core_documents if document.directory == TASKS]
        self.valid: dict[str, bool] = {}  # TASK のパス → 拡張のフィールドがスキーマに合うか
        self.plan_ids = plans.ids(PLAN)
        self.usable_plans: dict[str, list[PlanDocument]] = {}
        for plan in plans.usable(PLAN):
            self.usable_plans.setdefault(plan.id, []).append(plan)

    def add(self, code: str, path: str, message: str) -> None:
        self.collector.add(code, path, message)

    def rank(self, band: str) -> int:
        return self.schemas.band_order.index(band)

    def downgrade_complete(self, frontmatter: dict[str, Any]) -> bool:
        """x-risk-downgrade の3つのキーがそろっているか（07_plan §5）。"""
        value = frontmatter.get(X_RISK_DOWNGRADE)
        return isinstance(value, dict) and all(key in value for key in self.schemas.downgrade_keys)

    def floor(self, frontmatter: dict[str, Any]) -> str | None:
        """最低帯（重なる riskFloors の項目の band のうち、最も高いもの。07_plan §6.1）。"""
        changes = changes_of(frontmatter)
        bands = [
            entry["band"]
            for entry in self.config.risk_floors
            if any(overlaps(change, path) for change in changes for path in entry.get("paths", []) if isinstance(path, str))
        ]
        bands = [band for band in bands if band in self.schemas.band_order]
        return max(bands, key=self.rank) if bands else None

    def single_plan(self, plan_id: str) -> PlanDocument | None:
        candidates = self.usable_plans.get(plan_id, [])
        return candidates[0] if len(candidates) == 1 else None

    def run(self) -> None:
        for task in self.tasks:
            errors = list(self.schemas.task_extension_validator.iter_errors(task.frontmatter))
            self.valid[task.path] = not errors
            if errors:
                self.add("TASK-EXT-INVALID", task.path, "TASK の拡張のフィールド（x-plan、x-phase、x-risk、x-risk-downgrade）がスキーマに合わない")
        base_risks = self.base_risks()
        open_status = self.schemas.open_task_status
        for task in self.tasks:
            if not self.valid[task.path]:
                continue
            frontmatter = task.frontmatter
            is_open = task.status == open_status
            plan_id = frontmatter.get(X_PLAN)
            risk = frontmatter.get(X_RISK)
            if isinstance(plan_id, str):
                self.plan_rules(task, plan_id, is_open, risk)
            floor = self.floor(frontmatter)
            if is_open and plan_id is None and floor is not None and risk is None:
                self.add("TASK-RISK-REQUIRED", task.path, f"変更の範囲に最低帯 {floor} があるので、x-risk が要る")
            if (
                is_open
                and isinstance(risk, str)
                and floor is not None
                and self.rank(risk) < self.rank(floor)
                and not self.downgrade_complete(frontmatter)
            ):
                self.add("TASK-RISK-FLOOR", task.path, f"x-risk の {risk} が最低帯 {floor} より低く、x-risk-downgrade がそろっていない")
            before = base_risks.get(task.id) if task.id is not None else None
            if before is not None and (risk is None or self.rank(risk) < self.rank(before)) and not self.downgrade_complete(frontmatter):
                self.add("TASK-RISK-LOWERED", task.path, f"基準版の x-risk の {before} を下げたか消したが、x-risk-downgrade がそろっていない")

    def plan_rules(self, task: CoreDocument, plan_id: str, is_open: bool, risk: Any) -> None:
        frontmatter = task.frontmatter
        phase = frontmatter.get(X_PHASE)
        if plan_id not in self.plan_ids:
            self.add("TASK-PLAN-MISSING", task.path, f"x-plan の参照先 {plan_id} がない")
        plan = self.single_plan(plan_id)
        if plan is not None and phase not in plan.phase_ids():
            self.add("PLAN-PHASE-UNKNOWN", task.path, f"{plan_id} の段階に x-phase の {phase} がない")
        if is_open and risk is None:
            self.add("PLAN-RISK", task.path, "PLAN に属する open の TASK に x-risk がない")
        if plan is None:
            return
        order = plan.phase_ids()
        if phase not in order:
            return
        for required in requires_of(self.schemas, frontmatter):
            for other in self.tasks:
                if other.id != required or not self.valid[other.path]:
                    continue
                other_phase = other.frontmatter.get(X_PHASE)
                if other.frontmatter.get(X_PLAN) != plan_id or other_phase not in order:
                    continue
                if order.index(other_phase) > order.index(phase):
                    self.add("PLAN-ORDER", task.path, f"先行の {required} の段階 {other_phase} が、自分の段階 {phase} より後にある")

    def base_risks(self) -> dict[str, str]:
        """基準版の TASK の id → x-risk（同じ id の文書がちょうど1つで、x-risk が帯の値の場合だけ。07_plan §6.2）。"""
        if self.snapshot is None:
            return {}
        found: dict[str, list[Any]] = {}
        for data in self.snapshot.tasks.values():
            document = read_core_text(data)
            if document is None:
                continue
            identifier = document.frontmatter.get("id")
            if isinstance(identifier, str):
                found.setdefault(identifier, []).append(document.frontmatter.get(X_RISK))
        return {
            identifier: risks[0]
            for identifier, risks in found.items()
            if len(risks) == 1 and isinstance(risks[0], str) and risks[0] in self.schemas.band_order
        }
