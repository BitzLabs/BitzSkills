"""MS と PLAN の lint の規則（spec/06_ms.md §5、§6、spec/07_plan.md §1、§2、§4、§7）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from bitz_sdd.basever import BaseSnapshot
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.diagnostics import Collector
from bitz_sdd.graph import cyclic_nodes
from bitz_sdd.notes import NotesScan
from bitz_sdd.plans import MS, PASSED_KEY, PLAN, SCHEMA_CODES, PlanDocument, PlansScan, base_status, classify_name, id_of
from bitz_sdd.schemas import Schemas
from bitz_sdd.suggestions import Suggester, add_broken_links

# 通過の条件のキーと、参照先を持つ値のキー（07_plan §3.1）
CONDITION_TASKS = "tasks"
CONDITION_SPEC = "spec"
CONDITION_VERIFY = "verify"
CONDITION_PHASE = "phase"


class MsPlanRules:
    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        collector: Collector,
        plans: PlansScan,
        notes: NotesScan,
        core_documents: list[CoreDocument] | None,
        snapshot: BaseSnapshot | None,
        suggester: Suggester | None = None,
    ):
        self.schemas = schemas
        self.suggester = suggester
        self.root = root
        self.collector = collector
        self.plans = plans
        self.notes = notes
        self.core_documents = core_documents
        self.snapshot = snapshot
        self.core_ids = {d.id for d in core_documents if d.id is not None} if core_documents is not None else set()
        self.ms_ids = plans.ids(MS)
        self.plan_ids = plans.ids(PLAN)
        self.usable_ms_by_id = _group(plans.usable(MS))
        self.usable_plans_by_id = _group(plans.usable(PLAN))

    def add(self, code: str, path: str | None, message: str, line: int | None = None) -> None:
        self.collector.add(code, path, message, line)

    def run(self) -> None:
        for path in self.plans.unknown:
            self.add("PLANS-FILE-UNKNOWN", path, f"{self.schemas.plans_dir}/ の直下の、MS でも PLAN でもないエントリ")
        self.collector.extend(self.plans.diagnostics)
        for kind in (MS, PLAN):
            for identifier, documents in sorted(self.plans.by_id(kind).items()):
                if len(documents) > 1:
                    for document in documents:
                        self.add("EXT-ID-DUPLICATE", document.path, f"{kind} の ID {identifier} が {len(documents)} つのファイルで重複している")
        for document in self.plans.documents:
            if document.document is None:
                continue
            for code, message in sorted(document.violations.items()):
                self.add(code, document.path, message)
            for message in document.h1:
                self.add(SCHEMA_CODES[document.kind], document.path, message)
            add_broken_links(self.schemas, self.root, self.collector, document.path, document.body(self.schemas), self.suggester)
        for ms in self.plans.usable(MS):
            self.ms_rules(ms)
            self.related(ms)
        self.ms_cycles()
        for plan in self.plans.usable(PLAN):
            self.plan_rules(plan)
            self.related(plan)

    # 06 §5、07 §7 の EXT-RELATED-MISSING

    def related(self, document: PlanDocument) -> None:
        for value in document.relation("related"):
            schemas = self.schemas
            if schemas.note_id_re.fullmatch(value):
                exists: bool | None = value in self.notes.ids()
            elif schemas.ms_id_re.fullmatch(value):
                exists = value in self.ms_ids
            elif schemas.plan_id_re.fullmatch(value):
                exists = value in self.plan_ids
            elif self.core_documents is not None:
                exists = value in self.core_ids
            else:
                exists = None  # Core の文書を読めない
            if exists is False:
                self.add("EXT-RELATED-MISSING", document.path, f"relations.related の参照先 {value} がない")

    # 06 §4、07 §4

    def transition(self, document: PlanDocument) -> None:
        if self.snapshot is None:
            return
        candidates = [
            name
            for name in self.snapshot.plans
            if classify_name(self.schemas, name) == document.kind and id_of(self.schemas, document.kind, name) == document.id
        ]
        if len(candidates) != 1:
            return
        before = base_status(self.schemas, document.kind, self.snapshot.plans[candidates[0]])
        if before is None:
            return
        now = document.frontmatter["status"]
        transitions = self.schemas.ms_transitions if document.kind == MS else self.schemas.plan_transitions
        if now not in transitions.get(before, []):
            self.add(f"{document.kind}-TRANSITION", document.path, f"基準版の {before} から {now} への遷移は許さない")

    # 06 §5、§6

    def ms_order_target(self, ms: PlanDocument) -> None:
        if ms.target is None:
            return
        for value in ms.relation("after"):
            for before in self.usable_ms_by_id.get(value, []):
                if before.target is not None and before.target.start > ms.target.end:
                    self.add("MS-ORDER-TARGET", ms.path, f"先行の {value} の目標の時期が、自分の目標の時期より後である")

    def ms_rules(self, ms: PlanDocument) -> None:
        for value in ms.relation("after"):
            if value not in self.ms_ids:
                self.add("MS-AFTER-MISSING", ms.path, f"relations.after の参照先 {value} がない")
        self.ms_order_target(ms)
        self.transition(ms)
        if ms.frontmatter["status"] == self.schemas.ms_done_status:
            serving = [
                plan
                for plan in self.plans.usable(PLAN)
                if ms.id in plan.relation("serves") and plan.frontmatter["status"] != self.schemas.plan_cancelled_status
            ]
            if any(PASSED_KEY not in plan.phases[-1] for plan in serving):
                self.add("MS-DONE", ms.path, "仕える PLAN の最後の段階に通過の記録がない")

    def ms_cycles(self) -> None:
        edges: dict[str, set[str]] = {}
        for ms in self.plans.usable(MS):
            edges.setdefault(ms.id, set()).update(ms.relation("after"))
        cyclic = cyclic_nodes({node: sorted(targets) for node, targets in edges.items()})
        for ms in self.plans.usable(MS):
            if ms.id in cyclic:
                self.add("MS-ORDER-CYCLE", ms.path, f"relations.after が循環している（{ms.id}）")

    # 07 §7

    def plan_rules(self, plan: PlanDocument) -> None:
        self.transition(plan)
        for value in plan.relation("serves"):
            if value not in self.ms_ids:
                self.add("PLAN-SERVES-MISSING", plan.path, f"relations.serves の参照先 {value} がない")
        for missing in self.exit_reference_problems(plan):
            self.add("PLAN-EXIT-REF", plan.path, f"通過の条件の参照先がない: {missing}")
        passed = [PASSED_KEY in phase for phase in plan.phases]
        if any(passed[index] and not all(passed[:index]) for index in range(len(passed))):
            self.add("PLAN-PASS-ORDER", plan.path, "通過の記録を持つ段階より前に、通過の記録のない段階がある")
        if plan.frontmatter["status"] == self.schemas.plan_done_status and not all(passed):
            self.add("PLAN-DONE", plan.path, "done の PLAN に、通過の記録のない段階がある")

    def exit_reference_problems(self, plan: PlanDocument) -> list[str]:
        problems: list[str] = []
        for phase in plan.phases:
            for condition in phase.get("exit", []):
                if not isinstance(condition, dict):
                    continue
                for key, value in condition.items():
                    problems.extend(self._condition_problems(key, value))
        return problems

    def _core_missing(self, identifiers: list[Any]) -> list[str]:
        if self.core_documents is None:
            return []
        return [value for value in identifiers if isinstance(value, str) and value not in self.core_ids]

    def _condition_problems(self, key: str, value: Any) -> list[str]:
        if not isinstance(value, dict):
            return []
        if key in (CONDITION_TASKS, CONDITION_VERIFY):
            identifiers = value.get("ids")
            return self._core_missing(identifiers) if isinstance(identifiers, list) else []
        if key == CONDITION_SPEC:
            return self._core_missing([value.get("id")])
        if key == CONDITION_PHASE:
            target_plan, target_phase = value.get("plan"), value.get("phase")
            if target_plan not in self.plan_ids:
                return [str(target_plan)]
            usable = self.usable_plans_by_id.get(target_plan, [])
            if usable and not any(target_phase in candidate.phase_ids() for candidate in usable):
                return [f"{target_plan} の {target_phase}"]
        return []


def exit_references(plan: PlanDocument) -> list[str]:
    """値を使える PLAN の通過の条件の参照先（07_plan §3.1 の「参照」）を、段階と条件の順に返す。

    `tasks` と `verify` の `ids` の各値、`spec` の `id`、`phase` の `plan` である（11_links §3.1 の `exit`）。
    """
    found: list[str] = []
    for phase in plan.phases:
        for condition in phase.get("exit", []):
            if not isinstance(condition, dict):
                continue
            for key, value in condition.items():
                if not isinstance(value, dict):
                    continue
                if key in (CONDITION_TASKS, CONDITION_VERIFY) and isinstance(value.get("ids"), list):
                    found.extend(item for item in value["ids"] if isinstance(item, str))
                elif key == CONDITION_SPEC and isinstance(value.get("id"), str):
                    found.append(value["id"])
                elif key == CONDITION_PHASE and isinstance(value.get("plan"), str):
                    found.append(value["plan"])
    return found


def _group(documents: list[PlanDocument]) -> dict[str, list[PlanDocument]]:
    result: dict[str, list[PlanDocument]] = {}
    for document in documents:
        result.setdefault(document.id, []).append(document)
    return result
