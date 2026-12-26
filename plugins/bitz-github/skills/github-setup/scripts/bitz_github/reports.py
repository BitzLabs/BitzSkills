"""必須のチェックの報告があるかの判定（規範 02 §3.6）。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import re

from bitz_github.protection import CHECKS, Check, Protection
from bitz_github.reading import Listing

_COMMIT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")

Designations = Mapping[str, frozenset[int]]


@dataclass(frozen=True)
class CommitReports:
    """1つの PR の先頭のコミットに付いた、チェック（名前と提供元）とステータス（名前）。"""

    checks: Listing = Listing()
    statuses: Listing = Listing()


@dataclass(frozen=True)
class Evidence:
    """調べる PR の一覧と、新しい順に調べたコミットの報告。すべて見つかれば、途中で調べるのをやめる。"""

    pulls: Listing = Listing()
    commits: tuple[CommitReports, ...] = ()


@dataclass(frozen=True)
class Reports:
    """名前ごとの判定。`missing` は報告のない名前、`uncertain` は、そのうち提供元を確かめられない名前。"""

    reported: tuple[str, ...]
    missing: tuple[str, ...]
    uncertain: tuple[str, ...]
    reasons: tuple[str, ...]


def parse_pull(element: object) -> str | None:
    """PR の先頭のコミットの ID を読む。"""
    head = element.get("head") if isinstance(element, dict) else None
    commit = head.get("sha") if isinstance(head, dict) else None
    return commit if isinstance(commit, str) and _COMMIT_ID.fullmatch(commit) else None


def parse_check_run(element: object) -> Check | None:
    """チェックの名前と、提供元のアプリの番号を読む。提供元が示されていなければ、番号を `None` とする。"""
    if not isinstance(element, dict) or not isinstance(element.get("name"), str):
        return None
    app = element.get("app")
    number = app.get("id") if isinstance(app, dict) else None
    return element["name"], number if type(number) is int else None


def designations(names: Iterable[str], protection: Protection) -> Designations:
    """方針の名前ごとに、GitHub の設定が求める提供元のアプリの番号を集める。空なら、指定がない。"""
    return {name: frozenset(app for check, app in protection.checks if check == name and app is not None)
            for name in names}


def _is_reported(name: str, apps: frozenset[int], commits: Sequence[CommitReports]) -> bool:
    checks = {check for commit in commits for check in commit.checks.items if check[0] == name}
    if apps:
        return all((name, app) in checks for app in apps)
    return bool(checks) or any(name in commit.statuses.items for commit in commits)


def _is_uncertain(name: str, apps: frozenset[int], commits: Sequence[CommitReports]) -> bool:
    """指定があるのに、名前の等しい報告の提供元が分からないものがあるかを返す。ステータスには提供元が付かない。"""
    return bool(apps) and any(
        name in commit.statuses.items or (name, None) in commit.checks.items for commit in commits)


def unreported(required: Designations, commits: Sequence[CommitReports]) -> list[str]:
    return sorted(name for name, apps in required.items() if not _is_reported(name, apps, commits))


def judge(required: Designations, evidence: Evidence) -> Reports:
    """名前ごとに、調べた範囲に報告があるかを判定する。"""
    commits = evidence.commits
    missing = unreported(required, commits)
    listings = [("PR の一覧", evidence.pulls)]
    for commit in commits:
        listings += [("チェックの一覧", commit.checks), ("ステータスの一覧", commit.statuses)]
    reasons = [f"{name}: {listing.reason}" for name, listing in listings if listing.reason is not None]
    if not evidence.pulls.items and not reasons:
        reasons.append("既定のブランチへの PR がない")
    return Reports(
        reported=tuple(sorted(set(required) - set(missing))),
        missing=tuple(missing),
        uncertain=tuple(name for name in missing if _is_uncertain(name, required[name], commits)),
        reasons=tuple(dict.fromkeys(reasons)),
    )


def designation_reasons(protection: Protection) -> list[str]:
    """提供元の指定を確かめられない理由を返す。"""
    return protection.reasons(CHECKS)
