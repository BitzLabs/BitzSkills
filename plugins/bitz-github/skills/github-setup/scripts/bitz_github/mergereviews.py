"""レビューの判定（規範 04 §5）。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from bitz_github.findings import Findings, listed
from bitz_github.protection import APPROVALS, Protection
from bitz_github.pulls import PullRequest, Review
from bitz_github.reading import NOT_READ, Listing, Reading

APPROVED, CHANGES_REQUESTED, PENDING = "APPROVED", "CHANGES_REQUESTED", "PENDING"
_NOT_A_DECISION = ("COMMENTED", PENDING)


@dataclass(frozen=True)
class ReviewsResult:
    """読めなかった値は `None` とする。"""

    required: int | None = None
    valid: int | None = None
    comments: int | None = None


def decisions(reviews: Sequence[Review], author: str | None) -> dict[str, Review]:
    """利用者ごとの最後の判断を返す。PR の作成者と、利用者の分からないレビューは数えない。"""
    last: dict[str, Review] = {}
    for review in reviews:
        if review.author is None or review.state in _NOT_A_DECISION:
            continue
        if author is None or review.author.lower() != author.lower():
            last[review.author] = review
    return last


def deciders(reviews: Listing, author: str | None) -> list[str]:
    """権限を読む人。判断が、承認か変更の要求の人だけとする。"""
    if reviews.reason is not None:
        return []
    return sorted(login for login, review in decisions(reviews.items, author).items()
                  if review.state in (APPROVED, CHANGES_REQUESTED))


def with_latest_comments(first: PullRequest, last: PullRequest | None) -> PullRequest:
    """コメントの件数を、始めと終わりに読んだ値の大きい方にする。確かめている間に増えたものを見落とさないためである。"""
    if last is None:
        return first
    return replace(first, review_comments=max(first.review_comments, last.review_comments),
                   comments=max(first.comments, last.comments))


def _comments(pull: PullRequest, reviews: Listing) -> int:
    """コードへのコメント、会話のコメント、本文のあるレビューの合計。承認や変更の要求の本文も、条件を含みうるので数える。"""
    return pull.review_comments + pull.comments + sum(
        review.has_body and review.state != PENDING for review in reviews.items)


def judge_reviews(pull: PullRequest, policy_count: int, protection: Protection, reviews: Listing,
                  permissions: Mapping[str, Reading]) -> tuple[Findings, ReviewsResult]:
    found = Findings()
    comments = _comments(pull, reviews)
    if comments:
        found.ask("REVIEW-COMMENTS", f"レビューのコメントが{comments}件ある。解決しているかを確かめる必要がある")
    required = max(policy_count, protection.approvals)
    unknown = protection.reasons(APPROVALS)
    for reason in unknown:
        found.doubt("REVIEWS-UNRESOLVED", f"求める承認の数: {reason}")
    shown_required = None if unknown else required
    if reviews.reason is not None:  # 後のレビューが判断を変えるので、読めた範囲だけでは何も決まらない
        found.doubt("REVIEWS-UNRESOLVED", f"レビューの一覧: {reviews.reason}")
        return found, ReviewsResult(shown_required)
    last = decisions(reviews.items, pull.author)
    current = [login for login, review in last.items() if review.state == APPROVED and review.commit == pull.head]
    valid = _count_approvals(found, required, current, permissions)
    _judge_requests(found, [login for login, review in last.items() if review.state == CHANGES_REQUESTED], permissions)
    return found, ReviewsResult(shown_required, valid, comments)


def _split(logins: Sequence[str], permissions: Mapping[str, Reading]) -> tuple[list[str], list[str]]:
    """書き込める権限を確かめた人と、権限を読めない人に分ける。"""
    readings = {login: permissions.get(login, NOT_READ) for login in sorted(logins)}
    return ([login for login, reading in readings.items() if reading.value is True],
            [f"{login}: {reading.reason}" for login, reading in readings.items() if reading.reason is not None])


def _count_approvals(found: Findings, required: int, logins: Sequence[str], permissions: Mapping[str, Reading]) -> int:
    """有効な承認を数える。権限を読めない人は、その人を数えるかどうかで足りるかが変わる場合だけ、理由にする。"""
    writers, unread = _split(logins, permissions)
    if len(writers) + len(unread) < required:
        found.block("APPROVALS", f"有効な承認が{len(writers)}件で、求める{required}件に足りない")
    elif len(writers) < required:
        found.doubt("REVIEWS-UNRESOLVED", f"承認した人の権限を確かめられない: {listed(unread)}")
    return len(writers)


def _judge_requests(found: Findings, logins: Sequence[str], permissions: Mapping[str, Reading]) -> None:
    writers, unread = _split(logins, permissions)
    for login in writers:
        found.block("CHANGES-REQUESTED", f"{login} が変更を求めている")
    if unread and not writers:
        found.doubt("REVIEWS-UNRESOLVED", f"変更を求めた人の権限を確かめられない: {listed(unread)}")
