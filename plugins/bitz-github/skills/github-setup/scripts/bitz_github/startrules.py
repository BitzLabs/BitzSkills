"""作業を始める前の確認の判定（規範 03 §1、§4、§5）。読み取った状態を値で受け取り、理由と始める場所を返す。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from bitz_github.gitoutput import Changes
from bitz_github.naming import NameRules, Reason, clash_reasons, is_invalid, rule_reasons
from bitz_github.problem import BLOCKED, READY, UNRESOLVED
from bitz_github.reading import NOT_READ, Listing, Reading
from bitz_github.target import URL_NAMED, Remote, has_url_name, repository_of_url

CURRENT, WORKTREE = "current", "worktree"
ALWAYS, NEVER = "always", "never"


@dataclass(frozen=True)
class Placement:
    """ワークツリーの置き場所の状態。

    `obstacle` の値は、ワークツリーを置けない理由になる場所の説明で、なければ `None` とする。`ignored` の値は、
    Git の管理から除外されているかどうか。
    """

    obstacle: Reading = NOT_READ
    ignored: Reading = NOT_READ


@dataclass(frozen=True)
class LocalState:
    """手元の Git の状態。読めなかったものは、理由を持つ `Reading` とする。"""

    valid_name: Reading = NOT_READ  # bool
    branches: Reading = NOT_READ  # 手元のブランチの名前の並び
    remotes: Reading = NOT_READ  # `Remote` の並び
    tracked: Reading = NOT_READ  # リモートの名前から、手元の起点のコミットへの対応
    changes: Reading = NOT_READ  # `Changes`
    placement: Placement | None = None  # 確かめる必要がなければ `None`


@dataclass(frozen=True)
class Question:
    """確かめること: 候補の名前、対象のリポジトリ、既定のブランチとその先頭、方針の規則。"""

    name: str
    repository: str
    default_branch: str
    head: str
    rules: NameRules
    use: str
    directory: str


@dataclass(frozen=True)
class LocalBase:
    """対象のリポジトリを指すリモートと、その手元の起点。なければ `commit` を `None` とする。"""

    remote: str
    commit: str | None


@dataclass(frozen=True)
class Verdict:
    start_in: str | None
    bases: tuple[LocalBase, ...]
    changes: Changes | None
    blocked: tuple[Reason, ...]
    unresolved: tuple[Reason, ...]

    @property
    def status(self) -> str:
        """始められない理由は、確かめられない理由より優先する。どちらもなければ、始めてよい。"""
        if self.blocked:
            return BLOCKED
        return UNRESOLVED if self.unresolved else READY


Found = tuple[list[Reason], list[Reason]]  # 始められない理由と、確かめられない理由


# ---------------------------------------------------------------- 名前


def _names(question: Question, github: Listing, state: LocalState) -> Found:
    valid = state.valid_name
    blocked = rule_reasons(question.name, valid.value, question.default_branch, question.rules)
    unresolved = [] if valid.reason is None else [
        Reason("NAME-UNRESOLVED", f"Git のブランチの名前として正しいかを確かめられない: {valid.reason}")]
    if is_invalid(question.name, valid.value):
        return blocked, unresolved
    places = (("手元", state.branches.value or (), state.branches.reason), ("GitHub", github.items, github.reason))
    for place, branches, reason in places:
        clashes = clash_reasons(question.name, question.default_branch, place, branches)  # type: ignore[arg-type]
        blocked += clashes
        if reason is not None and not clashes:
            unresolved.append(Reason("NAME-UNRESOLVED", f"{place}のブランチとの衝突を確かめられない: {reason}"))
    return blocked, unresolved


# ---------------------------------------------------------------- 起点


def target_remotes(remotes: Sequence[Remote], repository: str) -> list[str]:
    """対象のリポジトリを指すリモートの名前を、名前の順に返す。大文字と小文字の違いは区別しない。"""
    return sorted(remote.name for remote in remotes
                  if remote.url is not None and (repository_of_url(remote.url) or "").lower() == repository.lower())


def _fetch_text(names: Sequence[str]) -> str:
    """取得が要るリモートを示す。URL の形の名前は、認証情報を含みうるので示さない。"""
    return "、".join(f"{URL_NAMED}からの取得" if has_url_name(name) else f"`git fetch {name}`" for name in names)


def _bases(question: Question, state: LocalState) -> tuple[tuple[LocalBase, ...], Found]:
    def unresolved(reason: str | None) -> Found:
        return [], [Reason("BASE-UNRESOLVED", f"手元の起点を確かめられない: {reason}")]

    if state.remotes.reason is not None:
        return (), unresolved(state.remotes.reason)
    remotes: Sequence[Remote] = state.remotes.value  # type: ignore[assignment]
    names = target_remotes(remotes, question.repository)
    if not names:
        if any(remote.url is None for remote in remotes):
            return (), unresolved("取得用の URL を得られないリモートがある")
        return (), ([Reason("BASE-MISSING", f"{question.repository} を指すリモートがない。起点は {question.head} で、"
                                            "リモートを加えて取得する必要がある")], [])
    if state.tracked.reason is not None:
        return (), unresolved(state.tracked.reason)
    tracked: Mapping[str, str] = state.tracked.value  # type: ignore[assignment]
    bases = tuple(LocalBase(name, tracked.get(name)) for name in names)
    commits = [base.commit for base in bases if base.commit is not None]
    if question.head in commits:
        return bases, ([], [])
    branch, fetch = question.default_branch, _fetch_text(names)
    if not commits:
        return bases, ([Reason("BASE-MISSING", f"既定のブランチ `{branch}` の手元の起点がない。起点は {question.head} で、"
                                               f"{fetch} が要る")], [])
    return bases, ([Reason("BASE-OUTDATED", f"既定のブランチ `{branch}` の手元の起点（{'、'.join(sorted(set(commits)))}）が、"
                                            f"今の起点（{question.head}）と違う。{fetch} が要る")], [])


# ---------------------------------------------------------------- 始める場所


def start_place(use: str, changes: Reading) -> str | None:
    """始める場所を返す。変更の有無を読めなければ、いつもワークツリーを使う場合を除いて、決めない。"""
    if use == ALWAYS:
        return WORKTREE
    if changes.reason is not None:
        return None
    return WORKTREE if changes.value.exist else CURRENT  # type: ignore[attr-defined]


def needs_placement(use: str, place: str | None) -> bool:
    """置き場所を確かめる必要があるかを返す。"""
    return place == WORKTREE and use != NEVER


def _placement(directory: str, placement: Placement) -> Found:
    blocked = []
    if placement.obstacle.value is not None:
        blocked.append(Reason("WORKTREE-DIRECTORY", f"置き場所 `{directory}` にワークツリーを置けない: {placement.obstacle.value}"))
    if placement.ignored.value is False:
        blocked.append(Reason("WORKTREE-NOT-IGNORED", f"置き場所 `{directory}` が Git の管理から除外されていない"))
    reasons = dict.fromkeys(part.reason for part in (placement.obstacle, placement.ignored) if part.reason is not None)
    return blocked, [Reason("WORKTREE-UNRESOLVED", f"置き場所 `{directory}` を確かめられない: {reason}") for reason in reasons]


def _start(question: Question, state: LocalState) -> tuple[str | None, Found]:
    place = start_place(question.use, state.changes)
    blocked, unresolved = [], []
    if state.changes.reason is not None:
        unresolved.append(Reason("CHANGES-UNRESOLVED", f"コミットしていない変更の有無を確かめられない: {state.changes.reason}"))
    if needs_placement(question.use, place):
        found = _placement(question.directory, state.placement or Placement())
        blocked, unresolved = found[0], unresolved + found[1]
    elif place == WORKTREE:
        blocked.append(Reason("WORKTREE-NOT-ALLOWED", "コミットしていない変更があり、方針（`worktree.use`）はワークツリーを使わない。"
                                                      "先に今の変更を片付ける必要がある"))
    return place, (blocked, unresolved)


def _ordered(*parts: Sequence[Reason]) -> tuple[Reason, ...]:
    return tuple(sorted({reason for part in parts for reason in part}, key=lambda reason: (reason.code, reason.message)))


def judge(question: Question, github: Listing, state: LocalState) -> Verdict:
    """すべての確認の結果をまとめる。どれかで理由が見つかっても、残りを続ける。"""
    names = _names(question, github, state)
    bases, base = _bases(question, state)
    place, start = _start(question, state)
    changes = state.changes.value if state.changes.reason is None else None
    return Verdict(place, bases, changes, _ordered(names[0], base[0], start[0]),  # type: ignore[arg-type]
                   _ordered(names[1], base[1], start[1]))
