"""コマンド `merge-check` の結果の組立てと、JSON とテキストの出力（規範 04 §1、§9、§10）。

PR の題名、本文、コミットメッセージ、レビューの本文は示さない。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from bitz_github.findings import Reason
from bitz_github.mergechecks import NamedStates
from bitz_github.mergerules import MergeVerdict
from bitz_github.problem import BLOCKED, INVALID, READY, UNRESOLVED, Problem, status_of
from bitz_github.render import (
    SCHEMA_VERSION, Source, error_lines, errors_document, json_text, source_document, source_lines, visible_lines,
)

_SHOWN_FILES = 50
_NOTICES = (
    "画面で結び付けた Issue が閉じるかは確かめていない",
    "これから作られるかもしれない、必須でないチェックは確かめていない",
    "検証コマンドの引数に書かれたファイルだけを調べ、そのファイルが呼ぶ先は確かめていない",
)
_STATUS_TEXT = {
    READY: "統合の条件を満たす", BLOCKED: "満たさない条件がある", UNRESOLVED: "確かめられない条件がある",
    INVALID: "方針、対象、PR の番号に誤りがある",
}


@dataclass(frozen=True)
class MergeOutcome:
    """コマンド `merge-check` の結果。PR を読む前か途中で終わったら、`verdict` を `None` とし、`problems` に理由を置く。"""

    number: int
    repository: str | None
    source: Source
    verdict: MergeVerdict | None = None
    problems: Sequence[Problem] = ()

    @property
    def status(self) -> str:
        return status_of(self.problems) if self.verdict is None else self.verdict.status


def _reasons(reasons: Sequence[Reason]) -> list[dict[str, str]]:
    return [{"code": reason.code, "message": reason.message} for reason in reasons]


def _states(entries: Sequence[NamedStates]) -> list[dict[str, object]]:
    return [{"name": entry.name, "states": list(entry.states)} for entry in entries]


def _notices(verdict: MergeVerdict | None) -> list[str]:
    comments = None if verdict is None else verdict.reviews.comments
    counted = "件数は確かめられない" if comments is None else f"{comments}件"
    notices = [f"解決していないレビューの指摘の有無は確かめていない（レビューのコメント: {counted}）", *_NOTICES]
    hidden = 0 if verdict is None else len(verdict.sensitive_files) - _SHOWN_FILES
    return notices if hidden <= 0 else [*notices, f"影響の大きいファイルが、示したもののほかに{hidden}件ある"]


def _pull_document(outcome: MergeOutcome) -> dict[str, object]:
    verdict = outcome.verdict
    if verdict is None:
        return {"number": outcome.number, "head": None, "base": None, "baseCommit": outcome.source.commit, "behindBy": None,
                "fork": None}
    return {"number": outcome.number, "head": verdict.pull.head, "base": verdict.pull.base,
            "baseCommit": outcome.source.commit, "behindBy": verdict.behind.value, "fork": verdict.fork}


def _verdict_document(verdict: MergeVerdict | None) -> dict[str, object]:
    if verdict is None:
        return {"approval": {"required": None, "reasons": []}, "methods": {"available": None, "recommended": None},
                "checks": {"required": [], "other": []},
                "reviews": {"requiredApprovals": None, "validApprovals": None, "comments": None},
                "closes": [], "sensitiveFiles": [], "blocked": [], "unresolved": []}
    methods, reviews = verdict.methods, verdict.reviews
    return {
        "approval": {"required": bool(verdict.approvals), "reasons": _reasons(verdict.approvals)},
        "methods": {"available": None if methods.available is None else list(methods.available),
                    "recommended": methods.recommended},
        "checks": {"required": _states(verdict.checks.required), "other": _states(verdict.checks.other)},
        "reviews": {"requiredApprovals": reviews.required, "validApprovals": reviews.valid, "comments": reviews.comments},
        "closes": list(verdict.closes),
        "sensitiveFiles": list(verdict.sensitive_files[:_SHOWN_FILES]),
        "blocked": _reasons(verdict.blocked),
        "unresolved": _reasons(verdict.unresolved),
    }


def as_document(outcome: MergeOutcome) -> dict[str, object]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "operation": "merge-check",
        "status": outcome.status,
        "repository": outcome.repository,
        "source": source_document(outcome.source),
        "pullRequest": _pull_document(outcome),
        **_verdict_document(outcome.verdict),
        "notices": _notices(outcome.verdict),
        "errors": errors_document(outcome.problems),
    }


def _section(title: str, reasons: Sequence[Reason]) -> list[str]:
    return [title, *(f"  {reason.code}: {reason.message}" for reason in reasons)] if reasons else []


def _approval_line(verdict: MergeVerdict | None) -> str:
    if verdict is None:
        return "人の承認: 要るかを確かめられない"
    return "人の承認: 要る。承認なしに統合しない" if verdict.approvals else "人の承認: この確認では、要る理由がない"


def _verdict_lines(verdict: MergeVerdict) -> list[str]:
    available, recommended = verdict.methods.available, verdict.methods.recommended
    shown = "確かめられない" if available is None else "、".join(available) or "なし"
    behind = verdict.behind
    late = f"{behind.value}コミット" if behind.reason is None else f"確かめられない（{behind.reason}）"
    return [
        *_section("満たさない条件:", verdict.blocked), *_section("確かめられない条件:", verdict.unresolved),
        *_section("人の承認が要る理由:", verdict.approvals),
        f"既定のブランチからの遅れ: {late}",
        f"使える統合の方法: {shown}（すすめる方法: {recommended or 'なし'}）",
        f"閉じる Issue と PR: {'、'.join(verdict.closes) or 'なし'}",
    ]


def to_text(outcome: MergeOutcome) -> str:
    verdict = outcome.verdict
    lines = [f"状態: {outcome.status}（{_STATUS_TEXT[outcome.status]}）", _approval_line(verdict),
             f"PR: {outcome.number}（先頭のコミット: {'確かめられない' if verdict is None else verdict.pull.head}）"]
    if verdict is not None:
        lines += _verdict_lines(verdict)
    lines += ["確かめていないこと:", *(f"  {notice}" for notice in _notices(verdict))]
    lines += [f"対象のリポジトリ: {outcome.repository or '決まっていない'}", *source_lines(outcome.source)]
    return visible_lines([*lines, *error_lines(outcome.problems)])


def render(outcome: MergeOutcome, output_format: str) -> str:
    return json_text(as_document(outcome)) if output_format == "json" else to_text(outcome)
