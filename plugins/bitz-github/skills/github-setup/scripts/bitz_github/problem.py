"""結果に示す誤りと、誤りのコードから決まる状態と終了コード（規範 01 §5.1、§5.2）。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

VALID, INVALID, UNRESOLVED = "valid", "invalid", "unresolved"
MATCHED, MISMATCHED = "matched", "mismatched"  # コマンド `check` だけの状態（規範 02 §1）
READY, BLOCKED = "ready", "blocked"  # コマンド `start-check` と `merge-check` の状態（規範 03 §1、04 §1）
SAFE, UNSAFE = "safe", "unsafe"  # コマンド `cleanup-check` だけの状態（規範 05 §1）
EXIT_CODES = {VALID: 0, MATCHED: 0, READY: 0, SAFE: 0, MISMATCHED: 1, BLOCKED: 1, UNSAFE: 1, UNRESOLVED: 3, INVALID: 4}

STATUS_BY_CODE = {
    "POLICY-TOO-LARGE": INVALID,
    "POLICY-ENCODING": INVALID,
    "POLICY-TOML": INVALID,
    "POLICY-NOT-FILE": INVALID,
    "POLICY-KEY-UNKNOWN": INVALID,
    "POLICY-KEY-MISSING": INVALID,
    "POLICY-TYPE": INVALID,
    "POLICY-VALUE": INVALID,
    "POLICY-MERGE-METHOD": INVALID,
    "POLICY-NOT-FOUND": INVALID,
    "DRAFT-UNREADABLE": INVALID,
    "TARGET-UNDECIDED": INVALID,
    "PR-NOT-FOUND": INVALID,  # コマンド `merge-check` だけのコード（規範 04 §1）
    "BRANCH-NOT-FOUND": INVALID,  # 次の1つと合わせて、コマンド `cleanup-check` だけのコード（規範 05 §1）
    "GIT-UNRESOLVED": UNRESOLVED,
    "GITHUB-UNRESOLVED": UNRESOLVED,
    "GH-UNAVAILABLE": UNRESOLVED,
    "INTERNAL": UNRESOLVED,
}


@dataclass(frozen=True)
class Problem:
    """誤りの1件。`key` は、キーによらない誤りでは `None` とする。"""

    code: str
    key: str | None
    message: str


def ordered(problems: Iterable[Problem]) -> list[Problem]:
    """`key`（`None` は先頭）、`code` の順に並べる。同じなら理由の文の順とし、出力を決定的にする。"""
    return sorted(problems, key=lambda p: (p.key is not None, p.key or "", p.code, p.message))


def status_of(problems: Iterable[Problem]) -> str:
    """誤りの一覧から状態を決める。1つの段の誤りの状態は、どれも同じである（規範 §2）。"""
    statuses = {STATUS_BY_CODE[problem.code] for problem in problems}
    if not statuses:
        return VALID
    return UNRESOLVED if UNRESOLVED in statuses else INVALID
