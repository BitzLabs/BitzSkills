"""コマンドの引数の解釈（規範 §5）。

誤りの文に、引数の値を写さない。値は、利用者名とパスワードを含む URL のことがある（規範 §3.1）。
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import re

from bitz_github.target import is_repository_name

USAGE = """\
使い方: github_setup.py policy [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]
        github_setup.py check [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]
        github_setup.py start-check <ブランチの名前> [--repo <owner>/<repo>] [--format json|text]
        github_setup.py merge-check <PR の番号> [--repo <owner>/<repo>] [--expect-head <コミットの ID>] [--format json|text]
        github_setup.py cleanup-check <ブランチの名前> [--repo <owner>/<repo>] [--format json|text]
        github_setup.py --help"""
START_CHECK, MERGE_CHECK, CLEANUP_CHECK = "start-check", "merge-check", "cleanup-check"
FORMATS = ("json", "text")
OPTIONS = ("--repo", "--draft", "--format", "--expect-head")


@dataclass(frozen=True)
class _Command:
    """コマンドの引数の形。`subject` は、ちょうど1つ取る引数の説明（なければ取らない）。"""

    subject: str | None
    refused: tuple[str, ...]  # このコマンドでは使えないオプション


COMMANDS = {
    "policy": _Command(None, ("--expect-head",)),
    "check": _Command(None, ("--expect-head",)),
    START_CHECK: _Command("作るブランチの名前", ("--draft", "--expect-head")),
    MERGE_CHECK: _Command("PR の番号", ("--draft",)),
    CLEANUP_CHECK: _Command("消すブランチの名前", ("--draft", "--expect-head")),
}

_NUMBER = re.compile(r"[1-9][0-9]{0,17}")
_COMMIT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_OPTION_NAME = re.compile(r"--[A-Za-z][A-Za-z-]*")


@dataclass(frozen=True)
class Options:
    command: str
    repo: str | None
    draft: str | None
    format: str
    branch: str | None = None  # `start-check` の候補の名前と、`cleanup-check` の対象の名前
    pull: int | None = None  # `merge-check` の PR の番号
    expect_head: str | None = None  # `merge-check` の期待するコミット


def _split(arguments: Sequence[str]) -> tuple[list[str], list[tuple[str, str | None]]]:
    """位置引数と、オプションの名前と値の組に分ける。値がなければ `None` とする。"""
    positionals: list[str] = []
    options: list[tuple[str, str | None]] = []
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        index += 1
        if not argument.startswith("-"):
            positionals.append(argument)
            continue
        name, separator, value = argument.partition("=")
        if separator or name not in OPTIONS:
            options.append((name, value if separator else None))
            continue
        if index < len(arguments) and not arguments[index].startswith("--"):
            options.append((name, arguments[index]))
            index += 1
        else:
            options.append((name, None))
    return positionals, options


_COMMAND_NAMES = "、".join(f"`{name}`" for name in COMMANDS)


def _command_reasons(positionals: Sequence[str]) -> list[str]:
    if not positionals:
        return [f"コマンド {_COMMAND_NAMES} のどれかがない"]
    command = COMMANDS.get(positionals[0])
    reasons = [] if command is not None else [f"知らないコマンドがある。使えるのは {_COMMAND_NAMES} である"]
    subjects = 0 if command is None or command.subject is None else 1
    if command is not None and len(positionals) <= subjects:
        reasons.append(f"{command.subject}がない")
    if len(positionals) > 1 + subjects:
        reasons.append("余分な引数がある")
    if positionals[0] == MERGE_CHECK and len(positionals) > 1 and not _NUMBER.fullmatch(positionals[1]):
        reasons.append("PR の番号が、先頭に0や `#` のない1以上の整数でない")
    return reasons


def _refused_reasons(positionals: Sequence[str], options: Sequence[tuple[str, str | None]]) -> list[str]:
    command = COMMANDS.get(positionals[0]) if positionals else None
    if command is None:
        return []
    names = dict.fromkeys(name for name, _ in options if name in command.refused)
    return [f"`{positionals[0]}` では `{name}` を使えない" for name in names]


def _option_reasons(options: Sequence[tuple[str, str | None]]) -> list[str]:
    reasons: list[str] = []
    seen: set[str] = set()
    for name, value in options:
        if name == "--help":
            reasons.append("`--help` は単独で指定する")
            continue
        if name not in OPTIONS:
            shown = f" `{name}`" if _OPTION_NAME.fullmatch(name) else ""
            reasons.append(f"知らないオプション{shown}がある")
            continue
        if name in seen:
            reasons.append(f"`{name}` を2度書いている")
        seen.add(name)
        if value is None:
            reasons.append(f"`{name}` の値がない")
        elif name == "--repo" and not is_repository_name(value):
            reasons.append("`--repo` の値が `<owner>/<repo>` の形でない")
        elif name == "--format" and value not in FORMATS:
            reasons.append("`--format` の値が `json` でも `text` でもない")
        elif name == "--expect-head" and not _COMMIT_ID.fullmatch(value):
            reasons.append("`--expect-head` の値が、省略しないコミットの ID（40桁か64桁の小文字の16進数）でない")
    return reasons


def is_help(arguments: Sequence[str]) -> bool:
    """使い方の表示を求めているかを返す。`--help` は、単独の場合だけ受け付ける。"""
    return list(arguments) == ["--help"]


def parse(arguments: Sequence[str]) -> Options | list[str]:
    """引数を解釈する。誤りがあれば、分かる限りの理由を返す。"""
    positionals, options = _split(arguments)
    reasons = _command_reasons(positionals) + _option_reasons(options) + _refused_reasons(positionals, options)
    if reasons:
        return reasons
    values = {name: value for name, value in options if value is not None}
    command, subject = positionals[0], positionals[1] if len(positionals) > 1 else None
    return Options(command, values.get("--repo"), values.get("--draft"), values.get("--format", "text"),
                   branch=subject if command in (START_CHECK, CLEANUP_CHECK) else None,
                   pull=int(subject) if command == MERGE_CHECK and subject is not None else None,
                   expect_head=values.get("--expect-head"))
