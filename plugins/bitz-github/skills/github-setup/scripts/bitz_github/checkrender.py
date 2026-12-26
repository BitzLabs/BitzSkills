"""コマンド `check` の結果の組立てと、JSON とテキストの出力（規範 02 §1、§4〜§6）。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import json

from bitz_github import compare
from bitz_github.compare import Item, Snapshot
from bitz_github.problem import INVALID, MATCHED, MISMATCHED, UNRESOLVED, Problem, status_of
from bitz_github.protection import ALL_ASPECTS, BYPASS, CONDITIONS, Protection
from bitz_github.render import (
    SCHEMA_VERSION, Source, error_lines, errors_document, json_text, source_document, source_lines, visible_lines,
)
from bitz_github.settings import INFORMATION

_LABEL, _REQUIRED_CHECK, _RULE, _CLASSIC = "label", "required-check", "rule", "classic-protection"

# ルールの種類と従来の保護の名前ごとの、対応する項目。どれにも期待値がなければ、方針にない設定として示す。
# 載っていない種類は、対応する項目がないので、いつも示す
_RULE_ITEMS = {
    "pull_request": ("merge.requirePullRequest", "merge.requiredApprovals", "merge.methods"),
    "required_status_checks": ("merge.requiredChecks", "merge.requireUpToDate"),
    "non_fast_forward": ("branch.allowForcePush",),
    "deletion": ("branch.allowDeletion",),
    "required_linear_history": ("merge.methods",),
    "merge_queue": ("merge.methods",),
}
_CLASSIC_ITEMS = {
    "required_pull_request_reviews": ("merge.requirePullRequest", "merge.requiredApprovals", "branch.bypassActors"),
    "required_status_checks": ("merge.requiredChecks", "merge.requireUpToDate"),
    "allow_force_pushes": ("branch.allowForcePush",),
    "allow_deletions": ("branch.allowDeletion",),
    "required_linear_history": ("merge.methods",),
    "enforce_admins": ("branch.bypassActors",),
}

_STATUS_TEXT = {
    MATCHED: "方針と合っている", MISMATCHED: "方針と違う設定がある", UNRESOLVED: "確かめられない設定がある",
    INVALID: "方針か対象に誤りがある",
}
_RESULT_TEXT = {
    compare.MISMATCH: "不一致", compare.UNAVAILABLE: "利用不可", compare.UNRESOLVED: "確認不能", compare.MATCH: "一致",
}
_KIND_TEXT = {
    _LABEL: "ラベル", _REQUIRED_CHECK: "必須のチェック", _RULE: "ルール", _CLASSIC: "従来のブランチ保護",
}


@dataclass(frozen=True)
class CheckOutcome:
    """コマンド `check` の結果。設定を比べる前か途中で終わったら、`snapshot` を `None` とし、`problems` に理由を置く。"""

    repository: str | None
    source: Source
    branch: str | None = None
    commit: str | None = None
    policy: Mapping[str, object] | None = None
    snapshot: Snapshot | None = None
    problems: Sequence[Problem] = ()

    @property
    def expected(self) -> dict[str, object]:
        return compare.expectations(self.policy or {})

    @property
    def items(self) -> list[Item]:
        return [] if self.snapshot is None else compare.compare(self.expected, self.snapshot)

    @property
    def status(self) -> str:
        return status_of(self.problems) if self.problems else status_of_counts(compare.counts(self.items))


def status_of_counts(counts: Mapping[str, int]) -> str:
    """項目の件数から状態を決める。不一致と利用不可は、確認不能より優先する。"""
    if counts["mismatch"] or counts["unavailable"]:
        return MISMATCHED
    return UNRESOLVED if counts["unresolved"] else MATCHED


# ---------------------------------------------------------------- 方針にない設定と、表示だけの情報


def _uncompared(names: frozenset[str], items: Mapping[str, tuple[str, ...]], expected: Mapping[str, object]) -> list[str]:
    return [name for name in names if not any(key in expected for key in items.get(name, ()))]


def unlisted(expected: Mapping[str, object], snapshot: Snapshot) -> list[tuple[str, str]]:
    """方針にない設定を、種類と名前の組で返す。"""
    labels = {str(value).casefold() for key, value in expected.items() if key.startswith("issue.labels.")}
    required = expected.get("merge.requiredChecks", [])
    found = [(_LABEL, name) for name in snapshot.labels.items if name.casefold() not in labels]
    found += [(_REQUIRED_CHECK, name) for name, _ in snapshot.composed.checks if name not in required]  # type: ignore[operator]
    found += [(_RULE, name) for name in _uncompared(snapshot.rulesets.names, _RULE_ITEMS, expected)]
    found += [(_CLASSIC, name) for name in _uncompared(snapshot.classic.names, _CLASSIC_ITEMS, expected)]
    return sorted(set(found))


def _protection_notes(protection: Protection) -> list[str]:
    """迂回できる者と、統合の前の確認だけが使う条件を読めないことは、方針にない設定の一覧に影響しない。"""
    return protection.reasons(*(ALL_ASPECTS - {BYPASS, CONDITIONS}))


def unlisted_notes(snapshot: Snapshot) -> list[str]:
    """方針にない設定の全部を示せない理由を返す。"""
    labels = [] if snapshot.labels.reason is None else [f"ラベルの一覧: {snapshot.labels.reason}"]
    return [*labels, *_protection_notes(snapshot.rulesets), *_protection_notes(snapshot.classic)]


def information(snapshot: Snapshot) -> list[dict[str, object]]:
    readings = [(name, snapshot.value(name)) for name in INFORMATION]
    return [{"key": name, "value": reading.value, "reason": reading.reason} for name, reading in readings]


# ---------------------------------------------------------------- 出力


def as_document(outcome: CheckOutcome) -> dict[str, object]:
    snapshot, items = outcome.snapshot, outcome.items
    return {
        "schemaVersion": SCHEMA_VERSION,
        "operation": "check",
        "status": outcome.status,
        "repository": outcome.repository,
        "source": source_document(outcome.source),
        "checked": {"branch": outcome.branch, "commit": outcome.commit},
        "counts": compare.counts(items),
        "items": [{"key": item.key, "result": item.result, "expected": item.expected, "actual": item.actual,
                   "reason": item.reason} for item in items],
        "unlisted": [] if snapshot is None else [
            {"kind": kind, "name": name} for kind, name in unlisted(outcome.expected, snapshot)],
        "unlistedNotes": [] if snapshot is None else unlisted_notes(snapshot),
        "information": [] if snapshot is None else information(snapshot),
        "errors": errors_document(outcome.problems),
    }


def _shown(value: object) -> str:
    return "なし" if value is None else json.dumps(value, ensure_ascii=False)


def _item_lines(items: Sequence[Item]) -> list[str]:
    lines = []
    for result, text in _RESULT_TEXT.items():
        for item in items:
            if item.result != result:
                continue
            actual = "確かめられない" if result in (compare.UNAVAILABLE, compare.UNRESOLVED) else _shown(item.actual)
            lines.append(f"  [{text}] {item.key}: 期待値 {_shown(item.expected)}、実際の値 {actual}")
            if item.reason is not None:
                lines.append(f"      理由: {item.reason}")
    return lines


def _items_section(items: Sequence[Item]) -> list[str]:
    counts = compare.counts(items)
    lines = [f"件数: 不一致 {counts['mismatch']}、利用不可 {counts['unavailable']}、確認不能 {counts['unresolved']}、"
             f"一致 {counts['match']}、対象外 {counts['notApplicable']}"]
    compared = _item_lines(items)
    if not compared:
        return [*lines, "比べた項目はない。方針に、設定の期待値が1つも書かれていない"]
    return [*lines, "項目:", *compared]


def _reference_section(outcome: CheckOutcome, snapshot: Snapshot) -> list[str]:
    lines = ["方針にない設定（結果に数えない）:"]
    found = unlisted(outcome.expected, snapshot)
    lines += [f"  {_KIND_TEXT[kind]}: {name}" for kind, name in found]
    notes = unlisted_notes(snapshot)
    lines += [f"  全部は示せない: {note}" for note in notes]
    if not found and not notes:
        lines.append("  なし")
    lines.append("参考の情報（結果に数えない）:")
    for entry in information(snapshot):
        reason = entry["reason"]
        lines.append(f"  {entry['key']}: {_shown(entry['value']) if reason is None else f'確かめられない（{reason}）'}")
    return lines


def to_text(outcome: CheckOutcome) -> str:
    lines = ["草案と比べた結果である。既定のブランチの方針とは比べていない"] if outcome.source.kind == "draft" else []
    lines += [f"対象のリポジトリ: {outcome.repository or '決まっていない'}", *source_lines(outcome.source)]
    if outcome.source.branch is None and outcome.branch is not None:
        lines.append(f"比べたブランチ: {outcome.branch}")
    if outcome.source.commit is None and outcome.commit is not None:
        lines.append(f"比べたコミット: {outcome.commit}")
    lines.append(f"状態: {outcome.status}（{_STATUS_TEXT[outcome.status]}）")
    if outcome.snapshot is not None:
        lines += [*_items_section(outcome.items), *_reference_section(outcome, outcome.snapshot)]
    return visible_lines([*lines, *error_lines(outcome.problems)])


def render(outcome: CheckOutcome, output_format: str) -> str:
    return json_text(as_document(outcome)) if output_format == "json" else to_text(outcome)
