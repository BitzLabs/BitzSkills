"""`gh` の起動（外殻）。GitHub への要求は、ここで組み立てる GET だけである。"""

from __future__ import annotations

from collections.abc import Mapping
import os
import subprocess

from bitz_github.api import DONE, TIMEOUT, UNAVAILABLE, RawReply

TIMEOUT_SECONDS = 30
API_VERSION = "2022-11-28"
# 詳細出力（要求のヘッダーを含みうる）と、端末向けの色とページャーを有効にする環境変数。子に渡さない
_DROPPED = ("GH_DEBUG", "DEBUG", "GH_FORCE_TTY", "GH_PAGER", "PAGER", "CLICOLOR_FORCE")


def child_environment(environment: Mapping[str, str]) -> dict[str, str]:
    kept = {name: value for name, value in environment.items() if name not in _DROPPED}
    return {**kept, "NO_COLOR": "1", "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1"}


def get(endpoint: str) -> RawReply:
    """`endpoint` を GET で取得する。標準エラー出力は捨てる。"""
    command = ["gh", "api", "-i", "--hostname", "github.com", "--method", "GET",
               "-H", "Accept: application/vnd.github+json", "-H", f"X-GitHub-Api-Version: {API_VERSION}", endpoint]
    try:
        completed = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, env=child_environment(os.environ),
                                   timeout=TIMEOUT_SECONDS, check=False)
    except subprocess.TimeoutExpired:
        return RawReply(TIMEOUT)
    except OSError:
        return RawReply(UNAVAILABLE)
    return RawReply(DONE, completed.returncode, completed.stdout)
