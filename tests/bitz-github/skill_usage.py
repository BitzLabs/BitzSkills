"""スキルの本文の、道具のコマンドの例とリンクを調べる部品。"""

from __future__ import annotations

from pathlib import Path
import re
import shlex
import sys

from github_harness import SCRIPTS
from skill_text import SkillText

sys.path.insert(0, str(SCRIPTS))

from bitz_github import arguments  # noqa: E402

PREFIX = "python3 <github-setup>/scripts/github_setup.py "
COMMIT_ID = "3" * 40
PLACEHOLDERS = {"<ブランチの名前>": "feat/new", "<名前>": "feat/new", "<PRの番号>": "12", "<番号>": "12", "<owner>": "owner", "<repo>": "repo",
                "<コミットのID>": COMMIT_ID, "<確かめたコミットのID>": COMMIT_ID}
USAGE = re.compile(r"github_setup\.py (\S+)( <[^<>]+>)?((?: \[[^\[\]]+\])*)")
NOT_USED = {"policy": {"[--draft <パス>]"}}  # このスキルは草案を使わない
REAL_USAGE = {match.group(1): match for match in USAGE.finditer(arguments.USAGE)}


def filled(line: str, **values: str) -> list[str]:
    """例の `<…>` に値を入れて、引数に分ける。値のない `<…>` は、試験の誤りとする。"""
    known = {**PLACEHOLDERS, **{f"<{name}>": value for name, value in values.items()}}
    return shlex.split(re.sub(r"<[^<>]+>", lambda match: known[match.group().replace(" ", "")], line))


def options_of(match: re.Match) -> list[str]:
    return re.findall(r"\[[^\[\]]+\]", match.group(3))


def tool_lines(body: SkillText) -> list[str]:
    return [line.text for line in body.sentences(code=True) if "github_setup" in line.text]


def tool_spans(body: SkillText) -> list[str]:
    """文中の、道具のコマンドの名前で始まるもの。知らない名前も、確認の形（`-check`）なら含める。"""
    return [span for _, span in body.spans() if span.split()[0] in arguments.COMMANDS or span.split()[0].endswith("-check")]


def usage_problems(body: SkillText) -> list[str]:
    """本文の道具のコマンドと引数が、道具の使い方と合わないところ。"""
    problems = []
    for line in tool_lines(body):
        match = USAGE.fullmatch(line.removeprefix(PREFIX.removesuffix("github_setup.py ")))
        real = REAL_USAGE.get(match.group(1)) if match else None
        if match is None or real is None or not line.startswith(PREFIX):
            problems.append(f"道具にない形: {line}")
            continue
        shown, usable = options_of(match), options_of(real)
        if match.group(2) != real.group(2) or set(shown) | NOT_USED.get(match.group(1), set()) != set(usable) or len(shown) != len(set(shown)):
            problems.append(f"使い方と違う: {line}")
    for span in tool_spans(body):
        words = filled(span)
        parsed = arguments.parse(words) if len(words) > 1 else None
        if words[0] not in arguments.COMMANDS or isinstance(parsed, list):
            problems.append(f"道具が受け付けない: {span}")
    return problems


def broken_links(body: SkillText, place: Path) -> list[str]:
    """`place` のディレクトリから見た、切れているリンク。"""
    targets = re.findall(r"\]\(([^()\s]+)\)", body.text)
    return [target for target in targets if "://" not in target and not (place / target.partition("#")[0]).exists()]
