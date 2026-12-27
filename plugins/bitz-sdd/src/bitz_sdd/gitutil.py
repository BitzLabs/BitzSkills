"""Git の起動（シェルを介さない）。"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


# 部分クローンの欠けたオブジェクトを取りに行かない（01 §10、08 §2.3。ネットワークを使わない）。GIT_NO_LAZY_FETCH を知らない版の
# Git でも、GIT_ALLOW_PROTOCOL に実在しない転送の名前だけを置くと、`file` を含むすべての転送が禁じられ、取得が失敗する。
NO_FETCH_ENVIRONMENT = {"GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "bitz-sdd-no-transport"}

# 利用者の設定が `no` だと、`--ignore-submodules=none` を付けても、サブモジュールの中の未追跡のファイルを見ない（08 §2.3、09 §3.2）
SHOW_UNTRACKED = ("-c", "status.showUntrackedFiles=all")

SUMMARY_LIMIT = 400  # 理由に書く文言の字数の上限


class GitFailed(Exception):
    """Git を起動できない、または Git が失敗した。"""


class GitAbsent(GitFailed):
    """Git のリポジトリがない。リポジトリはあるが読めない場合とは区別する。"""


# Git のリポジトリの外で出る文言の始まり（LC_ALL=C で起動する）。`.git` の指す先が壊れている場合は `: <パス>` が続くので当たらない
OUTSIDE_REPOSITORY = "fatal: not a git repository (or any "


def summary(message: str) -> str:
    """Git の標準エラー出力の要点を1行にする。最初の行と、それが原因の行でなければ、最初の `fatal:` か `error:` の行を使う。"""
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    if not lines:
        return "Git が理由を出さずに失敗した"
    cause = next((line for line in lines if line.startswith(("fatal:", "error:"))), lines[0])
    text = cause if cause == lines[0] else f"{lines[0]} / {cause}"
    return text if len(text) <= SUMMARY_LIMIT else text[:SUMMARY_LIMIT] + "…"


def run_git(cwd: Path, *args: str, stdin: bytes | None = None) -> bytes:
    return run_git_with_messages(cwd, *args, stdin=stdin)[0]


@dataclass(frozen=True)
class _Finished:
    """終わった Git の、終了コード、標準出力、標準エラー出力の文言（前後の空白を除く）。"""

    code: int
    output: bytes
    messages: str


def _finish(cwd: Path, *args: str, stdin: bytes | None = None) -> _Finished:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            input=stdin,
            stdin=None if stdin is not None else subprocess.DEVNULL,
            capture_output=True,
            env={**os.environ, **NO_FETCH_ENVIRONMENT},
        )
    except OSError as error:
        raise GitFailed(f"Git を起動できない: {error}") from error
    return _Finished(result.returncode, result.stdout, result.stderr.decode("utf-8", "replace").strip())


def run_git_with_messages(cwd: Path, *args: str, stdin: bytes | None = None) -> tuple[bytes, str]:
    """標準出力と、標準エラー出力の文言（前後の空白を除く）を返す。"""
    finished = _finish(cwd, *args, stdin=stdin)
    if finished.code != 0:
        raise GitFailed(finished.messages)
    return finished.output, finished.messages


def run_git_silent(cwd: Path, *args: str) -> bytes:
    """標準出力を返す。Git が正常に終わっても、標準エラー出力に何かを書けば失敗とする（17_ids §3.3）。

    壊れた参照や読めない場所があると、Git は警告だけを出して正常に終わり、結果から抜くためである。
    """
    output, messages = run_git_with_messages(cwd, *args)
    if messages:
        raise GitFailed(messages)
    return output


def run_git_optional(cwd: Path, *args: str) -> bytes | None:
    """run_git_silent と同じ。ただし、標準エラー出力が空の終了コード1は、答えがないことを表すので、None を返す（17_ids §3.3）。"""
    finished = _finish(cwd, *args)
    if finished.code == 1 and not finished.messages:
        return None
    if finished.code != 0 or finished.messages:
        raise GitFailed(finished.messages)
    return finished.output


def start_git(cwd: Path, *args: str) -> subprocess.Popen[bytes]:
    """標準入力と標準出力でやり取りを続ける Git を起動する。標準エラー出力は捨てる（溜まって止まらないように）。"""
    try:
        return subprocess.Popen(
            ["git", *args],
            cwd=cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={**os.environ, **NO_FETCH_ENVIRONMENT},
        )
    except OSError as error:
        raise GitFailed(f"Git を起動できない: {error}") from error


def is_ancestor(cwd: Path, commit: str, other: str) -> bool:
    """commit が other の祖先か（自身を含む）。"""
    try:
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, other],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env={**os.environ, **NO_FETCH_ENVIRONMENT},
        )
    except OSError as error:
        raise GitFailed(f"Git を起動できない: {error}") from error
    if result.returncode not in (0, 1):
        raise GitFailed(result.stderr.decode("utf-8", "replace").strip())
    return result.returncode == 0


def toplevel(cwd: Path) -> Path | None:
    """cwd を含む Git のリポジトリのルート。リポジトリの外か、Git を起動できなければ None。"""
    try:
        output = run_git(cwd, "rev-parse", "--show-toplevel")
    except GitFailed:
        return None
    value = os.fsdecode(output.rstrip(b"\n"))
    return Path(value) if value else None


def show_prefix(cwd: Path) -> str | None:
    """リポジトリのルートから cwd までの相対パス（末尾に / が付く。ルートなら空）。リポジトリの外なら None。"""
    try:
        output = run_git(cwd, "rev-parse", "--show-prefix")
    except GitFailed:
        return None
    return os.fsdecode(output.rstrip(b"\n"))


def require_repository(cwd: Path) -> None:
    """cwd が Git のリポジトリの中で、Git が読めることを確かめる。

    リポジトリがないなら GitAbsent を、リポジトリはあるが読めない（所有者の検査で拒まれた、`.git` の指す先がない、Git を起動できないが
    `.git` がある）なら GitFailed を投げる。「ない」と「読めない」を区別しないと、検査が黙って抜ける（01 §9）。
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-prefix"],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env={**os.environ, **NO_FETCH_ENVIRONMENT, "LC_ALL": "C"},
        )
    except OSError as error:
        if any(os.path.lexists(directory / ".git") for directory in (cwd, *cwd.parents)):
            raise GitFailed(f"リポジトリはあるが、Git を起動できない: {error}") from error
        raise GitAbsent(f"Git を起動できない: {error}") from error
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise GitAbsent(message) if message.startswith(OUTSIDE_REPOSITORY) else GitFailed(message)


def head_is_unborn(cwd: Path) -> bool:
    """HEAD を解決できないのが、コミットのないリポジトリだからか。参照が壊れているか、指すコミットがなければ偽。"""
    try:
        run_git(cwd, "rev-parse", "--verify", "--quiet", "HEAD")
        return False  # 参照は値を持つが、その先のコミットを読めない
    except GitFailed:
        pass
    try:
        reference = os.fsdecode(run_git(cwd, "symbolic-ref", "--quiet", "HEAD").rstrip(b"\n"))
        location = os.fsdecode(run_git(cwd, "rev-parse", "--git-path", reference).rstrip(b"\n"))
    except GitFailed:
        return False
    # 参照のファイルがあるのに解決できなければ、壊れている
    return bool(reference) and not os.path.lexists(cwd / location)


def resolve_commit(cwd: Path, revision: str) -> str | None:
    """リビジョンをコミットの ID に解決する。解決できなければ None。"""
    if not revision or revision.startswith("-"):
        return None
    try:
        output = run_git(cwd, "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}")
    except GitFailed:
        return None
    value = output.decode("ascii", "replace").strip()
    return value or None
