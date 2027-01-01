"""ルールセットと従来のブランチ保護の読み取りと合成（規範 02 §3.2〜§3.5）。

どちらの仕組みも、制限の集まり `Protection` に直す。制限は足されるだけなので、読めた制限は、読めない部分が何であっても
成り立つ。読めない部分は、影響する項目を付けた `Gap` として残し、比べる側が、読めた制限だけで決まるかを判断する。
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace

from bitz_github.api import RawReply, split_reply
from bitz_github.reading import (
    NOT_READ, UNAVAILABLE_REASON, FieldSpec, Listing, Reading, is_unavailable, message_of, read_field, read_object,
)

METHODS = ("merge", "squash", "rebase")
# 読めない部分が影響する側面。`names` は、方針にない設定として示す、ルールと保護の名前
PULL_REQUEST, APPROVALS, CHECKS, STRICT = "pull_request", "approvals", "checks", "strict"
FORCE_PUSH, DELETION, MERGE_METHODS, BYPASS, NAMES = "force_push", "deletion", "methods", "bypass", "names"
# `check` の項目にはなく、統合の前の確認（規範 04 §8）だけが使う側面。`ALL_ASPECTS` は、仕組みの全体を読めない場合に使う
CONDITIONS = "conditions"
ALL_ASPECTS = frozenset(
    (PULL_REQUEST, APPROVALS, CHECKS, STRICT, FORCE_PUSH, DELETION, MERGE_METHODS, BYPASS, NAMES, CONDITIONS))

RULESETS, CLASSIC = "ルールセット", "従来のブランチ保護"
_NOT_PROTECTED = "Branch not protected"
_ADMIN_ROLE = "RepositoryRole:5"

Check = tuple[str, int | None]


@dataclass(frozen=True)
class Gap:
    """読めない部分。`aspects` は、影響する側面。"""

    reason: str
    aspects: frozenset[str] = ALL_ASPECTS
    method: str | None = None  # リポジトリの設定で、個別に読めなかった方法


@dataclass(frozen=True)
class Protection:
    """1つの仕組みか、その一部が課す制限。既定の値は、制限も保護もないことを表す。"""

    present: bool = False
    pull_request: bool = False
    approvals: int = 0
    checks: frozenset[Check] = frozenset()
    strict: bool = False
    force_push_blocked: bool = False
    deletion_blocked: bool = False
    methods: frozenset[str] = frozenset(METHODS)
    bypass: frozenset[str] = frozenset()
    names: frozenset[str] = frozenset()
    conditions: frozenset[str] = frozenset()  # レビューの細かい条件のうち、有効で、ほかの項目に現れないもの
    gaps: tuple[Gap, ...] = ()
    available: bool = True

    def reasons(self, *aspects: str) -> list[str]:
        """`aspects` のどれかに影響する、読めない理由を、重複を除いて返す。"""
        return list(dict.fromkeys(gap.reason for gap in self.gaps if gap.aspects.intersection(aspects)))


UNAVAILABLE = Protection(available=False)


def combine(parts: Sequence[Protection]) -> Protection:
    """制限を足し合わせる。利用不可の部分は、制限のないものとして足される。"""
    return Protection(
        present=any(part.present for part in parts),
        pull_request=any(part.pull_request for part in parts),
        approvals=max((part.approvals for part in parts), default=0),
        checks=frozenset().union(*(part.checks for part in parts)),
        strict=any(part.strict for part in parts),
        force_push_blocked=any(part.force_push_blocked for part in parts),
        deletion_blocked=any(part.deletion_blocked for part in parts),
        methods=frozenset(METHODS).intersection(*(part.methods for part in parts)),
        bypass=frozenset().union(*(part.bypass for part in parts)),
        names=frozenset().union(*(part.names for part in parts)),
        conditions=frozenset().union(*(part.conditions for part in parts)),
        gaps=tuple(gap for part in parts for gap in part.gaps),
        available=any(part.available for part in parts),
    )


def _confirmed(part: Protection) -> str:
    """読めた範囲の制約だけを示す。チェック名など応答中の文字列は使わない。"""
    if not part.available:
        return "利用不可"
    if not part.present:
        return "" if part.gaps else "保護なし"
    facts = (
        (part.pull_request, "PR 必須"),
        (part.approvals > 0, f"承認 {part.approvals}件以上"),
        (bool(part.checks), f"必須のチェック {len(part.checks)}件"),
        (part.strict, "最新化必須"),
        (part.force_push_blocked, "強制プッシュ禁止"),
        (part.deletion_blocked, "削除禁止"),
        (part.methods != frozenset(METHODS), "統合方法に制限あり"),
    )
    return "、".join(text for confirmed, text in facts if confirmed) or "保護あり"


def protection_notes(rules: Protection, old: Protection, aspects: frozenset[str]) -> list[str]:
    """検査に関係する不足理由を返し、確認できた事実を一度だけ添える。"""
    reasons = []
    confirmed = []
    for source, part in ((RULESETS, rules), (CLASSIC, old)):
        gaps = part.reasons(*aspects)
        if gaps and part.present:
            gaps[0] = f"{gaps[0]}（一部を取得できない）"
        reasons.extend(gaps)
        if facts := _confirmed(part):
            confirmed.append(f"{source}: {facts}")
    if reasons and confirmed:
        reasons[0] += "。確認済み: " + "。".join(confirmed)
    return reasons


def _mechanism(parts: Sequence[Protection]) -> Protection:
    """1つの仕組みにまとめる。部分がなければ、制限のない仕組みとする。"""
    return combine([Protection(), *parts])


def _gap(source: str, reason: str, *aspects: str) -> Protection:
    return Protection(gaps=(Gap(f"{source}: {reason}", frozenset(aspects) or ALL_ASPECTS),))


class _Fields:
    """応答のオブジェクトから値を読み、読めなかった項目を、影響する側面の付いた `Gap` として集める。"""

    def __init__(self, source: str, fields: object):
        self._source = source
        self._fields = fields if isinstance(fields, dict) else {}
        self.gaps: list[Protection] = []

    def child(self, name: str) -> _Fields:
        """中のオブジェクト `name` を読む。読めなかった部分は、同じ一覧に集める。"""
        child = _Fields(self._source, self._fields.get(name))
        child.gaps = self.gaps
        return child

    def items(self) -> list[tuple[str, object]]:
        return list(self._fields.items())

    def has(self, name: str) -> bool:
        return self._fields.get(name) is not None

    def read(self, spec: FieldSpec, default: object, *aspects: str) -> object:
        reading = read_field(self._fields, spec)
        if reading.reason is None:
            return reading.value
        self.gap(reading.reason, *aspects)
        return default

    def gap(self, reason: str, *aspects: str) -> None:
        self.gaps.append(_gap(self._source, reason, *aspects))

    def elements(self, name: str, parse: Callable[[object], object | None], *aspects: str) -> list:
        """配列 `name` の要素を読む。形の違う要素があれば、残りを読んだうえで読めない部分とする。"""
        values = self.read(FieldSpec((name,), list), [], *aspects)
        parsed = [parse(value) for value in values]  # type: ignore[union-attr]
        if None in parsed:
            self.gap(f"応答の `{name}` に形の違う要素がある", *aspects)
        return [value for value in parsed if value is not None]


def _app_check(name_key: str, app_key: str) -> Callable[[object], Check | None]:
    """必須のチェックの要素を、名前と提供元のアプリの指定に直す。値がないか負の数なら、指定がないとする。"""

    def parse(element: object) -> Check | None:
        if not isinstance(element, dict) or not isinstance(element.get(name_key), str):
            return None
        app = element.get(app_key)
        if app is not None and type(app) is not int:
            return None
        return element[name_key], app if app is not None and app >= 0 else None

    return parse


# ---------------------------------------------------------------- ルールセット


# ルール `pull_request` の指定のうち、条件として示さないもの。値を別に読むか、統合を止める条件でないものである
_KNOWN_PARAMETERS = frozenset((
    "required_approving_review_count", "dismiss_stale_reviews_on_push", "allowed_merge_methods", "dismissal_restriction"))


def _is_effective(value: object) -> bool:
    """指定が有効かを返す。有効でないと分かる値（偽、`null`、0、空、`enabled` が偽）のほかは、知らない形でも有効とする。"""
    if isinstance(value, dict) and value.get("enabled") is False:
        return False
    return bool(value)


def _rule_conditions(fields: _Fields) -> frozenset[str]:
    """有効な指定の名前を返す。"""
    return frozenset(f"pull_request.{name}" for name, value in fields.items()
                     if name not in _KNOWN_PARAMETERS and _is_effective(value))


def _pull_request_rule(fields: _Fields) -> Protection:
    approvals = fields.read(FieldSpec(("required_approving_review_count",), int), 0, APPROVALS)
    methods = frozenset(METHODS)
    if fields.has("allowed_merge_methods"):
        methods = methods.intersection(fields.elements("allowed_merge_methods", _text, MERGE_METHODS))
        if any(gap.reasons(MERGE_METHODS) for gap in fields.gaps):
            methods = frozenset(METHODS)  # 読めない要素が許す方法を、除いたことにしない
    return Protection(pull_request=True, approvals=approvals, methods=methods,  # type: ignore[arg-type]
                      conditions=_rule_conditions(fields))


def _required_checks(checks: Sequence[Check], strict: object) -> Protection:
    """必須のチェックの制限。最新の取り込みは、同じルールか保護に必須のチェックが1つ以上あるときだけ効く。"""
    return Protection(checks=frozenset(checks), strict=strict is True and bool(checks))


def _checks_rule(fields: _Fields) -> Protection:
    checks = fields.elements("required_status_checks", _app_check("context", "integration_id"), CHECKS, STRICT)
    strict = fields.read(FieldSpec(("strict_required_status_checks_policy",), bool), False, STRICT)
    return _required_checks(checks, strict)


def _merge_queue_rule(fields: _Fields) -> Protection:
    method = fields.read(FieldSpec(("merge_method",), str), "", MERGE_METHODS)
    name = str(method).lower()
    if name in METHODS:
        return Protection(methods=frozenset((name,)))
    if name:
        fields.gap("応答の `merge_method` が知らない値である", MERGE_METHODS)
    return Protection()


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


_NOT_MERGE_COMMIT = frozenset(METHODS) - {"merge"}
# 規範 §3.3〜§3.5 で使うルールの種類と、その読み取り。ほかの種類は、名前だけを残す
_RULE_READERS: Mapping[str, Callable[[_Fields], Protection]] = {
    "pull_request": _pull_request_rule,
    "required_status_checks": _checks_rule,
    "non_fast_forward": lambda _: Protection(force_push_blocked=True),
    "deletion": lambda _: Protection(deletion_blocked=True),
    "required_linear_history": lambda _: Protection(methods=_NOT_MERGE_COMMIT),
    "merge_queue": _merge_queue_rule,
}


def _rule(rule: Mapping[str, object]) -> Protection:
    kind = str(rule["type"])
    fields = _Fields(f"{RULESETS}の `{kind}`" if kind in _RULE_READERS else RULESETS, rule.get("parameters"))
    reader = _RULE_READERS.get(kind)
    part = reader(fields) if reader is not None else Protection()
    return combine([replace(part, present=True, names=frozenset((kind,))), *fields.gaps])


def parse_rule(element: object) -> dict[str, object] | None:
    """ルールの一覧の要素。種類が分からなければ `None` とする。"""
    return element if isinstance(element, dict) and isinstance(element.get("type"), str) else None


def ruleset_ids(rules: Listing) -> list[int]:
    """ルールに現れたルールセットの番号を、重複を除いて返す。"""
    return sorted({rule["ruleset_id"] for rule in rules.items if type(rule.get("ruleset_id")) is int})


def rulesets(rules: Listing, bypass: Mapping[int, Reading]) -> Protection:
    """ルールの一覧と、ルールセットごとの迂回できる者から、ルールセットの仕組みを作る。"""
    if rules.unavailable:
        return UNAVAILABLE
    parts = [_rule(rule) for rule in rules.items]
    if rules.reason is not None:
        parts.append(_gap(RULESETS, rules.reason))
    if any(type(rule.get("ruleset_id")) is not int for rule in rules.items):
        parts.append(_gap(RULESETS, "ルールに `ruleset_id` がない", BYPASS))
    for identifier in ruleset_ids(rules):
        reading = bypass.get(identifier, NOT_READ)
        if isinstance(reading.value, Protection):
            parts.append(reading.value)
        else:
            parts.append(_gap(RULESETS, f"{identifier} の迂回できる者: {reading.reason}", BYPASS))
    return _mechanism(parts)


_NUMBERED_ACTORS = ("RepositoryRole", "Team", "Integration", "User")
_PLAIN_ACTORS = ("OrganizationAdmin", "DeployKey")


def _actor(element: object) -> str | None:
    """迂回できる者を、方針の表記にする。表記にできない種類は、種類のまま返す。"""
    kind = element.get("actor_type") if isinstance(element, dict) else None
    if not isinstance(element, dict) or not isinstance(kind, str):
        return None
    return _numbered(kind)(element, "actor_id") if kind in _NUMBERED_ACTORS else kind


def _numbered(kind: str) -> Callable[..., str | None]:
    def parse(element: object, key: str = "id") -> str | None:
        number = element.get(key) if isinstance(element, dict) else None
        return f"{kind}:{number}" if type(number) is int and number > 0 else None

    return parse


def ruleset_bypass(raw: RawReply) -> Reading:
    """ルールセットの応答から、迂回できる者を読む。管理の権限がなければ、GitHub は `bypass_actors` を省く。"""
    body, reason = read_object(raw, protection=True)
    if reason is not None:
        return Reading(reason=reason)
    fields = _Fields(RULESETS, body)
    actors = fields.elements("bypass_actors", _actor, BYPASS)
    return Reading(combine([Protection(bypass=frozenset(actors)), *fields.gaps]))


# ---------------------------------------------------------------- 従来のブランチ保護


def _enabled(name: str) -> FieldSpec:
    return FieldSpec((name, "enabled"), bool)


def _review_conditions(reviews: _Fields) -> frozenset[str]:
    """CODEOWNERS と最後のプッシュの承認の条件。後者は、応答にないことがあり、ないなら求めていない。"""
    names = ["require_code_owner_reviews"]
    if reviews.has("require_last_push_approval"):
        names.append("require_last_push_approval")
    return frozenset(name for name in names if reviews.read(FieldSpec((name,), bool), False, CONDITIONS))


def _reviews(fields: _Fields) -> Protection:
    if not fields.has("required_pull_request_reviews"):
        return Protection()
    reviews = fields.child("required_pull_request_reviews")
    approvals = reviews.read(FieldSpec(("required_approving_review_count",), int), 0, APPROVALS)
    actors: list[str] = []
    if reviews.has("bypass_pull_request_allowances"):
        allowances = reviews.child("bypass_pull_request_allowances")
        for member, kind in (("users", "User"), ("teams", "Team"), ("apps", "Integration")):
            actors += allowances.elements(member, _numbered(kind), BYPASS)
    return Protection(pull_request=True, approvals=approvals, bypass=frozenset(actors),  # type: ignore[arg-type]
                      names=frozenset(("required_pull_request_reviews",)), conditions=_review_conditions(reviews))


def _classic_checks(fields: _Fields) -> Protection:
    if not fields.has("required_status_checks"):
        return Protection()
    required = fields.child("required_status_checks")
    checks = required.elements("checks", _app_check("context", "app_id"), CHECKS, STRICT)
    # `contexts` は、提供元の指定のない古い形の名前の一覧である
    contexts = required.elements("contexts", _text, CHECKS, STRICT) if required.has("contexts") else []
    strict = required.read(FieldSpec(("strict",), bool), False, STRICT)
    part = _required_checks([*checks, *((name, None) for name in contexts)], strict)
    return replace(part, names=frozenset(("required_status_checks",)))


# 有効か無効かだけの保護: 名前、保護がかかる値、影響する側面、かかったときの制限
_CLASSIC_FLAGS: tuple[tuple[str, bool, str, Protection], ...] = (
    ("allow_force_pushes", False, FORCE_PUSH, Protection(force_push_blocked=True)),
    ("allow_deletions", False, DELETION, Protection(deletion_blocked=True)),
    ("required_linear_history", True, MERGE_METHODS, Protection(methods=_NOT_MERGE_COMMIT)),
    ("enforce_admins", True, BYPASS, Protection()),
    ("enforce_admins", False, BYPASS, Protection(bypass=frozenset((_ADMIN_ROLE,)))),
    ("required_signatures", True, NAMES, Protection()),
    ("required_conversation_resolution", True, NAMES, Protection()),
    ("lock_branch", True, NAMES, Protection()),
    ("block_creations", True, NAMES, Protection()),
)


def _classic_flags(fields: _Fields) -> list[Protection]:
    parts = []
    for name, effective, aspect, part in _CLASSIC_FLAGS:
        if fields.read(_enabled(name), None, aspect, NAMES) is not effective:
            continue
        # 管理者への適用が無効なことは、迂回できる者にだけ現れ、保護の名前には数えない
        named = frozenset() if part.bypass else frozenset((name,))
        parts.append(replace(part, names=named))
    return parts


def classic(raw: RawReply) -> Protection:
    """従来のブランチ保護の応答から、仕組みを作る。保護がない応答は、文面が等しい404だけとする。"""
    reply = split_reply(raw)
    if isinstance(reply, str):
        return _gap(CLASSIC, reply)
    if is_unavailable(reply):
        return UNAVAILABLE
    if reply.status == 404 and message_of(reply) == _NOT_PROTECTED:
        return Protection()
    body, reason = read_object(raw, protection=True)
    if reason is not None:
        return _gap(CLASSIC, reason)
    fields = _Fields(CLASSIC, body)
    parts = [Protection(present=True), _reviews(fields), _classic_checks(fields), *_classic_flags(fields)]
    if fields.has("restrictions"):
        parts.append(Protection(names=frozenset(("restrictions",))))
    return _mechanism([*parts, *fields.gaps])


UNAVAILABLE_BOTH = f"{RULESETS}と{CLASSIC}の両方を、{UNAVAILABLE_REASON}"
