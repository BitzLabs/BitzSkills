"""書くコマンドの、対象のコミットと作業ツリーの確認（spec/09_write_commands.md §3.1 の2、§3.2）。"""

from __future__ import annotations

import os
import re
from collections.abc import Sequence
from pathlib import Path

from bitz_sdd import gitutil
from bitz_sdd.diagnostics import Collector

STATUS_COMMAND = (
    "--no-optional-locks",
    *gitutil.SHOW_UNTRACKED,
    "status",
    "--porcelain=v1",
    "-z",
    "--untracked-files=all",
    "--ignore-submodules=none",
)
RENAMED = b"RC"  # 続く項目に元のパスを持つ変更の種類
SHOWN_PATHS = 5  # message に書くパスの数の上限


def changed_paths(root: Path) -> list[str]:
    """リポジトリの全体の、変更のあるパス（§3.2。リポジトリのルートからの相対）。Git が失敗すれば gitutil.GitFailed。"""
    output, messages = gitutil.run_git_with_messages(root, *STATUS_COMMAND)
    if messages:
        # 読めないディレクトリがあると、Git は警告だけを出して正常に終わり、中のファイルが一覧から抜ける
        raise gitutil.GitFailed(messages)
    fields = iter(output.split(b"\0"))
    paths: list[str] = []
    for field in fields:
        if not field:
            continue
        paths.append(os.fsdecode(field[3:]))
        if any(kind in RENAMED for kind in field[:2]):
            next(fields, None)
    return paths


def shown(paths: Sequence[str]) -> str:
    rest = f"、ほか {len(paths) - SHOWN_PATHS} 件" if len(paths) > SHOWN_PATHS else ""
    return "、".join(paths[:SHOWN_PATHS]) + rest


def head_commit(root: Path, form: re.Pattern[str]) -> str:
    """対象のコミット（§3.1 の2）。form は、使えるコミットの ID の形である。決まらなければ gitutil.GitFailed。"""
    gitutil.require_repository(root)
    commit = gitutil.resolve_commit(root, "HEAD")
    if commit is None:
        raise gitutil.GitFailed("HEAD のコミットを解決できない")
    if not form.fullmatch(commit):
        raise gitutil.GitFailed(f"HEAD のコミットの ID が、使える形でない（記録は SHA-1 の40桁に限る）: {commit}")
    return commit


def is_clean(root: Path, collector: Collector) -> bool:
    """作業ツリーがきれいか（§3.2）。きれいでないか、状態を読めなければ、診断を加える。"""
    try:
        changed = changed_paths(root)
    except gitutil.GitFailed as error:
        collector.add("EXT-GIT-UNAVAILABLE", None, f"作業ツリーの状態を読めない: {gitutil.summary(str(error))}")
        return False
    if changed:
        collector.add("EXT-TREE-DIRTY", None, f"作業ツリーに変更がある。コミットしてから実行する: {shown(changed)}")
    return not changed
