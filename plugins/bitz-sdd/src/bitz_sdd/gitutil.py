"""Git の起動（シェルを介さない）。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


class GitFailed(Exception):
    """Git を起動できない、または Git が失敗した。"""


def run_git(cwd: Path, *args: str, stdin: bytes | None = None) -> bytes:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            input=stdin,
            stdin=None if stdin is not None else subprocess.DEVNULL,
            capture_output=True,
        )
    except OSError as error:
        raise GitFailed(f"Git を起動できない: {error}") from error
    if result.returncode != 0:
        raise GitFailed(result.stderr.decode("utf-8", "replace").strip())
    return result.stdout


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
