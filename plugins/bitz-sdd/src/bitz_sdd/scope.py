"""`bitz-sdd scope` の実行（spec/14_scope.md §1、§2）。ファイルと Git と Core から値を集め、scope_rules で比べる。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import changes, core, gittree, gitutil
from bitz_sdd.basever import BaseUnavailable, resolve_base
from bitz_sdd.diagnostics import STATUS_EXIT, Collector
from bitz_sdd.schemas import Schemas
from bitz_sdd.scope_generated import commit_generated, worktree_generated
from bitz_sdd.scope_rules import (
    ChangedFiles,
    ComparisonInput,
    Problem,
    TaskVersions,
    Vocabulary,
    comparison_result,
    error_result,
    merge_problems,
    missing_ids,
    read_tasks,
    select_tasks,
    split_changes,
)
from bitz_sdd.scope_tasks import commit_tasks, worktree_tasks
from bitz_sdd.workspace import open_workspace

GIT_UNAVAILABLE = "EXT-GIT-UNAVAILABLE"


@dataclass
class ScopeOutcome:
    result: dict[str, Any]
    exit_code: int


class _Stopped(Exception):
    """診断があるので、比較の結果を出さずに止まる（§1）。"""

    def __init__(self, problems: Iterable[Problem]):
        super().__init__()
        self.problems = list(problems)


def vocabulary(schemas: Schemas) -> Vocabulary:
    return Vocabulary(
        task_id_re=schemas.task_id_re,
        statuses=(schemas.open_task_status, *schemas.closed_task_statuses),
        open_status=schemas.open_task_status,
        done_status=schemas.task_done_status,
        journal_dir=schemas.journal_dir,
        plans_dir=schemas.plans_dir,
        record_root=schemas.record_root,
    )


def run_scope(
    start: Path, requested: Sequence[str], base: str, schemas: Schemas, environment: Mapping[str, str]
) -> ScopeOutcome:
    collector = Collector(schemas)
    root = _checked_workspace(start, environment, collector)
    if root is not None:
        try:
            result = _compare(root, requested, base, schemas)
            return ScopeOutcome(result, STATUS_EXIT[result["status"]])
        except _Stopped as stopped:
            for problem in stopped.problems:
                collector.add(problem.code, problem.path, problem.message)
    result = error_result(requested, collector.as_json())
    return ScopeOutcome(result, STATUS_EXIT[result["status"]])


def _checked_workspace(start: Path, environment: Mapping[str, str], collector: Collector) -> Path | None:
    """手順1。ワークスペースのルート。使えなければ、診断を加えて None を返す。"""
    workspace = open_workspace(start, collector)
    if workspace is None:
        return None
    argv = core.compatible_core(environment, workspace.root, collector)
    if argv is None:
        return None
    if not core.check_result(argv, workspace.root, None):
        collector.add("EXT-CORE-CHECK-FAILED", None, "Core の check --full が通過状態でない（bitz check --full で理由を見る）")
        return None
    return workspace.root


def _compare(root: Path, requested: Sequence[str], base: str, schemas: Schemas) -> dict[str, Any]:
    """手順2〜6。"""
    try:
        commit = resolve_base(root, base)
    except BaseUnavailable as error:
        raise _Stopped([Problem("EXT-BASE-UNAVAILABLE", None, str(error))]) from error
    words = vocabulary(schemas)
    prefix = gitutil.show_prefix(root)
    repository = gitutil.toplevel(root)
    if prefix is None or repository is None:
        raise _Stopped([Problem(GIT_UNAVAILABLE, None, "ワークスペースの、リポジトリのルートからの位置を求められない")])
    with gittree.ObjectReader(root) as reader:
        tree = gittree.CommitTree(reader, commit, prefix)
        tasks = _tasks(root, tree, words, schemas)
        missing = missing_ids(requested, tasks)
        if missing:
            reason = f"指定した TASK が、基準版にも今の版にもない: {'、'.join(missing)}"
            raise _Stopped([Problem("EXT-TARGET-UNAVAILABLE", None, reason)])
        changed = _changed_files(root, repository, commit, prefix)
        generated = _generated(root, tree, schemas)
    given = ComparisonInput(tasks, select_tasks(requested, tasks, words), changed, generated)
    return comparison_result(commit, requested, given, words)


def _tasks(root: Path, tree: gittree.CommitTree, words: Vocabulary, schemas: Schemas) -> TaskVersions:
    """手順3の、2つの版の TASK。"""
    try:
        now_sources = worktree_tasks(root, schemas)
    except gitutil.GitFailed as error:
        reason = f"インデックスを読めない: {gitutil.summary(str(error))}"
        raise _Stopped([Problem(GIT_UNAVAILABLE, None, reason)]) from error
    base_sources = commit_tasks(tree, schemas)
    now, now_problems = read_tasks(now_sources.documents, words)
    base, base_problems = read_tasks(base_sources.documents, words)
    problems = merge_problems([*now_sources.problems, *now_problems], [*base_sources.problems, *base_problems])
    if problems:
        raise _Stopped(problems)
    return TaskVersions(now, base)


def _changed_files(root: Path, repository: Path, commit: str, prefix: str) -> ChangedFiles:
    """手順4。"""
    try:
        return split_changes(changes.repository_changes(root, repository, commit), prefix)
    except gitutil.GitFailed as error:
        reason = f"変えたファイルの一覧を求められない: {gitutil.summary(str(error))}"
        raise _Stopped([Problem(GIT_UNAVAILABLE, None, reason)]) from error


def _generated(root: Path, tree: gittree.CommitTree, schemas: Schemas) -> frozenset[str]:
    """手順5。"""
    now, base = worktree_generated(root, schemas), commit_generated(tree, root, schemas)
    problems = merge_problems(now.problems, base.problems)
    if problems:
        raise _Stopped(problems)
    return now.paths | base.paths
