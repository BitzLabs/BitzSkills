"""GitHub の API への要求のパスと、`gh api -i` の出力の解釈（規範 §3.2）。

ここでは値だけを扱い、`gh` は `ghclient` が起動する。誤りの文は、HTTP の状態コードと、ここで決めた理由だけで作り、
応答の本文と `gh` の標準エラー出力を写さない（規範 §5.3）。
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import json
import re
from urllib.parse import quote

from bitz_github.policy import MAX_BYTES, POLICY_PATH, too_large
from bitz_github.problem import Problem
from bitz_github.target import is_repository_name

DONE, TIMEOUT, UNAVAILABLE = "done", "timeout", "unavailable"
UNINTERPRETABLE = "応答を解釈できない"

_HEAD = re.compile(rb"HTTP/[0-9.]+ ([0-9]{3})\b.*?\r?\n\r?\n", re.DOTALL)
_COMMIT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_GH_EXIT_AUTH = 4  # `gh` が認証情報を持たないときの終了コード
_STATUS_REASONS = {
    401: "認証が通らない",
    403: "権限が足りないか、要求の回数の制限を超えた",
    404: "見つからないか、見る権限がない",
    409: "コミットのない空のリポジトリか、読める状態でない",
    429: "要求の回数の制限を超えた",
}


@dataclass(frozen=True)
class RawReply:
    """`gh` の1回の起動の結果。`outcome` が `done` のときだけ、終了コードと標準出力に意味がある。"""

    outcome: str
    exit_code: int = 0
    output: bytes = b""


@dataclass(frozen=True)
class Repository:
    name: str
    default_branch: str
    fork: bool


def repository_endpoint(name: str) -> str:
    return f"repos/{name}"


def branch_path(branch: str) -> str:
    """`repos/<owner>/<repo>` の後の部分。"""
    return f"/git/ref/heads/{quote(branch, safe='/')}"


def branch_endpoint(name: str, branch: str) -> str:
    return repository_endpoint(name) + branch_path(branch)


def policy_endpoint(name: str, commit: str) -> str:
    """方針ファイルを取得する要求。ブランチの名前ではなく、コミットの ID を指定する。"""
    return f"repos/{name}/contents/{POLICY_PATH}?ref={commit}"


def _unresolved(subject: str, reason: str) -> Problem:
    return Problem("GITHUB-UNRESOLVED", None, f"{subject}を確かめられない: {reason}")


def status_reason(status: int) -> str:
    default = "GitHub の側の誤り" if status >= 500 else "想定しない応答"
    return f"HTTP {status}（{_STATUS_REASONS.get(status, default)}）"


@dataclass(frozen=True)
class Reply:
    """HTTP の応答。`exit_code` は `gh` の終了コードで、400以上の状態コードでは0にならない。"""

    status: int
    head: str
    body: bytes
    exit_code: int


def split_reply(raw: RawReply) -> Reply | str:
    """`gh` の結果を HTTP の応答に分ける。応答を得られていなければ、その理由を返す。"""
    if raw.outcome == TIMEOUT:
        return "制限時間の中に応答がない"
    head = _HEAD.match(raw.output)
    if head is not None:
        return Reply(int(head.group(1)), head.group().decode("latin-1"), raw.output[head.end():], raw.exit_code)
    if raw.exit_code == _GH_EXIT_AUTH:
        return "`gh` が GitHub に認証されていない"
    return f"`gh` から HTTP の応答を得られない（`gh` の終了コード {raw.exit_code}）"


def json_body(reply: Reply) -> object | None:
    """本文の JSON の値を返す。JSON として読めなければ `None` を返す。"""
    try:
        return json.loads(reply.body.decode("utf-8"))
    except (ValueError, RecursionError):
        return None


def success_json(reply: Reply) -> tuple[object, str | None]:
    """200の応答の JSON の値と、読めない理由の組を返す。読めれば、理由は `None` である。"""
    if reply.status != 200:
        return None, status_reason(reply.status)
    if reply.exit_code != 0:
        return None, f"応答の途中で `gh` が失敗した（`gh` の終了コード {reply.exit_code}）"
    value = json_body(reply)
    return value, UNINTERPRETABLE if value is None else None


def gh_unavailable() -> Problem:
    return Problem("GH-UNAVAILABLE", None, "`gh` を起動できない。GitHub CLI を導入し、`PATH` に置く")


def _split_or_problem(raw: RawReply, subject: str) -> Reply | Problem:
    if raw.outcome == UNAVAILABLE:
        return gh_unavailable()
    reply = split_reply(raw)
    return _unresolved(subject, reply) if isinstance(reply, str) else reply


def _read_json(raw: RawReply, subject: str) -> object | Problem:
    """200の応答の JSON の値を返す。"""
    reply = _split_or_problem(raw, subject)
    if isinstance(reply, Problem):
        return reply
    value, reason = success_json(reply)
    return value if reason is None else _unresolved(subject, reason)


def _uninterpretable(subject: str) -> Problem:
    return _unresolved(subject, UNINTERPRETABLE)


def read_repository(raw: RawReply, name: str) -> Repository | Problem:
    """リポジトリの応答から、正式な名前、既定のブランチ、フォークかどうかを読む。"""
    subject = f"リポジトリ {name} "
    value = _read_json(raw, subject)
    if isinstance(value, Problem):
        return value
    fields = value if isinstance(value, dict) else {}
    full_name, branch, fork = (fields.get(key) for key in ("full_name", "default_branch", "fork"))
    if not isinstance(full_name, str) or not is_repository_name(full_name):
        return _uninterpretable(subject)
    if not isinstance(branch, str) or not branch or not isinstance(fork, bool):
        return _uninterpretable(subject)
    return Repository(full_name, branch, fork)


def read_head_commit(raw: RawReply, branch: str) -> str | Problem:
    """ブランチの参照の応答から、先頭のコミットの ID を読む。"""
    subject = f"既定のブランチ {branch} の先頭のコミット"
    value = _read_json(raw, subject)
    if isinstance(value, Problem):
        return value
    fields = value if isinstance(value, dict) else {}
    target = fields.get("object")
    if fields.get("ref") != f"refs/heads/{branch}" or not isinstance(target, dict):
        return _uninterpretable(subject)
    commit = target.get("sha")
    if target.get("type") != "commit" or not isinstance(commit, str) or not _COMMIT_ID.fullmatch(commit):
        return _uninterpretable(subject)
    return commit


def read_policy_content(raw: RawReply) -> bytes | Problem:
    """方針ファイルの取得の応答から、内容を読む。リポジトリとコミットを読めた後の404だけを、方針がないとする。"""
    subject = "方針ファイルの有無と内容"
    reply = _split_or_problem(raw, subject)
    if isinstance(reply, Reply) and reply.status == 404:
        return Problem("POLICY-NOT-FOUND", None, f"既定のブランチの先頭のコミットに `{POLICY_PATH}` がない")
    value = _read_json(raw, subject)
    if isinstance(value, Problem):
        return value
    if isinstance(value, list):  # ディレクトリの応答は配列になる
        return _not_file()
    if not isinstance(value, dict) or not isinstance(value.get("type"), str):
        return _uninterpretable(subject)
    if value["type"] != "file":
        return _not_file()
    content = _file_content(value)
    return _uninterpretable(subject) if content is None else content


def _not_file() -> Problem:
    return Problem("POLICY-NOT-FILE", None, f"`{POLICY_PATH}` が通常のファイルでない")


def _file_content(fields: dict[str, object]) -> bytes | Problem | None:
    """ファイルの応答の内容を返す。大きさか符号化が応答の示すとおりでなければ `None` を返す。

    1 MB を超えるファイルの応答には内容が入らないので、大きさを先に調べる。
    """
    size, text = fields.get("size"), fields.get("content")
    if type(size) is not int or not isinstance(text, str):
        return None
    if size > MAX_BYTES:
        return too_large()
    if fields.get("encoding") != "base64":
        return None
    try:
        content = base64.b64decode("".join(text.split()), validate=True)
    except ValueError:
        return None
    return content if len(content) == size else None
