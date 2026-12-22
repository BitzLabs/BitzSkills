"""コマンドの入口（外殻）。引数、草案、対象のリポジトリ、既定のブランチの版の順に調べる（規範 §2）。"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
import errno
import os
from pathlib import Path
import stat
import sys
import traceback

from bitz_github import api, arguments, ghclient, gitremote, policy, render, target
from bitz_github.problem import EXIT_CODES, INVALID, UNRESOLVED, VALID, Problem

_DRAFT_REASONS = {
    errno.ENOENT: "ファイルがない",
    errno.ENOTDIR: "ファイルがない",
    errno.EACCES: "読む権限がない",
}


class _Stopped(Exception):
    """誤りが見つかった段で終わることを表す。"""

    def __init__(self, *problems: Problem):
        super().__init__()
        self.problems = problems


def _checked[T](value: T | Problem) -> T:
    if isinstance(value, Problem):
        raise _Stopped(value)
    return value


def _read_draft(path: str) -> bytes:
    """草案を、上限を1バイト超えるところまで読む。名前付きパイプなどで止まらないように、開いてから種類を確かめる。"""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        if stat.S_ISREG(os.fstat(descriptor).st_mode):
            with open(descriptor, "rb") as stream:
                return stream.read(policy.MAX_BYTES + 1)
        os.close(descriptor)
        reason = "通常のファイルでない"
    except OSError as error:
        reason = _DRAFT_REASONS.get(error.errno or 0, "読み取りに失敗した")
    raise _Stopped(Problem("DRAFT-UNREADABLE", None, f"草案 {path} を読めない: {reason}"))


def _checked_policy(content: bytes) -> dict[str, object]:
    result = policy.read_policy(content)
    if isinstance(result, list):
        raise _Stopped(*result)
    return result


def _find_repository(repo: str | None) -> api.Repository:
    """対象のリポジトリを決めて、GitHub で確かめる。引数で指定されたら、リモートを読まない。"""
    name = repo if repo is not None else _checked(target.choose(gitremote.fetch_remotes()))
    found = _checked(api.read_repository(ghclient.get(api.repository_endpoint(name)), name))
    if repo is None and found.fork:
        raise _Stopped(target.fork_undecided(found.name))
    return found


class _PolicyRun:
    """コマンド `policy` の1回の実行。途中で終わっても、それまでに分かったことを結果に残す。"""

    def __init__(self, options: arguments.Options):
        self._options = options
        source = render.DEFAULT_BRANCH_SOURCE if options.draft is None else render.Source("draft", options.draft)
        self._outcome = render.Outcome(None, source)

    def outcome(self) -> render.Outcome:
        try:
            value = self._read()  # `_outcome` に出所を書き足すので、先に読み終える
            return replace(self._outcome, policy=value)
        except _Stopped as stopped:
            return replace(self._outcome, problems=stopped.problems)
        except Exception as error:  # 規範 §2: 想定外の例外は、確かめられないとする
            return replace(self._outcome, problems=(_internal(error),))

    def _read(self) -> dict[str, object]:
        draft = self._options.draft
        value = None if draft is None else _checked_policy(_read_draft(draft))
        repository = _find_repository(self._options.repo)
        self._outcome = replace(self._outcome, repository=repository.name)
        return self._read_default_branch(repository) if value is None else value

    def _read_default_branch(self, repository: api.Repository) -> dict[str, object]:
        """既定のブランチの先頭のコミットを固定し、そのコミットの方針ファイルだけを読む。"""
        name, branch = repository.name, repository.default_branch
        self._note_source(branch=branch)
        commit = _checked(api.read_head_commit(ghclient.get(api.branch_endpoint(name, branch)), branch))
        self._note_source(commit=commit)
        return _checked_policy(_checked(api.read_policy_content(ghclient.get(api.policy_endpoint(name, commit)))))

    def _note_source(self, **found: str) -> None:
        self._outcome = replace(self._outcome, source=replace(self._outcome.source, **found))


def _internal(error: Exception) -> Problem:
    """想定外の例外を、型と起きた場所だけで示す。例外の文は、認証情報を含むおそれがあるので示さない。"""
    frames = traceback.extract_tb(error.__traceback__)
    package = str(Path(__file__).parent)
    own = [frame for frame in frames if str(Path(frame.filename).parent) == package]
    frame = (own or frames)[-1]
    where = f"{Path(frame.filename).name}:{frame.lineno}"
    return Problem("INTERNAL", None, f"想定外の例外が起きた: {type(error).__name__}（{where}）")


def main(argv: Sequence[str]) -> int:
    if arguments.is_help(argv):
        return EXIT_CODES[VALID if _write(sys.stdout, f"{arguments.USAGE}\n") else UNRESOLVED]
    options = arguments.parse(argv)
    if isinstance(options, list):
        _write(sys.stderr, render.usage_error(options, arguments.USAGE))
        return EXIT_CODES[INVALID]
    outcome = _PolicyRun(options).outcome()
    if not _write(sys.stdout, render.render(outcome, options.format)):
        return EXIT_CODES[UNRESOLVED]
    return EXIT_CODES[outcome.status]


def _write(stream, text: str) -> bool:
    """実行環境の文字コードによらず UTF-8 で書く。書けなければ偽を返す。"""
    if stream is None:  # 出力先を閉じて起動された
        return False
    try:
        stream.flush()
        stream.buffer.write(text.encode("utf-8", "backslashreplace"))
        stream.buffer.flush()
    except OSError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), stream.fileno())  # 終了時の書き出しの失敗を重ねない
        return False
    return True
