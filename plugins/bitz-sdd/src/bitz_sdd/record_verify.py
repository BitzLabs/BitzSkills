"""`bitz-sdd record verify`（spec/09_write_commands.md §3、spec/10_plan_pass.md §9）。Core の verify を実行し、結果を verify の記録として書く。"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import core, gitutil, writer
from bitz_sdd.config import ExtensionConfig
from bitz_sdd.coredocs import CoreDocument, scan_core_documents
from bitz_sdd.coreversion import CoreVersion
from bitz_sdd.diagnostics import Collector
from bitz_sdd.gittree import TreePaths
from bitz_sdd.journal import JournalScan
from bitz_sdd.localpath import lexical_root, local_path_message, local_paths, matched_kinds
from bitz_sdd.plan_eval import (
    FAILED,
    PASSED,
    QUALITY_CONDITION,
    VERIFY_CONDITION,
    EvaluationContext,
    Evaluator,
    current_phase,
)
from bitz_sdd.plans import scan_plans, target_plan
from bitz_sdd.records import RecordInvalid, RecordReader, parse_json_object, parse_json_record
from bitz_sdd.schemas import Schemas
from bitz_sdd.task_rules import X_RISK, changes_of, extension_is_valid
from bitz_sdd.workspace import open_workspace
from bitz_sdd.worktree import changed_paths, head_commit, is_clean, shown
from bitz_sdd.write_result import ERROR, WriteResult, find_tasks, make_result, refuse
from bitz_sdd.writer import Target, WriteRefused

OPERATION = "record-verify"
PASSED_WITH_WARNINGS = "passed_with_warnings"


class ResultUnusable(Exception):
    """Core の verify の結果を、記録に使えない（§3.4）。"""


@dataclass(frozen=True)
class Record:
    task: CoreDocument
    position: tuple[str, ...]
    value: dict[str, Any]
    data: bytes

    @property
    def path(self) -> str:
        return "/".join(self.position)


def run_record_verify(
    start: Path,
    task_ids: Sequence[str],
    timeout: str | None,
    schemas: Schemas,
    environment: Mapping[str, str],
    plan_id: str | None = None,
    all_phases: bool = False,
) -> WriteResult:
    """plan_id があれば、task_ids の代わりに、その PLAN の今の段階から対象の TASK を選ぶ（10_plan_pass §9）。

    all_phases なら、最初の段階から今の段階までのすべてから選ぶ。
    """
    collector = Collector(schemas)
    failure: dict[str, Any] = {"commit": None, "records": []}

    def stop() -> WriteResult:
        return make_result(OPERATION, ERROR, collector, failure)

    # 1. ワークスペースと Core
    workspace = open_workspace(start, collector)
    if workspace is None:
        return stop()
    root = workspace.root
    argv = core.compatible_core(environment, root, collector)
    if argv is None:
        return stop()

    # 2. 対象のコミット
    try:
        commit = head_commit(root, schemas.record_commit_re)
    except gitutil.GitFailed as error:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"対象のコミットを決められない: {gitutil.summary(str(error))}")
        return stop()

    # 3. 対象の TASK（ID の順）
    version = CoreVersion(scan_core_documents(root))
    if plan_id is not None:
        selected = select_tasks(root, schemas, version, plan_id, collector, all_phases)
        if selected is None:
            return stop()
        if not selected:
            return make_result(OPERATION, PASSED, collector, {"commit": commit, "records": []})
        tasks = selected
    else:
        ordered = sorted(task_ids)
        tasks = find_tasks(version, ordered, collector)
        if len(tasks) != len(ordered):
            return stop()

    # 4. 作業ツリー
    if not is_clean(root, collector):
        return stop()

    # 5. 記録を書けるか
    recorder = Recorder(root, schemas, version, argv, commit, timeout)
    refused = False
    for task in tasks:
        try:
            writer.check(root, recorder.position(task))
        except WriteRefused as error:
            refuse(collector, error)
            refused = True
    if refused:
        return stop()

    # 6. 実行
    records: list[Record] = []
    for task in tasks:
        try:
            records.append(recorder.run(task))
        except ResultUnusable as error:
            done = "、".join(f"{record.task.id} は {record.value['status']}" for record in records)
            before = f"。先に実行した TASK の結果（記録していない）: {done}" if records else ""
            collector.add("EXT-VERIFY-UNUSABLE", task.path, f"{task.id} の Core の verify の結果を記録に使えない: {error}{before}")
            return stop()

    # 7. まとめて書く
    targets = [Target(record.position, record.data) for record in records]
    try:
        writer.write(root, targets)
    except WriteRefused as error:
        refuse(collector, error)
        return stop()
    # 書いた記録の中の手元の絶対パス（§3.5.1）。記録の中身は変えない
    paths = local_paths(lexical_root(start, root), str(root), environment)
    for record in records:
        kinds = matched_kinds(record.data, paths)
        if kinds:
            collector.add("EXT-RECORD-LOCAL-PATH", record.path, local_path_message(str(record.task.id), kinds, record.value["status"]))
    if any(record.value["status"] == FAILED for record in records):
        status = FAILED
    elif collector.has_code("EXT-RECORD-LOCAL-PATH"):
        status = PASSED_WITH_WARNINGS
    else:
        status = PASSED
    rows = [
        {
            "task": record.task.id,
            "path": record.path,
            "status": record.value["status"],
            "exitCode": record.value["exitCode"],
            "inChanges": in_changes(record.task, record.path),
        }
        for record in records
    ]
    return make_result(OPERATION, status, collector, {"commit": commit, "records": rows}, targets)


def select_tasks(
    root: Path, schemas: Schemas, version: CoreVersion, plan_id: str, collector: Collector, all_phases: bool
) -> list[CoreDocument] | None:
    """PLAN の今の段階で、新しい通過の記録が足りない TASK（10_plan_pass §9。ID の順）。決まらなければ、診断を加えて None を返す。

    all_phases なら、最初の段階から今の段階まで（今の段階がなければ、すべて）の TASK を合わせる。
    """
    plans = scan_plans(root, schemas)
    plan = target_plan(plans, plan_id, collector)
    if plan is None:
        return None
    current = current_phase(plan)
    if all_phases:
        phases = plan.phases[: plan.phases.index(current) + 1] if current is not None else plan.phases
    else:
        phases = [current] if current is not None else []
    # Core の check と lint を待たないので、verify の評価に使うものだけを渡す
    evaluator = Evaluator(
        EvaluationContext(
            schemas=schemas,
            root=root,
            config=ExtensionConfig(schemas.config_defaults),
            plans=plans,
            journals=JournalScan(),
            core_documents=version.documents,
            valid_tasks={task.path for task in version.tasks if extension_is_valid(schemas, task.frontmatter)},
            snapshot=None,
            check=None,
        )
    )
    identifiers: set[str] = set()
    for phase in phases:
        members = evaluator.phase_tasks(plan, phase)
        identifiers.update(evaluator.condition_tasks(phase, VERIFY_CONDITION))
        for condition in phase["exit"]:
            if "scope" in condition.get(VERIFY_CONDITION, {}):
                identifiers.update(str(task.id) for task in members)
            elif QUALITY_CONDITION in condition:
                identifiers.update(str(task.id) for task in members if task.frontmatter.get(X_RISK) in schemas.verify_bands)
    ordered = sorted(identifiers)
    tasks = find_tasks(version, ordered, collector)
    if len(tasks) != len(ordered):
        return None
    cancelled = schemas.cancelled_task_statuses
    return [task for task in tasks if task.status not in cancelled and evaluator.verify(task).result != PASSED]


def in_changes(task: CoreDocument, path: str) -> bool:
    """記録のパスが TASK の `changes` で許可されているか（§3.5）。"""
    return any(path == item or (item.endswith("/") and path.startswith(item)) for item in changes_of(task.frontmatter))


class Recorder:
    """TASK ごとに Core の verify を実行し、結果を確かめて記録を作る（§3.3〜§3.5）。書かない。"""

    def __init__(self, root: Path, schemas: Schemas, version: CoreVersion, argv: list[str], commit: str, timeout: str | None):
        self.root = root
        self.schemas = schemas
        self.version = version
        self.argv = argv
        self.commit = commit
        self.timeout = timeout
        self.reader = RecordReader(root, schemas)
        self._tree: TreePaths | None = None

    def position(self, task: CoreDocument) -> tuple[str, ...]:
        return (*self.schemas.verify_record_directory(str(task.id)), self.schemas.verify_record_name(self.commit))

    def run(self, task: CoreDocument) -> Record:
        arguments = [self.schemas.verify_operation, str(task.id), "--format", "json"]
        if self.timeout is not None:
            arguments += ["--timeout", self.timeout]
        output = core.run_core([*self.argv, *arguments], self.root)
        problems: list[str] = []
        record: Record | None = None
        try:
            record = self._record(task, arguments, output)
        except ResultUnusable as error:
            problems.append(str(error))
        problems += self._changes_after_run()  # 試験が作業ツリーを変えたことは、ほかの理由があっても知らせる
        if record is None:
            raise ResultUnusable("。".join(problems))
        if problems:  # 試験の合否は分かっているので、失敗が隠れないように書く
            raise ResultUnusable("。".join([*problems, f"この TASK の結果は {record.value['status']} だった（記録していない）"]))
        return record

    def _record(self, task: CoreDocument, arguments: list[str], output: core.CoreOutput | None) -> Record:
        """結果を §3.4 の1〜6の順に確かめ、記録を作る。"""
        if output is None:
            raise ResultUnusable("Core を起動できない")
        stderr = output.stderr.decode("utf-8", "replace")
        try:
            result = parse_json_object(output.stdout)
        except RecordInvalid as error:
            told = f"。Core の標準エラー出力: {gitutil.summary(stderr)}" if stderr.strip() else ""
            raise ResultUnusable(f"標準出力を結果として読めない（{error}）{told}") from error
        self._check_revision(result.get("revision"))
        status = result.get("status")
        recordable = self.schemas.recordable_results
        if not isinstance(status, str) or recordable.get(status) != output.exit_code:
            raise ResultUnusable(f"試験の合否を示す結果でない（status は {status}、終了コードは {output.exit_code}）{_core_reasons(result)}")
        commands = [item for item in _list(result.get("commands")) if isinstance(item, dict)]
        if status == FAILED and not any(item.get("status") == FAILED for item in commands):
            raise ResultUnusable(f"試験を起動する前の失敗で、試験の合否を示さない{_core_reasons(result)}")
        record = self._build(task, arguments, output, result, stderr)
        self._check_tree(task, commands)
        return record

    def _check_revision(self, revision: Any) -> None:
        expected = {"commit", "dirty"}
        if isinstance(revision, dict) and set(revision) == expected and revision["commit"] == self.commit and revision["dirty"] is False:
            return
        raise ResultUnusable(f"結果の revision が、{self.commit} の変更のない作業ツリーでない")

    def _build(
        self, task: CoreDocument, arguments: list[str], output: core.CoreOutput, result: dict[str, Any], stderr: str
    ) -> Record:
        """記録を作り、書くバイト列を、記録の読み方（08_plan_status §3）で読み直して確かめる。"""
        schemas = self.schemas
        value = {
            "operation": schemas.verify_operation,
            "status": result["status"],
            "exitCode": output.exit_code,
            "source": schemas.record_source,
            "sha256": hashlib.sha256(output.stdout).hexdigest(),
            "subjectCommit": self.commit,
            "role": schemas.record_role,
            "roleReason": schemas.record_role_reason,
            "argv": [schemas.record_core_name, *arguments],
            "cwd": schemas.record_cwd,
            "rawResult": result,
            "stderr": stderr,
        }
        position = self.position(task)
        try:
            data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            read = parse_json_record(data, schemas.record_max_bytes)
            self.reader.verify_record(read, "/".join(position), self.commit, str(task.id))
        except (RecordInvalid, UnicodeEncodeError, RecursionError) as error:
            raise ResultUnusable(f"妥当な記録にならない（{error}）") from error
        return Record(task, position, value, data)

    def _check_tree(self, task: CoreDocument, commands: list[dict[str, Any]]) -> None:
        """確かめた文書と試験が、対象のコミットの木にあるか（§3.4 の6）。"""
        try:
            if self._tree is None:
                self._tree = TreePaths(self.root, self.commit)
        except gitutil.GitFailed as error:
            raise ResultUnusable(f"対象のコミットの木を読めない（{gitutil.summary(str(error))}）") from error
        tests = [path for command in commands for path in _list(command.get("tests")) if isinstance(path, str)]
        paths = [task.path, *(document.path for document in self.version.scope_documents(task)), *tests]
        missing = [path for path in dict.fromkeys(paths) if not self._tree.contains(path)]
        if missing:
            raise ResultUnusable(f"確かめた文書か試験が、対象のコミットに入っていない（無視の設定に当たるなど）: {shown(missing)}")

    def _changes_after_run(self) -> list[str]:
        """実行の後に、HEAD か作業ツリーが変わったか（§3.4 の7）。"""
        problems: list[str] = []
        try:
            commit = gitutil.resolve_commit(self.root, "HEAD")
            if commit != self.commit:
                problems.append(f"実行の後に HEAD が {self.commit} から {commit} に変わった")
            changed = changed_paths(self.root)
        except gitutil.GitFailed as error:
            return [*problems, f"実行の後の作業ツリーの状態を読めない（{gitutil.summary(str(error))}）"]
        if changed:
            problems.append(
                f"実行の後に作業ツリーに変更がある: {shown(changed)}。試験が作るファイルは .gitignore に入れる（変わったファイルは元へ戻していない）"
            )
        return problems


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _core_reasons(result: dict[str, Any]) -> str:
    """Core の診断の要点。利用者が原因を調べられるように、message に添える。"""
    rows = [*_list(result.get("diagnostics"))]
    for target in _list(result.get("targetResults")):
        rows += _list(target.get("diagnostics")) if isinstance(target, dict) else []
    texts = []
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("code"), str):
            summary = row.get("summary")
            texts.append(f"{row['code']} {summary}" if isinstance(summary, str) else row["code"])
    texts = list(dict.fromkeys(texts))
    return f"。Core の診断: {shown(texts)}" if texts else ""
