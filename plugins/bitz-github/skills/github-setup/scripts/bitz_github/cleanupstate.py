"""片付けの前の確認のための、手元の Git と GitHub の状態の取得（外殻。規範 05 §2）。参照、索引、作業ツリーを変えない。

`git` には、`gitstate` と同じ引数に加えて `--no-replace-objects` を付ける。履歴が違って見える古い仕組み（`info/grafts`）を
使わせず、部分クローンで足りないオブジェクトを取得させないことは、引数では決められないので、環境変数で渡す。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import os
import stat

from bitz_github import api, gitremote, gitstate, settings
from bitz_github.cleanuprules import CleanupQuestion, CleanupState, UsedWorktree
from bitz_github.collect import Requests
from bitz_github.evidence import Evidence, ancestor_evidence, pull_evidence
from bitz_github.gitoutput import (
    Changes, ListedWorktree, lines_of, parse_ignored, parse_tracked, parse_worktrees,
)
from bitz_github.gitstate import failed
from bitz_github.problem import Problem
from bitz_github.pulls import associated_path, is_unknown_commit, parse_associated
from bitz_github.reading import Listing, Reading, listing, next_page, read_page
from bitz_github.worktreefiles import has_modules, look_inside
from bitz_github.worktreeuse import MARK_FILES, AdminDirectory, WorktreeUse, find_uses

_ISOLATED = {"GIT_GRAFT_FILE": os.devnull, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none", "LC_ALL": "C"}
_UNSEEN = b"could not open directory"  # `git status` は、読めないディレクトリを飛ばしても、終了コード0で終わる
_BISECT, _BISECT_LOG = "bisect", "BISECT_LOG"
_BOOLEANS = {"true": True, "false": False}


def _run(*arguments: str) -> tuple[int, str] | None:
    """`git` の終了コードと標準出力を返す。読めないディレクトリを飛ばした場合は、失敗と同じく `None` とする。"""
    completed = gitremote.complete((*gitstate.READ_ONLY, "--no-replace-objects", *arguments), _ISOLATED)
    if completed is None or _UNSEEN in completed.stderr:
        return None
    return completed.returncode, gitremote.text_of(completed)


def _output(*arguments: str) -> str | None:
    reply = _run(*arguments)
    return reply[1] if reply is not None and reply[0] == 0 else None


def _answer(command: str, *arguments: str) -> Reading:
    """終了コードの0と1で答える `git` のコマンドを、真偽値にする。ほかの終了コードは、読めないとする。"""
    reply = _run(command, *arguments)
    return Reading(reply[0] == 0) if reply is not None and reply[0] in (0, 1) else failed(command)


def _directory(option: str) -> str | None:
    """`git rev-parse` で求めた Git のディレクトリの、シンボリックリンクを除いた絶対パス。"""
    output = _output("rev-parse", option)
    return os.path.realpath(output.removesuffix("\n")) if output else None


# ---------------------------------------------------------------- 対象のブランチ


def _unresolved(name: str, reason: str) -> Problem:
    return Problem("GIT-UNRESOLVED", None, f"手元のブランチ `{name}` の有無を確かめられない: {reason}")


def _is_broken(common: str, reference: str) -> bool:
    """`git` が読めない参照のファイルがあるかを返す。読めない参照を、ブランチがないことと取り違えないためである。"""
    path = os.path.join(common, reference)
    try:
        return gitstate.exists(path) and not os.path.isdir(path)
    except OSError:
        return True


def read_tip(name: str) -> str | Problem:
    """対象のブランチの先頭のコミットを読む。

    `git rev-parse` は `main~1` のような式も解釈するので、名前として正しいことと、同じ名前の参照があることも確かめる。
    """
    reference = f"refs/heads/{name}"
    missing = Problem("BRANCH-NOT-FOUND", None, f"手元にブランチ `{name}` がない")
    common = _directory("--git-common-dir")
    if common is None:
        return _unresolved(name, "Git のリポジトリの中でないか、`git` が失敗した")
    valid = _answer("check-ref-format", reference)
    if valid.reason is not None:
        return _unresolved(name, valid.reason)
    if not valid.value:
        return missing
    names = _output("for-each-ref", "--format=%(refname)", reference)
    if names is None:
        return _unresolved(name, str(failed("for-each-ref").reason))
    if reference not in lines_of(names):
        return _unresolved(name, "参照を読めない") if _is_broken(common, reference) else missing
    commit = _output("rev-parse", "--verify", "--quiet", f"{reference}^{{commit}}")
    return commit.strip() if commit else _unresolved(name, "先頭のコミットを読めない")


# ---------------------------------------------------------------- 管理用のディレクトリ


def _read_file(path: str) -> Reading:
    """小さな管理用のファイルを読む。なければ、値を `None` とする。"""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except (FileNotFoundError, NotADirectoryError):
        return Reading()
    except OSError:
        return Reading(reason="読めない")
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            os.close(descriptor)
            return Reading(reason="通常のファイルでない")
        with open(descriptor, encoding="utf-8", errors="surrogateescape", newline="") as stream:
            return Reading(stream.read())
    except OSError:
        return Reading(reason="読めない")


def _pointed(base: str, text: str) -> str:
    """管理用のファイルに書かれたパスを、`base` を基準とする、シンボリックリンクを除いた絶対パスにする。"""
    return os.path.realpath(os.path.join(base, text.removesuffix("\n")))


def _admin(directory: str) -> AdminDirectory:
    location = _read_file(os.path.join(directory, "gitdir")).value
    worktree = _pointed(directory, str(location).removesuffix("\n").removesuffix("/.git")) if location else None
    return AdminDirectory(directory, worktree, {name: _read_file(os.path.join(directory, name)) for name in MARK_FILES})


def _admins(common: str) -> tuple[list[AdminDirectory], list[str]]:
    """共通のディレクトリと、`worktrees/` の下のすべての管理用のディレクトリ。読めなければ、理由も返す。"""
    main = replace(_admin(common), worktree=None)
    try:
        with os.scandir(os.path.join(common, "worktrees")) as entries:
            found = sorted(os.path.realpath(entry.path) for entry in entries if entry.is_dir())
    except (FileNotFoundError, NotADirectoryError):
        return [main], []
    except OSError:
        return [main], ["管理用のディレクトリの一覧を読めない"]
    return [main, *map(_admin, found)], []


# ---------------------------------------------------------------- 使うワークツリー


def _location_reason(use: WorktreeUse) -> str | None:
    """使うワークツリーの場所と、管理用のディレクトリが結び付いていなければ、その理由を返す。"""
    if use.path is None or use.directory is None:
        return "場所か管理用のディレクトリが分からない"
    link = _read_file(os.path.join(use.path, ".git"))
    if link.reason is not None:
        return f"`.git` を確かめられない（{link.reason}）"
    if link.value is None:
        return "場所がないか、そこに `.git` がない"
    if _pointed(use.path, str(link.value).removeprefix("gitdir: ")) != use.directory:
        return "`.git` が、別の管理用のディレクトリを指す"
    return None


@dataclass(frozen=True)
class _Inspector:
    """1つのワークツリーを、場所と管理用のディレクトリを指定して調べる。"""

    path: str
    directory: str

    def git(self, *arguments: str) -> str | None:
        return _output("-C", self.path, f"--git-dir={self.directory}", f"--work-tree={self.path}", *arguments)

    def changes(self) -> Reading:
        changes = gitstate.read_changes(self.git)
        if not isinstance(changes.value, Changes):
            return changes
        try:
            bisecting = gitstate.exists(os.path.join(self.directory, _BISECT_LOG))
        except OSError:
            return Reading(reason="途中の操作の印を読めない")
        added = (_BISECT,) if bisecting else ()
        return Reading(replace(changes.value, in_progress=(*changes.value.in_progress, *added)))

    def ignored(self) -> Reading:
        output = self.git("status", "--porcelain=v2", "-z", "--ignored=traditional", "--untracked-files=normal")
        return failed("status") if output is None else Reading(parse_ignored(output))

    def inside(self, main: bool) -> Reading:
        """`git status` が示さない場所の中。別のリポジトリは、消せないメインの作業ツリーでは調べない。"""
        output = self.git("ls-files", "-s", "-z")
        if output is None:
            return failed("ls-files")
        tracked = parse_tracked(output)
        return Reading(look_inside(self.path, tracked.gitlinks, () if main else tracked.directories))


class _Worktrees:
    """対象のブランチを使うワークツリーを見つけて、状態を読む。"""

    def __init__(self, name: str):
        self._name = name
        self._common = _directory("--git-common-dir")
        self._current = _directory("--absolute-git-dir")
        self._output = _output("worktree", "list", "--porcelain", "-z")
        self._root = self._main_root()

    def _main_root(self) -> Reading:
        """メインの作業ツリーのルート。その中で実行していれば、Git のディレクトリを別に置いた場合も分かる。"""
        root = _output("rev-parse", "--show-toplevel") if self._common == self._current else None
        reading = Reading(root.removesuffix("\n")) if root else gitstate.main_root(self._output, _output)
        return reading if reading.reason is not None else Reading(os.path.realpath(str(reading.value)))

    def _listed(self) -> tuple[ListedWorktree, ...]:
        """`git worktree list` の項目。最初の項目は、メインの作業ツリーのルートに直す。読めなければ、空とする。"""
        entries = parse_worktrees(self._output or "") or ()
        paths = [os.path.realpath(entry.path) for entry in entries]
        if self._root.reason is None:
            paths[:1] = [str(self._root.value)]
        return tuple(replace(entry, path=path) for entry, path in zip(entries, paths, strict=False))

    def state(self) -> CleanupState:
        if self._common is None:
            return CleanupState(doubts=(str(failed("rev-parse").reason),))
        listed = self._listed()
        admins, doubts = _admins(self._common)
        if not listed:
            doubts.append(str(failed("worktree list").reason))
        uses, unclear = find_uses(self._name, listed, admins)
        return CleanupState(worktrees=[self._read(use) for use in uses], places=[entry.path for entry in listed],
                            doubts=(*doubts, *unclear))

    def _read(self, use: WorktreeUse) -> UsedWorktree:
        known = UsedWorktree(use.path, use.main, use.directory is not None and use.directory == self._current, use.locked)
        reason = self._root.reason if use.main else _location_reason(use)
        if reason is not None:
            unread = Reading(reason=reason)
            return replace(known, changes=unread, hidden=unread, ignored=unread, inside=unread, modules=unread)
        path = str(self._root.value if use.main else use.path)
        inspector = _Inspector(path, str(use.directory))
        return replace(known, path=path, changes=inspector.changes(), hidden=gitstate.read_hidden(inspector.git),
                       ignored=inspector.ignored(), inside=inspector.inside(use.main),
                       modules=Reading(False) if use.main else has_modules(str(use.directory)))


# ---------------------------------------------------------------- 証拠と、まとめ


def _is_shallow() -> Reading:
    value = _BOOLEANS.get((_output("rev-parse", "--is-shallow-repository") or "").strip())
    return failed("rev-parse") if value is None else Reading(value)


def _unmerged(tip: str, base: str) -> Reading:
    output = _output("rev-list", tip, "--not", base)
    return failed("rev-list") if output is None else Reading(tuple(lines_of(output)))


class CleanupReader(Requests):
    """1つのブランチの状態を読む。先頭と起点は、始めの値を呼び出し側が渡し、終わりの値を、ほかをすべて読んだ後にここで読む。"""

    def __init__(self, question: CleanupQuestion):
        super().__init__(question.repository)
        self._question = question

    def state(self) -> CleanupState:
        question = self._question
        evidence = self._evidence()
        unmerged = _unmerged(question.tip, question.base) if evidence.absent else None
        worktrees = _Worktrees(question.name).state()
        return replace(worktrees, evidence=evidence, unmerged=unmerged, last_tip=self._last_tip(), last_base=self._last_base())

    def _evidence(self) -> Evidence:
        question = self._question
        tip, base = question.tip, question.base
        ancestor = ancestor_evidence(base, _answer("cat-file", "-e", base),
                                     _answer("merge-base", "--is-ancestor", tip, base), _is_shallow())
        return Evidence(ancestor, pull_evidence(self._pulls(tip), question.repository, question.default_branch, tip))

    def _pulls(self, commit: str) -> Listing:
        """コミットを含む PR の一覧。GitHub にコミットがないと示されたら、PR もない。"""
        pages: list = []
        while (number := next_page(pages)) is not None:
            raw = self.get(settings.paged(associated_path(commit), number))
            if not pages and is_unknown_commit(raw):
                return Listing()
            pages.append(read_page(raw))
        return listing(pages, parse_associated)

    def _last_tip(self) -> Reading:
        tip = read_tip(self._question.name)
        return Reading(reason=tip.message) if isinstance(tip, Problem) else Reading(tip)

    def _last_base(self) -> Reading:
        branch = self._question.default_branch
        commit = api.read_head_commit(self.get(api.branch_path(branch)), branch)
        return Reading(commit) if isinstance(commit, str) else Reading(reason=commit.message)
