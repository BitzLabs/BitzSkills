"""作業ツリーのリモートの読み取り（外殻）。`git` は読み取りだけに使う。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import os
import subprocess

from bitz_github.gitoutput import lines_of
from bitz_github.target import Remote

TIMEOUT_SECONDS = 30


def child_environment(environment: Mapping[str, str]) -> dict[str, str]:
    """詳細出力の環境変数を除き、索引の更新のためのロックを取らせない。"""
    kept = {name: value for name, value in environment.items()
            if not name.startswith("GIT_TRACE") and name != "GIT_CURL_VERBOSE"}
    return {**kept, "GIT_OPTIONAL_LOCKS": "0"}


def complete(arguments: Sequence[str], extra: Mapping[str, str]) -> subprocess.CompletedProcess | None:
    """`git` を実行する。起動できないか、制限時間を超えたら `None` を返す。

    `extra` は、子に加えて渡す環境変数。標準エラー出力は、結果にも誤りの文にも写してはならない。
    """
    try:
        return subprocess.run(["git", *arguments], stdin=subprocess.DEVNULL, capture_output=True,
                              env={**child_environment(os.environ), **extra}, timeout=TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None


def text_of(completed: subprocess.CompletedProcess) -> str:
    return completed.stdout.decode("utf-8", "surrogateescape")


def run_git(*arguments: str) -> tuple[int, str] | None:
    """`git` の終了コードと標準出力を返す。起動できないか、制限時間を超えたら `None` を返す。標準エラー出力は捨てる。"""
    completed = complete(arguments, {})
    return None if completed is None else (completed.returncode, text_of(completed))


def output_of(*arguments: str) -> str | None:
    """`git` の標準出力を返す。起動できないか、失敗したら `None` を返す。"""
    reply = run_git(*arguments)
    return reply[1] if reply is not None and reply[0] == 0 else None


def _fetch_url(name: str) -> str | None:
    """リモートの取得用の URL を返す。得られなければ `None` を返す。

    URL の設定がないリモートでは、`git` の版によって、失敗する場合と、リモートの名前をそのまま返す場合がある。
    """
    output = output_of("remote", "get-url", "--", name)
    url = None if output is None else output.removesuffix("\n")
    return None if url in ("", name) else url


def in_worktree() -> bool:
    return (output_of("rev-parse", "--is-inside-work-tree") or "").strip() == "true"


def read_remotes() -> list[Remote] | None:
    """作業ツリーのすべてのリモートを返す。Git の作業ツリーでないか、一覧を得られなければ `None` を返す。"""
    names = output_of("remote") if in_worktree() else None
    return None if names is None else [Remote(name, _fetch_url(name)) for name in lines_of(names)]


def fetch_remotes() -> list[Remote]:
    """対象のリポジトリの候補を求めるためのリモート。一覧を得られない場合は、リモートがない場合と同じとする。"""
    return read_remotes() or []
