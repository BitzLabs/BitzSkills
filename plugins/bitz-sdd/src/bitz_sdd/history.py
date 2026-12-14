"""PLAN の履歴から、段階の始まりと、人に見せる変更を求める（spec/10_plan_pass.md §3）。

コミットを1つずつ見るが、Git の起動は、コミットの数によらない（差は `git diff-tree --stdin`、内容は `git cat-file --batch` でまとめて読む）。
どの関数も、Git から取り出せなければ gitutil.GitFailed を投げる。取り出せないことを「ない」として扱わない。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd import gitutil
from bitz_sdd.changes import ChangeSets
from bitz_sdd.config import CONFIG_RELATIVE
from bitz_sdd.coredocs import read_core_text
from bitz_sdd.coreversion import CORE_PATHS, CoreVersion, DocumentParser
from bitz_sdd.gittree import ObjectReader
from bitz_sdd.plan_eval import has_pass_record, phase_of
from bitz_sdd.plans import PASSED_KEY, PLAN, PlanDocument, classify_name, id_of, single_plans, stored_plan
from bitz_sdd.schemas import Schemas
from bitz_sdd.task_rules import X_PHASE, X_PLAN, X_RISK

TASKS_PATH = ".spec/tasks"
# 2つの木か、コミットとその親の差の、パスの出し方。サブモジュールの ignore と利用者の diff.relative によらない（08 §2.3 と同じ理由）
DIFF_TREE = ("diff-tree", "-r", "--name-only", "--no-renames", "--no-relative", "--ignore-submodules=none", "-z")
# 合流では、どの親とも違うファイルを出す（-c）
DIFF_COMMITS = (*DIFF_TREE, "--root", "-c", "--no-commit-id", "--stdin")

PREVIOUS_PHASE = "previous-phase"
ACTIVATED = "activated"


@dataclass(frozen=True)
class PlanVersion:
    """対象の PLAN を読めて値を使える版。"""

    commit: str
    plan: PlanDocument

    @property
    def status(self) -> str:
        return self.plan.frontmatter["status"]


@dataclass(frozen=True)
class TaskFacts:
    """TASK の文書の1つの版の、段階と帯。"""

    id: str
    place: tuple[str, str] | None  # 属していた PLAN の ID と段階の ID
    risk: str | None


@dataclass
class TaskHistory:
    """TASK の `id` ごとの、どれかの版での段階と帯（§3.4）。"""

    places: dict[str, set[tuple[str, str]]] = field(default_factory=dict)
    risks: dict[str, set[str]] = field(default_factory=dict)


class PlanHistory:
    """対象のコミットから見た、PLAN の対象の段階の履歴。"""

    def __init__(
        self,
        reader: ObjectReader,
        changes: ChangeSets,
        root: Path,
        schemas: Schemas,
        plan: PlanDocument,
        phase_id: str,
        commit: str,
    ):
        self.reader = reader
        self.changes = changes
        self.root = root
        self.schemas = schemas
        self.plan_id = plan.id
        self.phase_id = phase_id
        self.commit = commit
        prefix = gitutil.show_prefix(root)
        if prefix is None:
            raise gitutil.GitFailed("ワークスペースの、リポジトリのルートからの位置を求められない")
        self._prefix = tuple(part for part in prefix.split("/") if part)
        self._plans: dict[str, PlanDocument | None] = {}  # 置き場の木の ID → 対象の PLAN
        self._facts: dict[str, TaskFacts | None] = {}  # TASK の文書の内容の ID → 段階と帯
        self.now = self._current(plan)
        self.activated, self.later = self._versions()
        # 段階の始まり S と、間のコミット
        previous = self._previous_pass()
        self.since = previous if previous is not None else self.activated.commit
        self.reason = PREVIOUS_PHASE if previous is not None else ACTIVATED
        self.between = self._list(commit, f"^{self.since}")
        # S が X からなら、X 自身の変更も見て、X の第1親とも比べる
        self.before: str | None = None
        if previous is None:
            self.between.append(self.since)
            self.before = self._first_parent(self.since)

    # 始まり（§3.1）

    def _current(self, plan: PlanDocument) -> PlanVersion:
        """C の版。無視の設定などで、作業ツリーの PLAN が C に入っていなければ、履歴を求められない。"""
        version = self._plan_at(self.commit)
        if version is None or version.frontmatter != plan.frontmatter:
            raise gitutil.GitFailed(f"作業ツリーの {plan.path} と同じ内容の PLAN が、HEAD のコミットにない（無視の設定に当たるなど）")
        return PlanVersion(self.commit, version)

    def _versions(self) -> tuple[PlanVersion, list[PlanVersion]]:
        """始まりの版 X と、後の版（X と C を含む）。"""
        commits = self._list(self.commit, paths=(self.schemas.plans_dir,))
        versions = [PlanVersion(commit, plan) for commit in commits if (plan := self._plan_at(commit)) is not None]
        if self.commit not in commits:
            versions.append(self.now)
        active = self.schemas.passable_plan_statuses
        first = next((index for index, version in enumerate(versions) if version.status in active), None)
        if first is None:
            raise gitutil.GitFailed(f"{self.plan_id} が active の版が、履歴にない")
        # 並びは親が先なので、X より後のコミットは X の祖先でない
        return versions[first], [version for version in versions[first:] if not self._is_draft(version.plan)]

    def _is_draft(self, plan: PlanDocument) -> bool:
        """下書きの版か。古い枝の下書きを数えないように除く。"""
        return plan.frontmatter["status"] == self.schemas.new_plan_status

    def _previous_pass(self) -> str | None:
        """直前の段階の通過の記録のコミット。最初の段階か、始まりに使えなければ None。"""
        order = self.now.plan.phase_ids()
        index = order.index(self.phase_id)
        if index == 0:
            return None
        recorded = [
            (version.commit, phase[PASSED_KEY].get("commit"))
            for version in self.later
            if (phase := phase_of(version.plan, order[index - 1])) is not None and has_pass_record(phase)
        ]
        values = {value for _, value in recorded}
        if len(values) != 1:
            return None
        commit = values.pop()
        if not isinstance(commit, str) or not self.schemas.pass_commit_re.fullmatch(commit) or not self.reader.is_commit(commit):
            return None
        is_before = self._is_proper_ancestor(commit, self.commit) and self._is_proper_ancestor(commit, recorded[0][0])
        return commit if is_before else None

    # 通過の条件と段階（§3.2）

    def exit_history(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        # C が並びにない場合も、最後の版として加えてある
        for version in self.later:
            phase = phase_of(version.plan, self.phase_id)
            if phase is not None and (not rows or rows[-1]["exit"] != phase["exit"]):
                rows.append({"commit": version.commit, "exit": phase["exit"]})
        return rows

    def removed_phases(self) -> list[str]:
        """前の通過の後に消えた段階の ID（数字の順）。"""
        start = self._plan_at(self.since) or self.activated.plan
        between = set(self.between)
        found = set(start.phase_ids())
        for version in self.later:
            if version.commit in between:
                found.update(version.plan.phase_ids())
        return sorted(found - set(self.now.plan.phase_ids()), key=lambda phase_id: int(phase_id[1:]))

    def replaced_plans(self) -> list[str]:
        """X のコミットが消した active の PLAN の ID。前の段階で確かめていれば（X が S か、その祖先）見ない。"""
        if self.activated.commit not in self.between:
            return []
        parent = self._first_parent(self.activated.commit)
        if parent is None:
            return []
        present = {id_of(self.schemas, PLAN, name) for name in self._plan_files(self.activated.commit)}
        active = self.schemas.passable_plan_statuses
        found: set[str] = set()
        for name, object_id in self._plan_files(parent).items():
            if id_of(self.schemas, PLAN, name) not in present:
                plan = stored_plan(self.schemas, name, self.reader.read(object_id, b"blob"))
                if plan.usable and plan.frontmatter["status"] in active:
                    found.add(plan.id)
        return sorted(found)

    # 検査（§3.3）

    def check_inputs(self, used: Iterable[str], parser: DocumentParser) -> tuple[list[CoreVersion], list[bytes]]:
        """検査の保護と tests の比較に使う版（先頭は C）。間のコミットでだけ使った設定や試験も拾う。"""
        commits = dict.fromkeys([self.commit, self.since, self.before, *used, *self.between])
        versions: list[CoreVersion] = []
        configs: dict[str, bytes] = {}
        blobs: dict[str, bytes] = {}
        seen: set[tuple[tuple[str, str], ...]] = set()
        for commit in commits:
            if commit is None:
                continue
            config = self.reader.entry(commit, (*self._prefix, *CONFIG_RELATIVE.split("/")))
            if config is not None and config.is_file and config.object_id not in configs:
                configs[config.object_id] = self.reader.read(config.object_id, b"blob")
            # 同じ木の組合せは1回だけ調べ、別の版でも同じ文書の内容は読み直さない。
            trees = tuple(
                (path, item.object_id)
                for path in CORE_PATHS
                if (item := self.reader.entry(commit, (*self._prefix, *path.split("/")))) is not None and item.is_tree
            )
            if trees in seen:
                continue
            seen.add(trees)
            contents: dict[str, bytes] = {}
            for path, tree in trees:
                for name, oid in self.reader.files(tree):
                    if name.endswith(".md"):
                        if oid not in blobs:
                            blobs[oid] = self.reader.read(oid, b"blob")
                        contents[f"{path}/{name}"] = blobs[oid]
            versions.append(parser.version(contents))
        return versions, list(configs.values())

    def compared(self, used: Iterable[str]) -> list[str]:
        """C の木と比べるコミット（§3.3 の2と3）。"""
        start = self.since if self.reason == PREVIOUS_PHASE else self.before
        return [commit for commit in dict.fromkeys([*([start] if start is not None else []), *used]) if commit != self.commit]

    def changed_paths(self, used: Iterable[str]) -> list[str]:
        """間のコミットごとの変更と、始まりと使った記録のコミットから C への木の差（コードポイントの順）。"""
        commits = "".join(f"{commit}\n" for commit in self.between).encode("ascii")
        found = self.changes.relative(gitutil.run_git(self.root, *DIFF_COMMITS, stdin=commits))
        for origin in self.compared(used):
            found |= self.changes.relative(gitutil.run_git(self.root, *DIFF_TREE, origin, self.commit))
        return sorted(found)

    # TASK（§3.4）

    def tasks(self) -> TaskHistory:
        first = self.activated.commit
        commits = [first, *self._list(self.commit, f"^{first}", paths=(TASKS_PATH, self.schemas.plans_dir)), self.commit]
        history = TaskHistory()
        places: set[str] = set()
        for commit in commits:
            plan = self._plan_at(commit)
            if plan is not None and not self._is_draft(plan):
                item = self.reader.entry(commit, (*self._prefix, *TASKS_PATH.split("/")))
                if item is not None and item.is_tree:
                    places.add(item.object_id)
        documents = {object_id for tree in places for path, object_id in self.reader.files(tree) if path.endswith(".md")}
        for object_id in sorted(documents):
            if object_id not in self._facts:
                self._facts[object_id] = self._task_facts(self.reader.read(object_id, b"blob"))
            facts = self._facts[object_id]
            if facts is not None:
                if facts.place is not None:
                    history.places.setdefault(facts.id, set()).add(facts.place)
                if facts.risk is not None:
                    history.risks.setdefault(facts.id, set()).add(facts.risk)
        return history

    def _task_facts(self, data: bytes) -> TaskFacts | None:
        document = read_core_text(data)
        if document is None:
            return None
        identifier, plan_id, phase_id, risk = (document.frontmatter.get(key) for key in ("id", X_PLAN, X_PHASE, X_RISK))
        if not isinstance(identifier, str) or not self.schemas.task_id_re.fullmatch(identifier):
            return None
        belongs = (
            isinstance(plan_id, str)
            and isinstance(phase_id, str)
            and self.schemas.plan_id_re.fullmatch(plan_id)
            and self.schemas.phase_id_re.fullmatch(phase_id)
        )
        known = isinstance(risk, str) and risk in self.schemas.band_order
        return TaskFacts(identifier, (plan_id, phase_id) if belongs else None, risk if known else None)

    # Git

    def _list(self, *revisions: str, paths: tuple[str, ...] = ()) -> list[str]:
        """コミットの並び（親が先）。paths があれば、その置き場のどれかを変えたもの。"""
        options = ("--topo-order", "--reverse", "--full-history") if paths else ()
        output = gitutil.run_git(self.root, "--literal-pathspecs", "rev-list", *options, *revisions, "--", *paths)
        return output.decode("ascii").split()

    def _first_parent(self, commit: str) -> str | None:
        _, *parents = gitutil.run_git(self.root, "rev-list", "--no-walk", "--parents", commit, "--").decode("ascii").split()
        return parents[0] if parents else None

    def _is_proper_ancestor(self, commit: str, other: str) -> bool:
        """commit が other の祖先（自身を除く）か。"""
        # `git rev-list --max-count=1 <commit> ^<other>` は、コミットの日時が逆転した履歴で途中で打ち切り、祖先を祖先でないと答える
        return commit != other and gitutil.is_ancestor(self.root, commit, other)

    def _plan_files(self, commit: str) -> dict[str, str]:
        """コミットの木の、置き場の直下の PLAN ファイル（名前と内容の ID）。"""
        item = self.reader.entry(commit, (*self._prefix, *self.schemas.plans_dir.split("/")))
        return self._plan_names(item.object_id) if item is not None and item.is_tree else {}

    def _plan_names(self, tree: str) -> dict[str, str]:
        return {
            item.name: item.object_id
            for item in self.reader.items(tree)
            if item.is_file and classify_name(self.schemas, item.name) == PLAN
        }

    def _plan_at(self, commit: str) -> PlanDocument | None:
        """コミットの版の対象の PLAN。ちょうど1つで値を使えるものでなければ None（08 §6.2 の「基準版の PLAN」と同じ読み方）。"""
        item = self.reader.entry(commit, (*self._prefix, *self.schemas.plans_dir.split("/")))
        if item is None or not item.is_tree:
            return None
        if item.object_id not in self._plans:
            names = {
                name: object_id
                for name, object_id in self._plan_names(item.object_id).items()
                if id_of(self.schemas, PLAN, name) == self.plan_id
            }
            contents = {name: self.reader.read(object_id, b"blob") for name, object_id in names.items()}
            self._plans[item.object_id] = single_plans(self.schemas, contents).get(self.plan_id)
        return self._plans[item.object_id]
