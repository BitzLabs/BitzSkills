"""作業ブランチの候補の名前の規則と、今あるブランチとの衝突の判定（規範 03 §3）。"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import re

_KEBAB = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SHOWN = 5  # 1つの理由に示すブランチの名前の数


@dataclass(frozen=True)
class Reason:
    """`blocked` か `unresolved` の理由の1件。"""

    code: str
    message: str


@dataclass(frozen=True)
class NameRules:
    """方針の名前の規則。`prefixes` が `None` なら、種類を制限しない。"""

    prefixes: Sequence[str] | None = None
    style: str = "any"


def _matched_prefix(name: str, prefixes: Sequence[str]) -> str | None:
    """合った種類のうち、最も長いものを返す。"""
    return max((prefix for prefix in prefixes if name.startswith(prefix)), key=len, default=None)


def _rest(name: str, prefix: str | None) -> str:
    """種類の後ろの部分。種類が決まらなければ、最初の `/` の後ろ（なければ全体）とする。"""
    if prefix is not None:
        return name[len(prefix):]
    return name.partition("/")[2] if "/" in name else name


def is_invalid(name: str, valid: object) -> bool:
    """名前として使えないかを返す。`HEAD` は、Git の検査では正しい名前になるが、ブランチには使えない。"""
    return valid is False or name == "HEAD"


def rule_reasons(name: str, valid: object, default: str, rules: NameRules) -> list[Reason]:
    """名前だけで決まる理由。`valid` は、Git のブランチの名前として正しいかで、確かめられなければ `None` とする。"""
    reasons = []
    if is_invalid(name, valid):
        reasons.append(Reason("NAME-INVALID", "Git のブランチの名前として使えない"))
    if name.casefold() == default.casefold():
        reasons.append(Reason("NAME-DEFAULT", f"既定のブランチ `{default}` と同じ名前である"))
    prefix = _matched_prefix(name, rules.prefixes or ())
    rest = _rest(name, prefix)
    if rules.prefixes is not None and (prefix is None or not rest):
        allowed = "、".join(f"`{value}`" for value in rules.prefixes)
        reasons.append(Reason("NAME-PREFIX", f"方針の `branch.prefixes`（{allowed}）のどれかで始まり、後ろに内容が続く名前でない"))
    if rules.style == "kebab" and not _KEBAB.fullmatch(rest):
        reasons.append(Reason("NAME-STYLE", "種類の後ろが、英小文字と数字をハイフンでつないだ形でない（方針の `branch.nameStyle`）"))
    return reasons


def _listed(names: Iterable[str]) -> str:
    ordered = sorted(names)
    shown = "、".join(f"`{name}`" for name in ordered[:_SHOWN])
    return shown if len(ordered) <= _SHOWN else f"{shown}、ほか{len(ordered) - _SHOWN}件"


def clash_reasons(name: str, default: str, place: str, branches: Iterable[str]) -> list[Reason]:
    """`place`（手元か GitHub）にある `branches` との衝突の理由。大文字と小文字の違いは区別しない。

    既定のブランチそのものと同じ名前は `NAME-DEFAULT` で示すので、ここでは数えない。
    """
    folded = name.casefold()
    same, related = [], []
    for branch in branches:
        other = branch.casefold()
        if other == folded:
            if branch != default:
                same.append(branch)
        elif other.startswith(f"{folded}/") or folded.startswith(f"{other}/"):
            related.append(branch)
    reasons = []
    if same:
        reasons.append(Reason("NAME-EXISTS", f"{place}に同じ名前のブランチがある: {_listed(same)}"))
    if related:
        reasons.append(Reason("NAME-CONFLICT", f"{place}に、同時に置けない名前のブランチがある: {_listed(related)}"))
    return reasons
