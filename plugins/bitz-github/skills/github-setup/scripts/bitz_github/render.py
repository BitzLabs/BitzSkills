"""コマンド `policy` の結果の組立てと、JSON とテキストの出力（規範 §5.1、§5.3）。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import json
import re
import unicodedata

from bitz_github.policy import POLICY_PATH, policy_lines
from bitz_github.problem import Problem, ordered, status_of

SCHEMA_VERSION = "1.0"
_STATUS_TEXT = {"valid": "正しい方針を読めた", "invalid": "誤りがある", "unresolved": "確かめられない"}
_SOURCE_TEXT = {"default-branch": "既定のブランチの版", "draft": "草案"}
# JSON のエスケープが必須でない制御文字と、UTF-8 で書けないサロゲート
_UNESCAPED = re.compile("[\x7f-\x9f\ud800-\udfff]")


@dataclass(frozen=True)
class Source:
    """方針の出所。分からない値は `None` とする。"""

    kind: str
    path: str
    branch: str | None = None
    commit: str | None = None


DEFAULT_BRANCH_SOURCE = Source("default-branch", POLICY_PATH)


@dataclass(frozen=True)
class Outcome:
    """コマンド `policy` の結果。誤りがあれば、`policy` を `None` とする。"""

    repository: str | None
    source: Source
    policy: Mapping[str, object] | None = None
    problems: Sequence[Problem] = ()

    @property
    def status(self) -> str:
        return status_of(self.problems)


def visible(text: str) -> str:
    """制御文字を `\\x1b` のような表記に替える。端末が制御列として解釈するのを防ぐ。"""
    return "".join(f"\\x{ord(c):02x}" if unicodedata.category(c) == "Cc" else c for c in text)


def as_document(outcome: Outcome) -> dict[str, object]:
    source = outcome.source
    return {
        "schemaVersion": SCHEMA_VERSION,
        "operation": "policy",
        "status": outcome.status,
        "repository": outcome.repository,
        "source": {"kind": source.kind, "path": source.path, "branch": source.branch, "commit": source.commit},
        "policy": outcome.policy,
        "errors": [{"code": p.code, "key": p.key, "message": p.message} for p in ordered(outcome.problems)],
    }


def to_json(outcome: Outcome) -> str:
    text = json.dumps(as_document(outcome), ensure_ascii=False, indent=2)
    return _UNESCAPED.sub(lambda match: f"\\u{ord(match.group()):04x}", text) + "\n"


def to_text(outcome: Outcome) -> str:
    source = outcome.source
    lines = [
        f"状態: {outcome.status}（{_STATUS_TEXT[outcome.status]}）",
        f"対象のリポジトリ: {outcome.repository or '決まっていない'}",
        f"方針の出所: {_SOURCE_TEXT[source.kind]}（{source.path}）",
    ]
    if source.branch is not None:
        lines.append(f"既定のブランチ: {source.branch}")
    if source.commit is not None:
        lines.append(f"読んだコミット: {source.commit}")
    if outcome.policy is not None:
        lines.append("方針:")
        lines += [f"  {key} = {json.dumps(value, ensure_ascii=False)}" for key, value in policy_lines(outcome.policy)]
    if outcome.problems:
        lines.append("誤り:")
        lines += [f"  {p.code}{f' {p.key}' if p.key is not None else ''}: {p.message}"
                  for p in ordered(outcome.problems)]
    return "".join(f"{visible(line)}\n" for line in lines)


def render(outcome: Outcome, output_format: str) -> str:
    return to_json(outcome) if output_format == "json" else to_text(outcome)


def usage_error(reasons: Sequence[str], usage: str) -> str:
    """引数の誤りの、標準エラー出力の文。"""
    return "".join(f"エラー: {visible(reason)}\n" for reason in reasons) + f"{usage}\n"
