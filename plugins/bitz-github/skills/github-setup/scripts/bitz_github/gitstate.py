"""作業を始める前の、手元の Git の状態の読み取り（外殻。規範 03 §2）。参照、索引、作業ツリーを変えない。

索引の更新を避けるため `--no-optional-locks` を付け、`core.fsmonitor` を無効にする。`git` の標準エラー出力は写さない。
`status.*` は、引数が届かないサブモジュールの中でも同じ結果になるように、設定としても渡す。名前の変更を調べないのは、
部分クローンで内容の取得が起きるのを避けるためである。`core.ignoreCase` が真だと、追跡しているファイルと大文字と小文字だけが
違う名前のファイルが、`git status` に現れない。除外の判定は Git 自身と同じにするので、`git status` だけに渡す。
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
import errno
import os
import stat

from bitz_github import gitremote
from bitz_github.gitoutput import (
    MARK_NAMES, count_hidden, lines_of, main_worktree, operations, parse_refs, parse_status, worktree_branches,
)
from bitz_github.reading import Listing, Reading
from bitz_github.startrules import LocalState, Placement, Question, base_remotes, needs_placement, start_place

READ_ONLY = ("--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "status.showUntrackedFiles=all",
             "-c", "status.renames=false", "-c", "diff.ignoreSubmodules=none")
STATUS = ("-c", "core.ignoreCase=false", "status", "--porcelain=v2", "-z")
_TODO_LIMIT = 4096  # `sequencer/todo` は、最初の命令だけを読む
_NO_WORKTREE = Reading(reason="Git の作業ツリーの中でない")
_LOCAL_BRANCHES = "refs/heads/"

Git = Callable[..., str | None]  # `git` の引数を取り、標準出力（失敗したら `None`）を返す関数


def _output(*arguments: str) -> str | None:
    return gitremote.output_of(*READ_ONLY, *arguments)


def failed(command: str) -> Reading:
    return Reading(reason=f"`git {command}` に失敗した")


def _answer(command: str, *arguments: str) -> Reading:
    """終了コードの0と1で答える `git` のコマンドを、真偽値にする。ほかの終了コードは、読めないとする。"""
    reply = gitremote.run_git(*READ_ONLY, *arguments)
    return Reading(reply[0] == 0) if reply is not None and reply[0] in (0, 1) else failed(command)


def _refs(*patterns: str) -> dict[str, str] | None:
    output = _output("for-each-ref", "--format=%(objectname) %(refname)", *patterns)
    return None if output is None else parse_refs(output)


def _branches(worktrees: str | None) -> Listing:
    """手元のブランチ。まだコミットのないブランチは、参照がなく、ワークツリーの一覧だけに現れる。"""
    refs = _refs(_LOCAL_BRANCHES)
    names = [name.removeprefix(_LOCAL_BRANCHES) for name in refs or ()] + worktree_branches(worktrees or "")
    unread = [command for command, output in (("for-each-ref", refs), ("worktree list", worktrees)) if output is None]
    return Listing(tuple(dict.fromkeys(names)), failed("` と `git ".join(unread)).reason if unread else None)


def _tracked(names: Sequence[str], branch: str) -> Reading:
    """リモートごとの手元の起点を読む。標準の置き場所の、名前が等しい参照だけを使う。"""
    places = {f"refs/remotes/{name}/{branch}": name for name in names}
    if not places:
        return Reading({})
    refs = _refs(*places)
    if refs is None:
        return failed("for-each-ref")
    return Reading({places[ref]: commit for ref, commit in refs.items() if ref in places})


def exists(path: str) -> bool:
    """パスがあるかを返す。権限が足りないなど、有無を確かめられなければ、`OSError` を起こす。"""
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def _todo(path: str) -> str:
    """`sequencer/todo` の初めを読む。読めなければ空とし、種類の分からない途中の操作として扱わせる。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as stream:
            return stream.read(_TODO_LIMIT)
    except OSError:
        return ""


def read_changes(git: Git) -> Reading:
    """作業ツリーの変更と途中の操作を読む。"""
    names = (*MARK_NAMES, "sequencer/todo")
    paths = git("rev-parse", *(part for name in names for part in ("--git-path", name)))
    status = git(*STATUS, "--untracked-files=all", "--ignore-submodules=none")
    if status is None:
        return failed("status")
    lines = lines_of(paths or "")
    if len(lines) != len(names):
        return failed("rev-parse")
    places = dict(zip(names, lines, strict=True))
    try:
        marks = [name for name in MARK_NAMES if exists(places[name])]
    except OSError:
        return Reading(reason="途中の操作の印を読めない")
    changes = parse_status(status, operations(marks, _todo(places["sequencer/todo"])))
    return Reading(changes) if changes is not None else Reading(reason="`git status` の出力を解釈できない")


def read_hidden(git: Git) -> Reading:
    """変更を見ない指定のあるファイルを、作業ツリーの全体で数える。"""
    root = (git("rev-parse", "--show-toplevel") or "").removesuffix("\n")
    output = git("-C", root, "ls-files", "-v", "-z") if root else None
    if output is None:
        return failed("ls-files")
    return Reading(count_hidden(output, lambda path: os.path.lexists(os.path.join(root, path))))


def _obstacle(root: str, directory: str) -> Reading:
    """置き場所までの途中に、ワークツリーを置けないものがあれば、その説明を返す。まだない場所は、問題にしない。"""
    path = root
    for part in directory.split("/"):
        path = os.path.join(path, part)
        shown = os.path.relpath(path, root)
        try:
            mode = os.lstat(path).st_mode
        except OSError as error:
            return Reading() if error.errno == errno.ENOENT else Reading(reason=f"`{shown}` を読めない")
        if stat.S_ISLNK(mode):
            return Reading(f"`{shown}` がシンボリックリンクである")
        if not stat.S_ISDIR(mode):
            return Reading(f"`{shown}` がディレクトリでない")
    return Reading()


def main_root(worktrees: str | None, git: Git) -> Reading:
    """メインの作業ツリーのルートを読む。

    サブモジュールなどでは、一覧の最初の項目が作業ツリーでなく Git のディレクトリを指すので、そこから作業ツリーを求め直す。
    """
    if worktrees is None:
        return failed("worktree list")
    listed = main_worktree(worktrees)
    if listed is None:
        return Reading(reason="メインの作業ツリーがない（bare のリポジトリ）")
    root = git("-C", listed, "rev-parse", "--show-toplevel")
    return Reading(root.removesuffix("\n")) if root else Reading(reason="メインの作業ツリーのルートを求められない")


def _placement(directory: str, worktrees: str | None) -> Placement:
    root = main_root(worktrees, _output)
    if root.reason is not None:
        return Placement(root, root)
    path = str(root.value)
    ignored = _answer("check-ignore", "-C", path, "check-ignore", "-q", "--", f"{directory}/")
    return Placement(_obstacle(path, directory), ignored)


def read_state(question: Question) -> LocalState:
    """手元の状態を読む。どれかを読めなくても、残りを読む。"""
    remotes = gitremote.read_remotes()
    inside = remotes is not None or gitremote.in_worktree()
    worktrees = _output("worktree", "list", "--porcelain", "-z")
    listed = failed("remote") if inside else _NO_WORKTREE
    changes = read_changes(_output) if inside else _NO_WORKTREE
    needed = needs_placement(question.use, start_place(question.use, changes))
    return LocalState(
        valid_name=_answer("check-ref-format", "check-ref-format", f"refs/heads/{question.name}"),
        branches=_branches(worktrees),
        remotes=listed if remotes is None else Reading(tuple(remotes)),
        tracked=_tracked(base_remotes(remotes or (), question.repository), question.default_branch),
        changes=changes,
        placement=_placement(question.directory, worktrees) if needed else None,
        hidden=read_hidden(_output) if inside else _NO_WORKTREE,
    )
