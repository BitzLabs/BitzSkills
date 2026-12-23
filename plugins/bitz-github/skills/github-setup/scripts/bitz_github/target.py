"""対象のリポジトリの候補を、リモートの URL から求める（規範 §3.1）。

URL に含まれる利用者名とパスワードは、結果にも誤りの文にも出さない。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import re

from bitz_github.problem import Problem

_OWNER = r"[A-Za-z0-9_-]+"
_REPO = r"[A-Za-z0-9._-]+"
_REPOSITORY_NAME = re.compile(f"{_OWNER}/(?P<repo>{_REPO})")
_REMOTE_URL = re.compile(
    r"(?:https://(?:[^/?#\\]*@)?(?i:github\.com)/|git@(?i:github\.com):|ssh://git@(?i:github\.com)/)"
    f"(?P<name>{_OWNER}/{_REPO}?)"
    r"(?:\.git)?/?"
)
_GITHUB_HOSTS = ("github.com", "www.github.com", "ssh.github.com")
# 接続先のホストを URL だけから決められる形。符号化や記号の混ざった、読み手によってホストの解釈が分かれる書き方は含めない
_HOST_URL = re.compile(
    r"(?:https?|git|ftps?)://(?:[^/?#\\]*@)?(?P<host>[A-Za-z0-9._-]+|\[[0-9A-Fa-f:.]+\])(?::[0-9]*)?(?:/.*)?", re.DOTALL)


# SSH の URL のパス。`<ホスト>:<パス>` の形と `ssh://` の形だけを読む
_SSH_PATHS = (re.compile(r"(?:\[[^\]/]*\]|[^:/\[]+):(?P<path>.*)", re.DOTALL), re.compile(r"ssh://[^/]+/(?P<path>.*)", re.DOTALL))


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


def points_to(url: str | None, repository: str) -> bool:
    """URL が `repository` を指すと分かるかを返す。大文字と小文字の違いは区別しない。"""
    return url is not None and (repository_of_url(url) or "").lower() == repository.lower()


def is_alias_of(url: str | None, repository: str) -> bool:
    """接続先を URL から決められない SSH の URL で、パスが `repository` と等しいかを返す（規範 03 §4 の別名のリモート）。"""
    if url is None or repository_of_url(url) is not None:
        return False
    matches = (pattern.fullmatch(url) for pattern in _SSH_PATHS)
    return any(match.group("path").removesuffix(".git").lower() == repository.lower() for match in matches if match)


def _is_surely_not_github(url: str) -> bool:
    """GitHub でないことが URL だけで確実に分かるかを返す。

    SSH のホストは設定で別名を付けられ、リモートヘルパーの接続先は決まった形がないので、どちらも確実とはしない。
    """
    before, colon, _ = url.partition(":")
    if not colon or "/" in before:  # ローカルのパス。`:` が先にあれば SSH の形で、Git の見分け方と同じである
        return True
    if url.startswith("file://"):
        return True
    match = _HOST_URL.fullmatch(url)
    return match is not None and match.group("host").rstrip(".").lower() not in _GITHUB_HOSTS


def _is_unreadable(remote: Remote) -> bool:
    """候補にならず、GitHub でないとも確実に分からないリモートかを返す。URL を得られないものを含む。"""
    if remote.url is None:
        return True
    return repository_of_url(remote.url) is None and not _is_surely_not_github(remote.url)


URL_NAMED = "名前が URL の形のリモート"


def has_url_name(name: str) -> bool:
    """リモートの名前が URL の形かを返す。設定には URL を名前に持つリモートも書け、名前が認証情報を含みうる。"""
    return "://" in name or "@" in name


def _shown_name(name: str) -> str:
    """リモートの名前。URL の形の名前は示さない。"""
    return URL_NAMED if has_url_name(name) else f"`{name}`"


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
        reason = f"GitHub のリポジトリかどうかを URL から決められないリモートがある（{'、'.join(unreadable)}。{shown}）"
    elif names:
        reason = f"作業ツリーのリモートが指す GitHub のリポジトリが{len(names)}件ある（{shown}）"
    else:
        reason = f"作業ツリーのリモートに GitHub のリポジトリがない（{shown}）"
    return Problem("TARGET-UNDECIDED", None, f"{reason}。`--repo` で指定する")


def fork_undecided(name: str) -> Problem:
    """ただ1つの候補がフォークだったときの誤り。"""
    return Problem("TARGET-UNDECIDED", None,
                   f"作業ツリーのリモートが指すリポジトリはフォークである（候補: {name}）。`--repo` で指定する")
