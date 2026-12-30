"""`BITZ_SDD_CORE` 環境変数文字列を POSIX 規則で argv へ分割する純粋核（spec/01_共通契約.md §4.1）。"""

from __future__ import annotations

from dataclasses import dataclass
import shlex

DEFAULT_CORE = "bitz"


@dataclass(frozen=True)
class CoreArgvResult:
    """`parse_core_argv` の結果。`argv` が `None` のとき構文誤りまたは先頭空要素を表す。"""

    argv: tuple[str, ...] | None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.argv is not None


def parse_core_argv(value: str | None) -> CoreArgvResult:
    """`BITZ_SDD_CORE` の値を POSIX 規則（`shlex.split(..., posix=True)`）で argv へ分割する。

    - `None`、空文字列、または空白文字のみの場合は `(DEFAULT_CORE,)` を返す。
    - 未閉鎖引用符や末尾の単独バックスラッシュなどの構文誤り、または分割結果が空・先頭要素が空文字列の場合は
      例外を送出せず `CoreArgvResult(argv=None, error=...)` を返す。
    """
    if value is None or not value.strip():
        return CoreArgvResult(argv=(DEFAULT_CORE,))
    try:
        tokens = shlex.split(value, posix=True)
    except ValueError as exc:
        return CoreArgvResult(argv=None, error=f"BITZ_SDD_CORE の構文が不正である: {exc}")
    if not tokens or tokens[0] == "":
        return CoreArgvResult(argv=None, error="BITZ_SDD_CORE の実行体（先頭要素）が空である")
    return CoreArgvResult(argv=tuple(tokens))
