"""Issue を閉じるキーワードの抽出（規範 04 §7）。

文章の意味は見分けず、形が合えば候補とする。コードの囲みや引用の中も、否定の文も区別しない。見落としを避けるため、
GitHub が実際には閉じない形も含めて広く取る。

キーワード、間、参照の3つに分けて読む。1つの正規表現にまとめると、記号の多い長い入力で時間がかかりすぎるためである。
どの部分も長さに上限を置き、処理の時間が入力の長さに比例するようにする。
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import re

_GAP_LIMIT = 20  # 間に置ける空白と記号の数
_LINK_TEXT_LIMIT = 200
_OPTIONS = re.IGNORECASE

_KEYWORD = re.compile(r"(?<![A-Za-z0-9])(?:close[sd]?|fix(?:es|ed)?|resolve[sd]?)(?![A-Za-z0-9])", _OPTIONS)
# 上限を超えたことが分かるように、1文字多く読む
_SYMBOLS = re.compile(r"[\s:*_~`(\[<\"'|-]{0,%d}" % (_GAP_LIMIT + 1))
_NOUN = re.compile(r"(?:issues?|pull\srequests?|pr)(?![A-Za-z0-9])", _OPTIONS)

_NAME = r"[A-Za-z0-9_-]{1,100}/[A-Za-z0-9._-]{1,100}"
_NUMBER = r"[0-9]{1,18}(?![0-9])"
_URL_PATTERN = rf"https?://(?:www\.)?github\.com/(?P<url>{_NAME})/(?:issues|pull)/(?P<linked>{_NUMBER})(?:[#?][^\s,、;&)>\]]{{0,200}})?"
_URL = re.compile(_URL_PATTERN, _OPTIONS)
_REFERENCE = re.compile(rf"{_URL_PATTERN}|(?:(?P<repository>{_NAME})?#|GH-)(?P<number>{_NUMBER})", _OPTIONS)
_LINK_OPENING = re.compile(r"\]\(\s{0,5}<?")
_LINK_CLOSING = re.compile(r"[^)\n]{0,200}\)")
# `[` は、リンクの始まりかもしれないので、区切りに含めず、参照の直前にあれば別に読む
_SEPARATORS = re.compile(r"(?:[\s,、;&/:*_~`()\]<>\"'|-]|and(?![A-Za-z0-9])){1,100}", _OPTIONS)

Found = tuple[str | None, str, int]  # リポジトリの名前（なければ対象のリポジトリ）、番号、参照の終わりの位置


def _plain(text: str, start: int) -> Iterator[Found]:
    match = _REFERENCE.match(text, start)
    if match is not None:
        yield match.group("repository") or match.group("url"), match.group("number") or match.group("linked"), match.end()


def _linked(text: str, first: int, last: int) -> Iterator[Found]:
    """`first` から `last` までのどれかの `[` で始まる、GitHub の URL への Markdown のリンクを読む。"""
    end = last + 1 + _LINK_TEXT_LIMIT
    position = text.find("](", first + 1, end + 2)
    while position != -1:
        opening = _LINK_OPENING.match(text, position)
        match = _URL.match(text, opening.end()) if opening is not None else None
        if match is not None:
            closing = _LINK_CLOSING.match(text, match.end())
            yield match.group("url"), match.group("linked"), match.end() if closing is None else closing.end()
        position = text.find("](", position + 1, end + 2)


def _symbols(text: str, start: int, used: int) -> tuple[int | None, list[int]]:
    """記号の並びを読む。

    並びの後の位置（それまでの `used` 文字と合わせて上限を超えたら `None`）と、上限の中にある `[` の位置を返す。
    """
    match = _SYMBOLS.match(text, start)
    end = start if match is None else match.end()
    left = _GAP_LIMIT - used
    brackets = [index for index in range(start, min(end, start + left + 1)) if text[index] == "["]
    return (end if end - start <= left else None), brackets


def _after_gap(text: str, start: int) -> Iterator[Found]:
    """キーワードの後の、間と参照を読む。間の中の `[` は、リンクの始まりとしても、記号としても読む。"""
    end, brackets = _symbols(text, start, 0)
    if end is not None:
        yield from _plain(text, end)
        noun = _NOUN.match(text, end)
        if noun is not None:
            second, more = _symbols(text, noun.end(), end - start)
            brackets += more
            if second is not None:
                yield from _plain(text, second)
    if brackets:
        yield from _linked(text, brackets[0], brackets[-1])


def _following(text: str, start: int) -> Iterator[Found]:
    """参照の後に、区切りを挟んで続く参照を読む。

    リンクとしても読める範囲の中に別の参照があれば飛ばさないように、いちばん前で終わる参照の直後から続ける。
    """
    position: int | None = start
    while position is not None:
        separators = _SEPARATORS.match(text, position)
        if separators is None:
            return
        begin = separators.end()
        bracketed = text.startswith("[", begin)
        found = [*_plain(text, begin + bracketed), *(_linked(text, begin, begin) if bracketed else ())]
        yield from found
        position = min((end for _, _, end in found), default=None)


def _references(text: str) -> Iterator[Found]:
    for keyword in _KEYWORD.finditer(text):
        found = list(_after_gap(text, keyword.end()))
        yield from found
        if found:
            yield from _following(text, min(end for _, _, end in found))


def closed_issues(texts: Iterable[str], repository: str) -> list[str]:
    """閉じる Issue と PR を `<owner>/<repo>#<番号>` の形で返す。リポジトリの名前の、大文字と小文字だけの違いはまとめる。"""
    found: dict[str, str] = {}
    for text in texts:
        for written, digits, _ in _references(text):
            name = repository if written is None or written.lower() == repository.lower() else written
            number = digits.lstrip("0") or "0"
            found.setdefault(f"{name.lower()}#{number}", f"{name}#{number}")
    return sorted(found.values())
