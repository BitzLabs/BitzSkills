"""変えたファイルを、比べる TASK の変更範囲で分け、結果を組み立てる（spec/14_scope.md §3〜§6）。

値だけを受け取って値を返す。ファイル、Git、環境変数、プロセスは、scope.py と、そこから呼ぶ読み取りのモジュールが扱う。
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from bitz_sdd import __version__

SCOPE_OPERATION = "scope"
TASK_UNREADABLE = "SCOPE-TASK-UNREADABLE"
NOW_LABEL, BASE_LABEL = "今の版", "基準版"

# 比べないファイルの分類（結果の excluded のキー。§5 の表の順）
JOURNAL, PLANS, RECORDS, TASK_DOCUMENTS, GENERATED = "journal", "plans", "records", "taskDocuments", "generated"
EXCLUDED_KINDS = (JOURNAL, PLANS, RECORDS, TASK_DOCUMENTS, GENERATED)


@dataclass(frozen=True)
class Vocabulary:
    """スキーマから読んだ語彙と置き場。"""

    task_id_re: re.Pattern[str]
    statuses: tuple[str, ...]
    open_status: str
    done_status: str
    journal_dir: str
    plans_dir: str
    record_root: str


@dataclass(frozen=True)
class Problem:
    """比較を止める理由。診断1件に当たる。"""

    code: str
    path: str | None
    message: str


@dataclass(frozen=True)
class Task:
    """ある版の TASK。"""

    id: str
    status: str
    changes: tuple[str, ...]
    requires: tuple[str, ...]
    path: str  # 文書のパス


@dataclass(frozen=True)
class TaskVersions:
    """今の版と基準版の TASK（ID → TASK）。"""

    now: Mapping[str, Task]
    base: Mapping[str, Task]


@dataclass(frozen=True)
class Selection:
    """比べる TASK と、比べる TASK でない待っている TASK（§3.2）。"""

    compared: tuple[str, ...]
    waiting: Mapping[str, tuple[str, ...]]  # ID → 待っている理由の TASK の ID
    in_progress: frozenset[str]


@dataclass(frozen=True)
class ChangedFiles:
    """変えたファイル（§4）。パスの末尾の / は除いてある。"""

    # ワークスペースのルートからのパス → 末尾に / の付いた形だけで出たか（中に別の Git のリポジトリがある未追跡のディレクトリ）
    files: Mapping[str, bool]
    outside_workspace: tuple[str, ...]  # リポジトリのルートからのパス


def merge_problems(now: Iterable[Problem], base: Iterable[Problem]) -> list[Problem]:
    """2つの版の理由を、コードとパスごとに1件にまとめ、どの版かを message に書く。同じ版の同じ場所は、先の理由だけを使う。"""
    messages: dict[tuple[str, str | None], dict[str, str]] = {}
    for label, problems in ((NOW_LABEL, now), (BASE_LABEL, base)):
        for problem in problems:
            messages.setdefault((problem.code, problem.path), {}).setdefault(label, problem.message)
    return [
        Problem(code, path, "。".join(f"{label}: {message}" for label, message in found.items()))
        for (code, path), found in messages.items()
    ]


# TASK の値（§3.1）


def _strings(mapping: Mapping[str, Any], key: str) -> tuple[str, ...] | None:
    """文字列の配列。キーがなければ空、文字列の配列でなければ None。"""
    value = mapping.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    return tuple(value)


def _task_id(frontmatter: Mapping[str, Any], vocabulary: Vocabulary) -> str | None:
    value = frontmatter.get("id")
    return value if isinstance(value, str) and vocabulary.task_id_re.fullmatch(value) else None


def _read_task(path: str, frontmatter: Mapping[str, Any], vocabulary: Vocabulary) -> Task | str:
    """TASK の値。使えなければ理由。"""
    task_id = _task_id(frontmatter, vocabulary)
    if task_id is None:
        return "id が TASK の ID の形でない"
    status = frontmatter.get("status")
    if status not in vocabulary.statuses:
        return f"status が {'、'.join(vocabulary.statuses)} のどれでもない"
    changes = _strings(frontmatter, "changes")
    if changes is None:
        return "changes が文字列の配列でない"
    relations = frontmatter.get("relations", {})
    if not isinstance(relations, dict):
        return "relations がマッピングでない"
    requires = _strings(relations, "requires")
    if requires is None:
        return "relations.requires が文字列の配列でない"
    return Task(task_id, str(status), changes, requires, path)


def read_tasks(
    documents: Mapping[str, Mapping[str, Any]], vocabulary: Vocabulary
) -> tuple[dict[str, Task], list[Problem]]:
    """1つの版の文書（パス → フロントマター）から、TASK（ID → TASK）と、使えない文書の理由を求める。"""
    tasks: dict[str, Task] = {}
    problems: list[Problem] = []
    places: dict[str, list[str]] = {}  # 値が使えない文書も、同じ id の相手に数える
    for path in sorted(documents):
        task_id = _task_id(documents[path], vocabulary)
        if task_id is not None:
            places.setdefault(task_id, []).append(path)
        task = _read_task(path, documents[path], vocabulary)
        if isinstance(task, str):
            problems.append(Problem(TASK_UNREADABLE, path, task))
        else:
            tasks[task.id] = task
    for task_id, paths in places.items():
        if len(paths) > 1:
            problems += [Problem(TASK_UNREADABLE, path, f"同じ id（{task_id}）の文書が2つ以上ある") for path in paths]
    return tasks, problems


# 比べる TASK（§3.2）


def missing_ids(requested: Iterable[str], tasks: TaskVersions) -> list[str]:
    """指定した ID のうち、どちらの版にもないもの。"""
    return sorted(task_id for task_id in set(requested) if task_id not in tasks.now and task_id not in tasks.base)


def _in_progress(task_id: str, tasks: TaskVersions, vocabulary: Vocabulary) -> bool:
    now, base = tasks.now.get(task_id), tasks.base.get(task_id)
    if any(task is not None and task.status == vocabulary.open_status for task in (now, base)):
        return True
    return base is None and now is not None and now.status == vocabulary.done_status


def _waits_for(task: Task | None, finished: set[str], vocabulary: Vocabulary) -> tuple[str, ...]:
    """今の版で open の TASK が待っている、finished（今の版で done の TASK）でない TASK の ID。"""
    if task is None or task.status != vocabulary.open_status:
        return ()
    required = {value for value in task.requires if vocabulary.task_id_re.fullmatch(value)}
    return tuple(sorted(required - finished))


def select_tasks(requested: Iterable[str], tasks: TaskVersions, vocabulary: Vocabulary) -> Selection:
    in_progress = {task_id for task_id in (*tasks.now, *tasks.base) if _in_progress(task_id, tasks, vocabulary)}
    finished = {task_id for task_id, task in tasks.now.items() if task.status == vocabulary.done_status}
    waits = {task_id: _waits_for(tasks.now.get(task_id), finished, vocabulary) for task_id in sorted(in_progress)}
    waiting = {task_id: requires for task_id, requires in waits.items() if requires}
    compared = set(requested) or in_progress - waiting.keys()
    return Selection(
        tuple(sorted(compared)),
        {task_id: requires for task_id, requires in waiting.items() if task_id not in compared},
        frozenset(in_progress),
    )


# 変更範囲と加えた項目（§3.3、§3.4）


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def in_scope(path: str, is_directory: bool, item: str) -> bool:
    """パスが、変更範囲の項目に入るか。is_directory は、末尾に / を付けた形で比べるもの（§4）。"""
    path, item = _nfc(path), _nfc(item)
    if not item.endswith("/"):
        return not is_directory and path == item
    return f"{path}/".startswith(item) if is_directory else path.startswith(item) and path != item


def _added_items(task_id: str, tasks: TaskVersions) -> list[str]:
    now, base = tasks.now.get(task_id), tasks.base.get(task_id)
    known = {_nfc(item) for item in base.changes} if base is not None else set()
    return sorted({item for item in now.changes if _nfc(item) not in known}) if now is not None else []


def _added(selection: Selection, tasks: TaskVersions) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for task_id in sorted({*selection.compared, *selection.waiting}):
        is_new, items = task_id not in tasks.base, _added_items(task_id, tasks)
        if is_new or items:
            result.append({"id": task_id, "new": is_new, "changes": items})
    return result


# 変えたファイルの分け方（§4、§5）


def split_changes(paths: Iterable[str], prefix: str) -> ChangedFiles:
    """リポジトリのルートからのパスを、ワークスペースの中と外に分ける。

    prefix は、リポジトリのルートからワークスペースのルートまでの位置（末尾に / が付く。同じ場所なら空）。
    同じ場所が末尾の / のある形とない形の両方で出れば、1つにまとめ、ない形とする。
    """
    files: dict[str, bool] = {}
    outside: set[str] = set()
    for path in paths:
        is_directory = path.endswith("/")
        place = path[:-1] if is_directory else path
        if place.startswith(prefix):
            relative = place[len(prefix) :]
            files[relative] = files.get(relative, True) and is_directory
        else:
            outside.add(place)
    return ChangedFiles(files, tuple(sorted(outside)))


def _is_record(path: str, vocabulary: Vocabulary) -> bool:
    """`.spec/extensions/<名前>/` の配下か。`.spec/extensions/` の直下のファイルは記録でない。"""
    root = vocabulary.record_root + "/"
    return path.startswith(root) and "/" in path[len(root) :]


def _record(path: str, compared: tuple[str, ...], vocabulary: Vocabulary) -> dict[str, Any]:
    """記録の結果の形。TASK の ID は、`<名前>/<TASK-ID>/` の配下のパスだけが持つ。"""
    _, _, below = path[len(vocabulary.record_root) + 1 :].partition("/")
    directory, separator, _ = below.partition("/")
    owner = directory if separator and vocabulary.task_id_re.fullmatch(directory) else None
    return {"path": path, "task": owner, "compared": owner in compared}


@dataclass(frozen=True)
class ComparisonInput:
    """分け方の入力。"""

    tasks: TaskVersions
    selection: Selection
    changed: ChangedFiles
    generated: frozenset[str]  # 生成物の一覧（§5.1）

    def task_documents(self) -> frozenset[str]:
        """進行中の TASK か比べる TASK の、今の版か基準版の文書のパス。"""
        ids = {*self.selection.in_progress, *self.selection.compared}
        versions = (self.tasks.now, self.tasks.base)
        return frozenset(version[task_id].path for version in versions for task_id in ids if task_id in version)

    def scopes(self) -> list[tuple[str, tuple[str, ...]]]:
        """比べる TASK の ID と変更範囲（今の版に文書がなければ空）。"""
        now = self.tasks.now
        return [(task_id, now[task_id].changes) for task_id in self.selection.compared if task_id in now]


def _excluded_kind(path: str, documents: frozenset[str], generated: frozenset[str], vocabulary: Vocabulary) -> str | None:
    """比べないファイルの分類。§5 の表の順に見て、最初に当たるものとする。"""
    for kind, place in ((JOURNAL, vocabulary.journal_dir), (PLANS, vocabulary.plans_dir)):
        if path == place or path.startswith(place + "/"):
            return kind
    if _is_record(path, vocabulary):
        return RECORDS
    if path in documents:
        return TASK_DOCUMENTS
    return GENERATED if path in generated else None


def _classify(given: ComparisonInput, vocabulary: Vocabulary) -> dict[str, Any]:
    documents, scopes = given.task_documents(), given.scopes()
    outside: list[str] = []
    inside: list[dict[str, Any]] = []
    excluded: dict[str, list[Any]] = {kind: [] for kind in EXCLUDED_KINDS}
    for path, is_directory in sorted(given.changed.files.items()):
        kind = _excluded_kind(path, documents, given.generated, vocabulary)
        if kind is not None:
            excluded[kind].append(path)
            continue
        owners = [task_id for task_id, items in scopes if any(in_scope(path, is_directory, item) for item in items)]
        if owners:
            inside.append({"path": path, "tasks": owners})
        else:
            outside.append(path)
    excluded[RECORDS] = [_record(path, given.selection.compared, vocabulary) for path in excluded[RECORDS]]
    return {"outside": outside, "inside": inside, "excluded": excluded}


# 結果（§6）


def _result(status: str, base: str | None, requested: Iterable[str]) -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "tool": "bitz-sdd",
        "toolVersion": __version__,
        "operation": SCOPE_OPERATION,
        "status": status,
        "base": base,
        "requested": sorted(set(requested)),
        "compared": [],
        "waiting": [],
        "added": [],
        "outside": [],
        "outsideWorkspace": [],
        "inside": [],
        "excluded": {kind: [] for kind in EXCLUDED_KINDS},
        "diagnostics": [],
    }


def error_result(requested: Iterable[str], diagnostics: list[dict[str, object]]) -> dict[str, Any]:
    """比較の結果を示さずに止まった結果（§1）。"""
    return {**_result("error", None, requested), "diagnostics": diagnostics}


def comparison_result(
    base: str, requested: Iterable[str], given: ComparisonInput, vocabulary: Vocabulary
) -> dict[str, Any]:
    """比較を終えた結果。範囲の外のファイルか、ワークスペースの外のファイルがあれば failed とする。"""
    tasks, selection, outside_workspace = given.tasks, given.selection, list(given.changed.outside_workspace)
    classified = _classify(given, vocabulary)
    status = "failed" if classified["outside"] or outside_workspace else "passed"
    paths = {**{i: task.path for i, task in tasks.base.items()}, **{i: task.path for i, task in tasks.now.items()}}
    return {
        **_result(status, base, requested),
        **classified,
        "outsideWorkspace": outside_workspace,
        "compared": [{"id": task_id, "path": paths[task_id]} for task_id in selection.compared],
        "waiting": [
            {"id": task_id, "path": paths[task_id], "requires": list(requires)}
            for task_id, requires in sorted(selection.waiting.items())
        ],
        "added": _added(selection, tasks),
    }
