"""片付けの前の確認の判定（規範 05 §3〜§5）。読み取った状態を値で受け取り、理由と、人の確認の要否を返す。"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from bitz_github.evidence import Evidence
from bitz_github.findings import Findings, Reason, listed, ordered_reasons
from bitz_github.gitoutput import Changes, changes_text
from bitz_github.problem import SAFE, UNRESOLVED, UNSAFE
from bitz_github.reading import NOT_READ, Reading

SHOWN = 10  # 示すコミットと、無視されるファイルの数


@dataclass(frozen=True)
class CleanupQuestion:
    """確かめること: 対象のブランチとその先頭、対象のリポジトリ、既定のブランチと起点。"""

    name: str
    tip: str
    repository: str
    default_branch: str
    base: str


@dataclass(frozen=True)
class UsedWorktree:
    """対象のブランチを使うワークツリーの状態。読めなかったものは、理由を持つ `Reading` とする。"""

    path: str | None
    main: bool = False
    current: bool = False
    locked: bool | None = False
    changes: Reading = NOT_READ  # `Changes`
    hidden: Reading = NOT_READ  # 変更を見ない指定のあるファイルの件数
    ignored: Reading = NOT_READ  # 無視されるファイルとディレクトリのパスの並び
    submodules: Reading = NOT_READ  # 取り出したサブモジュールの件数。メインの作業ツリーでは調べず、0とする

    @property
    def shown(self) -> str:
        return f"{'メインの作業ツリー' if self.main else 'ワークツリー'} `{self.path or '場所が分からない'}`"


@dataclass(frozen=True)
class CleanupState:
    """読み取った状態。"""

    evidence: Evidence = Evidence()
    unmerged: Reading | None = None  # 起点にないコミットの ID の並び。証拠がどちらもない場合だけ読む
    worktrees: Sequence[UsedWorktree] = ()
    places: Sequence[str] = ()  # すべてのワークツリーの場所
    doubts: Sequence[str] = ()  # 使うワークツリーを確かめられない理由
    last_tip: Reading = NOT_READ
    last_base: Reading = NOT_READ


@dataclass(frozen=True)
class CleanupVerdict:
    evidence: Evidence
    unmerged: tuple[str, ...] | None
    worktrees: tuple[UsedWorktree, ...]
    unsafe: tuple[Reason, ...]
    unresolved: tuple[Reason, ...]
    confirmations: tuple[Reason, ...]

    @property
    def status(self) -> str:
        """失う作業がある理由は、確かめられない理由より優先する。どちらもなければ、消しても失う変更がない。"""
        if self.unsafe:
            return UNSAFE
        return UNRESOLVED if self.unresolved else SAFE


# ---------------------------------------------------------------- 統合の証拠（§3）


def _judge_evidence(found: Findings, evidence: Evidence, unmerged: Reading | None) -> tuple[str, ...] | None:
    """証拠の理由を加え、起点にないコミットを返す。"""
    if evidence.merged:
        if not evidence.pulls.value:
            why = "ない" if evidence.pulls.reason is None else f"確かめられない（{evidence.pulls.reason}）"
            found.ask("NO-PULL-REQUEST", f"履歴だけが統合の証拠で、統合済みの PR が{why}。まだコミットのない、作ったばかりのブランチと見分けられない")
        return None
    if not evidence.absent:
        for name, reading in (("履歴", evidence.ancestor), ("統合済みの PR", evidence.pulls)):
            if reading.reason is not None:
                found.doubt("EVIDENCE-UNRESOLVED", f"統合の証拠（{name}）を確かめられない: {reading.reason}")
        return None
    commits = None if unmerged is None or unmerged.reason is not None else tuple(unmerged.value)  # type: ignore[arg-type]
    lacking = "起点の履歴にないコミットの一覧は読めない" if commits is None else (
        f"起点の履歴にないコミットが{len(commits)}件ある: {listed(commits, SHOWN)}")
    found.block("NOT-MERGED", f"統合の証拠がない。{lacking}")
    return commits


# ---------------------------------------------------------------- 使うワークツリー（§4）


def _inside(path: str, places: Iterable[str]) -> list[str]:
    """`path` の中にある、ほかのワークツリーの場所。"""
    start = f"{path.rstrip('/')}/"
    return sorted({place for place in places if place != path and place.startswith(start)})


def _judge_worktree(found: Findings, worktree: UsedWorktree, places: Sequence[str]) -> None:
    shown = worktree.shown
    for reading in (worktree.changes, worktree.hidden, worktree.ignored, worktree.submodules):
        if reading.reason is not None:
            found.doubt("WORKTREE-UNRESOLVED", f"{shown}: {reading.reason}")
    changes = worktree.changes.value
    if isinstance(changes, Changes) and changes.exist:
        found.block("CHANGES", f"{shown} に、コミットしていない変更か途中の操作がある: {changes_text(changes)}")
    if worktree.locked:
        found.block("WORKTREE-LOCKED", f"{shown} がロックされている")
    if worktree.hidden.value:
        found.doubt("HIDDEN-FILES", f"{shown} に、変更を見ない指定（`assume-unchanged`、`skip-worktree`）のあるファイルが"
                                    f"{worktree.hidden.value}件あり、変更の有無を確かめられない")
    if not worktree.main:
        _judge_removal(found, worktree, places)


def _judge_removal(found: Findings, worktree: UsedWorktree, places: Sequence[str]) -> None:
    """ワークツリーを消すと、一緒に失われるもの。メインの作業ツリーは消せないので、調べない。"""
    shown = worktree.shown
    inner = _inside(worktree.path, places) if worktree.path else []
    if inner:
        found.block("WORKTREE-NESTED", f"{shown} の中に、ほかのワークツリーがある: {listed(inner)}")
    ignored: Sequence[str] = worktree.ignored.value or ()  # type: ignore[assignment]
    if ignored:
        found.ask("IGNORED-FILES", f"{shown} を消すと、Git が無視するファイルかディレクトリ{len(ignored)}件が失われる: "
                                   f"{listed([f'`{name}`' for name in ignored], SHOWN)}")
    if worktree.submodules.value:
        found.ask("SUBMODULES", f"{shown} に、取り出したサブモジュールが{worktree.submodules.value}件ある。"
                                "中のコミットが送られているかは調べていない")


# ---------------------------------------------------------------- そのほかの条件（§5）と、まとめ


def _judge_state(found: Findings, question: CleanupQuestion, state: CleanupState) -> None:
    if question.name.casefold() == question.default_branch.casefold():
        found.block("BRANCH-DEFAULT", f"既定のブランチ `{question.default_branch}` である")
    changed = []
    for name, first, last in (("対象のブランチの先頭", question.tip, state.last_tip), ("起点", question.base, state.last_base)):
        if last.reason is not None:
            found.doubt("STATE-CHANGED", f"終わりの{name}を読めない: {last.reason}")
        elif last.value != first:
            changed.append(name)
    if changed:
        found.doubt("STATE-CHANGED", f"確かめている間に変わった: {'、'.join(changed)}。確認をやり直す必要がある")


def judge_cleanup(question: CleanupQuestion, state: CleanupState) -> CleanupVerdict:
    """すべての確認の結果をまとめる。どれかで理由が見つかっても、残りを続ける。"""
    found = Findings()
    _judge_state(found, question, state)
    unmerged = _judge_evidence(found, state.evidence, state.unmerged)
    for reason in state.doubts:
        found.doubt("WORKTREE-UNRESOLVED", f"対象のブランチを使うワークツリーを確かめられない: {reason}")
    worktrees = tuple(sorted(state.worktrees, key=lambda worktree: worktree.path or ""))
    for worktree in worktrees:
        _judge_worktree(found, worktree, state.places)
    return CleanupVerdict(state.evidence, unmerged, worktrees, ordered_reasons(found.blocked),
                          ordered_reasons(found.unresolved), ordered_reasons(found.approvals))
