"""確認で見つけた理由の入れ物（規範 03 §6、04 §9、05 §6）。"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

_SHOWN = 5  # 1つの理由に示す名前の数


@dataclass(frozen=True)
class Reason:
    """理由の1件。"""

    code: str
    message: str


@dataclass
class Findings:
    """1つの節の確認の結果。止める理由、確かめられない理由、人の承認が要る理由を集める。"""

    blocked: list[Reason] = field(default_factory=list)
    unresolved: list[Reason] = field(default_factory=list)
    approvals: list[Reason] = field(default_factory=list)

    def block(self, code: str, message: str) -> None:
        self.blocked.append(Reason(code, message))

    def doubt(self, code: str, message: str) -> None:
        self.unresolved.append(Reason(code, message))

    def ask(self, code: str, message: str) -> None:
        self.approvals.append(Reason(code, message))

    def include(self, other: Findings) -> None:
        self.blocked += other.blocked
        self.unresolved += other.unresolved
        self.approvals += other.approvals


def ordered_reasons(reasons: Iterable[Reason]) -> tuple[Reason, ...]:
    """`code`、`message` の順に並べ、重複を除く。"""
    return tuple(sorted(set(reasons), key=lambda reason: (reason.code, reason.message)))


def listed(names: Sequence[str], limit: int = _SHOWN) -> str:
    """名前を並べる。多ければ、残りは件数だけを示す。"""
    shown = "、".join(names[:limit])
    return shown if len(names) <= limit else f"{shown}、ほか{len(names) - limit}件"
