"""設定の応答の読み取りの共通部分（規範 02 §2）。読めた値と、読めない理由と、利用不可を区別する。

理由は、HTTP の状態コードと、ここで決めた文だけで作る。応答の本文は写さない（規範 01 §5.3）。
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
import re

from bitz_github.api import UNINTERPRETABLE, RawReply, Reply, json_body, split_reply, status_reason, success_json

PER_PAGE = 100
MAX_PAGES = 50
UNAVAILABLE_REASON = "リポジトリの契約か種類のために使えない"

# 利用不可と設定がないことを確かめる文面。等しい場合だけ認める
_UPGRADE_MESSAGE = "Upgrade to GitHub Pro or make this repository public to enable this feature."
_NEXT_LINK = re.compile(r'^link:.*;\s*rel="next"', re.IGNORECASE | re.MULTILINE)


@dataclass(frozen=True)
class Reading:
    """1つの値の読み取り。`reason` が `None` なら読めていて、値は `value` である。"""

    value: object = None
    reason: str | None = None


@dataclass(frozen=True)
class Page:
    """一覧の1ページ。`reason` が `None` でなければ、読めていない。"""

    elements: tuple[object, ...] = ()
    has_next: bool = False
    reason: str | None = None
    unavailable: bool = False
    total: int | None = None  # 応答が示す全体の件数（示す応答だけ）


@dataclass(frozen=True)
class Listing:
    """一覧の読み取り。最後まで読めなければ `reason` に理由があり、`items` は読めた範囲である。"""

    items: tuple = ()
    reason: str | None = None
    unavailable: bool = False
    total: int | None = None  # 最後に読んだページが示す全体の件数（示す応答だけ）


NOT_READ = Reading(reason="調べていない")


def message_of(reply: Reply) -> object:
    """誤りの応答の `message`。比べるためだけに使い、結果には写さない。"""
    body = json_body(reply)
    return body.get("message") if isinstance(body, dict) else None


def is_unavailable(reply: Reply) -> bool:
    return reply.status == 403 and message_of(reply) == _UPGRADE_MESSAGE


_RATE_HEADER = re.compile(r"^(?:x-ratelimit-remaining:[ \t]*0|retry-after:[ \t]*[0-9]+)[ \t]*\r?$", re.I | re.M)


def _protection_reason(reply: Reply, fallback: str) -> str:
    """保護の取得で確認できた原因だけを示す。本文とヘッダーは判別にだけ使う。"""
    if reply.status == 404:
        return "HTTP 404（存在を確認できない）"
    if reply.status == 429:
        return "HTTP 429（レート制限）"
    if reply.status != 403:
        return fallback
    message = message_of(reply)
    if message == _UPGRADE_MESSAGE:
        return "HTTP 403（利用不可）"
    if _RATE_HEADER.search(reply.head) or (
        isinstance(message, str) and message.lower().startswith(
            ("api rate limit exceeded", "you have exceeded a secondary rate limit", "secondary rate limit"))
    ):
        return "HTTP 403（レート制限）"
    if message in ("Resource not accessible by integration", "Resource not accessible by personal access token",
                   "Must have admin rights."):
        return "HTTP 403（権限不足）"
    return fallback


def read_object(raw: RawReply, *, protection: bool = False) -> tuple[dict[str, object], str | None]:
    """200の応答の JSON のオブジェクトと、読めない理由の組を返す。"""
    reply = split_reply(raw)
    if isinstance(reply, str):
        return {}, reply
    value, reason = success_json(reply)
    if protection and reason is not None:
        return {}, _protection_reason(reply, reason)
    if reason is None and not isinstance(value, dict):
        reason = UNINTERPRETABLE
    return (value, None) if reason is None and isinstance(value, dict) else ({}, reason)


@dataclass(frozen=True)
class FieldSpec:
    """応答のオブジェクトの項目の1つ。

    `path` は項目までの名前の並び、`kind` は値の型、`values` は値の読み替え（あれば、載っていない値は読めないとする）。
    """

    path: tuple[str, ...]
    kind: type
    values: Mapping[object, object] | None = None
    nullable: bool = False


def read_field(fields: Mapping[str, object], spec: FieldSpec) -> Reading:
    """項目の値を読む。ないか、形が違えば、読めない理由を返す。権限が足りない場合、GitHub は項目を省く。"""
    shown = ".".join(spec.path)
    value: object = fields
    for name in spec.path:
        if not isinstance(value, dict) or name not in value:
            return Reading(reason=f"応答に `{shown}` がない（権限が足りない場合がある）")
        value = value[name]
    if value is None and spec.nullable:
        return Reading()
    if type(value) is not spec.kind:
        return Reading(reason=f"応答の `{shown}` の形が違う")
    if spec.values is None:
        return Reading(value)
    if value not in spec.values:
        return Reading(reason=f"応答の `{shown}` が知らない値である")
    return Reading(spec.values[value])


def read_fields(raw: RawReply, specs: Mapping[str, FieldSpec]) -> dict[str, Reading]:
    """200の応答から、`specs` の項目をまとめて読む。応答を読めなければ、すべてを同じ理由で読めないとする。"""
    fields, reason = read_object(raw)
    if reason is not None:
        return {name: Reading(reason=reason) for name in specs}
    return {name: read_field(fields, spec) for name, spec in specs.items()}


# ---------------------------------------------------------------- 一覧


def read_page(raw: RawReply, member: str | None = None, *, protection: bool = False) -> Page:
    """一覧の1ページを読む。一覧がオブジェクトの中にあれば、その名前を `member` で渡す。"""
    reply = split_reply(raw)
    if isinstance(reply, str):
        return Page(reason=reply)
    if is_unavailable(reply):
        return Page(reason="HTTP 403（利用不可）" if protection else status_reason(reply.status), unavailable=True)
    value, reason = success_json(reply)
    if reason is not None:
        return Page(reason=_protection_reason(reply, reason) if protection else reason)
    total = value.get("total_count") if isinstance(value, dict) else None
    if member is not None:
        value = value.get(member) if isinstance(value, dict) else None
    if not isinstance(value, list):
        return Page(reason=UNINTERPRETABLE)
    return Page(tuple(value), _NEXT_LINK.search(reply.head) is not None,
                total=total if type(total) is int else None)


def next_page(pages: Sequence[Page]) -> int | None:
    """次に読むページの番号を返す。続きがないか、読めなかったか、上限に達したら `None` を返す。"""
    if not pages:
        return 1
    if not pages[-1].has_next or len(pages) >= MAX_PAGES:
        return None
    return len(pages) + 1


def listing(pages: Sequence[Page], parse: Callable[[object], object | None]) -> Listing:
    """読んだページを1つの一覧にまとめる。`parse` は要素を値に直し、形が違えば `None` を返す。"""
    if pages[0].unavailable:
        return Listing(reason=pages[0].reason, unavailable=True)
    parsed = [parse(element) for page in pages for element in page.elements]
    reason = pages[-1].reason
    if reason is not None and len(pages) > 1:
        reason = f"{len(pages)}ページ目: {reason}"
    elif pages[-1].has_next:
        reason = f"{MAX_PAGES}ページを読んでも続きがある"
    elif None in parsed:
        reason = "一覧に形の違う要素がある"
    return Listing(tuple(value for value in parsed if value is not None), reason, total=pages[-1].total)


def first_page_only(page: Page, parse: Callable[[object], object | None]) -> Listing:
    """1ページ目だけを調べる一覧。続きがあっても、調べる範囲は最後まで読めている。"""
    return listing([replace(page, has_next=False)], parse)


def text_member(name: str) -> Callable[[object], str | None]:
    """要素の `name` の文字列を読む `parse` を返す。"""

    def parse(element: object) -> str | None:
        value = element.get(name) if isinstance(element, dict) else None
        return value if isinstance(value, str) else None

    return parse
