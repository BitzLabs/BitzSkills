"""コマンド `cleanup-check` の結果の組立てと、JSON とテキストの出力（規範 05 §1、§6、§7）。

変更されたファイルと追跡していないファイルは、件数だけを示す。削除のコマンドは組み立てない。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from bitz_github.cleanuprules import SHOWN, CleanupVerdict, UsedWorktree
from bitz_github.findings import Reason
from bitz_github.gitoutput import Changes, changes_document, changes_text
from bitz_github.problem import INVALID, SAFE, UNRESOLVED, UNSAFE, Problem, status_of
from bitz_github.reading import Reading
from bitz_github.render import (
    SCHEMA_VERSION, Source, error_lines, errors_document, json_text, source_document, source_lines, visible_lines,
)

NOTICES = (
    "ブランチとワークツリーを誰が作ったかは確かめていない",
    "リモートのブランチの有無は確かめていない",
    "stash にある変更は確かめていない",
    "ブランチに入れなかったコミット（切り離した HEAD で作り、履歴の記録だけに残るもの）は確かめていない",
)
_STATUS_TEXT = {
    SAFE: "統合済みで、消して失う変更は見つからない", UNSAFE: "失う作業があるか、消してはならない",
    UNRESOLVED: "確かめられないことがある", INVALID: "方針、対象、ブランチの名前に誤りがある",
}
_UNKNOWN = "確かめられない"


@dataclass(frozen=True)
class CleanupOutcome:
    """コマンド `cleanup-check` の結果。確認の前か途中で終わったら、`verdict` を `None` とし、`problems` に理由を置く。"""

    name: str
    repository: str | None
    source: Source
    tip: str | None = None  # 始めに読んだ、対象のブランチの先頭
    verdict: CleanupVerdict | None = None
    problems: Sequence[Problem] = ()

    @property
    def status(self) -> str:
        return status_of(self.problems) if self.verdict is None else self.verdict.status


def _reasons(reasons: Sequence[Reason]) -> list[dict[str, str]]:
    return [{"code": reason.code, "message": reason.message} for reason in reasons]


def _changes(reading: Reading) -> Changes | None:
    return reading.value if isinstance(reading.value, Changes) else None


def _count(reading: Reading) -> int | None:
    return None if reading.reason is not None else len(reading.value)  # type: ignore[arg-type]


def _worktree_document(worktree: UsedWorktree) -> dict[str, object]:
    return {"path": worktree.path, "main": worktree.main, "current": worktree.current, "locked": worktree.locked,
            "changes": changes_document(_changes(worktree.changes)), "ignored": _count(worktree.ignored)}


def _verdict_document(verdict: CleanupVerdict | None) -> dict[str, object]:
    if verdict is None:
        return {"confirmation": {"required": None, "reasons": []}, "evidence": {"ancestor": None, "pullRequests": None},
                "unmerged": None, "worktrees": [], "unsafe": [], "unresolved": []}
    pulls, commits = verdict.evidence.pulls, verdict.unmerged
    return {
        "confirmation": {"required": bool(verdict.confirmations), "reasons": _reasons(verdict.confirmations)},
        "evidence": {"ancestor": verdict.evidence.ancestor.value,
                     "pullRequests": None if pulls.reason is not None else list(pulls.value)},  # type: ignore[call-overload]
        "unmerged": None if commits is None else {"count": len(commits), "commits": list(commits[:SHOWN])},
        "worktrees": [_worktree_document(worktree) for worktree in verdict.worktrees],
        "unsafe": _reasons(verdict.unsafe),
        "unresolved": _reasons(verdict.unresolved),
    }


def as_document(outcome: CleanupOutcome) -> dict[str, object]:
    source = outcome.source
    return {
        "schemaVersion": SCHEMA_VERSION,
        "operation": "cleanup-check",
        "status": outcome.status,
        "repository": outcome.repository,
        "source": source_document(source),
        "branch": {"name": outcome.name, "commit": outcome.tip},
        "base": {"branch": source.branch, "commit": source.commit},
        **_verdict_document(outcome.verdict),
        "notices": list(NOTICES),
        "errors": errors_document(outcome.problems),
    }


def _confirmation_line(verdict: CleanupVerdict | None) -> str:
    if verdict is None:
        return "人の確認: 要るかを確かめられない"
    return "人の確認: 要る。確認なしに消さない" if verdict.confirmations else "人の確認: この確認では、要る理由がない"


def _evidence_line(verdict: CleanupVerdict) -> str:
    ancestor, pulls = verdict.evidence.ancestor, verdict.evidence.pulls
    history = _UNKNOWN if ancestor.reason is not None else "ある" if ancestor.value else "ない"
    numbers = _UNKNOWN if pulls.reason is not None else "、".join(map(str, pulls.value)) or "ない"  # type: ignore[call-overload]
    return f"統合の証拠: 履歴 {history}、統合済みの PR {numbers}"


def _section(title: str, reasons: Sequence[Reason]) -> list[str]:
    return [title, *(f"  {reason.code}: {reason.message}" for reason in reasons)] if reasons else []


def _worktree_line(worktree: UsedWorktree) -> str:
    changes, ignored = _changes(worktree.changes), _count(worktree.ignored)
    parts = [*(["確認を実行した場所"] if worktree.current else []), *(["ロックされている"] if worktree.locked else []),
             f"コミットしていない変更: {_UNKNOWN if changes is None else changes_text(changes)}",
             f"無視されるファイル: {_UNKNOWN if ignored is None else f'{ignored}件'}"]
    return f"  {worktree.shown}（{'、'.join(parts)}）"


def _verdict_lines(verdict: CleanupVerdict) -> list[str]:
    return [
        *_section("失う作業か、消してはならない理由:", verdict.unsafe), *_section("確かめられないこと:", verdict.unresolved),
        *_section("人の確認が要る理由:", verdict.confirmations),
        "対象のブランチを使うワークツリー:", *([_worktree_line(worktree) for worktree in verdict.worktrees] or ["  見つからない"]),
    ]


def to_text(outcome: CleanupOutcome) -> str:
    verdict = outcome.verdict
    lines = [f"状態: {outcome.status}（{_STATUS_TEXT[outcome.status]}）", _confirmation_line(verdict),
             f"ブランチ: {outcome.name}（先頭のコミット: {outcome.tip or _UNKNOWN}）"]
    if verdict is not None:
        lines += [_evidence_line(verdict), *_verdict_lines(verdict)]
    lines += ["確かめていないこと:", *(f"  {notice}" for notice in NOTICES)]
    lines += [f"対象のリポジトリ: {outcome.repository or '決まっていない'}", *source_lines(outcome.source)]
    return visible_lines([*lines, *error_lines(outcome.problems)])


def render(outcome: CleanupOutcome, output_format: str) -> str:
    return json_text(as_document(outcome)) if output_format == "json" else to_text(outcome)
