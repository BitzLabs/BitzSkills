"""コマンド `start-check` の結果の組立てと、JSON とテキストの出力（規範 03 §1、§6、§7）。"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from bitz_github.gitoutput import Changes
from bitz_github.naming import Reason
from bitz_github.problem import BLOCKED, INVALID, READY, UNRESOLVED, Problem, status_of
from bitz_github.render import (
    SCHEMA_VERSION, Source, error_lines, errors_document, json_text, source_document, source_lines, visible_lines,
)
from bitz_github.startrules import CURRENT, WORKTREE, LocalBase, Verdict
from bitz_github.target import URL_NAMED, has_url_name

NOTICES = (
    "ほかの作業が同時に進んでいるかは確かめていない",
    "文書の番号（TASK、ADR など）がほかの作業と重ならないかは確かめていない",
)
_STATUS_TEXT = {
    READY: "始めてよい", BLOCKED: "始める前に直すことがある", UNRESOLVED: "確かめられないことがある",
    INVALID: "方針か対象に誤りがある",
}
_PLACE_TEXT = {CURRENT: "今の作業ツリー", WORKTREE: "別のワークツリー"}
_COUNT_TEXT = (("staged", "索引の変更"), ("unstaged", "作業ツリーの変更"), ("untracked", "追跡していないファイル"),
               ("unmerged", "競合"))


_NO_VERDICT = Verdict(None, (), None, (), ())


@dataclass(frozen=True)
class StartOutcome:
    """コマンド `start-check` の結果。確認の前か途中で終わったら、`verdict` を `None` とし、`problems` に理由を置く。"""

    name: str
    repository: str | None
    source: Source
    default_branch: str | None = None
    head: str | None = None
    use: str | None = None
    directory: str | None = None
    verdict: Verdict | None = None
    problems: Sequence[Problem] = ()

    @property
    def status(self) -> str:
        return status_of(self.problems) if self.verdict is None else self.verdict.status


def _changes_document(changes: Changes | None) -> dict[str, object] | None:
    if changes is None:
        return None
    return {**{name: getattr(changes, name) for name, _ in _COUNT_TEXT}, "inProgress": list(changes.in_progress)}


def _reasons_document(reasons: Sequence[Reason]) -> list[dict[str, str]]:
    return [{"code": reason.code, "message": reason.message} for reason in reasons]


def _base_document(base: LocalBase) -> dict[str, str | None]:
    return {"remote": URL_NAMED if has_url_name(base.remote) else base.remote, "commit": base.commit}


def _notices(verdict: Verdict) -> list[str]:
    """確かめていないこと。同時に進む作業と番号の重なりは、結果によらず示す。"""
    return [*NOTICES, *verdict.notices]


def as_document(outcome: StartOutcome) -> dict[str, object]:
    verdict = outcome.verdict or _NO_VERDICT
    return {
        "schemaVersion": SCHEMA_VERSION,
        "operation": "start-check",
        "status": outcome.status,
        "repository": outcome.repository,
        "source": source_document(outcome.source),
        "branch": outcome.name,
        "base": {"branch": outcome.default_branch, "commit": outcome.head,
                 "local": [_base_document(base) for base in verdict.bases]},
        "startIn": verdict.start_in,
        "worktree": {"use": outcome.use, "directory": outcome.directory},
        "changes": _changes_document(verdict.changes),
        "blocked": _reasons_document(verdict.blocked),
        "unresolved": _reasons_document(verdict.unresolved),
        "notices": _notices(verdict),
        "errors": errors_document(outcome.problems),
    }


def _reason_lines(title: str, reasons: Sequence[Reason]) -> list[str]:
    return [title, *(f"  {reason.code}: {reason.message}" for reason in reasons)] if reasons else []


def _changes_line(changes: Changes | None) -> str:
    if changes is None:
        return "コミットしていない変更: 確かめられない"
    if not changes.exist:
        return "コミットしていない変更: なし"
    parts = [f"{text} {getattr(changes, name)}" for name, text in _COUNT_TEXT]
    if changes.in_progress:
        parts.append(f"途中の操作 {'、'.join(changes.in_progress)}")
    return f"コミットしていない変更: {'、'.join(parts)}"


def _place_lines(outcome: StartOutcome, verdict: Verdict) -> list[str]:
    lines = [f"始める場所: {_PLACE_TEXT[verdict.start_in] if verdict.start_in else '決められない'}"]
    if verdict.start_in == WORKTREE:
        lines.append(f"ワークツリーの置き場所: {outcome.directory}（メインの作業ツリーのルートから）")
    return lines


def to_text(outcome: StartOutcome) -> str:
    verdict = outcome.verdict
    lines = [f"状態: {outcome.status}（{_STATUS_TEXT[outcome.status]}）", f"候補の名前: {outcome.name}"]
    if verdict is not None:
        lines += _place_lines(outcome, verdict)
    lines += [f"対象のリポジトリ: {outcome.repository or '決まっていない'}", *source_lines(outcome.source)]
    if verdict is not None:
        lines += [f"手元の起点: {base['remote']} {base['commit'] or 'なし'}" for base in map(_base_document, verdict.bases)]
        lines += [_changes_line(verdict.changes), *_reason_lines("始める前に直すこと:", verdict.blocked),
                  *_reason_lines("確かめられないこと:", verdict.unresolved)]
    lines += ["確かめていないこと:", *(f"  {notice}" for notice in _notices(verdict or _NO_VERDICT))]
    return visible_lines([*lines, *error_lines(outcome.problems)])


def render(outcome: StartOutcome, output_format: str) -> str:
    return json_text(as_document(outcome)) if output_format == "json" else to_text(outcome)
