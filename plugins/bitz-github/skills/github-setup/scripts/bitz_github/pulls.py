"""PR と、そのコミット、ファイル、レビューの応答の解釈（規範 04 §2、05 §2）。要求のパスもここで組み立てる。"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
import re
from urllib.parse import quote

from bitz_github.api import RawReply, split_reply, status_reason
from bitz_github.problem import Problem
from bitz_github.reading import FieldSpec, Listing, Reading, message_of, read_field, read_fields, read_object

_COMMIT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_UNKNOWN_COMMIT = "No commit found for SHA:"  # コミットが GitHub にないことを示す文面の初め


@dataclass(frozen=True)
class PullRequest:
    """PR の応答のうち、確認に使う値。`head_repository` は、消えたフォークでは `None` になる。"""

    state: str
    draft: bool
    base: str
    head: str
    head_repository: str | None
    author: str | None
    title: str
    body: str
    commits: int
    changed_files: int
    review_comments: int  # コードへのコメント
    comments: int  # 会話のコメント
    mergeable: bool | None = None
    mergeable_state: str | None = None
    rebaseable: bool | None = None


@dataclass(frozen=True)
class Commit:
    parents: int
    message: str


@dataclass(frozen=True)
class Review:
    author: str | None
    state: str
    commit: str | None
    has_body: bool


@dataclass(frozen=True)
class AssociatedPull:
    """コミットを含む PR の一覧の1件。"""

    number: int
    merged: bool
    base: str
    base_repository: str
    head: str


# ---------------------------------------------------------------- 要求のパス。`repos/<owner>/<repo>` の後の部分


def pull_path(number: int) -> str:
    return f"/pulls/{number}"


def associated_path(commit: str) -> str:
    return f"/commits/{commit}/pulls"


def compare_path(base: str, head: str) -> str:
    return f"/compare/{base}...{head}"


def permission_path(login: str) -> str:
    return f"/collaborators/{quote(login, safe='')}/permission"


# ---------------------------------------------------------------- 応答


_PULL_FIELDS = {
    "state": FieldSpec(("state",), str), "draft": FieldSpec(("draft",), bool), "base": FieldSpec(("base", "ref"), str),
    "head": FieldSpec(("head", "sha"), str), "title": FieldSpec(("title",), str),
    "body": FieldSpec(("body",), str, nullable=True), "commits": FieldSpec(("commits",), int),
    "changed_files": FieldSpec(("changed_files",), int), "review_comments": FieldSpec(("review_comments",), int),
    "comments": FieldSpec(("comments",), int),
}
# 計算の途中では `null` になる値。形が違えば、分からない値とする
_COMPUTED_FIELDS = {"mergeable": FieldSpec(("mergeable",), bool), "mergeable_state": FieldSpec(("mergeable_state",), str),
                    "rebaseable": FieldSpec(("rebaseable",), bool)}


def _unresolved(number: int, reason: str) -> Problem:
    return Problem("GITHUB-UNRESOLVED", None, f"PR {number} を確かめられない: {reason}")


def read_pull(raw: RawReply, number: int) -> PullRequest | Problem:
    """PR の応答を読む。404だけを、PR がないとする。"""
    reply = split_reply(raw)
    if not isinstance(reply, str) and reply.status == 404:
        return Problem("PR-NOT-FOUND", None, f"PR {number} がない（{status_reason(404)}）")
    fields, reason = read_object(raw)
    if reason is not None:
        return _unresolved(number, reason)
    readings = {name: read_field(fields, spec) for name, spec in _PULL_FIELDS.items()}
    reasons = [reading.reason for reading in readings.values() if reading.reason is not None]
    values = {name: reading.value for name, reading in readings.items()}
    if reasons:
        return _unresolved(number, reasons[0])
    if not _COMMIT_ID.fullmatch(str(values["head"])):
        return _unresolved(number, "先頭のコミットの ID を解釈できない")
    source = _head_repository(fields)
    if source.reason is not None:
        return _unresolved(number, source.reason)
    computed = {name: read_field(fields, spec).value for name, spec in _COMPUTED_FIELDS.items()}
    values["body"] = values["body"] or ""
    return PullRequest(**values, **computed, head_repository=source.value, author=_login(fields))  # type: ignore[arg-type]


def _head_repository(fields: dict[str, object]) -> Reading:
    head = fields.get("head")
    if isinstance(head, dict) and head.get("repo", "") is None:
        return Reading()
    return read_field(fields, FieldSpec(("head", "repo", "full_name"), str))


def _login(element: dict[str, object]) -> str | None:
    """利用者の名前を読む。消えた利用者では、`user` が `null` になる。"""
    login = read_field(element, FieldSpec(("user", "login"), str)).value
    return login if isinstance(login, str) else None


def parse_commit(element: object) -> Commit | None:
    if not isinstance(element, dict):
        return None
    parents = element.get("parents")
    message = read_field(element, FieldSpec(("commit", "message"), str)).value
    return Commit(len(parents), message) if isinstance(parents, list) and isinstance(message, str) else None


def parse_file(element: object) -> tuple[str, ...] | None:
    """ファイルの今の名前と、名前を変えた場合の変える前の名前を読む。"""
    if not isinstance(element, dict) or not isinstance(element.get("filename"), str):
        return None
    previous = element.get("previous_filename")
    if previous is None:
        return (element["filename"],)
    return (element["filename"], previous) if isinstance(previous, str) else None


def parse_review(element: object) -> Review | None:
    if not isinstance(element, dict) or not isinstance(element.get("state"), str):
        return None
    commit, body = element.get("commit_id"), element.get("body")
    return Review(_login(element), element["state"].upper(), commit if isinstance(commit, str) else None,
                  isinstance(body, str) and bool(body.strip()))


_ASSOCIATED_FIELDS = {
    "number": FieldSpec(("number",), int), "merged": FieldSpec(("merged_at",), str, nullable=True),
    "base": FieldSpec(("base", "ref"), str), "base_repository": FieldSpec(("base", "repo", "full_name"), str),
    "head": FieldSpec(("head", "sha"), str),
}


def parse_associated(element: object) -> AssociatedPull | None:
    """コミットを含む PR の一覧の要素を読む。統合していない PR では、`merged_at` が `null` になる。"""
    if not isinstance(element, dict):
        return None
    readings = {name: read_field(element, spec) for name, spec in _ASSOCIATED_FIELDS.items()}
    if any(reading.reason is not None for reading in readings.values()):
        return None
    values = {name: reading.value for name, reading in readings.items()}
    return AssociatedPull(**{**values, "merged": values["merged"] is not None})  # type: ignore[arg-type]


def is_unknown_commit(raw: RawReply) -> bool:
    """GitHub にコミットがないと示す応答かを返す。まだ送っていないコミットでは、一覧の代わりにこの応答になる。"""
    reply = split_reply(raw)
    if isinstance(reply, str) or reply.status != 422:
        return False
    message = message_of(reply)
    return isinstance(message, str) and message.startswith(_UNKNOWN_COMMIT)


def read_permission(raw: RawReply) -> Reading:
    """利用者の権限を読む。値は、書き込める権限かどうか。"""
    reading = read_fields(raw, {"permission": FieldSpec(("permission",), str)})["permission"]
    return reading if reading.reason is not None else Reading(reading.value in ("admin", "write"))


def read_behind(raw: RawReply) -> Reading:
    return read_fields(raw, {"behind": FieldSpec(("behind_by",), int)})["behind"]


def counted(items: Listing, expected: int) -> Listing:
    """PR の示す件数と比べる。GitHub は、多すぎる一覧を途中で打ち切るが、続きがあることを示さない。"""
    if items.reason is not None or len(items.items) == expected:
        return items
    return replace(items, reason=f"読めた{len(items.items)}件が、PR の示す{expected}件と違う")


def counted_by_reply(items: Listing) -> Listing:
    """応答が示す全体の件数と比べる。件数を示さない応答は、最後まで読めたかが分からない。"""
    if items.reason is not None or len(items.items) == items.total:
        return items
    shown = "分からない" if items.total is None else f"{items.total}件"
    return replace(items, reason=f"読めた{len(items.items)}件が、応答の示す全体の件数（{shown}）と違う")


def file_names(files: Sequence[tuple[str, ...]]) -> set[str]:
    return {name for names in files for name in names}
