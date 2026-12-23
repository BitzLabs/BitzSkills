"""作業を始める前の、手元の Git の状態の読み取り（外殻。規範 03 §2）。参照、索引、作業ツリーを変えない。

索引の更新を避けるため `--no-optional-locks` を付け、`core.fsmonitor` を無効にする。`git` の標準エラー出力は写さない。
"""

from __future__ import annotations

from collections.abc import Sequence
import errno
import os
import stat

from bitz_github import gitremote
from bitz_github.gitoutput import MARK_NAMES, lines_of, main_worktree, parse_refs, parse_status
from bitz_github.reading import Reading
from bitz_github.startrules import LocalState, Placement, Question, needs_placement, start_place, target_remotes

_READ_ONLY = ("--no-optional-locks", "-c", "core.fsmonitor=false")
_NO_WORKTREE = Reading(reason="Git の作業ツリーの中でない")
_LOCAL_BRANCHES = "refs/heads/"


def _output(*arguments: str) -> str | None:
    return gitremote.output_of(*_READ_ONLY, *arguments)


def _failed(command: str) -> Reading:
    return Reading(reason=f"`git {command}` に失敗した")


def _answer(command: str, *arguments: str) -> Reading:
    """終了コードの0と1で答える `git` のコマンドを、真偽値にする。ほかの終了コードは、読めないとする。"""
    reply = gitremote.run_git(*_READ_ONLY, *arguments)
    return Reading(reply[0] == 0) if reply is not None and reply[0] in (0, 1) else _failed(command)


def _refs(*patterns: str) -> dict[str, str] | None:
    output = _output("for-each-ref", "--format=%(objectname) %(refname)", *patterns)
    return None if output is None else parse_refs(output)


def _branches() -> Reading:
    refs = _refs(_LOCAL_BRANCHES)
    return _failed("for-each-ref") if refs is None else Reading(tuple(name.removeprefix(_LOCAL_BRANCHES) for name in refs))


def _tracked(names: Sequence[str], branch: str) -> Reading:
    """リモートごとの手元の起点を読む。標準の置き場所の、名前が等しい参照だけを使う。"""
    places = {f"refs/remotes/{name}/{branch}": name for name in names}
    if not places:
        return Reading({})
    refs = _refs(*places)
    if refs is None:
        return _failed("for-each-ref")
    return Reading({places[ref]: commit for ref, commit in refs.items() if ref in places})


def _exists(path: str) -> bool:
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def _changes() -> Reading:
    paths = _output("rev-parse", *(part for name in MARK_NAMES for part in ("--git-path", name)))
    status = _output("status", "--porcelain=v2", "-z", "--untracked-files=all", "--ignore-submodules=none")
    if status is None:
        return _failed("status")
    lines = [] if paths is None else lines_of(paths)
    if len(lines) != len(MARK_NAMES):
        return _failed("rev-parse")
    try:
        marks = [name for name, path in zip(MARK_NAMES, lines, strict=True) if _exists(path)]
    except OSError:
        return Reading(reason="途中の操作の印を読めない")
    changes = parse_status(status, marks)
    return Reading(changes) if changes is not None else Reading(reason="`git status` の出力を解釈できない")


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


def _main_root() -> Reading:
    """メインの作業ツリーのルートを読む。

    サブモジュールなどでは、一覧の最初の項目が作業ツリーでなく Git のディレクトリを指すので、そこから作業ツリーを求め直す。
    """
    output = _output("worktree", "list", "--porcelain", "-z")
    if output is None:
        return _failed("worktree list")
    listed = main_worktree(output)
    if listed is None:
        return Reading(reason="メインの作業ツリーがない（bare のリポジトリ）")
    root = _output("-C", listed, "rev-parse", "--show-toplevel")
    return Reading(root.removesuffix("\n")) if root else Reading(reason="メインの作業ツリーのルートを求められない")


def _placement(directory: str) -> Placement:
    root = _main_root()
    if root.reason is not None:
        return Placement(root, root)
    path = str(root.value)
    ignored = _answer("check-ignore", "-C", path, "check-ignore", "-q", "--", f"{directory}/")
    return Placement(_obstacle(path, directory), ignored)


def read_state(question: Question) -> LocalState:
    """手元の状態を読む。どれかを読めなくても、残りを読む。"""
    remotes = gitremote.read_remotes()
    inside = remotes is not None or gitremote.in_worktree()
    listed = _failed("remote") if inside else _NO_WORKTREE
    changes = _changes() if inside else _NO_WORKTREE
    needed = needs_placement(question.use, start_place(question.use, changes))
    return LocalState(
        valid_name=_answer("check-ref-format", "check-ref-format", f"refs/heads/{question.name}"),
        branches=_branches(),
        remotes=listed if remotes is None else Reading(tuple(remotes)),
        tracked=_tracked(target_remotes(remotes or (), question.repository), question.default_branch),
        changes=changes,
        placement=_placement(question.directory) if needed else None,
    )
