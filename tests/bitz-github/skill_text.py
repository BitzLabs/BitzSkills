"""スキルの本文（`SKILL.md`）を、節と文に分けて読む。

- 文は、改行と余分な空白、強調の `**` を除いた形にする。日本語の文字と記号の隣の空白も除くので、行の折り返しと空白の違いに
  左右されない（`` は `x` を `` は `` は`x`を `` になる）。
- 文は「。」で分ける。括弧の中の「。」では分けない。コードブロックは1行を1つの文とし、地の文と区別する。
"""

from __future__ import annotations

import re
from typing import NamedTuple

HEADING, TEXT, ITEM, ROW, CODE = "heading", "text", "item", "row", "code"
DESCRIPTION = "description"

_CODE_SPAN = re.compile(r"`([^`]+)`")
_ITEM = re.compile(r"\s*(?:[-*+]|\d+[.)])\s+(.*)")


class Block(NamedTuple):
    """見出し、段落、箇条書きの1項目、表の1行、コードブロックのどれか1つ。"""

    section: str
    kind: str
    sentences: tuple[str, ...]


class Sentence(NamedTuple):
    section: str
    kind: str
    text: str


def normalize(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("**", "")).strip()
    return re.sub(r"(?<=[^!-_a-~]) | (?=[^!-_a-~])", "", text)


def split_sentences(text: str) -> tuple[str, ...]:
    """「。」で分ける。`（）` と `「」` の中では分けない。末尾の「。」は残さない。"""
    found, depth, start = [], 0, 0
    for index, character in enumerate(text):
        depth += (character in "（「") - (character in "）」")
        if character == "。" and depth <= 0:
            found.append(text[start:index])
            start = index + 1
    return tuple(sentence for sentence in map(normalize, [*found, text[start:]]) if sentence)


def front_matter(text: str) -> dict[str, str]:
    """先頭の `---` の間の、字下げのないキーと値。"""
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    return dict(re.findall(r"(?m)^([a-z]+):[ \t]*(.*)$", match.group(1))) if match else {}


class SkillText:
    """1つの `SKILL.md`。`text` は、元の文字列とする。"""

    def __init__(self, text: str):
        self.text = text
        self.meta = front_matter(text)
        self.blocks = [Block(DESCRIPTION, TEXT, split_sentences(self.meta.get("description", "")))]
        self._read(re.sub(r"(?s)\A---\n.*?\n---\n|<!--.*?-->", "", text).splitlines())

    def _read(self, lines: list[str]) -> None:
        section, kind, gathered, fenced = "", TEXT, [], False

        def close() -> None:
            if gathered:
                sentences = tuple(gathered) if kind == CODE else split_sentences("\n".join(gathered))
                self.blocks.append(Block(section, kind, sentences))
                gathered.clear()

        for line in lines:
            item = _ITEM.fullmatch(line)
            if line.lstrip().startswith("```"):
                close()
                fenced, kind = not fenced, TEXT if fenced else CODE
            elif fenced:
                gathered.extend([" ".join(line.split())] if line.strip() else [])
            elif re.match(r"#+ ", line):
                close()
                section, kind = normalize(line.lstrip("#")), HEADING
                gathered.append(section)
                close()
                kind = TEXT
            elif not line.strip():
                close()
                kind = TEXT
            elif line.startswith("|"):
                close()
                cells = [normalize(cell) for cell in line.strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    self.blocks.append(Block(section, ROW, (" | ".join(cells),)))
            elif item:
                close()
                kind = ITEM
                gathered.append(item.group(1))
            else:
                gathered.append(line)
        close()

    # ------------------------------------------------ 読み取り

    @property
    def sections(self) -> list[str]:
        return [block.section for block in self.blocks if block.kind == HEADING]

    def sentences(self, section: str | None = None, *, code: bool = False) -> list[Sentence]:
        """地の文（見出し、箇条書き、表を含む）か、コードブロックの行。`section` を省けば全体とする。"""
        return [Sentence(block.section, block.kind, sentence) for block in self.blocks for sentence in block.sentences
                if (block.kind == CODE) == code and section in (None, block.section)]

    def items_after(self, section: str, lead: str) -> list[str]:
        """`section` の中で、最後の文が `lead` に合う段落の、すぐ後に続く箇条書きの項目。"""
        inside = [block for block in self.blocks if block.section == section]
        for index, block in enumerate(inside):
            if block.kind == TEXT and block.sentences and re.search(lead, block.sentences[-1]):
                items = []
                for follower in inside[index + 1:]:
                    if follower.kind != ITEM:
                        break
                    items.append("。".join(follower.sentences))
                return items
        return []

    def spans(self) -> list[tuple[Sentence, str]]:
        """地の文の中の、`` ` `` で囲んだ文字列と、それを含む文。"""
        return [(sentence, span) for sentence in self.sentences() for span in _CODE_SPAN.findall(sentence.text)]

    # ------------------------------------------------ 書き換えた写し

    def replaced(self, old: str, new: str) -> SkillText:
        """`old` を `new` に替えた写し。`old` がちょうど1回ないと、書き換えが空振りするので、試験の誤りとする。"""
        count = self.text.count(old)
        if count != 1:
            raise AssertionError(f"書き換えの対象が本文に {count} 回ある（1回でなければならない）: {old}")
        return SkillText(self.text.replace(old, new))

    def added(self, section: str, block: str) -> SkillText:
        """`section` の終わりに、段落かコードブロックを加えた写し。"""
        heading, = re.findall(rf"(?m)^#+ {re.escape(section)}$", self.text)
        before, after = self.text.split(f"\n{heading}\n")
        parts = re.split(r"(?m)^(?=#+ )", after, maxsplit=1)
        return SkillText(f"{before}\n{heading}\n{parts[0].rstrip()}\n\n{block}\n\n{''.join(parts[1:])}")
