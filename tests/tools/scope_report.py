#!/usr/bin/env python3
"""`bitz-sdd scope --format json` の終了コードと結果を読み替え、要約とログに書き、ジョブの終了コードを返す（REQ-027 の AC-09〜AC-13）。

CI のジョブ `task-scope` が使う。範囲の判定は持たない（`plugins/bitz-sdd/spec/14_scope.md`）。

- 終了コード0で状態 `passed` か、終了コード1で状態 `failed` の正しい結果なら、0で終わる。後者では、件数だけの注意を出す
- ほかの終了コード、読めない結果、終了コードと合わない結果なら、理由を示して1で終わる。比べられなかったことを、範囲の外がないことと区別する

パス、`changes` の項目、診断の文、標準エラー出力は、PR の作成者が決める信頼できない文字列として扱う。

- どこでも: 制御文字、書式の文字（双方向の制御文字を含む）、行の区切りの文字、U+0020 のほかの空白、バックスラッシュを、`\\uXXXX` などの文字の並びに替える
- 要約: 1つのコードスパンに入れる。中のバッククォートも替える。長い囲みを使う方法は、囲みの長さに上限（cmark では80文字）があり、破れるためである
- ログ: ランナーが命令とみなす `::` と `##[` を替え、行の先頭に空白でない文字を置く。さらに、全体を `::stop-commands::` で囲む
- 注意と失敗の命令（`::warning::`、`::error::`）には、固定の文と数だけを書く

入出力は `main` と `_write_stdout` だけにある。ほかの関数は、値を受け取って値を返す。
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TITLE = "TASK の変更範囲との比較"

# 要約の上限。GitHub は1つの手順の要約を 1 MiB までとし、超えると要約の全体を捨てる
SECTION_ITEMS = 50
SECTION_BYTES = 64 * 1024
SUMMARY_BYTES = 512 * 1024

_TASK_ID = re.compile(r"TASK-[0-9]{3,}")
_COMMIT_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_DIAGNOSTIC_CODE = re.compile(r"[A-Z][A-Z0-9-]*")
# `str.isprintable` が真になるが、見えない文字（結合文字の接合子、ハングルとクメールとモンゴルの埋め草、点字の空白、異体字の選択子）
_INVISIBLE = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]")


class ResultError(Exception):
    """結果を読めないか、要る形でない。文には、固定の文とキーの名前だけを書く。"""


@dataclass(frozen=True)
class Untrusted:
    """PR の作成者が決める文字列。示すときは、必ず `code_span` か `visible` を通す。"""

    text: str


# 一覧の1つの項目。`str` は、この道具が書いた文か、形を確かめた ID である
Item = tuple[str | Untrusted, ...]


@dataclass(frozen=True)
class Section:
    """見出しと項目の一覧。`limit` は、要約に示す件数の上限。"""

    title: str
    items: tuple[Item, ...]
    limit: int = SECTION_ITEMS


@dataclass(frozen=True)
class Judgement:
    """読み替えた結果。`reason` は、比べられなかった理由で、比べられたら `None`。`result` は、形の正しい結果。"""

    reason: str | None
    result: dict[str, Any] | None


# --- 結果の形（plugins/bitz-sdd/schemas/scope-result.schema.json）

Check = Callable[[Any], bool]


def _matches(pattern: re.Pattern[str]) -> Check:
    return lambda value: isinstance(value, str) and pattern.fullmatch(value) is not None


def _list_of(check: Check, *, minimum: int = 0) -> Check:
    return lambda value: isinstance(value, list) and len(value) >= minimum and all(check(item) for item in value)


def _object(checks: dict[str, Check], rule: Check = lambda value: True) -> Check:
    return lambda value: (isinstance(value, dict) and set(value) == set(checks)
                          and all(check(value[key]) for key, check in checks.items()) and rule(value))


def _optional(check: Check) -> Check:
    return lambda value: value is None or check(value)


def _is_text(value: Any) -> bool:
    return isinstance(value, str)


def _is_path(value: Any) -> bool:
    return isinstance(value, str) and value != "" and not value.startswith("/")


def _is_bool(value: Any) -> bool:
    return isinstance(value, bool)


def _is_line(value: Any) -> bool:
    return type(value) is int and value >= 1


def _one_of(*values: str) -> Check:
    return lambda value: isinstance(value, str) and value in values


_task_id = _matches(_TASK_ID)
_task_ids = _list_of(_task_id, minimum=1)
_paths = _list_of(_is_path)

SHAPE: dict[str, Check] = {
    "schemaVersion": _one_of("1.0"),
    "tool": _one_of("bitz-sdd"),
    "toolVersion": _is_text,
    "operation": _one_of("scope"),
    "status": _one_of("passed", "failed", "error"),
    "base": _optional(_matches(_COMMIT_ID)),
    "requested": _list_of(_task_id),
    "compared": _list_of(_object({"id": _task_id, "path": _is_path})),
    "waiting": _list_of(_object({"id": _task_id, "path": _is_path, "requires": _task_ids})),
    "added": _list_of(_object({"id": _task_id, "new": _is_bool, "changes": _list_of(_is_text)},
                              lambda item: item["new"] or bool(item["changes"]))),
    "outside": _paths,
    "outsideWorkspace": _paths,
    "inside": _list_of(_object({"path": _is_path, "tasks": _task_ids})),
    "excluded": _object({
        "journal": _paths, "plans": _paths, "taskDocuments": _paths, "generated": _paths,
        "records": _list_of(_object({"path": _is_path, "task": _optional(_task_id), "compared": _is_bool},
                                    lambda item: item["task"] is not None or not item["compared"])),
    }),
    "diagnostics": _list_of(_object({
        "code": _matches(_DIAGNOSTIC_CODE), "severity": _one_of("error", "warning", "info"),
        "path": _optional(_is_text), "line": _optional(_is_line), "message": _is_text})),
}
# 状態が `error` の結果では、空である配列
COMPARISON_KEYS = ("compared", "waiting", "added", "outside", "outsideWorkspace", "inside")


def _status_matches_lists(result: dict[str, Any]) -> bool:
    """状態と、基準版、一覧、診断の組が、スキーマのとおりである。"""
    outside = bool(result["outside"] or result["outsideWorkspace"])
    if result["status"] == "error":
        compared = any(result[key] for key in COMPARISON_KEYS) or any(result["excluded"].values())
        return result["base"] is None and bool(result["diagnostics"]) and not compared
    return result["base"] is not None and not result["diagnostics"] and outside == (result["status"] == "failed")


def parse_result(raw: bytes) -> dict[str, Any]:
    """標準出力を読み、形を確かめた結果を返す。読めないか、要る形でなければ `ResultError` を送出する。"""
    if not raw.strip():
        raise ResultError("標準出力が空である")
    try:
        result = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise ResultError("標準出力を UTF-8 として読めない") from None
    except (ValueError, RecursionError):
        raise ResultError("標準出力を JSON として読めない") from None
    if not isinstance(result, dict) or set(result) != set(SHAPE):
        raise ResultError("結果が、決まったキーを持つオブジェクトでない")
    for key, check in SHAPE.items():
        if not check(result[key]):
            raise ResultError(f"結果の `{key}` が、決まった形でない")
    if not _status_matches_lists(result):
        raise ResultError("結果の `status` と、`base`、一覧、`diagnostics` が合わない")
    return result


def judge(exit_code: int, raw: bytes) -> Judgement:
    """終了コードと標準出力から、比べられたかを決める（AC-10、AC-11）。"""
    result, problem = None, ""
    try:
        result = parse_result(raw)
    except ResultError as error:
        problem = str(error)
    if exit_code not in (0, 1):
        return Judgement(f"`bitz-sdd scope` が終了コード {exit_code} で終わった（3 は比べられなかったこと、4 は引数の誤りを表す）", result)
    if result is None:
        return Judgement(f"`bitz-sdd scope` の結果を読めない（終了コード {exit_code}）: {problem}", None)
    if result["status"] != {0: "passed", 1: "failed"}[exit_code]:
        return Judgement(f"`bitz-sdd scope` の終了コード {exit_code} と、結果の状態 `{result['status']}` が合わない", result)
    return Judgement(None, result)


# --- 信頼できない文字列

def _escape(character: str) -> str:
    code = ord(character)
    return f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{code:08x}"


def visible(text: str) -> str:
    """見えない文字と改行を、見える文字の並びに替える。元の文字列と区別できるように、バックスラッシュは2つにする。

    `str.isprintable` は、制御、書式、サロゲートなど（分類 `C*`）と、U+0020 のほかの空白と行の区切り（分類 `Z*`）で偽になる。
    真になる文字のうち、見えないもの（`_INVISIBLE`）も替える。
    """
    return "".join(
        character if character.isprintable() and not _INVISIBLE.match(character) else _escape(character)
        for character in text.replace("\\", "\\\\"))


def code_span(text: str) -> str:
    """Markdown のコードスパン。中では、Markdown、HTML、`@名前`、`#番号` は解釈されない。"""
    if not text:
        return "（空の文字列）"
    safe = visible(text).replace("`", _escape("`"))
    # 両端の空白は、コードスパンでは見えないか、除かれる
    body = safe.strip(" ")
    head = len(safe) - len(safe.lstrip(" "))
    return f"`{_escape(' ') * head}{body}{_escape(' ') * (len(safe) - head - len(body))}`"


def neutral(line: str) -> str:
    """ランナーが命令の印とみなす `::`（行の先頭）と `##[`（行の途中でも）を含まない行にする。"""
    return line.replace("::", f":{_escape(':')}").replace("##[", f"##{_escape('[')}")


def _summary_item(item: Item) -> str:
    return "- " + "".join(code_span(part.text) if isinstance(part, Untrusted) else part for part in item)


def _log_item(item: Item) -> str:
    return "  - " + "".join(f'"{visible(part.text)}"' if isinstance(part, Untrusted) else part for part in item)


# --- 一覧

def _files_by_task(inside: Sequence[dict[str, Any]]) -> dict[str, list[str]]:
    files: dict[str, list[str]] = {}
    for item in inside:
        for task in item["tasks"]:
            files.setdefault(task, []).append(item["path"])
    return dict(sorted(files.items()))


def _added_items(added: Sequence[dict[str, Any]]) -> Iterable[Item]:
    for task in added:
        origin = "基準版にない TASK" if task["new"] else "基準版にある TASK"
        for change in task["changes"]:
            yield f"{task['id']}（{origin}）: ", Untrusted(change)
        if not task["changes"]:
            yield (f"{task['id']}（{origin}）: 項目なし",)


def _path_items(paths: Iterable[str]) -> tuple[Item, ...]:
    return tuple((Untrusted(path),) for path in paths)


def comparison_sections(result: dict[str, Any]) -> list[Section]:
    """比べられた結果の一覧（AC-09）。要約では、上限を超えると後のものから切るので、大事なものを先に置く。"""
    files = _files_by_task(result["inside"])
    excluded = result["excluded"]
    others = {"JOURNAL": excluded["journal"], "計画": excluded["plans"], "TASK の文書": excluded["taskDocuments"],
              "生成物": excluded["generated"],
              "比べた TASK の記録": [item["path"] for item in excluded["records"] if item["compared"]]}
    return [
        Section("範囲の外のファイル", _path_items(result["outside"])),
        Section("ワークスペースの外のファイル（リポジトリのルートからのパス）", _path_items(result["outsideWorkspace"])),
        Section("比べた TASK", tuple(
            (f"{task['id']} ", Untrusted(task["path"]), f"（範囲に入ったファイル: {len(files.get(task['id'], []))} 件）")
            for task in result["compared"])),
        Section("待っている TASK（比べていない）", tuple(
            (f"{task['id']} ", Untrusted(task["path"]), f"（待っている相手: {'、'.join(task['requires'])}）")
            for task in result["waiting"])),
        Section("変更範囲に加えた項目", tuple(_added_items(result["added"]))),
        Section("比べる TASK のものでない記録", tuple(
            (Untrusted(item["path"]), f"（{item['task'] or 'TASK の ID なし'}）")
            for item in excluded["records"] if not item["compared"])),
        *(Section(f"{task} の範囲に入ったファイル", _path_items(paths)) for task, paths in files.items()),
        Section("ほかの比べないファイル",
                tuple((f"{kind}: ", Untrusted(path)) for kind, paths in others.items() for path in paths), limit=0),
    ]


def diagnostic_section(result: dict[str, Any]) -> Section:
    """`bitz-sdd scope` が示した、比べられなかった理由。"""
    items: list[Item] = []
    for entry in result["diagnostics"]:
        line = f"（{entry['line']} 行目）" if entry["line"] is not None else ""
        place: Item = (Untrusted(entry["path"]), f"{line}: ") if entry["path"] is not None else ()
        items.append((f"{entry['code']}（{entry['severity']}） ", *place, Untrusted(entry["message"])))
    return Section("`bitz-sdd scope` の診断", tuple(items))


# --- 文面

def report_parts(judgement: Judgement) -> tuple[list[str], list[Section]]:
    """要約とログに共通の、結果の行と一覧。"""
    result = judgement.result
    if judgement.reason is not None:
        lines = ["結果: 比べられなかった。範囲の外のファイルがないことを表さない", f"理由: {judgement.reason}",
                 "`bitz-sdd scope` の出力は、このジョブのログにある"]
        has_diagnostics = result is not None and result["diagnostics"]
        return lines, [diagnostic_section(result)] if has_diagnostics else []
    lines = [f"結果: 範囲の外のファイル {len(result['outside'])} 件、ワークスペースの外のファイル {len(result['outsideWorkspace'])} 件",
             f"基準版: {result['base']}"]
    if result["status"] == "failed":
        lines.append("範囲の外のファイルは、このジョブの失敗にしない。PR の本文に、ファイルと理由を書く")
    if not result["compared"]:
        lines.append("比べる TASK がない。比べないファイルを除くすべての変えたファイルを、範囲の外とする")
    return lines, comparison_sections(result)


def _size(lines: Iterable[str]) -> int:
    return sum(len(line.encode("utf-8")) + 1 for line in lines)


def _summary_section(section: Section) -> list[str]:
    """1つの一覧。件数か大きさの上限で切れば、示していない件数を書く（AC-12）。"""
    shown: list[str] = []
    size = 0
    for item in section.items[:section.limit]:
        line = _summary_item(item)
        size += _size([line])
        if size > SECTION_BYTES:
            break
        shown.append(line)
    rest = len(section.items) - len(shown)
    if rest:
        shown.append(f"- ほか {rest} 件を示していない。すべての一覧は、このジョブのログにある")
    return [f"#### {section.title}（{len(section.items)} 件）", "", *(shown or ["- なし"]), ""]


def summary_text(lines: Sequence[str], sections: Sequence[Section]) -> str:
    """要約の Markdown。`SUMMARY_BYTES` に収まらない一覧は、まるごと除いて、除いた数を書く。"""
    text = [f"### {TITLE}（REQ-027）", "", *(f"- {line}" for line in lines), ""]
    size = _size(text)
    for index, section in enumerate(sections):
        block = _summary_section(section)
        size += _size(block)
        if size > SUMMARY_BYTES:
            rest = sections[index:]
            text.append(f"大きさの上限のため、ほか {len(rest)} 個の一覧（延べ {sum(len(item.items) for item in rest)} 件）を示していない。"
                        "すべての一覧は、このジョブのログにある")
            break
        text += block
    return "\n".join(text) + "\n"


def _raw_lines(title: str, raw: bytes) -> list[str]:
    """道具の出力をそのまま示す行。UTF-8 として読めないバイトは、`\\xNN` の形にする。"""
    text = raw.decode("utf-8", errors="backslashreplace")
    return [f"{title}:", *(f"  {visible(line)}" for line in text.splitlines())] if text.strip() else [f"{title}: なし"]


def log_text(lines: Sequence[str], sections: Sequence[Section], raw_lines: Sequence[str], token: str) -> str:
    """ログ。一覧は切らない（AC-12）。`token` は、命令の処理を止める印で、推測できない値を渡す。"""
    body = [TITLE, *lines]
    for section in sections:
        body += [f"{section.title}（{len(section.items)} 件）", *map(_log_item, section.items)]
    body += raw_lines
    return "\n".join([f"::stop-commands::{token}", *(neutral(f"| {line}") for line in body), f"::{token}::"]) + "\n"


def command_line(judgement: Judgement) -> str:
    """注意か失敗の命令。固定の文と数だけを書く。"""
    if judgement.reason is not None:
        return f"::error title={TITLE}::{judgement.reason}\n"
    result = judgement.result
    if result["status"] == "passed":
        return ""
    return (f"::warning title={TITLE}::範囲の外のファイルが {len(result['outside'])} 件、"
            f"ワークスペースの外のファイルが {len(result['outsideWorkspace'])} 件ある。一覧は、ジョブの要約とログで見る\n")


# --- 外殻

def _write_stdout(text: str) -> None:
    sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.buffer.flush()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="`bitz-sdd scope` の結果を読み替え、要約とログに書く（REQ-027）。")
    parser.add_argument("--exit-code", type=int, required=True, help="`bitz-sdd scope` の終了コード")
    parser.add_argument("--stdout", type=Path, required=True, help="`bitz-sdd scope --format json` の標準出力のファイル")
    parser.add_argument("--stderr", type=Path, required=True, help="同じく、標準エラー出力のファイル")
    parser.add_argument("--github-summary", type=Path, required=True, help="`GITHUB_STEP_SUMMARY` のファイル")
    args = parser.parse_args(argv)

    try:
        output, errors = args.stdout.read_bytes(), args.stderr.read_bytes()
    except OSError as error:
        _write_stdout(f"::error title={TITLE}::`bitz-sdd scope` の出力のファイルを読めない（{type(error).__name__}）\n")
        return 1
    judgement = judge(args.exit_code, output)
    lines, sections = report_parts(judgement)
    raw_lines = _raw_lines("`bitz-sdd scope` の標準エラー出力", errors)
    if judgement.reason is not None:
        raw_lines += _raw_lines("`bitz-sdd scope` の標準出力", output)
    # 要約を書けなくても結果が残るように、ログを先に書く
    _write_stdout(log_text(lines, sections, raw_lines, secrets.token_hex(16)) + command_line(judgement))
    try:
        with args.github_summary.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(summary_text(lines, sections))
    except OSError as error:
        _write_stdout(f"::error title={TITLE}::要約を書けない（{type(error).__name__}）\n")
        return 1
    return 0 if judgement.reason is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
