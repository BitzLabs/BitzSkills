"""PLAN の通過の条件の評価と、検査の保護（spec/08_plan_status.md §2、§4〜§6）。

lint の規則（§7）と `plan status`、`plan next` が、同じ評価器を使う。変えたパスの集合と記録は、1回の実行の中で使い回す。
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import gitutil
from bitz_sdd.basever import BaseSnapshot
from bitz_sdd.changes import ChangeSets
from bitz_sdd.config import ExtensionConfig, parse_config
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.coreversion import CommitVersions, CoreVersion, DocumentParser, addresses_of, test_paths_of
from bitz_sdd.evidence_revalidation import RevalidationInput, evaluate_revalidation
from bitz_sdd.journal import JournalScan
from bitz_sdd.paths import RealPaths, RelatedPaths, self_and_ancestors, strip_slash
from bitz_sdd.plans import PASSED_KEY, PLAN, PlanDocument, PlansScan, single_plans
from bitz_sdd.records import RecordReader
from bitz_sdd.schemas import Schemas
from bitz_sdd.task_rules import X_PHASE, X_PLAN, X_RISK, extension_is_valid, requires_of

PASSED = "passed"
FAILED = "failed"
UNKNOWN = "unknown"
STALE = "stale"

# 通過の条件のキー（07_plan §3.1）
TASKS_CONDITION = "tasks"
SPEC_CONDITION = "spec"
CHECK_CONDITION = "check"
LINT_CONDITION = "lint"
VERIFY_CONDITION = "verify"
QUALITY_CONDITION = "quality"
REVIEW_CONDITION = "review"
PHASE_CONDITION = "phase"
MANUAL_CONDITION = "manual"

REQUIREMENTS = "requirements"
TECHNICAL = "technical"


@dataclass(frozen=True)
class Outcome:
    result: str
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class ConditionOutcome:
    kind: str
    outcome: Outcome
    review: list[dict[str, Any]] | None = None  # review の条件だけ

    @property
    def blocking(self) -> bool:
        return self.kind != REVIEW_CONDITION


@dataclass
class EvaluationContext:
    """1回の実行の入力。"""

    schemas: Schemas
    root: Path
    config: ExtensionConfig
    plans: PlansScan
    journals: JournalScan
    core_documents: list[CoreDocument] | None  # None なら Core の文書を読めない
    valid_tasks: set[str]  # TASK-EXT-INVALID でない TASK の文書のパス
    snapshot: BaseSnapshot | None  # None なら基準版を使えない
    check: bool | None  # Core の check が通過状態か。None なら起動できないか JSON を読めない


def has_pass_record(phase: dict[str, Any]) -> bool:
    """通過の記録がある段階か（07_plan §2。`passed` のキーの有無だけを見る）。"""
    return PASSED_KEY in phase


def current_phase(plan: PlanDocument) -> dict[str, Any] | None:
    """今の段階（通過の記録がない最初の段階。08 §4）。"""
    return next((phase for phase in plan.phases if not has_pass_record(phase)), None)


def phase_of(plan: PlanDocument, phase_id: str) -> dict[str, Any] | None:
    return next((phase for phase in plan.phases if phase["id"] == phase_id), None)


@dataclass(frozen=True)
class Members:
    """ある版の、段階の TASK と、その段階に unknown を加える「段階に結び付けられない TASK」（08 §2.1）。"""

    tasks: tuple[CoreDocument, ...] = ()  # id、パスの順
    unbound: tuple[CoreDocument, ...] = ()

    @property
    def all(self) -> tuple[CoreDocument, ...]:
        return (*self.tasks, *self.unbound)


@dataclass(frozen=True)
class Staleness:
    """記録のコミットから見た、TASK の検証対象と関係するパスの変更（08 §3.1）。"""

    stale: bool | None  # None なら判定できない
    reason: str = ""  # 古い理由、または判定できない理由
    nested: tuple[str, ...] = ()  # 除いた変更のうち、関係するパスに当たるものがある入れ子のワークスペースのルート


class Evaluator:
    def __init__(self, context: EvaluationContext):
        self.context = context
        self.schemas = context.schemas
        self.changes = ChangeSets(context.root, context.schemas)
        self.records = RecordReader(context.root, context.schemas)
        self.real_paths = RealPaths(context.root)
        self.lint_clean: bool | None = None  # plan status だけが、lint の後に入れる
        parser = DocumentParser()
        self.commits = CommitVersions(context.root, parser)
        # 今の版の Core の文書。読めない場合（None）は、文書が1つもないものとして段階の TASK を空にし、条件の側で unknown にする
        self.now = CoreVersion(context.core_documents or [])
        # 基準版の Core の文書。基準版を使えない場合（None）と、空の基準版を区別する
        self.before = parser.version(context.snapshot.core_contents()) if context.snapshot is not None else None
        self.usable_plans: dict[str, list[PlanDocument]] = {}
        for plan in context.plans.usable(PLAN):
            self.usable_plans.setdefault(plan.id, []).append(plan)
        self._members: dict[tuple[bool, str], dict[str | None, Members]] = {}
        self._stale: dict[tuple[str, str], Staleness] = {}
        self._revalidated_stale: dict[tuple[str, str, str, tuple[str, ...]], Staleness] = {}
        self._declared: dict[str, RelatedPaths] = {}
        self._verify: dict[str, Outcome] = {}
        self._evidence: dict[str, Outcome] = {}
        self._check_changes: tuple[str, ...] | None = None
        self._check_changes_known = False
        self._base_plans: dict[str, PlanDocument] | None = None

    # 08 §2

    def members(self, plan: PlanDocument, phase_id: str, *, base: bool = False) -> Members:
        """PLAN の段階の TASK と、その段階に結び付けられない TASK。base なら、基準版の PLAN と基準版の TASK で求める。"""
        key = (base, plan.path)
        if key not in self._members:
            version = self.before if base else self.now
            self._members[key] = self._bind(version, plan, base=base) if version is not None else {}
        found = self._members[key]
        # PLAN にない段階（基準版の PLAN になかった、今の段階など）には、すべての段階に加える TASK だけを返す
        return found.get(phase_id, found.get(None, Members()))

    def _bind(self, version: CoreVersion, plan: PlanDocument, *, base: bool) -> dict[str | None, Members]:
        phase_ids = plan.phase_ids()
        tasks: dict[str, list[CoreDocument]] = {phase_id: [] for phase_id in phase_ids}
        unbound: dict[str, list[CoreDocument]] = {phase_id: [] for phase_id in phase_ids}
        everywhere: list[CoreDocument] = []
        for task in sorted(version.tasks, key=lambda document: (document.id or "", document.path)):
            if task.frontmatter.get(X_PLAN) != plan.id:
                continue
            value = task.frontmatter.get(X_PHASE)
            phase_id = value if isinstance(value, str) and value in tasks else None
            if phase_id is None:
                everywhere.append(task)
            elif self._extension_is_valid(task, base=base) and task.id is not None:
                tasks[phase_id].append(task)
            else:
                unbound[phase_id].append(task)
        result: dict[str | None, Members] = {
            phase_id: Members(tuple(tasks[phase_id]), (*unbound[phase_id], *everywhere)) for phase_id in phase_ids
        }
        result[None] = Members(unbound=tuple(everywhere))
        return result

    def _extension_is_valid(self, task: CoreDocument, *, base: bool) -> bool:
        if not base:
            return task.path in self.context.valid_tasks
        return extension_is_valid(self.schemas, task.frontmatter)

    def phase_tasks(self, plan: PlanDocument, phase: dict[str, Any]) -> tuple[CoreDocument, ...]:
        """段階の TASK（id、パスの順。08 §2.1）。"""
        return self.members(plan, phase["id"]).tasks

    def staleness(self, task: CoreDocument, commit: str) -> Staleness:
        """記録のコミットから、検証対象か関係するパス（08 §2.2）が変わったか。"""
        key = (task.path, commit)
        if key not in self._stale:
            self._stale[key] = self._evaluate_staleness(task, commit)
        return self._stale[key]

    def _evaluate_staleness(self, task: CoreDocument, commit: str) -> Staleness:
        changed = self.changes.since(commit)
        if changed is None:
            return Staleness(None, f"記録のコミットからの変更を求められない（{self.changes.problem(commit)}）")
        version = self.commits.at(commit)
        if version is None:
            return Staleness(None, "記録のコミットの Core の文書を Git から取り出せない")
        then = version.single_task(str(task.id))
        if then is None:
            return Staleness(None, f"記録のコミットに {task.id} の文書がちょうど1つない")
        scope = self.real_paths.scope([*self.now.related_paths(task), *version.related_paths(then)])
        own = {task.path, then.path}  # TASK 自身の文書の変更は、changes が含んでいても数えない
        try:
            can_hit = self._can_hit(scope.related, own, commit)
        except gitutil.GitFailed as error:
            return Staleness(None, f"記録のコミットの木を Git から取り出せない（{gitutil.summary(str(error))}）")
        if not can_hit:
            return Staleness(None, "判定に使える範囲がない（何が変わっても当たらない範囲しかない）")
        related = scope.related
        nested = tuple(sorted({root for path, root in changed.nested if path not in own and related.hit(path)}))
        if any(path not in own and related.hit(path) for path in changed.paths):
            return Staleness(True, "関係するパスが変わった", nested)
        if set(addresses_of(task.frontmatter)) != set(addresses_of(then.frontmatter)):
            return Staleness(True, "relations.addresses の検証対象が変わった", nested)
        if scope.unresolved:
            names = "、".join(scope.unresolved)
            return Staleness(None, f"範囲のリンクの先か途中がワークスペースの外にあるか、循環しているか、読めない: {names}", nested)
        return Staleness(False, nested=nested)

    def _can_hit(self, related: RelatedPaths, own: set[str], commit: str) -> bool:
        """何かが変わったときに当たりうるパスが、1つでもあるか（08 §2.2）。"""
        return self._can_hit_all(related, own, (commit,))

    def _can_hit_all(self, related: RelatedPaths, own: set[str], commits: tuple[str, ...]) -> bool:
        """何かが変わったときに当たりうるパスが、1つでもあるか（複数コミットの共通入れ子除外に対応）。"""
        if related.everything:
            return True
        paths = {
            path
            for path in related.given
            if not self.changes.never_reported(path) and own.isdisjoint(self_and_ancestors(path))
        }
        return bool(paths - self.changes.nested_roots_all(commits, paths).keys())

    def _revalidated_staleness(self, task: CoreDocument, original_commit: str, revalidated: dict[str, Any]) -> Staleness:
        revalidated_commit = revalidated["commit"]
        checked_key = tuple(sorted(revalidated["checkedPaths"]))
        key = (task.path, original_commit, revalidated_commit, checked_key)
        if key not in self._revalidated_stale:
            self._revalidated_stale[key] = self._evaluate_revalidated_staleness(task, original_commit, revalidated)
        return self._revalidated_stale[key]

    def _revalidated_versions(
        self, task: CoreDocument, original_commit: str, revalidated_commit: str
    ) -> tuple[CoreVersion, CoreDocument, CoreVersion, CoreDocument] | Staleness:
        v0 = self.commits.at(original_commit)
        v1 = self.commits.at(revalidated_commit)
        if v0 is None or v1 is None:
            return Staleness(None, "記録または再確認のコミットの Core の文書を Git から取り出せない")
        t0 = v0.single_task(str(task.id))
        t1 = v1.single_task(str(task.id))
        if t0 is None or t1 is None:
            return Staleness(None, f"記録または再確認のコミットに {task.id} の文書がちょうど1つない")
        return v0, t0, v1, t1

    def _evaluate_revalidated_staleness(
        self, task: CoreDocument, original_commit: str, revalidated: dict[str, Any]
    ) -> Staleness:
        revalidated_commit = revalidated["commit"]
        nested_commits = (original_commit, revalidated_commit)
        between = self.changes.between(original_commit, revalidated_commit, nested_commits)
        if between is None:
            return Staleness(None, f"記録と再確認のコミット間の変更を求められない（{self.changes.between_problem(original_commit, revalidated_commit)}）")
        after = self.changes.since_with_nested(revalidated_commit, nested_commits)
        if after is None:
            return Staleness(None, f"再確認のコミットからの変更を求められない（{self.changes.problem(revalidated_commit)}）")
        versions = self._revalidated_versions(task, original_commit, revalidated_commit)
        if isinstance(versions, Staleness):
            return versions
        v0, t0, v1, t1 = versions
        try:
            is_ancestor = gitutil.is_ancestor(self.context.root, original_commit, revalidated_commit)
            scope = self.real_paths.scope([*self.now.related_paths(task), *v0.related_paths(t0), *v1.related_paths(t1)])
            own = {task.path, t0.path, t1.path}
            can_hit = self._can_hit_all(scope.related, own, nested_commits)
        except gitutil.GitFailed as error:
            return Staleness(None, f"再確認のコミットの履歴または木を Git から取得できない（{gitutil.summary(str(error))}）")
        if not can_hit:
            return Staleness(None, "判定に使える範囲がない（何が変わっても当たらない範囲しかない）")
        related = scope.related
        nested = tuple(sorted({root for cs in (between, after) for path, root in cs.nested if path not in own and related.hit(path)}))
        decision = evaluate_revalidation(
            RevalidationInput(
                original_commit=original_commit,
                revalidated_commit=revalidated_commit,
                is_ancestor=is_ancestor,
                addresses_c0=frozenset(addresses_of(t0.frontmatter)),
                addresses_c1=frozenset(addresses_of(t1.frontmatter)),
                addresses_now=frozenset(addresses_of(task.frontmatter)),
                between_related_changes=frozenset(path for path in between.paths if path not in own and related.hit(path)),
                checked_paths=frozenset(revalidated["checkedPaths"]),
                after_has_related_change=any(path not in own and related.hit(path) for path in after.paths),
                unresolved_links=scope.unresolved,
            )
        )
        return Staleness(decision.stale, decision.reason, nested)

    # 08 §5

    def combine(self, outcomes: Iterable[Outcome]) -> Outcome:
        """まとめの順でまとめる。0件なら unknown。"""
        outcomes = list(outcomes)
        if not outcomes:
            return Outcome(UNKNOWN, ("対象の TASK がない",))
        result = min((outcome.result for outcome in outcomes), key=self.schemas.result_precedence.index)
        return Outcome(result, tuple(reason for outcome in outcomes for reason in outcome.reasons))

    def combine_phase(self, plan: PlanDocument, phase: dict[str, Any], evaluate: Callable[[CoreDocument], Outcome]) -> Outcome:
        """段階の TASK についてまとめ、段階に結び付けられない TASK があれば unknown を1つ加える（08 §2.1）。"""
        members = self.members(plan, phase["id"])
        outcomes = [evaluate(task) for task in members.tasks]
        if members.unbound:
            names = "、".join(str(task.id) for task in members.unbound)
            outcomes.append(Outcome(UNKNOWN, (f"この PLAN を指すが、拡張のフィールドの誤りなどで段階に結び付けられない TASK がある: {names}",)))
        return self.combine(outcomes)

    def condition(
        self, plan: PlanDocument, phase: dict[str, Any], condition: dict[str, Any], *, in_lint: bool, human_elsewhere: bool = False
    ) -> ConditionOutcome:
        """通過の条件の1件を評価する。in_lint なら、quality の (a)(b)(g) を通過とみなす（08 §7）。

        human_elsewhere なら、人の確認を別に求めるものとして、quality の (g) だけを通過とみなす（10_plan_pass §4）。
        """
        ((kind, value),) = condition.items()
        if kind == REVIEW_CONDITION:
            return self._review(plan, phase)
        if kind == PHASE_CONDITION:
            outcome = self._phase(value)
        elif kind == MANUAL_CONDITION:
            outcome = self._manual(phase, value)
        elif kind == CHECK_CONDITION:
            outcome = self._check()
        elif kind == LINT_CONDITION:
            outcome = self._lint()
        elif self.context.core_documents is None:
            outcome = Outcome(UNKNOWN, ("Core の文書を読めない（Core の check --full が通過状態でない）",))
        elif kind == TASKS_CONDITION:
            outcome = self._tasks(plan, phase, value)
        elif kind == SPEC_CONDITION:
            outcome = self._status_of(self.now.with_id(value["id"]), value["id"], value["status"])
        elif kind == VERIFY_CONDITION:
            outcome = self._verify_condition(plan, phase, value)
        elif kind == QUALITY_CONDITION:
            passed = has_pass_record(phase) or human_elsewhere
            outcome = self.combine_phase(plan, phase, lambda task: self._quality(task, phase_passed=passed, in_lint=in_lint))
        else:
            raise ValueError(f"知らない通過の条件: {kind}")
        return ConditionOutcome(kind, outcome)

    def _status_of(self, documents: list[CoreDocument], identifier: str, wanted: str) -> Outcome:
        if len(documents) != 1:
            return Outcome(UNKNOWN, (f"{identifier} の文書がちょうど1つでない（{len(documents)} 件）",))
        status = documents[0].status
        if status == wanted:
            return Outcome(PASSED)
        found = f"{status} である" if status is not None else "書かれていない"
        return Outcome(FAILED, (f"{identifier} の状態が {wanted} でなく、{found}",))

    def _tasks(self, plan: PlanDocument, phase: dict[str, Any], value: Any) -> Outcome:
        if isinstance(value, dict):
            return self.combine(self._status_of(self.now.tasks_with_id(i), i, value["status"]) for i in value["ids"])
        return self.combine_phase(plan, phase, lambda task: self._status_of([task], str(task.id), value))

    def _check(self) -> Outcome:
        if self.context.check is None:
            return Outcome(UNKNOWN, ("Core の check を起動できないか、結果を読めない",))
        return Outcome(PASSED) if self.context.check else Outcome(FAILED, ("Core の check --full が通過状態でない",))

    def _lint(self) -> Outcome:
        if self.lint_clean is None:
            raise ValueError("lint の結果を求める前に、lint の条件を評価した")
        return Outcome(PASSED) if self.lint_clean else Outcome(FAILED, ("bitz-sdd lint に error の診断がある",))

    def _phase(self, value: dict[str, Any]) -> Outcome:
        plan_id, phase_id = value["plan"], value["phase"]
        plans = self.usable_plans.get(plan_id, [])
        if len(plans) != 1:
            return Outcome(UNKNOWN, (f"{plan_id} の値を使える PLAN がちょうど1つでない（{len(plans)} 件）",))
        phase = next((item for item in plans[0].phases if item["id"] == phase_id), None)
        if phase is None:
            return Outcome(UNKNOWN, (f"{plan_id} に段階 {phase_id} がない",))
        if has_pass_record(phase):
            return Outcome(PASSED)
        return Outcome(FAILED, (f"{plan_id} の段階 {phase_id} に通過の記録がない",))

    def _manual(self, phase: dict[str, Any], text: str) -> Outcome:
        passed = phase.get(PASSED_KEY)
        items = passed.get("manual") if isinstance(passed, dict) else None
        if isinstance(items, list) and any(isinstance(item, dict) and item.get("condition") == text for item in items):
            return Outcome(PASSED)
        return Outcome(UNKNOWN, ("人の確認を待つ",))

    def _review(self, plan: PlanDocument, phase: dict[str, Any]) -> ConditionOutcome:
        """review の条件は止めない。Core の文書を読めなければ、段階の TASK がないので空になる。"""
        rows: list[dict[str, Any]] = []
        reasons: list[str] = []
        for task in self.phase_tasks(plan, phase):
            record = self.records.quality_review(str(task.id))
            if record.value is None:
                reasons.append(f"{task.id}: {record.problem}")
            findings = record.value["findings"] if record.value is not None else []
            rows.append(
                {
                    "task": task.id,
                    "decision": record.value["decision"] if record.value is not None else None,
                    "unresolvedFindings": sum(1 for finding in findings if finding["resolved"] is False),
                }
            )
        return ConditionOutcome(REVIEW_CONDITION, Outcome(PASSED, tuple(reasons)), rows)

    # 08 §5.1

    def condition_tasks(self, phase: dict[str, Any], kind: str) -> list[str]:
        """段階の、指定の種類の条件が `ids` で名指しする TASK の ID（exit の並び。重複なし）。"""
        values = [condition[kind] for condition in phase["exit"] if isinstance(condition.get(kind), dict)]
        return list(dict.fromkeys(task_id for value in values for task_id in value.get("ids", [])))

    def used_commits(self, plan: PlanDocument, phase: dict[str, Any]) -> list[str]:
        """段階の評価に使った記録のコミット（10_plan_pass §3.3 の3。重複なし、コードポイントの順）。

        段階の TASK と `verify: {ids}` の TASK の新しい verify の記録（結果によらない）と、段階の TASK の集まっている証拠のもの。
        """
        tasks = self.phase_tasks(plan, phase)
        named = [self.now.single_task(task_id) for task_id in self.condition_tasks(phase, VERIFY_CONDITION)]
        commits: set[str] = set()
        for task in {task.path: task for task in (*tasks, *named) if task is not None}.values():
            for record in self.records.verify_records(str(task.id)).records:
                if record.accepted and self.staleness(task, record.commit).stale is False:
                    commits.add(record.commit)
        for task in tasks:
            review = self.records.quality_review(str(task.id)).value
            for item in review["collectedEvidence"] if review is not None else []:
                state = self._evidence_state(task, item)
                if state is not None and state.stale is False:
                    commits.add(item["subjectCommit"])
        return sorted(commits)

    def _verify_condition(self, plan: PlanDocument, phase: dict[str, Any], value: dict[str, Any]) -> Outcome:
        if "ids" not in value:
            return self.combine_phase(plan, phase, self.verify)
        outcomes = []
        for task_id in value["ids"]:
            task = self.now.single_task(task_id)
            outcomes.append(
                self.verify(task) if task is not None else Outcome(UNKNOWN, (f"{task_id} の TASK の文書がちょうど1つでない",))
            )
        return self.combine(outcomes)

    def verify(self, task: CoreDocument) -> Outcome:
        if task.path not in self._verify:
            self._verify[task.path] = self._evaluate_verify(task)
        return self._verify[task.path]

    def _evaluate_verify(self, task: CoreDocument) -> Outcome:
        if task.status in self.schemas.cancelled_task_statuses:
            reason = f"{task.id}: 取りやめた TASK は検証できない。段階の対象なら x-plan と x-phase を消して段階から外す。verify.ids に指定していれば条件を見直す"
            return Outcome(FAILED, (reason,))
        found = self.records.verify_records(str(task.id))
        reasons = [f"{task.id}: {problem}" for problem in found.problems]  # 妥当でない記録の理由は、常に書く
        undecided: list[str] = []  # 結果を決めていない記録（古い、古さを判定できない、受け付けない）の理由
        fresh_pass = fresh_failure = stale = False
        for record in found.records:
            if not record.accepted:
                undecided.append(f"{task.id}: {record.path}: 作業ツリーに変更があるまま実行した記録なので受け付けない")
                continue
            state = self.staleness(task, record.commit)
            nested = [f"{task.id}: {record.path}: {reason}" for reason in _nested_reasons(state)]
            if state.stale is None:
                undecided += [*nested, f"{task.id}: {record.path}: 古さを判定できない: {state.reason}"]
            elif state.stale:
                stale = True
                undecided += [*nested, f"{task.id}: {record.path}: 記録の後に、{state.reason}"]
            elif record.passed:
                fresh_pass = True
                reasons += nested
            else:
                fresh_failure = True
                reasons += [*nested, f"{task.id}: {record.path}: verify が通過していない"]
        # 新しい記録があれば、結果を決めていない記録の理由は書かない（08 §5.1）。採り直した後も残り、満たされていないように読めるため
        if not (fresh_pass or fresh_failure):
            reasons += undecided
        if fresh_failure:
            return Outcome(FAILED, tuple(reasons))
        if fresh_pass:
            # 失敗の記録を壊して、前の通過だけを残せないように、妥当でない記録があれば通さない
            return Outcome(UNKNOWN if found.problems else PASSED, tuple(reasons))
        if stale:
            return Outcome(STALE, tuple(reasons))
        return Outcome(UNKNOWN, (*reasons, f"{task.id}: 使える verify の記録がない"))

    # 08 §5.2

    def _quality(self, task: CoreDocument, *, phase_passed: bool, in_lint: bool) -> Outcome:
        band = task.frontmatter.get(X_RISK)
        if not isinstance(band, str):
            return Outcome(UNKNOWN, (f"{task.id}: x-risk がない",))
        outcomes: list[Outcome] = []
        if not in_lint:
            outcomes += [self._check(), self._lint()]
        if band in self.schemas.verify_bands:
            outcomes.append(self.verify(task))
        if band in self.schemas.independent_bands:
            outcomes += [self._quality_plan(task), self.required_evidence(task), self._independence(task)]
            if not in_lint:
                outcomes.append(self._human(task, phase_passed=phase_passed))
        # lint の中の Q0 は、見る要素がないので通過とみなす
        return self.combine(outcomes) if outcomes else Outcome(PASSED)

    def _lower_band(self, recorded: str | None, task: CoreDocument) -> bool:
        """記録の帯が null か、TASK の x-risk より低いか。"""
        order = self.schemas.band_order
        return recorded is None or order.index(recorded) < order.index(task.frontmatter[X_RISK])

    def _quality_plan(self, task: CoreDocument) -> Outcome:
        """(d) 妥当で、計画が済み、帯が TASK の x-risk より低くない品質計画があるか。"""
        record = self.records.quality_plan(str(task.id))
        if record.value is None:
            return Outcome(UNKNOWN, (f"{task.id}: {record.problem}",))
        reasons = []
        if record.value["planningStatus"] not in self.schemas.ready_planning_statuses:
            reasons.append(f"{task.id}: 品質計画が済んでいない（planningStatus が {record.value['planningStatus']}）")
        if self._lower_band(record.value["risk"]["band"], task):
            reasons.append(f"{task.id}: {_band_problem('品質計画', record.value['risk']['band'], task)}")
        return Outcome(UNKNOWN, tuple(reasons)) if reasons else Outcome(PASSED)

    def _independence(self, task: CoreDocument) -> Outcome:
        """(f) 独立で、帯が TASK の x-risk より低くないレビューがあるか。"""
        record = self.records.quality_review(str(task.id))
        if record.value is None:
            return Outcome(UNKNOWN, (f"{task.id}: {record.problem}",))
        independence = record.value["independence"]
        if independence["independent"] is not True:
            return Outcome(FAILED, (f"{task.id}: レビューが独立でない",))
        if independence["implementationRunId"] == independence["reviewRunId"]:
            return Outcome(FAILED, (f"{task.id}: 実装とレビューの実行 ID が同じ",))
        if self._lower_band(record.value["riskBand"], task):
            return Outcome(UNKNOWN, (f"{task.id}: {_band_problem('レビュー', record.value['riskBand'], task)}",))
        return Outcome(PASSED)

    def required_evidence(self, task: CoreDocument) -> Outcome:
        if task.path not in self._evidence:
            self._evidence[task.path] = self._evaluate_evidence(task)
        return self._evidence[task.path]

    def _evaluate_evidence(self, task: CoreDocument) -> Outcome:
        plan = self.records.quality_plan(str(task.id)).value
        review = self.records.quality_review(str(task.id)).value
        if plan is None or review is None:
            return Outcome(UNKNOWN)  # 理由は (d) と (f) が書く
        priority = self.schemas.required_evidence_priority
        required = sorted({item["evidenceId"] for item in plan["evidencePlan"] if item["priority"] == priority})
        outcomes = []
        for evidence_id in required:
            items = [item for item in review["collectedEvidence"] if item["evidenceId"] == evidence_id]
            outcomes.append(self._evidence_outcome(task, evidence_id, items))
        # 証拠を求める帯なので、必須の証拠が0件なら通さない
        return self.combine(outcomes) if outcomes else Outcome(UNKNOWN, (f"{task.id}: 品質計画に必須の証拠がない",))

    def _evidence_state(self, task: CoreDocument, item: dict[str, Any]) -> Staleness | None:
        """証拠の項目の判定（08 §3.2）。「不足」なら None、そうでなければ古さ。"""
        if not self.records.evidence_file_matches(item["source"], item["sha256"]):
            return None
        revalidated = item.get("revalidated")
        if revalidated is not None:
            return self._revalidated_staleness(task, item["subjectCommit"], revalidated)
        return self.staleness(task, item["subjectCommit"])

    def _evidence_outcome(self, task: CoreDocument, evidence_id: str, items: list[dict[str, Any]]) -> Outcome:
        label = f"{task.id}: 必須の証拠 {evidence_id}"
        states: set[bool | None] = set()
        reasons: list[str] = []
        for item in items:
            state = self._evidence_state(task, item)
            if state is None:
                continue
            states.add(state.stale)
            reasons += [f"{label}: {reason}" for reason in _nested_reasons(state)]
            if state.stale is None:
                reasons.append(f"{label}: 古さを判定できない: {state.reason}")
            elif state.stale:
                reasons.append(f"{label}: 集めた後に、{state.reason}")
        if False in states:
            return Outcome(PASSED, tuple(reasons))
        if True in states:
            return Outcome(STALE, tuple(reasons))
        if None in states:
            return Outcome(UNKNOWN, tuple(reasons))
        return Outcome(FAILED, (f"{label} がないか、ファイルが記録と合わない",))

    # 08 §5.3

    def _human(self, task: CoreDocument, *, phase_passed: bool) -> Outcome:
        if phase_passed:
            return Outcome(PASSED)
        reasons = []
        review = self.records.quality_review(str(task.id)).value
        if review is not None and review["decision"] in self.schemas.human_review_decisions:
            reasons.append(f"{task.id}: レビューの判断が {review['decision']} なので、人の確認を待つ")
        if self.check_changes() is None:
            snapshot = self.context.snapshot
            cause = self.changes.problem(snapshot.commit) if snapshot is not None and snapshot.commit else "基準版を使えない"
            reasons.append(f"{task.id}: 検査の変更を判定できない（{cause}）ので、人の確認を待つ")
        elif self.task_check_changes(task):
            reasons.append(f"{task.id}: 検査の変更が当たるので、人の確認を待つ")
        return Outcome(UNKNOWN, tuple(reasons)) if reasons else Outcome(PASSED)

    # 08 §6

    def _base_is_empty(self) -> bool:
        """基準版が空として扱われるか（コミットがない、Git のリポジトリの外）。"""
        return self.context.snapshot is not None and self.context.snapshot.commit is None

    def _changes_from_base(self) -> tuple[str, ...] | None:
        """基準版からの変えたパス。基準版を使えないか、集合を求められなければ None。空の基準版では空。"""
        snapshot = self.context.snapshot
        if snapshot is None:
            return None
        if snapshot.commit is None:
            return ()
        changed = self.changes.since(snapshot.commit)
        return changed.paths if changed is not None else None

    def check_changes(self) -> tuple[str, ...] | None:
        """検査の変更（基準版から変えた、保護するパス。コードポイントの順）。判定できなければ None。"""
        if not self._check_changes_known:
            self._check_changes_known = True
            changed = self._changes_from_base()
            if changed:
                snapshot = self.context.snapshot
                configs = [self.context.config.protected_check_paths]
                if snapshot is not None and snapshot.config is not None:
                    configs.append(self.stored_protected_paths(snapshot.config))
                versions = [version for version in (self.now, self.before) if version is not None]
                self._check_changes = tuple(self.protected_among(changed, configs, versions))
            else:
                self._check_changes = changed
        return self._check_changes

    def stored_protected_paths(self, config: bytes) -> list[str]:
        """Git から取り出した拡張の設定の、保護に足すパス。設定が壊れていれば、既定の値（足すパスはない）になる。"""
        return parse_config(config, self.schemas)[0].protected_check_paths

    def protected_among(
        self, changed: Iterable[str], configs: Iterable[list[str]], versions: Iterable[CoreVersion]
    ) -> Iterator[str]:
        """変えたパスのうち、どれかの版で保護されているパスに当たるもの（08 §6.1）。configs は、版ごとの設定が保護に足すパスである。"""
        paths = [*self.schemas.default_protected_paths, *(path for config in configs for path in config)]
        for version in versions:
            for document in version.documents:
                if document.directory in (REQUIREMENTS, TECHNICAL) and document.status == self.schemas.approved_spec_status:
                    paths += test_paths_of(document.frontmatter)
        protected = self.real_paths.scope(paths).related
        return (path for path in changed if protected.hit(path) or self._is_extension_config(path))

    def _is_extension_config(self, path: str) -> bool:
        """`.spec/extensions/` の直下の `*.yaml` か、それを含み得る `.spec/extensions` と `.spec` 自身か。"""
        own = strip_slash(path)
        return own in self_and_ancestors(self.schemas.record_root) or self.schemas.extension_config_re.fullmatch(own) is not None

    def task_check_changes(self, task: CoreDocument) -> list[str]:
        """TASK に当たる検査の変更（08 §6.2）。判定できない場合は、呼ぶ側が check_changes() で見分ける。"""
        changes = self.check_changes()
        if not changes:
            return []
        if task.path not in self._declared:
            # changes だけでなく、範囲の文書とその implements と tests も見る。TASK が満たす REQ の試験を変えたのに、
            # changes に書き忘れた場合にも知らせるためである
            paths = self.now.related_paths(task)
            before = self.before.single_task(str(task.id)) if self.before is not None else None
            if self.before is not None and before is not None:
                paths += self.before.related_paths(before)  # 同じ変更の中で範囲を狭めて、検査の変更を外せないようにする
            self._declared[task.path] = self.real_paths.scope(paths).related
        return [path for path in changes if self._declared[task.path].hit(path)]

    def exit_changed(self, plan: PlanDocument, phase: dict[str, Any]) -> bool | None:
        """対象の段階に exit の変更があるか（08 §6.2）。判定できなければ None。"""
        current = current_phase(plan)
        if not has_pass_record(phase) and phase is not current:
            return False  # 対象の段階でない
        if self._base_is_empty():
            return False
        if self._changes_from_base() is None:
            return None
        base_plan = self.base_plans().get(plan.id)
        if base_plan is not None:
            same = phase_of(base_plan, phase["id"])
            if same is not None and same["exit"] != phase["exit"]:
                return True
            if self._removed_phases(plan, phase):
                return True
        if self.context.core_documents is None:
            return None  # TASK に当たる exit が変わったかを判定できない
        return any(self._task_exit_changed(task, plan, phase) for task in self.members(plan, phase["id"]).all)

    def _removed_phases(self, plan: PlanDocument, phase: dict[str, Any]) -> list[str]:
        """基準版の同じ ID の PLAN から消えた段階の ID。今の段階（なければ最後の段階）だけに当てる。"""
        base_plan = self.base_plans().get(plan.id)
        target = current_phase(plan) or plan.phases[-1]
        if base_plan is None or phase is not target:
            return []
        return [phase_id for phase_id in base_plan.phase_ids() if phase_id not in plan.phase_ids()]

    def _task_exit_changed(self, task: CoreDocument, plan: PlanDocument, phase: dict[str, Any]) -> bool:
        """TASK が、基準版で、exit の異なる別の段階に属していたか。"""
        before = self.before.single_task(str(task.id)) if self.before is not None else None
        if before is None:
            return False
        plan_id, phase_id = before.frontmatter.get(X_PLAN), before.frontmatter.get(X_PHASE)
        if not isinstance(plan_id, str) or not isinstance(phase_id, str) or (plan_id, phase_id) == (plan.id, phase["id"]):
            return False
        base_plan = self.base_plans().get(plan_id)
        origin = phase_of(base_plan, phase_id) if base_plan is not None else None
        return origin is not None and origin["exit"] != phase["exit"]

    def base_plans(self) -> dict[str, PlanDocument]:
        """基準版の PLAN（その ID のファイルがちょうど1つあり、値を使えるもの）。"""
        if self._base_plans is None:
            self._base_plans = single_plans(self.schemas, self.context.snapshot.plans if self.context.snapshot is not None else {})
        return self._base_plans

    # 08 §4

    def passable(self, plan: PlanDocument, phase: dict[str, Any], outcomes: list[ConditionOutcome]) -> bool:
        """通過できる段階か。止める条件がすべて passed で、条件の変更の確認（§4.1）に当たらない。"""
        if any(item.blocking and item.outcome.result != PASSED for item in outcomes):
            return False
        return not self.needs_confirmation(plan, phase)

    def needs_confirmation(self, plan: PlanDocument, phase: dict[str, Any]) -> bool:
        """exit の変更があるか判定できないので、人の確認が要るか（08 §4.1）。"""
        if has_pass_record(phase) or self.exit_changed(plan, phase) is False:
            return False
        return not self._only_low_risk(plan, phase)

    def _only_low_risk(self, plan: PlanDocument, phase: dict[str, Any]) -> bool:
        """確認を省ける、Q0 と Q1 の TASK だけの段階か。分からないものが1つでもあれば省かない。"""
        if self.context.core_documents is None or self.before is None:
            return False
        tasks = list(self.members(plan, phase["id"]).all)
        base_plan = self.base_plans().get(plan.id)
        if base_plan is not None:
            for phase_id in (phase["id"], *self._removed_phases(plan, phase)):
                tasks += self.members(base_plan, phase_id, base=True).all
        identifiers = {task.id for task in tasks}
        if not identifiers or None in identifiers:
            return False
        low = [band for band in self.schemas.band_order if band not in self.schemas.independent_bands]
        return all(
            document.frontmatter.get(X_RISK) in low
            for identifier in identifiers
            for version in (self.now, self.before)
            for document in version.tasks_with_id(str(identifier))
        )

    # 08 §8.2

    def next_tasks(self, plan: PlanDocument) -> list[CoreDocument]:
        """着手できる TASK（id、パスの順）。"""
        phase = current_phase(plan)
        if plan.frontmatter["status"] not in self.schemas.next_tasks_plan_statuses or phase is None:
            return []
        return [
            task
            for task in self.phase_tasks(plan, phase)
            if task.status == self.schemas.open_task_status
            and not self.pending_requires(task)
        ]

    def pending_requires(self, task: CoreDocument) -> list[dict[str, Any]]:
        """先行する TASK のうち、終わったといえないものの `{id, status}`（コードポイントの順、重複なし）。文書がちょうど1つでなければ status は null。"""
        rows = []
        for required in sorted(set(requires_of(self.schemas, task.frontmatter))):
            found = self.now.single_task(required)
            status = found.status if found is not None else None
            if status != self.schemas.task_done_status:
                rows.append({"id": required, "status": status})
        return rows


def _band_problem(name: str, recorded: str | None, task: CoreDocument) -> str:
    if recorded is None:
        return f"{name}に帯の記入がない"
    return f"{name}の帯（{recorded}）が、TASK の x-risk（{task.frontmatter[X_RISK]}）より低い"


def _nested_reasons(state: Staleness) -> list[str]:
    return [f"入れ子のワークスペース {root} の中の変更は、古さに数えていない" for root in state.nested]
