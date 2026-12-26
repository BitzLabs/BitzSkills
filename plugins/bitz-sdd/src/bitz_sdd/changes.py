"""あるコミットからの変えたパスの集合（spec/08_plan_status.md §2.3）。"""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from bitz_sdd import gittree, gitutil
from bitz_sdd.listing import lstat_or_none
from bitz_sdd.paths import self_and_ancestors
from bitz_sdd.schemas import Schemas

COMMIT_RE = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
CONFIG_DIRECTORY = ".spec"
CONFIG_SUFFIX = "/.spec/bitz.yaml"
# autoRefreshIndex が false だと、日時だけが変わって内容の同じファイルが差として出る。サブモジュールの扱いは引数で決める
# （`.gitmodules` の ignore は、-c の設定より優先する）
DIFF = ("-c", "diff.autoRefreshIndex=true", *gitutil.SHOW_UNTRACKED, "diff")
DIFF_OPTIONS = ("--name-only", "-z", "--no-renames", "--no-relative", "--ignore-submodules=none")
DIFF_TREE = ("diff-tree", "-r", "--name-only", "--no-renames", "--no-relative", "--ignore-submodules=none", "-z")
UNSTAGED = (*DIFF, *DIFF_OPTIONS, "--")  # インデックスから作業ツリーへの差
TREE_PATHS_PER_CALL = 500
# 改行コードの変換の警告を出させない（標準エラー出力に何かがあれば集合を求められないものとする。08_plan_status §2.3、14_scope §4）
NO_NEWLINE_WARNINGS = ("-c", "core.safecrlf=false")


@dataclass(frozen=True)
class ChangeSet:
    paths: tuple[str, ...]  # 変えたパス（ワークスペースのルートからの相対。コードポイントの順）
    nested: tuple[tuple[str, str], ...] = ()  # 入れ子のワークスペースを理由に除いたパスと、そのルート


def _committed(commit: str) -> tuple[str, ...]:
    """コミットからインデックスへの差を求める、Git の引数。"""
    # `^{commit}` を付けて、木やブロブの ID をコミットとして扱わない
    return (*DIFF, "--cached", *DIFF_OPTIONS, f"{commit}^{{commit}}", "--")


def _run_silent(directory: Path, *args: str) -> bytes:
    """Git を起動する。正常に終わっても、標準エラー出力に何かを書けば失敗とする。

    中を調べられないディレクトリがあると、Git は警告だけを出して正常に終わり、中のファイルが一覧から抜けるためである。
    """
    output, messages = gitutil.run_git_with_messages(directory, *args)
    if messages:
        raise gitutil.GitFailed(messages)
    return output


def _untracked(directory: Path) -> bytes:
    """ディレクトリの配下の、未追跡のファイル（リポジトリのルートからのパス。NUL 区切り）。"""
    return _run_silent(directory, "ls-files", "--others", "--exclude-standard", "--full-name", "-z")


def repository_changes(root: Path, repository_root: Path, commit: str) -> frozenset[str]:
    """リポジトリの全体の、コミットからの変えたパス（リポジトリのルートからの相対。何も除かない。14_scope §4）。

    中に別の Git のリポジトリがある未追跡のディレクトリは、Git が出すとおり、末尾に / を付ける。求められないか、Git が標準エラー出力に
    何かを書くか、パスを UTF-8 として読めなければ、gitutil.GitFailed を投げる。
    """
    outputs = (
        _run_silent(root, *NO_NEWLINE_WARNINGS, *UNSTAGED),
        _untracked(repository_root),
        _run_silent(root, *NO_NEWLINE_WARNINGS, *_committed(commit)),
    )
    try:
        return frozenset(raw.decode("utf-8") for output in outputs for raw in output.split(b"\0") if raw)
    except UnicodeDecodeError as error:
        raise gitutil.GitFailed(f"UTF-8 として読めないパスがある: {error.object!r}") from error


class ChangeSets:
    """変えたパスの集合を求め、1回の実行の中で使い回す。

    Git の起動は、作業ツリーの側（インデックスとの差、未追跡）が1回ずつ、コミットの側が、異なるコミットごとにインデックスとの差の1回と、
    作業ツリーに入れ子のワークスペースの候補があるときの木の一覧である。
    """

    def __init__(self, root: Path, schemas: Schemas):
        self.root = root
        self.schemas = schemas
        self._prefix: str | None = None
        self._prefix_known = False
        self._worktree: frozenset[str] | None = None
        self._worktree_problem: gitutil.GitFailed | None = None
        self._sets: dict[tuple[str, tuple[str, ...]], ChangeSet | None] = {}
        self._problems: dict[str, str] = {}
        self._raw_since: dict[str, frozenset[str]] = {}
        self._between_sets: dict[tuple[str, str, tuple[str, ...]], ChangeSet | None] = {}
        self._between_problems: dict[tuple[str, str], str] = {}
        self._nested_in_worktree: dict[str, bool] = {}
        self._nested_in_commit: dict[str, dict[str, bool]] = {}

    def since(self, commit: str) -> ChangeSet | None:
        """コミットからの変えたパス。求められなければ None（「変更なし」と区別する）。"""
        return self.since_with_nested(commit, (commit,))

    def since_with_nested(self, commit: str, nested_commits: Iterable[str]) -> ChangeSet | None:
        """コミットからの変えたパス（指定された全コミットの木と作業ツリーにある入れ子を除く）。"""
        nested_key = tuple(sorted(set(nested_commits)))
        key = (commit, nested_key)
        if key not in self._sets:
            try:
                self._sets[key] = self._compute(commit, nested_key)
            except gitutil.GitFailed as error:
                self._sets[key] = None
                self._problems[commit] = gitutil.summary(str(error))
        return self._sets[key]

    def problem(self, commit: str) -> str:
        """`since` が None を返した理由（1行）。"""
        return self._problems.get(commit, "")

    def between(self, first: str, second: str, nested_commits: Iterable[str]) -> ChangeSet | None:
        """2つのコミットの木間の差（§2.3 の除外と、指定された全コミットの木・作業ツリーにある入れ子を除く）。"""
        nested_key = tuple(sorted(set(nested_commits)))
        key = (first, second, nested_key)
        if key not in self._between_sets:
            try:
                self._between_sets[key] = self._compute_between(first, second, nested_key)
            except gitutil.GitFailed as error:
                self._between_sets[key] = None
                self._between_problems[(first, second)] = gitutil.summary(str(error))
        return self._between_sets[key]

    def between_problem(self, first: str, second: str) -> str:
        """`between` が None を返した理由（1行）。"""
        return self._between_problems.get((first, second), "")

    def _raw_changes_since(self, commit: str) -> frozenset[str]:
        if commit not in self._raw_since:
            if not COMMIT_RE.fullmatch(commit):
                raise gitutil.GitFailed("コミットの ID の形でない")
            worktree = self._worktree_changes()
            committed = _run_silent(self.root, *NO_NEWLINE_WARNINGS, *_committed(commit))
            self._raw_since[commit] = frozenset(
                path for path in worktree | self.relative(committed) if not self._excluded(path)
            )
        return self._raw_since[commit]

    def _compute(self, commit: str, nested_commits: tuple[str, ...]) -> ChangeSet:
        changed = self._raw_changes_since(commit)
        roots = self.nested_roots_all(nested_commits, changed)
        return ChangeSet(tuple(sorted(changed - roots.keys())), tuple(sorted(roots.items())))

    def _compute_between(self, first: str, second: str, nested_commits: tuple[str, ...]) -> ChangeSet:
        if not COMMIT_RE.fullmatch(first) or not COMMIT_RE.fullmatch(second):
            raise gitutil.GitFailed("コミットの ID の形でない")
        output = gitutil.run_git(self.root, *DIFF_TREE, f"{first}^{{commit}}", f"{second}^{{commit}}")
        changed = {path for path in self.relative(output) if not self._excluded(path)}
        roots = self.nested_roots_all(nested_commits, changed)
        return ChangeSet(tuple(sorted(changed - roots.keys())), tuple(sorted(roots.items())))

    def nested_roots(self, commit: str, paths: Iterable[str]) -> dict[str, str]:
        """入れ子のワークスペース（コミットの木と作業ツリーの両方にあるもの）のルート自身かその配下のパスと、最も内側のルート。

        Git から取り出せなければ、gitutil.GitFailed を投げる。
        """
        return self.nested_roots_all((commit,), paths)

    def nested_roots_all(self, commits: Iterable[str], paths: Iterable[str]) -> dict[str, str]:
        """入れ子のワークスペース（指定された全コミットの木と作業ツリーのすべてにあるもの）のルート自身かその配下のパスと、最も内側のルート。

        Git から取り出せなければ、gitutil.GitFailed を投げる。
        """
        commit_list = tuple(dict.fromkeys(commits))
        inside = {path: [d for d in self_and_ancestors(path) if self._is_nested_in_worktree(d)] for path in paths}
        candidates = {directory for directories in inside.values() for directory in directories}
        for commit in commit_list:
            known = self._nested_in_commit.setdefault(commit, {})
            unknown = candidates - known.keys()
            if unknown:
                found = self._nested_in_tree(commit, unknown)
                known.update({directory: directory in found for directory in unknown})
        result: dict[str, str] = {}
        for path, directories in inside.items():
            roots = [directory for directory in directories if all(self._nested_in_commit[c][directory] for c in commit_list)]
            if roots:
                result[path] = roots[-1]
        return result

    def never_reported(self, path: str) -> bool:
        """必ず除くパス（`.spec/plans`、`.spec/journal`、記録の置き場）自身か、その配下か（08 §2.2、§2.3）。"""
        if self._excluded(path):
            return True
        record_prefix = self.schemas.record_root + "/"
        if not path.startswith(record_prefix) or path == record_prefix or self.schemas.extension_config_re.fullmatch(path):
            return False  # `.spec/extensions/` 自身は、直下の設定のファイルの変更が当たりうる
        # 末尾の / のない `.spec/extensions/<名前>` は、今そこに通常のファイルがなければ、記録の置き場とみなす
        info = lstat_or_none(self.root / path)
        return info is None or not stat.S_ISREG(info.st_mode)

    def _worktree_changes(self) -> frozenset[str]:
        """インデックスから作業ツリーへの差と、未追跡のファイル（コミットによらないので、失敗も含めて1回だけ求める）。"""
        if self._worktree_problem is not None:
            raise self._worktree_problem
        if self._worktree is None:
            try:
                modified = _run_silent(self.root, *NO_NEWLINE_WARNINGS, *UNSTAGED)
                untracked = _untracked(self.root)
                self._worktree = frozenset(self.relative(modified) | self.relative(untracked))
            except gitutil.GitFailed as error:
                self._worktree_problem = error
                raise
        return self._worktree

    def relative(self, output: bytes) -> set[str]:
        """リポジトリのルートからのパスの並び（NUL 区切り）を、ワークスペースのルートからの相対に直し、外のパスを除く。"""
        if not self._prefix_known:
            self._prefix = gitutil.show_prefix(self.root)
            self._prefix_known = True
        if self._prefix is None:
            raise gitutil.GitFailed("ワークスペースの、リポジトリのルートからの位置を求められない")
        prefix = self._prefix
        result: set[str] = set()
        for raw in output.split(b"\0"):
            path = os.fsdecode(raw)
            if path.startswith(prefix) and len(path) > len(prefix):
                result.add(path[len(prefix) :])
        return result

    def _excluded(self, path: str) -> bool:
        """`.spec/plans` と `.spec/journal` と、記録の置き場（`.spec/extensions/` の直下のディレクトリ）の配下か。"""
        for prefix in self.schemas.excluded_change_prefixes:
            if path == prefix or path.startswith(prefix + "/"):
                return True
        record_prefix = self.schemas.record_root + "/"
        return path.startswith(record_prefix) and "/" in path[len(record_prefix) :]

    def _nested_in_tree(self, commit: str, candidates: set[str]) -> set[str]:
        """作業ツリーの入れ子のワークスペースのルートのうち、コミットの木でも設定が通常のファイルであるもの。"""
        wanted = [directory + CONFIG_SUFFIX for directory in sorted(candidates)]
        found: set[str] = set()
        for start in range(0, len(wanted), TREE_PATHS_PER_CALL):
            part = tuple(wanted[start : start + TREE_PATHS_PER_CALL])
            found |= gittree.list_regular_files(self.root, commit, part, recursive=False).keys() & set(part)
        return {path[: -len(CONFIG_SUFFIX)] for path in found}

    def _is_nested_in_worktree(self, directory: str) -> bool:
        """作業ツリーで、入れ子のワークスペースのルートか。無視の設定に当たる設定のファイルも、有無だけで数える。"""
        known = self._nested_in_worktree.get(directory)
        if known is None:
            known = CONFIG_DIRECTORY not in directory.split("/") and self._has_regular_config(directory)
            self._nested_in_worktree[directory] = known
        return known

    def _has_regular_config(self, directory: str) -> bool:
        """`directory/.spec/bitz.yaml` が、途中のシンボリックリンクをたどらずに、通常のファイルとしてあるか。"""
        current = self.root
        components = (directory + CONFIG_SUFFIX).split("/")
        try:
            for component in components[:-1]:
                current = current / component
                if not stat.S_ISDIR(os.lstat(current).st_mode):
                    return False
            return stat.S_ISREG(os.lstat(current / components[-1]).st_mode)
        except (OSError, ValueError):
            return False  # 入れ子と認めなければ、変更を除かずに数える（止める側）
