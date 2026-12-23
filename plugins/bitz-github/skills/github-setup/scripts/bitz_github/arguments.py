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
        github_setup.py --help"""
START_CHECK = "start-check"
COMMANDS = ("policy", "check", START_CHECK)
FORMATS = ("json", "text")
OPTIONS = ("--repo", "--draft", "--format")

_OPTION_NAME = re.compile(r"--[A-Za-z][A-Za-z-]*")


@dataclass(frozen=True)
class Options:
    command: str
    repo: str | None
    draft: str | None
    format: str
    branch: str | None = None  # `start-check` の候補の名前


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


def _command_reasons(positionals: Sequence[str]) -> list[str]:
    if not positionals:
        return ["コマンド `policy`、`check`、`start-check` のどれかがない"]
    reasons = []
    if positionals[0] not in COMMANDS:
        reasons.append("知らないコマンドがある。使えるのは `policy`、`check`、`start-check` である")
    names = 1 if positionals[0] == START_CHECK else 0
    if len(positionals) <= names:
        reasons.append("作るブランチの名前がない")
    if len(positionals) > 1 + names:
        reasons.append("余分な引数がある")
    return reasons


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
    return reasons


def is_help(arguments: Sequence[str]) -> bool:
    """使い方の表示を求めているかを返す。`--help` は、単独の場合だけ受け付ける。"""
    return list(arguments) == ["--help"]


def parse(arguments: Sequence[str]) -> Options | list[str]:
    """引数を解釈する。誤りがあれば、分かる限りの理由を返す。"""
    positionals, options = _split(arguments)
    reasons = _command_reasons(positionals) + _option_reasons(options)
    if positionals[:1] == [START_CHECK] and any(name == "--draft" for name, _ in options):
        reasons.append("`start-check` では `--draft` を使えない")
    if reasons:
        return reasons
    values = {name: value for name, value in options if value is not None}
    return Options(positionals[0], values.get("--repo"), values.get("--draft"), values.get("--format", "text"),
                   positionals[1] if len(positionals) > 1 else None)
