"""Issue を閉じるキーワードの抽出（規範 04 §7）。

文章の意味は見分けず、形が合えば候補とする。コードの囲みや引用の中も、否定の文も区別しない。
"""

from __future__ import annotations

from collections.abc import Iterable
import re

_REFERENCE = re.compile(
    r"(?<![A-Za-z0-9_])(?:close[sd]?|fix(?:es|ed)?|resolve[sd]?)(?::\s*|\s+)"
    r"(?:(?P<repository>[A-Za-z0-9_-]+/[A-Za-z0-9._-]+)?#|GH-"
    r"|https://github\.com/(?P<url>[A-Za-z0-9_-]+/[A-Za-z0-9._-]+)/issues/)(?P<number>[0-9]+)", re.IGNORECASE)


def closed_issues(texts: Iterable[str], repository: str) -> list[str]:
    """閉じる Issue を `<owner>/<repo>#<番号>` の形で返す。リポジトリの名前の、大文字と小文字だけの違いはまとめる。"""
    found: dict[str, str] = {}
    for text in texts:
        for match in _REFERENCE.finditer(text):
            name = match.group("repository") or match.group("url") or repository
            name = repository if name.lower() == repository.lower() else name
            number = match.group("number").lstrip("0") or "0"
            found.setdefault(f"{name.lower()}#{number}", f"{name}#{number}")
    return sorted(found.values())
