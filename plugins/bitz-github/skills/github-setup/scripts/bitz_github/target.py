"""対象のリポジトリの候補を、リモートの URL から求める（規範 §3.1）。

URL に含まれる利用者名とパスワードは、結果にも誤りの文にも出さない。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import re

from bitz_github.problem import Problem

_OWNER = r"[A-Za-z0-9-]+"
_REPO = r"[A-Za-z0-9._-]+"
_REPOSITORY_NAME = re.compile(f"{_OWNER}/(?P<repo>{_REPO})")
_REMOTE_URL = re.compile(
    r"(?:https://(?:[^/?#]*@)?(?i:github\.com)/|git@(?i:github\.com):|ssh://git@(?i:github\.com)/)"
    f"(?P<name>{_OWNER}/{_REPO}?)"
    r"(?:\.git)?/?"
)
# 上の形に合わない URL のホストを読む。迷う書き方は、除かずに「読めないリモート」になる側へ寄せる
_GITHUB_HOSTS = ("github.com", "ssh.github.com")
_URL_HOST = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://(?:[^/]*@)?(?P<host>[^/:?#]*)")
_SCP_HOST = re.compile(r"\[?(?:[^/:]*@)?(?P<host>[^/:@\]]+)(?::[0-9]+)?\]?:")


@dataclass(frozen=True)
class Remote:
    """作業ツリーのリモート。取得用の URL を得られなければ、`url` を `None` とする。"""

    name: str
    url: str | None


def is_repository_name(text: str) -> bool:
    """`owner/repo` の形かを返す。"""
    match = _REPOSITORY_NAME.fullmatch(text)
    return match is not None and match.group("repo") not in (".", "..")


def repository_of_url(url: str) -> str | None:
    """リモートの URL が指す GitHub のリポジトリを `owner/repo` で返す。規範の形に合わない URL なら `None` を返す。"""
    match = _REMOTE_URL.fullmatch(url)
    if match is None or not is_repository_name(match.group("name")):
        return None
    return match.group("name")


def _is_unreadable(remote: Remote) -> bool:
    """URL を得られないか、GitHub を指すのにリポジトリを読み取れないリモートかを返す。"""
    if remote.url is None:
        return True
    if repository_of_url(remote.url) is not None:
        return False
    match = _URL_HOST.match(remote.url) or _SCP_HOST.match(remote.url)
    return match is not None and match.group("host").rstrip(".").lower() in _GITHUB_HOSTS


def _shown_name(name: str) -> str:
    """リモートの名前。設定には URL を名前に持つリモートも書けるので、認証情報を含みうる名前は示さない。"""
    return "名前が URL の形のリモート" if "://" in name or "@" in name else f"`{name}`"


def candidates(remotes: Iterable[Remote]) -> list[str]:
    """リモートから候補を求める。大文字と小文字だけが違うものは、先に現れたほうの1つにまとめる。"""
    found: dict[str, str] = {}
    for remote in remotes:
        name = None if remote.url is None else repository_of_url(remote.url)
        if name is not None:
            found.setdefault(name.lower(), name)
    return [found[key] for key in sorted(found)]


def choose(remotes: Sequence[Remote]) -> str | Problem:
    """読めないリモートがなく、候補がちょうど1つならそれを返す。ほかは、候補を示して `--repo` を求める。"""
    names = candidates(remotes)
    unreadable = sorted({_shown_name(remote.name) for remote in remotes if _is_unreadable(remote)})
    if len(names) == 1 and not unreadable:
        return names[0]
    shown = f"候補: {'、'.join(names)}" if names else "候補は0件"
    if unreadable:
        reason = f"GitHub のリポジトリを読み取れないリモートがある（{'、'.join(unreadable)}。{shown}）"
    elif names:
        reason = f"作業ツリーのリモートが指す GitHub のリポジトリが{len(names)}件ある（{shown}）"
    else:
        reason = f"作業ツリーのリモートに GitHub のリポジトリがない（{shown}）"
    return Problem("TARGET-UNDECIDED", None, f"{reason}。`--repo` で指定する")


def fork_undecided(name: str) -> Problem:
    """ただ1つの候補がフォークだったときの誤り。"""
    return Problem("TARGET-UNDECIDED", None,
                   f"作業ツリーのリモートが指すリポジトリはフォークである（候補: {name}）。`--repo` で指定する")
