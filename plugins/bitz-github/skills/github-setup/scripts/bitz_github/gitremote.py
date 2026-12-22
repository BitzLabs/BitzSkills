"""作業ツリーのリモートの読み取り（外殻）。`git` は読み取りだけに使う。"""

from __future__ import annotations

from collections.abc import Mapping
import os
import subprocess

from bitz_github.target import Remote

TIMEOUT_SECONDS = 30


def child_environment(environment: Mapping[str, str]) -> dict[str, str]:
    """詳細出力の環境変数を除き、索引の更新のためのロックを取らせない。"""
    kept = {name: value for name, value in environment.items()
            if not name.startswith("GIT_TRACE") and name != "GIT_CURL_VERBOSE"}
    return {**kept, "GIT_OPTIONAL_LOCKS": "0"}


def _git(*arguments: str) -> str | None:
    """`git` の標準出力を返す。起動できないか、失敗したら `None` を返す。"""
    try:
        completed = subprocess.run(["git", *arguments], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, env=child_environment(os.environ),
                                   timeout=TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout.decode("utf-8", "surrogateescape") if completed.returncode == 0 else None


def _fetch_url(name: str) -> str | None:
    """リモートの取得用の URL を返す。得られなければ `None` を返す。

    URL の設定がないリモートでは、`git` の版によって、失敗する場合と、リモートの名前をそのまま返す場合がある。
    """
    output = _git("remote", "get-url", "--", name)
    url = None if output is None else output.removesuffix("\n")
    return None if url in ("", name) else url


def fetch_remotes() -> list[Remote]:
    """作業ツリーのすべてのリモートを返す。Git の作業ツリーでないか、一覧を得られなければ空とする。"""
    if (_git("rev-parse", "--is-inside-work-tree") or "").strip() != "true":
        return []
    return [Remote(name, _fetch_url(name)) for name in (_git("remote") or "").splitlines()]
