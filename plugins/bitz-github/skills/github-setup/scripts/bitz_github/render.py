"""コマンド `policy` の結果の組立てと、JSON とテキストの出力（規範 §5.1、§5.3）。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import json
import unicodedata

from bitz_github.policy import POLICY_PATH, policy_lines
from bitz_github.problem import Problem, ordered, status_of

SCHEMA_VERSION = "1.0"
_STATUS_TEXT = {"valid": "正しい方針を読めた", "invalid": "誤りがある", "unresolved": "確かめられない"}
_SOURCE_TEXT = {"default-branch": "既定のブランチの版", "draft": "草案"}
# 端末の表示を変えうる文字の一般カテゴリー: 制御文字、書式の文字（双方向の制御文字を含む）、行と段落の区切り
_INVISIBLE = ("Cc", "Cf", "Zl", "Zp")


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
    """制御文字と書式の文字を、`\\x1b` や `\\u202e` のような表記に替える。表示の乗っ取りと見せかけを防ぐ。"""
    return "".join(_escaped(c) if unicodedata.category(c) in _INVISIBLE else c for c in text)


def _escaped(character: str) -> str:
    code = ord(character)
    if code <= 0xFF:
        return f"\\x{code:02x}"
    return f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{code:08x}"


def _json_escaped(text: str) -> str:
    """`visible` と同じ文字と、UTF-8 で書けないサロゲート（`Cs`）を、JSON のエスケープにする。JSON の値は変わらない。"""
    return "".join(
        _json_escape(c) if c != "\n" and unicodedata.category(c) in (*_INVISIBLE, "Cs") else c for c in text)


def _json_escape(character: str) -> str:
    """BMP の外の文字は、JSON の規則に従ってサロゲートの組にする。"""
    digits = character.encode("utf-16-be", "surrogatepass").hex()
    return "".join(f"\\u{digits[start:start + 4]}" for start in range(0, len(digits), 4))


def source_document(source: Source) -> dict[str, object]:
    return {"kind": source.kind, "path": source.path, "branch": source.branch, "commit": source.commit}


def errors_document(problems: Sequence[Problem]) -> list[dict[str, object]]:
    return [{"code": p.code, "key": p.key, "message": p.message} for p in ordered(problems)]


def json_text(document: Mapping[str, object]) -> str:
    return _json_escaped(json.dumps(document, ensure_ascii=False, indent=2)) + "\n"


def visible_lines(lines: Sequence[str]) -> str:
    return "".join(f"{visible(line)}\n" for line in lines)


def as_document(outcome: Outcome) -> dict[str, object]:
    return {
        "schemaVersion": SCHEMA_VERSION,
        "operation": "policy",
        "status": outcome.status,
        "repository": outcome.repository,
        "source": source_document(outcome.source),
        "policy": outcome.policy,
        "errors": errors_document(outcome.problems),
    }


def to_json(outcome: Outcome) -> str:
    return json_text(as_document(outcome))


def source_lines(source: Source) -> list[str]:
    lines = [f"方針の出所: {_SOURCE_TEXT[source.kind]}（{source.path}）"]
    if source.branch is not None:
        lines.append(f"既定のブランチ: {source.branch}")
    if source.commit is not None:
        lines.append(f"読んだコミット: {source.commit}")
    return lines


def error_lines(problems: Sequence[Problem]) -> list[str]:
    if not problems:
        return []
    return ["誤り:", *(f"  {p.code}{f' {p.key}' if p.key is not None else ''}: {p.message}" for p in ordered(problems))]


def to_text(outcome: Outcome) -> str:
    lines = [
        f"状態: {outcome.status}（{_STATUS_TEXT[outcome.status]}）",
        f"対象のリポジトリ: {outcome.repository or '決まっていない'}",
        *source_lines(outcome.source),
    ]
    if outcome.policy is not None:
        lines.append("方針:")
        lines += [f"  {key} = {json.dumps(value, ensure_ascii=False)}" for key, value in policy_lines(outcome.policy)]
    return visible_lines([*lines, *error_lines(outcome.problems)])


def render(outcome: Outcome, output_format: str) -> str:
    return to_json(outcome) if output_format == "json" else to_text(outcome)


def usage_error(reasons: Sequence[str], usage: str) -> str:
    """引数の誤りの、標準エラー出力の文。"""
    return "".join(f"エラー: {visible(reason)}\n" for reason in reasons) + f"{usage}\n"
