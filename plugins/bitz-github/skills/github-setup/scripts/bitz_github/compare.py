"""方針の期待値と、読み取った実際の値を項目ごとに比べる（規範 02 §3、§5）。"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from bitz_github import protection as p
from bitz_github.policy import FIELDS, dotted, lookup
from bitz_github.protection import METHODS, Protection
from bitz_github.reading import NOT_READ, Listing, Reading
from bitz_github.reports import Evidence, designation_reasons, designations, judge

MATCH, MISMATCH, UNAVAILABLE = "match", "mismatch", "unavailable"
UNRESOLVED, NOT_APPLICABLE = "unresolved", "not-applicable"
REPORTED = "merge.requiredChecks.reported"
_LABEL_PREFIX = "issue.labels."


@dataclass(frozen=True)
class Item:
    """項目の結果。確認不能と利用不可では、`actual` を `None` とする。"""

    key: str
    result: str
    expected: object = None
    actual: object = None
    reason: str | None = None


@dataclass(frozen=True)
class Snapshot:
    """GitHub から読み取った設定。期待値がなく調べなかったものは、読めていないものとして残る。"""

    values: Mapping[str, Reading] = field(default_factory=dict)  # 項目、情報、統合の方法の名前ごとの値
    files: Mapping[str, Reading] = field(default_factory=dict)
    labels: Listing = Listing(reason=NOT_READ.reason)
    rulesets: Protection = Protection(gaps=(p.Gap("調べていない"),))
    classic: Protection = Protection(gaps=(p.Gap("調べていない"),))
    evidence: Evidence = Evidence(Listing(reason=NOT_READ.reason))

    def value(self, name: str) -> Reading:
        return self.values.get(name, NOT_READ)

    @property
    def composed(self) -> Protection:
        """2つの仕組みの制限を合わせたもの。"""
        return p.combine([self.rulesets, self.classic])


def ordered_values(key: str, values: Iterable[str]) -> list[str]:
    """集合の値を、決まった順に並べる。統合の方法は `merge`、`squash`、`rebase` の順とする。"""
    return sorted(values, key=METHODS.index if key == "merge.methods" else None)


def joined(reasons: Iterable[str]) -> str:
    return "。".join(dict.fromkeys(reasons))


def _partial(reasons: Iterable[str], *details: str) -> str:
    """一部を読めないまま決まった結果の理由。"""
    return joined([*details, f"一部を読めない（{joined(reasons)}）"])


# ---------------------------------------------------------------- 合成しない項目


def _simple(key: str, expected: object, snapshot: Snapshot) -> Item:
    reading = snapshot.value(key)
    if reading.reason is not None:
        return Item(key, UNRESOLVED, expected, None, reading.reason)
    return Item(key, MATCH if reading.value == expected else MISMATCH, expected, reading.value)


def _label(key: str, expected: object, snapshot: Snapshot) -> Item:
    found = [name for name in snapshot.labels.items if name.casefold() == str(expected).casefold()]
    if found:
        reason = None if snapshot.labels.reason is None else _partial([snapshot.labels.reason])
        return Item(key, MATCH, expected, found[0], reason)
    if snapshot.labels.reason is not None:
        return Item(key, UNRESOLVED, expected, None, f"ラベルの一覧: {snapshot.labels.reason}")
    return Item(key, MISMATCH, expected, None, "ラベルがない")


def _files(key: str, expected: Sequence[str], snapshot: Snapshot) -> Item:
    readings = {path: snapshot.files.get(path, NOT_READ) for path in expected}
    unread = [f"{path}: {reading.reason}" for path, reading in readings.items() if reading.reason is not None]
    missing = [path for path, reading in readings.items() if reading.value is False]
    present = [path for path, reading in readings.items() if reading.value is True]
    if missing:
        detail = f"ない: {'、'.join(missing)}"
        return Item(key, MISMATCH, expected, present, _partial(unread, detail) if unread else detail)
    if unread:
        return Item(key, UNRESOLVED, expected, None, joined(unread))
    return Item(key, MATCH, expected, present)


# ---------------------------------------------------------------- 合成する項目


@dataclass(frozen=True)
class _Composed:
    """合成する項目の規則（規範 §3.3 の2つの表）。

    `matches` は、すべて読めた場合の比べ方。`decided` は、一部を読めない場合に、読めた範囲の値だけで決まる結果を、
    真（一致）か偽（不一致）で返す。決まらなければ `None` を返す。
    """

    aspects: tuple[str, ...]
    actual: Callable[[Protection], object]
    decided: Callable[[object, object], bool | None]
    matches: Callable[[object, object], bool] = lambda expected, actual: expected == actual


def _when(value: bool) -> Callable[[object, object], bool | None]:
    """読めた範囲の値が `value` なら、実際の値も `value` に決まる項目。"""
    return lambda expected, actual: expected == actual if actual is value else None


def _contains(expected: object, actual: object) -> bool:
    return set(expected) <= set(actual)  # type: ignore[call-overload]


_COMPOSED: Mapping[str, _Composed] = {
    "branch.allowForcePush": _Composed((p.FORCE_PUSH,), lambda c: not c.force_push_blocked, _when(False)),
    "branch.allowDeletion": _Composed((p.DELETION,), lambda c: not c.deletion_blocked, _when(False)),
    "branch.bypassActors": _Composed(
        (p.BYPASS,), lambda c: sorted(c.bypass), lambda expected, actual: None if _contains(actual, expected) else False),
    "merge.methods": _Composed(
        (p.MERGE_METHODS,), lambda c: ordered_values("merge.methods", c.methods),
        lambda expected, actual: None if _contains(expected, actual) else False),
    "merge.requirePullRequest": _Composed((p.PULL_REQUEST,), lambda c: c.pull_request, _when(True)),
    "merge.requireUpToDate": _Composed((p.STRICT,), lambda c: c.strict, _when(True)),
    "merge.requiredApprovals": _Composed(
        (p.APPROVALS,), lambda c: c.approvals,
        lambda expected, actual: False if actual > expected else None),  # type: ignore[operator]
    "merge.requiredChecks": _Composed(
        (p.CHECKS,), lambda c: sorted({name for name, _ in c.checks}),
        lambda expected, actual: True if _contains(expected, actual) else None, _contains),
}


def repository_methods(snapshot: Snapshot) -> Protection:
    """リポジトリの設定が許す統合の方法を、ほかの仕組みと同じ制限の形にする。"""
    parts = [Protection()]  # 全方法が許可されていても、設定は利用可能
    for method in METHODS:
        reading = snapshot.value(method)
        if reading.reason is not None:
            parts.append(Protection(gaps=(p.Gap(f"リポジトリの設定: {reading.reason}", frozenset((p.MERGE_METHODS,)), method),)))
        elif reading.value is False:
            parts.append(Protection(methods=frozenset(METHODS) - {method}))
    return p.combine(parts)


def _composed_item(key: str, expected: object, snapshot: Snapshot) -> Item:
    composed = snapshot.composed
    rule = _COMPOSED[key]
    reasons = p.protection_notes(snapshot.rulesets, snapshot.classic, frozenset(rule.aspects))
    if key == "merge.methods":
        methods = repository_methods(snapshot)
        composed = p.combine([composed, methods])
        reasons.extend(methods.reasons(*rule.aspects))
    elif not composed.available:
        return Item(key, UNAVAILABLE, expected, None, p.UNAVAILABLE_BOTH)
    actual = rule.actual(composed)
    detail = _unmet(key, expected, actual)
    if not reasons:
        if key == "branch.bypassActors" and not composed.present:
            return Item(key, MISMATCH, expected, actual, "既定のブランチにルールも従来の保護もなく、迂回できる者を定める保護がない")
        matched = rule.matches(expected, actual)
        return Item(key, MATCH if matched else MISMATCH, expected, actual, None if matched else detail)
    decided = rule.decided(expected, actual)
    if decided is None:
        return Item(key, UNRESOLVED, expected, None, joined(reasons))
    return Item(key, MATCH if decided else MISMATCH, expected, actual, _partial(reasons, *([detail] if detail else [])))


def _unmet(key: str, expected: object, actual: object) -> str | None:
    """必須のチェックで、必須になっていない名前を示す。"""
    missing = sorted(set(expected) - set(actual)) if key == "merge.requiredChecks" else []  # type: ignore[call-overload]
    return f"必須になっていない: {'、'.join(missing)}" if missing else None


# ---------------------------------------------------------------- 必須のチェックの報告


def _reported(key: str, names: Sequence[str], snapshot: Snapshot) -> Item:
    unknown = designation_reasons(snapshot.composed)
    if unknown:
        return Item(key, UNRESOLVED, names, None, f"提供元の指定を確かめられない（{joined(unknown)}）")
    required = designations(names, snapshot.composed)
    reports = judge(required, snapshot.evidence)
    if not reports.missing:
        return Item(key, MATCH, names, list(reports.reported), _partial(reports.reasons) if reports.reasons else None)
    reasons = list(reports.reasons)
    if reports.uncertain:
        reasons.append(f"報告の提供元を確かめられない: {'、'.join(reports.uncertain)}")
    missing = f"報告がない: {'、'.join(reports.missing)}"
    if reasons:
        return Item(key, UNRESOLVED, names, None, joined([missing, *reasons]))
    return Item(key, MISMATCH, names, list(reports.reported), missing)


# ---------------------------------------------------------------- 項目の一覧

_NOT_COMPARED = frozenset((
    "schemaVersion", "branch.prefixes", "branch.nameStyle", "worktree.use", "worktree.directory", "merge.defaultMethod",
    "verify.commands", "issue.language", "issue.needsInfoDays"))


def _item_keys() -> Iterable[str]:
    """設定の期待値を書くキーを、方針の規範の表の順に返す。"""
    for path in FIELDS:
        key = dotted(path)
        if path[0] == "automation" or key in _NOT_COMPARED:
            continue
        yield key
        if key == "merge.requiredChecks":
            yield REPORTED


ITEM_KEYS = tuple(_item_keys())


def _normalized(key: str, expected: object) -> object:
    return ordered_values(key, expected) if isinstance(expected, list) else expected


def _judge_for(key: str) -> Callable[[str, object, Snapshot], Item]:
    if key in _COMPOSED:
        return _composed_item
    if key.startswith(_LABEL_PREFIX):
        return _label
    special = {REPORTED: _reported, "files.required": _files}
    return special.get(key, _simple)  # type: ignore[return-value]


def expectations(policy: Mapping[str, object]) -> dict[str, object]:
    """方針から、項目ごとの期待値を取り出す。必須のチェックの名前が空なら、必須のチェックとその報告には期待値がない。"""
    found = {}
    for key in ITEM_KEYS:
        source = "merge.requiredChecks" if key == REPORTED else key
        value = lookup(policy, tuple(source.split(".")))
        if value is not None and not (source == "merge.requiredChecks" and not value):
            found[key] = _normalized(key, value)
    return found


def compare(expected: Mapping[str, object], snapshot: Snapshot) -> list[Item]:
    """規範が定めるすべての項目に、結果を1つずつ付ける。`expected` は `expectations` が作り、集合の値は並べてある。"""
    return [_judge_for(key)(key, expected[key], snapshot) if key in expected else Item(key, NOT_APPLICABLE)
            for key in ITEM_KEYS]


def counts(items: Iterable[Item]) -> dict[str, int]:
    results = [item.result for item in items]
    return {name: results.count(result) for name, result in (
        ("match", MATCH), ("mismatch", MISMATCH), ("unavailable", UNAVAILABLE), ("unresolved", UNRESOLVED),
        ("notApplicable", NOT_APPLICABLE))}
