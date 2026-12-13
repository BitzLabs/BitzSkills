"""文書の分け方（フロントマターと本文）と、本文の字句（spec/01_共通契約.md §5、spec/02_note.md §1、§5、§6、§9）。"""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field
from typing import Any, Iterator

from bitz_sdd import yamlstrict
from bitz_sdd.schemas import Schemas

FRONTMATTER_DELIMITER = "---"
BOM = "﻿"
_BACKTICK_RUN = re.compile(r"`+")


def normalize_newlines(text: str) -> str:
    """CRLF と CR を LF に置き換える（01 §5）。"""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_lines(text: str) -> list[str]:
    """LF に正規化した文字列を、LF で区切った行（LF を含まない）にする。最後の LF の後の空の残りは行としない。"""
    if text == "":
        return []
    lines = text.split("\n")
    if text.endswith("\n"):
        lines.pop()
    return lines


def count_size(text: str) -> tuple[int, int]:
    """字数（コードポイントの数）と行数（LF の数。最後の行が LF で終わらなければ1を足す）を返す（02 §10.3）。"""
    lines = text.count("\n")
    if text and not text.endswith("\n"):
        lines += 1
    return len(text), lines


@dataclass
class Document:
    """フロントマターを読めた文書。"""

    text: str  # LF に正規化した全体
    lines: list[str]  # 全体の行
    body_start: int  # 本文の最初の行の、lines の添字（0始まり）
    frontmatter: dict[str, Any]
    frontmatter_bytes: int
    _body: "Body | None" = field(default=None, repr=False)

    @property
    def body_lines(self) -> list[str]:
        return self.lines[self.body_start :]

    @property
    def body_text(self) -> str:
        return "\n".join(self.body_lines)

    def body(self, schemas: Schemas) -> "Body":
        if self._body is None:
            self._body = Body(schemas, self.body_lines, self.body_start + 1)
        return self._body


class FrontmatterMissing(yamlstrict.YamlInvalid):
    """フロントマターの区切りがない。"""


def read_document(text: str) -> Document:
    """LF に正規化する前の文字列から、フロントマターを §5 の規則で読む。読めなければ YamlInvalid を投げる。"""
    normalized = normalize_newlines(text)
    lines = split_lines(normalized)
    if not lines or lines[0] != FRONTMATTER_DELIMITER:
        raise FrontmatterMissing("1行目が --- でない")
    close = None
    for index in range(1, len(lines)):
        if lines[index] == FRONTMATTER_DELIMITER:
            close = index
            break
    if close is None:
        raise FrontmatterMissing("フロントマターを閉じる --- の行がない")
    frontmatter_text = "".join(line + "\n" for line in lines[1:close])
    frontmatter = yamlstrict.load_mapping(frontmatter_text)
    return Document(
        text=normalized,
        lines=lines,
        body_start=close + 1,
        frontmatter=frontmatter,
        frontmatter_bytes=len(frontmatter_text.encode("utf-8")),
    )


@dataclass(frozen=True)
class Heading:
    index: int  # 本文の行の添字
    level: int
    name: str


@dataclass(frozen=True)
class Link:
    line_number: int
    target: str
    image: bool


def inline_code_spans(line: str) -> list[tuple[int, int]]:
    """インラインのコードの範囲（開始の位置、終わりの次の位置）。n 個のバッククォートの並びから、次のちょうど n 個の並びまで（02 §6.1）。"""
    runs = [(m.start(), m.end()) for m in _BACKTICK_RUN.finditer(line)]
    by_width: dict[int, list[int]] = {}  # 並びの長さ → その長さの並びの添字（昇順）
    for position, (start, end) in enumerate(runs):
        by_width.setdefault(end - start, []).append(position)
    spans: list[tuple[int, int]] = []
    index = 0
    while index < len(runs):
        start, end = runs[index]
        candidates = by_width[end - start]
        found = bisect.bisect_right(candidates, index)
        if found < len(candidates):
            closing = candidates[found]
            spans.append((start, runs[closing][1]))
            index = closing + 1
        else:
            index += 1
    return spans


def closing_fence(schemas: Schemas, line: str) -> re.Pattern[str] | None:
    """コードブロックを開く行なら、それを閉じる行の正規表現を返す（02 §6.1）。"""
    match = schemas.fence_re.search(line)
    if match is None:
        return None
    run = match.group(1)
    return schemas.fence_close_re(run[0], len(run))


class Body:
    """本文の行と、コードブロックの内外、見出し、タグの行、リンク。"""

    def __init__(self, schemas: Schemas, lines: list[str], first_line_number: int):
        self.schemas = schemas
        self.lines = lines
        self.first_line_number = first_line_number
        self.in_code = self._mark_code_blocks()
        self.headings = [
            heading
            for heading in (self._heading(index) for index in range(len(lines)))
            if heading is not None
        ]

    def line_number(self, index: int) -> int:
        return self.first_line_number + index

    def _mark_code_blocks(self) -> list[bool]:
        marks: list[bool] = []
        closing: re.Pattern[str] | None = None
        for line in self.lines:
            if closing is None:
                closing = closing_fence(self.schemas, line)
                marks.append(closing is not None)
            else:
                marks.append(True)
                if closing.search(line):
                    closing = None
        self.unclosed_code = closing is not None  # 終わりがコードブロックの中か（閉じていないフェンスがある）
        return marks

    def _heading(self, index: int) -> Heading | None:
        if self.in_code[index]:
            return None
        match = self.schemas.heading_re.search(self.lines[index])
        if not match:
            return None
        return Heading(index=index, level=len(match.group(1)), name=match.group(2))

    def is_blank(self, line: str) -> bool:
        return self.schemas.blank_line_re.search(line) is not None

    def first_nonblank(self) -> str | None:
        for line in self.lines:
            if not self.is_blank(line):
                return line
        return None

    def section_range(self, heading: Heading) -> range:
        """見出しの節の中身（次の行から、同じかより小さい水準の次の見出しの前の行まで。02 §5.2）。"""
        end = len(self.lines)
        for other in self.headings:
            if other.index > heading.index and other.level <= heading.level:
                end = other.index
                break
        return range(heading.index + 1, end)

    def tag_lines(self, indexes: range | None = None) -> Iterator[tuple[int, str, re.Match[str]]]:
        """コードブロックの外のタグの行（添字、タグ、一致）。"""
        for index in indexes if indexes is not None else range(len(self.lines)):
            if self.in_code[index]:
                continue
            match = self.schemas.tag_line_re.search(self.lines[index])
            if match:
                yield index, match.group(1), match

    def has_tag(self, tag: str) -> bool:
        return any(found == tag for _, found, _ in self.tag_lines())

    def links(self) -> list[Link]:
        """コードブロックの外の行の、リンクと画像（一致の最初の文字がインラインのコードの中にある一致を除く。02 §6.1、§9.1）。"""
        result: list[Link] = []
        for index, line in enumerate(self.lines):
            if self.in_code[index]:
                continue
            spans: list[tuple[int, int]] | None = None
            for match in self.schemas.link_re.finditer(line):
                if spans is None:
                    spans = inline_code_spans(line)
                start = match.start()
                if any(span_start <= start < span_end for span_start, span_end in spans):
                    continue
                result.append(
                    Link(line_number=self.line_number(index), target=match.group(1), image=match.group(0).startswith("!"))
                )
        return result
