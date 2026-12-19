"""`bitz-sdd plan pass`（spec/10_plan_pass.md）。段階の通過の前に、人の確認が要る変更を漏れなく示し、確認を PLAN に記録する。"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from bitz_sdd import core, gitutil, pass_record, writer
from bitz_sdd.coreversion import CoreVersion
from bitz_sdd.diagnostics import Collector
from bitz_sdd.gittree import ObjectReader
from bitz_sdd.history import ACTIVATED, PlanHistory
from bitz_sdd.lint import lint_workspace
from bitz_sdd.plan_eval import (
    MANUAL_CONDITION,
    PASSED,
    REQUIREMENTS,
    TECHNICAL,
    ConditionOutcome,
    Evaluator,
    current_phase,
    phase_of,
)
from bitz_sdd.plan_status import condition_rows, plan_row, task_rows
from bitz_sdd.plans import PASSED_KEY, PlanDocument, target_plan
from bitz_sdd.schemas import Schemas
from bitz_sdd.task_rules import X_RISK
from bitz_sdd.workspace import open_workspace
from bitz_sdd.worktree import changed_paths, head_commit, is_clean, shown
from bitz_sdd.write_result import ERROR, WriteResult, make_result, refuse
from bitz_sdd.writer import Replacement, WriteRefused

OPERATION = "plan-pass"
READY = "ready"
FAILED = "failed"


@dataclass(frozen=True)
class Confirmation:
    """記録する場合の引数（§1）。"""

    by: str
    commit: str
    results: Mapping[int, str]  # 番号と結果の文
    at: str | None  # None なら実行した日


def _failure(collector: Collector) -> WriteResult:
    empty = {"commit": None, "plan": None, "phase": None, "ready": False, "since": None}
    lists: dict[str, Any] = {"exitHistory": [], "reviewConditions": [], "confirmations": [], "changeCommands": []}
    return make_result(OPERATION, ERROR, collector, {**empty, **lists})


def _is_shallow(root: Path) -> bool:
    return gitutil.run_git(root, "rev-parse", "--is-shallow-repository").strip() == b"true"


def run_plan_pass(
    start: Path,
    plan_id: str,
    phase_id: str,
    confirmation: Confirmation | None,
    schemas: Schemas,
    environment: Mapping[str, str],
) -> WriteResult:
    """confirmation がなければ、下見だけをする。"""
    collector = Collector(schemas)

    # 1. ワークスペースと Core
    workspace = open_workspace(start, collector)
    if workspace is None:
        return _failure(collector)
    root = workspace.root
    argv = core.compatible_core(environment, root, collector)
    if argv is None:
        return _failure(collector)

    # 2. 対象のコミット
    try:
        commit = head_commit(root, schemas.pass_commit_re)
        if _is_shallow(root):
            raise gitutil.GitFailed("浅いクローンなので、段階の始まりからの履歴がない。全部の履歴を取ってから実行する")
    except gitutil.GitFailed as error:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"対象のコミットと履歴を決められない: {gitutil.summary(str(error))}")
        return _failure(collector)

    # 3. 作業ツリー
    if not is_clean(root, collector):
        return _failure(collector)

    # 4. Core の check と lint、対象の PLAN
    evaluator = lint_workspace(workspace, argv, None, schemas, collector)
    evaluator.lint_clean = not collector.has_severity("error")
    plan = target_plan(evaluator.context.plans, plan_id, collector)
    if plan is None:
        return _failure(collector)

    # 5. 通過できる段階か
    phase = phase_of(plan, phase_id)
    refusal = _refusal(schemas, plan, phase, phase_id)
    if phase is None or refusal is not None:
        collector.add("EXT-PASS-REFUSED", plan.path, f"{phase_id} の通過を記録できない: {refusal}")
        return _failure(collector)

    # 6と7. 履歴、評価、確認が要る項目
    try:
        review = _review(evaluator, plan, phase, root, commit)
    except gitutil.GitFailed as error:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"履歴から変更を求められない: {gitutil.summary(str(error))}")
        return _failure(collector)

    # 8. 下見
    if confirmation is None:
        return review.result(collector, READY if review.ready else FAILED)

    # 9. 確認の照らし合わせ
    if not review.accept(confirmation, collector) or not review.ready:
        return review.result(collector, FAILED)

    # 10. 書く
    at = confirmation.at if confirmation.at is not None else datetime.now().astimezone().date().isoformat()
    value = pass_record.pass_value(schemas, commit, at, confirmation.by, review.confirmations, len(review.exit_history))
    try:
        target = _write(root, schemas, plan, phase_id, commit, value)
    except WriteRefused as error:
        refuse(collector, error)
        return _failure(collector)
    review.phase["conditions"] = _recorded_conditions(evaluator, plan, phase, value, review.phase["conditions"])
    return review.result(collector, PASSED, target)


def _recorded_conditions(
    evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any], value: dict[str, Any], rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """`manual` の条件を、書いた通過の記録で評価し直す（§9 の `phase`）。ほかの条件は記録の前の評価のままとする。

    記録の後に `plan status` を実行したときの `manual` の結果と同じにするためである。
    """
    recorded = {**phase, PASSED_KEY: value}
    updated = list(rows)
    for index, condition in enumerate(phase["exit"]):
        if MANUAL_CONDITION in condition:
            updated[index] = condition_rows([evaluator.condition(plan, recorded, condition, in_lint=False)])[0]
    return updated


def _refusal(schemas: Schemas, plan: PlanDocument, phase: dict[str, Any] | None, phase_id: str) -> str | None:
    status = plan.frontmatter["status"]
    if status not in schemas.passable_plan_statuses:
        return f"PLAN の status が {'、'.join(schemas.passable_plan_statuses)} でなく、{status} である"
    if phase is None:
        return "この段階が PLAN にない"
    current = current_phase(plan)
    if phase is not current:
        return f"今の段階でない（今の段階は {current['id'] if current is not None else 'ない。すべて通過を記録した'}）"
    return None


# 評価と、確認が要る項目（§3〜§6）


@dataclass
class Review:
    """段階の評価と、人に見せる項目。"""

    plan: PlanDocument
    phase: dict[str, Any]  # 結果の `phase` の形
    commit: str
    ready: bool
    since: dict[str, str]
    exit_history: list[dict[str, Any]]
    review_conditions: list[dict[str, str]]
    confirmations: list[dict[str, Any]]
    change_commands: list[list[str]]

    def accept(self, confirmation: Confirmation, collector: Collector) -> bool:
        """確認を照らし合わせ、受け付けた文を項目に入れる（§6）。すべての項目を確認したか。"""
        if confirmation.commit != self.commit:
            reason = f"--commit の {confirmation.commit} が、HEAD のコミット {self.commit} と違う。下見をやり直して、一覧を確かめる"
            collector.add("EXT-CONFIRM-INVALID", self.plan.path, reason)
            return False
        unknown = sorted(confirmation.results.keys() - {item["number"] for item in self.confirmations})
        if unknown:
            numbers = "、".join(map(str, unknown))
            collector.add("EXT-CONFIRM-INVALID", self.plan.path, f"--confirm の番号の項目がない: {numbers}。下見の一覧を確かめる")
            return False
        for item in self.confirmations:
            item["result"] = confirmation.results.get(item["number"])
        missing = [item["number"] for item in self.confirmations if item["result"] is None]
        if missing:
            numbers = "、".join(map(str, missing))
            reason = f"確認の結果がない番号がある: {numbers}。確かめた結果を、番号ごとに --confirm '<番号>=<文>' で渡す"
            collector.add("EXT-CONFIRM-MISSING", self.plan.path, reason)
        return not missing

    def result(self, collector: Collector, status: str, target: Replacement | None = None) -> WriteResult:
        fields = {
            "commit": self.commit,
            "plan": plan_row(self.plan),
            "phase": self.phase,
            "ready": self.ready,
            "since": self.since,
            "exitHistory": self.exit_history,
            "reviewConditions": self.review_conditions,
            "confirmations": self.confirmations,
            "changeCommands": self.change_commands,
        }
        return make_result(OPERATION, status, collector, fields, [target] if target is not None else [])


def _review(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any], root: Path, commit: str) -> Review:
    readable = evaluator.context.core_documents is not None
    outcomes = [evaluator.condition(plan, phase, item, in_lint=False, human_elsewhere=True) for item in phase["exit"]]
    items = [
        {"kind": MANUAL_CONDITION, "condition": text}
        for text in dict.fromkeys(condition[MANUAL_CONDITION] for condition in phase["exit"] if MANUAL_CONDITION in condition)
    ]
    used = evaluator.used_commits(plan, phase) if readable else []
    change_commands: list[list[str]] = []
    with ObjectReader(root) as reader:
        history = PlanHistory(reader, evaluator.changes, root, evaluator.schemas, plan, phase["id"], commit)
        exit_history = history.exit_history()
        items += _exit_changes(history, exit_history)
        if readable:
            items += _not_ready_reviews(evaluator, plan, phase)
            paths = _check_changes(evaluator, history, used)
            if paths:
                items.append({"kind": "check-change", "paths": paths})
                change_commands = _change_commands(history, used, paths)
            items += _task_changes(evaluator, plan, phase, history)
    order = evaluator.schemas.confirmation_kinds
    items.sort(key=lambda item: order.index(item["kind"]))  # 種類の中の並びは、作った順のまま
    return Review(
        plan=plan,
        phase={
            "id": phase["id"],
            "title": phase["title"],
            "tasks": task_rows(evaluator, plan, phase),
            "conditions": condition_rows(outcomes),
        },
        commit=commit,
        ready=readable and _is_ready(outcomes),
        since={"commit": history.since, "reason": history.reason},
        exit_history=exit_history,
        review_conditions=_review_conditions(evaluator, plan, phase),
        confirmations=[_confirmation(number, item) for number, item in enumerate(items, start=1)],
        change_commands=change_commands,
    )


def _is_ready(outcomes: list[ConditionOutcome]) -> bool:
    """止める条件のうち、人の確認を除くものが、すべて通過しているか（§4）。"""
    return all(item.outcome.result == PASSED for item in outcomes if item.blocking and item.kind != MANUAL_CONDITION)


def _confirmation(number: int, item: dict[str, Any]) -> dict[str, Any]:
    empty = {"condition": None, "task": None, "decision": None, "paths": [], "causes": [], "risk": None}
    return {"number": number, "kind": item["kind"], **{key: item.get(key, value) for key, value in empty.items()}, "result": None}


def _reviews(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    """段階の TASK の ID と、妥当な `review.json`（TASK の ID、パスの順）。"""
    for task in evaluator.phase_tasks(plan, phase):
        value = evaluator.records.quality_review(str(task.id)).value
        if value is not None:
            yield str(task.id), value


def _not_ready_reviews(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"kind": "review", "task": task_id, "decision": value["decision"]}
        for task_id, value in _reviews(evaluator, plan, phase)
        if value["decision"] in evaluator.schemas.confirm_decisions
    ]


def _review_conditions(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {"task": task_id, **{key: condition[key] for key in ("action", "owner", "dueOrDecisionPoint")}}
        for task_id, value in _reviews(evaluator, plan, phase)
        if value["decision"] == evaluator.schemas.conditional_decision
        for condition in value["conditions"]
    ]


def _exit_changes(history: PlanHistory, exit_history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    causes = [{"cause": "history", "ids": []}] if len(exit_history) > 1 else []
    for cause, ids in (("removed-phase", history.removed_phases()), ("plan-replaced", history.replaced_plans())):
        if ids:
            causes.append({"cause": cause, "ids": ids})
    return [{"kind": "exit-change", "causes": causes}] if causes else []


def _check_changes(evaluator: Evaluator, history: PlanHistory, used: list[str]) -> list[str]:
    """検査の変更（§3.3）。保護するパスの変更と、`tests` の値が変わった REQ と TECH の文書。"""
    versions, configs = history.check_inputs(used, evaluator.commits.parser)
    protected = (evaluator.stored_protected_paths(config) for config in configs)
    found = set(evaluator.protected_among(history.changed_paths(used), protected, versions))
    now = versions[0]
    for then in versions[1:]:
        found.update(_documents_with_other_tests(evaluator.schemas, now, then))
    return sorted(found)


# 検査の変更の中身を見るコマンドの、差の出し方（§7）。サブモジュールの ignore、`.gitattributes` の -diff、外部の差分の道具、名前の変更の検出で隠れないようにする
SHOW_EVERYTHING = ("--ignore-submodules=none", "--text", "--no-ext-diff", "--no-textconv", "--no-renames")


def _change_commands(history: PlanHistory, used: list[str], paths: list[str]) -> list[list[str]]:
    """検査の変更の中身を、ワークスペースのルートで見るコマンドの argv（§7）。間のコミットごとの変更と、比べた版から C への差。"""
    log = ["git", "-c", "log.showRoot=true", "-c", "log.follow=false", "-c", "core.quotePath=false", "--literal-pathspecs", "log", "-p", "--diff-merges=separate", "--full-history"]
    diff = ["git", "-c", "core.quotePath=false", "--literal-pathspecs", "diff"]
    # S が X からなら、X 自身の変更も含める
    between = [history.commit, "--not", f"{history.since}^@"] if history.reason == ACTIVATED else [f"{history.since}..{history.commit}"]
    return [
        [*log, *SHOW_EVERYTHING, *between, "--", *paths],
        *([*diff, *SHOW_EVERYTHING, origin, history.commit, "--", *paths] for origin in history.compared(used)),
    ]


def _documents_with_other_tests(schemas: Schemas, now: CoreVersion, then: CoreVersion) -> Iterator[str]:
    """2つの版で `tests` の値が違う、どちらかの版で承認済みの REQ と TECH の、2つの版でのパス。

    ファイル名も変えられると、今のパスだけでは、前の `tests` が案内のコマンドに出ないためである。
    """
    for document in now.documents:
        if document.id is None:
            continue
        pair = [*now.with_id(document.id), *then.with_id(document.id)]
        if len(now.with_id(document.id)) != 1 or len(pair) != 2:
            continue
        if any(item.directory not in (REQUIREMENTS, TECHNICAL) for item in pair):
            continue
        approved = any(item.status == schemas.approved_spec_status for item in pair)
        if approved and pair[0].frontmatter.get("tests", []) != pair[1].frontmatter.get("tests", []):
            yield from (item.path for item in pair)


def _task_changes(evaluator: Evaluator, plan: PlanDocument, phase: dict[str, Any], history: PlanHistory) -> list[dict[str, Any]]:
    """段階に入った TASK、外れた TASK、帯を下げた TASK（§3.4）。"""
    found = history.tasks()
    here = (plan.id, phase["id"])
    tasks = {str(task.id): task for task in evaluator.phase_tasks(plan, phase)}
    left = {task_id for task_id, places in found.places.items() if here in places} - tasks.keys()
    rank = evaluator.schemas.band_order.index
    rows: list[dict[str, Any]] = []
    for task_id in sorted(tasks.keys() | left):
        causes: list[dict[str, Any]] = []
        risk: dict[str, Any] | None = None
        if task_id in left:
            causes.append({"cause": "left", "ids": []})
        else:
            others = sorted("/".join(place) for place in found.places.get(task_id, set()) - {here})
            if others:
                causes.append({"cause": "joined", "ids": others})
            now = tasks[task_id].frontmatter.get(X_RISK)
            highest = max(found.risks.get(task_id, set()), key=rank, default=None)
            if highest is not None and (now is None or rank(now) < rank(highest)):
                causes.append({"cause": "risk-lowered", "ids": []})
                risk = {"from": highest, "to": now}
        if causes:
            rows.append({"kind": "task-change", "task": task_id, "causes": causes, "risk": risk})
    return rows


# 書き込み（§8）


def _write(root: Path, schemas: Schemas, plan: PlanDocument, phase_id: str, commit: str, value: dict[str, Any]) -> Replacement:
    position = tuple(plan.path.split("/"))
    writer.check(root, position, replace=True)
    target = Replacement(position, plan.data, pass_record.compose(schemas, plan, phase_id, value))
    try:
        now = gitutil.resolve_commit(root, "HEAD")
        changed = changed_paths(root)
    except gitutil.GitFailed as error:
        raise WriteRefused(position, f"書く前の作業ツリーの状態を読めない: {gitutil.summary(str(error))}") from error
    if now != commit:
        raise WriteRefused(position, f"確かめている間に HEAD が {commit} から {now} に変わった")
    if changed:
        raise WriteRefused(position, f"確かめている間に作業ツリーが変わった: {shown(changed)}")
    writer.replace(root, target)  # PLAN の内容が読んだときと同じことは、ここで確かめる
    return target
