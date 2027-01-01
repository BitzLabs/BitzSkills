"""統合の前の確認の判定（規範 04 §3、§6〜§8）と、すべての節のまとめ。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from bitz_github.closing import closed_issues
from bitz_github.findings import Findings, Reason, listed, ordered_reasons
from bitz_github.mergechecks import OPTIONAL_CHECKS, ChecksResult, judge_checks
from bitz_github.mergereviews import ReviewsResult, judge_reviews, with_latest_comments
from bitz_github.policy import POLICY_PATH, lookup
from bitz_github.problem import BLOCKED, READY, UNRESOLVED
from bitz_github.protection import (
    ALL_ASPECTS, BYPASS, CLASSIC, MERGE_METHODS, METHODS, RULESETS, STRICT, UNAVAILABLE_BOTH,
    Protection, combine, protection_notes,
)
from bitz_github.pulls import Commit, PullRequest, file_names
from bitz_github.reading import NOT_READ, Listing, Reading

_UNREAD = Listing(reason=NOT_READ.reason)
# `mergeable_state` の値（規範 04 §3.1）。どちらにもない値は、分からないものとする
_PASSING, _STOPPING = ("clean", "unstable", "has_hooks"), ("blocked", "behind")
_KNOWN_STATES = (*_PASSING, *_STOPPING, "dirty", "draft")
_HANDLED_RULES = frozenset(
    ("deletion", "non_fast_forward", "pull_request", "required_status_checks", "required_linear_history"))
_UNHANDLED_CLASSIC = frozenset(("required_signatures", "required_conversation_resolution", "lock_branch", "restrictions"))
_SENSITIVE_DIRECTORIES = (".github/workflows/", ".github/actions/")
_SENSITIVE_FILES = (POLICY_PATH, "CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")


@dataclass(frozen=True)
class MergeQuestion:
    """確かめること: PR の番号、対象のリポジトリ、既定のブランチとその先頭、期待するコミット、方針。"""

    number: int
    repository: str
    default_branch: str
    base_commit: str
    expect_head: str | None
    policy: Mapping[str, object]

    def value(self, *path: str) -> object | None:
        return lookup(self.policy, path)


@dataclass(frozen=True)
class MergeState:
    """読み取った状態。読めなかったものは、理由を持つ `Reading` か `Listing` とする。"""

    pull: PullRequest
    last_pull: Reading = NOT_READ  # 終わりに読んだ `PullRequest`
    last_base: Reading = NOT_READ  # 終わりに読んだ、既定のブランチの先頭
    behind: Reading = NOT_READ
    commits: Listing = _UNREAD  # `Commit`
    files: Listing = _UNREAD  # ファイルごとの、今の名前と変える前の名前
    reviews: Listing = _UNREAD  # `Review`
    permissions: Mapping[str, Reading] = field(default_factory=dict)
    runs: Listing = _UNREAD
    statuses: Listing = _UNREAD
    rulesets: Protection = combine([])
    classic: Protection = combine([])
    methods: Protection = combine([])  # リポジトリの設定が許す統合の方法

    @property
    def protection(self) -> Protection:
        return combine([self.rulesets, self.classic])


@dataclass(frozen=True)
class MethodsResult:
    """使える方法。確かめられなければ `available` を `None` とする。"""

    available: tuple[str, ...] | None = None
    recommended: str | None = None


@dataclass(frozen=True)
class MergeVerdict:
    pull: PullRequest
    behind: Reading  # 既定のブランチの今の先頭からの遅れ
    fork: bool
    methods: MethodsResult
    checks: ChecksResult
    reviews: ReviewsResult
    closes: tuple[str, ...]
    sensitive_files: tuple[str, ...]
    blocked: tuple[Reason, ...]
    unresolved: tuple[Reason, ...]
    approvals: tuple[Reason, ...]

    @property
    def status(self) -> str:
        """止める理由は、確かめられない理由より優先する。どちらもなければ、条件を満たす。"""
        if self.blocked:
            return BLOCKED
        return UNRESOLVED if self.unresolved else READY


# ---------------------------------------------------------------- PR の状態（§3）


def _judge_state(question: MergeQuestion, state: MergeState) -> Findings:
    found = Findings()
    pull = state.pull
    last = state.last_pull.value if isinstance(state.last_pull.value, PullRequest) else None
    label = None if last is None else last.mergeable_state
    if pull.state != "open":
        found.block("PR-NOT-OPEN", "PR が開いていない")
    if pull.draft or label == "draft":
        found.block("PR-DRAFT", "PR が下書きである")
    if pull.base != question.default_branch:
        found.block("PR-BASE", f"統合先 `{pull.base}` が、既定のブランチ `{question.default_branch}` でない")
    if question.expect_head not in (None, pull.head):
        found.block("HEAD-CHANGED", f"先頭のコミット {pull.head} が、期待するコミット {question.expect_head} と違う。承認を取り直す必要がある")
    _judge_mergeable(found, last)
    _judge_behind(found, question, state)
    _judge_changes(found, question, state, last)
    return found


def _judge_mergeable(found: Findings, last: PullRequest | None) -> None:
    mergeable, label = (None, None) if last is None else (last.mergeable, last.mergeable_state)
    if mergeable is False or label == "dirty":
        found.block("CONFLICT", "PR に競合がある")
    if mergeable is None:
        found.doubt("MERGEABLE-UNRESOLVED", "競合の有無が分からない（GitHub が計算を終えていない場合がある）")
    elif label not in _KNOWN_STATES:
        found.doubt("MERGEABLE-UNRESOLVED", "GitHub が統合を止めているかが分からない")


def _judge_behind(found: Findings, question: MergeQuestion, state: MergeState) -> None:
    protection = state.protection
    needed = question.value("merge", "requireUpToDate") is True or protection.strict
    behind = state.behind
    if behind.reason is not None:
        if needed or protection.reasons(STRICT):
            found.doubt("BASE-UNRESOLVED", f"既定のブランチからの遅れを確かめられない: {behind.reason}")
    elif needed and behind.value:
        found.block("BEHIND", f"既定のブランチの今の先頭より{behind.value}コミット遅れている")


def _judge_changes(found: Findings, question: MergeQuestion, state: MergeState, last: PullRequest | None) -> None:
    """読み取りの始めと終わりを比べる。"""
    changed, first = [], state.pull
    if last is None:
        found.doubt("STATE-CHANGED", f"終わりの状態を読めない: {state.last_pull.reason}")
    else:
        pairs = (("先頭のコミット", first.head, last.head), ("統合先", first.base, last.base), ("状態", first.state, last.state),
                 ("下書きかどうか", first.draft, last.draft))
        changed += [name for name, before, after in pairs if before != after]
    if state.last_base.reason is not None:
        found.doubt("STATE-CHANGED", f"終わりの既定のブランチの先頭を読めない: {state.last_base.reason}")
    elif state.last_base.value != question.base_commit:
        changed.append("既定のブランチの先頭")
    if changed:
        found.doubt("STATE-CHANGED", f"確かめている間に変わった: {'、'.join(changed)}。確認をやり直す必要がある")


# ---------------------------------------------------------------- 統合の方法（§6）


@dataclass
class _Method:
    """方法ごとに、読めた制約と、まだ判断できない条件を分ける。"""

    allowed: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)

    def setting(self, method: str, source: str, part: Protection) -> None:
        if method not in part.methods:
            linear = method == "merge" and "required_linear_history" in part.names
            self.excluded.append(source + ("の線形履歴必須" if linear else ""))
        elif any(MERGE_METHODS in gap.aspects and gap.method in (None, method) for gap in part.gaps):
            self.pending.append(f"{source}の線形履歴の要否" if source == CLASSIC and method == "merge" else f"{source}の制限")
        elif part.available:
            absent = source in (RULESETS, CLASSIC) and not part.present
            self.allowed.append(f"{source}なし" if absent else source)

    def explain(self) -> str:
        groups = (("除外", self.excluded), ("許可", self.allowed), ("次に確認", self.pending))
        return "、".join(f"{label}（{'、'.join(items)}）" for label, items in groups if items)


def _method_limits(question: MergeQuestion, state: MergeState) -> dict[str, _Method]:
    limits = {name: _Method() for name in METHODS}
    listed_methods: Sequence[str] | None = question.value("merge", "methods")  # type: ignore[assignment]
    for name, limit in limits.items():
        if listed_methods is not None:
            (limit.allowed if name in listed_methods else limit.excluded).append("方針")
        limit.setting(name, "リポジトリの設定", state.methods)
        limit.setting(name, RULESETS, state.rulesets)
        limit.setting(name, CLASSIC, state.classic)
    commits: Sequence[Commit] = state.commits.items
    merged = any(commit.parents >= 2 for commit in commits)
    for name in ("squash", "rebase"):
        if merged:
            limits[name].excluded.append("PR にマージコミットあり")
        elif state.commits.reason is not None:
            limits[name].pending.append("PR のマージコミットの有無")
        else:
            limits[name].allowed.append("PR にマージコミットなし")
    return limits


def _judge_methods(question: MergeQuestion, state: MergeState) -> tuple[Findings, MethodsResult]:
    found = Findings()
    limits = _method_limits(question, state)
    last = state.last_pull.value
    rebaseable = last.rebaseable if isinstance(last, PullRequest) else None
    if rebaseable is False:
        limits["rebase"].excluded.append("PR の rebaseable が偽")
    elif rebaseable is None:
        limits["rebase"].pending.append("PR の rebaseable")
    else:
        limits["rebase"].allowed.append("PR の rebaseable が真")

    usable = {name for name, limit in limits.items() if not limit.excluded}
    if not usable:
        found.block("METHOD-NONE", "使える統合の方法が1つもない")
    else:
        for reason in combine([state.protection, state.methods]).reasons(MERGE_METHODS):
            found.doubt("METHOD-UNRESOLVED", f"許された統合の方法: {reason}")
        if "rebase" in usable and rebaseable is None:
            found.doubt("METHOD-UNRESOLVED", "rebase できるかが分からない（GitHub が計算を終えていない場合がある）")
    # 設定の一部が欠ければ候補全体を保留する。コミット一覧の不足は merge を妨げない。
    uncertain = bool(found.unresolved) or any(limits[name].pending for name in usable)
    if state.commits.reason is not None:
        found.doubt("COMMITS-UNRESOLVED", f"コミットの一覧: {state.commits.reason}")
    if not usable or uncertain:
        reasons = found.blocked or found.unresolved
        details = "。".join(f"{name}: {limit.explain()}" for name, limit in limits.items())
        scope = "統合候補は未確定。許可は確認できた範囲に限る。" if usable else ""
        reasons[0] = Reason(reasons[0].code, f"{reasons[0].message}。{scope}{details}")
        return found, MethodsResult(None if usable else ())
    return found, _recommended(found, question.value("merge", "defaultMethod"), usable)


def _recommended(found: Findings, default: object, usable: set[str]) -> MethodsResult:
    available = tuple(method for method in METHODS if method in usable)
    if default in usable:
        return MethodsResult(available, str(default))
    if len(available) == 1:
        return MethodsResult(available, available[0])
    reason = "決まっていない" if default is None else f"使えない（`{default}`）"
    found.ask("METHOD-UNDECIDED", f"使える方法が{'、'.join(available)}で、方針の既定の方法が{reason}")
    return MethodsResult(available)


# ---------------------------------------------------------------- Issue、ファイル、PR の出所（§7）


def is_fork(question: MergeQuestion, pull: PullRequest) -> bool:
    return pull.head_repository is None or pull.head_repository.lower() != question.repository.lower()


def _closes(question: MergeQuestion, state: MergeState) -> tuple[str, ...]:
    """題名と本文は、確かめている間に書き換えられることがあるので、始めと終わりの両方を調べる。"""
    pulls = [pull for pull in (state.pull, state.last_pull.value) if isinstance(pull, PullRequest)]
    texts = [text for pull in pulls for text in (pull.title, pull.body)]
    return tuple(closed_issues([*texts, *(commit.message for commit in state.commits.items)], question.repository))


def _sensitive_files(question: MergeQuestion, state: MergeState) -> tuple[str, ...]:
    commands: Sequence[Sequence[str]] = question.value("verify", "commands") or ()  # type: ignore[assignment]
    exact = {*_SENSITIVE_FILES, *(argument.removeprefix("./") for command in commands for argument in command)}
    return tuple(sorted(name for name in file_names(state.files.items)
                        if name in exact or name.startswith(_SENSITIVE_DIRECTORIES)))


def _judge_content(question: MergeQuestion, state: MergeState, closes: Sequence[str], files: Sequence[str]) -> Findings:
    found = Findings()
    closing = question.value("automation", "closeIssue")
    if closes and closing == "deny":
        found.block("CLOSES-DENIED", f"統合すると Issue か PR が閉じるが、方針が禁じている: {listed(closes)}")
    if closes and closing == "ask":
        found.ask("CLOSES", f"統合すると Issue か PR が閉じる: {listed(closes)}")
    if files:
        found.ask("SENSITIVE-FILES", f"影響の大きいファイルを変える: {listed(files)}")
    if is_fork(question, state.pull):
        found.ask("FORK", f"先頭のブランチが対象のリポジトリにない（{state.pull.head_repository or '消えたリポジトリ'}）")
    if state.files.reason is not None:
        found.doubt("FILES-UNRESOLVED", f"変えたファイルの一覧: {state.files.reason}")
    return found


# ---------------------------------------------------------------- 保護と方針（§8）


def _judge_policy(question: MergeQuestion) -> Findings:
    found = Findings()
    merging = question.value("automation", "merge")
    if merging == "deny":
        found.block("POLICY-DENIED", "方針（`automation.merge`）が、統合を禁じている")
    if merging == "ask":
        found.ask("POLICY-ASK", "方針（`automation.merge`）が、人の承認を求めている")
    return found


def _judge_protection(state: MergeState) -> Findings:
    found = Findings()
    protection = state.protection
    lacking = [text for text, given in (("PR", protection.pull_request), ("必須のチェック", bool(protection.checks))) if not given]
    if not protection.available:
        found.ask("PROTECTION", UNAVAILABLE_BOTH)
    elif lacking:
        found.ask("PROTECTION", f"GitHub の保護が、{'と'.join(lacking)}を求めていると確かめられない")
    conditions = (state.rulesets.names - _HANDLED_RULES) | (state.classic.names & _UNHANDLED_CLASSIC) | protection.conditions
    if conditions:
        message = f"この確認が扱わない条件が有効である: {'、'.join(f'`{name}`' for name in sorted(conditions))}"
        if "pull_request.require_extra_approval_for_unattributed_changes" in conditions:
            message += "。帰属不明の変更があるか、ある場合は追加承認を得ているかを人が確認する"
        found.ask("UNHANDLED-RULES", message)
    for reason in protection_notes(state.rulesets, state.classic, ALL_ASPECTS - {BYPASS}):
        found.doubt("PROTECTION-UNRESOLVED", reason)
    return found


# ---------------------------------------------------------------- まとめ


def _has(reasons: Sequence[Reason], code: str) -> bool:
    return any(reason.code == code for reason in reasons)


def judge_merge(question: MergeQuestion, state: MergeState) -> MergeVerdict:
    """すべての節の結果をまとめる。どれかで理由が見つかっても、残りを続ける。"""
    names: Sequence[str] = question.value("merge", "requiredChecks") or ()  # type: ignore[assignment]
    count: int = question.value("merge", "requiredApprovals") or 0  # type: ignore[assignment]
    checks_found, checks = judge_checks(names, state.protection, state.runs, state.statuses)
    last = state.last_pull.value if isinstance(state.last_pull.value, PullRequest) else None
    reviewed = with_latest_comments(state.pull, last)
    reviews_found, reviews = judge_reviews(reviewed, count, state.protection, state.reviews, state.permissions)
    methods_found, methods = _judge_methods(question, state)
    closes, files = _closes(question, state), _sensitive_files(question, state)
    whole = Findings()
    for part in (_judge_state(question, state), checks_found, reviews_found, methods_found,
                 _judge_content(question, state, closes, files), _judge_policy(question), _judge_protection(state)):
        whole.include(part)
    if last is not None and last.mergeable_state == "unstable" and not _has(checks_found.approvals, OPTIONAL_CHECKS):
        whole.ask("GITHUB-UNSTABLE", "GitHub が、合格でないか終わっていないチェックがあると示すが、当たるものが見つからない")
    if last is not None and last.mergeable_state in _STOPPING and not whole.blocked:
        whole.doubt("GITHUB-BLOCKED", f"GitHub が統合を止めている（`{last.mergeable_state}`）が、止めている条件を確かめられない")
    return MergeVerdict(state.pull, state.behind, is_fork(question, state.pull), methods, checks, reviews, closes, files,
                        ordered_reasons(whole.blocked), ordered_reasons(whole.unresolved), ordered_reasons(whole.approvals))
